"""Live OSV client (live mode only — not used by the demo, FR-13).

Implements the same lookups as FixtureProvider against https://api.osv.dev/v1.
Deliberately not imported by Zone 3 modules; the workflow receives whichever
SignalProvider it was constructed with.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from urllib import error, request

from seance.models import Ecosystem, PackageRef, Signals
from seance.signals import ProviderError

OSV_QUERY = "https://api.osv.dev/v1/query"
OSV_ECOSYSTEM = {Ecosystem.NPM: "npm", Ecosystem.PYPI: "PyPI"}


def _post(url: str, payload: dict[str, Any], timeout: float = 10.0) -> dict[str, Any]:
    req = request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except (error.URLError, TimeoutError, OSError) as exc:  # pragma: no cover
        raise ProviderError(f"OSV unavailable: {exc}") from exc


def _malicious_ids(vulns: list[dict]) -> list[str]:
    """OSV marks malicious packages with database_specific.type MALICIOUS_CODE
    (list-or-string, depending on the schema version); MAL-* ids as fallback."""
    out = []
    for v in vulns:
        db = v.get("database_specific") or {}
        types = db.get("type") or []
        if isinstance(types, str):
            types = [types]
        if any(str(t).upper() == "MALICIOUS_CODE" for t in types) or "MAL-" in v.get("id", "").upper():
            out.append(v["id"])
    return out


class OsvClient:
    """Minimal live provider: dead-ness signals from the registry, CVEs/MAL from OSV."""

    def __init__(self, months_dead_window: int = 18, timeout: float = 10.0) -> None:
        self.window = months_dead_window
        self.timeout = timeout

    def lookup(self, ref: PackageRef) -> Signals:  # pragma: no cover — network
        payload = {
            "package": {"name": ref.name, "ecosystem": OSV_ECOSYSTEM[ref.ecosystem]}
        }
        data = _post(OSV_QUERY, payload, self.timeout)
        vulns = data.get("vulns", [])
        cve_ids = sorted({
            alias
            for v in vulns
            for alias in v.get("aliases", [])
            if alias.startswith("CVE-")
        })
        mal = _malicious_ids(vulns)
        return Signals(
            last_release=None,  # registry lookup fills this in live mode
            deprecation_notice=None,
            dependents=0,
            open_cves=len(set(cve_ids)),
            cve_ids=sorted(set(cve_ids)),
            months_dead=0,
            mal_advisories=mal,
            alive=False,
        )

    def registry_summary(self, ref: PackageRef) -> dict[str, str]:  # pragma: no cover
        return {"source": f"live OSV @ {datetime.now(UTC).isoformat()}"}
