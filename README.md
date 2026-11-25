# Séance — proof-carrying resurrection for dead open-source libraries

**A Kiro Crew that resurrects dead open-source libraries — and ships each
revival with machine-generated proof that behaviour is preserved.** The proof,
not a human and not the model, decides what ships. Booby-trapped corpses are
refused on the slab.

Kiroween 2026 · Category **Resurrection** · MIT · Python 3.12 + Node 26 ·
[SYSTEM_CARD.md](SYSTEM_CARD.md) · [docs/RESULTS.md](docs/RESULTS.md)

---

## The idea, precisely

Abandoned packages still power critical projects. Séance mines the **last
published version** of a dead library for a behaviour oracle, builds **three
candidate revivals** in isolated sandboxes, replays a deterministic
property-based corpus against every candidate — and a strict gate accepts only
a candidate with **zero observable divergence**, refusing compromised packages
before execution.

Nothing is claimed that isn't measured. The achievements table on the home
page, the results below, and every verdict in the console are read from real
runs; anything that is fixture data is labelled as such.

## See it four ways

**1 · Live deployment — the full product:** goes live at the flip. One command
on any VM (see [`docs/DEPLOY.md`](docs/DEPLOY.md) §3): the console at port 8787
with live séances, streamed over SSE, parked at the consent gate until a human
approves.

**2 · Recorded runs — GitHub Pages, zero backend:** once the repo is public and
Pages is enabled (Settings → Pages → Source → GitHub Actions), the console also
serves at `https://0xv3nm09.github.io/kiroween-seance/` as a **read-only
snapshot** of real recorded runs — graveyard, proof explorer, trace drawers —
with a banner explaining that séances need the engine. The snapshot is
[`console/seed.json`](console/seed.json), committed from real runs. The
workflow ([`.github/workflows/pages.yml`](.github/workflows/pages.yml))
activates by itself once the repo is public.

**3 · Re-deploy anywhere — one container:** `docker build -t seance .` &&
`docker run --rm -p 8787:8787 seance`. The build fails unless two real séances
pass inside the image. Verified on arm64; x86-64 covered by the same
Dockerfile. Details: [`docs/DEPLOY.md`](docs/DEPLOY.md) §4.

