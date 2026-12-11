#!/bin/bash
# Inside exactly one L2 guest; private agent state lives on its project disk.
set -euo pipefail
phase=$1; slot=$2; gateway=$3; export HOME=/work/home PI_CODING_AGENT_DIR=/work/home/.omp/agent PI_SKIP_VERSION_CHECK=1 OMP_SKIP_VERSION_CHECK=1 TERM=xterm-256color LANG=C.UTF-8
mountpoint -q /work || mount /work
cd "/work/defradb$slot"; test "$(git rev-parse HEAD)" = 9ec3af48c07d655bb974ca1f13e332ce1df5bcb3
if [[ $phase == inspect ]]; then printf '%s\t%s\t%s\n' "$slot" "$(cat /proc/sys/kernel/random/boot_id)" "$(git rev-parse HEAD)"; exit; fi
mkdir -p "$PI_CODING_AGENT_DIR"; sed "s/127\.0\.0\.1:28746/$gateway:28746/" /opt/bay/models.yml > "$PI_CODING_AGENT_DIR/models.yml"
printf 'startup: {setupWizard: false, changelogMode: hidden}\n' > "$PI_CODING_AGENT_DIR/config.yml"
args=(/opt/bay/omp --offline --no-tools --no-title --no-skills --no-rules --no-extensions --no-context-files --no-lsp --motion none --thinking off --model bench/qwen --system-prompt 'Answer the user in one short sentence.')
mark=$(printf 'bench-%02d-%s' "$slot" "$phase"); prompt="Fixture $mark. What Rust edition did the previous turn report? Reply only with the year."
case $phase in
first) prompt="Fixture $mark. Cargo.toml says edition = \"2021\"; rust-version = \"1.100\". What is the Rust edition? Reply only with the year.";;
continued|restored) args+=(--continue);;
*) exit 2;;
esac
exec "${args[@]}" "$prompt"
