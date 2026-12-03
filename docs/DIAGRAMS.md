# Diagrams — Séance

Every diagram here mirrors code. The owning module is named under each one, so
a reader can go from picture to source. All are Mermaid and render on GitHub.

Prose explanation: [`ARCHITECTURE.md`](ARCHITECTURE.md).

## 1 · Trust zones (flow)

Four zones with hard boundaries. Zone 3 — the control plane — contains no model
and no network.

*Owns: the whole engine; the boundary is the import graph.*

```mermaid
flowchart LR
  classDef z1 fill:#16222e,stroke:#3a5a7a,color:#e8e4d9
  classDef z2 fill:#16261d,stroke:#2f6b4c,color:#e8e4d9
  classDef z3 fill:#241d2e,stroke:#5a4a6a,color:#e8e4d9
  classDef z4 fill:#26211a,stroke:#6a5a3a,color:#e8e4d9

  subgraph Z1["ZONE 1 · Operator — owns intent + consent"]
    U["Operator<br/>CLI / Console"]
  end
  subgraph Z2["ZONE 2 · Crew seats — language, never the verdict"]
    ARC["Archaeologist"]
    SUR["Surgeon"]
    COR["Coroner"]
  end
  subgraph Z3["ZONE 3 · Control plane — DETERMINISTIC"]
    SBX["Sandbox<br/>canaries · limits · receipts"]
    ORC["Oracle<br/>corpus + differential"]
    GATE{{"gate.verdict()<br/>pure rule table"}}
    LED[("Ledger<br/>sha256 chain")]
  end
  subgraph Z4["ZONE 4 · External — read-mostly"]
    SIG["OSV / registries"]
  end

  U -->|target name| ARC
  SIG -->|signals| ARC
  ARC -->|oracle| SUR
  SUR -->|3 candidates| SBX
  ORC -->|corpus| SBX
  SBX -->|observations| COR
  COR -->|scorecards| GATE
  GATE -->|survivor| LED
  GATE -.->|needs approval| U
  U -->|approval token| LED
  LED -->|evidence PR| U

  class U z1
  class ARC,SUR,COR z2
  class SBX,ORC,GATE,LED z3
  class SIG z4
```

## 2 · Module connection map (flow)

Dependencies point downward only. This is the real import graph.

*Owns: `src/seance/` — extracted from the `from seance.…` lines.*

```mermaid
flowchart TB
  classDef found fill:#1b222a,stroke:#2e3852,color:#e8e4d9
  classDef gatecls fill:#16261d,stroke:#6ee7a0,color:#e8e4d9,stroke-width:2px
  classDef seat fill:#241d2e,stroke:#a98bff,color:#e8e4d9

  subgraph L0["Layer 0 · foundation — zero internal imports"]
    models["models.py"]
    machine["crew/machine.py"]
    prov["provenance.py"]
    apis["oracle/api_surface.py"]
  end
  subgraph L1["Layer 1"]
    events["events.py"]
    gate["gate.py"]
    exhume["exhume.py"]
    sig["signals/__init__.py"]
    sbx["sandbox/__init__.py"]
  end
  subgraph L2["Layer 2"]
    fx["signals/fixtures.py"]
    dummy["sandbox/dummy.py"]
    dock["sandbox/docker.py"]
    diff["oracle/differential.py"]
  end
  subgraph L3["Layer 3 · the seats"]
    arc["seats/archaeologist.py"]
    sur["seats/surgeon.py"]
    cor["seats/coroner.py"]
  end
  subgraph L4["Layer 4 · the spine"]
    wf["crew/workflow.py"]
  end
  subgraph L5["Layer 5 · entry points"]
    cgraph["crew/graph.py"]
    watch["watch.py"]
    api["api.py"]
    cli["cli.py"]
  end

  events --> prov
  gate --> models
  exhume --> models
  sig --> models
  sbx --> models
  fx --> sig
  dummy --> sbx
  dock --> dummy
  diff --> apis
  diff --> models
  arc --> diff
  sur --> diff
  cor --> diff
  wf --> machine
  wf --> exhume
  wf --> gate
  wf --> diff
  wf --> prov
  wf --> arc
  wf --> sur
  wf --> cor
  wf --> fx
  cgraph --> wf
  watch --> sig
  api --> wf
  cli --> cgraph
  cli --> wf
  cli --> watch
  cli --> api

  class models,machine,prov,apis found
  class gate gatecls
  class arc,sur,cor seat
```

