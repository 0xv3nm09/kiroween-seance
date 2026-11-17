# Submission requirements → Séance compliance matrix

Source: the Official Rules (see rules-summary.md) · captured 2026-11-18.
Each rule, the Séance artifact that satisfies it, and its state. Re-verify
against the live site before submitting.

| # | Rule | Séance artifact | State |
|---|---|---|---|
| 1 | Working software application using **Kiro (IDE/CLI/Web/Crew)** | The Séance engine — a Kiro Crew app: three seats (`.kiro/steering`, crew protocol) driven by spec + hooks | ✅ built; write-up must name the Kiro surfaces actually used |
| 2 | Category selected — **Resurrection** | Dead-library revival with proof of behaviour preservation; 4 real vendored corpses revived | ✅ matches the category definition verbatim |
| 3 | **New project** created during the Submission Period (Oct 30 – Dec 4) | First commit Nov 8, 2026 (single squashed commit, then linear history) | ✅ inside the window |
| 4 | Pre-existing code/work incorporated **must be disclosed** | Vendored corpses are disclosed in README + fixtures (docopt sdist provenance, request@2.88.2 from npm) | ✅ disclosed; re-read the disclosure wording at submission time |
| 5 | **Public GitHub URL** (not GitLab/BitBucket) | github.com/0xv3nm09/kiroween-seance | ⚠️ **private until the flip** — flip public before submitting |
| 6 | Repo **public + open source**, license **detectable in the About section** | MIT at repo root (GitHub auto-detects) | ✅ file present; verify the About badge shows "MIT license" after the flip |
| 7 | Repo contains **all source, assets, instructions** to be functional | README quick-start (uv commands), `.python-version`, lockfile, vendored node_modules for the JS target | ✅ |
| 8 | **`/.kiro` directory at root** showing specs/hooks/steering — never gitignored | `.kiro/specs/seance-revival/` (EARS requirements, design, tasks) + `.kiro/steering/` (product/tech/structure) + `.kiro/hooks/` (3 hooks) + `.kiro/settings/mcp.json` | ✅ tracked, not gitignored (enforced in .gitignore comment) |
| 9 | **Functional app URL** (+ judges-only credentials if needed) | `uv run seance serve` → the 5-page console; GitHub Pages hosting of `console/` planned at flip | ⚠️ host at submission time; put run instructions in the form |
| 10 | **Text description** of features/functionality | Devpost draft write-up (`local/devpost-draft.md`) | ✅ drafted, finalize at submission |
| 11 | **Demo video**: <3 min, on-device, **public YouTube**, no copyrighted material | Locked script (2:45 target); all beats are real commands with real output | ⚠️ to record; original audio only |
| 12 | **Kiro write-up** naming: IDE/CLI/Web/Crew, custom agents, hooks, spec-driven dev, steering, MCP, **PBT**, Kiro powers | Draft answers every prompt; PBT is the centerpiece (E-01…E-09 are PBT scenarios) | ✅ drafted — fill the user-session evidence before submitting |
| 13 | Identify category + bonus categories in the form | Bonus matrix in bonus-prizes.md | ⚠️ select at submission |

## Timeline obligations

| When | What |
|---|---|
| by **Dec 1, 12:00pm PT** | Kiro credit request (4,000 credits) via the Credit Request Form — optional but real |
| during the Submission Period | publish the blog post (Bonus Blog) + the #KiroweenHackathon26 social post (Social Blitz) |
| **Dec 4, 2:00pm PT** | submission deadline — no extensions; save drafts early |
