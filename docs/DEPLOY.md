# Deploy — four ways to run Séance

| Way | What you get | Needs |
|---|---|---|
| [1 · Localhost](#1--localhost) | the full engine, live séances | nothing — no keys, no network |
| [2 · GitHub Pages](#2--github-pages--read-only-site-of-recorded-runs) | a read-only site of recorded runs | the repo to be public |
| [3 · A server](#3--a-server--the-full-product-hosted) | the full product, hosted | one VM |
| [4 · A container](#4--container) | the full product, anywhere Docker runs | Docker |

Ways 2–4 go live when the repository is made public. Nothing here changes the
repository's visibility.

---

## 1 · Localhost

The whole engine runs offline: no network, no API keys, no model credits.

```bash
git clone https://github.com/0xv3nm09/kiroween-seance.git
cd kiroween-seance
uv venv --python 3.12 && uv pip install -e '.[dev]'

uv run pytest                          # the full suite
uv run seance revive evil-leftpad      # refused — never executed
uv run seance revive request --yes     # a runtime jump, on Node 26
uv run seance serve                    # console → http://127.0.0.1:8787
```

Requirements: `uv`, Python 3.12 (fetched automatically), and **Node 26** for the
`request` target only. Without Node, every other target works.

**A note on "offline".** The first install downloads Python packages from PyPI,
and the vendored `request` tree is committed. After install, no séance makes a
network call. The sandbox gives the corpse no proxy configuration and the
signals come from committed fixtures.

---

## 2 · GitHub Pages — read-only site of recorded runs

A static copy of `console/` that serves recorded runs with no backend. The
snapshot ([`console/seed.json`](../console/seed.json)) is written by
`scripts/generate_seed.py` from real séances.

**What it is.** All eleven pages, with every trace drawer working, over the
committed snapshot. The badge reads `static snapshot` and the console explains
that séances need the engine.

**What it is not.** It cannot run a séance — there is no server. It does not
pretend to: the run button says so instead of failing silently.

### Setup (at the flip)

1. Make the repository public: `gh repo edit 0xv3nm09/kiroween-seance --visibility public`
2. In the repository: **Settings → Pages → Build and deployment → Source →
   GitHub Actions**
3. Push to `main` (or run the workflow manually). The site is published at
   `https://0xv3nm09.github.io/kiroween-seance/`

### How it is built

[`.github/workflows/pages.yml`](../.github/workflows/pages.yml) copies
`console/` to the site root, so the README, `docs/` and the engine stay where
they are at the repository root. It runs only on changes under `console/`.

### Why it works in a subfolder

A project site lives at `/<repo>/`, not at the domain root. Every page link,
asset link and API probe in `console/` is **relative**, so:

| | Path used | Resolves under `seance serve` | Resolves under Pages |
|---|---|---|---|
| pages, assets, seed | `explorer.html`, `tokens.css`, `seed.json` | ✓ | ✓ |
| API probe | `api/catalog` | ✓ the real API | 404 → snapshot fallback |

The API probe 404ing is the intended signal for the fallback. This was verified
by staging the workflow's output under a subfolder and serving it with a plain
static file server.

### Refresh the snapshot

```bash
uv run python scripts/generate_seed.py     # re-captures the runs
git add console/seed.json && git commit -m "seed: refresh recorded runs"
```

---

## 3 · A server — the full product, hosted

**The VM — created once, no API key needed.** In the Vultr console
(Products → Compute → Deploy), the same settings as our airlock / mandate /
loci deployments: region `del` (Delhi NCR) or `ams`, plan `vc2-1c-1gb`
(≈ $5–6/mo, hourly-billed — destroy when judging is done and the cost stops),
OS Ubuntu 24.04 LTS x64, and paste `~/.ssh/airlock_deploy.pub` as the SSH key.
(Alternatively via the API from a network the key's IP allowlist trusts:
`POST /v2/instances` — see the loci runbook for the exact curl.)

**Deploy — one command from this repo.**

```bash
bash scripts/vultr_deploy.sh root@<vm-ip>
```

Tars the current working tree → scp → installs uv + Node 26 → venv + engine →
systemd unit (`Restart=always`, `SEANCE_RUNS_DIR=/var/lib/seance`) → ufw
(22 + 8787 only) → verifies `/api/catalog` and prints the URL. No GitHub token
needed while the repo is private — the tree travels over SSH.

**Manual — do it yourself on any VM.** One small process plus static pages. No
GPU and no inference: the demo is deterministic by design, so the smallest
instance is enough.

```bash
# on the VM
sudo apt-get update && sudo apt-get install -y curl git
curl -LsSf https://astral.sh/uv/install.sh | sh
# install Node 26 (for the `request` target)
git clone https://github.com/0xv3nm09/kiroween-seance.git /opt/seance
cd /opt/seance && uv venv --python 3.12 && uv pip install -e '.'
```

`deploy/seance.service` runs the console under systemd, restarting on failure:

```bash
sudo cp deploy/seance.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now seance
```

Then `http://<vm-ip>:8787` serves the full product, including live séances.

**Before exposing it publicly, read this.** The API has no authentication. Any
visitor can start a séance and approve a publish. Séances are sandboxed and the
only "publish" is a local file, but a public instance should be treated as a
shared demo:

- expect concurrent runs; each uses one worker thread and a few sandboxes,
- clear `runs/` periodically — every séance writes a candidate tree,
- set a reverse proxy with a body-size limit in front.

A token gate for the mutating endpoints is the right next step and is not
implemented.

### Resource notes

- Each séance spawns subprocesses: 7 sandbox runs for a single target (one
  capture, then two per candidate), each capped by wall-clock and output limits.
- The `request` target starts a local fixture HTTP server on loopback inside
  its runner. It never leaves the machine.
- A full single-target séance takes about 0.4 s for a Python target and about
  3 s for `request`.

---

## 4 · Container — built and verified

```bash
docker build -t seance .
docker run --rm -p 8787:8787 seance
```

The image (~465 MB) bundles Python 3.12 and a minimal Node 26 (just the
`node` binary + license — the `request` runner needs no npm). It builds on
either Docker builder and on x86-64 or arm64: the Node tarball is chosen from
`uname -m`, because the `TARGETARCH` build arg is empty on the legacy builder
and silently yields a binary for the wrong architecture.

The build **fails unless the engine works inside the image**: as its final
step it runs two real séances as the unprivileged user — the malicious corpse
must be refused, and the `request` target must reach SAFE_TO_FORK through
actual Node execution. A broken image cannot be built.

Run artifacts live in `/var/lib/seance` (mount a volume there if you want them
to persist across containers): `docker run -v seance-runs:/var/lib/seance …`.

The engine's own `DockerSandbox` backend is a separate concern — it is how
*untrusted code* is contained, and it is selected automatically only when the
container can reach a Docker daemon. Without one, the engine uses the
subprocess sandbox and says so in every containment receipt.

---

## Verify any deployment

```bash
curl -s http://<host>:8787/api/catalog | head -c 200      # JSON array → engine live
uv run python scripts/runtime_audit.py                     # every page, endpoint, flow
```

The runtime audit writes
[`competition/runtime-report.md`](../competition/runtime-report.md): one row per
call against the running app.
