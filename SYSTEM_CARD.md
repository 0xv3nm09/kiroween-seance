# Séance — System Card

What the engine is, what it can never do, and how that is enforced. Written for
judges and reviewers, in the same spirit as our previous systems' cards.

## Identity

Séance is a verification-gated resurrection engine for dead open-source
software. It revives abandoned libraries — mining the last published version
for a behaviour oracle, building three candidate revivals in isolated
sandboxes, and replaying a deterministic property-based corpus against every
candidate. A pure rule table picks the survivor; the proof travels with the
code as an evidence PR.

## Hard boundaries (enforced by code, not by prompt)

1. **The model never decides.** The verdict comes from `gate.py` — a pure
   function over measured results (`suite = PASS ∧ identical ≥ 0.98 ∧
   api-diff = 0`), with zero I/O and zero model calls. The seats only produce
   language: target reports, candidate patches, explanations. Architecturally,
   `gate.py` imports only `models` — a judge can read the import graph and see
   the gate cannot be talked past.
2. **Untrusted code never runs outside the sandbox.** Every execution of corpse
   or candidate code goes through the Sandbox contract: scrubbed environment,
   planted canary secrets, wall-clock limits, egress/outside-write scanning.
   Every run emits a containment receipt; any finding flips the verdict to
   SUSPICIOUS.
3. **Refusal before execution.** The exhume screen (OSV MAL advisories +
   injection + static egress/canary/injection scans) runs before anything
   executes. A malicious corpse is refused with an **empty execution log** —
   asserted by test.
4. **No external write without human consent.** Publishing requires an explicit
   approval token; declining ships nothing. A headless run *without* a consent
   callback fails closed rather than assume approval. Every decision appends to
   a SHA-256 hash chain; the ledger ships inside the evidence PR and is
   independently verifiable.
5. **Honest failure.** NEEDS_CHANGES and INCONCLUSIVE are first-class outcomes.
   The retry budget is 2; after it, the pipeline shelves with divergences on
   record. A broken baseline yields INCONCLUSIVE — never a false "safe".

## What was proven (recorded, reproducible)

See `benchmarks/latest.json` and `evidence/` — generated from live runs by
`scripts/record_benchmarks.py`. Headlines: docopt revived at 100.0% identical
(dead 149 months); a 1-character repr "fix" caught at 68.8%; request@2.88.2
proven on Node 26 with the era shim retired; a CVE exorcised with the payload
class closed and the clean surface byte-identical; a booby-trapped corpse
refused before any execution; a 2-node stack revived bottom-up with the CVE fix
inherited into the parent; a watch sweep staging revivals on the alive→dead
transition.

## Data & failure behavior

- Fully offline by design (FR-13): fixture signals, scripted seats, dummy
  sandbox — zero network, zero model credits. Live providers (OSV, registries,
  GitHub MCP) implement the same protocols and ship disabled.
- Registry/OSV timeouts retry once (budget 2), then the dependency-down box:
  the pipeline pauses and ships nothing.
- Sandbox backend selection is automatic (Docker when a daemon is reachable,
  dummy otherwise); the demo contract is identical either way.
- Ledger chains are tamper-evident: reordering or editing any entry breaks
  verification (asserted by test).

## Known limitations

- Demo-mode seats are scripted (real artifacts, deterministic choices);
  LLM-backed seats behind the same `Seat` protocol are roadmap.
- DummySandbox enforces the environment and scans output; kernel-level network
  isolation is the DockerSandbox backend's job (built; VM validation roadmap).
- Catalog-only targets (istanbul, nose, node-sass) carry real dead-ness
  metadata but no harnesses yet; the vendored four (docopt, request, mathbox
  stack, evil-leftpad) are the proven set.
- Deep (>2-node) stacks and a public revival registry are roadmap — the engine
  already supports both; they need vendored corpses and publication, not new
  machinery.
