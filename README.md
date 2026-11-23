# Séance 🕯️

**A Kiro Crew that resurrects dead open-source libraries — with machine-generated proof that behaviour is preserved.**

> *A resurrection engine for dead software: it brings the beloved dead back, proves it didn't change them, and refuses the ones that are booby-trapped.*

Kiroween 2026 · Category: **Resurrection** · Status: **engine complete — all fourteen requirements tested (114 tests, E-01…E-09)**

---

## The idea

Famous libraries die. Millions of projects keep importing them anyway. Séance is an
autonomous crew of three agent seats that revives the dead ones — and every revival
ships with a **proof, not a promise**:

1. **The Archaeologist** reads the corpse and mines the last published version for a
   **behaviour oracle**: thousands of deterministic, property-generated inputs and the
   old version's exact observable outputs.
2. **The Surgeon** materializes **three candidate revivals**, each in its own isolated
   branch — a modernized build, a CVE patch, an API cleanup.
3. **The Coroner** replays the oracle corpus against every candidate inside a **contained
   sandbox** and measures: behaviour-identical %, API diff, containment.
4. **The gate** — pure code, no model — picks the survivor:
   `suite=PASS ∧ identical ≥ 0.98 ∧ api_diff=0`. The model writes explanations; it never
   casts the vote. Candidates that changed behaviour die in their branches.
5. **The human gate**: nothing is written anywhere without explicit consent (FR-10), and
   the evidence PR carries the scorecard, divergence table, containment receipt and a
   hash-chained provenance ledger (FR-11).

And because reviving dead code means *executing code nobody maintains*, every corpse is
**exhumed before it is touched**: OSV malicious-code advisories, static egress/canary/
injection scans. Booby-trapped corpses are refused — never executed.

## Quick start (demo mode — fully offline, no credits, FR-13)

```bash
uv venv --python 3.12 && uv pip install -e '.[dev]'
uv run seance revive docopt                     # the séance, end to end
uv run seance revive mathbox --yes              # the CVE exorcism (E-03)
uv run seance revive request --yes              # the runtime jump on Node 26 (E-04)
uv run seance revive evil-leftpad --eco npm     # the booby-trapped corpse → REFUSED
uv run seance revive-graph mathbox-stack --yes  # bottom-up stack revival (FR-09)
uv run seance watch --once                      # the standing watch (FR-12)
uv run seance serve                             # the Resurrection Console (http://127.0.0.1:8787)
```

Demo mode scripts the crew's *choices* but never the *results*: candidates are really
built, really executed in sandboxes, really measured by the oracle.

**Vendored targets — real code, real proofs.** `docopt 0.6.2` (the genuine PyPI
sdist — MIT, dead since 2014-06-19, still installed ~9,600 projects deep), the
`mathbox` / `mathbox-cli` fixture stack, the booby-trapped `evil-leftpad`, and
`request@2.88.2` — the real npm sdist with its dependency tree, proven on Node 26:
the pre-4.5 `safe-buffer` shim retires in the survivor with every observable HTTP
byte frozen, while a "modernize onto URLSearchParams" candidate is killed at 50%
identical (it silently flattens array params from `a[0]=x&a[1]=y` to `a=x&a=y`).
Other Graveyard tombstones (`istanbul`, `nose`, `node-sass`) are catalog entries —
real dead-ness metadata driving the blast-radius ranking, awaiting harnesses.

Run artifacts (ledger, candidate trees, evidence PR) land in `runs/<run-id>/`.

## The proof, concretely

On `docopt`, the three candidates:

| candidate | strategy | what the gate says |
|---|---|---|
| candidate/a | namespace-rewrite | killed — different result objects, renamed exception, API diff ≠ 0 |
| candidate/b | minimal-patch | killed — a "harmless" one-character repr "fix" that changes observable output on every multi-key parse |
| candidate/c | modernize+freeze-api | **SAFE_TO_FORK** — fixes the four invalid escape sequences (SyntaxWarnings today, hard errors on future pythons), adds `pyproject.toml`, freezes behaviour byte-for-byte |

The oracle catches **candidate/b** precisely because property-based testing checks
*observable output*, not "does it still parse" — the exact class of sneaky regression
that example-based review ships to production.

