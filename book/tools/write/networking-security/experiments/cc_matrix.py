#!/usr/bin/env python3
"""Congestion-control measurements for Section 3.6 on the emulated link (topo.sh + linkemu.c).
Link: 20 Mbit/s bottleneck, 20 ms one-way delay each way (RTT 40 ms, BDP 100 kB).
1) throughput of reno/cubic/bbr under random loss (buffer 1 BDP)
2) RTT under load (bufferbloat): buffer 5 BDP, ping during the transfer
3) cwnd traces (ss -tin every ~25 ms) -> cwnd_<cc>.csv
Run as root: python3 cc_matrix.py > cc_results.txt
"""
import json, os, re, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
def sh(c, **kw): return subprocess.run(c, shell=True, capture_output=True, text=True, **kw)
def topo(delay, rate, buf, lab, lba=0):
    sh(f'sh {HERE}/topo.sh down'); r = sh(f'sh {HERE}/topo.sh up {delay} {rate} {buf} {lab} {lba}')
    assert r.returncode == 0, r.stderr
    sh('ip netns exec srv iperf3 -s -D'); time.sleep(0.5)
def iperf(cc, t):
    r = sh(f'ip netns exec cli iperf3 -c 192.0.2.2 -t {t} -C {cc} -J')
    j = json.loads(r.stdout); e = j['end']
    return e['sum_received']['bits_per_second'] / 1e6, e['sum_sent'].get('retransmits', 0)

def sampler(stop, rows, t0):
    while not stop.is_set():
        out = sh("ip netns exec cli ss -tin dst 192.0.2.2:5201").stdout
        cw = [int(x) for x in re.findall(r'cwnd:(\d+)', out)]
        rt = [float(x) for x in re.findall(r' rtt:([\d.]+)/', out)]
        if cw: rows.append((time.time() - t0, max(cw), max(rt) if rt else 0))
        time.sleep(0.02)

print('# 1) throughput (Mbit/s, receiver) vs random loss on the data path; 20 Mbit/s, RTT 40 ms, buffer 100 kB')
print('loss    ' + ''.join(f'{cc:>16}' for cc in ('reno', 'cubic', 'bbr')) + '   Mathis(reno)')
for loss in (0, 0.001, 0.005, 0.01, 0.02, 0.05):
    topo(20, 20, 100000, loss)
    cells = []
    for cc in ('reno', 'cubic', 'bbr'):
        mbps, rtx = iperf(cc, 15); cells.append(f'{mbps:8.2f} ({rtx:5d})')
    math = (1448 * 8 / 0.040 * 1.22 / loss ** 0.5 / 1e6) if loss else float('nan')
    print(f'{loss*100:5.1f}%  ' + ''.join(f'{c:>16}' for c in cells) + f'   {math:6.2f}', flush=True)

print('\n# 2) RTT under load, no random loss, buffer 500 kB (5 BDP): ping every 100 ms during a 15 s transfer')
for buf in (100000, 500000):
    for cc in ('cubic', 'bbr'):
        topo(20, 20, buf, 0)
        p = subprocess.Popen('ip netns exec cli ping -i 0.1 -c 140 192.0.2.2', shell=True, stdout=subprocess.PIPE, text=True)
        time.sleep(0.5); mbps, rtx = iperf(cc, 15)
        out = p.communicate()[0]
        rtts = sorted(float(x) for x in re.findall(r'time=([\d.]+)', out)); n = len(rtts)
        print(f'buf {buf//1000:4d} kB {cc:6s}: {mbps:5.2f} Mbit/s, retrans {rtx:4d}, ping RTT median {rtts[n//2]:6.1f} ms, p95 {rtts[int(n*.95)]:6.1f} ms, max {rtts[-1]:6.1f} ms', flush=True)

print('\n# 3) cwnd traces, buffer 100 kB, loss 0 (reno, cubic) and 1% (cubic), 12 s')
for cc, loss in (('reno', 0), ('cubic', 0), ('bbr', 0), ('cubic', 0.01)):
    topo(20, 20, 100000, loss)
    rows, stop = [], threading.Event(); t0 = time.time()
    th = threading.Thread(target=sampler, args=(stop, rows, t0)); th.start()
    mbps, rtx = iperf(cc, 12); stop.set(); th.join()
    name = f'cwnd_{cc}_{int(loss*1000)}.csv'
    with open(os.path.join(HERE, name), 'w') as f:
        f.write('t_s,cwnd_pkts,srtt_ms\n'); f.writelines(f'{t:.3f},{c},{r:.1f}\n' for t, c, r in rows)
    cws = [c for _, c, _ in rows]
    print(f'{cc:6s} loss {loss*100:.0f}%: {mbps:.2f} Mbit/s, {len(rows)} samples, cwnd max {max(cws)}, median {sorted(cws)[len(cws)//2]} -> {name}', flush=True)
sh(f'sh {HERE}/topo.sh down')
