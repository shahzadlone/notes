#!/usr/bin/env bash
set -euxo pipefail
lab=$(cd "$(dirname "$0")/../.lab/microtools" && pwd); dest=$lab/alpine-cxx; mkdir -p "$dest/root/usr/lib"; cd "$dest"
for pkg in libgcc libstdc++; do
 url=https://dl-cdn.alpinelinux.org/alpine/v3.23/main/x86_64/$pkg-15.2.0-r2.apk
 curl --retry 3 -fsSL "$url" -o "$pkg.apk"
 tar xzf "$pkg.apk" -C root --wildcards 'usr/lib/*.so*'
done
tar c -C root usr/lib >"$lab/cxx.tar"; sha256sum *.apk "$lab/cxx.tar"
