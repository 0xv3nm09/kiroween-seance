"""Signals — what registries/OSV know about a package (FR-01/02/14).

Zone 3 → 4 boundary. Providers are behind one protocol; demo mode uses
`FixtureProvider` (offline, deterministic), live mode swaps in `OsvClient` +
registry clients without touching seats or the gate.
"""

from __future__ import annotations

from typing import Protocol

from seance.models import ExhumationReport, PackageRef, Signals

__all__ = ["SignalProvider", "ProviderError", "Signals", "ExhumationReport", "PackageRef"]


class SignalProvider(Protocol):
    def lookup(self, ref: PackageRef) -> Signals: ...

    def registry_summary(self, ref: PackageRef) -> dict[str, str]:
        """Human-facing metadata for the Graveyard (latest version, license…)."""


class ProviderError(RuntimeError):
    """Registry/OSV unavailable. The workflow treats this as a hard pause:
    retry, then 'dependency-down' — ships nothing (fail-case catalog)."""
