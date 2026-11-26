#!/bin/bash
# Three ways to link framegrab, and what each one needs from the target system.
# Run: bash linking.sh   (writes into /tmp/fg-link)
HERE=$(cd "$(dirname "$0")" && pwd); W=/tmp/fg-link; rm -rf $W; mkdir -p $W; cd $W
echo "host: $(ldd --version | head -1)"
gcc -O2 -o dyn "$HERE/src/framegrab.c" -lz && strip dyn
echo "== dynamic: NEEDED entries =="; readelf -d dyn | grep NEEDED
echo "== dynamic: highest glibc symbol version required =="
objdump -T dyn | grep -o 'GLIBC_[0-9.]*' | sort -uV | tr '\n' ' '; echo
echo "== which symbols need GLIBC_2.34 =="; objdump -T dyn | grep 'GLIBC_2.34' | awk '{print $NF}'
echo "== static glibc =="
gcc -O2 -static -o st_glibc "$HERE/src/framegrab.c" -lz 2>&1 | grep -o "warning: Using 'getaddrinfo'.*" | cut -c1-150
strip st_glibc
echo "== static musl (zlib built from the system's static archive is glibc-built, so build a tiny zlib-free variant) =="
sed 's/#include <zlib.h>//; s/zlibVersion()/"none"/; s/compressBound(n)/(uLongf)n/' "$HERE/src/framegrab.c" > nozlib.c
sed -i 's/uLongf/unsigned long/g; s/if (compress2(out, &m, in, n, 6) != Z_OK) return 1;/memcpy(out,in,n);/' nozlib.c
musl-gcc -O2 -static -o st_musl nozlib.c && strip st_musl
gcc -O2 -static -o st_glibc_nozlib nozlib.c 2>/dev/null && strip st_glibc_nozlib
gcc -O2 -o dyn_nozlib nozlib.c && strip dyn_nozlib
for f in dyn dyn_nozlib st_glibc st_glibc_nozlib st_musl; do printf '%-16s %8d bytes  %s\n' $f $(stat -c %s $f) "$(file -b $f | cut -d, -f1-2,5 | cut -c1-70)"; done
echo "== static binaries resolve names? =="
./st_glibc --resolve localhost; ./st_musl --resolve localhost 2>/dev/null || true
echo "== bundling: copy libz next to the binary and point RUNPATH at \$ORIGIN/../lib =="
mkdir -p AppDir/usr/bin AppDir/usr/lib; cp dyn AppDir/usr/bin/framegrab
cp -L $(ldd dyn | awk '/libz/{print $3}') AppDir/usr/lib/
patchelf --set-rpath '$ORIGIN/../lib' AppDir/usr/bin/framegrab
readelf -d AppDir/usr/bin/framegrab | grep -E 'RUNPATH|RPATH'
LD_DEBUG=libs AppDir/usr/bin/framegrab --version 2>&1 | grep -E 'trying file=AppDir/usr/bin/../lib/libz|calling init: .*libz|^framegrab' | sed "s#$W/##; s/^ *[0-9]*:\s*//" | head -3
