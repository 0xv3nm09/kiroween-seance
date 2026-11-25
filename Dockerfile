# Séance — the console plus the engine: Python 3.12 and Node 26 in one image.
#
#   docker build -t seance .
#   docker run --rm -p 8787:8787 seance        # → http://localhost:8787
#
# This image is the PRODUCT. How the engine contains untrusted code is a
# separate concern: its DockerSandbox backend is used only when a Docker
# daemon is reachable, and otherwise it falls back to the subprocess sandbox.
#
# Builds on either builder (BuildKit or the legacy one) and on x86-64 or arm64.

FROM python:3.12-slim

# Node — needed for the `request` target only. That target's runner uses only
# Node's built-in modules, so the image ships just the `node` binary and its
# license: no npm, no corepack, no headers (~145 MB instead of ~215 MB).
#
# The architecture comes from `uname -m`, not the TARGETARCH build arg: the
# arg is empty on the legacy builder, which silently yields an x86-64 binary
# inside an arm64 image. `uname -m` is also right under emulation. The final
# `node --version` makes a binary that does not run fail the build.
ARG NODE_VERSION=26.10.0
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates xz-utils libstdc++6 libatomic1 \
 && case "$(uname -m)" in \
      aarch64|arm64) NODE_ARCH=arm64 ;; \
      x86_64)        NODE_ARCH=x64 ;; \
      *) echo "unsupported architecture: $(uname -m)" >&2; exit 1 ;; \
    esac \
 && NODE_DIR="node-v${NODE_VERSION}-linux-${NODE_ARCH}" \
 && curl -fsSL "https://nodejs.org/dist/v${NODE_VERSION}/${NODE_DIR}.tar.xz" -o /tmp/node.tar.xz \
 && tar -xJf /tmp/node.tar.xz -C /tmp "${NODE_DIR}/bin/node" "${NODE_DIR}/LICENSE" \
 && install -m 0755 "/tmp/${NODE_DIR}/bin/node" /usr/local/bin/node \
 && install -D -m 0644 "/tmp/${NODE_DIR}/LICENSE" /usr/local/share/licenses/node/LICENSE \
 && rm -rf /tmp/node.tar.xz "/tmp/${NODE_DIR}" \
 && apt-get purge -y curl xz-utils && apt-get autoremove -y \
 && rm -rf /var/lib/apt/lists/* \
 && node --version

WORKDIR /app

# The engine's data (fixtures/, console/) lives in the project tree, not in
# the installed package — point the resolver at it. Run artifacts are data:
# they go to their own directory, so a volume can be mounted there and the app
# tree stays read-only to the app user.
ENV SEANCE_ROOT=/app \
    SEANCE_RUNS_DIR=/var/lib/seance

COPY pyproject.toml README.md LICENSE uv.lock ./
COPY src ./src
COPY fixtures ./fixtures
COPY console ./console
COPY scripts ./scripts
COPY competition ./competition

RUN pip install --no-cache-dir . \
 && useradd -m seance \
 && mkdir -p /var/lib/seance \
 && chown seance:seance /var/lib/seance

# Runs as an unprivileged user. Unauthenticated by design for the demo — read
# docs/DEPLOY.md §3 before exposing a port.
USER seance

# The build fails unless the engine works inside this image, as this user:
# the app locates its data, the malicious corpse is refused before execution,
# and the Node target completes a full séance.
RUN seance catalog > /dev/null \
 && seance revive evil-leftpad --runs-dir /tmp/seance-smoke --json | grep -q '"status": "refused"' \
 && seance revive request --yes --runs-dir /tmp/seance-smoke --json | grep -q '"status": "safe-to-fork"' \
 && rm -rf /tmp/seance-smoke

EXPOSE 8787
CMD ["seance", "serve", "--host", "0.0.0.0", "--port", "8787"]
