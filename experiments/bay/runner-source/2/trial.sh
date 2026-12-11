#!/bin/bash
# Runs in dedicated L1, in numbered order on GO. Each command is logged via host script.
set -euo pipefail
n=$1; op=$2; stage=${3:-origin}; [[ $(hostname) == bay-lab && $n =~ ^(2|7)$ && $stage =~ ^(origin|new)$ ]]; c=/root/bay/common; root=/var/lib/bay$n; mkdir -p "$root"; cd "$root"; driver=$c/incus.sh; [[ $n == 2 ]] || driver=$c/libvirt.sh
many(){ local fn=$1 count=$2 par=$3; seq "$count" | xargs -r -P"$par" -n1 "$driver" "$fn" "$stage"; }
case $op in
prepare) "$c/disks.sh" "$n"; "$driver" setup; "$c/network.sh" "$n" start; many define 50 2;;
start)
  count=${4:-25}; from=${5:-1}; seq "$from" "$count" | xargs -r -P3 -n1 "$driver" start "$stage"
  # Bounded readiness probe checks unique boot IDs and correct local clone; never infer boot from command success.
  seq "$from" "$count" | xargs -r -P8 -n1 bash -c 'for a in $(seq 75); do "$1/remote.sh" "$2" "$3" /opt/bay/slot.sh inspect "$3" "10.77.$2.1" 2>/dev/null && exit; sleep 1; done; echo "unready: $3" >&2; exit 1' SLOT "$c" "$n";;
wave) "$c/wave.py" "$n" "$4" "$5" "${@:6}";;
stop) many stop "${4:-25}" 6;;
migrate)
  mkdir -p new; cp -a --sparse=always origin/disks new/; if [[ $n == 2 ]]; then many export 50 3; else cp -a --sparse=always origin/{base.qcow2,roots,nvram,domains} new/; fi
  du -sk new; many remove 50 3; mv origin origin.offline; mv known known.origin 2>/dev/null || true; "$0" "$n" restore new;;
restore) many define 50 3;;
cleanup) many remove 50 3; "$c/network.sh" "$n" stop; "$driver" cleanup;;
esac
