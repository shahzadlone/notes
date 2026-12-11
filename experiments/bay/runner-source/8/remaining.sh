#!/usr/bin/env bash
set -euo pipefail; cd /root/bay/nix8; [[ ${NIX8_GO:-} == 8 ]]; runner=$(readlink -f result)
stage=${1:?}; case $stage in first|continued|migrated) ;; *) exit 2;; esac
run_stage() { sync -f .; systemd-run --pipe --wait --collect --unit="bay-nix8-$1" -p MemoryMax=14G -p TasksMax=4096 --working-directory="$PWD" --setenv=NIX8_GO=8 /usr/bin/python3 trial.py "$1" "$2"; }
if [[ $stage == first ]]; then run_stage first "$runner"; fi
if [[ $stage != migrated ]]; then run_stage continued "$runner"; ./relocate.sh; fi
if [[ ! -f evidence/export.sha256 ]]; then systemd-run --pipe --wait --collect --unit=bay-nix8-copy -p MemoryMax=1536M -p PartOf=bay-nix8-controller.service --working-directory="$PWD" --setenv=NIX8_GO=8 ./finish-cold.sh; fi
run_stage migrated "$(readlink -f new/result)"
sync -f .; date -u +%FT%TZ
