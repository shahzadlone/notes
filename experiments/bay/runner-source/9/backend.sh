#!/bin/bash
# Runs ONLY inside the dedicated guest. This is not an installer for the laptop.
set -euo pipefail
umask 077
root=/root/bay/e9
[[ $EUID == 0 && $(hostname) == bay-lab && $(systemd-detect-virt) == kvm && $PWD == "$root" ]] || exit 74
[[ ${E9_AUTHORIZED:-} == after-8 ]] || { echo 'requires explicit #9 GO'; exit 77; }
unset DOCKER_CONTEXT DOCKER_TLS_VERIFY DOCKER_CERT_PATH COMPOSE_PROFILES E2B_API_KEY E2B_ACCESS_TOKEN
export DOCKER_HOST=unix:///var/run/docker.sock DOCKER_CONFIG=$root/private/docker-config COMPOSE_PARALLEL_LIMIT=2
case ${E9_SHAPE:-full512} in
 full512) export HUGEPAGES=6400 E9_GUEST_MB=512 E9_PILOT=0;;
 full384) export HUGEPAGES=4800 E9_GUEST_MB=384 E9_PILOT=0;;
 pilot384) export HUGEPAGES=1024 E9_GUEST_MB=384 E9_PILOT=1;;
 pilot512) export HUGEPAGES=1024 E9_GUEST_MB=512 E9_PILOT=1;;
 pilot768) export HUGEPAGES=1024 E9_GUEST_MB=768 E9_PILOT=1;;
 *) exit 64;;
