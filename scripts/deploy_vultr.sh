#!/usr/bin/env bash
# Deploy Séance (console + engine) to a Vultr VM — docs/DEPLOY.md §3, scripted.
#
#   export VULTR_CLOUD_KEY=…    # my.vultr.com/settings/#settingsapi (cloud key,
#                               # NOT a Serverless Inference key)
#   uv run bash scripts/deploy_vultr.sh
#
# Defaults: region ams (Amsterdam) · plan vc2-1c-1gb ($6/mo, hourly ≈ $0.22/day)
#           · Ubuntu 24.04. Override: REGION=ewr PLAN=vc2-1c-2gb bash scripts/deploy_vultr.sh
#
# The repo ships from this working tree via rsync — no GitHub token needed while
# the repository is private. End state: http://<vm-ip>:8787 serving the console
# with live séances under systemd (Restart=always), verified against /api/catalog.

set -euo pipefail

KEY="${VULTR_CLOUD_KEY:?set VULTR_CLOUD_KEY to the Vultr CLOUD api key (my.vultr.com/settings/#settingsapi)}"
REGION="${REGION:-ams}"
PLAN="${PLAN:-vc2-1c-1gb}"
LABEL="seance-live"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
SSH_ALIAS="seance-live"

api() { curl -sf -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" "$@"; }

echo "── 1 · account check"
acct=$(api "https://api.vultr.com/v2/account") || { echo "401 — that key is not a CLOUD api key"; exit 1; }
echo "   ok ($(echo "$acct" | python3 -c 'import json,sys; a=json.load(sys.stdin)["account"]; print(a.get("email","?")[:4]+"***")'))"

echo "── 2 · ssh key"
[ -f ~/.ssh/vultr-seance ] || ssh-keygen -q -t ed25519 -N "" -f ~/.ssh/vultr-seance
PUB=$(cut -d' ' -f1-2 ~/.ssh/vultr-seance.pub)
SKID=$(api "https://api.vultr.com/v2/ssh-keys" | python3 -c "
import json,sys
pub='''$PUB'''
for k in json.load(sys.stdin)['ssh_keys']:
    if k['ssh_key'].startswith(pub): print(k['id']); break
else: sys.exit(9)") || SKID=$(api -X POST "https://api.vultr.com/v2/ssh-keys" -d "{\"name\":\"seance-deploy\",\"ssh_key\":\"$PUB\"}" | python3 -c "import json,sys; print(json.load(sys.stdin)['ssh_key']['id'])")
echo "   ssh key id: $SKID"

echo "── 3 · ubuntu 24.04 image"
OSID=$(api "https://api.vultr.com/v2/os-images?per_page=100" | python3 -c "
import json,sys
for img in json.load(sys.stdin)['os_images']:
    if img['family']=='ubuntu' and '24.04' in img['name'] and 'x64' in img['arch']: print(img['id']); break
else: sys.exit(9)")
echo "   os id: $OSID"

echo "── 4 · instance: $REGION / $PLAN"
IID=$(api -X POST "https://api.vultr.com/v2/instances" -d "{
  \"region\":\"$REGION\",\"plan\":\"$PLAN\",\"os_id\":$OSID,\"label\":\"$LABEL\",
  \"hostname\":\"$LABEL\",\"ssh_key_id\":[\"$SKID\"],
  \"user_data\":\"$(printf '#cloud-config\nssh_pwauth: false\n' | base64 -w0)\"}" |
  python3 -c "import json,sys; print(json.load(sys.stdin)['instance']['id'])")
echo "   instance: $IID — waiting for boot…"

IP=""
for i in $(seq 1 60); do
  sleep 6
  S=$(api "https://api.vultr.com/v2/instances/$IID")
  ST=$(echo "$S" | python3 -c "import json,sys; i=json.load(sys.stdin)['instance']; print(i['status'], i['power_status'])")
  IP=$(echo "$S" | python3 -c "import json,sys; print(json.load(sys.stdin)['instance']['main_ip'])")
  echo "   [$i] $ST $IP"
  [ "$ST" = "active running" ] && [ "$IP" != "0.0.0.0" ] && break
done
[ "$IP" != "0.0.0.0" ] || { echo "instance did not come up"; exit 1; }

echo "── 5 · waiting for ssh"
grep -q "$SSH_ALIAS" ~/.ssh/config 2>/dev/null || cat >> ~/.ssh/config <<EOF

Host $SSH_ALIAS
  HostName $IP
  User root
  IdentityFile ~/.ssh/vultr-seance
  StrictHostKeyChecking accept-new
EOF
for i in $(seq 1 30); do ssh -o ConnectTimeout=5 "$SSH_ALIAS" true 2>/dev/null && break; sleep 5; done
ssh "$SSH_ALIAS" true

echo "── 6 · shipping the repo (rsync, no git token needed)"
rsync -aqz --delete \
  --exclude .git --exclude .venv --exclude runs --exclude runs/ \
  --exclude "scripts/.bench-runs" --exclude "scripts/.seed-runs" \
  --exclude "scripts/.runtime-audit-runs" --exclude .voicetmp --exclude "*.tgz" \
  --exclude __pycache__ --exclude .pytest_cache --exclude .ruff_cache \
  "$REPO"/ "$SSH_ALIAS":/opt/seance/

echo "── 7 · installing uv + node + engine (systemd, Restart=always)"
ssh "$SSH_ALIAS" 'bash -s' <<'REMOTE'
set -euo pipefail
apt-get update -qq && apt-get install -y -qq curl ca-certificates > /dev/null
curl -LsSf https://astral.sh/uv/install.sh | sh > /dev/null 2>&1
export PATH="$HOME/.local/bin:$PATH"
curl -fsSL https://deb.nodesource.com/setup_26.x | bash - > /dev/null 2>&1
apt-get install -y -qq nodejs > /dev/null 2>&1
cd /opt/seance
uv venv --python 3.12 > /dev/null && uv pip install -e '.' > /dev/null
mkdir -p /var/lib/seance
cat > /etc/systemd/system/seance.service <<UNIT
[Unit]
Description=Séance — proof-carrying resurrection console
After=network.target
[Service]
Environment=SEANCE_ROOT=/opt/seance
Environment=SEANCE_RUNS_DIR=/var/lib/seance
Environment=PATH=/usr/bin:/bin:/usr/local/bin:$HOME/.local/bin
WorkingDirectory=/opt/seance
ExecStart=/opt/seance/.venv/bin/seance serve --host 0.0.0.0 --port 8787
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload && systemctl enable --now seance
sleep 2 && systemctl is-active seance
REMOTE

echo "── 8 · verify"
sleep 2
curl -sf "http://$IP:8787/api/catalog" | head -c 120; echo
curl -s -o /dev/null -w "   home page: HTTP %{http_code}\n" "http://$IP:8787/"

cat <<OUT

──────────────────────────────────────────────────────────────
  LIVE: http://$IP:8787
  instance: $IID ($REGION / $PLAN ≈ \$0.22/day)
  ssh: ssh $SSH_ALIAS    logs: ssh $SSH_ALIAS journalctl -u seance
  destroy when judging is done:
    api -X DELETE https://api.vultr.com/v2/instances/$IID (with the key header)
──────────────────────────────────────────────────────────────
OUT
