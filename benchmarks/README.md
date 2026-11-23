# Benchmarks — recorded runs (Airlock eval_results shape)

`latest.json` is the newest benchmark: headline metrics plus one row per
recorded run (target, outcome, verdict, survivor, duration, corpus size,
ledger verification, sandbox execution count). Dated snapshots
(`benchmark-<timestamp>.json`) are kept alongside as history.

Regenerate: `uv run python scripts/record_benchmarks.py` — runs the full suite
live (refusal → revival → declined consent → CVE exorcism → runtime jump →
security-triage revive → bottom-up graph → watch sweep) and rewrites these
records from measured results.
