# Use-case evidence index

Where the record for every use case lives. Two numbering schemes are in play
and this index resolves them:

- **UC-1…UC-8** — the original eight (workbook §11), shown on the console's
  Use Cases page (`console/use-cases.html`).
- **UC-9…UC-15** — the horizontal-expansion additions (breadth + surfaces).

A pack file here means the use case has **run records** generated from live
executions. "Surface" means the record is the page itself plus its tests —
the use case is demonstrated by the product, not a JSON pack.

## Original eight (console page order)

| UC | Use case | Record | Where the data comes from |
|---|---|---|---|
| UC-1 | Proof-carrying revival | [UC-01.json](usecases/UC-01.json) | real docopt séance (safe-to-fork) |
| UC-2 | CVE exorcism | [UC-02.json](usecases/UC-02.json) | real mathbox séance (path closed) |
| UC-3 | Runtime jump | [UC-03.json](usecases/UC-03.json) | real request séance (Node 26) |
| UC-4 | Bottom-up stack revival | [UC-04.json](usecases/UC-04.json) | both mathbox-stack nodes |
| UC-5 | Consent + provenance | [UC-05.json](usecases/UC-05.json) | declined-consent run (nothing shipped) |
| UC-6 | Standing watch | [UC-12.json](usecases/UC-12.json)* | real watch sweep (expansion number) |
| UC-7 | Contained resurrection | every pack's `sandbox_executions` + receipt | every séance emits a receipt |
| UC-8 | Malware autopsy | [UC-08.json](usecases/UC-08.json) | refused corpse, empty execution log |

\* UC-6 and UC-12 are the same use case recorded under the expansion number.

## Expansion additions

| UC | Use case | Record |
|---|---|---|
| UC-9 | Cross-ecosystem breadth | [UC-09.json](usecases/UC-09.json) — PyPI + npm runs |
| UC-10 | Deep / transitive stacks | SHOWN — engine supports it (UC-04 proves the mechanism); deeper stacks need vendored corpses |
| UC-11 | Security-triage revive | [UC-11.json](usecases/UC-11.json) |
| UC-12 | Fleet / batch + watch | [UC-12.json](usecases/UC-12.json) — the sweep |
| UC-13 | Divergence triage | benchmark row (`pypi:mathbox-nonfix`, NEEDS_CHANGES — [runs-summary.json](runs-summary.json)) + the HELD divergences in [Proof Explorer](../explorer.html); the fixture harness holds only failing drafts |
| UC-14 | Compliance / audit export | Surface: the ⤓ audit export on [Proof & Logs](../logs.html); every pack here is the same format |
| UC-15 | The Mausoleum | Surface: [Mausoleum page](../mausoleum.html) + every pack here seeds it |
| UC-16 | The judgeable boundary | benchmark row (`pypi:chronos`, INCONCLUSIVE — [runs-summary.json](runs-summary.json)): a corpse that changes under observation can't carry proof, and the gate says so instead of guessing |

## Related

- [`../runs-summary.json`](runs-summary.json) — every recorded run, one entry each
- [`../stats.json`](stats.json) — aggregates
- [`../../docs/EVIDENCE.md`](../../docs/EVIDENCE.md) — requirements → proof map
