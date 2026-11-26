#!/bin/bash
# How four ecosystems order the "same" version strings. dpkg, rpm and PEP 440 via their real implementations;
# SemVer 2.0.0 precedence via a 20-line implementation of section 11 of the spec (semver.py next to this script).
cmp_dpkg() { if dpkg --compare-versions "$1" lt "$2"; then echo "<"; elif dpkg --compare-versions "$1" eq "$2"; then echo "="; else echo ">"; fi; }
cmp_rpm()  { r=$(rpm --eval "%{lua: print(rpm.vercmp('$1','$2'))}"); case $r in -1) echo "<";; 0) echo "=";; 1) echo ">";; esac; }
cmp_pep()  { python3 -c "from packaging.version import Version as V,InvalidVersion
try:
  a,b=V('$1'),V('$2'); print('<' if a<b else '=' if a==b else '>')
except InvalidVersion: print('invalid')"; }
cmp_sem()  { python3 "$(dirname "$0")/semver.py" "$1" "$2"; }
printf '%-26s %-6s %-6s %-8s %-8s\n' "a vs b" dpkg rpm PEP440 SemVer
while read a b; do
  printf '%-26s %-6s %-6s %-8s %-8s\n' "$a vs $b" "$(cmp_dpkg $a $b)" "$(cmp_rpm $a $b)" "$(cmp_pep $a $b)" "$(cmp_sem $a $b)"
done <<'L'
1.0.0-rc.1 1.0.0
1.0~rc1 1.0
1.0rc1 1.0
1.10.0 1.9.0
1.0.0-alpha.10 1.0.0-alpha.2
1.0.0+build.5 1.0.0
2:1.0 3.0
1.0-1 1.0-1ubuntu1
L
