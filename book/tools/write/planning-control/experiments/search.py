#!/usr/bin/env python3
"""Dijkstra vs A* on a grid and RRT vs RRT* in the same car-park map. Writes search.json for figs.py and
prints the numbers quoted in Section 8. Run: python3 search.py"""
import heapq, json, math, random
from pathlib import Path

W, H = 30, 20
# obstacles as (x, y, w, h) in cells: parked rows and a kerb island (y grows downwards)
OBS = [(6, 0, 2, 13), (13, 7, 2, 13), (20, 0, 2, 11), (20, 14, 2, 6), (25, 9, 5, 2)]
START, GOAL = (2, 17), (27, 4)

def blocked(c):
    x, y = c
    return any(ox <= x < ox + ow and oy <= y < oy + oh for ox, oy, ow, oh in OBS)

def search(astar):
    nb = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1)] + [(dx, dy, math.sqrt(2)) for dx in (1, -1) for dy in (1, -1)]
    def h(c):
        if not astar: return 0.0
        dx, dy = abs(c[0] - GOAL[0]), abs(c[1] - GOAL[1])
        return max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)          # octile: admissible for 8-connected
    g = {START: 0.0}; par = {START: None}; pq = [(h(START), 0, START)]; closed = []; done = set(); cnt = 0
    while pq:
        f, _, c = heapq.heappop(pq)
        if c in done: continue
        done.add(c); closed.append(c)
        if c == GOAL: break
        for dx, dy, w in nb:
            n = (c[0] + dx, c[1] + dy)
            if not (0 <= n[0] < W and 0 <= n[1] < H) or blocked(n): continue
            if dx and dy and (blocked((c[0] + dx, c[1])) or blocked((c[0], c[1] + dy))): continue   # no corner cutting
            ng = g[c] + w
            if ng < g.get(n, 1e9):
                g[n] = ng; par[n] = c; cnt += 1; heapq.heappush(pq, (ng + h(n), cnt, n))
    path = []; c = GOAL
    while c: path.append(c); c = par[c]
    return closed, path[::-1], g[GOAL]

out = {'W': W, 'H': H, 'obs': OBS, 'start': START, 'goal': GOAL}
for name, a in [('dijkstra', False), ('astar', True)]:
    closed, path, cost = search(a)
    out[name] = {'closed': closed, 'path': path, 'cost': round(cost, 2)}
    print(f'{name:8s}: expanded {len(closed)} cells of {W*H - sum(w*h for _,_,w,h in OBS)} free, path cost {cost:.2f}')

# ------------------------------------------------------------------ RRT and RRT* in continuous space
def seg_free(p, q):
    n = max(2, int(math.dist(p, q) / 0.15))
    for i in range(n + 1):
        x = p[0] + (q[0] - p[0]) * i / n; y = p[1] + (q[1] - p[1]) * i / n
        if not (0 <= x <= W and 0 <= y <= H): return False
        if any(ox - 0.3 <= x <= ox + ow + 0.3 and oy - 0.3 <= y <= oy + oh + 0.3 for ox, oy, ow, oh in OBS): return False
    return True

def rrt(star, n_max, seed, snaps, step=1.5, goal_bias=0.05):
    rnd = random.Random(seed)
    s = (START[0] + .5, START[1] + .5); gl = (GOAL[0] + .5, GOAL[1] + .5)
    P = [s]; par = [-1]; cost = [0.0]; best = None; shots = {}; first = None
    while len(P) < n_max:
        q = gl if rnd.random() < goal_bias else (rnd.uniform(0, W), rnd.uniform(0, H))
        i = min(range(len(P)), key=lambda k: (P[k][0] - q[0]) ** 2 + (P[k][1] - q[1]) ** 2)
        d = math.dist(P[i], q)
        new = q if d <= step else (P[i][0] + (q[0] - P[i][0]) * step / d, P[i][1] + (q[1] - P[i][1]) * step / d)
        if not seg_free(P[i], new): continue
        pi, ci = i, cost[i] + math.dist(P[i], new)
        if star:
            r = min(4.0, 18.0 * math.sqrt(math.log(len(P) + 1) / (len(P) + 1)))
            near = [k for k in range(len(P)) if math.dist(P[k], new) <= r]
            for k in near:
                c = cost[k] + math.dist(P[k], new)
                if c < ci and seg_free(P[k], new): pi, ci = k, c
        P.append(new); par.append(pi); cost.append(ci); j = len(P) - 1
        if star:
            for k in near:
                c = ci + math.dist(new, P[k])
                if c < cost[k] - 1e-9 and seg_free(new, P[k]):
                    delta = cost[k] - c; par[k] = j
                    # propagate the cost decrease to the subtree
                    stack = [k]; cost[k] = c
                    while stack:
                        m = stack.pop()
                        for ch in range(len(P)):
                            if par[ch] == m and ch != m:
                                cost[ch] = cost[m] + math.dist(P[m], P[ch]); stack.append(ch)
        if math.dist(new, gl) < 1.0 and (best is None or cost[j] < cost[best]):
            best = j
            if first is None: first = (len(P), round(cost[j], 2))
        if star and best is not None:  # best goal node may have improved by rewiring
            pass
        if len(P) in snaps:
            path = []
            if best is not None:
                k = best
                while k != -1: path.append([round(P[k][0], 2), round(P[k][1], 2)]); k = par[k]
            shots[len(P)] = {'edges': [[round(P[k][0], 2), round(P[k][1], 2), round(P[par[k]][0], 2), round(P[par[k]][1], 2)]
                                       for k in range(1, len(P))],
                             'path': path[::-1], 'cost': round(cost[best], 2) if best is not None else None}
    return shots, first

SN = [60, 250, 1200]
for name, st in [('rrt', False), ('rrtstar', True)]:
    shots, first = rrt(st, max(SN), 7, set(SN))
    out[name] = {str(k): v for k, v in shots.items()}
    print(f'{name:8s}: first path at node {first[0] if first else None} (cost {first[1] if first else None}); '
          + '; '.join(f'n={k}: cost {v["cost"]}' for k, v in shots.items()))
# spread over seeds: first-solution and final costs
for name, st in [('rrt', False), ('rrtstar', True)]:
    res = []
    for seed in range(1, 9):
        sh, fi = rrt(st, 1200, seed, {1200})
        res.append((fi[0] if fi else None, sh[1200]['cost']))
    c = [r[1] for r in res if r[1]]
    print(f'{name:8s} 8 seeds: final cost at 1200 nodes min {min(c):.1f} mean {sum(c)/len(c):.1f} max {max(c):.1f}; first-solution nodes {[r[0] for r in res]}')
print(f'grid optimum (8-connected) {out["astar"]["cost"]}; straight-line {math.dist(START, GOAL):.1f}')
Path(__file__).with_name('search.json').write_text(json.dumps(out, separators=(',', ':')))
