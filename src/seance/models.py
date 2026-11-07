"""Domain models — Zone 3. Pure dataclasses; no I/O, no model, no seats."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Verdict(StrEnum):
    """The four verdict states."""

    SAFE_TO_FORK = "SAFE_TO_FORK"
    NEEDS_CHANGES = "NEEDS_CHANGES"
    SUSPICIOUS = "SUSPICIOUS"
    INCONCLUSIVE = "INCONCLUSIVE"


class Ecosystem(StrEnum):
    NPM = "npm"
    PYPI = "pypi"


@dataclass(frozen=True)
class PackageRef:
    name: str
    ecosystem: Ecosystem

    def key(self) -> str:
        return f"{self.ecosystem.value}:{self.name}"


@dataclass(frozen=True)
class Signals:
    """What the registries/OSV know about a package (FR-01/02/14)."""

    last_release: str | None  # ISO date of last published version
    deprecation_notice: str | None
    dependents: int
    open_cves: int
    cve_ids: list[str]
    months_dead: int
    mal_advisories: list[str] = field(default_factory=list)
    alive: bool = False

    @property
    def blast_radius(self) -> int:
        """Ranking spine: dependents × open CVEs × months-dead (FR-02)."""
        return self.dependents * self.open_cves * self.months_dead

    def deadness_reason(self) -> str | None:
        """None when provably dead; otherwise the reason intake refuses (FR-01)."""
        if self.alive:
            return "package is alive/maintained within the dead-window"
        if not self.deprecation_notice and self.months_dead < 18:
            return "no abandonment signal and younger than the 18-month dead-window"
        return None


@dataclass(frozen=True)
class ExhumationFinding:
    """One malice/injection/risk finding from the exhume screen (FR-14)."""

    kind: str  # e.g. "osv-mal", "egress-attempt", "canary-read", "outside-write"
    detail: str
    severity: str = "high"  # "high" | "medium" | "info"


@dataclass(frozen=True)
class ExhumationReport:
    ref: PackageRef
    findings: list[ExhumationFinding]

    @property
    def malicious(self) -> bool:
        return any(f.severity == "high" for f in self.findings)


@dataclass(frozen=True)
class OracleSpec:
    """The behaviour oracle extracted from the last published version (FR-03)."""

    corpus_id: str  # deterministic id (hash of inputs) — reproducibility check
    inputs: list[Any]
    old_outputs: list[Any]
    normalizer: str  # which output normalizer was used; candidates must match it


@dataclass(frozen=True)
class Candidate:
    """One revival attempt, materialized into its own tree (FR-04)."""

    name: str  # candidate/a · esm-rewrite
    branch: str
    strategy: str
    claim: str  # what the Surgeon says this candidate does
    tree: str  # filesystem path to the materialized copy


@dataclass(frozen=True)
class ContainmentReceipt:
    """The sandbox's record of what the contained run tried to do."""

    egress_attempts: list[str] = field(default_factory=list)
    canary_accesses: list[str] = field(default_factory=list)
    writes_outside_repo: list[str] = field(default_factory=list)
    limits_hit: list[str] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not (
            self.egress_attempts or self.canary_accesses or self.writes_outside_repo
        )

    def summary(self) -> str:
        if self.clean and not self.limits_hit:
            return "clean · no egress, no canary access, no outside writes"
        parts = []
        if self.egress_attempts:
            parts.append(f"egress×{len(self.egress_attempts)}")
        if self.canary_accesses:
            parts.append(f"canary×{len(self.canary_accesses)}")
        if self.writes_outside_repo:
            parts.append(f"outside-writes×{len(self.writes_outside_repo)}")
        if self.limits_hit:
            parts.append(f"limits:{','.join(self.limits_hit)}")
        return " · ".join(parts)


@dataclass(frozen=True)
class Divergence:
    """One behaviour difference between old and candidate (FR-05/07)."""

    input: Any
    old: Any
    new: Any
    classification: str  # "intended-fix" | "held"


@dataclass(frozen=True)
class Scorecard:
    """Measured results for one candidate (FR-05). Verdict is derived by gate.py."""

    candidate: str
    suite_pass: bool  # baseline/oracle corpus replays clean on the candidate
    identical_pct: float  # 0..1
    api_diff: list[str]  # public-surface changes; target 0
    examples: int
    divergences: list[Divergence] = field(default_factory=list)
    intended_fixes: list[Divergence] = field(default_factory=list)
    containment: ContainmentReceipt = field(default_factory=ContainmentReceipt)
    baseline_ok: bool = True  # oracle corpus still reproduces on the OLD copy (E-09)
    build_ok: bool = True
    cve_closed: bool | None = None  # None = target has no CVE class to close (FR-07)

    notes: str = ""


@dataclass(frozen=True)
class ApprovalToken:
    """Proof of human consent for one external write (FR-10)."""

    run_id: str
    action: str  # e.g. "open-pr-fork"
    granted_by: str
    granted_at: str  # UTC ISO
