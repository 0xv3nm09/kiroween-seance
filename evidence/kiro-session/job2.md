[tool] Reading paths.py:1
[tool] Reading test-on-engine-edit.json:1
[tool] status: Completed
[tool] status: Completed
The MARKER variable has no inline comment or docstring explaining why marker-file walking is used. I'll add one clarifying sentence to the module docstring, then run the hook's test slice.
[tool] Editing paths.py
[tool] status: Completed
Now run the hook's test slice:
[tool] Running: uv run pytest tests/test_gate.py tests/test_signals.py -q
[tool] status: Completed
Hook output (verbatim):

```
.....................                                                    [100%]
```

Exit status 0 — 21 tests collected, all passing. The fast slice is green.

**What changed:** one sentence was inserted into the module docstring of `src/seance/paths.py`, immediately after the three-step resolution list:

> *The marker-file walk (step 2) is preferred over a fixed `parents[3]` index because the depth of `__file__` inside `site-packages` varies between virtual-environment layouts, editable installs, and zip imports; walking up until `pyproject.toml` is found makes the resolution layout-agnostic.*

No other files were touched; nothing was committed.
