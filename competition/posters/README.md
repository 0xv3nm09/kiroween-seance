# Posters

Both landscape. A portrait poster was dropped: GitHub's single column crops it
badly, and neither the README nor Devpost gives a tall image room to breathe.

## `seance-banner.png` — the header

4800 × 2000 (2.4:1). The hook, the séance circle, three numbers. Sits at the
top of the root README and works as a social card.

Six fields, chosen to answer what a reader actually wants to know: how much is
at stake, what attack was stopped, what was fixed, how strict the gate is, how
far it reaches, and why the verdict can be trusted.

| Field | Source |
|---|---|
| 63.7M blast radius · 13 packages · 926,432 dependents | `console/seed.json` → `catalog[]` |
| 1 malware refused, live OSV advisory, never executed | `seed.json` runs + `.kiro/settings/mcp.json` |
| 5 open CVEs tracked, closed by differential proof | `seed.json` → `catalog[].cve_ids` |
| 20 → 5 candidates, 15 refused with published reasons | `seed.json` → `runs[].scorecards` |
| 16 use cases proven | `evidence/UC-INDEX.md` |
| 0 model tokens · 120 tests · 11/11 ledgers | `src/seance/gate.py`, `tests/`, `benchmarks/latest.json` |

The incident line names left-pad and xz because the point is not that these
packages are old — it is that a dead dependency is an attack surface.

## `seance-poster-landscape.png` — the judge one-sheet

4800 × 3799. Dense and scannable: what works, how, and the numbers behind it.

| Section | Source |
|---|---|
| Six KPI tiles | `console/seed.json`, `benchmarks/latest.json` |
| 01 · The gate, in rule order, with real hit counts | `src/seance/gate.py` + seed scorecards |
| 02 · Three seats | `src/seance/seats/`, `gate.py`, `sandbox/` |
| 03 · Every verdict recorded | `seed.json` → `runs[]` |
| 04 · Kiro at work | `console/kiro-activity.json` |
| Use-case strip | `evidence/UC-INDEX.md` |

The rule hit counts are a replay, not a transcription: the gate's rule order is
applied to every recorded scorecard and reproduces every stored verdict. R-01
reads 0 because the malicious corpse was refused at the exhume screen and never
reached the gate.

Both carry the refusals on purpose. `mathbox-nonfix` is 100% behaviour-identical
and refused because the CVE class never closed; `chronos` is INCONCLUSIVE
because it changes under observation. A poster showing only successes would
argue against the gate it exists to demonstrate.

Regenerate the numbers before re-exporting if the seed or benchmark is re-run:
`scripts/generate_seed.py`, `scripts/record_benchmarks.py`.
