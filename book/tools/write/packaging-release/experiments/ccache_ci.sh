#!/bin/bash
# What a compiler cache buys a CI job: 24 C++ translation units with heavy standard headers, built with 4 jobs.
# Cold cache, warm cache (a fresh checkout in another directory, like a new CI runner), one .cpp changed,
# the shared header changed, and a changed compiler flag.
W=/tmp/fg-ccache; rm -rf $W; mkdir -p $W/src; cd $W/src
cat > common.hpp <<'H'
#pragma once
#include <regex>
#include <map>
#include <string>
#include <vector>
#include <algorithm>
#include <iostream>
#include <sstream>
#include <functional>
#include <variant>
H
for i in $(seq -w 1 24); do cat > tu$i.cpp <<C
#include "common.hpp"
std::map<std::string,int> count$i(const std::string& s){ std::map<std::string,int> m; std::regex w("[a-z]+");
 for (auto it=std::sregex_iterator(s.begin(),s.end(),w); it!=std::sregex_iterator(); ++it) m[it->str()]++; return m; }
C
done
printf 'SRC=$(wildcard *.cpp)\nOBJ=$(SRC:.cpp=.o)\nall: $(OBJ)\n%%.o: %%.cpp common.hpp\n\t$(CXX) $(CXXFLAGS) -c $< -o $@\n' > Makefile
export CCACHE_DIR=$W/cache CCACHE_BASEDIR=$W CCACHE_NOHASHDIR=1 CCACHE_COMPILERCHECK=content
run() { local d=$1; shift; ccache -z >/dev/null; local t0=$(date +%s.%N); make -s -C $d -j4 CXX="ccache g++" CXXFLAGS="${*:--O2}" >/dev/null; local t1=$(date +%s.%N)
  printf '%-34s %6.2f s   hits %3s  misses %3s\n' "$LABEL" $(echo "$t1-$t0" | bc) $(ccache --print-stats | awk -F'\t' '$1=="direct_cache_hit"{d=$2} $1=="preprocessed_cache_hit"{p=$2} $1=="cache_miss"{m=$2} END{print d+p, m}'); }
LABEL="no cache (ccache disabled)"; CCACHE_DISABLE=1 run $W/src
rm -f $W/src/*.o; LABEL="cold cache"; run $W/src
rm -rf $W/runner2; cp -r $W/src $W/runner2; rm -f $W/runner2/*.o
LABEL="warm cache, fresh checkout elsewhere"; run $W/runner2
echo '// only a comment' >> $W/runner2/tu07.cpp; rm -f $W/runner2/*.o
LABEL="warm, comment added to one .cpp"; run $W/runner2
echo 'int extra07() { return 7; }' >> $W/runner2/tu07.cpp; rm -f $W/runner2/*.o
LABEL="warm, code changed in one .cpp"; run $W/runner2
echo '#include <set>' >> $W/runner2/common.hpp; rm -f $W/runner2/*.o
LABEL="warm, shared header edited"; run $W/runner2
rm -f $W/runner2/*.o
LABEL="warm, flag changed (-O1)"; run $W/runner2 -O1
du -sh $W/cache | awk '{print "cache size:", $1}'
