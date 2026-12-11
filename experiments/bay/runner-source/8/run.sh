#!/usr/bin/env bash
# Outer lab only, after operator dispatch of the eighth slot.
set -euo pipefail
cd /root/bay/nix8; export NIX_REMOTE=local; umask 077
[[ ${NIX8_GO:-} == 8 && ! -e result && ! -e origin && ! -e new ]]
exec > >(tee -a execution.log) 2>&1
date -u +%FT%TZ; uname -srvmo; grep -E '^(MemAvailable|MemTotal|SwapFree):' /proc/meminfo; df -B1 .
cat /proc/pressure/{memory,io}; stat -c '%n %F %a' /dev/kvm
nix --version; dpkg-query -W nix-bin git e2fsprogs openssh-client
free_mib=$(awk '/^MemAvailable:/{print int($2/1024)}' /proc/meminfo); ((free_mib >= 14368)) || { echo "14,368 MiB available required for full 512 MiB cohort, got $free_mib"; exit 3; }
free_gib=$(df -B1 --output=avail . | tail -1); (( free_gib > 60*1024*1024*1024 )) || { echo 'Need 60 GiB available for two private libraries, runner and retained media'; exit 3; }
curl -fsS --max-time 5 --noproxy '*' http://127.0.0.1:28746/v1/models >/dev/null
sha256sum /root/bay/common/omp /root/bay/common/herdr /root/bay/cloud/seed.gitbundle recipe/flake.* > inputs.sha256
flags=(--extra-experimental-features 'nix-command flakes' --option extra-substituters https://microvm.cachix.org --option extra-trusted-public-keys 'microvm.cachix.org-1:oXnBc6hRE3eX5rSYdRyMYXnfzcCxC7yKPTbZXALsqys=' --option max-jobs 2 --option cores 1)
# Minimal noble may omit nix-setup-systemd. In that case use two dedicated,
# non-login experiment builder accounts without a host daemon or root builds.
if ! getent group nixbld >/dev/null; then
  groupadd --system bay-nix8-build
  new_users=()
  cleanup_build_users() {
    for user in "${new_users[@]}"; do userdel "$user"; done
    groupdel bay-nix8-build
  }
  trap cleanup_build_users EXIT
  for n in 1 2; do
    user="bay-nix8-bld$n"; useradd --system -g bay-nix8-build -G bay-nix8-build --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin "$user"; new_users+=("$user")
  done
  flags+=(--option build-users-group bay-nix8-build)
fi
printf 'build_start='; date -u +%FT%TZ
nix "${flags[@]}" build --no-write-lock-file --out-link "$PWD/result" ./recipe#default
printf 'build_end='; date -u +%FT%TZ
runner=$(readlink -f result); nix "${flags[@]}" path-info -S "$runner"; test -x "$runner/bin/microvm-run"
./enroll.sh
run_stage() { systemd-run --pipe --wait --collect --unit="bay-nix8-$1" -p MemoryMax=14G -p TasksMax=4096 --working-directory="$PWD" --setenv=NIX8_GO=8 /usr/bin/python3 trial.py "$1" "$2"; }
run_stage first "$runner"
run_stage continued "$runner"
./relocate.sh
run_stage migrated "$(readlink -f new/result)"
date -u +%FT%TZ
