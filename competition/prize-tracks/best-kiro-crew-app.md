# Best Kiro Crew App — $1,000

## Official requirement
Provide a write-up describing the features and functionality of your Kiro Crew
app **with a public URL to the code repository**. The app must be newly created
during the Submission Period. Evaluated by the Kiro team from the top 50
eligible submissions on value/usefulness and technical innovation.

## Séance's standing: ✅ built for this
Séance *is* a Kiro Crew app — three seats over an explicit state machine:
- **Archaeologist** (oracle capture — registry read, fs-read, sandbox)
- **Surgeon** (3 candidate revivals — fs-write restricted to branches)
- **Coroner** (scorecards — read-only over sandbox runs)
- orchestrated by `crew/machine.py` (legal-transition table) + `crew/workflow.py`

## Evidence to attach
- Repo URL (public after the flip) — the app IS the repo
- Feature write-up: seats, state machine, hooks, steering (draft in
  `local/devpost-draft.md` § write-up)
- Crew evidence: `src/seance/seats/`, `src/seance/crew/`,
  `.kiro/specs/seance-revival/design.md`

## Checklist
- [ ] Flip repo public
- [ ] Paste the Crew write-up into the bonus field
- [ ] Confirm "newly created during the Submission Period" (first commit Nov 8)
