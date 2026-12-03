[tool] Reading product.md:1, structure.md:1, tech.md:1
[tool] status: Completed
- **product.md** — `gate.verdict()` is the sole decision-maker; the model never casts the vote, untrusted code runs only through the Sandbox, no external write without an explicit approval token, and INCONCLUSIVE/NEEDS_CHANGES are real outcomes that must never be faked.
- **structure.md** — Zone 3 modules (`gate`, `oracle`, `sandbox`, `signals`) must never import `seats/` or any LLM/network client; new corpses go in `fixtures/packages/`, not engine code; and test names must mirror the eval scenarios (E-01…E-09).
- **tech.md** — All Hypothesis runs pin `derandomize=True`; `ruff check` and `pytest` must be green before any commit touching `src/`; subprocess runners exchange JSON lines and must use a shared normalizer.
