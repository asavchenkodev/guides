#!/bin/bash
# Is the .deb from pkg_build.sh reproducible? Build the same tree twice, a few seconds apart.
W=/tmp/fg-repro; rm -rf $W; mkdir -p $W; cd $W
R=/tmp/fg-pkg/deb/framegrab_1.4.0-1_amd64
build() { rm -rf t; cp -r $R t; touch t/usr/bin/framegrab; dpkg-deb --root-owner-group -Zxz --build t $1 >/dev/null; }
build a.deb; sleep 2; build b.deb
echo "naive:               $(sha256sum a.deb | cut -c1-16)  $(sha256sum b.deb | cut -c1-16)"
export SOURCE_DATE_EPOCH=1763049600   # 2025-11-13T16:00:00Z, normally: git log -1 --format=%ct
buildr() { rm -rf t; cp -r $R t; touch t/usr/bin/framegrab; dpkg-deb --root-owner-group -Zxz --build t $1 >/dev/null; }
buildr c.deb; sleep 2; buildr d.deb
echo "SOURCE_DATE_EPOCH:   $(sha256sum c.deb | cut -c1-16)  $(sha256sum d.deb | cut -c1-16)"
dpkg-deb -c c.deb 2>/dev/null | sed -n 4p | awk '{print "  entry mtime:", $4, $5}'
