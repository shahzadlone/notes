#!/usr/bin/env bash
# Host stages distro packages without installing them. Does not launch an experiment.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../.." && pwd); D=$repo/experiments/.lab/nested
mkdir -p "$D"/{pkg,root,cloud,seed,log}
umask 077
pacman -Sp --print-format '%n %l %h' qemu-system-x86 qemu-img seabios | grep -v '^edk2-ovmf ' > "$D/pkg/index"
(cd "$D/pkg"; while read -r name url sha; do f=${url##*/}; test -s "$f" || curl -fL "$url" -o "$f"; echo "$sha  $f" | sha256sum -c -; bsdtar -xf "$f" -C "$D/root" usr/; done < index)
img=ubuntu-24.04-minimal-cloudimg-amd64.img
(cd "$D/cloud"; base=https://cloud-images.ubuntu.com/minimal/releases/noble/release; curl -fsSL "$base/SHA256SUMS" -o minimal.sums; test -s "$img" || curl -fL "$base/$img" -o "$img"; grep " $img\$\|\*$img\$" minimal.sums | sha256sum -c -)
"$repo/experiments/2/lab.sh" init
"$repo/experiments/2/lab.sh" start
