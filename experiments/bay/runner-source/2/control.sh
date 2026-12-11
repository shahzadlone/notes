#!/bin/bash
# Host controller for #2/#7. Invoke phases explicitly; only after their respective GO.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../.." && pwd); cd "$repo"; n=$1; shift; [[ $n == 2 || $n == 7 ]]; lab=$repo/experiments/2/lab.sh; run=$repo/experiments/$n; mkdir -p "$run/evidence"; op=$1
case $op in
boot)
  avail=$(awk '/MemAvailable:/{print int($2/1024)}' /proc/meminfo); cap=$(((avail-5120)/1024)); (( cap>18 )) && cap=18; (( cap>=12 )) || { echo "Admission refused: $avail MiB available"; exit 1; }
  echo "$(date -Is) available_MiB=$avail outer_GiB=$cap" | tee -a "$run/evidence/admission.txt"; NESTED_MEM=${cap}G "$lab" start offline
  ;;
forward) exec "$lab" forward;;
watch) exec "$repo/experiments/2/observe.py" "$run/evidence/host-$2.csv" "${3:-3600}";;
collect)
  "$lab" ssh "cd /var/lib/bay$n && tar cf - results" | tar -C "$run/evidence" -xf -
  ;;
copy)
  umask 077; mkdir -m 700 "$run/new"; "$lab" ssh "cd /var/lib/bay$n/new && tar --sparse -cf - --exclude=./devices ." | tar --no-same-permissions -C "$run/new" -xf -; chmod 700 "$run/new"
  ;;
run)
  shift; label=$(printf '%s-' "$@"); log=$run/evidence/$(date +%s)-${label%-}.log
  { echo "$(date -Is) /root/bay/common/trial.sh $n $*"; time "$lab" ssh "/root/bay/common/trial.sh $n $(printf '%q ' "$@")"; } 2>&1 | tee "$log"
  ;;
*) echo 'boot | forward | watch TAG [seconds] | collect | copy | run PHASE [stage [args...]]'; exit 2;;
esac
