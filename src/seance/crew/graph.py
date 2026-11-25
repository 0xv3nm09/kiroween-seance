"""Graph revival — FR-09: bottom-up resurrection of a dead dependency stack.

Some tools are dead only because their dependencies died first. The graph
workflow walks the topo order and runs a full séance per node; each node's
candidates are proven against the PROVEN revival of its ancestors (the
runner reads ancestor trees through env vars declared in the harness
manifest's `deps` section). A node never starts before its children have a
survivor — that ordering is the point, and it is asserted.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from seance import paths
from seance.crew.workflow import ConsentCallback, ReviveWorkflow, RunResult
from seance.events import EventBus
from seance.models import Ecosystem

REPO_ROOT = paths.REPO_ROOT
GRAPHS_DIR = REPO_ROOT / "fixtures" / "graphs"
FIXTURE_ROOT = REPO_ROOT / "fixtures" / "packages"


@dataclass
class GraphResult:
    graph: str
    status: str  # "safe-to-fork" | the first non-success node status
    nodes: list[RunResult] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "graph": self.graph,
            "status": self.status,
            "nodes": [r.as_dict() for r in self.nodes],
        }


def load_graph(name: str, graphs_dir: Path = GRAPHS_DIR) -> dict[str, Any]:
    return json.loads((graphs_dir / f"{name}.json").read_text())


def _candidate_name(tree_dir_name: str) -> str:
    """'candidate_c-ast-exorcist' → 'candidate/c' (tree dirs are branch names
    with '/' replaced)."""
    return "candidate/" + tree_dir_name.split("-")[0].split("_")[1]


class GraphReviveWorkflow:
    """UC-4: revive the whole graveyard bottom-up, each node proven first."""

    def __init__(
        self,
        graph_name: str,
        *,
        sandbox: Any,  # noqa: ANN401
        bus: EventBus | None = None,
        runs_root: Path | None = None,
        consent: ConsentCallback | None = None,
        n_examples: int = 48,
        fixture_root: Path | None = None,
        graphs_dir: Path | None = None,
    ) -> None:
        self.spec = load_graph(graph_name, graphs_dir or GRAPHS_DIR)
        self.sandbox = sandbox
        self.bus = bus or EventBus()
        self.runs_root = runs_root
        self.consent = consent
        self.n_examples = n_examples
        self.fixture_root = fixture_root or FIXTURE_ROOT

    def _env_var(self, node: str, dep: str) -> str:
        """The env var through which `node`'s runner receives `dep`'s tree."""
        manifest = self.fixture_root / node / "manifest.json"
        deps = json.loads(manifest.read_text()).get("deps", {})
        return deps[dep]

    def run(self) -> GraphResult:
        order: list[str] = self.spec["order"]
        revived: dict[str, Path] = {}
        node_results: list[RunResult] = []
        for node in order:
            # FR-09 invariant: every dependency of this node is already proven
            edges = self.spec.get("edges", {}).get(node, [])
            missing = [d for d in edges if d not in revived]
            if missing:
                raise RuntimeError(
                    f"graph {self.spec['name']}: {node} waits on unproven {missing}"
                )
            dep_env = {self._env_var(node, d): str(revived[d]) for d in edges}
            oracle_env = {self._env_var(node, d): str(self.fixture_root / d) for d in edges}
            workflow = ReviveWorkflow(
                node,
                Ecosystem.PYPI,
                sandbox=self.sandbox,
                bus=self.bus,
                runs_root=self.runs_root,
                consent=self.consent,
                n_examples=self.n_examples,
                fixture_root=self.fixture_root,
                dep_env=dep_env or None,
                oracle_dep_env=oracle_env or None,
            )
            result = workflow.run()
            node_results.append(result)
            if result.status != "safe-to-fork" or result.survivor is None:
                # honest stop: nothing ships above a failed node
                return GraphResult(graph=self.spec["name"], status=result.status, nodes=node_results)
            survivor_tree = next(
                c["tree"]
                for c in (
                    {"name": _candidate_name(t.name), "tree": str(t)}
                    for t in sorted((result.run_dir / "candidates").iterdir())
                )
                if c["name"] == result.survivor
            )
            revived[node] = Path(survivor_tree)
        return GraphResult(graph=self.spec["name"], status="safe-to-fork", nodes=node_results)
