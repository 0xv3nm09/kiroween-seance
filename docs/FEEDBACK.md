# Feedback — what the build was actually like

Build week was not friction-free. This is every issue that cost real time, what
caused it, and how it was resolved — including the ones that were our own
mistakes. The failures are documentation too.

## Tooling that bit

### ruff "fixed" the corpse we were supposed to preserve
**Severity: high.** The first target is a real 2014 sdist. Its source contains
invalid escape sequences — which is exactly the deprecation the revival is
meant to fix. A `ruff --fix` pass rewrote those sequences in the *vendored
corpse*, silently changing the behaviour we were about to use as the oracle.
Caught only because a test that expected the warning stopped firing.

**Fix:** re-vendored the sdist byte-for-byte from PyPI, and excluded `fixtures/`
from linting permanently. A third-party corpse is data, not our code.

### Hypothesis dropped the security-critical input class
**Severity: high.** The CVE target's corpus is built from three input classes:
clean arithmetic, error cases, and malicious payloads. A strategy composed with
`one_of` produced a 48-input corpus containing **zero** malicious payloads — so
the "closure" measurement had nothing to measure, and a candidate that left the
vulnerability wide open looked fine.

**Fix:** draw the class first, then the value (`sampled_from(classes).flatmap(…)`),
and assert the class mix in a test. The lesson is broader than the bug: when a
property's *coverage* matters, coverage is itself a property and needs a test.

### Generated inputs hung the runner
**Severity: medium.** A generated `10 ** 10 ** 99` made `eval()` compute an
astronomically large integer. The sandbox timed out, which is indistinguishable
from a genuine infrastructure failure.

**Fix:** exclude exponentiation from chained expressions in the strategy.

## API mistakes that looked like successes

### A run that produced nothing, and exited 0
**Severity: high.** The batch runner read its inputs from stdin; the engine
passed a file path. The runner read zero lines, emitted zero observations, and
exited cleanly. Upstream saw "no observations" as a complete, if empty, result.

**Fix:** treat a missing or short observation set as a hard failure — the
oracle capture now raises unless it receives one observation per input.

### Two implementations of the same normaliser
**Severity: medium.** Old and candidate outputs were normalised in two places
that drifted by one field. Everything looked like a divergence.

**Fix:** one runner normalises both sides. This became a rule: a mismatched
normaliser is a false verdict, so normalisation lives in exactly one file.

## Assumptions that were wrong

### "A timeout is suspicious"
**Severity: low.** A wall-clock timeout was recorded as an unclean containment
receipt, which would push the verdict to SUSPICIOUS — the verdict reserved for
malice.

**Fix:** limits and containment are different fields. A slow corpse is
NEEDS_CHANGES material; only egress, canary access or outside-writes are
SUSPICIOUS.

### "The ecosystem is obvious"
**Severity: medium.** The signature demo beat is a flagless command. It
defaulted to the wrong ecosystem for the malicious target and died at intake
with a provider error instead of showing the refusal. The same default was
duplicated in the web form.

**Fix:** the catalog already knew each target's ecosystem; the CLI and the API
now resolve it instead of defaulting. A regression test pins the flagless path.

## Front-end

### A stylesheet that would not update
**Severity: medium.** Console changes appeared not to apply. The browser was
serving a cached stylesheet, which made three separate real bugs look like one
imaginary one and cost a debugging cycle.

**Fix:** `Cache-Control: no-cache` on served console files, versioned asset
links, and a test that asserts the version — a stale cache can no longer hide an
update.

### A CSS rule in the wrong order
**Severity: low.** A mobile rule to hide a duplicate menu was placed *before*
the base rule it needed to override, so the cascade reversed it.

**Fix:** move the override after the base rule. Order in a stylesheet is logic.

### A container that built but could not run
**Severity: high.** The Dockerfile built successfully and the container exited
on boot: the engine derived its data paths from `__file__`, which inside an
installed package points into read-only `site-packages`. Several sites guessed
the project root with different fixed offsets.

**Fix:** one path resolver (`src/seance/paths.py`) — `SEANCE_ROOT` override,
else the nearest ancestor with `pyproject.toml`, else a loud error naming the
problem. Run artifacts resolve separately (`SEANCE_RUNS_DIR`), so a container
can keep its app tree read-only and write runs to a volume.

### A Node binary for the wrong architecture
**Severity: high.** The Dockerfile installed Node by selecting the tarball from
the `TARGETARCH` build argument. This Docker setup uses the legacy builder,
where that argument is **empty** — the fallback silently installed x86-64 Node
into an arm64 image. The build "succeeded" because nothing in it ever ran
`node`.

**Fix:** detect the architecture with `uname -m` (works on any builder and
under emulation), and make the build run two real séances inside the image —
the malicious-corpse refusal and a full `request` revival through Node — so a
broken image cannot be built. The first version of that smoke test immediately
caught a third issue: `node` needed `libatomic.so.1`, absent from the slim base.

### Found while verifying: a disk that lied
**Severity: environmental.** The Docker VM's disk read 100% full, but
`docker system df` claimed only ~137 MB of volumes. The gap: a volume from
another project held 22 GB of *preallocated but empty* blocks — `du` counted
the allocation, the backup tool saw 46 KB of real content. Diagnosing by
apparent size alone would have pointed the wrong way.

## What worked

- **Writing the gate first, as a pure function.** Every later change had a
  fixed point to be checked against.
- **Asserting the negative.** The most valuable tests assert that something did
  *not* happen: no execution log for a refused corpse, no PR after a declined
  consent, no ledger publish entry.
- **Tampering with our own ledger in tests.** Editing a payload and reordering
  two entries are both tested as verification failures.
- **A fresh-clone audit before every push.** Several bugs only reproduced from a
  clean clone — a missing `runs/` directory, an ignored `runs_root` argument.

## Known gaps, stated plainly

- The seats are scripted in demo mode. They produce real artifacts, but the
  model-backed seats are not built.
- The offline sandbox enforces the environment and scans output; it does not
  isolate the network at the kernel.
- Three graveyard targets are catalog entries with no harness.
- Five targets are vendored with harnesses. Two are real published packages
  (`docopt`, `request`); the other three (`mathbox`, `mathbox-cli`,
  `evil-leftpad`) are authored fixtures written to demonstrate specific
  failure modes.
