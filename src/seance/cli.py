"""The operator's CLI (Zone 1).

    seance revive docopt --eco pypi          # full séance, offline demo mode
    seance revive evil-leftpad --eco npm     # booby-trapped corpse → REFUSED
    seance revive fastify --eco npm          # alive → rejected at intake
    seance serve                             # the Resurrection Console
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from seance import __version__
from seance.crew.workflow import ReviveWorkflow
from seance.events import Event
from seance.models import Ecosystem
from seance.sandbox.docker import pick_sandbox
from seance.signals.fixtures import FixtureProvider


def _print_event(ev: Event) -> None:
    icon = {
        "crew.state": "⟡",
        "seat.archaeologist": "᚛",
        "seat.surgeon": "✚",
        "seat.coroner": "⚰",
        "consent.required": "✋",
        "gate.verdict": "⚖",
    }.get(ev.kind, "·")
    print(f"  {icon} [{ev.seat}] {ev.message}")


def _consent_prompt(survivor: str, scorecard) -> bool:
    print(f"\n  ✋ CONSENT REQUIRED — survivor {survivor}")
    print(f"     behaviour identical : {scorecard.identical_pct:.1%} over {scorecard.examples} inputs")
    print(f"     api diff            : {len(scorecard.api_diff)} changes")
    print(f"     containment         : {scorecard.containment.summary()}")
    try:
        answer = input("     Open the evidence PR on the fork? [y/N] ").strip().lower()
    except EOFError:
        return False
    return answer in ("y", "yes")


def _resolve_eco(name: str, requested: str | None, provider: FixtureProvider, *, quiet: bool = False) -> str:
    """Demo footgun guard (review fix): evil-leftpad is npm — with the old
    pypi default, the cold open died at intake instead of at the exhume
    screen. The catalog knows every vendored/fixture package's ecosystem."""
    if requested is not None:
        return requested
    detected = provider.ecosystem_of(name)
    if detected is not None:
        if not quiet:
            print(f"   (ecosystem auto-detected from the graveyard: {detected})")
        return detected
    return Ecosystem.PYPI.value


def cmd_revive(args: argparse.Namespace) -> int:
    provider = FixtureProvider()
    eco = _resolve_eco(args.name, args.eco, provider, quiet=bool(args.json))
    sandbox = pick_sandbox(prefer_docker=False)  # demo mode: offline, deterministic
    consent = None
    if args.yes:
        consent = lambda survivor, card: True  # noqa: E731 — scripted operator
    elif args.decline:
        consent = lambda survivor, card: False  # noqa: E731
    else:
        consent = _consent_prompt

    if not args.json:
        print(f"\n🕯  SÉANCE — reviving {eco}:{args.name}")
        print(f"   sandbox: {sandbox.name} · signals: fixtures (demo mode) · gate: pure code\n")

    workflow = ReviveWorkflow(
        args.name,
        Ecosystem(eco),
        sandbox=sandbox,
        provider=provider,
        consent=consent,
        n_examples=args.examples,
        runs_root=Path(args.runs_dir) if args.runs_dir else None,
    )
    if not args.json:
        workflow.bus.subscribe(_print_event)
    result = workflow.run()

    if args.json:
        print(json.dumps(result.as_dict(), indent=2))
        return 0 if result.status in ("safe-to-fork", "declined") else 1

    print("\n  ⚖  VERDICT")
    print(f"     status  : {result.status}")
    if result.verdict:
        print(f"     verdict : {result.verdict.value}")
    if result.survivor:
        print(f"     survivor: {result.survivor}")
    for name, card in result.scorecards.items():
        print(
            f"     · {name:<12} identical={card.identical_pct:6.1%} "
            f"api_diff={len(card.api_diff)} containment={card.containment.summary()}"
        )
    if result.pr_path:
        print(f"     evidence: {result.pr_path}")
    print(f"     ledger  : {workflow.run_dir / 'ledger.jsonl'} (verified: {workflow.ledger.verify()})")
    return 0 if result.status in ("safe-to-fork", "declined") else 1


def cmd_revive_graph(args: argparse.Namespace) -> int:
    from seance.crew.graph import GraphReviveWorkflow

    sandbox = pick_sandbox(prefer_docker=False)
    consent = (lambda s, c: True) if args.yes else _consent_prompt
    print(f"\n🕯  SÉANCE — reviving the graph {args.graph} bottom-up")

    def tag(ev: Event) -> None:
        print(f"  · [{ev.seat}] {ev.message}")

    graph = GraphReviveWorkflow(
        args.graph,
        sandbox=sandbox,
        consent=consent,
        n_examples=args.examples,
        runs_root=Path(args.runs_dir) if args.runs_dir else None,
    )
    graph.bus.subscribe(tag)
    result = graph.run()
    print("\n  ⚖  GRAPH VERDICT")
    print(f"     status: {result.status}")
    for node in result.nodes:
        survivor = node.survivor or "—"
        print(f"     · {node.ref.name:<14} {node.status:<14} survivor={survivor}")
    return 0 if result.status == "safe-to-fork" else 1


