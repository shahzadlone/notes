#!/usr/bin/env bash
# Recovery after the observed abrupt outer-VM loss; use only its own retained volumes.
set -euo pipefail
cd /root/bay/nix8; umask 077
[[ ${NIX8_GO:-} == 8 && -d origin && ! -e new && ! -e evidence/first ]]
runner=$(readlink -f result); [[ $runner == /nix/store/* && -x $runner/bin/microvm-run ]]
cd /root/bay/nix8; test "$(wc -l <evidence/enrolled.tsv)" = 49
cp evidence/enrolled.tsv evidence/enrolled.before-recovery.tsv
sha256sum media/tools.raw >evidence/tools.sha256
printf 'slot\tfsck_exit\tgit_head\tnote\tverified_ns\n' > evidence/recovered-disks.tsv
for n in $(seq 1 50); do
  slot=$(printf '%02d' "$n"); d=origin/$slot; file=$d/project.raw; [[ -f $file && ! -S $d/control.sock ]]; begin=$(date +%s%N)
  e2fsck -fn "$file" >> evidence/fsck.log 2>&1
  head=$(debugfs -R "cat /bench/defradb$n/.git/HEAD" "$file" 2>/dev/null); [[ $head == 9ec3af48c07d655bb974ca1f13e332ce1df5bcb3 ]]
  note=$(debugfs -R "cat /bench/defradb$n/.bench-note" "$file" 2>/dev/null); [[ $note == "nix8-$slot" ]]
  if [[ $n == 50 ]]; then [[ ! -e $d/tools.raw ]]; ln media/tools.raw "$d/tools.raw"; chown nobody:nogroup "$file" "$d"; fi
  [[ $d/tools.raw -ef media/tools.raw ]]
  end=$(date +%s%N); printf '%s\t0\t%s\t%s\t%s\n' "$slot" "$head" "$note" "$end" >>evidence/recovered-disks.tsv
  # Last two original enrollment timestamps did not survive; do not invent them.
  if (( n>48 )); then printf '%s\t%s\t%s\t%s\t%s\n' "$slot" "$begin" "$end" "$head" 'recovery-verification-not-original-enrollment' >> evidence/enrolled.tsv; fi
done
# Move the interrupted temporary clone outside all launch directories. No active writer.
mkdir recovered-temporary; mv origin/50/seed.fI6Xhd recovered-temporary/
du -sk origin media >evidence/allocated-kib.initial
sync -f .
exec ./remaining.sh first
