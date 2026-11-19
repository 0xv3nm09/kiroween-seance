"""Crew orchestration — workflows driven over the state machine.

ReviveWorkflow is the UC-1 happy path plus every unhappy branch: intake refusal,
exhumation refusal, dependency-down, gate retry budget, consent gate, honest
shelving. Every hop emits events and stamps the hash-chained ledger; nothing is
published without an approval token (FR-10), and the publish writes an evidence
bundle that carries the four artifacts (FR-11).
"""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from seance.crew.machine import State, transition
from seance.events import Event, EventBus
from seance.exhume import exhume
from seance.gate import pick_survivor
from seance.models import (
    Ecosystem,
    PackageRef,
    Scorecard,
    Signals,
    Verdict,
)
from seance.oracle.differential import Harness, load_harness
from seance.provenance import Ledger, approval_token
from seance.seats.archaeologist import Archaeologist
from seance.seats.coroner import Coroner
from seance.seats.surgeon import Surgeon
from seance.signals import ProviderError, SignalProvider
from seance.signals.fixtures import FixtureProvider

MAX_GATE_RETRIES = 2  # pipeline contract: retry budget 2

ConsentCallback = Callable[[str, Scorecard], bool]


@dataclass
class RunResult:
    run_id: str
    ref: PackageRef
    status: str  # "safe-to-fork" | "needs-changes" | "inconclusive" | "refused" | "rejected" | "declined" | "unavailable"
    verdict: Verdict | None
    survivor: str | None
    scorecards: dict[str, Scorecard] = field(default_factory=dict)
    pr_path: Path | None = None
    run_dir: Path | None = None
    note: str = ""  # why the run ended this way — refusals carry their findings

    def as_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "target": self.ref.key(),
            "status": self.status,
            "verdict": self.verdict.value if self.verdict else None,
            "survivor": self.survivor,
            "scorecards": {k: v.identical_pct for k, v in self.scorecards.items()},
            "pr": str(self.pr_path) if self.pr_path else None,
            "note": self.note,
        }


class AuditedSandbox:
    """Wraps the sandbox; logs every contained execution to the run dir.

    The exhumation-refusal guarantee (FR-14, E-08) is checkable: a refused
    target produces an EMPTY execution log — it was never run.
    """

    def __init__(self, inner: Any, log_path: Path) -> None:  # noqa: ANN401
        self._inner = inner
        self.log_path = log_path
        self.name = inner.name

    def run(self, command: list[str], **kwargs: Any) -> Any:  # noqa: ANN401
        entry = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds"),
            "backend": self._inner.name,
            "command": [str(c) for c in command],
        }
        outcome = self._inner.run(command, **kwargs)
        entry["exit_code"] = outcome.exit_code
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")
        return outcome


