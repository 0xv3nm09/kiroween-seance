# Results — recorded runs

Every number on this page is read from [`benchmarks/latest.json`](../benchmarks/latest.json), which `scripts/record_benchmarks.py` writes by running the engine live. This document is rendered by `scripts/render_results_md.py` — it is not edited by hand.

Recorded **2026-11-30** · mode `dummy/dummy (offline demo)` · all_ok = **true**

## At a glance

| Metric | Value |
|---|---|
| Recorded runs | 11 |
| Safe to fork | 6 |
| Corpses refused | 1 |
| Consent declined | 1 |
| Ledger chains verified | 11/11 |
| Corpus size per séance | 16 inputs |
| Total benchmark time | 3.94s |

## Every recorded run

| # | Target | Outcome | Verdict | Survivor | Time | Ledger | Sandbox runs |
|---|---|---|---|---|---|---|---|
| 1 | `npm:evil-leftpad` | REFUSED | SUSPICIOUS | — | 0.0s | verified ✓ | 0 |
| 2 | `pypi:docopt` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 0.29s | verified ✓ | 7 |
| 3 | `pypi:docopt` | declined (nothing shipped) | SAFE_TO_FORK | candidate/c | 0.26s | verified ✓ | 7 |
| 4 | `pypi:mathbox` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 0.21s | verified ✓ | 7 |
| 5 | `npm:request` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 1.94s | verified ✓ | 7 |
| 6 | `pypi:docopt` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 0.37s | verified ✓ | 7 |
| 7 | `pypi:mathbox-nonfix` | needs-changes | NEEDS_CHANGES | — | 0.33s | verified ✓ | 13 |
| 8 | `pypi:chronos` | inconclusive | INCONCLUSIVE | — | 0.18s | verified ✓ | 7 |
| 9 | `pypi:mathbox` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 0.18s | verified ✓ | — |
| 10 | `pypi:mathbox-cli` | SAFE_TO_FORK | SAFE_TO_FORK | candidate/c | 0.18s | verified ✓ | — |
| 11 | `watchlist-sweep` | ok | — | — | 0.001s | verified ✓ | 0 |

## What each run shows

- **`npm:evil-leftpad`** · UC-08 — booby-trapped corpse (MAL advisory) — refused before any execution. _Booby-trapped corpse refused on 5 exhume findings — never executed_
- **`pypi:docopt`** · UC-01 — real PyPI sdist, dead since 2014 — revived with proof. _docopt revived at 100.0% identical — the proof decides what ships_
- **`pypi:docopt`** · UC-05 — real PyPI sdist, dead since 2014 — revived with proof. _Proof passed, consent declined — nothing shipped, decline on the ledger_
- **`pypi:mathbox`** · UC-02 — eval() sandbox escape — the vulnerable path closed with proof. _Vulnerable path closed with proof; a 100%-identical non-fix is refused_
- **`npm:request`** · UC-03 — request@2.88.2 on Node 26 — the era shim retired. _request@2.88.2 proven on Node 26 — era shim retired, bytes frozen_
- **`pypi:docopt`** · UC-11 — real PyPI sdist, dead since 2014 — revived with proof. _Blast-radius-ranked target revived — triage to proof in one command_
- **`pypi:mathbox-nonfix`** · UC-13 — . _No safe revival exists from these drafts: one killed below θ, one 100%-identical with the CVE still open — run NEEDS_CHANGES_
- **`pypi:chronos`** · UC-16 — . _The corpse's output embeds the wall clock: the baseline self-check fails and the gate answers INCONCLUSIVE rather than fake a safe_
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

## Known gaps — documented, not hidden

- **`istanbul` is tracked but not revivable yet.** It sits in the yard ranked by its 27.3M monthly-install blast radius, but its harness is not vendored, so no oracle can be distilled — its trace drawer in the console says exactly that.
- **Deeper stacks are supported, not yet proven.** The engine revives 2-node stacks bottom-up (UC-04). 3+ node trees run the same code path, but no real corpse tree of that depth is vendored, so the claim stops where the evidence stops.
- **The mutating API is unauthenticated by design.** Right for the offline demo, wrong for an exposed port. The token gate is roadmap, not shipped — `docs/DEPLOY.md` §3 says so before you expose one.
- **The sandbox falls back honestly.** Without a Docker daemon, containment uses the subprocess backend, and every containment receipt names the backend that actually ran. No receipt claims Docker when Docker wasn't there.

## Re-run it yourself

```bash
uv run python scripts/record_benchmarks.py   # re-records benchmarks/ + evidence/
uv run python scripts/render_results_md.py    # re-renders this page
uv run pytest                                   # 120 tests, offline
```

_Rendered 2026-11-30T07:14:09+00:00 from `benchmarks/latest.json`._
