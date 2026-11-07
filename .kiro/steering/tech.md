# Technology: Séance

| Layer | Choice | Notes |
|-------|--------|-------|
| Language | Python ≥3.12 via uv | `uv venv --python 3.12` (3.14 works for dev runs) |
| Proof ★ | Hypothesis ≥6.168 | `derandomize=True` everywhere; identical corpora per run |
| Sandbox | Docker SDK ≥7.2 | DummySandbox (subprocess) is the offline default; Docker is the prod backend |
| Verdict | pure-Python rule table | `gate.py`; no I/O, no model, no randomness |
| Signals | OSV + deps.dev + registries | offline fixture provider for demo; live clients behind the same protocol |
| API/UI | FastAPI + SSE | Resurrection Console is a static bundle served by the app |
| Lint/test | ruff + pytest 8.x | `ruff check .` must stay clean; tests are the eval harness |

## Rules for agents

- Keep Zone 3 pure: `models.py`, `gate.py`, `oracle/`, `sandbox/`, `signals/` must not
  import seats, LLM clients, or the network in demo mode.
- All Hypothesis settings pin `derandomize=True`; corpora must be reproducible across
  machines and runs.
- Subprocess runners speak JSON lines; normalize old/candidate outputs with the same
  function — a mismatched normalizer is a false verdict.
- Timestamps UTC. Every workflow step emits events; events drive CLI + SSE + ledger.
- Ruff clean, `pytest` green before any commit that touches `src/`.

## Live vs demo mode

Demo mode (default) = no network, no model credits: fixture signals, scripted seats,
vendored corpses, DummySandbox. Live mode swaps providers behind the same protocols:
FixtureProvider→OsvClient, scripted seats→model-backed seats, DummySandbox→DockerSandbox,
local PR bundle→GitHub MCP write. The gate and the oracle harness never change mode.
