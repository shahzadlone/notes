#!/usr/bin/env bash
# Materialize the durable private copies on the laptop, without controller private keys.
set -euo pipefail; cd "$(dirname "$0")"; umask 077
lab=../2/lab.sh
[[ ! -e new ]]; mkdir new
"$lab" ssh 'set -eu; cd /root/bay/nix8; python3 -c "import json; s=json.load(open(\"evidence/migrated/shutdown.json\")); assert len(s)==25 and all(v[\"exit\"]==0 and v[\"socket_removed\"] and not v.get(\"forced\") for v in s.values())"; cd new; exec tar --sparse --format=pax -cf - media/tools.raw instances recipe runtime.nar closure.paths' | tar --sparse -C new -xf -
for n in 01 25 50; do sha256sum "new/instances/$n/project.raw"; done > retained.sha256
sha256sum new/media/tools.raw new/runtime.nar >>retained.sha256
"$lab" ssh 'set -e; cd /root/bay/nix8; sha256sum new/instances/{01,25,50}/project.raw new/media/tools.raw new/runtime.nar' | cmp - retained.sha256
du -sk new; du -sk --apparent-size new
