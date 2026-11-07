"""T-12 — the standing watch detects a newly-dead watched dependency and
stages its revival (FR-12, UC-6: resurrection as prevention).

Stateful by design: sweep 1 observes a package ALIVE; the fixture then "dies";
sweep 2 must detect the alive→dead transition, emit the notification event and
write a staged run ticket. A package that was never observed alive is
"still-dead", not "newly-dead" — the transition is the watch's whole point.
"""

from __future__ import annotations

import json

from seance.events import EventBus
from seance.signals.fixtures import FixtureProvider
from seance.watch import StandingWatch

ALIVE_FIXTURE = {
    "name": "mypkg", "ecosystem": "pypi", "latest_version": "1.4.2", "license": "MIT",
    "summary": "A watched dependency.", "last_release": "2026-10-01",
    "deprecation_notice": None, "dependents": 5000, "open_cves": 0, "cve_ids": [],
    "months_dead": 0, "mal_advisories": [], "alive": True,
}
DEAD_FIXTURE = dict(ALIVE_FIXTURE, alive=False, months_dead=26,
                    deprecation_notice="Upstream archived the repo.")


def _watch(tmp_path, fixture_dir, bus=None):
    return StandingWatch(
        FixtureProvider(fixture_dir=fixture_dir),
        state_path=tmp_path / "watch-state.json",
        bus=bus or EventBus(),
        stage_root=tmp_path / "staged",
        watchlist=[{"name": "mypkg", "ecosystem": "pypi"}],
    )


def test_t12_alive_then_dead_transitions_and_stages(tmp_path):
    fixture_dir = tmp_path / "signals"
    fixture_dir.mkdir()
    (fixture_dir / "mypkg.json").write_text(json.dumps(ALIVE_FIXTURE))
    bus = EventBus()
    events: list = []
    bus.subscribe(events.append)

    # sweep 1: alive — nothing staged
    first = _watch(tmp_path, fixture_dir, bus).sweep()
    assert [f.state for f in first.findings] == ["alive"]
    assert first.newly_dead == []
    assert not list((tmp_path / "staged").glob("*.json"))

    # the dependency dies
    (fixture_dir / "mypkg.json").write_text(json.dumps(DEAD_FIXTURE))

    # sweep 2: the transition — staged + notified
    second = _watch(tmp_path, fixture_dir, bus).sweep()
    assert [f.state for f in second.findings] == ["newly-dead"]
    staged = second.newly_dead[0]
    assert staged.staged_run is not None
    ticket = tmp_path / "staged" / f"{staged.staged_run}.json"
    assert ticket.exists(), "a staged run ticket must be written"
    assert json.loads(ticket.read_text())["target"] == "pypi:mypkg"
    kinds = [e.kind for e in events]
    assert "watch.newly-dead" in kinds


def test_t12_already_dead_is_not_newly_dead(tmp_path):
    """A package that was never observed alive is 'still-dead' — staging is
    reserved for the transition, otherwise every sweep re-stages forever."""
    fixture_dir = tmp_path / "signals"
    fixture_dir.mkdir()
    (fixture_dir / "mypkg.json").write_text(json.dumps(DEAD_FIXTURE))

    report = _watch(tmp_path, fixture_dir).sweep()
    assert [f.state for f in report.findings] == ["still-dead"]

    # and the second sweep stays quiet too (state carried across sweeps)
    report2 = _watch(tmp_path, fixture_dir).sweep()
    assert [f.state for f in report2.findings] == ["still-dead"]
    assert report2.newly_dead == []


def test_t12_registry_outage_never_kills_the_watch(tmp_path):
    """The watch survives a dependency-down sweep and doesn't forget its state."""
    from seance.signals import ProviderError

    class FlakyProvider(FixtureProvider):
        def __init__(self, fixture_dir):
            super().__init__(fixture_dir=fixture_dir)
            self.calls = 0

        def lookup(self, ref):
            self.calls += 1
            raise ProviderError("registry timed out")

    fixture_dir = tmp_path / "signals"
    fixture_dir.mkdir()
    (fixture_dir / "mypkg.json").write_text(json.dumps(ALIVE_FIXTURE))
    provider = FlakyProvider(fixture_dir)
    report = _watch(tmp_path, fixture_dir).__class__(
        provider,  # flaky provider
        state_path=tmp_path / "watch-state.json",
        stage_root=tmp_path / "staged",
        watchlist=[{"name": "mypkg", "ecosystem": "pypi"}],
    ).sweep()
    assert report.findings[0].note.startswith("lookup unavailable")
    # and the watch did not record a false state
    state = json.loads((tmp_path / "watch-state.json").read_text())
    assert state["mypkg"] == "unknown"
