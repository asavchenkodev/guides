#!/usr/bin/env python3
"""Numbers quoted in ch/automotive-networks.html. Run: python3 netnumbers.py
Everything here is computed from protocol definitions (ISO 11898-1, IEEE 802.3/802.1Q) or from the
illustrative example vehicle of the chapter; nothing is measured on real hardware."""
import math

# ------------------------------------------------------------------ CAN classic, bit level
def crc15(bits):
    crc = 0
    for b in bits:
        nxt = b ^ ((crc >> 14) & 1)
        crc = (crc << 1) & 0x7FFF
        if nxt:
            crc ^= 0x4599
    return crc

def bits_of(v, n):
    return [(v >> (n - 1 - i)) & 1 for i in range(n)]

def stuff(bits):
    out, run, last, pos = [], 0, None, []
    for b in bits:
        out.append(b)
        run = run + 1 if b == last else 1
        last = b
        if run == 5:
            out.append(1 - b); pos.append(len(out) - 1)
            last, run = 1 - b, 1
    return out, pos

def can_frame(ident, data):
    head = [0] + bits_of(ident, 11) + [0, 0, 0] + bits_of(len(data), 4)
    for byte in data:
        head += bits_of(byte, 8)
    crc = crc15(head)
    st, pos = stuff(head + bits_of(crc, 15))
    tail = [1, 0, 1] + [1] * 7          # CRC delim, ACK slot (driven dominant by receivers), ACK delim, EOF
    return dict(crc=crc, unstuffed=len(head) + 15, stuffed=len(st), stuff_bits=len(pos), total=len(st) + len(tail) + 3,
                bits=st, stuff_pos=pos)

def can_worst_bits(n, ext=False):
    """Worst-case length incl. 3-bit intermission (Davis et al. 2007)."""
    if ext:
        return 8 * n + 67 + (54 + 8 * n - 1) // 4
    return 8 * n + 47 + (34 + 8 * n - 1) // 4

def can_fd_bits(n, worst=False):
    """CAN FD base-format frame with BRS: returns (nominal-phase bits, data-phase bits)."""
    nom = 1 + 11 + 1 + 1 + 1 + 1 + 1          # SOF..BRS
    crc = 17 if n <= 16 else 21
    fsb = 6 if crc == 17 else 7
    dyn = 1 + 4 + 8 * n                         # ESI, DLC, data
    data = dyn + 4 + crc + fsb                  # stuff count, CRC, fixed stuff bits
    stuff_nom = (nom - 1) // 4 if worst else 0
    stuff_dat = (dyn - 1) // 4 if worst else 0
    tail = 1 + 1 + 1 + 7 + 3                    # CRC delim (approx. nominal), ACK, ACK delim, EOF, IFS
    return nom + stuff_nom + tail, data + stuff_dat

def fd_time_us(n, nom, dat, worst=False):
    a, b = can_fd_bits(n, worst)
    return a / nom * 1e6 + b / dat * 1e6

# ------------------------------------------------------------------ CAN response-time analysis
def rta(msgs, bitrate):
    """msgs: list of (name, id, period_ms, dlc). Simple sufficient test (Davis 2007), no queuing jitter."""
    tbit = 1e3 / bitrate        # ms
    C = {m[0]: can_worst_bits(m[3]) * tbit for m in msgs}
    order = sorted(msgs, key=lambda m: m[1])
    bmax = max(C.values())
    res = []
    for i, m in enumerate(order):
        hp = order[:i]
        w = bmax
        while True:
            w2 = bmax + sum(math.ceil((w + tbit) / k[2]) * C[k[0]] for k in hp)
            if abs(w2 - w) < 1e-9:
                break
            w = w2
            if w > m[2]:
                break
        res.append((m[0], m[1], m[2], C[m[0]], w + C[m[0]]))
    util = sum(C[m[0]] / m[2] for m in msgs)
    return res, util

MSGS = [  # name, id, period ms, dlc  (illustrative chassis bus)
    ('BrakeReq', 0x080, 10, 8), ('WheelSpeeds', 0x0A0, 10, 8), ('YawAccel', 0x0B0, 10, 8),
    ('SteerAngle', 0x0C0, 10, 8), ('VehSpeed', 0x0C4, 20, 8), ('Gear', 0x120, 20, 4),
    ('EngineTorque', 0x150, 20, 8), ('BrakeStatus', 0x1A0, 20, 8), ('Lights', 0x300, 100, 4),
    ('DoorStatus', 0x320, 100, 2), ('Diag', 0x7E0, 50, 8), ('Climate', 0x400, 100, 8),
]

# ------------------------------------------------------------------ Ethernet
ETH_OVH = 7 + 1 + 6 + 6 + 4 + 2 + 4 + 12     # preamble, SFD, dst, src, VLAN, type, FCS, IFG = 42

def eth_wire_bytes(payload):
    return max(payload, 42) + ETH_OVH

def eth_time_us(payload, rate):
    return eth_wire_bytes(payload) * 8 / rate * 1e6

def tsn_hop_us(rate, ctrl=128, interferer=1500, mode='sp', proc_us=3.0):
    own = eth_time_us(ctrl, rate)
    if mode == 'sp':
        block = eth_time_us(interferer, rate)
    elif mode == 'preempt':
        block = min(eth_time_us(interferer, rate), 143 * 8 / rate * 1e6)
    else:
        block = 0.0
    return own, block, proc_us, own + block + proc_us

# ------------------------------------------------------------------ zonal bandwidth budget
UDP_PAYLOAD = 1472 - 8 - 8   # bytes of app payload after SOME/IP-like 8 B and assume 8 B app header: 1456

