# Posters

Two, for two jobs. Every figure on both is read out of the repo, not written
for the poster.

## `seance-poster-landscape.png` — the judge one-sheet

4800 × 3440. Dense, technical, scannable: what works, how, and the numbers
behind it. The format judges can read in thirty seconds.

| Section | What it shows | Source |
|---|---|---|
| Six KPI tiles | blast radius, dependents, open CVEs, candidates → survivors, model tokens, engine time | `console/seed.json`, `benchmarks/latest.json` |
| 01 · The gate, in rule order | the six ordered rules with **real hit counts**, replayed over all 20 recorded candidates | `src/seance/gate.py` + `seed.json` scorecards |
| 02 · Three seats | Archaeologist, Surgeon, Coroner, the gate, the sandbox | `src/seance/seats/`, `gate.py`, `sandbox/` |
| 03 · Every verdict recorded | all eight séances, verdict and identical-% | `seed.json` → `runs[]` |
| 04 · Kiro at work | 11 logged events across 3 sessions | `console/kiro-activity.json` |
| Use-case strip | all sixteen | `evidence/UC-INDEX.md` |

The rule hit counts are a replay, not a transcription: the gate's rule order is
applied to every recorded scorecard, and it reproduces every stored verdict.
R-01 reads 0 because the malicious corpse was refused at the exhume screen and
never reached the gate.

## `seance-poster.png` — the title poster

2048 × 3072 portrait. The hook, three headline numbers, and the run table.

---

Both carry the refusals on purpose. `mathbox-nonfix` is 100% behaviour-identical
and refused because the CVE class never closed; `chronos` is INCONCLUSIVE
because it changes under observation. A poster showing only successes would
argue against the gate it exists to demonstrate.

Regenerate the numbers before re-exporting if the seed or the benchmark is
re-run: `scripts/generate_seed.py`, `scripts/record_benchmarks.py`.
