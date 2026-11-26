#!/bin/sh
# Packet captures and handshake timings on the emulated link (RTT 40 ms, 20 Mbit/s, no loss).
# Needs pki.sh first. Run as root: sh wire.sh > wire_output.txt 2>&1
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY all_proxy grpc_proxy GRPC_PROXY
export no_proxy="*" NO_PROXY="*"
H=$(cd "$(dirname "$0")" && pwd); P=/tmp/pki; W=/tmp/wire; rm -rf $W; mkdir -p $W
C="ip netns exec cli"; S="ip netns exec srv"
sh $H/topo.sh down; sh $H/topo.sh up 20 20 100000 0 0
cd $P
$S python3 -m http.server 8080 --bind 0.0.0.0 >/dev/null 2>&1 &
$S openssl s_server -accept 8443 -cert srv.crt -key srv.key -cert_chain int.crt -www -quiet >/dev/null 2>&1 &
$S openssl s_server -accept 8444 -cert srv.crt -key srv.key -cert_chain int.crt -Verify 1 -CAfile root.crt -verify_return_error -www -quiet >/dev/null 2>&1 &
$S python3 $H/wire_helpers.py grpc-server >/dev/null 2>&1 &
$S python3 $H/wire_helpers.py quic-server >/dev/null 2>&1 &
$S python3 $H/wire_helpers.py dns-server >/dev/null 2>&1 &
sleep 2
CURL="curl -s -o /dev/null --cacert $P/root.crt --resolve api.example.com:8443:192.0.2.2 --resolve api.example.com:8444:192.0.2.2"
FMT='%{time_connect} %{time_appconnect} %{time_starttransfer}\n'
med() { sort -n | awk '{a[NR]=$0} END{print a[int((NR+1)/2)]}'; }
echo "## 1 time to first byte, median of 7 (seconds: connect / TLS done / first byte)"
for mode in "http http://192.0.2.2:8080/" "tls1.3 https://api.example.com:8443/" "tls1.2 --tls-max 1.2 https://api.example.com:8443/"; do
  set -- $mode; name=$1; shift
  for i in 1 2 3 4 5 6 7; do $C $CURL -w "$FMT" "$@"; done > $W/t.txt
  printf "%-7s connect %s  tls %s  first-byte %s\n" $name $(cut -d' ' -f1 $W/t.txt | med) $(cut -d' ' -f2 $W/t.txt | med) $(cut -d' ' -f3 $W/t.txt | med)
done
echo "## 2 TCP handshake and teardown of one plain HTTP request"
$C tcpdump -i c0 -w $W/http.pcap -U tcp port 8080 >/dev/null 2>&1 & TD=$!; sleep 1
$C curl -s -o /dev/null http://192.0.2.2:8080/; sleep 1; kill $TD; sleep 0.5
tshark -r $W/http.pcap -T fields -e frame.time_relative -e ip.src -e tcp.flags.str -e tcp.seq -e tcp.ack -e tcp.len -e tcp.window_size_value -e tcp.options.mss_val -e tcp.options.wscale.shift -e _ws.col.Info -o tcp.relative_sequence_numbers:TRUE 2>/dev/null | cut -c1-160
echo "## 3 TLS 1.3 handshake, decrypted with the client's key log"
$C tcpdump -i c0 -w $W/tls.pcap -U tcp port 8443 >/dev/null 2>&1 & TD=$!; sleep 1
SSLKEYLOGFILE=$W/keys.log $C $CURL https://api.example.com:8443/; sleep 1; kill $TD; sleep 0.5
tshark -r $W/tls.pcap -o tls.keylog_file:$W/keys.log -Y tls -T fields -e frame.time_relative -e ip.src -e frame.len -e tls.handshake.type -e _ws.col.Info 2>/dev/null | cut -c1-170
echo "## ClientHello details"
tshark -r $W/tls.pcap -Y 'tls.handshake.type==1' -V 2>/dev/null | grep -E 'Cipher Suite: |Supported Version: |Group: |Server Name: |ALPN Next Protocol' | sed 's/^ *//' | sort -u | head -30
echo "## 4 mutual TLS"
for c in "none" "leaf --cert $P/cli.crt --key $P/cli.key" "leaf+intermediate --cert $P/cli-chain.crt --key $P/cli.key"; do
  set -- $c; name=$1; shift
  r=$($C curl -sS -o /dev/null -w '%{http_code}' --cacert $P/root.crt --resolve api.example.com:8444:192.0.2.2 "$@" https://api.example.com:8444/ 2>&1 | sed 's/.*error:[0-9A-F]*:SSL routines:://; s/, errno 0//')
  echo "client sends $name: $r"
done
echo "## 5 gRPC on the wire (HTTP/2 frames)"
$C tcpdump -i c0 -w $W/grpc.pcap -U tcp port 50051 >/dev/null 2>&1 & TD=$!; sleep 1
$C python3 $H/wire_helpers.py grpc-client; sleep 1; kill $TD; sleep 0.5
tshark -r $W/grpc.pcap -d tcp.port==50051,http2 -Y http2 -T fields -e frame.time_relative -e ip.src -e _ws.col.Info 2>/dev/null | cut -c1-170
tshark -r $W/grpc.pcap -d tcp.port==50051,http2 -Y http2 -V 2>/dev/null | grep -E 'Header: (:method|:path|:scheme|content-type|te|grpc-timeout|grpc-status|grpc-message)|Length: [0-9]+$|DATA|gRPC' | sed 's/^ *//' | sort | uniq -c | head -30
echo "## 6 QUIC"
$C tcpdump -i c0 -w $W/quic.pcap -U udp port 4433 >/dev/null 2>&1 & TD=$!; sleep 1
for i in 1 2 3; do SSLKEYLOGFILE=$W/qkeys.log $C python3 $H/wire_helpers.py quic-client; done; sleep 1; kill $TD; sleep 0.5
tshark -r $W/quic.pcap -o tls.keylog_file:$W/qkeys.log -T fields -e frame.time_relative -e ip.src -e frame.len -e quic.long.packet_type -e _ws.col.Info 2>/dev/null | head -14 | cut -c1-170
echo "## 7 DNS"
$C dig @192.0.2.2 api.example.com A +short >/dev/null
$C dig @192.0.2.2 api.example.com A +noall +answer +stats | grep -E 'IN|Query time|MSG SIZE'
echo "## sizes of captures"; ls -la $W | awk '{print $5, $9}'
kill $(jobs -p) 2>/dev/null; sleep 0.5; sh $H/topo.sh down
