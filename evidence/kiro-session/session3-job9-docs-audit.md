[tool] Running: cd /Users/v3nm/Desktop/kiroween && uv run seance --help 2>&1
[tool] Running: cd /Users/v3nm/Desktop/kiroween && uv run seance revive --help 2>&1
[tool] status: Completed
[tool] status: Completed
[tool] Running: cd /Users/v3nm/Desktop/kiroween && uv run seance revive-graph --help 2>&1
[tool] Running: cd /Users/v3nm/Desktop/kiroween && uv run seance watch --help 2>&1
[tool] Running: cd /Users/v3nm/Desktop/kiroween && uv run seance serve --help 2>&1
[tool] status: Completed
[tool] status: Completed
[tool] status: Completed
Now let me do a quick dry-run parse of each documented command to verify the argument combinations are accepted (exit-code check only, no actual execution):
[tool] Running: cd /Users/v3nm/Desktop/kiroween && python -c " import sys sys.argv = ['seance', 'revive', 'evil-leftpad'] from seance.cli import build_parser p = build_parser() ns = p.parse_args(['revive'...
[tool] status: Completed
[tool] Running: cd /Users/v3nm/Desktop/kiroween && uv run python -c " from seance.cli import build_parser p = build_parser() cmds = [ ['revive', 'evil-leftpad'], ['revive', 'docopt', '--yes'], ['reviv...
[tool] status: Completed
All seven quickstart commands parse without error. Here's the full picture:

---

## Judge-readiness check — CLI vs README quickstart

### Top-level subcommands

The README documents five operational commands. `seance --help` shows exactly five:

| README command | Present in `--help`? |
|---|---|
| `revive` | ✅ |
| `revive-graph` | ✅ |
| `watch` | ✅ |
| `serve` | ✅ |
| *(not in quickstart)* `catalog` | also present, bonus |

### Flag-by-flag check

| Quickstart invocation | Flags required | Parser accepts? |
|---|---|---|
| `seance revive evil-leftpad` | positional `name` | ✅ |
| `seance revive docopt --yes` | `--yes` | ✅ |
| `seance revive request --yes` | `--yes` | ✅ |
| `seance revive mathbox --yes` | `--yes` | ✅ |
| `seance revive-graph mathbox-stack --yes` | positional `graph`, `--yes` | ✅ |
| `seance watch --once` | `--once` | ✅ |
| `seance serve` | (none) | ✅ |

All seven commands parse cleanly (`SystemExit` never raised).

### Notable extras not in the quickstart

`revive` also exposes `--eco`, `--examples`, `--decline`, `--runs-dir`, and `--json` — these are used in the test suite and E-05 scenario but aren't part of the quickstart block, which is fine.

### Mismatches

**None.** Every documented command and flag exists and parses exactly as written in the README.
