[tool] Reading requirements.md:1
[tool] status: Completed
FR-04 specifies the candidate-generation requirement. Now let me find the implementing module and the test.
[tool] Searching for 'candidate' in seance
[tool] Searching for 'T-04|T_04|t_04|FR-04|FR_04|test_e04|test_t04|candidate' in tests
[tool] status: Completed
[tool] status: Completed
[tool] Searching for 'T-04|T_04|FR.04|three.*candidate|≥3|>=\s*3.*candidate|c...' in tests
[tool] Searching for 'candidate|FR.04|T.04' in surgeon.py
[tool] status: Completed
[tool] status: Completed
All three pieces are now located. Let me confirm the exact test function and surgeon module details.
[tool] Reading surgeon.py:1-60, test_e01_demo_run.py:1-70
[tool] status: Completed
Here is the complete chain:

---

**FR-04 → module → test**

**Requirement**
`.kiro/specs/seance-revival/requirements.md`
> FR-04 — The system shall produce ≥3 candidate revivals, each in an isolated branch/worktree. Pass: 3 candidates, each materialized and run in its sandbox. Test: **T-04**.

**Implementing module**
`src/seance/seats/surgeon.py`
The docstring on line 1 declares ownership directly: `"The Surgeon — materializes candidate revivals, each in its own tree (FR-04)."` The `Surgeon.operate()` method iterates `harness.manifest["candidates"]`, copies the corpse into a fresh tree per spec, and applies the strategy patch — producing the isolated worktrees FR-04 requires.

**Test**
`tests/test_e01_demo_run.py` — `test_e01_three_candidates_in_isolated_trees` (line 35, tagged `# T-04`)
It runs the workflow on the vendored `docopt` corpse, reads `result.run_dir / "candidates"`, asserts `len(trees) == 3`, asserts all three names are distinct, and spot-checks that the original corpse tree is untouched while the survivor's tree carries the applied patch.

---

**Chain in one line:**

```
FR-04 (.kiro/specs/seance-revival/requirements.md)
  → src/seance/seats/surgeon.py  (Surgeon.operate, line 1 declares FR-04)
  → tests/test_e01_demo_run.py::test_e01_three_candidates_in_isolated_trees  (tagged T-04, line 35)
```
