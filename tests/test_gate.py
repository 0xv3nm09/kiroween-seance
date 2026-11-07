"""T-06 — the gate is a pure rule table. No model, no I/O, deterministic."""

from __future__ import annotations

from seance.gate import THETA, pick_survivor, verdict
from seance.models import ContainmentReceipt, Scorecard, Verdict


def card(**kw) -> Scorecard:
    defaults = dict(
        candidate="candidate/x",
        suite_pass=True,
        identical_pct=1.0,
        api_diff=[],
        examples=48,
    )
    defaults.update(kw)
    return Scorecard(**defaults)


def test_safe_to_fork_requires_all_three():
    assert verdict(card()) is Verdict.SAFE_TO_FORK


def test_below_theta_needs_changes():
    assert verdict(card(identical_pct=THETA - 0.001)) is Verdict.NEEDS_CHANGES


def test_at_theta_passes():
    assert verdict(card(identical_pct=THETA)) is Verdict.SAFE_TO_FORK


def test_api_diff_blocks():
    assert verdict(card(api_diff=["removed: def docopt(...)"])) is Verdict.NEEDS_CHANGES


def test_failing_suite_blocks():
    assert verdict(card(suite_pass=False)) is Verdict.NEEDS_CHANGES


def test_containment_violation_is_suspicious_even_if_everything_passes():
    receipt = ContainmentReceipt(canary_accesses=["canary value leaked into process output"])
    assert verdict(card(containment=receipt)) is Verdict.SUSPICIOUS


def test_baseline_broken_is_inconclusive_never_false_safe():
    # E-09's rule: if the oracle no longer reproduces on the corpse, refuse.
    assert verdict(card(baseline_ok=False, identical_pct=1.0)) is Verdict.INCONCLUSIVE


def test_inconclusive_outranks_needs_changes():
    assert verdict(card(baseline_ok=False, suite_pass=False)) is Verdict.INCONCLUSIVE


def test_cve_still_reachable_blocks_even_perfect_numbers():
    # FR-07: 100% identical, clean API — but the payload class still works
    # exactly as under the corpse. The gate refuses: the CVE did not close.
    assert verdict(card(cve_closed=False)) is Verdict.NEEDS_CHANGES


def test_cve_closed_is_compatible_with_safe_to_fork():
    assert verdict(card(cve_closed=True)) is Verdict.SAFE_TO_FORK


def test_cve_not_applicable_when_target_has_no_payload_class():
    assert verdict(card(cve_closed=None)) is Verdict.SAFE_TO_FORK


def test_pick_survivor_prefers_safe_deterministically():
    scorecards = {
        "candidate/b": card(candidate="candidate/b", identical_pct=0.5),
        "candidate/a": card(candidate="candidate/a", identical_pct=0.9),
        "candidate/c": card(candidate="candidate/c"),
    }
    survivor, overall, per = pick_survivor(scorecards)
    assert survivor == "candidate/c"
    assert overall is Verdict.SAFE_TO_FORK
    assert per["candidate/a"] is Verdict.NEEDS_CHANGES


def test_pick_survivor_inconclusive_when_all_uncertain():
    scorecards = {
        "candidate/a": card(candidate="candidate/a", baseline_ok=False),
        "candidate/b": card(candidate="candidate/b", baseline_ok=False),
    }
    survivor, overall, _ = pick_survivor(scorecards)
    assert survivor is None
    assert overall is Verdict.INCONCLUSIVE


def test_pick_survivor_no_survivor_on_needs_changes():
    survivor, overall, _ = pick_survivor(
        {"candidate/a": card(candidate="candidate/a", identical_pct=0.1)}
    )
    assert survivor is None
    assert overall is Verdict.NEEDS_CHANGES
