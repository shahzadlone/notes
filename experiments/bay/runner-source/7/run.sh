#!/usr/bin/env bash
# Start only after explicit #7 GO. L1 must be running at the agreed memory size.
set -Eeuo pipefail
cd "$(dirname "$0")/../.."; l=experiments/2/lab.sh; c=experiments/2/control.sh; e=experiments/7/evidence; mkdir -p "$e"
tar -C experiments/2 -cf - disks.sh close-agents.py paced.sh trial.sh remote.sh network.sh proof.py wave.py | "$l" ssh 'cd /root/bay/common && tar xf -'; tar -C experiments/7 -cf - libvirt.sh | "$l" ssh 'cd /root/bay/common && tar xf -'; tar -C experiments -cf - cohort.py | "$l" ssh 'cd /root/bay/common && tar xf -'
# Setup built through project-specific service, with cache cap (avoid pressure from 50 clone registrations).
"$l" ssh 'systemd-run --pipe --wait --collect --unit=bay7-prepare -p MemoryMax=2G /root/bay/common/trial.sh 7 prepare' 2>&1 | tee "$e/prepare.log"
for stage in origin new; do
  if [[ $stage == new ]]; then "$l" ssh 'systemd-run --pipe --wait --collect --unit=bay7-migrate -p MemoryMax=3G /root/bay/common/trial.sh 7 migrate origin' | tee "$e/migrate.log"; fi
  "$l" ssh "sync; echo 3 > /proc/sys/vm/drop_caches; /root/bay/common/paced.sh 7 $stage 25 1 4" 2>&1 | tee "$e/boot-$stage.log"
  "$l" ssh 'sync; echo 3 > /proc/sys/vm/drop_caches'
  phases=(restored); [[ $stage != origin ]] || phases=(first continued)
  for phase in "${phases[@]}"; do "$c" 7 run wave "$stage" "$phase" "$phase"; "$l" ssh "/root/bay/common/close-agents.py 7 $phase" | tee "$e/close-$phase.log"; done
  "$c" 7 run stop "$stage"
done
"$c" 7 collect; "$c" 7 run cleanup new
"$l" ssh 'cd /var/lib/bay7; sha256sum new/disks/{defradb1,defradb25,defradb50}.raw new/{base.qcow2,roots/1.qcow2}; virsh list --all --name | grep -E "^bay7-" || :; virsh net-list --all --name | grep bay-net7 || :; df -h /; sync; fstrim -v /' | tee "$e/cleanup.log"
