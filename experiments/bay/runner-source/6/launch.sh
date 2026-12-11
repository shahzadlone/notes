#!/usr/bin/env bash
# Main releases #6 AFTER #5 stops; targets NestedLab's designated Ubuntu guest only.
set -euxo pipefail
here=$(cd "$(dirname "$0")" && pwd); exp=$(dirname "$here"); ctrl=$exp/2/lab.sh
[[ $("$ctrl" ssh 'hostname -s') = bay-lab ]]; "$ctrl" ssh 'test -e /dev/kvm && test -e /root/bay/common/omp'
mkdir -p "$here/observations"
python3 "$here/host-guard.py" & guard=$!
trap 'kill "$guard" 2>/dev/null || :; wait "$guard" || :' EXIT
"$ctrl" ssh 'install -d /srv/bay6 && cat > /root/bay6-agents' <"$exp/.lab/microtools/agents/agents-sandbox"
for name in setup-guest.sh check.sh launcher.py; do "$ctrl" ssh "cat >/srv/bay6/$name && chmod 755 /srv/bay6/$name" <"$here/$name"; done
"$ctrl" ssh 'cat >/srv/bay6/cohort.py' <"$exp/cohort.py"
# Only start a tunnel when the designated model listener does not already exist in the outer guest.
pid=; if ! "$ctrl" ssh 'curl -fsS --max-time 2 http://127.0.0.1:28746/health'; then "$ctrl" forward & pid=$!; fi
cleanup() {
 kill "$guard" 2>/dev/null || :; wait "$guard" || :
 "$ctrl" ssh 'test "$(hostname -s)" = bay-lab || exit 1; systemctl stop bay6-model-only bay6-model-socket || :; if ip netns list | grep -q "^bay6model\b"; then ip netns del bay6model; fi; systemctl stop docker.socket docker.service || :'
 if [[ $pid ]]; then kill "$pid" 2>/dev/null || :; wait "$pid" || :; fi
}
trap cleanup EXIT
"$ctrl" ssh 'bash /srv/bay6/setup-guest.sh' |& tee "$here/observations/setup.log"
# Outer guest itself has a hard RAM bound; preserve 1.5 GiB inside for the OS/Docker daemon, no unlimited VMs.
"$ctrl" ssh 'set -eu; mem=$(awk "/MemTotal/ {print int(\$2/1024)-1536}" /proc/meminfo); systemd-run --quiet --wait --pipe --collect --unit=bay6-driver -p User=bay6 -p "MemoryMax=${mem}M" -p MemorySwapMax=0 -p TasksMax=8192 -p CPUQuota=600% -p WorkingDirectory=/srv/bay6 /usr/bin/python3 /srv/bay6/launcher.py' |& tee "$here/observations/driver.log" || status=$?
"$ctrl" ssh 'tar -C /srv/bay6/old -czf - evidence' | tar -xzf - -C "$here/observations"
"$ctrl" ssh 'du -sh /srv/bay6/{old,new}; df -h /srv/bay6; for p in old new; do test ! -d /srv/bay6/$p/projects/defradb1 || git -c safe.directory="*" -C /srv/bay6/$p/projects/defradb1 rev-parse HEAD; done' >"$here/observations/storage.txt"
exit "${status:-0}"