class ReviveWorkflow:
    """UC-1: tombstone → crew → scorecard → consent → evidence PR."""

    def __init__(
        self,
        name: str,
        ecosystem: Ecosystem,
        *,
        sandbox: Any,  # noqa: ANN401
        provider: SignalProvider | None = None,
        bus: EventBus | None = None,
        runs_root: Path | None = None,
        consent: ConsentCallback | None = None,
        n_examples: int = 48,
        fixture_root: Path | None = None,
        run_id: str | None = None,
        dep_env: dict[str, str] | None = None,
        oracle_dep_env: dict[str, str] | None = None,
    ) -> None:
        self.ref = PackageRef(name=name, ecosystem=ecosystem)
        self.sandbox = sandbox
        self.provider = provider or FixtureProvider()
        self.bus = bus or EventBus()
        root = runs_root or Path(__file__).resolve().parents[3] / "runs"
        self.run_id = run_id or f"{name}-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
        self.run_dir = root / self.run_id
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.ledger = Ledger.for_run(self.run_dir)
        self.consent = consent
        self.n_examples = n_examples
        # FR-09: for graph nodes, env vars pointing runners at dependency trees.
        # dep_env = the stack the candidates will ship on (revived ancestors);
        # oracle_dep_env = the stack the last published version ran on (corpse
        # ancestors) — the oracle and the baseline self-check live there.
        self.dep_env = dict(dep_env or {})
        self.oracle_dep_env = dict(oracle_dep_env) if oracle_dep_env else self.dep_env
        self.fixture_root = (
            fixture_root
            or Path(__file__).resolve().parents[3] / "fixtures" / "packages"
        )
        self.state = State.INTAKE
        self.result: RunResult | None = None

    # ------------------------------------------------------------------ plumbing

    def _go(self, nxt: State, message: str, **data: Any) -> None:
        transition(self.state, nxt)
        self.state = nxt
        self.bus.emit(
            Event(run_id=self.run_id, kind="crew.state", seat="control-plane",
                  message=message, data={"state": nxt.value, **data})
        )
        self.ledger.append("crew.state", "control-plane", {"state": nxt.value, "note": message, **data})

    def _harness(self) -> Harness:
        harness_dir = self.fixture_root / self.ref.name
        return load_harness(harness_dir)

    def _lookup_with_retry(self) -> Signals:
        """E-06: registry/OSV timeout → one retry → then the dependency-down box.
        The retry and the give-up are both on the ledger."""
        last: ProviderError | None = None
        for attempt in (1, 2):
            try:
                return self.provider.lookup(self.ref)
            except ProviderError as exc:
                last = exc
                if attempt == 1:
                    self.ledger.append(
                        "dependency.retry", "control-plane",
                        {"error": str(exc), "attempt": 1, "budget": "2"},
                    )
                    time.sleep(0.2)
        assert last is not None
        raise last

    # ------------------------------------------------------------------ the séance

    def run(self) -> RunResult:
        try:
            return self._run()
        except ProviderError as exc:
            # The dependency-down box: registry/OSV timeout → retry → unavailable.
            # The pipeline pauses and ships nothing (fail-case catalog, E-06).
            self.ledger.append("dependency.down", "control-plane", {"error": str(exc)})
            self._go(State.UNAVAILABLE, f"signal provider unavailable — shipping nothing: {exc}")
            self._finish("unavailable", None, None,
                         note=f"registry/OSV unavailable after the retry budget: {exc}")
            return self.result  # type: ignore[return-value]

    def _run(self) -> RunResult:
        # ---- INTAKE (FR-01/02) ------------------------------------------------
        signals = self._lookup_with_retry()
        self.ledger.append(
            "intake.signals", "archaeologist",
            {"target": self.ref.key(), "blast_radius": signals.blast_radius,
             "dependents": signals.dependents, "open_cves": signals.open_cves,
             "months_dead": signals.months_dead, "mal": signals.mal_advisories},
        )
        if signals.mal_advisories:
            # A booby-trapped "resurrection" pretending to be fresh skips the
            # deadness refusal on purpose: it gets the autopsy (the exhume screen runs on
            # exhume runs on every intake), and the autopsy is worse for it.
            self.ledger.append(
                "intake.flagged", "control-plane",
                {"mal": signals.mal_advisories,
                 "note": "MAL advisory attached — straight to the exhume screen"},
            )
            self._go(State.EXHUME,
                     f"{self.ref.key()} arrives flagged ({', '.join(signals.mal_advisories)}) — "
                     f"screening before anything else.")
        else:
            reason = signals.deadness_reason()
            if reason:
                self.ledger.append("intake.rejected", "control-plane", {"reason": reason})
                self._go(State.REJECT, f"{self.ref.key()} refused at intake: {reason}")
                self._finish("rejected", None, None, note=reason)
                return self.result  # type: ignore[return-value]
            self._go(
                State.EXHUME,
                f"{self.ref.key()} confirmed dead ({signals.months_dead} months, "
                f"blast radius {signals.blast_radius:,}) — opening the coffin.",
                blast_radius=signals.blast_radius,
            )

        # ---- EXHUME (FR-14) ---------------------------------------------------
        package_dir = self.fixture_root / self.ref.name
        report = exhume(self.ref, signals, package_dir)
        self.ledger.append(
            "exhume.findings", "control-plane",
            {"findings": [f"{f.kind}:{f.severity}:{f.detail[:120]}" for f in report.findings]},
        )
        if report.malicious:
            for f in report.findings:
                self.ledger.append("exhume.finding", "control-plane",
                                   {"kind": f.kind, "severity": f.severity, "detail": f.detail})
            self.ledger.append("exhume.refused", "control-plane",
                               {"note": "malicious corpse — never executed, no séance"})
            self._go(
                State.REFUSE,
                f"REFUSED — {self.ref.key()} is booby-trapped "
                f"({len(report.findings)} findings). The corpse was never executed.",
                findings=[f"{f.kind}:{f.severity}" for f in report.findings],
            )
            self._finish(
                "refused", Verdict.SUSPICIOUS, None,
                note=(f"{len(report.findings)} exhume findings: "
                      + ", ".join(sorted({f.kind for f in report.findings}))
                      + " — the corpse was never executed (empty sandbox log)"),
            )
            return self.result  # type: ignore[return-value]
        self._go(State.EXCAVATE, f"Exhumation clean — {self.ref.key()} is safe to approach.")
        harness = self._harness()

        # ---- EXCAVATE (FR-03) -------------------------------------------------
        audited = AuditedSandbox(self.sandbox, self.run_dir / "executions.jsonl")
        archaeologist = Archaeologist(self.bus, self.run_id)
        excavation = archaeologist.excavate(
            self.ref, signals, harness, audited, self.n_examples,
            dep_env=self.oracle_dep_env or None,
        )

        # ---- OPERATE → PROVE → GATE (FR-04/05/06) ------------------------------
        surgeon = Surgeon(self.bus, self.run_id)
        coroner = Coroner(self.bus, self.run_id)
        round_no = 0
        while True:
            round_no += 1
            self._go(State.OPERATE, f"The Surgeon operates (round {round_no}).")
            plan = surgeon.operate(harness.corpse_dir, harness, self.run_dir, round_no)
            self._go(State.PROVE, "The Coroner proves each candidate in its own sandbox.")
            scorecards = coroner.prove(
                excavation.oracle, plan.candidates, harness.corpse_dir,
                harness, audited, self.run_dir,
                dep_env=self.dep_env or None, baseline_env=self.oracle_dep_env or None,
            )
            for name, card in scorecards.items():
                self.ledger.append(
                    "coroner.scorecard", "coroner",
                    {"candidate": name, "identical_pct": card.identical_pct,
                     "api_diff": len(card.api_diff), "examples": card.examples,
                     "containment": card.containment.summary(),
                     "baseline_ok": card.baseline_ok, "build_ok": card.build_ok},
                )
            self._go(State.GATE, "The gate computes the verdict — pure code, no model.")
            survivor, overall, per = pick_survivor(scorecards)
            for name, v in per.items():
                self.ledger.append("gate.verdict", "gate",
                                   {"candidate": name, "verdict": v.value})
            if survivor:
                self.ledger.append(
                    "gate.survivor", "gate",
                    {"survivor": survivor, "verdict": overall.value},
                )
                self._go(
                    State.CONSENT,
                    f"Survivor: {survivor} — verdict {overall.value}. "
                    f"Awaiting human consent before any external write.",
                    survivor=survivor,
                )
                break
            if round_no <= MAX_GATE_RETRIES and any(
                v is Verdict.NEEDS_CHANGES for v in per.values()
            ):
                # note only: the loop head performs the legal GATE→OPERATE hop
                self.bus.emit(
                    Event(run_id=self.run_id, kind="crew.state", seat="control-plane",
                          message=f"No survivor (round {round_no}) — retry budget "
                                  f"{MAX_GATE_RETRIES - round_no + 1} left.",
                          data={"state": State.GATE.value, "retry": round_no})
                )
                self.ledger.append("gate.retry", "gate", {"round": round_no})
                continue
            self.ledger.append(
                "gate.shelved", "gate",
                {"verdict": overall.value,
                 "note": "no candidate passed the proof — honest shelve, not a fake"},
            )
            self._go(
                State.SHELVE,
                f"No candidate proved safe ({overall.value}) — shelved with the "
                f"divergences on record. Honest failure, no fake survivor.",
            )
            self._finish(
                "inconclusive" if overall is Verdict.INCONCLUSIVE else "needs-changes",
                overall, None, scorecards,
                note=("no candidate proved safe — " + "; ".join(
                    f"{n}: {v.value}" for n, v in per.items())) + ". Shelved honestly, divergences on record.",
            )
            return self.result  # type: ignore[return-value]

        # ---- CONSENT (FR-10) ---------------------------------------------------
        approved, token = self._ask_consent(survivor, scorecards[survivor])
        if not approved:
            self.ledger.append(
                "consent.denied", "operator",
                {"survivor": survivor, "note": "no external write performed"},
            )
            self._go(State.SHELVE, "Consent declined — nothing ships. Decline logged.")
            self._finish("declined", Verdict.SAFE_TO_FORK, survivor, scorecards,
                         note="the proof passed, but consent was declined — no external write, no PR")
            return self.result  # type: ignore[return-value]

        # ---- PUBLISH (FR-11) ---------------------------------------------------
        self._go(State.PUBLISH, f"Approved ({token['token'][:12]}…) — writing the evidence bundle.")
        survivor_cand = next(c for c in plan.candidates if c.name == survivor)
        pr_path = _write_evidence_bundle(
            self.run_dir, self.ref, survivor, survivor_cand.strategy,
            scorecards[survivor], signals, token, self.ledger, harness,
        )
        self.ledger.append(
            "publish.evidence-pr", "gate",
            {"path": str(pr_path), "survivor": survivor,
             "note": "demo mode: local evidence bundle; live mode: GitHub MCP write on the fork"},
        )
        self._go(State.DONE, f"Evidence PR drafted at {pr_path}. The séance is closed.")
        self._finish("safe-to-fork", Verdict.SAFE_TO_FORK, survivor, scorecards, pr_path,
                     note=f"survivor {survivor} — proof passed; evidence PR drafted")
        return self.result  # type: ignore[return-value]

    def _ask_consent(self, survivor: str, scorecard: Scorecard) -> tuple[bool, dict]:
        if self.consent is None:
            # interactive default: the CLI prompts; headless runs must pass a callback
            raise RuntimeError(
                "no consent callback configured — refusing to proceed (FR-10)"
            )
        approved = self.consent(survivor, scorecard)
        token = approval_token(self.run_id, "open-pr-fork")
        self.ledger.append(
            "consent.granted" if approved else "consent.requested",
            "operator",
            {"survivor": survivor, "token": token["token"] if approved else None},
        )
        return approved, token

    def _finish(
        self,
        status: str,
        verdict: Verdict | None,
        survivor: str | None,
        scorecards: dict[str, Scorecard] | None = None,
        pr_path: Path | None = None,
        note: str = "",
    ) -> None:
        self.result = RunResult(
            run_id=self.run_id, ref=self.ref, status=status, verdict=verdict,
            survivor=survivor, scorecards=scorecards or {}, pr_path=pr_path,
            run_dir=self.run_dir, note=note,
        )


