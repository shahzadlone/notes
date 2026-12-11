#!/usr/bin/env bash
# Run AFTER the owned driver and launcher VMs stop. Retain migrated checkouts outside disposable L1.
set -euxo pipefail
here=$(cd "$(dirname "$0")" && pwd); lab=$here/../2/lab.sh
[[ $("$lab" ssh 'hostname -s') = bay-lab ]]
mkdir -p "$here/new"; target=$here/new/launcher-projects.tar.zst
[[ ! -e $target ]]
"$lab" ssh 'test ! -d /sys/fs/cgroup/system.slice/bay6-driver.service && tar -C /srv/bay6/new -cf - projects' | zstd -T2 -2 -q -o "$target"
zstd -tq "$target"; sha256sum "$target" | tee "$here/observations/archive.sha256"
# Re-read with git and check every local marker from the materialized host copy before reclaiming guest headroom.
zstd -dc "$target" | tar -xf - -C "$here/new"
for n in $(seq 1 50); do
 repo=$here/new/projects/defradb$n
 [[ $(git -C "$repo" rev-parse HEAD) == 9ec3af48c07d655bb974ca1f13e332ce1df5bcb3 && $(cat "$repo/.bench-local") == bay-6-$n ]]
 git -C "$repo" remote get-url origin
done
"$lab" ssh 'df -B1 /srv/bay6; du -sh /srv/bay6/old /srv/bay6/new'
