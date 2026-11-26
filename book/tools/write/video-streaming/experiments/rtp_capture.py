#!/usr/bin/env python3
"""Capture a real H.264 RTP stream from GStreamer on loopback and decode the RTP and NAL headers (RFC 3550, RFC 6184).

Sender: the synthetic drive sequence (1280x720@30, paced in real time) -> x264enc tune=zerolatency 2 Mbit/s, key-int-max=30 -> rtph264pay mtu=1200 -> udpsink.
Prints the first packets (sequence number, 90 kHz timestamp, marker bit, NAL / FU-A type) and packets per frame.
"""
import socket, struct, subprocess, collections
PORT = 5004
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(('127.0.0.1', PORT)); s.settimeout(3); s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8 << 20)
snd = subprocess.Popen(['gst-launch-1.0', '-q', 'filesrc', 'location=/tmp/claude-0/v/drive.mkv', '!', 'matroskademux', '!', 'avdec_ffv1', '!',
                        'videoconvert', '!', 'video/x-raw,format=I420', '!', 'identity', 'sync=true', '!', 'x264enc', 'tune=zerolatency', 'bitrate=2000',
                        'key-int-max=30', '!', 'rtph264pay', 'mtu=1200', 'config-interval=-1', 'pt=96', '!',
                        'udpsink', 'host=127.0.0.1', f'port={PORT}'])
NT = {9: 'AUD', 1: 'non-IDR slice', 5: 'IDR slice', 6: 'SEI', 7: 'SPS', 8: 'PPS', 24: 'STAP-A', 28: 'FU-A'}
pk = []
try:
    while True:
        d = s.recv(2000)
        b0, b1, seq, ts, ssrc = struct.unpack('!BBHII', d[:12])
        nal = d[12]; t = nal & 0x1f; desc = NT.get(t, str(t))
        if t == 28:
            fh = d[13]; desc += f" of {NT.get(fh & 0x1f)} {'start' if fh & 0x80 else 'end' if fh & 0x40 else 'middle'}"
        if t == 24:
            i, inner = 13, []
            while i + 2 <= len(d):
                n = struct.unpack('!H', d[i:i + 2])[0]; inner.append(NT.get(d[i + 2] & 0x1f, '?')); i += 2 + n
            desc += ' [' + '+'.join(inner) + ']'
        pk.append((seq, ts, b1 >> 7, b1 & 0x7f, len(d), desc))
except socket.timeout:
    pass
snd.wait()
print(f'{len(pk)} packets; version {pk[0] and 2}, payload type {pk[0][3]}')
print(' seq    timestamp   M  bytes  payload')
ts0 = pk[0][1]
for p in pk[:22]:
    print(f'{p[0]:5d} {p[1]-ts0:10d}   {p[2]}  {p[4]:5d}  {p[5]}')
per = collections.OrderedDict()
for p in pk: per.setdefault(p[1], []).append(p)
fr = list(per.values())
print('frames:', len(fr), ' timestamp step per frame:', sorted({b[0][1] - a[0][1] for a, b in zip(fr, fr[1:])}))
for i, f in enumerate(fr[:3] + fr[29:32]):
    print(f'frame packets={len(f)} bytes={sum(p[4] for p in f)} marker on last={f[-1][2]} kinds={collections.Counter(p[5].split(" [")[0] for p in f).most_common(3)}')
