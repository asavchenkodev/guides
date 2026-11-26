#!/bin/sh
# Build the test link:  [ns cli 192.0.2.1] c0 --- c1 [ns mid: linkemu] s1 --- s0 [ns srv 192.0.2.2]
# usage: sh topo.sh up DELAY_MS RATE_MBIT BUF_BYTES LOSS_AB LOSS_BA   |   sh topo.sh down
set -e
if [ "$1" = down ]; then
  [ -f /tmp/linkemu.pid ] && kill $(cat /tmp/linkemu.pid) 2>/dev/null || true
  pkill -x iperf3 2>/dev/null || true
  for n in cli mid srv; do ip netns del $n 2>/dev/null || true; done
  exit 0
fi
[ -x /tmp/linkemu ] || gcc -O2 -o /tmp/linkemu "$(dirname "$0")/linkemu.c"
for n in cli mid srv; do ip netns add $n; done
ip link add c0 netns cli type veth peer name c1 netns mid
ip link add s0 netns srv type veth peer name s1 netns mid
for p in "cli c0" "mid c1" "mid s1" "srv s0"; do
  set -- $p "$@"; ns=$1; ifc=$2; shift 2
  ip netns exec $ns ethtool -K $ifc tso off gso off gro off tx off rx off >/dev/null 2>&1 || true
  ip netns exec $ns ip link set $ifc up
  ip netns exec $ns ip link set lo up
done
ip netns exec mid ip link set c1 promisc on
ip netns exec mid ip link set s1 promisc on
ip netns exec cli ip addr add 192.0.2.1/24 dev c0
ip netns exec srv ip addr add 192.0.2.2/24 dev s0
shift 1
ip netns exec mid /tmp/linkemu c1 s1 "$@" > /tmp/linkemu.log 2>&1 &
echo $! > /tmp/linkemu.pid
sleep 0.5
