#!/usr/bin/env bash
# Inside a brand new cube10 outer VM only; no installer or format command runs on the laptop.
set -euo pipefail
umask 077
phase=${1:?}; [[ $phase = origin || $phase = new || $phase = sourcepilot ]]; [[ $(hostname) = cube10-$phase && $(id -u) = 0 && $PWD = /root/cube10/inputs ]]; test ! -e /usr/local/services/cubetoolbox
base=/root/cube10; mkdir -p "$base/evidence"; exec > >(tee "$base/evidence/installation.log") 2>&1
export DEBIAN_FRONTEND=noninteractive; date --iso-8601=seconds; uname -a; grep -E 'MemTotal|MemAvailable|SwapTotal|SwapFree' /proc/meminfo; nproc; ls -l /dev/kvm; python3 -c 'import fcntl,os; f=os.open("/dev/kvm",os.O_RDWR); print("KVM API",fcntl.ioctl(f,0xae00)); os.close(f)' ; df -B1 /
sed -i -E 's@http://([^ ]*ubuntu.com)@https://\1@g' /etc/apt/sources.list.d/ubuntu.sources
apt-get -o Acquire::Retries=2 update; apt-get -y --no-install-recommends install ca-certificates curl git iptables docker.io docker-compose-v2 python3-yaml xfsprogs jq socat e2fsprogs rsync linux-modules-extra-"$(uname -r)" procps logrotate util-linux openssl s3fs
systemctl start docker; docker version; docker compose version
# Docker 29 containerd image store otherwise tried HTTPS on this loopback port.
test ! -e /etc/docker/daemon.json; install -d -m0755 /etc/docker; printf '%s\n' '{"insecure-registries":["127.0.0.1:25010"]}' >/etc/docker/daemon.json; systemctl restart docker
# Re-tag the exact downloaded configs (not arbitrary latest tags) and publish only to this node's loopback registry.
(cd oci && sha256sum -c ../images.sha256); for archive in oci/*.tar; do docker load -i "$archive"; done
saved_tag() { tar -xOf "oci/$1.tar" manifest.json | jq -er '.[0].RepoTags[0] | sub("^index.docker.io/library/"; "")'; }
docker run -d --name cube10-registry --restart unless-stopped -p 127.0.0.1:25010:5000 "$(saved_tag registry)"
for name in ubuntu mysql redis minio coredns cube-proxy cube-egress; do
  ref="127.0.0.1:25010/cube10/$name:release"; docker tag "$(saved_tag "$name")" "$ref"; docker push "$ref"
  docker image inspect --format '{{range .RepoDigests}}{{println .}}{{end}}' "$ref" | grep "^127.0.0.1:25010/cube10/$name@sha256:" > "$base/inputs/$name.pin"
done
# This block device exists solely because node.sh created the *private* xfs.qcow2 with this serial.
disk=/dev/disk/by-id/virtio-cube10-xfs; test -b "$disk"; test -z "$(lsblk -ndo FSTYPE "$disk")"; test -z "$(lsblk -ndo MOUNTPOINTS "$disk" | tr -d '[:space:]')"
mkfs.xfs -m reflink=1 -L cube10-xfs "$disk"; mkdir -p /data/cubelet; mount -o prjquota "$disk" /data/cubelet; xfs_info /data/cubelet; findmnt /data/cubelet; df -B1 /data/cubelet; test $(df --output=avail -B1 /data/cubelet | tail -1) -gt $((50*1024**3))
printf 'LABEL=cube10-xfs /data/cubelet xfs defaults,prjquota 0 2\n' >> /etc/fstab
printf '76b92dd3c25c74fd89e9d464ae432a2059e461cbb211f8557609e306c5dd2d34  cube.tgz\n' | sha256sum -c -; tar -xzf cube.tgz -C "$base"; mkdir -m 700 -p /etc/cubesandbox/lifecycle
ip=$(ip -4 -o addr show scope global | awk '$2 !~ /docker|br-|veth/ {split($4,a,"/"); print a[1]; exit}'); test "$ip" = 10.0.2.15
token=$(openssl rand -hex 32); printf 'CUBE_PROXY_ADMIN_TOKEN=%s\n' "$token" >/etc/cubesandbox/lifecycle/cubemaster.env; printf 'CUBE_PROXY_ADMIN_TOKEN=%s\nCUBE_IDLE_MASTER_ADDR=127.0.0.1:8089\n' "$token" >/etc/cubesandbox/lifecycle/cube-proxy.env; unset token
pin() { cat "$base/inputs/$1.pin"; }
cd "$base/cube-sandbox-one-click-v0.9.0-amd64"; cp env.example .env; cat >> .env <<EOF
CUBE_SANDBOX_NODE_IP=$ip
CUBE_API_BIND=127.0.0.1:3000
CUBE_API_HEALTH_ADDR=127.0.0.1:3000
ONE_CLICK_ENABLE_CUBESTOR=0
ONE_CLICK_ENABLE_JFS=0
WEB_UI_ENABLE=0
CUBE_SANDBOX_CUBE_PROXY_IMAGE=$(pin cube-proxy)
CUBE_SANDBOX_CUBE_EGRESS_IMAGE=$(pin cube-egress)
CUBE_SANDBOX_MYSQL_IMAGE=$(pin mysql)
CUBE_SANDBOX_REDIS_IMAGE=$(pin redis)
CUBE_PROXY_COREDNS_IMAGE=$(pin coredns)
CUBE_SANDBOX_MINIO_IMAGE=$(pin minio)
EOF
if grep -E '^(CUBE_SANDBOX_CUBE_PROXY_IMAGE|CUBE_SANDBOX_CUBE_EGRESS_IMAGE|CUBE_SANDBOX_MYSQL_IMAGE|CUBE_SANDBOX_REDIS_IMAGE|CUBE_PROXY_COREDNS_IMAGE|CUBE_SANDBOX_MINIO_IMAGE)=$' .env; then exit 1; fi
# Installer can emit a local password: keep raw log private and surface only the authenticated health and release, or selected redacted errors.
mkdir -p -m 700 "$base/private"; if ! timeout 1500 ./install.sh > "$base/private/installer.raw" 2>&1; then grep -Ei '(^|\]) *(ERROR|FATAL)|no space|unable to|manifest unknown|timeout' "$base/private/installer.raw" | grep -viE 'key|token|passw|credent|secret|https?://' | tail -20 || :; exit 1; fi
curl --noproxy '*' -fsS --max-time 10 http://127.0.0.1:3000/health; printf '\n'; systemctl is-active cube-sandbox-cubelet.service
# Report the capacity; a logical vCPU is a scheduling share. Do not alter the kernel or overcommit memory to make the wave pass.
config=/usr/local/services/cubetoolbox/Cubelet/dynamicconf/conf.yaml; cp "$config" "$base/private/cubelet-original.yaml"; python3 - "$config" <<'PY'
import sys,yaml
from pathlib import Path
p=Path(sys.argv[1]); c=yaml.safe_load(p.read_text()); q=c['host']['quota']; q.update(mcpu_limit=32000,mvm_limit=60,mem_overcommit_factor=1.0,paused_resource_release_ratio=1.0); p.write_text(yaml.safe_dump(c,sort_keys=False)); print('60 catalog reservations; 32 logical scheduling shares; physical memory overcommit disabled; paused CPU/memory reservation released')
PY
systemctl restart cube-sandbox-cubelet.service; install -m 0755 "$base/inputs/herdr" /usr/local/bin/herdr; chmod 0755 "$base/inputs/omp"; cd "$base/inputs"; bash template.sh
# All downloads are complete. No normal outbound connections or forwarding to the laptop/network during the cohort; replies to the inbound private SSH remain permitted.
iface=$(ip -j route show default | jq -er '.[0].dev')
iptables -I OUTPUT 1 -o "$iface" -m conntrack --ctstate NEW -j REJECT
iptables -I FORWARD 1 -o "$iface" -j REJECT
