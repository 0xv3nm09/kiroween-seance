"""DockerSandbox — the production contained-execution backend.

Runs the command inside a container with:
  --network none            (no egress, enforced by the kernel, not by scan)
  --pids-limit / --memory   (resource caps)
  tmpfs /tmp, canary env vars planted (any read shows up in the receipt)

Host→container translation: `python` replaces sys.executable; any argument that
is an existing host path is mounted (its parent directory, read-only unless it
is the workdir) and rewritten to its container path — so harness runners and
candidate trees work unchanged across backends.

Selected automatically by `pick_sandbox()` when a Docker daemon is reachable;
the demo falls back to DummySandbox (FR-13 needs zero infra).
"""

from __future__ import annotations

from pathlib import Path

from seance.models import ContainmentReceipt
from seance.sandbox import CANARY_ENV_VARS, DEFAULT_LIMITS, RunOutcome
from seance.sandbox.dummy import DummySandbox

CONTAINER_PYTHON = "python3"


def _translate_command(
    command: list[str], cwd: str | None
) -> tuple[list[str], dict[str, dict[str, str]]]:
    """Rewrite host paths in the command to container paths, returning the
    extra mounts needed. The workdir itself is mounted at /work."""
    mounts: dict[str, dict[str, str]] = {}
    translated: list[str] = []
    work = Path(cwd).resolve() if cwd else None
    if work is not None:
        mounts[str(work)] = {"bind": "/work", "mode": "rw"}
    next_mount = 0

    for arg in command:
        candidate = Path(arg)
        if candidate.exists() and candidate.is_absolute():
            target: Path | None = None
            if work is not None and candidate.is_relative_to(work):
                target = Path("/work") / candidate.relative_to(work)
            else:
                host_parent = candidate.parent if candidate.is_file() else candidate
                bind = f"/m{next_mount}"
                next_mount += 1
                mounts[str(host_parent)] = {"bind": bind, "mode": "ro"}
                target = Path(bind) / candidate.name if candidate.is_file() else Path(bind)
            translated.append(str(target))
        else:
            translated.append(arg)
    # first token: the interpreter
    if translated and Path(command[0]).name.startswith("python"):
        translated[0] = CONTAINER_PYTHON
    return translated, mounts


class DockerSandbox:
    name = "docker"

    def __init__(self, image: str = "python:3.12-slim") -> None:
        import docker  # imported lazily: only needed when a daemon exists

        self.client = docker.from_env()
        self.image = image
        self.scanner = DummySandbox()  # reuses the containment output-scan

    def run(
        self,
        command: list[str],
        *,
        cwd: str | None = None,
        env_extra: dict[str, str] | None = None,
        limits: dict[str, int] | None = None,
    ) -> RunOutcome:
        lim = {**DEFAULT_LIMITS, **(limits or {})}
        env = dict(env_extra or {}) | CANARY_ENV_VARS
        argv, extra_mounts = _translate_command(command, cwd)
        try:
            container = self.client.containers.run(
                self.image,
                command=argv,
                environment=env,
                network_mode="none",
                pids_limit=256,
                mem_limit="512m",
                working_dir="/work" if cwd else None,
                volumes=extra_mounts,
                detach=True,
                tmpfs={"/tmp": "size=64m"},
            )
            result = container.wait(timeout=lim["wall_clock_s"])
            stdout = container.logs(stdout=True, stderr=False).decode(errors="replace")
            stderr = container.logs(stdout=False, stderr=True).decode(errors="replace")
            container.remove(force=True)
            timed_out = result.get("Error") is not None
            return RunOutcome(
                exit_code=result.get("StatusCode", 1),
                stdout=stdout[: lim["stdout_bytes"]],
                stderr=stderr[: lim["stderr_bytes"]],
                timed_out=timed_out,
                receipt=self.scanner._scan(stdout, stderr),
            )
        except Exception as exc:  # noqa: BLE001 — daemon errors degrade to a receipt
            return RunOutcome(
                exit_code=125,
                stdout="",
                stderr=f"dockersandbox: {exc}",
                timed_out=False,
                receipt=ContainmentReceipt(limits_hit=["backend-error"]),
            )


def pick_sandbox(prefer_docker: bool = True) -> DummySandbox | DockerSandbox:
    """Docker when a daemon is reachable; DummySandbox otherwise (demo default)."""
    if not prefer_docker:
        return DummySandbox()
    try:
        sandbox = DockerSandbox()
        sandbox.client.ping()
        return sandbox
    except Exception:  # noqa: BLE001 — no daemon / no SDK → demo mode
        return DummySandbox()
