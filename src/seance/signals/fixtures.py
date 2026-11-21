"""Offline fixture provider — demo mode (FR-13).

Loads deterministic signal fixtures from fixtures/signals/*.json. These stand in
for npm/PyPI/OSV/deps.dev lookups so the whole pipeline runs with zero network
and zero credits.
"""

from __future__ import annotations

import json
from pathlib import Path

from seance.models import Ecosystem, PackageRef, Signals
from seance.signals import ProviderError

FIXTURE_DIR = Path(__file__).resolve().parents[3] / "fixtures" / "signals"


class FixtureProvider:
    def __init__(self, fixture_dir: Path = FIXTURE_DIR) -> None:
        self.dir = fixture_dir

    def _load(self, ref: PackageRef) -> dict:
        path = self.dir / f"{ref.name}.json"
        if not path.exists():
            raise ProviderError(
                f"no fixture for {ref.key()} — demo mode only knows vendored packages"
            )
        return json.loads(path.read_text())

    def lookup(self, ref: PackageRef) -> Signals:
        data = self._load(ref)
        eco = Ecosystem(data["ecosystem"])
        if eco is not ref.ecosystem:
            raise ProviderError(
                f"{ref.name} is a {eco.value} package, not {ref.ecosystem.value}"
            )
        return Signals(
            last_release=data["last_release"],
            deprecation_notice=data.get("deprecation_notice"),
            dependents=data["dependents"],
            open_cves=data["open_cves"],
            cve_ids=list(data.get("cve_ids", [])),
            months_dead=data["months_dead"],
            mal_advisories=list(data.get("mal_advisories", [])),
            alive=data.get("alive", False),
        )

    def registry_summary(self, ref: PackageRef) -> dict[str, str]:
        data = self._load(ref)
        return {
            "latest_version": data.get("latest_version", "unknown"),
            "license": data.get("license", "unknown"),
            "summary": data.get("summary", ""),
            "source": "fixtures (demo mode)",
        }

    def ecosystem_of(self, name: str) -> str | None:
        """The catalog knows every fixture's ecosystem — callers use this to
        auto-route `seance revive <name>` when --eco is omitted, so the demo's
        cold open never misfires on a default."""
        for path in sorted(self.dir.glob("*.json")):
            data = json.loads(path.read_text())
            if data["name"] == name:
                return data["ecosystem"]
        return None

    def catalog(self) -> list[dict]:
        """All known corpses, ranked by blast radius (FR-02) — for the Graveyard."""
        rows = []
        for path in sorted(self.dir.glob("*.json")):
            data = json.loads(path.read_text())
            signals = Signals(
                last_release=data["last_release"],
                deprecation_notice=data.get("deprecation_notice"),
                dependents=data["dependents"],
                open_cves=data["open_cves"],
                cve_ids=list(data.get("cve_ids", [])),
                months_dead=data["months_dead"],
                mal_advisories=list(data.get("mal_advisories", [])),
                alive=data.get("alive", False),
            )
            rows.append(
                {
                    "name": data["name"],
                    "ecosystem": data["ecosystem"],
                    "blast_radius": signals.blast_radius,
                    "dependents": signals.dependents,
                    "open_cves": signals.open_cves,
                    "cve_ids": list(data.get("cve_ids", [])),
                    "months_dead": signals.months_dead,
                    "last_release": signals.last_release,
                    "summary": data.get("summary", ""),
                    "deprecation_notice": data.get("deprecation_notice"),
                    "alive": signals.alive,
                    "mal": bool(signals.mal_advisories),
                    "mal_advisories": list(data.get("mal_advisories", [])),
                    "vendored": (Path(__file__).resolve().parents[3] / "fixtures" / "packages" / data["name"]).exists(),
                }
            )
        rows.sort(key=lambda r: (r["blast_radius"], r["dependents"], r["months_dead"]), reverse=True)
        return rows
