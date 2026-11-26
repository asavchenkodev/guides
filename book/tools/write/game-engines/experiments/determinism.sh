#!/bin/sh
# Same source, three flag sets: strict, FMA contraction, fast-math. Binaries go to /tmp (project mount is noexec).
D=$(dirname "$0"); mkdir -p /tmp/ge-build
g++ -O2 -std=c++20 -ffp-contract=off "$D/determinism.cpp" -o /tmp/ge-build/det_strict
g++ -O2 -std=c++20 -march=x86-64-v3 -ffp-contract=fast "$D/determinism.cpp" -o /tmp/ge-build/det_fma
g++ -O3 -std=c++20 -march=x86-64-v3 -ffast-math "$D/determinism.cpp" -o /tmp/ge-build/det_fast
for b in strict fma fast; do echo "== $b"; /tmp/ge-build/det_$b; done