def on_wire(mbps_payload, payload_per_frame=1400, extra_hdr=20 + 8 + 16):
    frames = mbps_payload * 1e6 / 8 / payload_per_frame
    return frames * (payload_per_frame + extra_hdr + ETH_OVH) * 8 / 1e6

# (zone, source, payload Mbit/s, bytes per frame)
FLOWS = [
    ('front', 'Front imaging radar (point cloud)', 240.0, 1400),
    ('front', 'Front lidar (1.2 M points/s x 16 B)', 153.6, 1400),
    ('front', '2 corner radars (detection lists)', 2 * 8.0, 1000),
    ('front', '6 ultrasonic sensors via zone', 0.1, 200),
    ('front', 'CAN FD and LIN tunnelled (IEEE 1722)', 2 * 1.2, 200),
    ('rear', '2 corner radars (detection lists)', 2 * 8.0, 1000),
    ('rear', '6 ultrasonic sensors via zone', 0.1, 200),
    ('rear', 'CAN FD and LIN tunnelled (IEEE 1722)', 2 * 1.2, 200),
    ('left', 'Body CAN FD and LIN tunnelled', 3 * 1.0, 200),
    ('left', 'Door, seat, mirror controls (10BASE-T1S)', 0.5, 200),
    ('right', 'Body CAN FD and LIN tunnelled', 3 * 1.0, 200),
    ('right', 'Door, seat, mirror controls (10BASE-T1S)', 0.5, 200),
]

def budget():
    zones = {}
    for z, name, mbps, per in FLOWS:
        w = on_wire(mbps, per)
        zones.setdefault(z, []).append((name, mbps, w))
    return zones

def main():
    f = can_frame(0x0C4, [0xB8, 0x0B])     # VehSpeed 30.00 km/h: 3000 = 0x0BB8, Intel byte order
    print('CAN example frame id 0x0C4 data B8 0B: CRC=0x%04X, unstuffed SOF..CRC=%d, stuffed=%d (%d stuff bits), '
          'total incl. ACK/EOF/IFS=%d bits' % (f['crc'], f['unstuffed'], f['stuffed'], f['stuff_bits'], f['total']))
    print('stuff positions', f['stuff_pos'])
    print('bits', ''.join(map(str, f['bits'])))
    for n in (0, 2, 8):
        print(f'classic n={n}: min {8*n+47} bits, worst {can_worst_bits(n)} bits; at 500k: '
              f'{(8*n+47)*2:.0f}..{can_worst_bits(n)*2:.0f} us; ext worst {can_worst_bits(n, True)}')
    print('efficiency 8 B classic: %.1f%% (no stuff) %.1f%% (worst)' % (64 / 111 * 100, 64 / can_worst_bits(8) * 100))
    for n in (8, 16, 32, 64):
        for nom, dat in ((500e3, 2e6), (500e3, 5e6), (500e3, 8e6)):
            a, b = can_fd_bits(n)
            print(f'FD n={n} {nom/1e3:.0f}k/{dat/1e6:.0f}M: nom bits {a}, data bits {b}, time {fd_time_us(n, nom, dat):.1f} us '
                  f'(worst {fd_time_us(n, nom, dat, True):.1f}), eff {8*n/(fd_time_us(n,nom,dat)*1e-6)/1e6:.2f} Mbit/s payload')
    print('64 B as 8 classic frames at 500k: %.0f us (no stuff), %.0f us worst' % (8 * 111 * 2, 8 * can_worst_bits(8) * 2))
    for br in (500e3, 125e3):
        res, u = rta(MSGS, br)
        print('CAN bus %.0fk utilisation (worst-case frame lengths): %.1f%%' % (br / 1e3, u * 100))
        for r in res:
            print('  %-13s 0x%03X T=%3d ms C=%.3f ms R=%.3f ms' % r)
    for rate in (100e6, 1e9):
        print(f'Ethernet {rate/1e6:.0f} Mbit/s: max frame (1500 B + VLAN) {eth_time_us(1500, rate):.1f} us, '
              f'min frame {eth_time_us(0, rate):.2f} us, 128 B payload {eth_time_us(128, rate):.2f} us')
        for mode in ('sp', 'preempt', 'tas'):
            print('  hop', mode, ['%.2f' % v for v in tsn_hop_us(rate, mode=mode)])
    z = budget()
    tot = 0
    for k, v in z.items():
        s = sum(w for _, _, w in v)
        tot += s
        print(f'zone {k}: on-wire {s:.1f} Mbit/s')
        for n, m, w in v:
            print(f'   {n:45s} payload {m:7.1f}  wire {w:7.1f}')
    print('total into central compute %.1f Mbit/s' % tot)
    cam = 3840 * 2160 * 12 * 30 / 1e9
    print('8 MP RAW12 30 fps = %.2f Gbit/s; 3 MP (1920x1536) RAW12 30 fps = %.2f Gbit/s' % (cam, 1920 * 1536 * 12 * 30 / 1e9))
    print('quiescent: 70 Ah battery, 50%% usable, 30 mA -> %.0f days' % (35 / 0.030 / 24))
    th = dict(jc=0.2, tim=0.3, hs=1.0)
    print('thermal: 30 W, 85 C ambient, Rth %.1f K/W -> Tj = %.0f C' % (sum(th.values()), 85 + 30 * sum(th.values())))
    print('max power at Tj 125 C: %.1f W' % ((125 - 85) / sum(th.values())))
    print('48V vs 12V for 3 kW: %.0f A vs %.0f A; I2R ratio %.0f' % (3000 / 48, 3000 / 12, (48 / 12) ** 2))
    for l in (40, 100, 250, 500):
        print(f'CAN length {l} m: round trip incl. 2x150 ns transceiver = {2*l*5+300:.0f} ns')

if __name__ == '__main__':
    main()
