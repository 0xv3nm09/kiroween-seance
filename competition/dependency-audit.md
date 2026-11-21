# Dependency & SDK audit — 2026-11-22

Full supply-chain scan of everything this project ships and runs. Methodology
and raw results below; regenerate with the commands shown.

## Our application dependencies (Python, locked by uv)

Scanned: **31 packages** in the lockfile against the OSV advisory database
(`uv export` → `api.osv.dev/v1/querybatch`). fastapi, uvicorn, hypothesis,
httpx, pydantic, starlette, pytest, ruff, docker — **all clean**. One flag was
a scanner artifact: `pywin32` is a Windows-only marker dependency
(`sys_platform == 'win32'`); the real locked version `312` verifies clean and
it is not installed on non-Windows platforms.

Command:
```
uv export --format requirements-txt --no-hashes -o /tmp/seance-reqs.txt
# OSV querybatch over name@version pairs (see git history for the audit script)
```

## The vendored corpse's dependency tree (Node — request@2.88.2)

`npm audit` reports **5 advisories (2 critical, 3 moderate)** inside
`fixtures/packages/request/node_modules/`:

| package | severity | advisory |
|---|---|---|
| form-data ≤2.5.5 | critical | unsafe randomness / unsafe polyfill |
| request 2.88.2 | critical | SSRF (CVE-2023-28155 — the graveyard's own listing) |
| qs ≤6.15.4 | moderate | arrayLimit bypass DoS ×2 |
| tough-cookie <4.1.3 | moderate | prototype pollution |
| uuid <11.1.1 | moderate | buffer bounds (v3/v5/v6) |

**Interpretation — read before judging.** These advisories are not a flaw in
Séance; they are the *demo subject*. `request` is famous precisely because it
is dead and unfixed upstream ("No fix available" is what death means), and the
graveyard/security-board list its CVEs openly. The tree exists to be the
patient:

- it executes **only inside the sandbox** (scrubbed env, planted canaries,
  wall-clock limits, containment receipt on every run — FR-14/exhume screens
  the corpse before anything runs);
- it is never a dependency of the Séance application itself — the engine does
  not import it; it is data under `fixtures/`, exercised by the oracle;
- the demo's honesty depends on the advisories being real.

## Licenses (vendored Node tree, 47 packages)

MIT ×33 · Apache-2.0 ×6 · BSD-3-Clause ×3 · ISC ×2 · Unlicense ×1 ·
(AFL-2.1 OR BSD-3-Clause) ×1 · BSD-2-Clause ×1 — **all permissive**; no
copyleft. Each package's own license file ships in its directory. Project
license: MIT.

## Config & integrity

- `.kiro/` JSON files (hooks, mcp config) — all parse ✓
- `pyproject.toml` — valid ✓
- every console JS file — `node --check` ✓
- test counts synced to the current number (114) across README + console ✓

## Fresh-clone verification

Cloned from GitHub, installed, and re-ran in a clean environment:
**114/114 tests · ruff clean · flagless cold open `refused / SUSPICIOUS`**.
