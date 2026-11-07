"""The verification gate — Zone 3, pure.

FR-06: the survivor is chosen by a pure rule table over measured results.
The model never casts the vote. This module has no I/O and imports nothing
but the domain models.
"""

from __future__ import annotations

from seance.models import Scorecard, Verdict

THETA = 0.98  # behaviour-identical threshold


def verdict(
    scorecard: Scorecard,
    *,
    theta: float = THETA,
    suspicious: bool = False,
) -> Verdict:
    """Pure function: measured results → one of the four verdicts.

    Rule table (ordered):
      1. Sandbox found malice/egress/canary trip          → SUSPICIOUS
      2. Baseline broken (oracle fails on the old copy)   → INCONCLUSIVE  (never a false "safe")
      3. Build failed                                     → NEEDS_CHANGES
      4. Claimed CVE fix left the vulnerable path open    → NEEDS_CHANGES  (FR-07)
      5. suite PASS ∧ identical ≥ θ ∧ api_diff == 0       → SAFE_TO_FORK
      6. otherwise                                        → NEEDS_CHANGES
    """
    if suspicious or not scorecard.containment.clean:
        return Verdict.SUSPICIOUS
    if not scorecard.baseline_ok:
        # The oracle itself no longer reproduces on the corpse: we cannot tell
        # whether the candidate changed anything. Refuse rather than fake a safe.
        return Verdict.INCONCLUSIVE
    if not scorecard.build_ok:
        return Verdict.NEEDS_CHANGES
    if scorecard.cve_closed is False:
        # FR-07: a candidate that leaves the vulnerable class byte-identical to
        # the corpse has NOT closed the CVE — no matter how clean its numbers.
        return Verdict.NEEDS_CHANGES
    if (
        scorecard.suite_pass
        and scorecard.identical_pct >= theta
        and not scorecard.api_diff
    ):
        return Verdict.SAFE_TO_FORK
    return Verdict.NEEDS_CHANGES


def pick_survivor(
    scorecards: dict[str, Scorecard],
    *,
    theta: float = THETA,
) -> tuple[str | None, Verdict, dict[str, Verdict]]:
    """Select the survivor from all candidate scorecards.

    Returns (survivor_name|None, overall_verdict, per_candidate_verdicts).
    Deterministic: candidates are evaluated in sorted-name order; ties go to the
    lexicographically first SAFE_TO_FORK candidate.
    """
    per: dict[str, Verdict] = {
        name: verdict(sc, theta=theta) for name, sc in sorted(scorecards.items())
    }
    for name, v in per.items():
        if v is Verdict.SAFE_TO_FORK:
            return name, Verdict.SAFE_TO_FORK, per
    if per and all(v is Verdict.INCONCLUSIVE for v in per.values()):
        return None, Verdict.INCONCLUSIVE, per
    return None, Verdict.NEEDS_CHANGES, per
