# Results — recorded runs

Every number on this page is read from [`benchmarks/latest.json`](../benchmarks/latest.json), which `scripts/record_benchmarks.py` writes by running the engine live. This document is rendered by `scripts/render_results_md.py` — it is not edited by hand.

Recorded **2026-11-23** · mode `dummy/dummy (offline demo)` · all_ok = **true**

## At a glance

| Metric | Value |
|---|---|
| Recorded runs | 9 |
| Safe to fork | 6 |
| Corpses refused | 1 |
| Consent declined | 1 |
| Ledger chains verified | 9/9 |
| Corpus size per séance | 16 inputs |
| Total benchmark time | 5.47s |

## Every recorded run

| # | Target | Outcome | Verdict | Survivor | Time | Ledger | Sandbox runs |
|---|---|---|---|---|---|---|---|
| 1 | `npm:evil-leftpad` | REFUSED | SUSPICIOUS | — | 0.0s | verified ✓ | 0 |
| 2 | `pypi:docopt` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 0.41s | verified ✓ | 7 |
| 3 | `pypi:docopt` | declined (nothing shipped) | SAFE_TO_FORK | candidate/c | 0.4s | verified ✓ | 7 |
| 4 | `pypi:mathbox` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 0.43s | verified ✓ | 7 |
| 5 | `npm:request` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 3.1s | verified ✓ | 7 |
| 6 | `pypi:docopt` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 0.71s | verified ✓ | 7 |
| 7 | `pypi:mathbox` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 0.21s | verified ✓ | — |
| 8 | `pypi:mathbox-cli` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 0.21s | verified ✓ | — |
| 9 | `watchlist-sweep` | ok | — | — | 0.001s | verified ✓ | 0 |

## What each run shows

- **`npm:evil-leftpad`** · UC-08 — booby-trapped corpse (MAL advisory) — refused before any execution. _Booby-trapped corpse refused on 5 exhume findings — never executed_
- **`pypi:docopt`** · UC-01 — real PyPI sdist, dead since 2014 — revived with proof. _docopt revived at 100.0% identical — the proof decides what ships_
- **`pypi:docopt`** · UC-05 — real PyPI sdist, dead since 2014 — revived with proof. _Proof passed, consent declined — nothing shipped, decline on the ledger_
- **`pypi:mathbox`** · UC-02 — eval() sandbox escape — the vulnerable path closed with proof. _Vulnerable path closed with proof; a 100%-identical non-fix is refused_
- **`npm:request`** · UC-03 — request@2.88.2 on Node 26 — the era shim retired. _request@2.88.2 proven on Node 26 — era shim retired, bytes frozen_
- **`pypi:docopt`** · UC-11 — real PyPI sdist, dead since 2014 — revived with proof. _Blast-radius-ranked target revived — triage to proof in one command_
- **`pypi:mathbox`** · UC-04 — eval() sandbox escape — the vulnerable path closed with proof. _mathbox proven before its dependents (inherited fixes flow up)_
- **`pypi:mathbox-cli`** · UC-04 — dead because its dependency died — revived on the proven child. _mathbox-cli proven before its dependents (inherited fixes flow up)_
- **`watchlist-sweep`** · UC-12 — standing-watch sweep over the watchlist. _swept 5 watched deps — 0 newly-dead staged_

## Two catches worth reading twice

Both are property-based-test kills: the candidate still *worked* on every hand-written case, and differed on generated inputs.

| Candidate | What it changed | Identical | Why it died |
|---|---|---|---|
| docopt `candidate/b` | one character in a `repr` separator | 68.8% | output differs on every multi-key result |
| request `candidate/b` | query encoding onto `URLSearchParams` | 50.0% | array params flatten `a[0]=x&a[1]=y` → `a=x&a=y` |
| mathbox `candidate/b` | a `__import__` blacklist, eval kept | 100.0% | the vulnerable path still works — the CVE did not close |

The third row is the important one: a candidate can be *perfectly identical* and still be refused, because identity is not closure.

## Re-run it yourself

```bash
uv run python scripts/record_benchmarks.py   # re-records benchmarks/ + evidence/
uv run python scripts/render_results_md.py    # re-renders this page
uv run pytest                                   # 119 tests, offline
```

_Rendered 2026-11-25T05:36:38+00:00 from `benchmarks/latest.json`._