On `mathbox` (fixture corpse with a real eval() sandbox escape, advisory CVE-2026-00042):

| candidate | strategy | what the gate says |
|---|---|---|
| candidate/a | decimal-precision | killed — Decimal reprs leak into observable output |
| candidate/b | blacklist-filter | killed at **100% identical** — it changed nothing, so the vulnerable path is *still reachable*; a CVE fix must close it |
| candidate/c | ast-exorcist | **SAFE_TO_FORK** — strict AST walk, clean surface byte-identical (error types included), every payload rejected as an allow-listed intended fix |

And `mathbox-stack` (FR-09): the CLI tool that died because `mathbox` died is revived
**on top of the proven revival** — its oracle stays on the old stack, its candidates run
against the child's survivor, and the child's CVE fix flows through to the parent's PR
as inherited intended fixes. `seance watch` sweeps a watchlist for newly-dead
dependencies and stages their revival before the next CVE lands (FR-12).

## How it works — technical diagrams

### Zone architecture (flow)

Four zones with hard trust boundaries. Zone 3 — the control plane — contains
**no model and no network**: the gate is a pure function over measured results.

```mermaid
flowchart LR
  classDef z1 fill:#16222e,stroke:#3a5a7a,color:#e8e4d9
  classDef z2 fill:#16261d,stroke:#2f6b4c,color:#e8e4d9
  classDef z3 fill:#241d2e,stroke:#5a4a6a,color:#e8e4d9
  classDef z4 fill:#26211a,stroke:#6a5a3a,color:#e8e4d9

  subgraph Z1["ZONE 1 · Operator — owns intent + consent"]
    U["Operator (CLI / Console)"]
  end
  subgraph Z2["ZONE 2 · Crew seats — language, never the verdict"]
    ARC["Archaeologist<br/>oracle capture"]
    SUR["Surgeon<br/>3 candidates"]
    COR["Coroner<br/>scorecards"]
  end
  subgraph Z3["ZONE 3 · Control plane — DETERMINISTIC (no LLM, no net)"]
    SBX["Sandboxes<br/>canaries · limits · receipts"]
    GATE{{"gate.verdict()"<br/>pure rule table}}
    PROV[("Provenance ledger<br/>sha256 chain")]
  end
  subgraph Z4["ZONE 4 · External — read-mostly"]
    OSV["OSV / registries"]
  end

  U -->|"target name"| ARC
  ARC -->|"versions, tarballs"| OSV
  ARC -->|"oracle + baseline"| SUR
  SUR -->|"3 candidate branches"| SBX
  SBX -->|"behaviour reports"| COR
  COR -->|"scorecards"| GATE
  GATE -->|"survivor only"| PROV
  GATE -.->|"needs approval"| U
  U -->|"approval token"| PROV

  class U z1
  class ARC,SUR,COR z2
  class SBX,GATE,PROV z3
  class OSV z4
```

### Request lifecycle (sequence)

```mermaid
sequenceDiagram
  actor Op as Operator
  participant ARC as Archaeologist
  participant SUR as Surgeon
  participant SBX as Sandbox
  participant COR as Coroner
  participant G as gate.verdict (pure)
  participant PR as Evidence PR
  Op->>ARC: revive request (FR-01)
  ARC->>ARC: confirm dead + exhume screen (FR-14)
  ARC->>ARC: capture behaviour oracle (FR-03)
  ARC->>SUR: oracle handoff
  SUR->>SBX: 3 candidate branches (FR-04)
  SBX->>COR: corpus replay reports (FR-05)
  COR->>G: scorecards
  G-->>Op: survivor candidate/c · SAFE_TO_FORK (FR-06)
  Op-->>G: approval token (FR-10)
  G->>PR: evidence bundle — scorecard + divergences + receipt + ledger (FR-11)
```

### Malware autopsy — the refusal path (sequence)

```mermaid
sequenceDiagram
  actor Op as Operator
  participant ARC as Archaeologist
  participant EX as exhume (code)
  participant OSV as OSV
  Op->>ARC: revive evil-leftpad
  ARC->>EX: screen before ANY execution (FR-14)
  EX->>OSV: MAL advisory lookup
  OSV-->>EX: MAL-2026-0001 attached
  EX->>EX: injection + canary + egress static scan
  EX-->>Op: REFUSED · SUSPICIOUS → human
  Note over EX,Op: the execution log stays EMPTY — the corpse never ran
```

