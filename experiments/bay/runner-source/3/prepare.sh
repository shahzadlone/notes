#!/usr/bin/env bash
# Prepares immutable inputs, never boots a VM. Refuse a dirty seed.
set -euxo pipefail
# Public archive: use an explicitly provisioned executable, never the operator's HOME.
: "${BAY_BENCH_OMP:?set BAY_BENCH_OMP to an absolute path ending in /omp}"
[[ $BAY_BENCH_OMP == /*/omp && -f $BAY_BENCH_OMP && -x $BAY_BENCH_OMP ]] || exit 2
exp=$(cd "$(dirname "$0")/.." && pwd); lab=$exp/.lab/microtools; src=$exp/1/defradb1
sha=9ec3af48c07d655bb974ca1f13e332ce1df5bcb3
[[ $(git -C "$src" rev-parse HEAD) = "$sha" && -z $(git -C "$src" status --porcelain) ]]
work=$lab/inputs; p=$work/root; mkdir -p "$p"/{usr/local/bin,opt/bench/lib,lib64} "$lab/archive" "$exp/3/m"/{lib,bin} "$lab/home"
ln -fs "$lab/msb/msb" "$exp/3/m/bin/msb"; ln -fs "$lab/msb/libkrunfw.so.5.6.1" "$exp/3/m/lib/libkrunfw.so.5"; ln -fs libkrunfw.so.5 "$exp/3/m/lib/libkrunfw.so"
chmod 755 "$lab/terra/terra"
for program in /usr/bin/git /usr/bin/socat "$BAY_BENCH_OMP"; do
  install -m 755 "$program" "$p/opt/bench/"
  ldd "$program" | awk '/=> \/|^\s*\//{for(i=1;i<=NF;i++) if($i ~ /^\//) print $i}' | while read -r lib; do cp -L "$lib" "$p/opt/bench/lib/$(basename "$lib")"; done
  printf '#!/bin/sh\nexport LD_LIBRARY_PATH=/opt/bench/lib\nexec /opt/bench/%s "$@"\n' "${program##*/}" >"$p/usr/local/bin/${program##*/}"
  chmod 755 "$p/usr/local/bin/${program##*/}"
done
cp -L /usr/lib/ld-linux-x86-64.so.2 "$p/lib64/ld-linux-x86-64.so.2"
install -m 755 "$exp/.lab/bin/herdr" "$p/usr/local/bin/herdr"
cp "$exp/models.yml" "$p/opt/bench/"
cp "$exp/3/inside.sh" "$p/usr/local/bin/inside"; chmod +x "$p/usr/local/bin/inside"
git -C "$src" bundle create "$p/opt/bench/seed.bundle" HEAD "$(git -C "$src" symbolic-ref HEAD)"
sha256sum "$p"/opt/bench/{omp,seed.bundle} "$p/usr/local/bin/herdr"
tar --owner=0 --group=0 -cf "$work/payload.tar" -C "$p" .
cd "$lab/archive"
base=alpine-minirootfs-3.23.8-x86_64.tar.gz
curl --retry 3 -fsSLO "https://dl-cdn.alpinelinux.org/alpine/v3.23/releases/x86_64/$base"
echo "56e2810205c17a5dff78cdd7b2c2af4ccdef16f18d765d5bb0f527438b136676  $base" | sha256sum -c -
gzip -dc "$base" >base.tar; layer=$(sha256sum base.tar | cut -d' ' -f1); payload=$(sha256sum "$work/payload.tar" | cut -d' ' -f1)
printf '{"architecture":"amd64","os":"linux","config":{"Env":["PATH=/usr/local/bin:/usr/bin:/bin:/sbin:/usr/sbin","HOME=/root"],"Cmd":["/bin/sh"]},"rootfs":{"type":"layers","diff_ids":["sha256:%s","sha256:%s"]}}' "$layer" "$payload" >config.json
printf '[{"Config":"config.json","RepoTags":["baybench:local"],"Layers":["base.tar","payload.tar"]}]' > manifest.json
tar -cf "$lab/msb-image.tar" manifest.json config.json base.tar -C "$work" payload.tar
export HOME=$lab/home MSB_HOME=$exp/3/m
"$lab/msb/msb" image load -i "$lab/msb-image.tar" -t baybench:local
