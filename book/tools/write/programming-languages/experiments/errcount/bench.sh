#!/bin/sh
# Time, peak memory, artifact size and line count of each implementation.
# Usage: sh build.sh && python3 gen_log.py > /tmp/access.log && sh bench.sh > bench_output.txt
B=${B:-/tmp/pl-build}; L=${L:-/tmp/access.log}; E=/tmp/empty.log; : > $E
echo "machine: $(nproc) vCPU, $(uname -r); log: $(wc -l < $L) lines, $(du -m $L | cut -f1) MB"
echo "lang  median_s(5 runs)  startup_ms(empty file)  maxRSS_MB  artifact  LOC"
run() {  # name, command, artifact, source
  t=$(hyperfine -N -w 1 -r 5 --export-json /tmp/h.json "$2 $L" >/dev/null 2>&1; python3 -c "import json;print('%.2f'%json.load(open('/tmp/h.json'))['results'][0]['median'])")
  s=$(hyperfine -N -w 2 -r 10 --export-json /tmp/h.json "$2 $E" >/dev/null 2>&1; python3 -c "import json;print('%.0f'%(1000*json.load(open('/tmp/h.json'))['results'][0]['median']))")
  m=$(/usr/bin/time -f %M $2 $L 2>&1 >/dev/null | tail -1)
  loc=$(grep -cvE '^\s*$' $4)
  echo "$1  $t  $s  $((m / 1024))  $3  $loc"
}
sz() { du -k "$1" | cut -f1; }
run C      "$B/errcount_c"   "$(sz $B/errcount_c)KB"   errcount.c
run C++    "$B/errcount_cpp" "$(sz $B/errcount_cpp)KB" errcount.cpp
run Rust   "$B/errcount_rs"  "$(sz $B/errcount_rs)KB"  errcount.rs
run Go     "$B/errcount_go"  "$(sz $B/errcount_go)KB"  errcount.go
run Java   "java -jar $B/errcount.jar" "$(sz $B/errcount.jar)KB+JVM" ErrCount.java
run TS/Node "node $B/errcount.js" "$(sz $B/errcount.js)KB+node" errcount.ts
run Python "python3 $B/errcount.py" "$(sz $B/errcount.py)KB+python" errcount.py
run Scheme "guile $B/errcount.scm" "$(sz $B/errcount.scm)KB+guile" errcount.scm
echo "versions: $(gcc --version|head -1); $(rustc --version); $(go version); java $(java -version 2>&1|grep -o '\"[0-9.]*\"'|head -1); node $(node --version); $(python3 --version); guile $(guile --version|head -1|grep -o '[0-9.]*$')"
