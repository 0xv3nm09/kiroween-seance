# Architecture — Séance

How the engine is put together, and why the trust properties hold. This is the
prose companion to [`DIAGRAMS.md`](DIAGRAMS.md); every module named here exists
in `src/seance/` (26 modules, ~3,100 lines). The judge-facing summary of what
the system can and cannot do is [`../SYSTEM_CARD.md`](../SYSTEM_CARD.md).

## The one decision everything follows from

> **Deterministic code owns the verdict; the model only does language.**

Reviving a dead library is a code-transformation task with one question that
matters: *did behaviour change?* That question has a measurable answer, so the
answer must come from measurement — not from a model's confidence, a human's
impression, or a diff that "looks fine". Séance is organised so that nothing
outside the measured results can influence the outcome.

## Zones and trust boundaries

Four zones. Dependencies point **downward only**; a zone never reaches into a
zone above it.

| Zone | Owns | Model? | Network? |
|---|---|---|---|
| **1 · Operator** | intent, consent, the approval token | no | via UI only |
| **2 · Crew seats** | language and artifacts — never the verdict | scripted (demo) | no |
| **3 · Control plane** | sandbox, oracle, gate, ledger | **no** | **no** |
| **4 · External** | OSV, registries, GitHub | no | yes |

Zone 3 is the trust boundary. It contains no model call and no network call:
the seats hand it artifacts, and it hands back measured results.

## Module connection map

Extracted from the actual imports (`from seance.…` lines), not from intent.
`A → B` means *A imports B*.

```
Layer 0 — foundation (zero internal imports)
  models.py · crew/machine.py · provenance.py · oracle/api_surface.py
  seats/__init__.py (seat constants)

Layer 1
  events.py            → provenance
  gate.py              → models                    ← the whole import list
  exhume.py            → models
  signals/__init__.py  → models
  sandbox/__init__.py  → models

Layer 2
  signals/fixtures.py  → signals, models
  signals/osv.py       → signals, models
  sandbox/dummy.py     → sandbox, models
  sandbox/docker.py    → sandbox, sandbox.dummy, models
  oracle/differential.py → models, oracle.api_surface

Layer 3 — the seats
  seats/archaeologist.py → events, models, oracle.differential, seats
  seats/surgeon.py       → events, models, oracle.differential, seats
  seats/coroner.py       → events, models, oracle.differential, seats

Layer 4 — the spine
  crew/workflow.py    → machine, events, exhume, gate, models,
                        oracle.differential, provenance,
                        seats.{archaeologist,coroner,surgeon}, signals

Layer 5 — entry points
  crew/graph.py  → crew.workflow, events, models
  watch.py       → events, models, signals
  api.py         → crew.workflow, events, models, sandbox.docker, signals.fixtures
  cli.py         → api, crew.graph, crew.workflow, watch, events, models, …
```

**Why `gate.py → models` is the whole architecture.** The gate's import list
contains exactly one module: the dataclasses it reads. It cannot reach a seat,
a sandbox, the network, a clock, or a file. The verdict is a pure function of
its argument. This is not a convention that could erode — it is checkable by
reading eleven lines of imports, and a test asserts the gate's ordering on
every rule.

## The data flow, step by step

For one target, in order (`crew/workflow.py`):

1. **Intake** — `signals.lookup()` returns the dead-ness signals. A target that
   is alive or maintained is refused with the reason on record (FR-01).
2. **Exhume** — `exhume.exhume()` screens the *source text* for malice: OSV
   malicious-code advisories, canary reads, egress calls, outside-writes,
   injection patterns. It reads files and never imports the target. A
   malicious corpse is refused here, **before any execution** (FR-14).
3. **Excavate** — the Archaeologist captures the **behaviour oracle**: a
   deterministic corpus is generated, the *corpse itself* is run in the
   sandbox, and the normalised outputs become the record of "what the old
   version does" (FR-03).
4. **Operate** — the Surgeon materialises three candidates, each a fresh copy
   of the corpse with one strategy's patch applied, in its own tree (FR-04).
5. **Prove** — the Coroner replays the same corpus against each candidate and
   measures: original-suite/baseline self-check, behaviour-identical %, public
   API diff, containment, CVE closure (FR-05).
6. **Gate** — `gate.pick_survivor()` applies the rule table to the scorecards
   (FR-06).
7. **Consent** — a survivor waits for an explicit approval token (FR-10).
8. **Publish** — an evidence bundle is written: scorecard, divergence table,
   containment receipt, ledger excerpt (FR-11).

Every state hop passes through `machine.transition()`, which rejects any hop
not in the legal table — the workflow cannot skip exhume, or publish from
anything but an approved consent.

## The behaviour oracle

The oracle is the part that makes "preserved" a measurement.

