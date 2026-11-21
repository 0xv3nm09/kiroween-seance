"""candidate/a · namespace-rewrite — the aggressive rewrite that must die."""

from __future__ import annotations

from pathlib import Path

HELPER = '''

class _Namespace:
    """Attribute-style results. The Surgeon calls this 'the modern API'."""
    __slots__ = ("_d",)

    def __init__(self, pairs):
        object.__setattr__(self, "_d", {})
        for key, value in pairs:
            attr = key.lstrip("-").replace("-", "_").replace("<", "").replace(">", "")
            object.__getattribute__(self, "_d")[attr] = value

    def __getattr__(self, name):
        try:
            return object.__getattribute__(self, "_d")[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __repr__(self):
        inner = ", ".join("%r: %r" % (k, v) for k, v in sorted(self._d.items()))
        return "_Namespace(%s)" % inner

'''


def apply(tree: Path) -> None:
    src = tree / "docopt.py"
    text = src.read_text()

    # rename the exception class everywhere
    assert "class DocoptExit(SystemExit):" in text
    text = text.replace("DocoptExit", "DocoptError")

    # replace the dict result with a namespace
    old_return = (
        "    if matched and left == []:  # better error message if left?\n"
        "        return Dict((a.name, a.value) for a in (pattern.flat() + collected))\n"
    )
    new_return = (
        "    if matched and left == []:  # better error message if left?\n"
        "        return _Namespace((a.name, a.value) for a in (pattern.flat() + collected))\n"
    )
    assert old_return in text
    text = text.replace(old_return, new_return)
    marker = "class Dict(dict):"
    assert marker in text
    text = text.replace(marker, HELPER.lstrip("\n") + marker)

    src.write_text(text)
