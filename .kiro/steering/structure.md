# Structure: Séance

```
.kiro/                    ← Kiro assets (spec, steering, hooks, mcp) — REQUIRED at repo root, never gitignored
src/seance/               ← the engine (see spec design.md for the module map)
  models.py gate.py provenance.py events.py
  signals/  sandbox/  oracle/  seats/  crew/
  api.py    cli.py
fixtures/
  packages/<name>/        ← vendored corpses + per-target harness (strategy, runner, candidates/, manifest)
  signals/*.json          ← offline signal fixtures (dead-ness, CVEs, MAL advisories)
  baselines/*.json        ← captured original-suite results per target
console/                  ← the Resurrection Console (static, SSE-driven)
tests/                    ← pytest = the eval harness; test names mirror eval scenarios (E-01…E-09)
runs/                     ← run artifacts (gitignored): ledger, candidate trees, PR bundles
```

Conventions:

- Zone 3 purity: `src/seance/{models,gate,provenance,events}.py`, `oracle/`, `sandbox/`,
  `signals/` never import `seats/` or any LLM/network client.
- Target harnesses are data + small patch modules under `fixtures/packages/` — the engine
  is target-agnostic; adding a corpse means adding a fixture dir, not engine code.
- Tests map 1:1 to the eval scenarios (E-01…E-09); the name of a failing test
  says which scenario broke (`test_e02_sneaky_regression_is_killed`).
- The Console is a static bundle — no build step, no framework, served from `api.py`.
