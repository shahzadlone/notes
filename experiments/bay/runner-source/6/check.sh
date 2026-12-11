#!/bin/sh
# Trusted, explicitly provisioned *guest* hook. Only synthetic transcripts leave the private volume.
set -eu
case ${1:-start} in
 start)
  test "$(git -C /workspace rev-parse HEAD)" = 9ec3af48c07d655bb974ca1f13e332ce1df5bcb3
  test ! -S /var/run/docker.sock
  mkdir -p /workspace/.bay-evidence
  { git -C /workspace rev-parse HEAD; git -C /workspace remote get-url origin; cat /workspace/.bench-local; id; cat /proc/meminfo; } >/workspace/.bay-evidence/boot.txt
  setsid -f /bin/sh "$HOME/.bay-check.sh" watch </dev/null >/dev/null 2>&1;;
 watch)
  # Bound observer lifetime. Outputs are duplicate transcript artifacts, not a substitute for ID verification.
  end=$(( $(date +%s) + 360 )); while [ "$(date +%s)" -lt "$end" ]; do
   if test -d "$HOME/.omp/agent/sessions"; then find "$HOME/.omp/agent/sessions" -type f -name '*.jsonl' -exec sh -c 'for f do out=/workspace/.bay-evidence/${f##*/}; if ! cmp -s "$f" "$out"; then cp "$f" "$out.new" && mv "$out.new" "$out"; fi; done' sh {} +; fi
   if ! test -s /workspace/.bay-evidence/live-cwds.txt; then
    for p in /proc/[0-9]*; do e=$(readlink "$p/exe") || continue; case "$e" in */omp) printf '%s %s %s\n' "$p" "$e" "$(readlink "$p/cwd")";; esac; done >/workspace/.bay-evidence/live-cwds.txt
   fi
   sleep 1
  done;;
esac