**4 · Localhost — zero keys, zero cloud:** the [Quick start](#quick-start-demo-mode--fully-offline-no-credits-fr-13)
below. The entire engine runs offline — fixture signals, scripted seats,
subprocess sandbox, committed corpses.

## Quick start (demo mode — fully offline, no credits, FR-13)

```bash
uv venv --python 3.12 && uv pip install -e '.[dev]'

uv run pytest                                   # 119 tests, offline
uv run seance revive evil-leftpad               # the cold open: refused
uv run seance revive docopt --yes               # a revival with proof
uv run seance revive request --yes              # a runtime jump, on Node 26
uv run seance revive mathbox --yes              # a CVE exorcised with proof
uv run seance revive-graph mathbox-stack --yes  # a stack, bottom-up
uv run seance watch --once                      # the standing watch
uv run seance serve                             # the console → :8787
```

Requirements: `uv`, Python 3.12 (fetched automatically), and **Node 26** for the
`request` target only.

## Results — the recorded runs (Nov 2026)

Generated from live executions — see
[`docs/RESULTS.md`](docs/RESULTS.md) for the full table rendered from
[`benchmarks/latest.json`](benchmarks/latest.json).

| Target | Outcome | Detail |
|---|---|---|
| `evil-leftpad` | **REFUSED** · SUSPICIOUS | 5 exhume findings; execution log empty |
| `docopt` (dead 149 mo) | **SAFE_TO_FORK** | survivor 100.0% identical · 0 API diff |
| docopt `candidate/b` | **killed at 68.8%** | 1-char repr "fix" — caught by PBT |
| `request` (Node 26) | **SAFE_TO_FORK** | era shim retired (4 sites) · bytes frozen |
| request `candidate/b` | **killed at 50.0%** | array params silently flattened |
| `mathbox` CVE | **CLOSED by proof** | a 100%-identical non-fix is refused |
| `mathbox-stack` | **SAFE_TO_FORK ×2** | child proven before parent; fix inherited |
| consent declined | nothing shipped | decline logged, no PR (E-05) |
| watch sweep | transitions staged | newly-dead only; outage-tolerant |

**9/9 ledger chains verified** · 119 tests · 44/44 runtime checks ·
0 vulnerabilities in our own dependencies (OSV-scanned —
[audit](competition/dependency-audit.md)).

## Inside the console — the surfaces that carry data

Six screens, each holding data that matters. All live at
`http://127.0.0.1:8787` while the engine runs; the same pages degrade honestly
to a recorded-runs snapshot on GitHub Pages.

### 1 · The Séance — live, parked at the consent gate

![Live console: the request séance streamed to SAFE_TO_FORK and parked at the consent gate](docs/screenshots/live-console-consent-gate.png)

The crew streaming live: oracle captured, three candidates materialised,
scorecards measured — then the run **stops and waits for a person**. Approve
and the evidence PR is written; decline and nothing ships. The feed lines are
the run's own events, not a script.

### 2 · Graveyard Grid — every corpse, ranked

![Graveyard grid: eleven corpses ranked by blast radius, filters and CSV export](docs/screenshots/graveyard-grid.png)

The triage view: all eleven targets ranked by **blast radius**
(dependents × open CVEs × months dead). Filter by ecosystem or kind, export
CSV, open any row's full signal record in a trace drawer — and one click takes
a vendored corpse straight to its séance.

### 3 · Proof Explorer — the divergence, per input

![Proof Explorer: candidate cards with gate-rule replay and held divergences](docs/screenshots/proof-explorer-divergences.png)

This kills the "is it just Dependabot?" question. Every candidate's scorecard
with **which gate rule fired and why**, replayed from measured values; below,
the divergences split **intended-fix vs HELD** — each row is one generated
input, old observation vs candidate observation.

### 4 · Security Board — a CVE closed by proof

![Security board: four CVEs, one closed by proof, others marked as the worklist](docs/screenshots/security-board.png)

The security engineer's view: every CVE across the graveyard, weighted by
blast radius, with an honest state per row — `CLOSED by proof` only where the
differential run proved the vulnerable path changed and nothing else did.
Open rows are the worklist.

### 5 · The Mausoleum — the wall of proven revivals

![Mausoleum: four proven revivals with grades and receipts](docs/screenshots/mausoleum-wall.png)

Every card is a real revival with its receipt: grade, identical-%, what was
closed, containment summary — each opening its full evidence pack. The seed of
the public-registry idea (UC-15): a trust record the ecosystem builds on.

### 6 · Fleet Watch — resurrection as prevention

![Fleet watch: the lockfile view with alive and still-dead states](docs/screenshots/fleet-watch-sweep.png)

The standing watch swept this dependency list for real: `alive` rows are the
control, `still-dead` rows are known corpses carried in state, and a
`newly-dead` row would mean the watch caught the transition and **staged the
revival before the next CVE lands**.

## How it works

Four zones with hard trust boundaries; deterministic code owns the verdict.

- **Zones, data flow, module connection map** —
  [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). The map is extracted from the
  real imports; it shows `gate.py` importing only the dataclasses it reads —
  the verdict cannot be talked past.
- **Diagrams** — [`docs/DIAGRAMS.md`](docs/DIAGRAMS.md): ten Mermaid diagrams
  (trust zones, module map, end-to-end sequence, the refusal path, the crew
  state machine, the gate's rule table, the oracle loop, stack revival, the
  watch, the sandbox contract), each naming the module that owns it.
- **The gate's rule** — `suite = PASS ∧ identical ≥ 0.98 ∧ api-diff = 0`,
  ordered so a broken baseline yields INCONCLUSIVE and a 100%-identical
  candidate is refused if the CVE did not close.

## Hard boundaries (enforced by code)

The short version — the full contract is
[`SYSTEM_CARD.md`](SYSTEM_CARD.md):

1. **The model never decides** — the gate is a pure function of measured
   results.
2. **Untrusted code runs only in the sandbox** — canaries, limits, receipts.
3. **Refusal before execution** — the exhume screen runs first; the refusal
   leaves an empty execution log.
4. **No external write without consent** — decline ships nothing; everything
   lands on a sha256-chained ledger.
5. **Honest failure** — INCONCLUSIVE and NEEDS_CHANGES are real outcomes;
   nothing is faked.

## Repo layout

```
.kiro/            spec (EARS requirements · design · tasks), steering, hooks, MCP config
src/seance/       the engine — 26 modules in 5 layers (see ARCHITECTURE.md)
fixtures/         vendored corpses + per-target harnesses (strategy, runner, patches)
console/          the ten-page console — static-or-live, no build step
tests/            119 tests mirroring the eval scenarios (E-01…E-09) + API/CLI/sandbox
benchmarks/       recorded benchmark runs (latest.json + dated snapshots)
evidence/         runs summary, stats, health, per-use-case packs (UC-01…UC-12)
docs/             architecture, diagrams, results, evidence, feedback, Kiro, deploy
competition/      rules records, prize tracks, runtime report, dependency audit
scripts/          record_benchmarks · generate_seed · render_results_md · runtime_audit
.github/          Pages workflow (skips while the repo is private)
```

## Kiroween rules compliance (judge checklist)

- **Kiro usage** — `.kiro/` at repo root: EARS spec, steering, three hooks
  (external-write guard, engine-edit tests, determinism check), MCP config.
  Written up in [`docs/KIRO.md`](docs/KIRO.md), including property-based
  testing's role.
- **Functional demo** — hosted console (at the flip) or the localhost steps
  above; the app runs offline with zero credentials.
- **Open source + license** — MIT at repo root, detected in the About sidebar;
  permissive licenses across the vendored tree
  ([audit](competition/dependency-audit.md)).
- **Video (<3 min, YouTube)** — recorded from the locked script; every beat a
  real command with real output.
- **Category** — Resurrection: two real dead packages revived with proof,
  one malicious imposter refused.
- **Bonus tracks** — see [`competition/prize-tracks/`](competition/prize-tracks/).

## Documentation map

| Document | What it covers |
| --- | --- |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Zones, data flow, the oracle, the gate's rule table, the sandbox contract, provenance, the three swap seams — from the real import graph. |
| [`docs/DIAGRAMS.md`](docs/DIAGRAMS.md) | Ten Mermaid diagrams: trust zones, module map, end-to-end sequence, refusal path, state machine, gate rules, oracle loop, stack revival, watch, sandbox. |
| [`docs/RESULTS.md`](docs/RESULTS.md) | **Recorded runs** — every run with outcome, verdict, survivor, timing, ledger verification; rendered from the benchmark by script. |
| [`docs/EVIDENCE.md`](docs/EVIDENCE.md) | Criteria → proof map, requirements → tests, the five claims that matter most, measured-vs-fixture, 60-second tour. |
| [`docs/KIRO.md`](docs/KIRO.md) | What is in `.kiro/`, the specs/steering/hooks/MCP, the three-seat crew, property-based testing — and what is *not* claimed. |
| [`docs/FEEDBACK.md`](docs/FEEDBACK.md) | Build retrospective: every issue that cost real time and its fix, including our own mistakes. |
| [`docs/DEPLOY.md`](docs/DEPLOY.md) | Four ways to run it: localhost, GitHub Pages, a server (systemd), a container — with the security notes for a public instance. |
| [`SYSTEM_CARD.md`](SYSTEM_CARD.md) | Identity, the five hard boundaries, what was proven, failure behaviour, known limitations. |
| [`benchmarks/latest.json`](benchmarks/latest.json) | The benchmark record: metrics + one row per recorded run. |
| [`evidence/`](evidence/) | Runs summary, stats, health, per-use-case packs (UC-01…UC-12). |
| [`competition/README.md`](competition/README.md) | Official rules records, judging criteria, prize table, dependency audit, prize tracks. |
| [`competition/prize-tracks/`](competition/prize-tracks/) | One record per bonus track — requirement, evidence, checklist (Kiro Crew App, Demo, Ghost, Blog, Social Blitz, Student). |
| [`competition/posters/`](competition/posters/) | Slot reserved for the author-provided posters. |
| [`evidence/UC-INDEX.md`](evidence/UC-INDEX.md) | Use-case evidence index: where every UC's record lives, both numbering schemes resolved. |
| [`evidence/usecases/`](evidence/usecases/) | Per-use-case evidence packs (UC-01…UC-12) from real runs. |
| [`docs/screenshots/`](docs/screenshots/) | The six UI frames embedded above. |
| [`.kiro/specs/seance-revival/`](.kiro/specs/seance-revival/requirements.md) | The spec: EARS requirements, design decisions, task state. |
| [`.env.example`](.env.example) | Environment template — the demo needs none of it; live-mode wiring. |
| [`deploy/seance.service`](deploy/seance.service) + [`Dockerfile`](Dockerfile) | The server unit and the verified container build. |
| [`.github/workflows/pages.yml`](.github/workflows/pages.yml) | The Pages publisher — skips while the repo is private, activates at the flip. |

## License

MIT — see [LICENSE](LICENSE). The vendored corpses keep their own licenses in
their directories; the third-party notices for the vendored `request` tree are
in [`competition/dependency-audit.md`](competition/dependency-audit.md).
