"""Figures for ch/networking-security.html (Computer networking and applied security)."""
import csv
from pathlib import Path
from svglib import Svg, C, KIND
HERE = Path(__file__).resolve().parent
EXP = HERE / 'experiments'
FIGS = {}
def fig(name):
    def deco(fn): FIGS[name] = fn(); return fn
    return deco

def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab); s.raw(f'<g id="{gid}"></g>'); return s.render()

def htext(s, x, y, t, size=6, fill=None, anchor='middle', weight=400):
    """Text with a white halo, for labels that sit on lines or traces."""
    from html import escape
    w = len(t) * size * 0.52 + 3
    x0 = x - w / 2 if anchor == 'middle' else x - 1.5 if anchor == 'start' else x - w + 1.5
    s.raw(f'<rect x="{x0:.1f}" y="{y - size * 0.86:.1f}" width="{w:.1f}" height="{size * 1.16:.1f}" fill="#ffffff" fill-opacity="0.92"/>')
    s.raw(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill or C['ink']}" '
          f'font-family="Inter, system-ui, sans-serif" paint-order="stroke" stroke="#ffffff" stroke-width="2.6" stroke-linejoin="round">{escape(t)}</text>')

def seg(s, x, y, w, h, label, fill, stroke, size=6.2, fc=None):
    s.rect(x, y, w, h, fill=fill, stroke=stroke, rx=2)
    if label: s.text(x + w / 2, y + h / 2 + size * 0.36, label, size=size, fill=fc or C['ink'])

