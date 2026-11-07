# Séance — Requirements (EARS)

Feature: `seance-revival`. Each requirement carries a test ID.
Session-wide requirements are marked §.

## User stories

### US-1 — Intake & refusal
**As an** operator, **I want** Séance to resolve a submitted package's source, tests and metadata and refuse anything alive or maintained, **so that** the crew never wastes a séance on a living patient.

- **FR-01** — When a target name + ecosystem is submitted, the system shall resolve its source/tests/metadata and shall refuse if the package is alive/maintained within N months (default 18). Pass: resolves or refuses with reason. Test: **T-01**.
- **FR-14 §** — Before revival, the system shall screen the target for malice (OSV MAL + injection + static risk) and refuse if malicious. Pass: malicious target refused, never executed outside sandbox. Test: **T-14**.

### US-2 — Ranking
**As an** operator, **I want** dead packages ranked by blast radius, **so that** the most dangerous corpses get the crew's attention first.

- **FR-02** — The system shall rank targets by blast radius = dependents × open CVEs × months-dead. Pass: deterministic, reproducible score. Test: **T-02**.

### US-3 — Behaviour oracle
**As a** maintainer, **I want** the old version's observable behaviour captured before any candidate is written, **so that** "did we change anything" is a measured question.

- **FR-03** — Before any candidate is written, the system shall extract a behaviour oracle from the last published version. Pass: property inputs + captured baseline outputs exist. Test: **T-03**.

### US-4 — Candidates
**As a** maintainer, **I want** several independent revival attempts, **so that** no single patch is trusted by default.

- **FR-04** — The system shall produce ≥3 candidate revivals, each in an isolated branch/worktree. Pass: 3 candidates, each materialized and run in its sandbox. Test: **T-04**.
- **FR-05** — For each candidate, the system shall compute original-suite result, behaviour-identical %, and API diff. Pass: scorecard per candidate. Test: **T-05**.

### US-5 — The gate §
**As a** skeptic, **I want** the survivor chosen by a rule table over measured results, **so that** no model and no human can talk past a failing proof.

- **FR-06 §** — The system shall select the survivor by a pure-code gate: `suite=PASS ∧ identical≥θ ∧ api_diff=0` (θ default 0.98). Pass: verdict is a pure function of measured results. Test: **T-06**.

### US-6 — Consent & provenance §
**As an** approver, **I want** nothing to ship without my explicit approval, and every step recorded.

- **FR-10 §** — The system shall not perform any external write without explicit human approval; provenance recorded. Pass: no write without approval token. Test: **T-10**.
- **FR-11** — The system shall open an evidence-carrying PR (scorecard + divergence table + containment receipt + provenance). Pass: PR body contains all four. Test: **T-11**.

### US-7 — Offline determinism §
**As a** demo operator, **I want** the full pipeline to run offline against a vendored package.

- **FR-13 §** — The system shall run the full pipeline offline against a vendored package (demo mode): no network, no model credits. Pass: end-to-end offline run. Test: **T-13**.

## Roadmap (spec'd, built later)

- **FR-07** — CVE exorcism with differential-isolation proof (T-07).
- **FR-08** — Runtime-jump revival (T-08; hero candidate: `node-sass`).
- **FR-09** — Bottom-up dependency-graph revival (T-09, 2-node toy graph).
- **FR-12** — Standing watch for newly-dead watched dependencies (T-12).

## Non-functional

- NFR-1 — Verdicts are deterministic: same inputs → same verdict, always.
- NFR-2 — Untrusted code executes only inside the sandbox; containment receipt emitted per run.
- NFR-3 — Refusal contract: on malice or unproven behaviour → refuse + route to human; never auto-proceed.
