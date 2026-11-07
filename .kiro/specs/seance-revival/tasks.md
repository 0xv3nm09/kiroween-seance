# Séance — Tasks

Ordered build checklist. Test IDs reference the eval scenarios (E-01…E-09)
mirrored 1:1 in `tests/`.

## Milestone 1 — offline demo-mode engine (FR-01..06, 10, 11, 13, 14) ✅ done

- [x] Repo scaffold: uv project, src layout, ruff, pytest, MIT license
- [x] `.kiro/` spec + steering + hooks + mcp config
- [x] Core domain: models, pure gate, provenance ledger, event bus
- [x] Signals: fixture provider + offline fixture catalog (incl. `evil-leftpad` MAL)
- [x] Sandbox: DummySandbox (canaries, limits, containment receipt) + DockerSandbox (path translation)
- [x] Vendored corpse: real `docopt 0.6.2` (PyPI sdist, MIT, dead since 2014)
- [x] Oracle: deterministic Hypothesis corpus + batch differential harness
- [x] Seats: scripted Archaeologist / Surgeon / Coroner behind `Seat` protocol
- [x] Crew state machine + ReviveWorkflow (retry budget 2, consent pause)
- [x] CLI: `seance revive` (+ catalog, serve, revive-graph, watch, --json)
- [x] Console: live Resurrection Console over SSE
- [x] Tests: gate units + E-01/E-02/E-05/E-08/E-09

## Milestone 2 — proof depth ✅ done (except FR-08)

- [x] CVE exorcism path (FR-07): `cve_closed` gate rule, allow-listed intended
      fixes, `mathbox` fixture with a real eval() sandbox escape — the gate
      refuses a candidate that is 100% identical because the payload class
      still works (E-03)
- [ ] **FR-08 runtime jump (E-04)** — the remaining gap: needs `request@2.88.2`
      vendored + a Node/fast-check oracle runner (node-sass adds native-build
      risk). Blocked on the JS harness, not the engine — the engine is
      target-agnostic.

## Milestone 3 — agentic breadth ✅ done (except live seats)

- [x] 2-node graph revival bottom-up (FR-09, E-07): `mathbox-stack`; parent's
      oracle stays on the old stack, candidates proven on top of the child's
      PROVEN survivor; inherited intended fixes flow through to the parent PR
- [x] Standing watch (FR-12, T-12): stateful sweeps, alive→dead transition
      detection, staged run tickets, notification events, outage-tolerant
- [x] Registry retry budget (E-06): one retry, then the dependency-down box
- [x] Ecosystem auto-detect: CLI/API route fixture packages without `--eco`
- [ ] Live seats (model-backed Surgeon) behind the same `Seat` protocol; MCP
      github/osv powers enabled for live mode

## Milestone 4 — breadth targets

- [ ] Vendored `request@2.88.2` + JS oracle runner (unlocks FR-08 and the
      highest-blast-radius catalog target)
- [ ] Console: graph tab driven by live graph runs (currently static SVG)
- [ ] DockerSandbox validated end-to-end on a VM backend (demo runs dummy mode)
- [ ] Multi-node graphs (3+) and a CVE-bearing Python corpse with a real
      historical advisory
