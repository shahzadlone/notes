#!/bin/bash
set -euo pipefail
[[ $(hostname) == bay-lab && $1 =~ ^(2|7)$ && $2 =~ ^[0-9]+$ && $2 -ge 1 && $2 -le 50 ]]; n=$1; i=$2; shift 2; tty=(); [[ ${1:-} != --tty ]] || { tty=(-tt); shift; }
# Private disposable inner network and ephemeral keys. Never accept general SSH config/agent.
exec ssh "${tty[@]}" -F /dev/null -i /root/bay/base/login -o BatchMode=yes -o IdentitiesOnly=yes -o IdentityAgent=none -o ForwardAgent=no -o ConnectTimeout=4 -o UserKnownHostsFile=/var/lib/bay$n/known -o GlobalKnownHostsFile=/dev/null -o StrictHostKeyChecking=accept-new -o LogLevel=ERROR root@10.77.$n.$((50+i)) "$@"
