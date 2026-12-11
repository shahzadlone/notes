#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
lab=$here/../.lab/sbx
mkdir -p "$lab/pkg"; cd "$lab"
file=DockerSandboxes-linux-amd64-ubuntu2404.deb
sha=3c21d2aa7303861ae0a6b11d2237f823275ef7b7a6e0fc71893bf54ec1519e87
curl -fLSs --retry 2 --output "$file" "https://github.com/docker/sbx-releases/releases/download/v0.56.0/$file"
printf '%s  %s\n' "$sha" "$file" | sha256sum --check
ar t "$file"
control=$(ar t "$file" | grep '^control\.tar'); data=$(ar t "$file" | grep '^data\.tar')
ar p "$file" "$control" | bsdtar -xOf - ./control
ar p "$file" "$data" | bsdtar -xvf - -C pkg
