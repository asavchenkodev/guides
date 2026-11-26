cd /tmp/claude-0/work
for k in "$@"; do timeout 900 python3 tools/pdf2html.py tools/cfg.json $k out 2>&1 | grep -v FontBBox | tail -1; python3 tools/page.py tools/cfg.json $k out >/dev/null; done