- **Corpus** — a Hypothesis strategy per target (`fixtures/packages/<name>/
  strategy.py`) generates inputs with `derandomize=True` and no example
  database. The corpus is a pure function of the strategy, so it is identical
  on every machine and every run; its hash is the `corpus_id` in the ledger.
- **Capture** — the corpus is run against the corpse inside the sandbox. The
  runner emits one normalised JSON observation per input.
- **Differential** — the same corpus runs against each candidate, and each
  observation is compared to the oracle's. `identical %` is the fraction that
  match, plus allow-listed *intended fixes*.
- **Baseline self-check** — on every scoring pass the corpse is replayed too.
  If the corpse no longer reproduces its own oracle, nothing can be proven and
  every candidate becomes INCONCLUSIVE. The engine never converts "we could not
  tell" into "safe".

**Normalisation is part of the contract.** Old and candidate outputs are
normalised by the same runner. For a CLI library the observation is the result
`repr`; for an HTTP client it is `{status, raw path, body, error code}` with the
ephemeral port stripped — otherwise a random port would read as a divergence.

**What property-based testing catches that examples do not.** Two recorded
cases: a one-character change to a `repr` separator (every input still parses;
output differs on every multi-key result — killed at 68.8%), and a swap onto
`URLSearchParams` that flattens array parameters from `a[0]=x&a[1]=y` to
`a=x&a=y` (killed at 50%). Both would pass a hand-written happy-path suite.

## The gate

An ordered rule table — the first rule that fires decides:

| # | Condition | Verdict |
|---|---|---|
| 1 | containment receipt not clean | SUSPICIOUS |
| 2 | baseline broken | INCONCLUSIVE |
| 3 | build failed | NEEDS_CHANGES |
| 4 | claimed CVE fix left the vulnerable path open | NEEDS_CHANGES |
| 5 | suite PASS ∧ identical ≥ θ ∧ api_diff = 0 | SAFE_TO_FORK |
| 6 | otherwise | NEEDS_CHANGES |

Order matters. Rule 2 precedes everything else because an unprovable baseline
must never yield a pass; rule 4 means a candidate that is 100% identical can
still be refused — if the payload still works, the CVE did not close. θ = 0.98.
Among survivors, ties resolve deterministically by name.

## The sandbox

Reviving dead code means executing code nobody maintains, so every execution of
corpse or candidate code goes through one `Sandbox.run()` contract:

- **Scrubbed environment** — PATH, a temp HOME, and the planted canaries.
  No proxy variables, no real credentials, no network configuration.
- **Planted canaries** — fake AWS/GitHub/SMTP secrets in the environment. A
  corpse that sweeps for credentials trips the receipt.
- **Limits** — wall-clock and output caps, enforced from the parent.
- **Containment receipt** — captured output is scanned for canary values,
  egress attempts and outside-writes. The receipt ships inside the evidence PR.

Two backends implement the contract. `DummySandbox` (subprocess, env-scrubbed,
output-scanned) is the offline demo default. `DockerSandbox` adds kernel-level
`--network none`, pid and memory caps, and read-only side mounts, translating
host paths to container paths; it is selected when a Docker daemon is reachable.

**Honest limit.** Dummy mode enforces the *environment* and *detects* attempts
in output. It does not enforce network isolation at the kernel. That is the
Docker backend's job, and the receipt records which backend produced it.

## Provenance

`provenance.Ledger` is an append-only JSONL chain: each entry carries the SHA-256
of its payload and the hash of its predecessor. Editing a payload or reordering
two entries breaks verification — both are asserted by test. The ledger is what
makes a verdict auditable after the fact: the PR cites it, and anyone can
re-verify it.

## The three swap seams

Demo mode is not a mock of the real system; it is the real system with three
providers swapped behind protocols the gate never sees.

| Seam | Demo (built, tested) | Live |
|---|---|---|
| `SignalProvider` | `FixtureProvider` — offline JSON | `OsvClient` (partial: dead-ness fields need a registry client) |
| Seat | scripted strategies, **real artifacts** | model-backed seats behind the same methods |
| `Sandbox` | `DummySandbox` | `DockerSandbox` (built; VM validation is ops work) |

The gate, the oracle, the sandbox contract and the ledger are identical in
both modes.

## Going wider

- **Stacks** (`crew/graph.py`) — walks a topological order and runs a full
  séance per node. A node's oracle stays on the *old* stack; its candidates are
  proven on the *proven* revival of its dependencies. A node never starts
  before its dependencies have a survivor.
- **The watch** (`watch.py`) — stateful sweeps over a watchlist. Only the
  alive→dead *transition* stages a revival; a package already known dead is not
  re-staged. A registry outage does not corrupt the remembered state.
