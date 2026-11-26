#!/bin/bash
# Build framegrab 1.4.0 as a .deb (by hand with dpkg-deb) and as an .rpm (rpmbuild), then inspect both.
# Run: bash pkg_build.sh  (writes into $W, default /tmp/fg-pkg)
set -e
HERE=$(cd "$(dirname "$0")" && pwd); W=${W:-/tmp/fg-pkg}; rm -rf "$W"; mkdir -p "$W"; cd "$W"
gcc -O2 -g -DFG_VERSION='"1.4.0"' -o framegrab "$HERE/src/framegrab.c" -lz
# ---- deb ----
R=deb/framegrab_1.4.0-1_amd64; mkdir -p $R/DEBIAN $R/usr/bin $R/usr/share/applications $R/usr/share/doc/framegrab
install -m755 framegrab $R/usr/bin/; strip --strip-unneeded $R/usr/bin/framegrab
install -m644 "$HERE/src/framegrab.desktop" $R/usr/share/applications/
echo "framegrab: example program" > $R/usr/share/doc/framegrab/copyright
mkdir -p debian; printf 'Source: framegrab\n\nPackage: framegrab\nArchitecture: amd64\n' > debian/control
echo "== dpkg-shlibdeps (computes Depends from the ELF's NEEDED entries) =="
dpkg-shlibdeps -O $R/usr/bin/framegrab 2>/dev/null
DEP=$(dpkg-shlibdeps -O $R/usr/bin/framegrab 2>/dev/null | sed 's/^shlibs:Depends=//')
cat > $R/DEBIAN/control <<C
Package: framegrab
Version: 1.4.0-1
Architecture: amd64
Maintainer: Example <dev@example.org>
Depends: $DEP
Section: graphics
Priority: optional
Description: grab and compress camera frames
 Example package for the packaging chapter.
C
cat > $R/DEBIAN/postinst <<'P'
#!/bin/sh
set -e
if [ "$1" = configure ] && command -v update-desktop-database >/dev/null; then update-desktop-database -q || true; fi
P
chmod 755 $R/DEBIAN/postinst
dpkg-deb --root-owner-group -Zxz --build $R >/dev/null
echo "== ar t (outer container) =="; ar t $R.deb
echo "== dpkg-deb -I =="; dpkg-deb -I $R.deb | sed -n '1,20p'
echo "== dpkg-deb -c =="; dpkg-deb -c $R.deb
ls -l $R.deb | awk '{print "deb size", $5}'
# ---- rpm ----
mkdir -p rpm/{SPECS,SOURCES,BUILD,RPMS,SRPMS}; cp framegrab "$HERE/src/framegrab.desktop" rpm/SOURCES/
cat > rpm/SPECS/framegrab.spec <<'S'
Name:           framegrab
Version:        1.4.0
Release:        1%{?dist}
Summary:        grab and compress camera frames
License:        MIT
Source0:        framegrab
Source1:        framegrab.desktop
%description
Example package for the packaging chapter.
%install
install -Dm755 %{SOURCE0} %{buildroot}%{_bindir}/framegrab
install -Dm644 %{SOURCE1} %{buildroot}%{_datadir}/applications/framegrab.desktop
%post
/usr/bin/update-desktop-database -q &>/dev/null || :
%files
%{_bindir}/framegrab
%{_datadir}/applications/framegrab.desktop
S
rpmbuild -bb --define "_topdir $W/rpm" --define '__os_install_post %{nil}' --define 'debug_package %{nil}' rpm/SPECS/framegrab.spec >/dev/null 2>&1
RPM=$(ls rpm/RPMS/*/*.rpm); echo "== rpm -qpi =="; rpm -qpi $RPM 2>/dev/null | sed -n '1,8p'
echo "== rpm -qp --requires (auto-generated from the ELF) =="; rpm -qp --requires $RPM 2>/dev/null
echo "== rpm -qp --provides =="; rpm -qp --provides $RPM 2>/dev/null
echo "== rpm -qp --scripts =="; rpm -qp --scripts $RPM 2>/dev/null
ls -l $RPM | awk '{print "rpm size", $5}'
echo "== file =="; file $R.deb $RPM | sed "s#$W/##"
