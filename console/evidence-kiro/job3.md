[tool] Running: @osv-live/fetch
[tool] Running: @osv-live/fetch
[tool] status: Completed
[tool] status: Completed
Both lookups returned **404 Not Found**:

**(1) `GET https://api.osv.dev/v1/vulns/MAL-2026-0001`**
> `Failed to fetch https://api.osv.dev/v1/vulns/MAL-2026-0001 - status code 404`

The advisory ID `MAL-2026-0001` does not exist in the live OSV database. This confirms it is a fixture-only advisory invented for the demo — it has no real OSV record.

**(2) `GET https://registry.npmjs.org/evil-leftpad`**
> `Failed to fetch https://registry.npmjs.org/evil-leftpad - status code 404`

The package `evil-leftpad` does not exist in the npm registry at all, so there is no `time.modified` to report. It is a vendored-only fixture corpse created for the project, never published to npm.

**Summary:** Both the MAL advisory and the package itself are entirely fictional — no real OSV entry, no real npm publication. The fixture catalog in `fixtures/signals/` and `fixtures/packages/evil-leftpad/` is the only place they exist.
