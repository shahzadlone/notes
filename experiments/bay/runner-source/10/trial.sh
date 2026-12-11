#!/usr/bin/env bash
# Requires explicit release by experiment coordinator. Origin and destination never run concurrently.
set -euo pipefail
umask 077
[[ ${CUBE_GO:-} = 10 ]] || { echo '#10 is not released' >&2; exit 2; }; : "${CUBE_RAM_MIB:?use coordinator-approved MiB}"
cd "$(dirname "$0")"; here=$PWD; phase=; sampler=; forward=; running=; exported=0
if [[ ${1:-all} = restore-only ]]; then
  # Operator resumed an isolated source after a setup failure. This entry may only use a completed cold export with the old node off.
  test ! -e private/origin/pid; test ! -e new/node; test ! -e observations/restore-operations.log
  jq -e '(.archives|length)==50 and (.sessions|length)==25' new/transfer/manifest.json >/dev/null
  exported=1; phases=(new); exec > >(tee observations/restore-operations.log) 2>&1
else
  [[ ${1:-all} = all ]]; phases=(origin new); mkdir observations; exec > >(tee observations/operations.log) 2>&1
fi
cleanup() {
  local rc=$?; set +e; trap - EXIT
  if [[ -n $running ]]; then
    if [[ -f $run_dir/pid && -d /proc/$guestpid ]]; then
      if ./node.sh ssh "$phase" 'test -d /root/cube10/evidence'; then mkdir -p "observations/$phase"; ./node.sh ssh "$phase" 'tar -C /root/cube10/evidence -cf - .' | tar --no-same-owner -C "observations/$phase" -xf -; fi
      if ! ./node.sh stop "$phase"; then echo "Shutdown not confirmed: $phase"; rc=1; fi
    else echo "Private QEMU no longer running; use retained qcow2 and sampler for diagnostics."; fi
    if [[ -n $forward ]]; then wait "$forward"; fi
    if [[ -n $sampler ]]; then wait "$sampler"; fi
  fi
  printf 'end_utc=%s exit=%d origin_exported=%d\n' "$(date -u +%FT%TZ)" "$rc" "$exported"; exit "$rc"
}
trap cleanup EXIT
for phase in "${phases[@]}"; do
  run_dir=$here/private/origin; [[ $phase = origin ]] || { ((exported==1)); run_dir=$here/new/node; }
  printf 'phase=%s start_utc=%s ram_mib=%s\n' "$phase" "$(date -u +%FT%TZ)" "$CUBE_RAM_MIB"; grep -E '^MemTotal|^MemAvailable|^Swap' /proc/meminfo; df -B1 .; cat /proc/pressure/memory
  ./node.sh init "$phase"; ./node.sh start "$phase"; running=1; guestpid=$(cat "$run_dir/pid"); python3 sample-node.py "$guestpid" "$run_dir" > "observations/$phase-laptop.jsonl" & sampler=$!
  # SSH starts after cloud-init has inserted the private key. Connection attempts are restricted to the assigned loopback endpoint.
  ok=; for ((i=0;i<36;i++)); do test -s "$run_dir/pid" || break; if ./node.sh ssh "$phase" "test \"\$(hostname)\" = cube10-$phase"; then ok=1; break; fi; sleep 1; done; test "$ok" = 1
  ./node.sh forward "$phase" & forward=$!; ./node.sh setup "$phase"
  if [[ $phase = origin ]]; then ./node.sh ssh origin 'cd /root/cube10/inputs && python3 run.py origin pilot'; fi
  if [[ $phase = new ]]; then
    # Only explicit per-slot Git/omp tar files and integrity manifest. No VM disk, role token, SSH key, or source state is mounted.
    tar -C new -cf - transfer | ./node.sh ssh new 'test ! -e /root/cube10/transfer && tar -xf - -C /root/cube10'
  fi
  ./node.sh ssh "$phase" "cd /root/cube10/inputs && python3 run.py $phase"
  if [[ $phase = origin ]]; then
    mkdir -p new; t0=$(date +%s%N); ./node.sh ssh origin 'test -s /root/cube10/transfer/manifest.json && tar -C /root/cube10 -cf - transfer' | tar -C new --no-same-owner -xf -; t1=$(date +%s%N); printf 'transfer_copy_ns=%s\n' "$((t1-t0))"; du -sB1 new/transfer; du -sB1 --apparent-size new/transfer; exported=1
  fi
  mkdir -p "observations/$phase"; ./node.sh ssh "$phase" 'tar -C /root/cube10/evidence -cf - .' | tar --no-same-owner -C "observations/$phase" -xf -
  ./node.sh stop "$phase"; wait "$forward" || [[ $? = 255 ]]; wait "$sampler"; [[ ! -e /proc/$guestpid ]]; running=; sampler=; forward=; stat -c '%n apparent=%s blocks_512=%b' "$run_dir"/{root,xfs}.qcow2
  printf 'phase=%s poweroff_utc=%s\n' "$phase" "$(date -u +%FT%TZ)"
done