esac
export MAX_SANDBOXES_PER_NODE=25 MAX_STARTING_INSTANCES_PER_NODE=2 NBDS_MAX=64
phase=${1:?}; side=${2:?}; [[ $side == origin || $side == new ]] || exit 64
d=$root/$side; project=e9$side
compose=(docker compose -p "$project" --project-directory "$root/private/installer" -f "$root/private/installer/compose.yaml")
# Erasure by upstream host-teardown can only target these global paths. Establish ownership
# before first start; an existing stack, reservation or matching runtime namespace is a stop.
paths=(/var/lib/e2b /fc-versions /fc-kernels /fc-busybox /fc-envd /fc-vm /orchestrator /etc/modules-load.d/e2b.conf /etc/modprobe.d/e2b-nbd.conf /etc/udev/rules.d/97-nbd-device.rules /etc/sysctl.d/90-e2b.conf)
matches_config() {
    [[ $1 == "$2" ]] || [[ $(ctr -a /run/containerd/containerd.sock -n moby content get "$1" | jq -er .config.digest) == "$2" ]]
}
case $phase in
 stage)
    packages=(docker.io docker-compose-v2 jq iptables rsync e2fsprogs iproute2 python3-venv)
    missing=(); for pkg in "${packages[@]}"; do
      [[ $(dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null || :) == 'install ok installed' ]] || missing+=("$pkg")
    done
    if ((${#missing[@]})); then
      printf '%s\n' "${missing[@]}" >added-packages.txt
      DEBIAN_FRONTEND=noninteractive apt-get update -qq
      DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${missing[@]}"
    fi
    if ! systemctl is-active --quiet docker; then touch started-docker; systemctl start docker; fi
    docker version --format 'engine={{.Server.Version}}'; docker compose version
    test -d private/wheels; (cd private/wheels && sha256sum -c ../../wheels.sha256) >wheels.verified
    sha256sum -c firecracker.sha256; chmod 700 private/bin/firecracker; private/bin/firecracker --version
    (cd private/artifacts && sha256sum -c ../../artifacts.sha256)
    mkdir -p "$DOCKER_CONFIG"; test -f private/images/catalog.tsv
    while IFS=$'\t' read -r ref manifest cfg archive; do
       # base is consumed by the template-manager registry client, not by Docker.
       [[ $ref != docker.io/e2bdev/base:* ]] || continue
       if old=$(docker image inspect "$ref" --format '{{.Id}}' 2>/dev/null); then
         matches_config "$old" "$cfg" || { echo "refusing existing tag collision: $ref"; exit 73; }; continue
       fi
       if docker image inspect "$cfg" >/dev/null 2>&1; then
         docker tag "$cfg" "$ref"; printf '%s\t%s\tpreexisting-content\n' "$ref" "$cfg" >>created-image-tags.tsv; continue
       fi
       temporary="${ref%:*}:i-was-a-digest"
       if docker image inspect "$temporary" >/dev/null 2>&1; then
         [[ -f pending-image && $(<pending-image) == "$temporary $cfg" ]] || { echo "refusing archive tag collision: $temporary"; exit 73; }
       else
         printf '%s %s\n' "$temporary" "$cfg" >pending-image
         docker load -i "private/images/$archive" >/dev/null
       fi
       loaded=$(docker image inspect "$temporary" --format '{{.Id}}'); matches_config "$loaded" "$cfg"
       docker tag "$temporary" "$ref"; docker image rm "$temporary" >/dev/null
       printf '%s\t%s\tnew-content\n' "$ref" "$loaded" >>created-image-tags.tsv; rm -- pending-image
    done <private/images/catalog.tsv
    if [[ ! -x .venv/bin/pip ]]; then python3 -m venv .venv; fi
    .venv/bin/pip --isolated install --disable-pip-version-check --no-index --find-links private/wheels e2b==2.46.0
    mkdir -p -m 700 context; cp --reflink=auto --remove-destination guest.py context/guest.py
    [[ -e context/omp ]] || ln /root/bay/common/omp context/omp
    [[ -e context/seed.gitbundle ]] || ln /root/bay/cloud/seed.gitbundle context/seed.gitbundle
    cp /root/bay/common/models.yml context/models.yml; grep -Fq 'http://127.0.0.1:28746/v1' context/models.yml
    printf '%s\n' 'startup: {setupWizard: false, changelogMode: hidden}' >context/config.yml
    .venv/bin/python -c 'import importlib.metadata; from e2b import Sandbox,Template; print("SDK",importlib.metadata.version("e2b"))'
    ;;
 start|recover)
    if [[ $phase == recover ]]; then
       [[ $side == origin && $E9_PILOT == 1 && ! -e $d/run && -f $d/original.sysctl && -f $d/pool-owned ]]
       grep -Fxq 'host-setup: ok (nbds_max=64 hugepages=1024)' "$d/setup.log"
       read -r previous boot <"$root/owns-stack"; [[ $previous == "$project" && $boot != "$(cat /proc/sys/kernel/random/boot_id)" ]]
       [[ -n $(docker volume ls -q --filter "label=com.docker.compose.project=$project") ]]
       [[ $(cat /proc/sys/vm/nr_hugepages) == "$HUGEPAGES" ]]
       cp -- "$d/up.log" "$d/interrupted-up.log"; printf '%s %s\n' "$project" "$(cat /proc/sys/kernel/random/boot_id)" >"$root/owns-stack"
    else
    mkdir -p "$DOCKER_CONFIG" "$d"; test ! -e "$root/owns-stack"; test ! -e "$root/key"
    for p in "${paths[@]}"; do [[ ! -e $p && ! -L $p ]] || { echo "refusing pre-existing $p"; exit 73; }; done
    [[ -z $(docker ps -aq --filter "label=com.docker.compose.project=$project") && -z $(docker volume ls -q --filter "label=com.docker.compose.project=$project") ]]
    [[ -z $(compgen -G '/var/run/netns/ns-*' || :) && -z $(compgen -G '/sys/fs/cgroup/e2b/*/' || :) && -z $(compgen -G '/sys/block/nbd*/pid' || :) ]]
    [[ $(cat /proc/sys/vm/nr_hugepages) == 0 ]]; [[ $(getconf PAGESIZE) == 4096 && $(stat -fc %T /sys/fs/cgroup) == cgroup2fs ]]
    awk -v pages="$HUGEPAGES" '/MemAvailable:/ {print; if ($2 < (2*pages+4096)*1024) exit 1}' /proc/meminfo
    [[ $(df -BG --output=avail /var/lib | tail -1 | tr -dc '0-9') -ge 45 ]]
    before=$(cat /proc/sys/kernel/random/boot_id); printf '%s %s\n' "$project" "$before" >"$root/owns-stack"
    # Capture relevant sysctls only; restore these isolated VM settings at teardown.
    keys=(net.ipv4.tcp_max_syn_backlog vm.max_map_count net.ipv4.neigh.default.gc_thresh{1,2,3} net.ipv6.neigh.default.gc_thresh{1,2,3}); sysctl -e "${keys[@]}" >"$d/original.sysctl"
    test ! -d /sys/module/nbd || { cat /sys/module/nbd/parameters/{nbds_max,max_part} >"$d/original.nbd"; }
    "${compose[@]}" config --images >"$d/images.txt"
    # Run the official preflight/host setup first, without substituting any
    # runtime services. The subsequent official fetch re-verifies these files.
    "${compose[@]}" run --rm --no-deps preflight >"$d/preflight.log" 2>&1 || { tail -30 "$d/preflight.log"; exit 1; }
    # Reserve in 64 MiB increments, at most 64 MiB/s. An all-at-once
    # reservation can stall the physical laptop despite high MemAvailable.
    touch "$d/pool-owned"; for ((hp=32;hp<=HUGEPAGES;hp+=32)); do
       printf '%s\n' "$hp" >/proc/sys/vm/nr_hugepages
       [[ $(cat /proc/sys/vm/nr_hugepages) == "$hp" ]] || { echo "hugepage allocation refused at $hp"; exit 1; }
       sleep 1
    done
    "${compose[@]}" run --rm --no-deps host-setup >"$d/setup.log" 2>&1 || { tail -30 "$d/setup.log"; exit 1; }
    (cd private/artifacts && while read -r digest rel; do
       install -D -m "$(stat -c '%a' "$rel")" -- "$rel" "/${rel#./}"
    done <../../artifacts.sha256)
    fi
    "${compose[@]}" up -d --wait --wait-timeout 900 >"$d/up.log" 2>&1 || { tail -25 "$d/up.log"; "${compose[@]}" logs --no-color --tail 12 preflight host-setup fetch-artifacts base-template; exit 1; }
    # Never print or copy the key outside this disposable installation; ready logs are secret.
    "${compose[@]}" exec -T ready cat /run/e2b/team-api-key >"$root/key"; test -s "$root/key"
    "${compose[@]}" exec -T postgres psql -v ON_ERROR_STOP=1 -U postgres -c 'UPDATE public.default_limits SET concurrent_sandboxes=25' -c 'UPDATE public.project_limits SET concurrent_sandboxes=25'
    # Upstream caches team limits for up to five minutes. Do not flush the DB.
    # Enrollment builds only two guests at a time during this interval.
    date +%s >"$d/limit-change.epoch"
    cat /proc/meminfo | grep -E 'Mem(Total|Available)|HugePages_(Total|Free)|Hugepagesize'
    "${compose[@]}" ps --format json | jq -cs 'map({Service,State,Health})' >"$d/start-services.json"
    : >"$d/service-cgroups.tsv"
    while read -r container; do
        pid=$(docker inspect --format '{{.State.Pid}}' "$container")
        if [[ $pid -gt 0 ]]; then
            printf '%s\t%s\n' "$(docker inspect --format '{{index .Config.Labels "com.docker.compose.service"}}' "$container")" "$(cut -d: -f3- "/proc/$pid/cgroup")" >>"$d/service-cgroups.tsv"
        fi
    done < <("${compose[@]}" ps -q)
    ;;
 run)
    [[ $(<owns-stack) == "$project $(cat /proc/sys/kernel/random/boot_id)" ]]
    export BENCH_HERDR=/root/bay/common/herdr; exec .venv/bin/python trial.py "$side"
    ;;
 stop)
    [[ $(<owns-stack) == "$project $(cat /proc/sys/kernel/random/boot_id)" ]]
    "${compose[@]}" ps --format json | jq -cs 'map({Service,State,Health})' >"$d/end-services.json"
    # Do not read the seed/ready logs; only the narrow non-secret diagnostics above.
    if [[ $E9_SHAPE == pilot512 ]]; then
       # Retain the source's data cold, not mounted into the new registry.
       for srv in ready dashboard client-proxy api orchestrator vector clickhouse redis postgres; do
          "${compose[@]}" stop --timeout 25 "$srv"; sleep 1
       done
       "${compose[@]}" down
       [[ -z $(compgen -G '/sys/block/nbd*/pid' || :) ]]
       if [[ -d /var/lib/e2b/storage ]]; then mv -T -- /var/lib/e2b/storage "$d/fenced-template-storage"; fi
    else
       "${compose[@]}" down -v
    fi
    # Invoke the upstream purge only when host-setup reached the reserved footprint;
    # no foreign NBD device may be active. A pull-only failure needs no host cleanup.
    if [[ -f /etc/modules-load.d/e2b.conf ]]; then
       [[ -z $(compgen -G '/sys/block/nbd*/pid' || :) ]]
       "${compose[@]}" --profile purge run --no-deps --rm host-teardown
       sysctl -qe -p "$d/original.sysctl"
       if [[ -s $d/original.nbd && ! -d /sys/module/nbd ]]; then mapfile -t pars <"$d/original.nbd"; modprobe nbd nbds_max="${pars[0]}" max_part="${pars[1]}"; fi
    fi
    if [[ -f $d/pool-owned && $(cat /proc/sys/vm/nr_hugepages) != 0 ]]; then printf '0\n' >/proc/sys/vm/nr_hugepages; fi
    for p in "${paths[@]}"; do [[ ! -e $p && ! -L $p ]]; done
    [[ $(cat /proc/sys/vm/nr_hugepages) == 0 ]]; [[ -z $(docker ps -aq --filter "label=com.docker.compose.project=$project") ]]
    rm -f -- "$root/key" "$root/owns-stack"; echo "closed $project; owned containers gone, prior hugepage count restored"
    ;;
 finish)
    [[ ! -e owns-stack ]] || exit 73
    if [[ -f created-image-tags.tsv ]]; then
       while IFS=$'\t' read -r ref cfg origin; do
          [[ $(docker image inspect "$ref" --format '{{.Id}}') == "$cfg" ]]
          if [[ $origin == preexisting-content ]] && (( $(docker image inspect "$cfg" --format '{{len .RepoTags}}') < 2 )); then echo "retaining $ref to protect pre-existing image"; continue; fi
          if [[ -z $(docker ps -aq --filter "ancestor=$cfg") ]]; then docker image rm "$ref"; else echo "retaining in-use $ref"; fi
       done <created-image-tags.tsv
       mv created-image-tags.tsv "closed-image-tags-$(date +%s).tsv"
    fi
    if [[ -f started-docker ]]; then
       [[ -z $(docker ps -q) ]] || { echo 'leaving lab daemon up: unowned container still active'; exit 73; }
       systemctl stop docker.service
    fi
    ;;
 *) exit 64;;
esac
