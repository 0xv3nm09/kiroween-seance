![Séance — dead code still runs the world. Nobody vouches for it.](competition/posters/seance-banner.png)

# Séance — proof-carrying resurrection for dead open-source libraries

**A Kiro Crew that resurrects dead open-source libraries — and ships each
revival with machine-generated proof that behaviour is preserved.** The proof,
not a human and not the model, decides what ships. Booby-trapped corpses are
refused on the slab.

> 🔴 **LIVE NOW — <https://139-84-166-142.sslip.io>** · the hosted engine on a
> Vultr VM: real séances, streamed over SSE, the cold open refuses on demand ·
> recorded-runs mirror on [GitHub Pages](https://0xv3nm09.github.io/kiroween-seance/)

Kiroween 2026 · Category **Resurrection** · MIT · Python 3.12 + Node 26 ·
[SYSTEM_CARD.md](SYSTEM_CARD.md) · [docs/RESULTS.md](docs/RESULTS.md)

![tests](https://img.shields.io/badge/tests-120%20passing-2ea44f?style=flat-square)
![runtime audit](https://img.shields.io/badge/runtime%20audit-46%2F46-2ea44f?style=flat-square)
![EARS requirements](https://img.shields.io/badge/EARS%20requirements-14%20of%2014%20proven-2ea44f?style=flat-square)
![ledger](https://img.shields.io/badge/ledger-11%2F11%20chains%20verified-2ea44f?style=flat-square)
![gate](https://img.shields.io/badge/gate-pure%20rule%20table%20%C2%B7%20deterministic-2ea44f?style=flat-square)
![verdict tokens](https://img.shields.io/badge/model%20tokens%20in%20verdict-0-2ea44f?style=flat-square)
![consent](https://img.shields.io/badge/publishing-consent%20gated-2ea44f?style=flat-square)
![sandbox](https://img.shields.io/badge/sandbox-canaries%20%C2%B7%20limits%20%C2%B7%20receipts-2ea44f?style=flat-square)
![dependency CVEs](https://img.shields.io/badge/own%20dependencies-0%20CVEs-2ea44f?style=flat-square)
![offline](https://img.shields.io/badge/demo-100%25%20offline%20%C2%B7%200%20credits-2ea44f?style=flat-square)
![container](https://img.shields.io/badge/container%20build-verified%20%C2%B7%20arm64-2ea44f?style=flat-square)
![docs](https://img.shields.io/badge/recorded%20runs-11%20s%C3%A9ances%20%C2%B7%20UC%2001%E2%80%9316-2ea44f?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Node](https://img.shields.io/badge/Node-26-339933?style=flat-square&logo=nodedotjs&logoColor=white)
![live](https://img.shields.io/badge/LIVE-139--84--166--142.sslip.io-2ea44f?style=flat-square)
![Kiro](https://img.shields.io/badge/built%20with-Kiro-blueviolet?style=flat-square)
![Kiro sessions](https://img.shields.io/badge/Kiro%20sessions-3%20recorded%20%C2%B7%2011%20events-2ea44f?style=flat-square)
![license](https://img.shields.io/badge/license-MIT-yellow?style=flat-square)
![Kiroween](https://img.shields.io/badge/Kiroween%202026-Resurrection-orange?style=flat-square)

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

**1 · Live deployment — the full product, LIVE NOW over HTTPS:**
**<https://139-84-166-142.sslip.io>** (auto-provisioned Let's Encrypt on a
sslip.io wildcard — the same Caddy pattern as our airlock, mandate and loci
deployments; direct engine: <http://139.84.166.142:8787>). A Vultr VM (Delhi
NCR, `vc2-1c-1gb` ≈ $5/mo hourly-billed) running the console with live
séances streamed over SSE, parked at the consent gate until a human approves.
Try the cold open there: `POST /api/revive {"name":"evil-leftpad"}` →
`refused`, execution log empty. Redeploy anywhere:
`bash scripts/vultr_deploy.sh root@<vm-ip>`. Runbook:
[`docs/DEPLOY.md`](docs/DEPLOY.md) §3.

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

**For judges — 60 seconds:** paste the block below top to bottom. No keys, no
network after install. The refused corpse comes first; a proof-carrying revival
second; the gate's kills are in the results table below.

```bash
uv venv --python 3.12 && uv pip install -e '.[dev]'

uv run pytest                                   # 120 tests, offline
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

## Adopt it in your stack

Three entry points, all offline by default:

```bash
seance revive <package>        # one revival → evidence bundle + consent gate
seance revive-graph <stack>    # a dependency tree, proven bottom-up
seance watch --once            # cron-able: rank the yard, stage the newly-dead
```

- **In CI** — run `seance revive` against a pinned dead dependency and attach the
  generated evidence bundle to the PR: candidate diff, replayed corpus, gate
  verdict, and the sha256 chain that pins them together.
- **In ops** — `seance watch` on a schedule ranks your yard by blast radius and
  stages transitions only for *newly-dead* packages; outages don't double-stage.
- **In review** — nothing publishes without a human consent; declines are
  recorded on the ledger too, so "we looked and said no" is auditable.

## Results — the recorded runs (Dec 2026)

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
| `mathbox-nonfix` | **NEEDS_CHANGES** | no safe draft exists: one killed below θ, one 100%-identical with the CVE open (fixture harness) |
| `chronos` | **INCONCLUSIVE** | corpse output embeds the wall clock — oracle can't pin it, gate refuses to guess (fixture) |
| consent declined | nothing shipped | decline logged, no PR (E-05) |
| watch sweep | transitions staged | newly-dead only; outage-tolerant |

**At a glance**

- ✅ **6 packages revived with proof** — docopt, request, mathbox, mathbox-cli,
  both mathbox-stack nodes; every survivor 100.0% identical, 0 API diff
- ✅ **Malware refused before execution** — evil-leftpad: 5 exhume findings,
  execution log empty; the class of attack xz nearly shipped, caught on the slab
- ✅ **Consent enforced** — a declined consent ships nothing; the decline itself
  is on the ledger, so "we looked and said no" is auditable
- ✅ **Every verdict type has a recorded run** — SAFE_TO_FORK · REFUSED ·
  DECLINED · NEEDS_CHANGES (no safe draft exists) · INCONCLUSIVE (unjudgeable
  corpse) · watch sweep — the honest failures are demonstrated, not just unit-tested
- ✅ **Kiro usage is recorded, not claimed** — 3 real Kiro sessions · 11 timeline
  events (spec · steering · hooks firing and holding · MCP · agent-driven
  engine run · consent-gated PR), streaming on the console's **Kiro at Work**
  page; transcripts archived in `evidence/kiro-session/`
- ✅ **Offline and deterministic** — 0 API credits, **0 model tokens in the
  verdict path**; all 11 recorded séances cost 6.44 s of engine time, and they
  replay identically on any machine
- ✅ **11/11 ledger chains verified** · 120 tests · 46/46 runtime checks ·
  0 vulnerabilities in our own dependencies (OSV-scanned —
  [audit](competition/dependency-audit.md))
- ⚠️ **One tracked corpse has no harness yet** — istanbul is ranked and traced
  (27.3M monthly-install blast radius) but cannot be revived until its harness
  is vendored; its trace drawer says so in the console
- ⚠️ **Deeper stacks are supported, not yet proven** — 2-node stacks are proven
  bottom-up (UC-04); 3+ node trees run the same code path with no real corpse
  tree of that depth vendored ([UC-INDEX](evidence/UC-INDEX.md))

```
verdict mix (11 recorded runs, Dec 2026)

  Safe-to-fork  ████████████   6   survivors at 100.0% identical · CVE closed with proof
  Refused       ██             1   booby-trapped corpse — never executed
  Declined      ██             1   proof passed, human said no — nothing shipped
  Needs-changes ██             1   no safe revival drafted — the run itself is refused
  Inconclusive  ██             1   unjudgeable corpse — the gate refuses to guess
  Watch sweep   ██             1   5 deps swept · 0 newly-dead staged
```

## Proof it works — real frames

Frames from the running console (1880×1019, captured 2026-11-26). Per-use-case
run records: [`evidence/UC-INDEX.md`](evidence/UC-INDEX.md).

### The Séance — achievements, measured

![Home: achievement chips, proven-target stats, and the Verified Achievements table with outcome pills](docs/screenshots/home-verified-achievements.png)

The achievements table — every row an outcome with its pill: `survivor 100.0%
identical`, `rejected at 68.8%`, `vulnerable path closed`, `5 security
findings`. Green pills are revivals that passed the gate; red pills are
candidates or corpses the gate killed. Every metric measured from real runs.

### The Graveyard — the console's card view

![Console graveyard tab: eleven corpse cards with blast radius, dependents, CVEs and status](docs/screenshots/console-graveyard-cards.png)

Eleven corpses as cards — blast radius, dependents, open CVEs, months dead,
status. Vendored corpses (docopt, mathbox, mathbox-cli, request) are marked
séance-ready; evil-leftpad carries the red `MAL — refused on sight` badge.

### Graveyard Grid — filter, sort, export

![Graveyard Grid page: the sortable inspection table with CSV export](docs/screenshots/graveyard-grid-table.png)

The inspection table: filter by ecosystem or kind, sort by blast radius,
export CSV. One click per row opens the full signal record.

### Trace drawer — every claim opens its evidence

![Trace drawer open on istanbul: blast-radius math, raw signal record JSON, catalog-entry note](docs/screenshots/graveyard-grid-trace-drawer.png)

Clicking the istanbul row opens its trace: the blast-radius math
(210k × 1 × 130 = 27.3M), the raw signal record as JSON, and the honest
kind note — a catalog entry, real dead-ness metadata, no harness yet.

## How it works

Four zones with hard trust boundaries; deterministic code owns the verdict.
Zone 3 contains no model call and no network call — the seats hand it artifacts
and it hands back measured results.

```mermaid
flowchart TB
  classDef z1 fill:#16222e,stroke:#3a5a7a,color:#e8e4d9
  classDef z2 fill:#16261d,stroke:#2f6b4c,color:#e8e4d9
  classDef z3 fill:#241d2e,stroke:#5a4a6a,color:#e8e4d9
  classDef z4 fill:#26211a,stroke:#6a5a3a,color:#e8e4d9
  classDef dead fill:#2a1b1b,stroke:#7a3a3a,color:#e8e4d9

  subgraph Z1["ZONE 1 · Operator — owns intent and consent"]
    U["Operator · CLI / Console"]
  end
  subgraph Z4["ZONE 4 · External — read-mostly, never trusted"]
    SIG["OSV advisories · package registries"]
  end
  subgraph Z2["ZONE 2 · Crew seats — language, never the verdict"]
    ARC["Archaeologist · captures the behaviour oracle"]
    SUR["Surgeon · drafts 3 candidates in isolated trees"]
    COR["Coroner · observes each candidate"]
  end
  subgraph Z3["ZONE 3 · Control plane — deterministic: no model, no network"]
    SBX["Sandbox · canaries, limits, egress scan, receipt"]
    GATE{{"gate.verdict() · pure rule table<br/>suite PASS and identical ≥ 0.98 and api_diff = 0"}}
    LED[("Ledger · sha256-chained provenance")]
  end
  MAUS["Mausoleum · refusal kept with its reason"]

  U -->|target| SIG
  SIG -->|dead-ness + MAL signals| ARC
  ARC -->|oracle corpus| SUR
  SUR -->|3 candidates| COR
  COR -->|runs each in| SBX
  SBX -->|measured observations| GATE
  GATE -->|SAFE_TO_FORK| LED
  GATE -->|NEEDS_CHANGES · SUSPICIOUS · INCONCLUSIVE| MAUS
  LED -.->|evidence PR, awaiting consent| U

  class U z1
  class ARC,SUR,COR z2
  class SBX,GATE,LED z3
  class SIG z4
  class MAUS dead
```

Nothing crosses a boundary unmeasured: the seats produce artifacts, the control
plane produces numbers, and `gate.verdict()` reads only those numbers. The
dotted edge is the consent gate — the ledger drafts the evidence PR, but
nothing is written anywhere until the operator approves.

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
console/          the eleven-page console — static-or-live, no build step
tests/            120 tests mirroring the eval scenarios (E-01…E-09) + API/CLI/sandbox
benchmarks/       recorded benchmark runs (latest.json + dated snapshots)
evidence/         runs summary, stats, health, per-use-case packs (UC-01…UC-12)
docs/             architecture, diagrams, results, evidence, feedback, Kiro, deploy
competition/      rules records, prize tracks, runtime report, dependency audit
scripts/          record_benchmarks · generate_seed · render_results_md · runtime_audit · vultr_deploy
.github/          Pages workflow (skips while the repo is private)
```

## Kiroween rules compliance (judge checklist)

- **Kiro usage** — `.kiro/` at repo root: EARS spec, steering, three hooks
  (external-write guard, engine-edit tests, determinism check), MCP config.
  Written up in [`docs/KIRO.md`](docs/KIRO.md), including property-based
  testing's role.
- **Functional demo** — a hosted console one command away
  ([`scripts/vultr_deploy.sh`](scripts/vultr_deploy.sh) against any VM — the
  same deploy path used for airlock, mandate and loci), or the localhost steps
  above; the app runs offline with zero credentials.
- **Open source + license** — MIT at repo root, detected in the About sidebar;
  permissive licenses across the vendored tree
  ([audit](competition/dependency-audit.md)).
- **Video (<3 min, YouTube)** — recorded from the locked script; every beat a
  real command with real output.
- **Category** — Resurrection: two real dead packages revived with proof,
  one malicious imposter refused.
- **Bonus tracks** — see [`competition/prize-tracks/`](competition/prize-tracks/).

## Roadmap

What is real today versus what is next — nothing in between:

- **Shipped** — everything on this page: the gate, the oracle, sandbox
  containment, the ledger, the watch, the eleven-page console, the container. On
  disk, tested, reproducible.
- **Next** — a token gate for the mutating API endpoints (the demo is
  unauthenticated by design; [docs/DEPLOY.md](docs/DEPLOY.md) §3 says so before
  you expose a port) · a vendored harness for `istanbul`, the yard's
  second-largest blast radius · deeper real-world stacks (3+ nodes) · more
  ecosystems (Cargo, Packagist) on the same oracle contract.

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
