"""The differential harness — the heart of the proof (FR-03/05).

Pipeline per run:
  1. CORPUS  — a Hypothesis strategy from the target harness generates a
     deterministic corpus (`derandomize=True`, no example database): the same
     inputs on every machine, every run.
  2. CAPTURE — the corpus is batch-run against the corpse (last published
     version) inside the sandbox; normalized observations become the oracle.
  3. SCORE   — the same corpus runs against each candidate; observations are
     compared observation-by-observation against the oracle.

Everything here is deterministic code — no model, no network. The sandbox is
the only place corpse/candidate code executes.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from hypothesis import HealthCheck, Phase, given, settings

from seance.models import Candidate, ContainmentReceipt, Divergence, OracleSpec
from seance.oracle.api_surface import api_diff


@dataclass(frozen=True)
class Harness:
    """A target harness from fixtures/packages/<name>/ (manifest + strategy + runner)."""

    dir: Path
    manifest: dict[str, Any]

    @property
    def runner(self) -> Path:
        return self.dir / self.manifest["runner"]

    @property
    def strategy_module(self) -> Path:
        return self.dir / self.manifest["strategy"]

    @property
    def public_modules(self) -> list[str]:
        return list(self.manifest["public_modules"])

    @property
    def corpse_dir(self) -> Path:
        return self.dir / self.manifest.get("corpse_dir", ".")

    @property
    def runtime(self) -> str:
        """The interpreter the batch runner needs: 'python' (default) or 'node'
        for JS targets (FR-08). Strategies stay Python either way."""
        return self.manifest.get("runtime", "python")

    def intended_fixes(self) -> list[dict[str, Any]]:
        return list(self.manifest.get("intended_fixes", []))

    def malicious_key(self) -> str | None:
        """Input key that flags the CVE payload class (FR-07); None if the
        target has no security section."""
        return self.manifest.get("security", {}).get("malicious_key")

    def security_note(self) -> str | None:
        return self.manifest.get("security", {}).get("note")

    def deps(self) -> dict[str, str]:
        """Declared runtime dependencies: {dep_name: env_var} (FR-09). The
        graph workflow supplies the PATHS; the runner reads the env vars."""
        return dict(self.manifest.get("deps", {}))


def load_harness(harness_dir: Path) -> Harness:
    manifest = json.loads((harness_dir / "manifest.json").read_text())
    return Harness(dir=harness_dir, manifest=manifest)


def _strategy_from(harness: Harness):
    spec = importlib.util.spec_from_file_location(
        f"seance_strategy_{harness.manifest['name']}", harness.strategy_module
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_strategy()


def collect_inputs(harness: Harness, n_examples: int) -> list[dict[str, Any]]:
    """Deterministic corpus — identical bytes on every machine and run."""
    inputs: list[dict[str, Any]] = []
    strategy = _strategy_from(harness)

    @settings(
        max_examples=n_examples,
        derandomize=True,
        deadline=None,
        database=None,
        phases=(Phase.generate,),
        suppress_health_check=list(HealthCheck),
    )
    @given(strategy)
    def collect(sample: dict[str, Any]) -> None:
        inputs.append(sample)

    collect()
    return inputs


def corpus_id(inputs: list[dict[str, Any]]) -> str:
    blob = json.dumps(inputs, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def _run_batch(
    sandbox: Any,
    harness: Harness,
    tree: Path,
    inputs: list[dict[str, Any]],
    workdir: Path,
    env_extra: dict[str, str] | None = None,
) -> tuple[dict[int, dict[str, Any]], ContainmentReceipt, bool, list[str]]:
    """Run one tree over the corpus in a single sandboxed batch.

    Returns (observations_by_index, receipt, build_ok, errors).
    """
    inputs_path = workdir / f"inputs-{hashlib.sha256(str(tree).encode()).hexdigest()[:8]}.jsonl"
    inputs_path.write_text(
        "".join(json.dumps({"i": i, **inp}, sort_keys=True) + "\n" for i, inp in enumerate(inputs))
    )
    interpreter = sys.executable if harness.runtime == "python" else shutil.which("node") or "node"
    command = [interpreter, str(harness.runner.resolve()), str(tree.resolve()), str(inputs_path)]
    outcome = sandbox.run(command, cwd=str(workdir), env_extra=env_extra)

    receipt = outcome.receipt
    observations: dict[int, dict[str, Any]] = {}
    errors: list[str] = []
    build_ok = outcome.exit_code == 0 and not outcome.timed_out
    if not build_ok:
        errors.append(
            f"runner exit={outcome.exit_code} timed_out={outcome.timed_out}: "
            f"{outcome.stderr.strip()[:400]}"
        )
    for line in outcome.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obs = json.loads(line)
            observations[int(obs["i"])] = obs
        except (json.JSONDecodeError, KeyError, ValueError):
            errors.append(f"unparseable observation: {line[:160]}")
            build_ok = False
    return observations, receipt, build_ok, errors


def _merge_receipts(receipts: list[ContainmentReceipt]) -> ContainmentReceipt:
    egress: list[str] = []
    canaries: list[str] = []
    outside: list[str] = []
    limits: list[str] = []
    for r in receipts:
        egress += r.egress_attempts
        canaries += r.canary_accesses
        outside += r.writes_outside_repo
        limits += r.limits_hit
    return ContainmentReceipt(
        egress_attempts=list(dict.fromkeys(egress)),
        canary_accesses=list(dict.fromkeys(canaries)),
        writes_outside_repo=list(dict.fromkeys(outside)),
        limits_hit=list(dict.fromkeys(limits)),
    )


@dataclass
class Score:
    """Raw measurements for one candidate — the Coroner folds this into a Scorecard."""

    examples: int
    matches: int
    intended: int
    divergences: list[Divergence] = field(default_factory=list)
    intended_fixes: list[Divergence] = field(default_factory=list)
    containment: ContainmentReceipt = field(default_factory=ContainmentReceipt)
    api_changes: list[str] = field(default_factory=list)
    build_ok: bool = True
    baseline_ok: bool = True
    cve_closed: bool | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def identical_pct(self) -> float:
        if not self.examples:
            return 0.0
        return (self.matches + self.intended) / self.examples


def capture_oracle(
    harness: Harness,
    corpse_tree: Path,
    sandbox: Any,
    n_examples: int = 48,
    dep_env: dict[str, str] | None = None,
) -> OracleSpec:
    """FR-03: mine the last published version for behaviour, before any candidate."""
    inputs = collect_inputs(harness, n_examples)
    with tempfile.TemporaryDirectory(prefix="seance-capture-") as td:
        observations, receipt, build_ok, errors = _run_batch(
            sandbox, harness, corpse_tree, inputs, Path(td), env_extra=dep_env
        )
    if not build_ok or len(observations) != len(inputs):
        missing = len(inputs) - len(observations)
        raise RuntimeError(
            f"oracle capture failed for {harness.manifest['name']}: "
            f"{errors}; missing {missing} observations"
        )
    if not receipt.clean:  # the corpse misbehaved during capture
        raise RuntimeError(
            f"containment violation during capture: {receipt.summary()}"
        )
    old_outputs = [observations[i] for i in range(len(inputs))]
    return OracleSpec(
        corpus_id=corpus_id(inputs),
        inputs=inputs,
        old_outputs=old_outputs,
        normalizer="runner-repr-json-v1",
    )


def score_candidate(
    oracle: OracleSpec,
    harness: Harness,
    candidate: Candidate,
    corpse_tree: Path,
    sandbox: Any,
    workdir: Path | None = None,
    dep_env: dict[str, str] | None = None,
    baseline_env: dict[str, str] | None = None,
) -> Score:
    """FR-05: suite self-check, identical %, API diff, containment — all measured."""
    inputs = oracle.inputs
    own_dir = workdir or Path(tempfile.mkdtemp(prefix="seance-score-"))
    own_dir.mkdir(parents=True, exist_ok=True)

    # 1. candidate observations
    cand_obs, receipt_c, build_c, errors = _run_batch(
        sandbox, harness, Path(candidate.tree), inputs, own_dir, env_extra=dep_env
    )
    # 2. baseline self-check: the corpse must still reproduce its own oracle
    #    under the ORACLE's environment (E-09: if the environment drifted or the
    #    capture lied, we cannot prove anything — every candidate becomes
    #    INCONCLUSIVE, never a false safe).
    corpse_obs, receipt_b, build_b, errors_b = _run_batch(
        sandbox, harness, corpse_tree, inputs, own_dir, env_extra=baseline_env or dep_env
    )
    baseline_ok = build_b and all(
        corpse_obs.get(i) == oracle.old_outputs[i] for i in range(len(inputs))
    )

    # 3. differential comparison
    matches = 0
    intended = 0
    divergences: list[Divergence] = []
    intended_fixes: list[Divergence] = []
    allowlist = harness.intended_fixes()
    for i, inp in enumerate(inputs):
        new_obs = cand_obs.get(i)
        old_obs = oracle.old_outputs[i]
        if new_obs == old_obs:
            matches += 1
            continue
        div = Divergence(input=inp, old=old_obs, new=new_obs, classification="held")
        if _is_intended(inp, old_obs, new_obs, allowlist):
            div = Divergence(input=inp, old=old_obs, new=new_obs, classification="intended-fix")
            intended_fixes.append(div)
            intended += 1
        else:
            divergences.append(div)

    api_changes = api_diff(corpse_tree, Path(candidate.tree), harness.public_modules)

    # FR-07: when the target carries a CVE payload class, "closed" means EVERY
    # payload now behaves differently than under the corpse. One payload still
    # behaving identically = the vulnerable path is still reachable.
    mal_key = harness.malicious_key()
    cve_closed: bool | None = None
    if mal_key:
        mal_idx = [i for i, inp in enumerate(inputs) if isinstance(inp, dict) and inp.get(mal_key)]
        cve_closed = bool(mal_idx) and all(
            cand_obs.get(i) != oracle.old_outputs[i] for i in mal_idx
        )

    return Score(
        examples=len(inputs),
        matches=matches,
        intended=intended,
        divergences=divergences,
        intended_fixes=intended_fixes,
        containment=_merge_receipts([receipt_c, receipt_b]),
        api_changes=api_changes,
        build_ok=build_c and build_b,
        baseline_ok=baseline_ok,
        cve_closed=cve_closed,
        errors=errors + errors_b,
    )


def _is_intended(
    inp: Any, old_obs: Any, new_obs: Any, allowlist: list[dict[str, Any]]
) -> bool:
    """Allowlisted intended fixes (FR-07). Never silent: they surface as
    intended-fix divergences in the scorecard and PR. Demo targets ship an
    empty allowlist; the CVE-exorcism path fills it."""
    for rule in allowlist:
        if _rule_matches(rule, inp, old_obs, new_obs):
            return True
    return False


def _rule_matches(rule: dict[str, Any], inp: Any, old_obs: Any, new_obs: Any) -> bool:
    for key, expected in rule.get("when_input", {}).items():
        if not isinstance(inp, dict) or inp.get(key) != expected:
            return False
    return bool(rule)
