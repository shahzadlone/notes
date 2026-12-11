#!/bin/sh
set -eu
export PATH=/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
slot=${2:?slot}; mode=${1:?phase}; backend=${3:?backend}
case "$slot" in ''|*[!0-9]*) exit 2;; esac
repo=$HOME/workspaces/defradb$slot
case "$mode" in
 init)
  mkdir -p "$HOME/workspaces" "$HOME/.omp/agent"
  git clone --template= /opt/bench/seed.bundle "$repo"
  git -C "$repo" remote set-url origin https://github.com/sourcenetwork/defradb.rs
  test "$(git -C "$repo" rev-parse HEAD)" = 9ec3af48c07d655bb974ca1f13e332ce1df5bcb3
  test -z "$(git -C "$repo" status --porcelain)"
  printf 'bay-%s-%s\n' "$backend" "$slot" >"$repo/.bench-local"
  sed "s/127\.0\.0\.1/${4:-127.0.0.1}/" /opt/bench/models.yml >"$HOME/.omp/agent/models.yml"
  ;;
 bridge) exec socat TCP4-LISTEN:28746,bind=127.0.0.1,reuseaddr,fork VSOCK-CONNECT:2:28746;;
 verify)
  cd "$repo"; git rev-parse HEAD; git remote get-url origin; cat .bench-local; git status --porcelain; grep -E '^edition|^rust-version' Cargo.toml | head; find "$HOME/.omp/agent/sessions" -name '*.jsonl' -exec ls -l {} \; 2>/dev/null || :
  ;;
 fresh|continue|migrated|print)
  cd "$repo"; nonce=$(cat .bench-local)
  manifest=$(grep -E '^(edition|rust-version) *=' Cargo.toml | head -2 | tr '\n' ';')
  case "$mode" in
   fresh|print) set --; prompt="Nonce $nonce. Cargo.toml: $manifest Which is the Rust edition? Return the four-digit edition only.";;
   continue) set -- --continue; prompt='What was the exact nonce in my first message? Return just the nonce.';;
   migrated) set -- --continue; prompt='Which four-digit Rust edition and which nonce were in the first message?';;
  esac
  [ "$mode" != print ] || set -- -p
  exec omp --offline --no-tools --no-rules --no-context-files --no-extensions --no-skills --no-title --model bench/qwen --system-prompt 'Answer the user in one short sentence.' "$@" "$prompt"
  ;;
 *) echo 'Unknown phase' >&2; exit 2;;
esac