`gate.py` has exactly one outgoing edge. That single edge is the architectural
guarantee that the verdict cannot be talked past.

## 3 · A revival, end to end (sequence)

*Owns: `crew/workflow.py`.*

```mermaid
sequenceDiagram
  actor Op as Operator
  participant W as Workflow
  participant SIG as Signals
  participant EX as Exhume
  participant ARC as Archaeologist
  participant SUR as Surgeon
  participant SBX as Sandbox
  participant COR as Coroner
  participant G as gate.verdict
  participant LED as Ledger

  Op->>W: revive(target)
  W->>SIG: lookup()
  SIG-->>W: Signals
  W->>LED: intake.signals
  alt alive / maintained
    W->>LED: intake.rejected
    W-->>Op: REJECTED (reason)
  else confirmed dead
    W->>EX: exhume(signals, source tree)
    EX-->>W: ExhumationReport
    W->>LED: exhume.findings
    alt malicious
      W->>LED: exhume.refused
      W-->>Op: REFUSED · SUSPICIOUS — never executed
    else clean
      W->>ARC: excavate()
      ARC->>SBX: run corpus on the CORPSE
      SBX-->>ARC: observations + receipt
      ARC-->>W: behaviour oracle
      W->>SUR: operate()
      SUR-->>W: 3 candidate trees
      W->>COR: prove(oracle, candidates)
      loop each candidate
        COR->>SBX: run corpus on the candidate
        COR->>SBX: replay corpse (baseline self-check)
        SBX-->>COR: observations + receipt
      end
      COR-->>W: scorecards
      W->>LED: coroner.scorecard ×3
      W->>G: pick_survivor(scorecards)
      G-->>W: survivor, verdicts
      W->>LED: gate.verdict ×3
      alt survivor
        W-->>Op: CONSENT REQUIRED
        Op-->>W: approve / decline
        W->>LED: consent.granted | consent.denied
        opt approved
          W->>LED: publish.evidence-pr
          W-->>Op: evidence PR
        end
      else no survivor
        W->>LED: gate.shelved
        W-->>Op: SHELVED (honest failure)
      end
    end
  end
```

## 4 · The malware autopsy — refusal before execution (sequence)

The signature beat. The corpse is never run.

*Owns: `exhume.py`; asserted by `tests/test_e08_malware.py`.*

```mermaid
sequenceDiagram
  actor Op as Operator
  participant EX as Exhume (code)
  participant SIG as OSV signals
  participant SBX as Sandbox
  Op->>EX: revive evil-leftpad
  EX->>SIG: MAL advisory attached?
  SIG-->>EX: MAL-2026-0001
  EX->>EX: static scan of source TEXT (no import, no exec)
  Note over EX: canary-read · egress-raw · outside-write-js
  EX-->>Op: REFUSED · SUSPICIOUS → human
  Note over SBX: the execution log stays EMPTY
```

## 5 · Crew state machine (state)

Every hop passes `machine.transition()`; an illegal hop raises.

*Owns: `crew/machine.py`.*

```mermaid
stateDiagram-v2
  [*] --> Intake
  Intake --> Reject: alive / maintained
  Intake --> Exhume: confirmed dead
  Exhume --> Refuse: malicious
  Exhume --> Excavate: clean
  Excavate --> Operate: oracle ready
  Operate --> Prove: 3 candidates
  Prove --> Gate: scorecards
  Gate --> Operate: all fail — retry, budget 2
  Gate --> Consent: survivor
  Gate --> Shelve: no survivor / inconclusive
  Consent --> Publish: approved
  Consent --> Shelve: declined — nothing ships
  Publish --> Done
  Reject --> Done
  Refuse --> Done
  Shelve --> Done
  Done --> [*]
```

## 6 · The gate's rule table (flow)

First rule that fires decides. Order is load-bearing.

*Owns: `gate.py`; `tests/test_gate.py`.*

