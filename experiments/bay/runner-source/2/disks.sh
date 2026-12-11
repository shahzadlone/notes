#!/bin/bash
# Inside bay-lab, at this backend's GO only. 50 real local Git clones, including .git.
set -euo pipefail
[[ $(hostname) == bay-lab && $1 =~ ^(2|7)$ ]]; trial=/var/lib/bay$1; mkdir -p "$trial"; cd "$trial"; mkdir -p origin/disks
if [[ ! -d seed/.git ]]; then git clone -q /root/bay/cloud/seed.gitbundle seed; git -C seed checkout -q -B main 9ec3af48c07d655bb974ca1f13e332ce1df5bcb3; fi
make_disk() {
  local i=$1 staging=origin/stage-$1 img=origin/disks/defradb$1.raw
  if [[ -f $img && ! -d $staging ]]; then [[ $(debugfs -R "cat /defradb$i/bay-note.txt" "$img" 2>/dev/null) = "bay note slot $i" ]]; return; fi
  if [[ -d $staging ]]; then rm -rf -- "$staging"; rm -f -- "$img"; fi
  mkdir -p "$staging/home"; git clone --quiet --local --no-hardlinks seed "$staging/defradb$i"; git -C "$staging/defradb$i" remote set-url origin https://github.com/sourcenetwork/defradb.rs
  [[ $(git -C "$staging/defradb$i" rev-parse HEAD) = 9ec3af48c07d655bb974ca1f13e332ce1df5bcb3 ]]
  echo "# disposable trial slot $i" >> "$staging/defradb$i/Cargo.toml"; echo "bay note slot $i" > "$staging/defradb$i/bay-note.txt"
  truncate -s 768M "$img"; mkfs.ext4 -q -F -L BAYDATA -d "$staging" "$img"; rm -rf -- "$staging"
}
export -f make_disk; seq 50 | xargs -P2 -n1 bash -ec 'make_disk "$0"'; du -sk origin/disks; du -sk --apparent-size origin/disks
