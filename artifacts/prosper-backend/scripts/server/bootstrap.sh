#!/usr/bin/env bash
# First run on a new server: make IPv4 sites reachable if needed, make a read-only deploy key, clone the repo, run setup.sh.
# Usage (as root):  ROLE=licence bash bootstrap.sh      (ROLE is licence, builder or both)
set -e
# Survive a dropped terminal: re-run ourselves detached, log to a file, and just follow the log.
# Reconnect any time and run:  tail -f /root/prosper-setup.log
LOG=/root/prosper-setup.log
if [ -z "${PROSPER_DETACHED:-}" ] && [ -f "$0" ]; then
  export PROSPER_DETACHED=1
  setsid nohup bash "$0" "$@" >>"$LOG" 2>&1 </dev/null &
  echo "Running in the background. If this terminal drops, reconnect and run:  tail -f $LOG"
  exec tail -n +1 -f "$LOG"
fi
BRANCH="${BRANCH:-claude/prosper-repo-review-hpn2d2}"
# A server with only IPv6 cannot reach GitHub (IPv4 only). Public NAT64/DNS64 resolvers fix that.
if ! curl -4 -s -m 8 -o /dev/null https://github.com; then
  echo "No IPv4 path to GitHub: using public NAT64 DNS (nat64.net)."
  mkdir -p /etc/systemd/resolved.conf.d
  printf '[Resolve]\nDNS=2a00:1098:2b::1 2a00:1098:2c::1 2a01:4f8:c2c:123f::1\nDNSSEC=no\n' > /etc/systemd/resolved.conf.d/nat64.conf
  systemctl restart systemd-resolved; sleep 3
fi
curl -s -m 12 -o /dev/null https://github.com && echo "GitHub reachable." || { echo "Cannot reach github.com. Fix the server's network first."; exit 1; }
apt-get update -qq && apt-get install -y -qq git openssh-client curl ca-certificates >/dev/null
mkdir -p /root/.ssh && chmod 700 /root/.ssh
[ -f /root/.ssh/prosper_deploy ] || ssh-keygen -q -t ed25519 -N "" -f /root/.ssh/prosper_deploy -C prosper-server-deploy
echo
echo "Add this public key as a READ-ONLY deploy key (no write access) at:"
echo "  https://github.com/Celaris-dev1/Prosper/settings/keys   (Add deploy key)"
echo
cat /root/.ssh/prosper_deploy.pub
echo
GITSSH="ssh -i /root/.ssh/prosper_deploy -o StrictHostKeyChecking=accept-new"
echo "Waiting for the key to be added (checking every 10 s)..."
until GIT_SSH_COMMAND="$GITSSH" git ls-remote git@github.com:Celaris-dev1/Prosper.git HEAD >/dev/null 2>&1; do sleep 10; done
echo "Deploy key works."
mkdir -p /opt/prosper
if [ -d /opt/prosper/repo/.git ]; then
  GIT_SSH_COMMAND="ssh -i /root/.ssh/prosper_deploy -o StrictHostKeyChecking=accept-new" git -C /opt/prosper/repo pull --ff-only
else
  GIT_SSH_COMMAND="ssh -i /root/.ssh/prosper_deploy -o StrictHostKeyChecking=accept-new" git clone --depth 1 -b "$BRANCH" git@github.com:Celaris-dev1/Prosper.git /opt/prosper/repo
fi
exec bash /opt/prosper/repo/artifacts/prosper-backend/scripts/server/setup.sh
