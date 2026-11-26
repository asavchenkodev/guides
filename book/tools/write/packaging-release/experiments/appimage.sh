#!/bin/bash
# Look inside an AppImage without running it, then assemble framegrab as one.
# Input: the official appimagetool AppImage (GitHub release "continuous") in $DL. It is only read, never executed:
# an AppImage = ELF runtime + squashfs image appended at the end of the ELF.
HERE=$(cd "$(dirname "$0")" && pwd); DL=${DL:-/tmp/claude-0/dl}; W=/tmp/fg-link; cd $W
T=$DL/appimagetool-x86_64.AppImage
echo "== file =="; file -b $T | cut -c1-100
# end of ELF = section header table offset + count * entry size
read SHOFF SHNUM SHENT < <(python3 -c "
import struct,sys; h=open('$T','rb').read(64); print(*struct.unpack_from('<Q',h,0x28), struct.unpack_from('<H',h,0x3C)[0], struct.unpack_from('<H',h,0x3A)[0])")
OFF=$((SHOFF + SHNUM*SHENT)); echo "runtime ELF ends at offset $OFF of $(stat -c %s $T) bytes"
echo "== magic at that offset =="; dd if=$T bs=1 skip=$OFF count=4 2>/dev/null | od -An -c
echo "== ELF sections the AppImage spec adds =="; readelf -S -W $T | grep -oE '\.(upd_info|sha256_sig|sig_key|digest_md5)' | sort -u | tr '\n' ' '; echo
echo "== top of the embedded file system =="; unsquashfs -o $OFF -l $T 2>/dev/null | sed 's#squashfs-root/\{0,1\}##' | awk -F/ 'NF<=2 && $0!=""' | head -12
echo "== assemble framegrab.AppImage: same runtime + our AppDir as squashfs =="
cp "$HERE/src/framegrab.desktop" "$HERE/src/framegrab.png" AppDir/
printf '#!/bin/sh\nHERE="$(dirname "$(readlink -f "$0")")"\nexec "$HERE/usr/bin/framegrab" "$@"\n' > AppDir/AppRun; chmod +x AppDir/AppRun
head -c $OFF $T > runtime
mksquashfs AppDir app.squashfs -root-owned -noappend -comp zstd -quiet >/dev/null
cat runtime app.squashfs > framegrab-x86_64.AppImage; chmod +x framegrab-x86_64.AppImage
printf 'runtime %d + squashfs %d = AppImage %d bytes\n' $(stat -c %s runtime) $(stat -c %s app.squashfs) $(stat -c %s framegrab-x86_64.AppImage)
unsquashfs -o $OFF -l framegrab-x86_64.AppImage | sed 's#squashfs-root##' | grep -v '^$'
echo "== the payload alone runs once mounted/extracted (here: extracted with unsquashfs) =="
rm -rf ex; unsquashfs -q -d ex -o $OFF framegrab-x86_64.AppImage >/dev/null && ex/AppRun --version
