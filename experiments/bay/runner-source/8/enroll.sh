#!/usr/bin/env bash
# Called in the disposable outer VM, after GO only. Format new sparse files only.
set -euo pipefail
umask 077
cd /root/bay/nix8
: "${NIX8_GO:?numbered GO required}"; [[ $NIX8_GO == 8 && ! -e origin && ! -e ssh && ! -e media ]]
common=/root/bay/common
seed=/root/bay/cloud/seed.gitbundle
revision=9ec3af48c07d655bb974ca1f13e332ce1df5bcb3
mkdir origin ssh media evidence
ssh-keygen -q -t ed25519 -N '' -f ssh/controller -C 'disposable nix8 only'
mkdir media/seed
cp "$common/omp" media/seed/omp
cp inside.py media/seed/inside.py
chmod 0755 media/seed; chmod 0555 media/seed/omp; chmod 0444 media/seed/inside.py
truncate -s 384M media/tools.raw
mkfs.ext4 -q -F -m 0 -d media/seed media/tools.raw
chmod 444 media/tools.raw
rm -- media/seed/{omp,inside.py}; rmdir media/seed
printf 'slot\tsetup_start_ns\tsetup_end_ns\tcommit\tgit_objects\n' > evidence/enrolled.tsv
for n in $(seq 1 50); do
  start=$(date +%s%N); slot=$(printf '%02d' "$n"); d=origin/$slot; mkdir -m 700 "$d"; tree=$(mktemp -d --tmpdir="$d" seed.XXXXXX)
  chmod 0755 "$tree"
  h=$tree/bench; dir=$h/defradb$n; mkdir -p "$h/.ssh" "$h/.omp/agent" "$tree/sshd"
  git clone --quiet --template= "$seed" "$dir"
  git -C "$dir" remote set-url origin https://github.com/sourcenetwork/defradb.rs
  [[ $(git -C "$dir" rev-parse HEAD) == "$revision" && -z $(git -C "$dir" status --porcelain) && ! -e $dir/.git/objects/info/alternates ]]
  grep -Eq '^edition *= *"2021"' "$dir/Cargo.toml"; grep -Eq '^rust-version *= *"1\.100"' "$dir/Cargo.toml"
  printf '\nNix8 staged %s\n' "$slot" >> "$dir/README.md"; git -C "$dir" add -- README.md
  printf '\nNix8 unstaged %s\n' "$slot" >> "$dir/README.md"; printf 'nix8-%s\n' "$slot" > "$dir/.bench-note"
  cp "$common/models.yml" "$h/.omp/agent/models.yml"; printf 'startup: {setupWizard: false, changelogMode: hidden}\n' > "$h/.omp/agent/config.yml"
  cp ssh/controller.pub "$h/.ssh/authorized_keys"; ssh-keygen -q -t ed25519 -N '' -f "$tree/sshd/host" -C "guest-$slot"
  awk -v host="[127.0.0.1]:$((30800+n))" '{print host,$1,$2}' "$tree/sshd/host.pub" >> ssh/known_hosts
  objects=$(git -C "$dir" rev-parse 'HEAD^{tree}'); chown -R 1000:100 "$h"
  truncate -s 1G "$d/project.raw"; mkfs.ext4 -q -F -m 0 -E lazy_itable_init=1,lazy_journal_init=1 -d "$tree" "$d/project.raw"
  chown nobody:nogroup "$d/project.raw" "$d"; ln media/tools.raw "$d/tools.raw"
  rm -rf -- "$tree" # fresh mktemp population tree only, never the source bundle/clone
  printf '%s\t%s\t%s\t%s\t%s\n' "$slot" "$start" "$(date +%s%N)" "$revision" "$objects" >> evidence/enrolled.tsv
done
sha256sum media/tools.raw > evidence/tools.sha256
du -sk origin media > evidence/allocated-kib.initial
