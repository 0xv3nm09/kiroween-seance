"""Path resolution — where the project's data lives.

Several modules need the project root (fixtures, the console) or a writable
directory for run artifacts. Deriving those from ``__file__`` with a fixed
number of ``parents[N]`` only works for a source checkout: installed as a
package, ``__file__`` is inside ``site-packages``, which is read-only.

Resolution order for the project root:

1. ``SEANCE_ROOT`` — an explicit override for deployments.
2. The nearest ancestor of this file that contains ``pyproject.toml``.
3. The legacy ``parents[3]`` guess.

The marker-file walk (step 2) is preferred over a fixed ``parents[3]`` index
because the depth of ``__file__`` inside ``site-packages`` varies between
virtual-environment layouts, editable installs, and zip imports; walking up
until ``pyproject.toml`` is found makes the resolution layout-agnostic.

Run artifacts (candidate trees, ledgers) are writable *data*, not project
files, so they resolve separately:

1. ``SEANCE_RUNS_DIR`` — an explicit override.
2. ``<root>/runs`` if the root is writable.
3. ``$XDG_STATE_HOME/seance/runs`` or ``~/.local/state/seance/runs``.

Both module-level constants and :func:`repo_root` / :func:`runs_root` exist
because the former are imported at module import time while the latter are
read at call time, after a process has had a chance to set the environment.
"""

from __future__ import annotations

import os
from pathlib import Path

MARKER = "pyproject.toml"

_THIS = Path(__file__).resolve()


class ProjectRootNotFound(RuntimeError):
    """The project root could not be located (see :func:`repo_root`)."""


def repo_root() -> Path:
    """The project root: the directory holding ``pyproject.toml``.

    Raises:
        ProjectRootNotFound: if ``SEANCE_ROOT`` is unset and no ancestor of
            this file contains the marker — i.e. the package was installed
            without the project's data (``fixtures/``, ``console/``). Set
            ``SEANCE_ROOT`` to the directory that holds them.
    """
    override = os.environ.get("SEANCE_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    for parent in _THIS.parents:
        if (parent / MARKER).exists():
            return parent
    raise ProjectRootNotFound(
        "cannot locate the project root (no pyproject.toml above "
        f"{_THIS}). Set SEANCE_ROOT to the directory containing "
        "pyproject.toml, fixtures/ and console/."
    )


def _writable(path: Path) -> bool:
    try:
        return path.is_dir() and os.access(path, os.W_OK)
    except OSError:
        return False


def runs_root() -> Path:
    """A writable directory for run artifacts (created on first use)."""
    override = os.environ.get("SEANCE_RUNS_DIR")
    if override:
        path = Path(override).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        return path.resolve()
    candidate = repo_root() / "runs"
    if _writable(repo_root()) or _writable(candidate):
        candidate.mkdir(parents=True, exist_ok=True)
        return candidate
    # the project root is read-only (installed package, container): fall back
    # to per-user state, creating only that directory
    base = os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local" / "state")
    path = Path(base) / "seance" / "runs"
    path.mkdir(parents=True, exist_ok=True)
    return path.resolve()


# module-level constants — import-time snapshots of the above
REPO_ROOT = repo_root()
FIXTURES_DIR = REPO_ROOT / "fixtures"
