#!/bin/bash
# A signed apt repository on the local disk: what is signed, and how one signature protects every package.
# Uses a throw-away GnuPG home; nothing touches the system keyring. Run after pkg_build.sh.
set -e
W=/tmp/fg-repo; rm -rf $W; mkdir -p $W/repo/pool $W/gnupg; chmod 700 $W/gnupg; cd $W
export GNUPGHOME=$W/gnupg
cp /tmp/fg-pkg/deb/framegrab_1.4.0-1_amd64.deb repo/pool/
gpg --batch --quiet --passphrase '' --quick-gen-key 'Example Repo Signing <repo@example.org>' ed25519 sign 1y 2>/dev/null
gpg --export > repo/example.gpg
cd repo; mkdir -p dists/stable/main/binary-amd64
apt-ftparchive packages pool > dists/stable/main/binary-amd64/Packages
gzip -kn9 dists/stable/main/binary-amd64/Packages
apt-ftparchive -o APT::FTPArchive::Release::Suite=stable -o APT::FTPArchive::Release::Codename=stable \
  -o APT::FTPArchive::Release::Architectures=amd64 -o APT::FTPArchive::Release::Components=main release dists/stable > dists/stable/Release
gpg --batch --yes --clearsign -o dists/stable/InRelease dists/stable/Release
echo "== link 1: InRelease is signed (gpg --verify) =="; gpg --verify dists/stable/InRelease 2>&1 | grep -E 'Good signature|using' | sed 's/^gpg: //'
echo "== link 2: InRelease lists the hash of Packages =="; grep -A3 '^SHA256:' dists/stable/Release | grep 'binary-amd64/Packages$' | awk '{print "  "$1" "$2" "$3}' | cut -c1-90
echo "  actual: $(sha256sum dists/stable/main/binary-amd64/Packages | cut -c1-64)"
echo "== link 3: Packages lists the hash of each .deb =="; grep -E '^(Package|Version|Filename|SHA256):' dists/stable/main/binary-amd64/Packages
echo "  actual: $(sha256sum pool/framegrab_1.4.0-1_amd64.deb | cut -c1-64)"
cd $W
echo "== apt with signed-by, against this repository =="
mkdir -p apt/lists/partial apt/cache/archives/partial apt/etc/sources.list.d apt/etc/preferences.d
echo "deb [signed-by=$W/repo/example.gpg] file:$W/repo stable main" > apt/etc/sources.list
A="-o Dir::Etc=$W/apt/etc -o Dir::State::Lists=$W/apt/lists -o Dir::Cache=$W/apt/cache -o Dir::State::status=/var/lib/dpkg/status"
apt-get $A update 2>&1 | grep -E 'Get|Hit|Err|W:|E:' | sed "s#$W#…#" | cut -c1-110
apt-cache $A policy framegrab | sed -n '1,3p'
apt-get $A install --download-only -y framegrab 2>&1 | grep -E '^Get|^E:' | sed "s#$W#…#" | cut -c1-100
echo "== tamper with the .deb in the pool (one byte), clear the cache, fetch again =="
rm -f apt/cache/archives/*.deb; printf 'X' | dd of=repo/pool/framegrab_1.4.0-1_amd64.deb bs=1 seek=2000 conv=notrunc 2>/dev/null
apt-get $A install --download-only -y framegrab 2>&1 | grep -E 'Hash Sum|mismatch|^E:|Hashes of' | sed "s#$W#…#" | head -3 | cut -c1-120
echo "== tamper with Release instead (unsigned change) =="
sed -i 's/^Codename: stable/Codename: stabl3/' repo/dists/stable/InRelease
apt-get $A update 2>&1 | grep -E 'NO_PUBKEY|BADSIG|not signed|invalid|E:|W:|Err' | sed "s#$W#…#" | head -3 | cut -c1-140
