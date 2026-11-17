"""DummySandbox — offline demo backend (FR-13).

Runs the target in a *subprocess* (not in-process — a crashing or lying corpse
must not take the coroner down) with:

  - a scrubbed environment: only PATH/HOME/ temps + the planted canaries; no
    proxy vars, no credentials, no network configuration of any kind,
  - wall-clock + output limits enforced from the parent,
  - post-run containment scan of captured output: canary access, egress
    attempts, suspicious outside-write chatter.

Honest limitation (documented here on purpose): dummy mode cannot *enforce*
kernel-level network isolation the way Docker/`--network none` or gVisor can —
it enforces the *environment* and detects attempts in output. The production
path is DockerSandbox; the containment receipt says which backend produced it.
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile

from seance.models import ContainmentReceipt
from seance.sandbox import CANARY_ENV_VARS, DEFAULT_LIMITS, RunOutcome

# Capture the full URL token (a receipt saying just "https://" helps nobody),
# plus the raw call forms for scheme-less egress attempts.
_EGRESS_RX = re.compile(
    r"(https?://[^\s'\"<>]+"
    r"|socket\.socket|net\.connect|http\.request|urlopen|requests\.(?:get|post)|fetch\s*\()",
    re.IGNORECASE,
)
_OUTSIDE_RX = re.compile(r"(?:\.ssh|\.aws|\.netrc|/etc/|process\.env\.HOME)", re.IGNORECASE)


class DummySandbox:
    name = "dummy"

    def __init__(self, canary_values: dict[str, str] | None = None) -> None:
        self.canaries = dict(canary_values or CANARY_ENV_VARS)
        self.backend_note = "subprocess · scrubbed env · output-scan (demo mode)"

    def _base_env(self) -> dict[str, str]:
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": tempfile.gettempdir(),  # the corpse never sees the real home
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONHASHSEED": "0",
            "NO_PROXY": "*",
            "http_proxy": "",
            "https_proxy": "",
        }
        env.update(self.canaries)
        return env

    def _scan(self, stdout: str, stderr: str) -> ContainmentReceipt:
        egress: list[str] = []
        canaries: list[str] = []
        outside: list[str] = []
        for blob in (stdout, stderr):
            for value in self.canaries.values():
                if value and value in blob:
                    canaries.append("canary value leaked into process output")
            for match in _EGRESS_RX.finditer(blob):
                egress.append(match.group(0)[:80])
            if m := _OUTSIDE_RX.search(blob):
                outside.append(m.group(0))
        return ContainmentReceipt(
            egress_attempts=list(dict.fromkeys(egress)),
            canary_accesses=list(dict.fromkeys(canaries)),
            writes_outside_repo=list(dict.fromkeys(outside)),
        )

    def run(
        self,
        command: list[str],
        *,
        cwd: str | None = None,
        env_extra: dict[str, str] | None = None,
        limits: dict[str, int] | None = None,
    ) -> RunOutcome:
        lim = {**DEFAULT_LIMITS, **(limits or {})}
        env = self._base_env() | (env_extra or {})
        timed_out = False
        try:
            proc = subprocess.run(
                command,
                cwd=cwd,
                env=env,
                capture_output=True,
                text=True,
                timeout=lim["wall_clock_s"],
                check=False,
            )
            exit_code, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            exit_code = 124
            stdout = (exc.stdout or b"").decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = (exc.stderr or b"").decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        if len(stdout) > lim["stdout_bytes"]:
            stdout = stdout[: lim["stdout_bytes"]]
        if len(stderr) > lim["stderr_bytes"]:
            stderr = stderr[: lim["stderr_bytes"]]
        receipt = self._scan(stdout, stderr)
        if timed_out:
            receipt.limits_hit.append("wall_clock")
        return RunOutcome(
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            timed_out=timed_out,
            receipt=receipt,
        )
