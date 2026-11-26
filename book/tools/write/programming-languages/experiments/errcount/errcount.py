import sys
from collections import Counter

errors = Counter()
with open(sys.argv[1]) as f:
    for line in f:
        ts, method, path, status, latency = line.split()
        if int(status) >= 500:
            errors[path] += 1

for path, n in sorted(errors.items(), key=lambda kv: (-kv[1], kv[0]))[:3]:
    print(path, n)
