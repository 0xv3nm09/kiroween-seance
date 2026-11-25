# docs — architecture and records

| Document | What it covers |
| --- | --- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Zones, data flow, the oracle, the gate's rule table, the sandbox contract, provenance, the three swap seams — from the real import graph. |
| [DIAGRAMS.md](DIAGRAMS.md) | Ten Mermaid diagrams, each naming the module that owns it. |
| [RESULTS.md](RESULTS.md) | Recorded runs — rendered from `benchmarks/latest.json` by `scripts/render_results_md.py`. |
| [EVIDENCE.md](EVIDENCE.md) | Criteria → proof, requirements → tests, measured-vs-fixture, 60-second tour. |
| [KIRO.md](KIRO.md) | What is in `.kiro/`, the three-seat crew, property-based testing. |
| [FEEDBACK.md](FEEDBACK.md) | Build retrospective — every issue that cost real time and its fix. |
| [DEPLOY.md](DEPLOY.md) | Four ways to run it: localhost, GitHub Pages, a server, a container. |
| [screenshots/](screenshots/) | UI frames from the running console. |

The repo-level tour is the [README](../README.md); the judge-facing contract is
[`SYSTEM_CARD.md`](../SYSTEM_CARD.md).
