#!/usr/bin/env bash
# Executed only in slot 4. Public objects at the pinned HEAD; no host working files or Git config.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
seed=$here/../1/defradb1
input=$here/../.lab/sbx/input
rev=9ec3af48c07d655bb974ca1f13e332ce1df5bcb3
mkdir -p "$input"; cd "$input"
[[ ! -e seed.bundle ]]
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
[[ $(git -C "$seed" rev-parse HEAD) == "$rev" ]]
git -C "$seed" bundle create "$PWD/seed.bundle" HEAD
git bundle list-heads seed.bundle
test "$(git bundle list-heads seed.bundle)" = "$rev HEAD"
chmod 644 seed.bundle
sha256sum seed.bundle
stat -c 'bundle_bytes=%s' seed.bundle