# ---------------------------------------------------------------- 1.1 encapsulation
@fig('stack')
def _():
    s = Svg(600, 236, 'fns11', 'Encapsulation of one HTTPS request: each layer adds its header, who reads each header, and which security protocol works at that layer')
    rows = [('Application', 'HTTP/2, gRPC, DNS', 'client and server code', 'JWS / signed payloads'),
            ('TLS record', 'TLS 1.3', 'the two endpoints only', 'TLS (this is the lock)'),
            ('Transport · L4', 'TCP, UDP, QUIC', 'endpoints; NAT, firewalls and', 'L4 load balancers read ports'),
            ('Network · L3', 'IP, ICMP', 'every router on the path', 'IPsec, WireGuard'),
            ('Link · L2', 'Ethernet, Wi-Fi', 'one hop: NIC, switch, AP', 'MACsec, WPA3')]
    s.text(60, 14, 'layer', size=6.4, weight=600, fill=C['muted'])
    s.text(270, 14, 'bytes on the wire (headers to scale only roughly)', size=6.4, weight=600, fill=C['muted'])
    s.text(507, 14, 'who reads this header · secured by', size=6.4, weight=600, fill=C['muted'])
    X = dict(eth=112, ip=138, tcp=164, tls=196, pay=220, tag=388, fcs=412, end=434)
    for i, (name, protos, who, sec) in enumerate(rows):
        y = 26 + i * 42
        s.text(10, y + 11, name, size=6.8, weight=600, anchor='start')
        s.text(10, y + 21, protos, size=6.0, anchor='start', fill=C['muted'])
        h = 22
        if i <= 4: seg(s, X['pay'], y, X['tag'] - X['pay'], h, 'GET /photos/42 (HEADERS + DATA frames)' if i == 0 else 'encrypted HTTP/2 frames' if i < 4 else 'encrypted payload', C['teal_bg'] if i else '#ffffff', C['teal'], 6.0)
        if i >= 1:
            seg(s, X['tls'], y, X['pay'] - X['tls'], h, 'TLS 5', C['violet_bg'], C['violet'], 5.8)
            seg(s, X['tag'], y, X['fcs'] - X['tag'], h, 'tag 16', C['violet_bg'], C['violet'], 5.8)
        if i >= 2: seg(s, X['tcp'], y, X['tls'] - X['tcp'], h, 'TCP 20+', C['amber_bg'], C['amber'], 5.8)
        if i >= 3: seg(s, X['ip'], y, X['tcp'] - X['ip'], h, 'IP 20', C['green_bg'], C['green'], 5.8)
        if i >= 4:
            seg(s, X['eth'], y, X['ip'] - X['eth'], h, 'Eth 14', C['grey_bg'], C['muted'], 5.8)
            seg(s, X['fcs'], y, X['end'] - X['fcs'], h, 'FCS 4', C['grey_bg'], C['muted'], 5.8)
        if i < 4:
            s.line(X['pay'] - 1, y + h + 2, X['pay'] - 1, y + 40, C['line'], 0.6, dash='2 2')
        s.text(446, y + 9, who, size=6.1, anchor='start')
        s.text(446, y + 19, sec, size=6.1, anchor='start', fill=C['violet'] if i != 2 else C['ink'])
    s.text(300, 232, 'A full-size TCP segment on Ethernet: 1500-byte IP MTU − 20 IP − 20 TCP − 12 timestamps = 1448 bytes of payload, ~95 % efficiency', size=6.1, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 2.1 first request stepper
@fig('firstpacket')
def _():
    s = Svg(600, 250, 'fns21', 'The first request of a freshly connected laptop: DHCP, ARP, DNS, TCP through NAT, routing', svg_id='ns-first')
    s.raw('<style>#ns-first [data-step]:not(.on){opacity:0}</style>')
    s.box(10, 40, 100, 50, 'Laptop', ['MAC a4:5e:..:23'], kind='run', size=6)
    s.box(135, 46, 58, 38, 'Wi-Fi AP', ['switch'], kind='idle', size=6)
    s.box(218, 34, 112, 62, 'Home router', ['DHCP server, NAT', 'LAN 192.168.1.1', 'WAN 203.0.113.7'], kind='work', size=5.9)
    s.box(355, 40, 90, 50, 'ISP + Internet', ['routers: longest', 'prefix match'], kind='idle', size=5.9)
    s.box(472, 8, 118, 44, 'DNS resolver', ['recursive, caches'], kind='wait', size=6)
    s.box(472, 80, 118, 44, 'api.example.com', ['198.51.100.10:443'], kind='ok', size=6)
    for x1, x2 in ((110, 135), (193, 218), (330, 355)):
        s.line(x1, 65, x2, 65, C['line'], 1.4)
    s.line(445, 55, 472, 32, C['line'], 1.4); s.line(445, 75, 472, 100, C['line'], 1.4)
    T = lambda x, y, t, **k: s.text(x, y, t, size=6.1, **k)
    s.g(step='1')
    s.line(60, 92, 60, 112, C['teal'], 1.2); s.line(60, 112, 274, 112, C['teal'], 1.2); s.line(274, 112, 274, 98, C['teal'], 1.2, arrow='t')
    T(167, 122, 'DHCP Discover → broadcast to ff:ff:ff:ff:ff:ff (no IP yet)', fill=C['teal'])
    s.line(274, 132, 274, 140, C['amber'], 1.2); s.line(274, 140, 60, 140, C['amber'], 1.2); s.line(60, 140, 60, 132, C['amber'], 1.2, arrow='a')
    T(167, 152, 'Offer / Ack: 192.168.1.23/24, gateway .1, DNS .1, lease 24 h', fill=C['amber_d'])
    s.end()
    s.g(step='2 3 4 5'); s.rect(10, 196, 140, 44, fill='#ffffff', stroke=C['line'])
    s.lines(16, 207, ['IP 192.168.1.23/24', 'gateway 192.168.1.1 = 3c:..:01', 'DNS 192.168.1.1 (forwards)'], size=5.9, anchor='start'); s.end()
    s.g(step='2')
    s.line(110, 112, 274, 112, C['teal'], 1.2, arrow='t'); T(190, 107, 'ARP: who has 192.168.1.1? (broadcast)', fill=C['teal'])
    s.line(274, 128, 110, 128, C['amber'], 1.2, arrow='a'); T(190, 138, 'ARP reply: 192.168.1.1 is at 3c:..:01 (cached ~minutes)', fill=C['amber_d'])
    s.end()
    s.g(step='3')
    s.path('M110 112 L452 112 L452 26 L472 26', C['teal'], 1.2, arrow='t')
    T(255, 107, 'UDP 53: A? api.example.com', fill=C['teal'])
    s.path('M472 44 L460 44 L460 150 L60 150 L60 94', C['amber'], 1.2, arrow='a')
    T(300, 160, 'answer: A 198.51.100.10, TTL 300 s (cached by resolver and laptop)', fill=C['amber_d'])
    s.end()
    s.g(step='4 5')
    s.rect(218, 170, 216, 46, fill='#ffffff', stroke=C['amber'])
    s.text(326, 181, 'NAT table (connection tracking)', size=6.2, weight=600)
    s.text(326, 194, 'inside 192.168.1.23:51514  ↔  outside 203.0.113.7:40001', size=5.9, mono=True)
    s.text(326, 206, 'peer 198.51.100.10:443 · TCP · ESTABLISHED', size=5.9, mono=True, fill=C['muted'])
    s.end()
    s.g(step='4')
    s.path('M110 112 L456 112 L456 102 L472 102', C['teal'], 1.2, arrow='t')
    T(180, 107, 'SYN 192.168.1.23:51514 → :443', fill=C['teal'])
    T(400, 122, 'src rewritten: 203.0.113.7:40001', fill=C['teal'])
    T(450, 160, 'TTL 64 → 63 → 62 … at each router', fill=C['muted'])
    s.end()
    s.g(step='5')
    s.path('M560 126 L560 140 L274 140 L274 140 L60 140 L60 94', C['amber'], 1.2, arrow='a')
    T(420, 150, 'SYN-ACK to 203.0.113.7:40001', fill=C['amber_d'])
    T(170, 150, 'NAT looks up the entry, rewrites dst back', fill=C['amber_d'])
    s.end()
    return s.render()

# ---------------------------------------------------------------- 2.2 DNS resolution
@fig('dns')
def _():
    s = Svg(600, 170, 'fns22', 'DNS resolution: stub resolver, recursive resolver, root, TLD and authoritative servers, with caching')
    s.box(10, 60, 92, 44, 'Stub resolver', ['in the laptop OS', 'cache'], kind='run', size=6)
    s.box(170, 60, 110, 44, 'Recursive resolver', ['ISP, 1.1.1.1, 8.8.8.8', 'big shared cache'], kind='wait', size=6)
    s.box(400, 6, 190, 36, 'Root servers (13 names, ~2000 sites)', ['"ask .com at a.gtld-servers.net"'], kind='idle', size=5.9)
    s.box(400, 64, 190, 36, '.com TLD servers', ['"ask example.com at ns1.example.net"'], kind='idle', size=5.9)
    s.box(400, 122, 190, 40, 'Authoritative for example.com', ['api.example.com A 198.51.100.10', 'TTL 300'], kind='ok', size=5.9)
    s.line(102, 76, 170, 76, C['teal'], 1.2, arrow='t'); s.text(136, 71, '1 query', size=6)
    s.line(170, 90, 102, 90, C['amber'], 1.2, arrow='a'); s.text(136, 100, '8 answer', size=6)
    for i, (y, lab) in enumerate(((24, '2 · 3'), (82, '4 · 5'), (140, '6 · 7'))):
        s.line(280, 74 + i * 6, 400, y, C['teal'], 1.0, arrow='t')
        s.text(340, (74 + i * 6 + y) / 2 - 4, lab, size=6, fill=C['muted'])
    s.text(225, 125, 'root and TLD answers are cached', size=6, fill=C['muted'])
    s.text(225, 134, 'for days: usually only 6 · 7 happens', size=6, fill=C['muted'])
    s.text(56, 125, 'UDP 53, ~50–100 B;', size=6, fill=C['muted'])
    s.text(56, 134, 'TCP if > 1232 B (EDNS)', size=6, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 3.2 sliding window
@fig('window')
def _():
    s = Svg(600, 150, 'fns32', 'The TCP send window: acknowledged bytes, bytes in flight, bytes that may be sent, and bytes that must wait')
    y, h = 46, 30
    parts = [(20, 150, 'acknowledged', '(can be freed)', C['grey_bg'], C['muted']),
             (170, 190, 'sent, not yet acknowledged', '"in flight": kept for retransmission', C['amber_bg'], C['amber']),
             (360, 110, 'may send now', 'usable window', C['teal_bg'], C['teal']),
             (470, 110, 'must wait', 'beyond the window', '#ffffff', C['line'])]
    for x, w, a, b, f, st in parts:
        s.rect(x, y, w, h, fill=f, stroke=st, rx=2)
        s.text(x + w / 2, y + 13, a, size=6.4, weight=600); s.text(x + w / 2, y + 23, b, size=5.9, fill=C['muted'])
    s.text(170, y - 6, 'SND.UNA', size=6, mono=True, fill=C['amber_d']); s.text(360, y - 6, 'SND.NXT', size=6, mono=True, fill=C['teal'])
    s.line(170, y + h + 8, 470, y + h + 8, C['ink'], 1.0, arrow='k', start_arrow=True)
    s.text(320, y + h + 19, 'send window = min(cwnd, rwnd)', size=6.6, weight=600)
    s.text(320, y + h + 30, 'rwnd: receiver free buffer (flow control)  ·  cwnd: sender estimate of what the network carries (congestion control)', size=6, fill=C['muted'])
    s.text(300, 16, 'byte stream →  each ACK moves the left edge right; each send moves SND.NXT right', size=6.2, fill=C['muted'])
    s.text(300, 140, 'To keep a link busy the window must hold one bandwidth-delay product: 20 Mbit/s × 40 ms = 100 kB ≈ 69 full segments', size=6.1, fill=C['ink'])
    return s.render()

# ---------------------------------------------------------------- 3.5 real cwnd traces
def cwnd_plot(fname, title, note, fid):
    rows = list(csv.DictReader(open(EXP / fname)))
    s = Svg(600, 200, fid, f'Measured congestion window over 12 s: {title}')
    x0, x1, y0, y1, tmax, cmax = 50, 585, 170, 22, 12.0, 300
    X = lambda t: x0 + (x1 - x0) * min(t, tmax) / tmax
    Y = lambda c: y0 - (y0 - y1) * min(c, cmax) / cmax
    s.line(x0, y0, x1, y0, C['muted'], 0.8); s.line(x0, y0, x0, y1, C['muted'], 0.8)
    for t in range(0, 13, 2):
        s.line(X(t), y0, X(t), y0 + 3, C['muted'], 0.6); s.text(X(t), y0 + 11, f'{t}', size=6)
    for c in (0, 69, 138, 200, 300):
        s.text(x0 - 4, Y(c) + 2, str(c), size=6, anchor='end')
    s.text(x1, y0 + 22, 'time (s)', size=6, anchor='end', fill=C['muted'])
    s.text(18, 96, 'cwnd', size=6.2, fill=C['muted']); s.text(20, 104, '(segm.)', size=5.8, fill=C['muted'])
    pts = ' '.join(f'{X(float(r["t_s"])):.1f},{Y(int(r["cwnd_pkts"])):.1f}' for r in rows)
    s.raw(f'<polyline points="{pts}" fill="none" stroke="{C["teal"]}" stroke-width="1.2"/>')
    s.line(x0, Y(69), x1, Y(69), C['green'], 0.8, dash='4 3'); htext(s, x1 - 4, Y(69) + 9, 'BDP 69 segments (pipe full)', size=5.9, anchor='end', fill=C['green_d'])
    s.line(x0, Y(138), x1, Y(138), C['red'], 0.8, dash='4 3'); htext(s, x1 - 4, Y(138) - 4, 'BDP + 100 kB buffer = 138: above this the queue overflows', size=5.9, anchor='end', fill=C['red'])
    s.text(x0 + 6, 14, title, size=6.8, weight=600, anchor='start')
    s.text(x0 + 6, 194, note, size=6, anchor='start', fill=C['muted'])
    return s.render()

for nm, f, title, note in (
        ('cw-reno', 'cwnd_reno_0.csv', 'Reno, no random loss', 'Slow start overshoots, then the sawtooth: +1 segment per RTT, halve when the buffer overflows.'),
        ('cw-cubic', 'cwnd_cubic_0.csv', 'CUBIC, no random loss', 'Cubic growth: fast far from the last maximum, flat near it; cut by 30 % on loss instead of 50 %.'),
        ('cw-bbr', 'cwnd_bbr_0.csv', 'BBR v1, no random loss', 'cwnd ≈ 2 × estimated BDP; rate is set by pacing, the dips every ~10 s are ProbeRTT.'),
        ('cw-cubic1', 'cwnd_cubic_10.csv', 'CUBIC, 1 % random loss', 'Random losses cut the window long before the pipe is full: the link stays mostly idle.')):
    if (EXP / f).exists():
        FIGS[nm] = cwnd_plot(f, title, note, 'f' + nm.replace('-', ''))

# ---------------------------------------------------------------- 4.1 handshake latency
def seq_lanes(s, x, title, sub):
    s.text(x + 70, 14, title, size=6.8, weight=600); s.text(x + 70, 23, sub, size=6, fill=C['muted'])
    s.text(x + 10, 36, 'client', size=6.2, fill=C['muted']); s.text(x + 130, 36, 'server', size=6.2, fill=C['muted'])
    s.line(x + 10, 40, x + 10, 222, C['line'], 1.0); s.line(x + 130, 40, x + 130, 222, C['line'], 1.0)

def msg(s, x, y, right, label, col, dy=14, size=5.9, after=None):
    a, b = (x + 10, x + 130) if right else (x + 130, x + 10)
    s.line(a, y, b, y + dy, C[col], 1.1, arrow='t' if col == 'teal' else 'a' if col == 'amber' else 'g')
    htext(s, (a + b) / 2, y + dy / 2 + 2, label, size=size, fill=C[col + '_d'] if col in ('amber', 'green') else C['teal'])

@fig('quic-hs')
def _():
    s = Svg(600, 236, 'fns41', 'Round trips before the first response byte: TCP plus TLS 1.3, QUIC, and QUIC 0-RTT resumption')
    Y = lambda rtt: 44 + rtt * 40
    def rttaxis(x):
        for r in range(5):
            s.line(x - 6, Y(r), x + 146, Y(r), C['grey_bg'], 0.6, dash='2 3')
    for x in (10, 210, 410): rttaxis(x)
    for r in range(5): s.text(4, Y(r) + 2, f'{r}', size=5.8, anchor='start', fill=C['muted'])
    # TCP + TLS
    x = 20; seq_lanes(s, x, 'TCP + TLS 1.3', 'request leaves after 2 RTT')
    msg(s, x, Y(0), True, 'SYN', 'teal', 18); msg(s, x, Y(0.5), False, 'SYN-ACK', 'amber', 18)
    msg(s, x, Y(1), True, 'ACK + ClientHello', 'teal', 18); msg(s, x, Y(1.5), False, 'ServerHello … Finished', 'amber', 18)
    msg(s, x, Y(2), True, 'Finished + GET', 'green', 18); msg(s, x, Y(2.5), False, 'response', 'amber', 18)
    s.text(x + 70, 228, 'first byte after 3 RTT', size=6.2, weight=600)
    # QUIC
    x = 220; seq_lanes(s, x, 'QUIC (HTTP/3)', 'transport + TLS in one handshake')
    msg(s, x, Y(0), True, 'Initial: ClientHello', 'teal', 18); msg(s, x, Y(0.5), False, 'Initial + Handshake', 'amber', 18)
    msg(s, x, Y(1), True, 'Finished + GET', 'green', 18); msg(s, x, Y(1.5), False, 'response', 'amber', 18)
    s.text(x + 70, 228, 'first byte after 2 RTT', size=6.2, weight=600)
    # 0-RTT
    x = 420; seq_lanes(s, x, 'QUIC / TLS 0-RTT', 'resumption with a ticket')
    msg(s, x, Y(0), True, 'ClientHello + early GET', 'green', 18); msg(s, x, Y(0.5), False, 'ServerHello … + response', 'amber', 18)
    s.text(x + 70, 228, 'first byte after 1 RTT', size=6.2, weight=600)
    s.text(x + 70, 140, 'early data can be replayed:', size=6, fill=C['red'])
    s.text(x + 70, 149, 'only idempotent requests', size=6, fill=C['red'])
    return s.render()

# ---------------------------------------------------------------- 5.1 socket lifecycle
@fig('sockets')
def _():
    s = Svg(600, 214, 'fns51', 'The socket calls of a TCP server and client, and the kernel queues between them')
    s.text(80, 14, 'server process', size=6.8, weight=600); s.text(300, 14, 'server kernel', size=6.8, weight=600); s.text(520, 14, 'client', size=6.8, weight=600)
    calls = [('socket()', 'a file descriptor'), ('bind(:443)', 'claim address + port'), ('listen(backlog)', 'start accepting SYNs'),
             ('accept()', 'take one finished connection'), ('recv() / send()', 'copy to / from buffers'), ('close()', 'FIN; TIME_WAIT on closer')]
    for i, (c, d) in enumerate(calls):
        y = 26 + i * 30
        s.box(20, y, 120, 24, None, [], kind='run' if i in (3, 4) else 'idle')
        s.text(26, y + 10, c, size=6.4, mono=True, anchor='start', weight=600); s.text(26, y + 19, d, size=5.8, anchor='start', fill=C['muted'])
    s.box(220, 70, 160, 34, 'SYN queue', ['half-open: SYN received, SYN-ACK sent', 'SYN cookies when full'], kind='wait', size=5.8)
    s.box(220, 120, 160, 34, 'accept queue', ['handshake complete, waiting for', 'accept(); length ≤ backlog'], kind='work', size=5.8)
    s.box(220, 168, 160, 34, 'per-connection socket', ['send buffer · receive queue', 'state, timers, cwnd'], kind='ok', size=5.8)
    s.line(300, 104, 300, 120, C['ink'], 1.0, arrow='k'); s.line(300, 154, 300, 168, C['ink'], 1.0, arrow='k')
    s.line(140, 112, 220, 137, C['teal'], 1.0, arrow='t'); s.line(140, 152, 220, 185, C['teal'], 1.0, arrow='t')
    s.box(470, 60, 110, 30, None, [], kind='run'); s.text(476, 72, 'connect()', size=6.4, mono=True, anchor='start', weight=600); s.text(476, 82, 'sends SYN, blocks', size=5.8, anchor='start', fill=C['muted'])
    s.line(470, 78, 380, 84, C['teal'], 1.0, arrow='t'); s.text(425, 74, 'SYN', size=6)
    s.line(380, 94, 470, 100, C['amber'], 1.0, arrow='a'); s.text(425, 108, 'SYN-ACK', size=6)
    s.line(470, 116, 380, 132, C['teal'], 1.0, arrow='t'); s.text(425, 135, 'ACK → returns', size=6)
    s.box(470, 168, 110, 34, 'client socket', ['ephemeral port', '32768–60999'], kind='ok', size=5.8)
    s.line(380, 185, 470, 185, C['muted'], 1.0, start_arrow=True, arrow='k')
    return s.render()

# ---------------------------------------------------------------- 5.4 copies
@fig('copies')
def _():
    s = Svg(600, 214, 'fns54', 'Where the bytes of a served file go: read and write, sendfile, and kernel bypass')
    cols = [(10, 'read() + write()', 'two CPU copies, two syscalls per chunk'),
            (210, 'sendfile() / splice()', 'no user copy; NIC gathers from page cache'),
            (410, 'kernel bypass (DPDK, AF_XDP)', 'NIC rings mapped into the process')]
    for x, t, sub in cols:
        s.text(x + 90, 14, t, size=6.8, weight=600); s.text(x + 90, 23, sub, size=5.9, fill=C['muted'])
    def stack(x, names, kinds):
        ys = []
        for i, (n, k) in enumerate(zip(names, kinds)):
            y = 34 + i * 36; ys.append(y)
            if n: s.box(x + 40, y, 100, 24, n, [], kind=k, size=6.2)
        return ys
    ys = stack(10, ['disk / NVMe', 'page cache', 'user buffer', 'socket buffer', 'NIC'], ['idle', 'idle', 'run', 'work', 'idle'])
    lab = ['DMA', 'CPU copy', 'CPU copy', 'DMA']
    for i in range(4):
        s.line(100, ys[i] + 24, 100, ys[i + 1], C['red'] if 'CPU' in lab[i] else C['teal'], 1.2, arrow='r' if 'CPU' in lab[i] else 't')
        s.text(106, ys[i] + 32, lab[i], size=5.9, anchor='start', fill=C['red'] if 'CPU' in lab[i] else C['teal'])
    ys = stack(210, ['disk / NVMe', 'page cache', '', 'socket buffer', 'NIC'], ['idle', 'idle', 'idle', 'work', 'idle'])
    s.line(300, ys[0] + 24, 300, ys[1], C['teal'], 1.2, arrow='t'); s.text(306, ys[0] + 32, 'DMA', size=5.9, anchor='start', fill=C['teal'])
    s.path(f'M340 {ys[1]+12} L360 {ys[1]+12} L360 {ys[3]+12} L350 {ys[3]+12}', C['muted'], 1.0, arrow='k', dash='3 2')
    s.text(366, ys[2] + 8, 'only page', size=5.8, anchor='start', fill=C['muted']); s.text(366, ys[2] + 16, 'references', size=5.8, anchor='start', fill=C['muted'])
    s.path(f'M260 {ys[1]+24} L240 {ys[1]+24} L240 {ys[4]+12} L250 {ys[4]+12}', C['teal'], 1.2, arrow='t')
    s.text(236, ys[2] + 30, 'DMA', size=5.9, anchor='end', fill=C['teal'])
    s.text(236, ys[2] + 38, 'gather', size=5.9, anchor='end', fill=C['teal'])
    ys = stack(410, ['application', 'poll-mode driver', 'hugepage rings', '', 'NIC'], ['run', 'run', 'work', 'idle', 'idle'])
    s.line(500, ys[2] + 24, 500, ys[4], C['teal'], 1.2, arrow='t', start_arrow=True); s.text(506, ys[3] + 8, 'DMA both ways;', size=5.9, anchor='start', fill=C['teal']); s.text(506, ys[3] + 16, 'kernel not on the path', size=5.9, anchor='start', fill=C['muted'])
    s.text(500, 214 - 6, 'a core spins at 100 % polling; own TCP stack or none', size=5.8, fill=C['muted'])
    s.text(100, 214 - 6, 'fine below ~1 GB/s per core', size=5.8, fill=C['muted'])
    s.text(300, 214 - 6, 'static files, proxies (nginx, Kafka)', size=5.8, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 6.1 HTTP versions
@fig('http-versions')
def _():
    s = Svg(600, 196, 'fns61', 'HTTP/1.1, HTTP/2 and HTTP/3 compared: connections, multiplexing, and what a single lost packet blocks')
    cols = [(10, 'HTTP/1.1', 'text; one request at a time per connection', 'browsers open ~6 connections per host'),
            (210, 'HTTP/2', 'binary frames, many streams, one TCP connection', 'one lost segment stalls every stream'),
            (410, 'HTTP/3', 'HTTP/2 ideas over QUIC streams on UDP', 'a lost packet stalls only its stream')]
    sc = [C['teal'], C['amber'], C['violet'], C['green']]
    scb = [C['teal_bg'], C['amber_bg'], C['violet_bg'], C['green_bg']]
    for x, t, a, b in cols:
        s.text(x + 90, 14, t, size=7.2, weight=600); s.text(x + 90, 24, a, size=5.9, fill=C['muted'])
        s.text(x + 90, 188, b, size=6.0, fill=C['red'] if x > 100 else C['muted'])
    for i in range(3):
        y = 40 + i * 44
        s.text(16, y + 13, f'TCP {i+1}', size=6, anchor='start', fill=C['muted'])
        s.rect(46, y, 150, 22, fill='#ffffff', stroke=C['line'])
        for j in range(3):
            s.rect(50 + j * 48, y + 4, 42, 14, fill=scb[(i + j) % 4], stroke=sc[(i + j) % 4], rx=2)
            s.text(71 + j * 48, y + 13.5, 'req→resp', size=5.6)
    s.text(16, 172, 'TCP + TLS handshake per connection', size=5.8, anchor='start', fill=C['muted'])
    def pipe(x, lost, quic):
        s.rect(x + 10, 60, 170, 70, fill='#ffffff', stroke=C['line'])
        s.text(x + 95, 54, 'one QUIC connection over UDP' if quic else 'one TCP connection (TLS inside)', size=6, fill=C['muted'])
        order = [0, 1, 2, 0, 3, 1, 2, 0, 3, 1]
        for k, st in enumerate(order):
            px, py = x + 16 + k * 16.4, 72
            bad = k == lost
            s.rect(px, py, 13, 18, fill=C['red_bg'] if bad else scb[st], stroke=C['red'] if bad else sc[st], rx=2)
            s.text(px + 6.5, py + 12, '✕' if bad else str(st + 1), size=6.2, fill=C['red'] if bad else C['ink'])
        for st in range(4):
            yy = 100 + st * 7
            blocked = (not quic) or st == order[lost]
            s.text(x + 16, yy + 2, f'stream {st+1}', size=5.6, anchor='start', fill=sc[st])
            s.text(x + 174, yy + 2, 'waits for retransmit' if blocked else 'delivered', size=5.6, anchor='end', fill=C['red'] if blocked else C['green_d'])
    pipe(210, 3, False); pipe(410, 3, True)
    s.text(300, 150, 'TCP delivers bytes in order: everything', size=5.9, fill=C['muted'])
    s.text(300, 159, 'behind the hole waits ~1 RTT', size=5.9, fill=C['muted'])
    s.text(500, 150, 'QUIC orders per stream: streams 2, 3, 4', size=5.9, fill=C['muted'])
    s.text(500, 159, 'continue while stream 1 waits', size=5.9, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 8.3 AEAD (AES-GCM)
@fig('aead')
def _():
    s = Svg(600, 200, 'fns83', 'AES-GCM: counter-mode encryption plus a GHASH authentication tag, and why reusing a nonce leaks the XOR of two plaintexts')
    for i in range(3):
        x = 20 + i * 120
        s.box(x, 10, 100, 22, None, [], kind='idle'); s.text(x + 50, 24, f'nonce ‖ counter {i+2}', size=6, mono=True)
        s.line(x + 50, 32, x + 50, 42, C['muted'], 1.0, arrow='k')
        s.box(x + 20, 42, 60, 22, 'AES(key, ·)', [], kind='lock', size=6.2)
        s.line(x + 50, 64, x + 50, 80, C['violet'], 1.0, arrow='m'); s.text(x + 56, 75, 'keystream', size=5.8, anchor='start', fill=C['violet'])
        s.circle(x + 50, 86, 6, fill='#ffffff', stroke=C['ink']); s.text(x + 50, 89, '⊕', size=8)
        s.text(x + 14, 89, f'P{i+1}', size=6.4, weight=600)
        s.line(x + 24, 86, x + 44, 86, C['ink'], 1.0, arrow='k')
        s.line(x + 50, 92, x + 50, 108, C['ink'], 1.0, arrow='k')
        s.box(x + 30, 108, 40, 18, f'C{i+1}', [], kind='run', size=6.4)
    s.box(380, 104, 90, 26, 'GHASH with H', ['H = AES(key, 0)'], kind='work', size=5.8)
    s.line(330, 117, 380, 117, C['amber'], 1.0, arrow='a')
    s.box(500, 104, 80, 26, 'tag (16 B)', ['⊕ AES(nonce‖1)'], kind='lock', size=5.8)
    s.line(470, 117, 500, 117, C['amber'], 1.0, arrow='a')
    s.text(425, 98, 'also covers AAD (headers)', size=5.8, fill=C['muted'])
    s.rect(20, 142, 560, 52, fill=C['red_bg'], stroke=C['red'])
    s.text(30, 156, 'Same key and nonce twice → same keystream K:', size=6.6, weight=600, anchor='start', fill=C['red'])
    s.text(30, 168, 'C = P ⊕ K and C′ = P′ ⊕ K, so C ⊕ C′ = P ⊕ P′: knowing one plaintext reveals the other (measured: experiments/crypto_demos.py).', size=6.1, anchor='start')
    s.text(30, 180, 'Worse, two tags under the same nonce let an attacker solve for H and forge tags for any message ("forbidden attack").', size=6.1, anchor='start')
    s.text(30, 190, 'Rule: 96-bit nonce = counter or random with a key change before ~2³² messages; or use a misuse-resistant mode (AES-GCM-SIV).', size=6.1, anchor='start', fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 8.2 Merkle-Damgard / length extension
@fig('md')
def _():
    s = Svg(600, 120, 'fns82', 'Why SHA-256(secret || message) is not a MAC: the digest is the internal state, so anyone can continue hashing')
    xs = [20, 140, 260, 380]
    s.box(20, 40, 50, 24, 'IV', [], kind='idle', size=6.4)
    blocks = ['secret ‖ msg', '… ‖ padding', '&role=admin ‖ pad']
    for i, b in enumerate(blocks):
        x = 110 + i * 150
        s.box(x, 6, 90, 20, b, [], kind='bad' if i == 2 else 'run', size=6)
        s.line(x + 45, 26, x + 45, 40, C['muted'], 1.0, arrow='k')
        s.box(x + 25, 40, 40, 24, 'f', [], kind='work', size=7)
        s.line(x - (40 if i == 0 else 85), 52, x + 25, 52, C['ink'], 1.0, arrow='k')
    s.box(270, 74, 110, 26, 'published tag', ['= state after block 2'], kind='lock', size=5.8)
    s.line(325, 64, 325, 74, C['violet'], 1.0, arrow='m')
    s.box(470, 74, 120, 26, 'forged tag', ['valid for msg ‖ pad ‖ ext'], kind='bad', size=5.8)
    s.line(475, 64, 520, 74, C['red'], 1.0, arrow='r')
    s.text(530, 112, 'attacker computes this without the secret', size=5.8, fill=C['red'])
    return s.render()

# ---------------------------------------------------------------- 8.4 ECDHE
@fig('ecdhe')
def _():
    s = Svg(600, 178, 'fns84', 'Ephemeral elliptic-curve Diffie-Hellman: both sides derive the same secret, and a signature proves who the server is')
    s.box(10, 10, 170, 64, 'Client', ['picks random a (ephemeral)', 'sends A = a·G', 'computes a·B = ab·G'], kind='run', size=6)
    s.box(420, 10, 170, 64, 'Server', ['picks random b (ephemeral)', 'sends B = b·G + signature', 'computes b·A = ab·G'], kind='ok', size=6)
    s.line(180, 28, 420, 28, C['teal'], 1.2, arrow='t'); s.text(300, 24, 'A = a·G  (32 bytes for X25519)', size=6.2, mono=True)
    s.line(420, 50, 180, 50, C['amber'], 1.2, arrow='a'); s.text(300, 46, 'B = b·G, Sign(server key, transcript)', size=6.2, mono=True)
    s.box(215, 82, 170, 34, 'Eavesdropper sees A and B', ['recovering a or b = discrete log: infeasible'], kind='bad', size=5.9)
    s.box(130, 128, 340, 40, 'shared secret ab·G → HKDF → traffic keys', ['a and b are deleted after the handshake: a later theft of the server\'s', 'long-term key cannot decrypt recorded traffic (forward secrecy)'], kind='lock', size=6)
    s.line(95, 74, 160, 128, C['violet'], 1.0, arrow='m'); s.line(505, 74, 440, 128, C['violet'], 1.0, arrow='m')
    return s.render()

# ---------------------------------------------------------------- 9.3 certificate chain
@fig('chain')
def _():
    s = Svg(600, 196, 'fns93', 'A certificate chain and the checks a client makes on it')
    s.box(10, 10, 170, 70, 'Leaf: api.example.com', ['SAN DNS:api.example.com', 'EKU serverAuth · 90 days', 'public key (P-256)', 'signed by Issuing CA 1'], kind='run', size=5.9)
    s.box(210, 10, 170, 70, 'Intermediate: Issuing CA 1', ['CA:TRUE, pathlen:0', 'keyCertSign · 5 years', 'public key', 'signed by Root CA'], kind='work', size=5.9)
    s.box(410, 10, 180, 70, 'Root: Example Root CA', ['self-signed · 10–25 years', 'in the client trust store', '(OS / browser / app bundle)', 'key offline in an HSM'], kind='lock', size=5.9)
    s.line(180, 60, 210, 60, C['ink'], 1.0, arrow='k'); s.line(380, 60, 410, 60, C['ink'], 1.0, arrow='k')
    s.text(195, 54, 'issuer', size=5.6, fill=C['muted']); s.text(395, 54, 'issuer', size=5.6, fill=C['muted'])
    s.rect(10, 92, 370, 96, fill='#ffffff', stroke=C['line'])
    s.text(20, 104, 'What the client checks (measured failures in experiments/pki.sh)', size=6.4, weight=600, anchor='start')
    rows = [('1 chain builds to a trusted root', 'missing intermediate → "unable to get local issuer"'),
            ('2 every signature verifies', 'tampered field → signature failure'),
            ('3 now is within notBefore … notAfter', '+100 days → "certificate has expired"'),
            ('4 SAN matches the host name', 'www.example.com → "hostname mismatch"'),
            ('5 key usage / EKU fit the purpose', 'client cert as server → "unsuitable purpose"'),
            ('6 not revoked; in CT logs', 'CRL or short lifetime; SCTs in the cert')]
    for i, (a, b) in enumerate(rows):
        s.text(20, 117 + i * 12, a, size=6, anchor='start'); s.text(200, 117 + i * 12, b, size=5.8, anchor='start', fill=C['muted'])
    s.rect(394, 92, 196, 96, fill=C['teal_bg'], stroke=C['teal'])
    s.lines(402, 104, ['The server sends leaf + intermediate', '(DER sizes here: 464 + 422 bytes).', 'The root is never sent: trust comes', 'from the client\'s own store.', '', 'Possession of the leaf\'s private key is', 'proven separately, by CertificateVerify', '(a signature over the handshake).'], size=5.9, anchor='start')
    return s.render()

# ---------------------------------------------------------------- 11.1 STRIDE on the running example
@fig('stride')
def _():
    s = Svg(600, 220, 'fns111', 'Data-flow diagram of the photo API with trust boundaries and the STRIDE threats found at each element')
    s.rect(150, 8, 440, 150, fill='none', stroke=C['red'], sw=1.0, extra='stroke-dasharray="5 3"')
    s.text(585, 18, 'trust boundary: our cloud account', size=5.9, anchor='end', fill=C['red'])
    s.rect(330, 30, 252, 120, fill='none', stroke=C['red'], sw=0.8, extra='stroke-dasharray="2 2"')
    s.text(577, 145, 'private network', size=5.8, anchor='end', fill=C['red'])
    s.box(10, 60, 100, 40, 'Mobile app', ['external entity', 'S · R'], kind='run', size=6)
    s.box(170, 60, 130, 40, 'API gateway', ['TLS end, auth, rate limit', 'S · T · D · E'], kind='work', size=6)
    s.box(360, 40, 100, 40, 'Photo service', ['process', 'T · I · E'], kind='work', size=6)
    s.box(480, 40, 95, 40, 'Database', ['data store', 'T · I · R'], kind='wait', size=6)
    s.box(360, 100, 100, 40, 'Object store', ['data store', 'I · T'], kind='wait', size=6)
    s.box(480, 100, 95, 40, 'Secrets / KMS', ['keys, DB password', 'I · E'], kind='lock', size=6)
    s.line(110, 80, 170, 80, C['teal'], 1.1, arrow='t', start_arrow=True); s.text(140, 75, 'HTTPS', size=5.8)
    s.line(300, 75, 360, 62, C['teal'], 1.1, arrow='t', start_arrow=True); s.text(330, 63, 'mTLS', size=5.8)
    s.line(460, 60, 480, 60, C['teal'], 1.1, arrow='t', start_arrow=True)
    s.line(410, 80, 410, 100, C['teal'], 1.1, arrow='t', start_arrow=True)
    s.line(460, 120, 480, 120, C['muted'], 1.0, arrow='k', start_arrow=True)
    rows = ['S Spoofing: stolen token replayed against the gateway → short-lived tokens, mTLS between services',
            'T Tampering: photo metadata changed in transit or at rest → TLS everywhere, signed URLs, DB permissions',
            'R Repudiation: "I never deleted that album" → audit log written by the service, not the client',
            'I Information disclosure: other users\' photos via guessable IDs (IDOR) → authorise every object access',
            'D Denial of service: upload flood, HTTP/2 rapid reset → rate limits and per-client quotas at the gateway',
            'E Elevation of privilege: SSRF from the image fetcher reaches the cloud metadata API → egress allow-list']
    for i, r in enumerate(rows):
        s.text(10, 170 + i * 8.6, r, size=5.9, anchor='start', fill=C['ink'] if i % 2 == 0 else C['muted'])
    return s.render()

# ---------------------------------------------------------------- 11.3 envelope encryption
@fig('keys')
def _():
    s = Svg(600, 150, 'fns113', 'Envelope encryption: a root key that never leaves the HSM wraps data keys, which encrypt the data')
    s.box(10, 50, 130, 50, 'Root key / KEK', ['inside HSM or cloud KMS', 'never exported', 'rotated yearly'], kind='lock', size=6)
    s.box(200, 20, 150, 40, 'Data key (DEK) per object', ['generated by KMS: plaintext', '+ wrapped copy'], kind='work', size=6)
    s.box(200, 90, 150, 40, 'wrapped DEK', ['= Encrypt(KEK, DEK)', 'stored next to the data'], kind='wait', size=6)
    s.box(420, 20, 170, 40, 'photo, AES-256-GCM with DEK', ['encryption happens in the service', 'at GB/s; DEK erased after use'], kind='run', size=6)
    s.box(420, 90, 170, 40, 'to read: send wrapped DEK to KMS', ['KMS checks IAM policy, logs the call,', 'returns the DEK'], kind='ok', size=6)
    s.line(140, 70, 200, 42, C['violet'], 1.0, arrow='m'); s.line(140, 85, 200, 108, C['violet'], 1.0, arrow='m')
    s.line(350, 40, 420, 40, C['teal'], 1.0, arrow='t'); s.line(350, 110, 420, 110, C['amber'], 1.0, arrow='a')
    s.text(300, 146, 'Only small DEKs travel to the KMS; rotating the KEK re-wraps DEKs, not terabytes of data.', size=6.1, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 10.5 timing side channel (measured)
@fig('timing')
def _():
    rows = [l.split() for l in (EXP / 'timing_compare_output.txt').read_text().splitlines()[1:] if l.strip()]
    rows = [(int(a), float(b), float(c)) for a, b, c in rows if int(a) < 32]
    s = Svg(600, 170, 'fns105', 'Measured time of an early-exit comparison versus a constant-time comparison, by number of correct leading bytes')
    x0, x1, y0, y1 = 60, 440, 140, 20
    X = lambda n: x0 + (x1 - x0) * n / 28; Y = lambda v: y0 - (y0 - y1) * v / 14
    s.line(x0, y0, x1, y0, C['muted'], 0.8); s.line(x0, y0, x0, y1, C['muted'], 0.8)
    for n in range(0, 29, 4): s.text(X(n), y0 + 10, str(n), size=6)
    for v in (0, 4, 8, 12): s.text(x0 - 4, Y(v) + 2, f'{v} ns', size=6, anchor='end')
    s.text((x0 + x1) / 2, y0 + 22, 'correct leading bytes in the guess (of 32)', size=6.2, fill=C['muted'])
    for idx, col, lab in ((1, C['red'], 'early exit (memcmp-style)'), (2, C['teal'], 'constant time (OR of XORs)')):
        pts = ' '.join(f'{X(r[0]):.1f},{Y(r[idx]):.1f}' for r in rows)
        s.raw(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.4"/>')
        for r in rows: s.circle(X(r[0]), Y(r[idx]), 1.8, fill=col, stroke=col)
    s.text(X(28) + 6, Y(rows[-1][1]) + 2, 'early exit', size=6.2, anchor='start', fill=C['red'])
    s.text(X(28) + 6, Y(rows[-1][2]) + 2, 'constant time', size=6.2, anchor='start', fill=C['teal'])
    s.lines(470, 72, ['Each correct byte adds', '~0.3 ns. An attacker who', 'can repeat a guess many', 'times finds the token one', 'byte at a time: 32 × 256', 'guesses instead of 2²⁵⁶.'], size=6.1, anchor='start')
    s.text(300, 12, 'median of 101 batches × 200 000 calls, one pinned core (experiments/timing_compare.c)', size=6, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 3.1 captured handshake / teardown
@fig('tcpcap')
def _():
    s = Svg(600, 250, 'fns31', 'A captured TCP connection carrying one HTTP request on a 40 ms RTT link: handshake, data, acknowledgements and teardown')
    xc, xs = 150, 450
    s.text(xc, 14, 'client 192.0.2.1:38506', size=6.6, weight=600); s.text(xs, 14, 'server 192.0.2.2:8080', size=6.6, weight=600)
    s.line(xc, 20, xc, 244, C['line'], 1.0); s.line(xs, 20, xs, 244, C['line'], 1.0)
    Y = lambda ms: 30 + ms * 1.6
    pk = [(0.0, True, 'SYN  seq=0  MSS=1460  WS=1024  SACK_PERM'),
          (40.3, False, 'SYN-ACK  seq=0  ack=1'),
          (40.45, True, 'ACK ack=1, then GET / HTTP/1.1 (77 B)'),
          (81.4, False, 'ACK ack=78; 200 OK + body + FIN (1024 B)'),
          (82.8, True, 'ACK, then FIN'),
          (123.1, False, 'ACK ack=79')]
    for t, right, lab in pk:
        if right: a, b, ya, yb, col = xc, xs, Y(t), Y(t + 20), 'teal'
        else: a, b, ya, yb, col = xs, xc, Y(t - 20), Y(t), 'amber'
        s.line(a, ya, b, yb, C[col], 1.1, arrow='t' if right else 'a')
        htext(s, (a + b) / 2, (ya + yb) / 2 + 2, lab, size=5.9, fill=C['teal'] if right else C['amber_d'])
    for t, lab in ((0.0, '0.0 SYN sent'), (40.3, '40.3 SYN-ACK in'), (81.4, '80.6–82.6 reply in'), (123.1, '123.1 last ACK in')):
        s.text(xc - 8, Y(t) + 2, lab, size=5.8, anchor='end', fill=C['muted'])
    s.text(xs + 8, Y(103) + 2, 'TIME_WAIT on the client:', size=5.8, anchor='start', fill=C['muted'])
    s.text(xs + 8, Y(103) + 10, 'the side that closes first', size=5.8, anchor='start', fill=C['muted'])
    s.text(xc - 8, Y(60) + 2, '1 RTT = 40 ms', size=5.8, anchor='end', fill=C['muted'])
    s.text(300, 244, 'tcpdump on the client interface (experiments/wire.sh, section 2); relative sequence numbers', size=5.9, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 9.2 TLS 1.3 handshake stepper
@fig('tls13')
def _():
    s = Svg(600, 236, 'fns92', 'The TLS 1.3 handshake as captured, with the keys each side has at each point', svg_id='ns-tls')
    s.raw('<style>#ns-tls [data-step]:not(.on){opacity:0.12}</style>')
    xc, xs = 120, 400
    s.text(xc, 14, 'client', size=6.8, weight=600); s.text(xs, 14, 'server api.example.com', size=6.8, weight=600)
    s.line(xc, 20, xc, 226, C['line'], 1.0); s.line(xs, 20, xs, 226, C['line'], 1.0)
    def m(step, y, right, lines, col, keys=None):
        s.g(step=step)
        a, b = (xc, xs) if right else (xs, xc)
        s.line(a, y, b, y + 18, C[col], 1.2, arrow={'teal': 't', 'amber': 'a', 'green': 'g', 'violet': 'm'}[col])
        for i, l in enumerate(lines):
            s.text((a + b) / 2, y - 3 + i * 0 - (len(lines) - 1 - i) * 8.5, l, size=5.9, fill=C['ink'] if i else C[col] if col == 'teal' else C[col + '_d'] if col in ('amber', 'green') else C['violet'], weight=600 if i == 0 else 400)
        if keys: s.text(500, y + 10, keys, size=5.8, anchor='start', fill=C['violet'])
        s.end()
    s.text(500, 30, 'keys in use', size=6.2, weight=600, anchor='start', fill=C['muted'])
    m('1 2 3 4 5', 46, True, ['ClientHello  (583 B, t = 42 ms)', 'key_share X25519, versions, SNI, ALPN h2'], 'teal', 'none: plaintext')
    m('2 3 4 5', 92, False, ['ServerHello  (key_share)', 'then encrypted: EncryptedExtensions,', 'Certificate, CertificateVerify, Finished'], 'amber', 'handshake keys')
    m('4 5', 140, True, ['Finished  (t = 85 ms)', '+ GET / encrypted with application keys'], 'green', 'application keys')
    m('5', 186, False, ['NewSessionTicket × 2 (t = 126 ms)', 'tickets for resumption / 0-RTT'], 'violet', 'resumption secret')
    s.g(step='3 4 5')
    s.rect(xs + 6, 112, 90, 34, fill=C['violet_bg'], stroke=C['violet'])
    s.lines(xs + 51, 122, ['server signs the', 'transcript with its', 'certificate key'], size=5.6)
    s.end()
    s.g(step='4 5')
    s.rect(6, 112, 108, 40, fill=C['teal_bg'], stroke=C['teal'])
    s.lines(60, 122, ['client checks chain,', 'name, CertificateVerify', 'and the server Finished'], size=5.6)
    s.end()
    return s.render()

# ---------------------------------------------------------------- 6.4 gRPC on the wire
@fig('grpc-wire')
def _():
    s = Svg(600, 214, 'fns64', 'One unary gRPC call as HTTP/2 frames, captured: request headers, a length-prefixed protobuf message, response, and trailers')
    def frame(x, y, typ, flags, sid, body_rows, w=270, kind='run'):
        h = 12 + 8 * len(body_rows)
        s.rect(x, y, 70, h, fill=C['grey_bg'], stroke=C['muted'], rx=2)
        s.lines(x + 35, y + 10, [f'{typ}', f'stream {sid}', flags], size=5.6)
        s.box(x + 70, y, w - 70, h, None, [], kind=kind)
        s.lines(x + 75, y + 10, body_rows, size=5.6, anchor='start', mono=True)
    s.text(150, 12, 'client → server', size=6.6, weight=600); s.text(450, 12, 'server → client', size=6.6, weight=600)
    frame(10, 20, 'HEADERS', 'END_HEADERS', 1, [':method POST', ':path /photos.v1.Photos/GetPhoto', 'content-type application/grpc', 'te trailers   grpc-timeout 1920m'], 290)
    frame(10, 72, 'DATA', 'END_STREAM', 1, ['00 | 00 00 00 02 | 08 2a', 'flag  length=2   protobuf: field 1 = 42'], 290, 'work')
    frame(305, 20, 'HEADERS', 'END_HEADERS', 1, [':status 200', 'content-type application/grpc'], 285, 'ok')
    frame(305, 56, 'DATA', '', 1, ['00 | 00 00 00 0f | 08 2a 12 0b 73 75 6e …', 'length=15: id 42, name "sunset.jpeg"'], 285, 'work')
    frame(305, 92, 'HEADERS', 'END_STREAM', 1, ['grpc-status 0   grpc-message ""', '(trailers: the status comes after the body)'], 285, 'ok')
    s.rect(10, 144, 580, 64, fill='#ffffff', stroke=C['line'])
    s.lines(18, 155, ['Every HTTP/2 frame starts with a 9-byte header: length (24 bit), type, flags, stream id (31 bit). Header blocks are HPACK-compressed.',
                      'gRPC adds a 5-byte prefix to each message (compressed flag + 32-bit length), so a stream can carry many messages: that is how',
                      'server, client and bidirectional streaming work over the same frames. The deadline travels as grpc-timeout; errors travel in the',
                      'trailers, so a call can fail after half of a streamed response. Around the call the capture also shows SETTINGS, WINDOW_UPDATE',
                      'and PING frames: connection-level flow control and keep-alive (experiments/wire.sh, section 5).'], size=5.9, anchor='start')
    return s.render()

# ---------------------------------------------------------------- 7.2 latency waterfall (measured)
@fig('waterfall')
def _():
    s = Svg(600, 168, 'fns72', 'Where the time of a first HTTPS request goes on a 40 ms RTT link, measured with curl, compared with QUIC')
    x0, x1, tmax = 120, 580, 220
    X = lambda t: x0 + (x1 - x0) * t / tmax
    for t in range(0, 221, 40):
        s.line(X(t), 20, X(t), 140, C['grey_bg'], 0.6); s.text(X(t), 150, f'{t} ms', size=5.8, fill=C['muted'])
    rows = [('HTTP (no TLS)', [(0, 0, 'DNS', None), (0, 40.4, 'TCP', 'wait'), (40.4, 81.9, 'request → first byte', 'run')]),
            ('HTTPS, TLS 1.3', [(0, 40.4, 'TCP', 'wait'), (40.4, 84.8, 'TLS', 'lock'), (84.8, 128.0, 'request → first byte', 'run')]),
            ('HTTPS, TLS 1.2', [(0, 40.3, 'TCP', 'wait'), (40.3, 126.2, 'TLS (2 RTT)', 'lock'), (126.2, 169.0, 'request → first byte', 'run')]),
            ('+ DNS lookup', [(0, 40, 'DNS', 'idle'), (40, 80.4, 'TCP', 'wait'), (80.4, 124.8, 'TLS', 'lock'), (124.8, 168.0, 'request', 'run')]),
            ('QUIC (aioquic)', [(0, 50, 'QUIC + TLS', 'lock'), (50, 92, 'request → reply', 'run')])]
    for i, (name, segs) in enumerate(rows):
        y = 24 + i * 23
        s.text(x0 - 6, y + 11, name, size=6.2, anchor='end', weight=600 if i == 1 else 400)
        for a, b, lab, k in segs:
            if k is None or b <= a: continue
            s.box(X(a), y, X(b) - X(a), 16, None, [], kind=k)
            s.text((X(a) + X(b)) / 2, y + 10.5, lab, size=5.8)
        s.text(X(segs[-1][1]) + 4, y + 10.5, f'{segs[-1][1]:.0f}', size=5.8, anchor='start', fill=C['muted'])
    s.text(300, 164, 'medians of 7 curl runs (time_connect, time_appconnect, time_starttransfer); DNS row = one extra RTT to a resolver; experiments/wire.sh', size=5.8, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- interactives
FIGS['cc-plot'] = dyn(600, 186, 'fns35', 'Congestion window of the selected algorithm over 30 s on a 20 Mbit/s bottleneck, with the BDP and buffer limits', 'cc-dyn')
FIGS['hol-plot'] = dyn(600, 210, 'fns42', 'Packet arrival and delivery timelines of several streams over TCP and over QUIC with random loss', 'hol-dyn')
FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
