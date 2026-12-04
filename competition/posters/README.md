# Posters

## `seance-poster.png` — the main project poster

2048 × 3072 (2:3). Every figure on it is read from the repo, not authored:

| On the poster | Source |
|---|---|
| 63.7M blast radius · 13 corpses · 926,432 dependents | `console/seed.json` → `catalog[]` |
| 11 / 11 ledger chains verified · 3.94 s engine time · 16 inputs per séance | `benchmarks/latest.json` → `metrics` |
| 0 model tokens in the verdict | `src/seance/gate.py` imports `models` only |
| The eight recorded séances and their verdicts | `console/seed.json` → `runs[]` |
| 120 tests | `tests/` |

Regenerate the numbers before re-exporting if the seed or the benchmark is
re-run: `scripts/generate_seed.py`, `scripts/record_benchmarks.py`.

The two refusal rows are deliberate. `pypi:mathbox-nonfix` is 100% behaviour-
identical and still refused, because the CVE class did not close; `pypi:chronos`
is INCONCLUSIVE because the corpse changes under observation. A poster that
showed only the successes would argue against the gate it exists to demonstrate.
