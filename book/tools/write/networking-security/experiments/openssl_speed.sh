#!/bin/sh
# Single-core throughput of common primitives (Section 8.8). Run: sh openssl_speed.sh > openssl_speed_output.txt
openssl version; grep -m1 'model name' /proc/cpuinfo; grep -o -m1 -w -E 'aes|sha_ni|vaes|avx2' /proc/cpuinfo | sort -u | tr '\n' ' '; echo
for a in aes-128-gcm aes-256-gcm chacha20-poly1305 sha256 sha512; do
  taskset -c 3 openssl speed -seconds 2 -bytes 16384 -evp $a 2>/dev/null | tail -1
done
taskset -c 3 openssl speed -seconds 2 rsa2048 ecdsap256 ed25519 ecdhp256 ecdhx25519 2>/dev/null | grep -A1 -E '^ +(sign|op)' | grep -v '^--'