```mermaid
flowchart TD
  S["scorecard"] --> R1{"containment<br/>clean?"}
  R1 -->|no| V1["SUSPICIOUS"]
  R1 -->|yes| R2{"baseline<br/>reproduces?"}
  R2 -->|no| V2["INCONCLUSIVE"]
  R2 -->|yes| R3{"build ok?"}
  R3 -->|no| V3["NEEDS_CHANGES"]
  R3 -->|yes| R4{"CVE class<br/>closed?<br/>(if target has one)"}
  R4 -->|no| V4["NEEDS_CHANGES<br/>even at 100% identical"]
  R4 -->|yes / n.a.| R5{"suite PASS ∧<br/>identical ≥ 0.98 ∧<br/>api_diff = 0"}
  R5 -->|yes| V5["SAFE_TO_FORK"]
  R5 -->|no| V6["NEEDS_CHANGES"]

  style V5 fill:#16261d,stroke:#6ee7a0,color:#e8e4d9
  style V1 fill:#2b1a1c,stroke:#e8595f,color:#e8e4d9
  style V2 fill:#26211a,stroke:#e8c468,color:#e8e4d9
```

## 7 · The behaviour oracle (flow)

The same corpus runs against the corpse and every candidate, normalised the
same way.

*Owns: `oracle/differential.py`; strategies in `fixtures/packages/*/strategy.py`.*

```mermaid
flowchart LR
  ST["strategy.py<br/>(Hypothesis, derandomized)"] --> C["corpus<br/>deterministic · hashed"]
  C -->|capture| RUN0["sandbox: run CORPSE"]
  RUN0 --> O["oracle<br/>old_outputs"]
  C -->|replay| RUNN["sandbox: run CANDIDATE"]
  C -->|self-check| RUNB["sandbox: run CORPSE again"]
  RUNN --> D{"observation ==<br/>oracle?"}
  RUNB --> B{"corpse still<br/>reproduces?"}
  B -->|no| INC["baseline_ok = false<br/>→ INCONCLUSIVE for all"]
  D -->|match| M["matches += 1"]
  D -->|differs, allow-listed| IF["intended fix<br/>(visible in PR)"]
  D -->|differs| HELD["HELD divergence<br/>→ candidate dies"]
```

## 8 · Bottom-up stack revival (flow)

The parent's oracle stays on the old stack; its candidates are proven on the
child's *proven* revival.

*Owns: `crew/graph.py`; `tests/test_e07_graph_revival.py`.*

```mermaid
flowchart TB
  CHILD["mathbox<br/>dead · eval() sandbox escape"] -->|séance| CS["PROVEN: candidate/c<br/>vulnerable path closed"]
  PARENT["mathbox-cli<br/>dead because mathbox died"]
  OLD["old mathbox (corpse)"] -->|oracle + baseline| PARENT
  CS -->|candidates run on this| PARENT
  PARENT -->|séance| PS["PROVEN: candidate/c<br/>inherited fix in its PR"]
  ORDER["order: child before parent<br/>a failed child stops the stack"]
```

## 9 · The standing watch (state + flow)

Only the alive→dead *transition* stages a revival.

*Owns: `watch.py`; `tests/test_t12_watch.py`.*

```mermaid
stateDiagram-v2
  [*] --> Unknown
  Unknown --> Alive: observed alive
  Unknown --> StillDead: observed dead
  Alive --> Alive: still alive
  Alive --> NewlyDead: dead now — TRANSITION
  StillDead --> StillDead: still dead (not re-staged)
  NewlyDead --> StillDead: staged, remembered
  StillDead --> Alive: revived upstream
  note right of NewlyDead
    writes a staged run ticket
    emits watch.newly-dead
  end note
```

## 10 · Sandbox contract (flow)

One entry point for every execution of untrusted code.

*Owns: `sandbox/__init__.py`, `sandbox/dummy.py`, `sandbox/docker.py`.*

```mermaid
flowchart LR
  IN["Sandbox.run(command)"] --> ENV["scrubbed env<br/>PATH · temp HOME · CANARIES"]
  ENV --> LIM["limits<br/>wall-clock · stdout · stderr"]
  LIM --> EXEC{{"backend<br/>dummy (subprocess) | docker (--network none)"}}
  EXEC --> OUT["captured output"]
  OUT --> SCAN["scan: canary values · egress · outside-writes"]
  SCAN --> RCP["ContainmentReceipt"]
  RCP --> G["→ gate rule 1"]
```
