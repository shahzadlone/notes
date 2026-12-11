#!/usr/bin/env bash
# Host transport only. Requires the sequential release; no changes to host Nix/KVM.
set -euo pipefail
cd "$(dirname "$0")"; [[ ${1:-} == GO-8 ]]; umask 077
lab=../2/lab.sh
"$lab" ssh 'umask 077; mkdir -p /root/bay/nix8/recipe; test ! -e /root/bay/nix8/evidence; test ! -e /root/bay/nix8/origin'
tar -cf - flake.nix flake.lock | "$lab" ssh 'tar -C /root/bay/nix8/recipe -xf -'
tar -cf - inside.py trial.py enroll.sh relocate.sh run.sh summarize.py | "$lab" ssh 'tar -C /root/bay/nix8 -xf -'
set +e
python3 guard.py
status=$?
set -e
"$lab" ssh 'cd /root/bay/nix8; python3 summarize.py evidence' > summary.json
mkdir -p private/evidence
"$lab" ssh 'cd /root/bay/nix8; if test -d evidence; then tar -cf - evidence; else tar -cf - --files-from /dev/null; fi' | tar -C private -xf -
exit "$status"
