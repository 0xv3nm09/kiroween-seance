[tool] Running: @osv-live/fetch
[tool] Running: @osv-live/fetch
[tool] status: Completed
[tool] status: Completed
Both resolved cleanly. Here's what OSV returned:

**(1) CVE-2023-28155 — `request`** ✅ Resolves. SSRF bypass via cross-protocol redirect (HTTP↔HTTPS) in `request` ≤ 2.88.1; the advisory explicitly notes this only affects an unmaintained package — confirming the graveyard attribution is accurate.

**(2) CVE-2022-25860 — attributed to `istanbul`** ✅ Resolves, but it's a **mismatch**: OSV maps this CVE to `simple-git` (RCE via unsanitized input in `clone()`/`pull()`/`push()` before v3.16.0), not to `istanbul`. The graveyard attribution for this CVE should be corrected.
