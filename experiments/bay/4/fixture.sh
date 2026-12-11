#!/bin/sh
# Run inside the sbx guest, not the operator's clone.
set -eu
repo=$HOME/workspace/defradb1
rev=9ec3af48c07d655bb974ca1f13e332ce1df5bcb3
if [ "${1:-verify}" = init ]; then
  mkdir -p "$HOME/workspace"
  git clone --quiet /tmp/bay-seed.bundle "$repo"
  git -C "$repo" remote set-url origin https://github.com/sourcenetwork/defradb.rs
  printf '\n# bay-sbx4-dirty\n' >> "$repo/Cargo.toml"
  printf 'bay-sbx4-staged\n' > "$repo/bay-sbx4-index.txt"
  git -C "$repo" add -- bay-sbx4-index.txt
  printf 'bay-sbx4-untracked\n' > "$repo/bay-sbx4-note.txt"
  rm -f /tmp/bay-seed.bundle
fi
cd "$repo"
test "$(git rev-parse HEAD)" = "$rev"
test "$(git remote get-url origin)" = https://github.com/sourcenetwork/defradb.rs
test "$(tail -1 Cargo.toml)" = '# bay-sbx4-dirty'
test "$(git show :bay-sbx4-index.txt)" = bay-sbx4-staged
test "$(cat bay-sbx4-note.txt)" = bay-sbx4-untracked
git status --porcelain=v1
sha256sum Cargo.toml bay-sbx4-index.txt bay-sbx4-note.txt
