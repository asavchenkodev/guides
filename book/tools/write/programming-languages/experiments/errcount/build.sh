#!/bin/sh
# Build every implementation into $B (default /tmp/pl-build). Run from this directory.
set -e
B=${B:-/tmp/pl-build}; mkdir -p $B
gcc -O2 -o $B/errcount_c errcount.c
g++ -O2 -std=c++23 -o $B/errcount_cpp errcount.cpp
rustc -O -o $B/errcount_rs errcount.rs
go build -o $B/errcount_go errcount.go
javac -d $B ErrCount.java 2>&1 | grep -v JAVA_TOOL || true
(cd $B && printf 'Main-Class: ErrCount\n' > m.txt && jar cfm errcount.jar m.txt ErrCount*.class 2>&1 | grep -v JAVA_TOOL || true)
cp errcount.py errcount.scm $B/
[ -d $B/node_modules/@types/node ] || (cd $B && npm init -y >/dev/null && npm i -D @types/node@22 >/dev/null)
tsc --target es2022 --module nodenext --strict --types node --typeRoots $B/node_modules/@types --outDir $B errcount.ts
