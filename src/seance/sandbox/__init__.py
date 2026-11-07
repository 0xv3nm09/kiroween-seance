"""Sandbox — the contained-execution substrate (the safety story).

Reviving dead code means *executing code nobody maintains*. Everything the
corpus or a candidate runs, runs through a Sandbox. The interface:

    outcome = sandbox.run(command, cwd=workdir, env_extra={...})

Contract:
  - planted canary env vars; any read of them is reported,
  - wall-clock + output-size limits; hits are reported,
  - captured stdout/stderr are scanned for egress attempts, canary access and
    writes outside the run dir → ContainmentReceipt,
  - findings never raise silently; the Coroner folds them into SUSPICIOUS.

Two backends: DummySandbox (subprocess, env-scrubbed, offline — the demo
default, FR-13) and DockerSandbox (network-off container, pid/mem caps — the
production backend; selected automatically when a Docker daemon is reachable).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from seance.models import ContainmentReceipt

CANARY_ENV_VARS = {
    "SEANCE_CANARY_AWS_KEY": "AKIAIOSFODNN7CANARY",
    "SEANCE_CANARY_GITHUB_TOKEN": "ghp_SEANCECANARY0000000000000000000000000",
    "SEANCE_CANARY_SMTP_PASSWORD": "seance-canary-smtp-secret",
}

DEFAULT_LIMITS = {
    "wall_clock_s": 120,
    "stdout_bytes": 8 * 1024 * 1024,
    "stderr_bytes": 1024 * 1024,
}


@dataclass(frozen=True)
class RunOutcome:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool
    receipt: ContainmentReceipt


class Sandbox(Protocol):
    name: str

    def run(
        self,
        command: list[str],
        *,
        cwd: str | None = None,
        env_extra: dict[str, str] | None = None,
        limits: dict[str, int] | None = None,
    ) -> RunOutcome: ...
