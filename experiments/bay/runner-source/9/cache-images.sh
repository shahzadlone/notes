#!/bin/bash
# Public-registry downloads only. Does not contact any Docker socket or run an image.
set -euo pipefail
cd -- "$(dirname -- "$0")"; umask 077
mkdir -p private/images private/oci/home/.docker
refrows() {
  while IFS=$'\t' read -r route sha; do
    local repo=${route%/manifests/*} tag=${route##*/}; printf '%s\t%s\t%s\n' "us-docker.pkg.dev/$repo:$tag" "$sha" "private/oci/${repo//\//_}.json"
  done <registry-pins.tsv
  while read -r ref _ code sha; do
    [[ $code == 200 ]]; local name=${ref%:*}; printf '%s\t%s\t%s\n' "docker.io/$ref" "$sha" "private/oci/${name//\//_}-manifest.json"
  done <public-registry.tsv
}
tmp=private/images/catalog.partial; : >"$tmp"
refrows | while IFS=$'\t' read -r ref sha mf; do
   name=${ref//\//_}; name=${name//:/_}.tar; archive=private/images/$name
   if [[ ! -f $archive ]]; then
      env -i PATH=/usr/bin:/bin HOME="$PWD/private/oci/home" DOCKER_CONFIG="$PWD/private/oci/home/.docker" GOMAXPROCS=1 nice -n 19 ionice -c 3 timeout 1200 private/bin/crane pull --platform linux/amd64 "${ref%:*}@$sha" "$archive.partial"
      mv "$archive.partial" "$archive"
   fi
   cfg=$(jq -er '.config.digest' "$mf"); member=$(tar -xOf "$archive" manifest.json | jq -er '.[0].Config'); actual=$(tar -xOf "$archive" "$member" | sha256sum | cut -d' ' -f1); [[ $cfg == sha256:$actual ]]
   printf '%s\t%s\t%s\t%s\n' "$ref" "$sha" "$cfg" "$name" >>"$tmp"; echo "cached $ref" >&2
done
mv "$tmp" private/images/catalog.tsv
