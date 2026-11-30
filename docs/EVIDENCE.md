# Evidence — criteria to proof

Every claim a judge could check, mapped to the artifact that proves it. Nothing
on this page is asserted without a link to a runnable command or a committed
file. Companion documents: [`RESULTS.md`](RESULTS.md) for the measured runs,
[`../SYSTEM_CARD.md`](../SYSTEM_CARD.md) for the boundaries.

## The 60-second tour

```bash
git clone <repo> && cd kiroween-seance
uv venv --python 3.12 && uv pip install -e '.[dev]'

uv run pytest                                   # the whole proof suite, offline
uv run seance revive evil-leftpad               # the cold open: refused, never executed
uv run seance revive docopt --yes               # a revival with proof
uv run seance revive request --yes              # a runtime jump, on Node 26
uv run seance serve                             # the console at http://127.0.0.1:8787
```

No network, no API keys, no model credits. Node 26 is needed for the `request`
target only.

## Judging criteria → proof

The five criteria are equally weighted. For each, what Séance shows and where
the proof lives.

| Criterion | What Séance shows | Proof |
|---|---|---|
| **Potential impact** | Dead packages still power critical projects; reviving them safely is a real need with a measurable answer. Six grounded users of one engine. | [`ARCHITECTURE.md`](ARCHITECTURE.md) § the one decision; the home page's "Who this serves" |
| **Technological implementation** | A layered engine with one architecturally-enforced boundary: the gate imports only the dataclasses it reads. Spec → seats → pure verdict. | [`ARCHITECTURE.md`](ARCHITECTURE.md) § module connection map; [`DIAGRAMS.md`](DIAGRAMS.md) §2 |
| **Design** | An eleven-page console where every visible element opens its own evidence. Works live and as a static snapshot. | `console/`; the frames in the [README](../README.md#proof-it-works--real-frames) |
| **Innovation** | The proof is the product. A candidate can be 100% identical and still be refused. | [`RESULTS.md`](RESULTS.md) § two catches worth reading twice |
| **Presentation** | Every demo beat is a real command with real output. | [`RESULTS.md`](RESULTS.md); `scripts/record_benchmarks.py` |

## Requirements → executable proof

All fourteen requirements have a test. This table is the same one on the
console's Stack page.

| FR | Requirement | Proof | Test |
|---|---|---|---|
| 01 | Resolve a target; refuse if alive | `fastify` rejected at intake | `test_intake.py` |
| 02 | Rank by blast radius | deterministic catalog order | `test_signals.py` |
| 03 | Behaviour oracle from the last version | corpus capture + self-check | `test_oracle.py` |
| 04 | ≥3 candidates, isolated trees | three materialised trees | `test_e01_demo_run.py` |
| 05 | Suite, identical %, API diff per candidate | scorecards | `test_e01_demo_run.py` |
| 06 | Pure-code gate picks the survivor | the rule table | `test_gate.py` |
| 07 | CVE closed, isolated by differential PBT | the `mathbox` exorcism | `test_e03_cve_exorcism.py` |
| 08 | Runtime jump with behaviour held | `request` on Node 26 | `test_e04_runtime_jump.py` |
| 09 | Bottom-up stack revival, child first | `mathbox-stack` | `test_e07_graph_revival.py` |
| 10 | No external write without consent | decline proves the negative | `test_e05_consent.py` |
| 11 | Evidence PR: four artifacts | the PR bundle | `test_e01_demo_run.py` |
| 12 | Standing watch stages the transition | alive→dead only | `test_t12_watch.py` |
| 13 | Whole pipeline offline | every test runs offline | the suite |
| 14 | Malice screen refuses pre-execution | `evil-leftpad`, empty log | `test_e08_malware.py` |

## The five claims that matter most

**1 · The verdict cannot be talked past.**
`gate.py`'s internal imports are `from seance.models import …` and nothing else.
Read the file.

**2 · A malicious corpse is never executed.**
Run `uv run seance revive evil-leftpad`. The run directory has no
`executions.jsonl`. `test_e08_malware.py` asserts this on every test run.

**3 · A "harmless" change is caught.**
The `docopt` candidate that changes one character in a `repr` dies at 68.8%.
Open it in the console's Proof Explorer and read the per-input divergence.

**4 · Identity is not closure.**
The `mathbox` blacklist candidate is 100.0% identical and is refused, because
the payload still works. `test_e03_cve_exorcism.py`.

**5 · Nothing ships without a person.**
`test_e05_consent.py` declines consent and asserts no PR exists and no publish
entry is on the ledger. A run with no consent callback configured fails closed.

## What is measured vs. what is fixture

Being precise about this is the point of the project.

| | Real, measured | Fixture, illustrative |
|---|---|---|
| Séance results | every identical %, verdict, divergence, ledger | — |
| Graveyard ranking | the formula, the ordering | dependents / CVE counts / months-dead per package |
| Corpses | `docopt` (real sdist), `request` (real npm tree) | `mathbox`, `mathbox-cli`, `evil-leftpad` (authored fixtures) · `mathbox-nonfix`, `chronos` (authored fixture harnesses for the NEEDS_CHANGES / INCONCLUSIVE records) |

The graveyard's dependents and CVE counts are illustrative numbers that drive
the ranking demo. The console says so under the grid. The revivals themselves
are real measurements on real code.

## Recorded evidence on disk

| Path | What it holds |
|---|---|
| [`../benchmarks/latest.json`](../benchmarks/latest.json) | headline metrics + one row per recorded run |
| [`../evidence/`](../evidence/) | runs summary, stats, health, per-use-case packs |
| [`../competition/runtime-report.md`](../competition/runtime-report.md) | every page, endpoint and flow called against the running app |
| [`../competition/dependency-audit.md`](../competition/dependency-audit.md) | OSV + npm audit + license scan of everything shipped |

## What this evidence does not show

Honesty cuts both ways — the gaps are recorded next to the wins:
[`RESULTS.md → Known gaps`](RESULTS.md#known-gaps--documented-not-hidden)
(istanbul's missing harness, unproven deeper stacks, the deliberately
unauthenticated demo API, the sandbox's honest backend fallback).
