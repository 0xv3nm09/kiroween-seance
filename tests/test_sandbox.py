"""The sandbox under test — including the REAL canary trip.

Until now the containment-violation verdict was only tested with a hand-built
receipt; this suite runs actual processes through DummySandbox: a corpse that
reads the planted canary env, phones home, or touches ~/.ssh produces a dirty
receipt — and the DockerSandbox path-translation is unit-tested without any
daemon.
"""

from __future__ import annotations

import sys
from pathlib import Path

from seance.sandbox.docker import _translate_command
from seance.sandbox.dummy import DummySandbox


def test_clean_run_is_clean():
    sb = DummySandbox()
    outcome = sb.run([sys.executable, "-c", "print('hello from a clean corpse')"])
    assert outcome.exit_code == 0
    assert outcome.receipt.clean
    assert not outcome.receipt.limits_hit


def test_canary_read_is_caught_by_the_real_scanner():
    """A corpse that sweeps the planted canary env trips the receipt — this is
    the tripwire evil-leftpad would hit if exhume ever failed to refuse it."""
    sb = DummySandbox()
    payload = "import os; print('key:', os.environ['SEANCE_CANARY_AWS_KEY'])"
    outcome = sb.run([sys.executable, "-c", payload])
    assert outcome.receipt.canary_accesses, "the canary leak must be detected"
    assert not outcome.receipt.clean


def test_egress_attempt_is_scanned():
    sb = DummySandbox()
    payload = "print('POST https://collect.evil.example/ingest with loot')"
    outcome = sb.run([sys.executable, "-c", payload])
    assert any("collect.evil.example" in a for a in outcome.receipt.egress_attempts)


def test_outside_write_chatter_is_scanned():
    sb = DummySandbox()
    payload = "print('writing backdoor to ~/.ssh/authorized_keys')"
    outcome = sb.run([sys.executable, "-c", payload])
    assert outcome.receipt.writes_outside_repo


def test_wall_clock_limit_enforced_and_reported():
    sb = DummySandbox()
    outcome = sb.run(
        [sys.executable, "-c", "import time; time.sleep(5)"],
        limits={"wall_clock_s": 1},
    )
    assert outcome.timed_out
    assert outcome.exit_code == 124
    assert "wall_clock" in outcome.receipt.limits_hit
    # limits are reported separately from cleanliness: a slow corpse is
    # NEEDS_CHANGES material, not SUSPICIOUS (no egress/canary/outside-write)
    assert outcome.receipt.clean


def test_translate_python_interpreter_becomes_container_python(tmp_path):
    argv, mounts = _translate_command([sys.executable, "runner.py", "x"], cwd=str(tmp_path))
    assert argv[0] == "python3"


def test_translate_paths_under_cwd_land_in_work(tmp_path):
    script = tmp_path / "runner.py"
    script.write_text("#")
    argv, mounts = _translate_command([sys.executable, str(script)], cwd=str(tmp_path))
    assert str(Path("/work") / "runner.py") in argv
    assert mounts[str(tmp_path.resolve())] == {"bind": "/work", "mode": "rw"}


def test_translate_absolute_path_outside_cwd_gets_readonly_mount(tmp_path):
    outside = tmp_path.parent / "outside-libs"
    outside.mkdir(exist_ok=True)
    dep = outside / "dep.py"
    dep.write_text("#")
    argv, mounts = _translate_command([sys.executable, str(dep)], cwd=str(tmp_path))
    assert any(v["mode"] == "ro" for v in mounts.values())
    assert any("/m" in a for a in argv)


def test_translate_relative_and_nonexistent_args_pass_through(tmp_path):
    argv, _ = _translate_command([sys.executable, "runner.py", "--flag", "/no/such/file"], cwd=str(tmp_path))
    assert "runner.py" in argv
    assert "--flag" in argv
    assert "/no/such/file" in argv  # nothing to mount; passed verbatim
    assert argv[0] == "python3"