# --------------------------------------------------------------------- publish


def _fmt_divergence(div: Any) -> str:
    old = json.dumps(div.old, sort_keys=True)[:160]
    new = json.dumps(div.new, sort_keys=True)[:160] if div.new is not None else "—"
    return f"| `{str(div.input)[:80]}` | `{old}` | `{new}` | {div.classification} |"


def _write_evidence_bundle(
    run_dir: Path,
    ref: PackageRef,
    survivor: str,
    survivor_strategy: str,
    scorecard: Scorecard,
    signals: Signals,
    token: dict[str, Any],
    ledger: Ledger,
    harness: Harness,
) -> Path:
    """FR-11: the evidence-carrying PR. Demo mode writes it locally; live mode
    opens it on the fork via the GitHub MCP — body identical, token required."""
    pr_dir = run_dir / "pr"
    pr_dir.mkdir(parents=True, exist_ok=True)
    divergences = scorecard.divergences or []
    table = "\n".join(_fmt_divergence(d) for d in divergences[:8]) or "| — | — | — | — |"
    intended = "\n".join(_fmt_divergence(d) for d in scorecard.intended_fixes[:8]) or "_none_"
    if scorecard.cve_closed is None:
        cve_row = "| Known CVEs | not exercised by this run's payload class |"
    elif scorecard.cve_closed:
        cve_row = "| Vulnerable path (CVE) | **CLOSED** — no payload behaves as before (differential proof) |"
    else:
        cve_row = "| Vulnerable path (CVE) | **STILL REACHABLE** — gate refused |"
    lines = [
        f"# Resurrection PR — {ref.key()}",
        "",
        f"> **Verdict: {Verdict.SAFE_TO_FORK.value}** — computed by the pure-code gate, "
        "not by a model and not by a human.",
        "",
        "## Resurrection scorecard",
        "",
        "| Check | Result |",
        "|---|---|",
        f"| Original-suite / baseline self-check | {'PASS' if scorecard.suite_pass else 'FAIL'} |",
        f"| Behaviour identical | {scorecard.identical_pct:.1%} over {scorecard.examples} generated inputs |",
        f"| Public API changes | {len(scorecard.api_diff)} (target 0) |",
        cve_row,
        f"| Containment | {scorecard.containment.summary()} |",
        f"| Candidate | {survivor} · {survivor_strategy} |",
        "",
        "## Divergence table — behaviour found changed (all HELD ⇒ reverted)",
        "",
        "| input | old | new (candidate) | classification |",
        "|---|---|---|---|",
        table,
        "",
        "### Allow-listed intended fixes",
        "",
        intended,
        "",
        "## Containment receipt",
        "",
        "```",
        "backend: dummy (subprocess, scrubbed env, canaries planted)",
        f"egress attempts: {scorecard.containment.egress_attempts or 'none'}",
        f"canary accesses: {scorecard.containment.canary_accesses or 'none'}",
        f"writes outside repo: {scorecard.containment.writes_outside_repo or 'none'}",
        f"limits hit: {scorecard.containment.limits_hit or 'none'}",
        "```",
        "",
        "## Provenance (hash-chained ledger, tail)",
        "",
        "```",
        *[f"{e['seq']:>3} {e['ts']} {e['kind']:<22} {e['actor']}" for e in ledger.excerpt(14)],
        "```",
        "",
        f"Approval token: `{token['token']}` (granted by {token['granted_by']} "
        f"at {token['granted_at']}) — FR-10: no external write without this.",
        "",
        "---",
        "*Generated by Séance — the proof decides what ships.*",
    ]
    pr_path = pr_dir / "PULL_REQUEST.md"
    pr_path.write_text("\n".join(lines))
    return pr_path
