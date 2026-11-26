#!/bin/bash
# out/ch/<slug>.html -> book/ch/<slug>.html with generic + per-chapter hand fixes
cd /tmp/claude-0/work
for slug in "$@"; do
  cp out/ch/$slug.html book/ch/$slug.html
  python3 tools/fix_common.py book/ch/$slug.html >/dev/null
  if [ -f tools/fix_$slug.py ]; then python3 tools/fix_$slug.py book/ch/$slug.html; fi
done
