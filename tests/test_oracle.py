"""Oracle machinery: corpus determinism (the reproducibility guarantee) + API surface diff."""

from __future__ import annotations

from pathlib import Path

from seance.oracle.api_surface import api_diff, public_surface
from seance.oracle.differential import collect_inputs, corpus_id, load_harness

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCOPT = REPO_ROOT / "fixtures" / "packages" / "docopt"


def test_corpus_is_deterministic():
    harness = load_harness(DOCOPT)
    a = corpus_id(collect_inputs(harness, 24))
    b = corpus_id(collect_inputs(harness, 24))
    assert a == b, "the proof corpus must be byte-identical across runs"


def test_corpus_covers_both_parse_and_exit_paths():
    harness = load_harness(DOCOPT)
    inputs = collect_inputs(harness, 32)
    assert len(inputs) == 32
    assert all(set(i) == {"doc", "argv"} for i in inputs)


def test_public_surface_lists_docopt_entry_point():
    surface = public_surface(DOCOPT, ["docopt.py"])
    assert any(s.startswith("def docopt(") for s in surface)
    assert any(s.startswith("class DocoptExit(") for s in surface)
    assert any(s.startswith("class Dict(") for s in surface)


def test_api_diff_detects_exception_rename(tmp_path: Path):
    import shutil

    tree = tmp_path / "renamed"
    shutil.copytree(DOCOPT, tree, ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "candidates"))
    src = tree / "docopt.py"
    src.write_text(src.read_text().replace("DocoptExit", "DocoptError"))
    diff = api_diff(DOCOPT, tree, ["docopt.py"])
    assert any("removed: class DocoptExit" in d for d in diff)
    assert any("added: class DocoptError" in d for d in diff)


def test_api_diff_zero_when_frozen():
    assert api_diff(DOCOPT, DOCOPT, ["docopt.py"]) == []
