#!/usr/bin/env bash
# Runs INSIDE the dedicated experiment QEMU guest only (never on laptop).
set -euxo pipefail
[[ $(hostname -s) = bay-lab && $(id -u) = 0 ]] || exit 1
base=/srv/bay6; install -d "$base/old"; cd "$base"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq; apt-get install -y --no-install-recommends docker.io socat iproute2 git curl ca-certificates
systemctl start docker
if ! id bay6 >/dev/null 2>&1; then useradd --create-home --home-dir "$base/old/home" --shell /bin/bash bay6; fi
usermod -aG docker,kvm bay6
install -m755 /root/bay6-agents "$base/agents-sandbox"; install -m755 /root/bay/common/{omp,herdr} "$base/"
install -m644 /root/bay/cloud/seed.gitbundle "$base/seed.bundle"
install -m644 /root/bay/common/models.yml "$base/models.yml"; sed -i 's|127.0.0.1:28746|198.18.6.2:28746|' "$base/models.yml"
printf 'startup: {setupWizard: false, changelogMode: hidden}\n' >"$base/config.yml"
for place in old new; do
 install -d -o bay6 -g bay6 "$base/$place"{,/home,/projects,/home/.config,/home/.config/agents-sandbox}
 cat >"$base/$place/home/.config/agents-sandbox/config.yaml" <<'YAML'
agent: oh-my-pi
cpus: 1
memory: 448M
disk-size: 2G
workspace-quota: 512M
provision-host-config: false
open-links: false
docker: false
notify: {desktop: false, audio: "off"}
upgrade: {mode: notify, interval: 30d}
network:
  profile: none
  egress-allow: [198.18.6.2/32]
home:
  .omp/agent/models.yml: /srv/bay6/models.yml
  .bay-check.sh: {source: /srv/bay6/check.sh, hook: startup}
YAML
 chown bay6:bay6 "$base/$place/home/.config/agents-sandbox/config.yaml"
 install -d -o bay6 -g bay6 "$base/$place/home/.config/agents-sandbox/oh-my-pi"
 install -o bay6 -g bay6 -m644 "$base/config.yml" "$base/$place/home/.config/agents-sandbox/oh-my-pi/config.yml"
done
# This explicit /32 has only a model listener; don't grant inner VMs host, LAN or Docker API.
# Create endpoint in an empty network namespace, with no default route. All operations are inside outer guest.
ip netns add bay6model; ip link add bay6edge type veth peer name bay6model; ip link set bay6model netns bay6model
ip addr add 198.18.6.1/30 dev bay6edge; ip link set bay6edge up
ip -n bay6model addr add 198.18.6.2/30 dev bay6model; ip -n bay6model link set bay6model up; ip -n bay6model link set lo up
systemd-run --collect --unit=bay6-model-socket --property=MemoryMax=64M socat UNIX-LISTEN:/run/bay6-model.sock,mode=0600,fork TCP:127.0.0.1:28746
systemd-run --collect --unit=bay6-model-only --property=MemoryMax=64M ip netns exec bay6model socat TCP4-LISTEN:28746,bind=198.18.6.2,reuseaddr,fork UNIX-CONNECT:/run/bay6-model.sock
curl --retry 5 --retry-connrefused --retry-delay 1 -fsS --max-time 10 http://198.18.6.2:28746/health
