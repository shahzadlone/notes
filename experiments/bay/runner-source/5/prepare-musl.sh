#!/usr/bin/env bash
set -euxo pipefail
exp=$(cd "$(dirname "$0")/.." && pwd); lab=$exp/.lab/microtools
mkdir -p "$lab/musl"; cd "$lab/musl"; tag=v19.4.11
curl -fsSL --retry 3 "https://api.github.com/repos/can1357/oh-my-pi/releases/tags/$tag" -o "$lab/omp-release.json"
for asset in omp-linux-musl-x64 SHA256SUMS.txt; do
 curl -fsSL --retry 3 "https://github.com/can1357/oh-my-pi/releases/download/$tag/$asset" -o "$asset"
 jq -er --arg a "$asset" '.assets[]|select(.name==$a)|(.digest|sub("sha256:";""))+"  "+.name' "$lab/omp-release.json" | sha256sum -c -
done
grep -F ' omp-linux-musl-x64' SHA256SUMS.txt | sha256sum -c -; chmod 755 omp-linux-musl-x64
