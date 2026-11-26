#!/bin/bash
# How big is an update? Two releases of an embedded root file system that differ by (a) a patch release of one
# large dependency (numpy 2.1.0 -> 2.1.1 wheels from PyPI, standing in for a library update) and (b) a rebuilt
# application binary. Compares a full image, file-level deltas and binary deltas (bsdiff, zstd --patch-from).
set -e
HERE=$(cd "$(dirname "$0")" && pwd); WH=${WH:-/tmp/claude-0/wheels}; W=/tmp/fg-delta; rm -rf $W; mkdir -p $W; cd $W
mk() { # $1 = dir, $2 = numpy version, $3 = framegrab version string
  mkdir -p $1/usr/bin $1/usr/lib/python3/site-packages $1/usr/lib/x86_64-linux-gnu
  cp -a /usr/lib/x86_64-linux-gnu/{libc.so.6,libstdc++.so.6*,libm.so.6,libz.so.1*,libssl.so.3,libcrypto.so.3} $1/usr/lib/x86_64-linux-gnu/ 2>/dev/null || true
  cp -a /usr/bin/{bash,tar,gzip,find,grep,sed} $1/usr/bin/
  python3 -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" $WH/numpy-$2-*.whl $1/usr/lib/python3/site-packages
  gcc -O2 -DFG_VERSION="\"$3\"" -o $1/usr/bin/framegrab "$HERE/src/framegrab.c" -lz; strip $1/usr/bin/framegrab
  find $1 -exec touch -h -d @1763049600 {} +
}
mk v1 2.1.0 1.4.0; mk v2 2.1.1 1.4.1
img() { mksquashfs $1 $1.sqfs -comp zstd -noappend -quiet -all-root -mkfs-time 1763049600 >/dev/null; tar --sort=name -cf $1.tar -C $1 .; }
img v1; img v2
sz() { stat -c %s "$1"; }; mb() { awk -v b=$1 'BEGIN{printf "%7.2f MB", b/1e6}'; }
echo "root fs: $(find v2 -type f | wc -l) files, $(mb $(du -sb v2 | cut -f1)) uncompressed"
echo "changed files: $(diff -rq v1 v2 | wc -l)  (added/removed: $(diff -rq v1 v2 | grep -c '^Only' || true))"
printf '%-52s %s\n' "full image, squashfs zstd" "$(mb $(sz v2.sqfs))"
diff -rq v1 v2 | awk '/^Files/{print $4} /^Only in v2/{sub(":","/",$3); print $3$4}' | sed 's#^v2/##' > changed.txt
tar -cf - -C v2 -T changed.txt | zstd -19 -q -o files.tar.zst
printf '%-52s %s\n' "file-level: changed files only, zstd -19" "$(mb $(sz files.tar.zst))"
bsdiff v1.tar v2.tar tar.bsdiff;   printf '%-52s %s\n' "bsdiff of uncompressed tar images" "$(mb $(sz tar.bsdiff))"
bsdiff v1.sqfs v2.sqfs sqfs.bsdiff; printf '%-52s %s\n' "bsdiff of compressed squashfs images" "$(mb $(sz sqfs.bsdiff))"
zstd -19 -q --long=27 --patch-from=v1.tar v2.tar -o tar.zpatch 2>/dev/null; printf '%-52s %s\n' "zstd --patch-from, uncompressed tar images" "$(mb $(sz tar.zpatch))"
zstd -q -d --long=27 --patch-from=v1.tar tar.zpatch -o v2.check.tar; cmp v2.tar v2.check.tar && echo "patch applied: v1.tar + patch == v2.tar (cmp OK)"
echo "-- only the application binary changed (1.4.0 -> 1.4.1 version string) --"
bsdiff v1/usr/bin/framegrab v2/usr/bin/framegrab fg.bsdiff
printf '%-52s %s bytes of %s\n' "bsdiff of framegrab" $(sz fg.bsdiff) $(sz v2/usr/bin/framegrab)
