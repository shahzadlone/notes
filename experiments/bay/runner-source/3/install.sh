#!/usr/bin/env bash
# Installs project-local binaries only, verifies GitHub-reported digest AND upstream checksum file.
set -euxo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
d=$root/.lab/microtools
mkdir -p "$d"/{msb,terra,agents}; cd "$d"
get() {
 local repo=$1 tag=$2 artifact=$3
 curl --retry 3 -fsSL "https://github.com/$repo/releases/download/$tag/$artifact" -o "$artifact"
 jq -er --arg file "$artifact" '.assets[] | select(.name==$file) | (.digest|sub("sha256:";""))+"  "+.name' "${repo##*/}.json" | sha256sum -c -
}
install_archive() {
 local repo=$1 tag=$2 checks=$3 archive=$4 target=$5
 curl --retry 3 -fsSL "https://api.github.com/repos/$repo/releases/tags/$tag" -o "${repo##*/}.json"
 get "$repo" "$tag" "$checks"; get "$repo" "$tag" "$archive"
 grep -F " $archive" "$checks" | sha256sum -c -
 if [[ $target == agents ]]; then install -m 755 "$archive" "$target/agents-sandbox"; else tar xzf "$archive" -C "$target"; fi
}
install_archive superradcompany/microsandbox v0.8.4 checksums.sha256 microsandbox-linux-x86_64.tar.gz msb
install_archive terrarium-sh/terrarium v0.8.1-beta SHA256SUMS terra-x86_64-linux.tar.gz terra
install_archive inoio/agents-sandbox v0.7.4 checksums.txt agents-sandbox-linux-amd64 agents