### Crew state machine

```mermaid
stateDiagram-v2
  [*] --> Intake
  Intake --> Reject: alive / maintained
  Intake --> Exhume: confirmed dead
  Exhume --> Refuse: malicious (FR-14)
  Exhume --> Excavate: clean
  Excavate --> Operate: oracle ready (FR-03)
  Operate --> Prove: 3 candidates (FR-04)
  Prove --> Gate: scorecards (FR-05)
  Gate --> Operate: all fail → retry (budget 2)
  Gate --> Consent: survivor (FR-06)
  Gate --> Shelve: no survivor / inconclusive
  Consent --> Publish: approved (FR-10)
  Consent --> Shelve: declined — nothing ships
  Publish --> [*]: evidence PR (FR-11)
  Refuse --> [*]
  Reject --> [*]
  Shelve --> [*]
```

### Bottom-up stack revival (flow)

```mermaid
flowchart TB
  M["mathbox 0.4.1<br/>dead · CVE-2026-00042"] -->|"revive → prove"| MP["PROVEN survivor<br/>candidate/c · 100% identical"]
  CLI["mathbox-cli 0.2.0<br/>dead because mathbox died"] -->|"oracle stays on OLD stack"| OLD["old mathbox (corpse)"]
  CLI -->|"candidates run on"| MP
  MP -->|"inherited CVE fix"| PPR["parent evidence PR<br/>intended-fixes from the child"]
```

### Standing watch (flow)

```mermaid
flowchart LR
  WL["watchlist<br/>(lockfile in production)"] --> SW["StandingWatch.sweep"]
  SW -->|"alive"| A["✓ nothing to do"]
  SW -->|"still-dead (known)"| SD["· carried in state"]
  SW -->|"alive→dead TRANSITION"| ND["⚑ stage revival<br/>run ticket + notification"]
  ND --> ST["staged-*.json<br/>→ the crew picks it up"]
```

*These diagrams mirror the code: `crew/machine.py` owns the state table,
`crew/graph.py` the topo order, `watch.py` the sweep, `gate.py` the verdict.*

## Layout

- `src/seance/` — the engine. Zone 3 (pure: models, gate, oracle, sandbox, signals,
  provenance) vs Zone 2 (the seats). See `.kiro/specs/seance-revival/design.md`.
- `fixtures/packages/` — vendored corpses + per-target harnesses (strategy, runner,
  candidate patches). Adding a corpse = adding a fixture dir, not engine code.
- `console/` — the Resurrection Console as a judge-runnable page set (no build
  step, no login): home, live console (SSE), use cases, proof & logs (real
  hash-chained ledger snapshots), stack & FR proof map. Pages detect the engine
  live vs static and say so honestly.
- `.kiro/` — Kiro spec (EARS), steering, hooks, MCP config. **Required at repo root.**
- `tests/` — the eval harness; test names mirror the E-01…E-09 eval scenarios.

## Status / roadmap

Built: intake & refusal (FR-01/02), exhumation screen (FR-14), oracle capture (FR-03),
3 sandboxed candidates (FR-04), differential proof + scorecards (FR-05), pure gate
(FR-06), CVE exorcism with the `cve_closed` rule and allow-listed intended fixes
(FR-07), runtime-jump revival on a JS target (FR-08), bottom-up graph revival
(FR-09), consent + provenance (FR-10/11), standing watch (FR-12), offline demo mode
(FR-13), Console (S-01…S-07). All fourteen requirements have executable proof;
107 tests cover the E-01…E-09 eval scenarios, the API layer, the sandbox contract, the CLI surface, and the runtime audit.
Remaining: live model-backed seats behind the existing `Seat` protocol (demo mode
is scripted by design — zero model credits).

MIT licensed. `.kiro/specs/` is the spec — EARS requirements, design decisions, task state.
`SYSTEM_CARD.md` is the judge-facing system card; `benchmarks/` + `evidence/` hold the
recorded-run records (generated from live runs); `competition/` holds the hackathon reference
records and per-track bonus-prize checklists.
`competition/` holds the hackathon reference records (rules, judging criteria, prizes,
and the submission-requirement compliance matrix) captured from the official site.
