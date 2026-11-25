# Kiro — how the project uses it

This document describes what is actually in `.kiro/` and what each file does.
It separates three things that are easy to blur: the **Kiro assets in the
repo**, the **"Kiro Crew" design of the product**, and the **agent tooling used
to write the code**.

## What is in `.kiro/`

Ten files, all tracked at the repo root, none gitignored.

```
.kiro/
  specs/seance-revival/
    requirements.md     EARS-format requirements: 14 numbered FRs, each with a
                        pass condition and a test id
    design.md           the implementation decisions: zone split, module map,
                        the oracle, the sandbox contract
    tasks.md            build state: what is done, what is roadmap
  steering/
    product.md          the product's non-negotiables
    tech.md             stack rules and the demo/live distinction
    structure.md        the directory layout and its conventions
  hooks/
    external-write-guard.json          commandTriggered
    test-on-engine-edit.json           fileEdited
    hypothesis-determinism-check.json  fileEdited
  settings/
    mcp.json            three MCP servers, all disabled by default
```

## Specs

`requirements.md` is written in EARS form. Every requirement has the pattern
*when / while / where … the system shall …*, a pass condition, and a test id:

> **FR-06 §** — The system *shall* select the survivor by a pure-code gate:
> `suite=PASS ∧ identical≥θ ∧ api_diff=0`. Pass: verdict is a pure function of
> measured results. Test: **T-06**.

Fourteen requirements, fourteen tests that name them. The tests in `tests/`
mirror the spec one-to-one, so a failing test names the requirement it broke.

`design.md` records the central decision and its consequences: the gate is a
pure function, the seats produce only language, the sandbox is the only place
untrusted code runs. `tasks.md` tracks which requirements are proven and which
are roadmap, so the spec does not silently claim more than exists.

## Steering

The three steering documents carry the rules that a contributing agent should
not have to rediscover:

- **`product.md`** — four non-negotiables: the verdict is code; untrusted code
  runs only in the sandbox; no external write without consent; honest failure.
  Plus the refusal contract: on malice or unproven behaviour, refuse and route
  to a human.
- **`tech.md`** — pins (Python ≥3.12, Hypothesis with `derandomize=True`), the
  rule that Zone-3 modules never import seats or network clients, and the
  demo/live distinction.
- **`structure.md`** — the directory layout, and the convention that adding a
  target means adding a fixture directory, not engine code.

The most consequential rule is in `product.md`: *never replace the gate with a
model judgement, and never let a seat overwrite a measured result.*

## Hooks

| Hook | Fires when | What it instructs |
|---|---|---|
| `external-write-guard` | a command is about to run | Before any `git push`, `gh pr create`, `npm publish`, `twine upload`, or mutating HTTP request: stop and check the run's ledger for a `consent.granted` entry. Refuse if absent. |
| `test-on-engine-edit` | a file under `src/seance/` or `tests/` is edited | Run the fast deterministic slice (`test_gate.py`, `test_signals.py`). Do not continue with it red. |
| `hypothesis-determinism-check` | a file under `oracle/` or a fixture strategy/runner is edited | Verify every Hypothesis path sets `derandomize=True`; confirm two consecutive corpus hashes match. |

The first hook is the same rule as FR-10, expressed at the tool boundary: the
engine refuses to publish without consent, and the hook refuses to let an agent
perform an external write without it.

## MCP

`settings/mcp.json` declares three servers — `github`, `osv`, `registry` — and
**all three ship `disabled: true`**. This is deliberate, not an omission.

The demo must run with zero network and zero credentials. Each server has a
fixture-backed counterpart behind the same protocol (`FixtureProvider` for the
signal servers; a local evidence bundle for the GitHub write). Enabling an MCP
server swaps a provider and does not touch the gate, the oracle or the ledger.

**Stated plainly:** the MCP integrations are declared and wired at the seam,
not exercised. The OSV client that would back the live path is partial — it
resolves advisories but not the registry fields.

## The product's "Crew"

Séance's own design is a three-seat crew, and that is independent of the tooling
used to write it:

| Seat | May | May not |
|---|---|---|
| **Archaeologist** | read registries and files; run the corpse in the sandbox to capture the oracle | write |
| **Surgeon** | write to a candidate branch only | touch the corpse, the oracle, or a scorecard |
| **Coroner** | run candidates in the sandbox; assemble scorecards | edit a result or give a verdict |

The seats sit behind one small protocol. In demo mode the strategies are
scripted — the *choices* are fixed, the *artifacts* are real. A model-backed
seat implements the same methods.

## Agent tooling used to build this

For accuracy: the engine in this repository was written with an agentic coding
assistant, with the `.kiro/` assets authored alongside it as the project's
specification and rule set. Hands-on sessions in the Kiro IDE are the author's
to describe; this document does not claim them on the author's behalf.

The build process that *is* documented here:

1. The requirements were written before the engine, in EARS form, with test ids.
2. The gate was implemented first, as a pure function, and tested on its own.
3. Every feature was added test-first against a named requirement.
4. The same rules that appear in `steering/` were enforced in practice — the
   incidents in [`FEEDBACK.md`](FEEDBACK.md) are cases where a rule was
   violated and caught.

## Property-based testing

The proof mechanism *is* property-based testing, applied across two versions of
a program. The property is: *for all generated inputs, the candidate's
observation equals the corpse's.*

What it caught that example tests did not is recorded in
[`RESULTS.md`](RESULTS.md). What it revealed about the testing itself is in
[`FEEDBACK.md`](FEEDBACK.md): a `one_of` strategy produced a corpus with zero
malicious payloads, so the security property had no coverage — and nothing
failed, because an untested property does not fail.