def cmd_watch(args: argparse.Namespace) -> int:
    from seance.watch import WATCHLIST_PATH, StandingWatch

    if args.interval and not args.once:
        print("watch: looping mode arrives with the Crew scheduler; use --once for now")
        return 2
    provider = FixtureProvider()
    state_path = Path(args.runs_dir or "runs") / "watch-state.json"
    watch = StandingWatch(
        provider,
        state_path=state_path,
        stage_root=Path(args.runs_dir or "runs"),
        watchlist=json.loads(WATCHLIST_PATH.read_text())["watch"] if args.watchlist is None
        else json.loads(Path(args.watchlist).read_text())["watch"],
    )
    report = watch.sweep()
    print(f"\n🕯  STANDING WATCH — swept {report.swept_at}")
    for f in report.findings:
        marker = {"newly-dead": "⚑", "still-dead": "·", "alive": "✓"}[f.state]
        extra = f" → staged {f.staged_run}" if f.staged_run else ""
        print(f"  {marker} {f.ecosystem}:{f.name:<16} {f.state:<11} {f.note}{extra}")
    print(f"\n  newly-dead: {len(report.newly_dead)} · staged runs wait in runs/")
    return 0


def cmd_catalog(_args: argparse.Namespace) -> int:
    rows = FixtureProvider().catalog()
    print(f"{'package':<20} {'eco':<5} {'blast radius':>14} {'dependents':>12} {'CVEs':>5} {'dead':>6}  flags")
    for r in rows:
        flags = []
        if r["mal"]:
            flags.append("⚑ MAL")
        if r["vendored"]:
            flags.append("✓ vendored")
        print(
            f"{r['name']:<20} {r['ecosystem']:<5} {r['blast_radius']:>14,} "
            f"{r['dependents']:>12,} {r['open_cves']:>5} {r['months_dead']:>5}m  {' '.join(flags)}"
        )
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from seance import paths
    from seance.api import create_app

    # resolve the runs root here so the API can DISCOVER runs completed by the
    # CLI or a previous boot — not just the ones created through this process
    app = create_app(runs_root=paths.runs_root())
    print(f"🕯  Resurrection Console → http://{args.host}:{args.port}")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="seance",
        description="A Kiro Crew that resurrects dead libraries — with proof.",
    )
    parser.add_argument("--version", action="version", version=f"seance {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    revive = sub.add_parser("revive", help="run the séance on a (vendored) target")
    revive.add_argument("name")
    revive.add_argument("--eco", choices=[e.value for e in Ecosystem], default=None,
                        help="auto-detected from the graveyard when omitted")
    revive.add_argument("--examples", type=int, default=48, help="oracle corpus size")
    revive.add_argument("--yes", action="store_true", help="auto-approve consent (scripted demos)")
    revive.add_argument("--decline", action="store_true", help="auto-decline consent (E-05)")
    revive.add_argument("--runs-dir", default=None)
    revive.add_argument("--json", action="store_true", help="emit the run result as JSON")
    revive.set_defaults(fn=cmd_revive)

    graph = sub.add_parser("revive-graph", help="revive a dependency stack bottom-up (FR-09)")
    graph.add_argument("graph", help="graph name under fixtures/graphs/")
    graph.add_argument("--examples", type=int, default=48)
    graph.add_argument("--yes", action="store_true")
    graph.add_argument("--runs-dir", default=None)
    graph.set_defaults(fn=cmd_revive_graph)

    watch = sub.add_parser("watch", help="sweep the watchlist for newly-dead dependencies (FR-12)")
    watch.add_argument("--once", action="store_true", help="single sweep (looping arrives with the scheduler)")
    watch.add_argument("--interval", type=int, default=0, help="seconds between sweeps (looping mode)")
    watch.add_argument("--watchlist", default=None, help="path to a watchlist JSON (default: fixtures/watchlist.json)")
    watch.add_argument("--runs-dir", default=None)
    watch.set_defaults(fn=cmd_watch)

    catalog = sub.add_parser("catalog", help="list known corpses ranked by blast radius")
    catalog.set_defaults(fn=cmd_catalog)

    serve = sub.add_parser("serve", help="serve the Resurrection Console + SSE API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8787)
    serve.set_defaults(fn=cmd_serve)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
