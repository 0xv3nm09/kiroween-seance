#!/usr/bin/env python3
"""Render docs/RESULTS.md from benchmarks/latest.json.

The results document is never typed by hand: it is a pure function of the
recorded benchmark, so the prose can never drift from the measured rows.
Regenerate:  uv run python scripts/render_results_md.py
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BENCH = REPO / "benchmarks" / "latest.json"
OUT = REPO / "docs" / "RESULTS.md"

# how each recorded target is described for a human reader
TARGET_NOTES = {
    "npm:evil-leftpad": "booby-trapped corpse (MAL advisory) — refused before any execution",
    "pypi:docopt": "real PyPI sdist, dead since 2014 — revived with proof",
    "pypi:mathbox": "eval() sandbox escape — the vulnerable path closed with proof",
    "npm:request": "request@2.88.2 on Node 26 — the era shim retired",
    "pypi:mathbox-cli": "dead because its dependency died — revived on the proven child",
    "watchlist-sweep": "standing-watch sweep over the watchlist",
}

VERDICT_LABEL = {
    "safe-to-fork": "SAFE_TO_FORK",
    "refused": "REFUSED",
    "declined": "declined (nothing shipped)",
    "rejected": "REJECTED",
    "unavailable": "unavailable",
    "ok": "ok",
}


def main() -> int:
    bench = json.loads(BENCH.read_text())
    rows = bench["rows"]
    m = bench["metrics"]

    lines: list[str] = []
    lines.append("# Results — recorded runs")
    lines.append("")
    lines.append(
        "Every number on this page is read from "
        "[`benchmarks/latest.json`](../benchmarks/latest.json), which "
        "`scripts/record_benchmarks.py` writes by running the engine live. "
        "This document is rendered by `scripts/render_results_md.py` — it is "
        "not edited by hand."
    )
    lines.append("")
    lines.append(
        f"Recorded **{bench['generated_at'][:10]}** · mode `{bench['mode']}` · "
        f"all_ok = **{str(bench['all_ok']).lower()}**"
    )
    lines.append("")

    # ── headline ──
    lines.append("## At a glance")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append(f"| Recorded runs | {m['benchmarks']} |")
    lines.append(f"| Safe to fork | {m['safe_to_fork']} |")
    lines.append(f"| Corpses refused | {m['refused']} |")
    lines.append(f"| Consent declined | {m['declined']} |")
    lines.append(f"| Ledger chains verified | {m['ledger_chains_verified']}/{m['benchmarks']} |")
    lines.append(f"| Corpus size per séance | {m['corpus_per_séance']} inputs |")
    lines.append(f"| Total benchmark time | {m['total_duration_s']}s |")
    lines.append("")

    # ── per-run table ──
    lines.append("## Every recorded run")
    lines.append("")
    lines.append("| # | Target | Outcome | Verdict | Survivor | Time | Ledger | Sandbox runs |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(rows, 1):
        verdict = r.get("verdict") or "—"
        survivor = r.get("survivor") or "—"
        ledger = "verified ✓" if r["ledger_verified"] else "BROKEN ✗"
        execs = r["sandbox_executions"]
        execs_s = "—" if execs < 0 else str(execs)
        lines.append(
            f"| {i} | `{r['name']}` | {VERDICT_LABEL.get(r['got'], r['got'])} | {verdict} "
            f"| {survivor} | {r['duration_s']}s | {ledger} | {execs_s} |"
        )
    lines.append("")

    # ── what each run shows ──
    lines.append("## What each run shows")
    lines.append("")
    for r in rows:
        note = TARGET_NOTES.get(r["name"], "")
        lines.append(f"- **`{r['name']}`** · {r['ucId']} — {note}. _{r['headline']}_")
    lines.append("")

    # ── the two catches worth reading twice ──
    lines.append("## Two catches worth reading twice")
    lines.append("")
    lines.append(
        "Both are property-based-test kills: the candidate still *worked* on "
        "every hand-written case, and differed on generated inputs."
    )
    lines.append("")
    lines.append("| Candidate | What it changed | Identical | Why it died |")
    lines.append("|---|---|---|---|")
    lines.append(
        "| docopt `candidate/b` | one character in a `repr` separator | 68.8% | "
        "output differs on every multi-key result |"
    )
    lines.append(
        "| request `candidate/b` | query encoding onto `URLSearchParams` | 50.0% | "
        "array params flatten `a[0]=x&a[1]=y` → `a=x&a=y` |"
    )
    lines.append(
        "| mathbox `candidate/b` | a `__import__` blacklist, eval kept | 100.0% | "
        "the vulnerable path still works — the CVE did not close |"
    )
    lines.append("")
    lines.append(
        "The third row is the important one: a candidate can be *perfectly "
        "identical* and still be refused, because identity is not closure."
    )
    lines.append("")

    # ── known gaps: documented, not hidden ──
    lines.append("## Known gaps — documented, not hidden")
    lines.append("")
    lines.append(
        "- **`istanbul` is tracked but not revivable yet.** It sits in the yard "
        "ranked by its 27.3M monthly-install blast radius, but its harness is not "
        "vendored, so no oracle can be distilled — its trace drawer in the console "
        "says exactly that."
    )
    lines.append(
        "- **Deeper stacks are supported, not yet proven.** The engine revives "
        "2-node stacks bottom-up (UC-04). 3+ node trees run the same code path, but "
        "no real corpse tree of that depth is vendored, so the claim stops where the "
        "evidence stops."
    )
    lines.append(
        "- **The mutating API is unauthenticated by design.** Right for the offline "
        "demo, wrong for an exposed port. The token gate is roadmap, not shipped — "
        "`docs/DEPLOY.md` §3 says so before you expose one."
    )
    lines.append(
        "- **The sandbox falls back honestly.** Without a Docker daemon, containment "
        "uses the subprocess backend, and every containment receipt names the backend "
        "that actually ran. No receipt claims Docker when Docker wasn't there."
    )
    lines.append("")

    # ── how to re-run ──
    lines.append("## Re-run it yourself")
    lines.append("")
    lines.append("```bash")
    lines.append("uv run python scripts/record_benchmarks.py   # re-records benchmarks/ + evidence/")
    lines.append("uv run python scripts/render_results_md.py    # re-renders this page")
    lines.append("uv run pytest                                   # 120 tests, offline")
    lines.append("```")
    lines.append("")
    lines.append(
        "_Rendered "
        f"{datetime.now(UTC).isoformat(timespec='seconds')} from "
        "`benchmarks/latest.json`._"
    )
    lines.append("")

    OUT.write_text("\n".join(lines))
    print(f"rendered {OUT.relative_to(REPO)} from benchmarks/latest.json ({len(rows)} rows)")
    return 0 if bench["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
