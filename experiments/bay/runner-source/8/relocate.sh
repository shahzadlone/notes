#!/usr/bin/env bash
# Whole stopped writable volumes + offline immutable runner closure. Never copy VM RAM.
set -euo pipefail
cd /root/bay/nix8; umask 077; [[ ${NIX8_GO:-} == 8 && ! -e new && ! -e origin.fenced ]]; runner=$(readlink -f result)
[[ $runner == /nix/store/* && -x $runner/bin/microvm-run ]]; python3 - <<'PY'
import json
from pathlib import Path
for stage in ('first','continued'):
    s=json.loads(Path('evidence',stage,'shutdown.json').read_text()); assert len(s)==25 and all(v['exit']==0 and v['socket_removed'] and not v.get('forced') for v in s.values())
assert not list(Path('origin').glob('*/control.sock')) and len(list(Path('origin').glob('*/project.raw')))==50
PY
mv origin origin.fenced
mkdir -p new/{instances,media,ssh,recipe}
cp --preserve=mode --reflink=never --sparse=always media/tools.raw new/media/tools.raw
cp recipe/{flake.nix,flake.lock} new/recipe/
# New controller directory, explicitly transferred disposable lab-only SSH material.
# Project-specific host identities remain on each exported project disk.
cp ssh/{controller,known_hosts} new/ssh/
export NIX_REMOTE=local
nix-store --query --requisites "$runner" > new/closure.paths
mapfile -t closure <new/closure.paths
nix-store --export "${closure[@]}" >new/runtime.nar
# Target uses same physical machine/store, not an independent disaster-recovery host.
nix-store --import <new/runtime.nar >evidence/imported-paths.txt
sort new/closure.paths >evidence/expected-paths.txt
sort evidence/imported-paths.txt | cmp evidence/expected-paths.txt -
cp -a result new/result
printf 'slot\tstart_ns\tend_ns\tapparent_bytes\tallocated_blocks\tsha256\n' > evidence/cold-copy.tsv
for n in $(seq -w 1 50); do
  src=origin.fenced/$n/project.raw; dst=new/instances/$n; mkdir "$dst"; since=$(date +%s%N)
  cp --sparse=always --reflink=never "$src" "$dst/project.raw"; chown nobody:nogroup "$dst" "$dst/project.raw"
  ln new/media/tools.raw "$dst/tools.raw"; read -r digest _ < <(sha256sum "$src"); read -r copied _ < <(sha256sum "$dst/project.raw"); [[ $copied == "$digest" ]]
  [[ $(stat -c '%d:%i' "$src") != "$(stat -c '%d:%i' "$dst/project.raw")" ]]
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$n" "$since" "$(date +%s%N)" "$(stat -c %s "$dst/project.raw")" "$(stat -c %b "$dst/project.raw")" "$digest" >> evidence/cold-copy.tsv
done
sha256sum new/media/tools.raw new/runtime.nar >evidence/export.sha256
[[ $(cut -d' ' -f1 evidence/tools.sha256) == "$(head -1 evidence/export.sha256 | cut -d' ' -f1)" ]]
du -sk origin.fenced new >evidence/allocated-kib.cold
