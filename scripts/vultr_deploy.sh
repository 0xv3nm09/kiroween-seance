#!/usr/bin/env bash
# Séance — deploy the full product to a Vultr VM over SSH.
#
#   bash scripts/vultr_deploy.sh root@<vm-ip>
#
# The VM itself is created once in the Vultr console (no API key needed):
#   Region: del / ams   ·  Plan: vc2-1c-1gb (≈ $5–6/mo, hourly-billed)
#   OS: Ubuntu 24.04 LTS x64
#   SSH key: paste ~/.ssh/airlock_deploy.pub at creation
# Same settings as the airlock, mandate and loci deployments.
#
# This script then: tars the CURRENT working tree → scp → installs uv + Node 26
# + the engine → systemd unit (Restart=always, SEANCE_RUNS_DIR=/var/lib/seance)
# → ufw (22 + 8787) → verifies /api/catalog. Runbook: docs/DEPLOY.md §3.
set -euo pipefail

HOST="${1:?usage: vultr_deploy.sh [user@]<vm-ip>}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"

echo "→ syncing Séance to $HOST (:8787)"
COPYFILE_DISABLE=1 tar czf /tmp/seance-src.tgz \
  --exclude=.git --exclude=.venv --exclude=runs --exclude='._*' --exclude=.DS_Store \
  --exclude='scripts/.bench-runs' --exclude='scripts/.seed-runs' \
  --exclude='scripts/.runtime-audit-runs' \
  --exclude=.voicetmp --exclude='*.tgz' --exclude=__pycache__ \
  --exclude=.pytest_cache --exclude=.ruff_cache --exclude=.hypothesis \
  -C "$REPO" .
scp -q /tmp/seance-src.tgz "$HOST:/tmp/seance-src.tgz"
rm -f /tmp/seance-src.tgz

ssh "$HOST" 'bash -s' -- "$IP" <<'REMOTE'
set -euo pipefail
IP="$1"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq curl ca-certificates git ufw caddy > /dev/null
curl -LsSf https://astral.sh/uv/install.sh | sh > /dev/null 2>&1
export PATH="$HOME/.local/bin:$PATH"
curl -fsSL https://deb.nodesource.com/setup_26.x | bash - > /dev/null 2>&1
apt-get install -y -qq nodejs > /dev/null

mkdir -p /opt/seance
tar xzf /tmp/seance-src.tgz -C /opt/seance && rm -f /tmp/seance-src.tgz
cd /opt/seance
uv venv --python 3.12 > /dev/null && uv pip install -e '.' > /dev/null
id -u seance >/dev/null 2>&1 || useradd -m seance
mkdir -p /var/lib/seance && chown seance:seance /var/lib/seance

cat > /etc/systemd/system/seance.service <<UNIT
[Unit]
Description=Séance — proof-carrying resurrection console
After=network.target
[Service]
Environment=SEANCE_ROOT=/opt/seance
Environment=SEANCE_RUNS_DIR=/var/lib/seance
Environment=PATH=/usr/local/bin:/usr/bin:/bin:/root/.local/bin
WorkingDirectory=/opt/seance
ExecStart=/opt/seance/.venv/bin/seance serve --host 0.0.0.0 --port 8787
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload && systemctl enable --now seance

# HTTPS — Caddy + sslip.io wildcard: https://<dashed-ip>.sslip.io
# (the airlock / mandate / loci pattern; Let's Encrypt is automatic)
cat > /etc/caddy/Caddyfile <<CADDY
https://$(echo "$IP" | tr '.' '-').sslip.io {
    reverse_proxy 127.0.0.1:8787
}
CADDY
systemctl reload caddy
ufw allow 22/tcp > /dev/null && ufw allow 8787/tcp > /dev/null
ufw allow 80/tcp > /dev/null && ufw allow 443/tcp > /dev/null
yes | ufw enable > /dev/null 2>&1 || true
sleep 2 && systemctl is-active seance
REMOTE

echo "── verify"
sleep 2
IP="${HOST##*@}"
HTTPS_URL="https://$(echo "$IP" | tr '.' '-').sslip.io"
curl -sf "http://$IP:8787/api/catalog" | head -c 120; echo
curl -sf --max-time 30 "$HTTPS_URL/api/catalog" | head -c 120; echo
curl -s -o /dev/null -w "   http  :$IP:8787 → %{http_code}\n" "http://$IP:8787/"
curl -s -o /dev/null -w "   https $HTTPS_URL → %{http_code}\n" "$HTTPS_URL/"

cat <<OUT

──────────────────────────────────────────────────────────────
  LIVE (https): $HTTPS_URL
  LIVE (direct): http://$IP:8787
  ssh: ssh $HOST    logs: ssh $HOST journalctl -u seance
  destroy when judging is done (Vultr console → instance → destroy)
──────────────────────────────────────────────────────────────
OUT
