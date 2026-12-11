#!/usr/bin/env bash
# Continue only the known 6/50 verified cold export; source already fenced.
set -euo pipefail; cd /root/bay/nix8; umask 077
[[ ${NIX8_GO:-} == 8 && -d origin.fenced && ! -e origin && ! -e evidence/migrated && $(wc -l < evidence/cold-copy.tsv) == 7 ]]
# Keep earlier successful transfers immutable; retain the partial seventh for analysis.
[[ -d new/instances/07 && ! -e interrupted-copy-07 ]]; mv new/instances/07 interrupted-copy-07
cp evidence/cold-copy.tsv evidence/cold-copy.before-recovery.tsv
for n in $(seq -w 7 50); do
  src=origin.fenced/$n/project.raw; dst=new/instances/$n; [[ ! -e $dst && -f $src && ! -S origin.fenced/$n/control.sock ]]; mkdir "$dst"; since=$(date +%s%N)
  cp --reflink=never --sparse=always "$src" "$dst/project.raw"; sync -d "$dst/project.raw"
  # Bypass the outer page cache when reading apparent zero ranges for verification.
  digest=$(dd if="$src" bs=1M iflag=direct status=none | sha256sum); copied=$(dd if="$dst/project.raw" bs=1M iflag=direct status=none | sha256sum); [[ $digest == "$copied" ]]; digest=${digest%% *}
  [[ $(stat -c '%d:%i' "$src") != "$(stat -c '%d:%i' "$dst/project.raw")" ]]
  chown nobody:nogroup "$dst" "$dst/project.raw"; ln new/media/tools.raw "$dst/tools.raw"
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$n" "$since" "$(date +%s%N)" "$(stat -c %s "$dst/project.raw")" "$(stat -c %b "$dst/project.raw")" "$digest" >>evidence/cold-copy.tsv
done
sha256sum new/media/tools.raw new/runtime.nar >evidence/export.sha256
[[ $(cut -d' ' -f1 evidence/tools.sha256) == "$(head -1 evidence/export.sha256 | cut -d' ' -f1)" ]]
du -sk origin.fenced new >evidence/allocated-kib.cold
sync -f .
