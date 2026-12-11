#!/bin/bash
# Inside the disposable L1 only. Never forward a host management socket.
set -euo pipefail
[[ $(hostname) == bay-lab && $1 =~ ^(2|7)$ ]]; n=$1; bridge=baybr$n; addr=10.77.$n.1; chain=BAYLAB$n
case $2 in
start)
  iptables -N "$chain"; iptables -A "$chain" -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT; iptables -A "$chain" -p udp --dport 67 -j ACCEPT; iptables -A "$chain" -d "$addr" -p tcp --dport 28746 -j ACCEPT; iptables -A "$chain" -j DROP; iptables -I INPUT -i "$bridge" -j "$chain"; iptables -I FORWARD -i "$bridge" -j DROP
  systemd-run --unit="bay-model$n" /usr/bin/socat "TCP4-LISTEN:28746,bind=$addr,fork,reuseaddr" TCP4:127.0.0.1:28746;;
stop)
  systemctl stop "bay-model$n.service"; iptables -D FORWARD -i "$bridge" -j DROP; iptables -D INPUT -i "$bridge" -j "$chain"; iptables -F "$chain"; iptables -X "$chain";;
esac
