# Product: Séance

Séance is an autonomous Kiro Crew that resurrects famous, abandoned open-source
libraries and ships each revival with machine-generated **proof that behaviour is
preserved** — the proof, not a human and not the model, decides what ships.

## Positioning

"A resurrection engine for dead software — it brings the beloved dead back, proves it
didn't change them, and refuses the ones that are booby-trapped."

## Who it's for

- Maintainers whose projects depend on dead packages (they want the dep back, safely).
- Security engineers (they want CVEs patched in dead code *without regressions*).
- Operators who must approve anything that leaves the machine.

## Non-negotiables

1. **The verdict is code.** `gate.verdict()` is a pure function over measured results.
   The model writes explanations; it never casts the vote. Never replace the gate with
   an LLM judgement, never let a seat overwrite a measured result.
2. **Untrusted code runs only in the sandbox.** Corpse and candidate code is executed
   exclusively through the Sandbox interface. No exceptions for "quick checks".
3. **No external write without consent.** Every publish/fork/PR requires an explicit
   approval token. Decline must be as cheap as approve.
4. **Honest failure.** INCONCLUSIVE and NEEDS_CHANGES are first-class outcomes. Never
   fake a survivor, never retry past the budget (2), never bury a divergence.

## Refusal contract

On malice (OSV MAL, injection, canary trip) or unproven behaviour → refuse + route to
human + log everything. Never auto-proceed.
