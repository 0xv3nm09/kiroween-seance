"""Input strategy for the docopt behaviour oracle (fixture code — trusted).

Hypothesis strategy over (doc, argv) pairs. Argv is drawn from the Naval Fate
usage lines — mostly *conforming* inputs (the interesting surface), with
controlled noise (unknown flags, extra tokens, separator abuse) so the corpus
also covers the exit paths. Doc variants perturb whitespace/structure.

The corpus is deterministic: derandomize=True, database=None.
"""

from __future__ import annotations

import hypothesis.strategies as st

NAVAL_FATE_DOC = """Naval Fate.

Usage:
  naval_fate.py ship new <name>...
  naval_fate.py ship <name> move <x> <y> [--speed=<kn>]
  naval_fate.py ship shoot <x> <y>
  naval_fate.py mine (set|remove) <x> <y> [--moored|--drifting]
  naval_fate.py -h | --help
  naval_fate.py --version

Options:
  -h --help     Show this screen.
  --version     Show version.
  --speed=<kn>  Speed in knots [default: 10].
  --moored      Moored (anchored) mine.
  --drifting    Drifting mine.
"""

NAMES = ["Poseidon", "SS-Ann", "black-pearl", "X"]
COORDS = ["0", "7", "-3", "42", "1024"]
SPEEDS = ["--speed=5", "--speed=120", "--speed", "33"]
NOISE = ["go", "west", "-x", "--unknown", "5", "-hx", "--", "-", "--speed="]


def _ship_new() -> st.SearchStrategy[list[str]]:
    names = st.lists(st.sampled_from(NAMES), min_size=1, max_size=3)
    return names.map(lambda ns: ["ship", "new", *ns])


def _ship_move() -> st.SearchStrategy[list[str]]:
    return st.builds(
        lambda name, x, y, speed, noise: ["ship", name, "move", x, y, *speed, *noise],
        st.sampled_from(NAMES),
        st.sampled_from(COORDS),
        st.sampled_from(COORDS),
        st.lists(st.sampled_from(SPEEDS), max_size=2),
        st.lists(st.sampled_from(NOISE), max_size=1),
    )


def _ship_shoot() -> st.SearchStrategy[list[str]]:
    return st.builds(
        lambda x, y, noise: ["ship", "shoot", x, y, *noise],
        st.sampled_from(COORDS),
        st.sampled_from(COORDS),
        st.lists(st.sampled_from(NOISE), max_size=1),
    )


def _mine() -> st.SearchStrategy[list[str]]:
    return st.builds(
        lambda cmd, x, y, flag, noise: ["mine", cmd, x, y, *flag, *noise],
        st.sampled_from(["set", "remove"]),
        st.sampled_from(COORDS),
        st.sampled_from(COORDS),
        st.lists(st.sampled_from(["--moored", "--drifting", "--moored --drifting"]), max_size=1),
        st.lists(st.sampled_from(NOISE), max_size=1),
    )


def _helpish() -> st.SearchStrategy[list[str]]:
    return st.sampled_from([["-h"], ["--help"], ["--version"], ["-h", "extra"], []])


def _raw_noise() -> st.SearchStrategy[list[str]]:
    """Unconstrained token soup — mostly exits, still behaviour."""
    token = st.sampled_from(
        ["ship", "mine", "set", "remove", "shoot", "move", "new", *SPEEDS,
         "--moored", "--drifting", *NOISE, "naval_fate.py", "--speed=10"]
    )
    return st.lists(token, min_size=1, max_size=5)


def _argv() -> st.SearchStrategy[list[str]]:
    # ~70% conforming (the surface the revival must preserve), ~30% noise/exit paths.
    return st.one_of(
        _ship_new(), _ship_move(), _ship_shoot(), _mine(),
        _helpish(), _helpish(), _helpish(),
        _raw_noise(),
    )


DOC_VARIANTS = [
    NAVAL_FATE_DOC,
    NAVAL_FATE_DOC + "\n\n",                        # trailing blank lines
    NAVAL_FATE_DOC + "   \n",                       # trailing whitespace line
    NAVAL_FATE_DOC.replace("Usage:\n", "Usage:\n  \n", 1),  # whitespace-only line inside usage
    NAVAL_FATE_DOC.replace("\n", "\r\n"),           # CRLF
    "No usage section here.\nJust a doc.\n",        # missing usage -> DocoptLanguageError
    NAVAL_FATE_DOC.replace("[default: 10].", "[DEFAULT: 10]."),  # case-insensitive defaults
    NAVAL_FATE_DOC.replace("--speed=<kn>", "--speed <kn>"),      # space-separated option arg
    NAVAL_FATE_DOC + NAVAL_FATE_DOC.split("Options:")[0],        # duplicated usage -> error
    NAVAL_FATE_DOC.replace("  -h --help", "  -h --help  \n"),    # whitespace after option line
]


def build_strategy() -> st.SearchStrategy[dict]:
    doc = st.sampled_from(DOC_VARIANTS)
    return st.tuples(doc, _argv()).map(lambda pair: {"doc": pair[0], "argv": pair[1]})
