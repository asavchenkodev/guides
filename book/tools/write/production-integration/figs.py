"""Figures for ch/production-integration.html (inline SVG). Run through tools/write/assemble.py.

Interactive figures (boot, flash, ab, leak) are SVGs with an empty <g id="...-dyn"> filled by interactive.js; the same JS
models run in node (experiments/check_interactive.js) to check the numbers quoted in the text.
"""
from pathlib import Path

from svglib import Svg, C, KIND

HERE = Path(__file__).resolve().parent
FIGS = {}
AC = {'a': C['muted'], 't': C['teal'], 'r': C['red'], 'k': C['ink'], 'g': C['green'], 'm': C['amber']}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def arrow(s, x1, y1, x2, y2, col='a', sw=1.0, dash=None, both=False):
    s.line(x1, y1, x2, y2, AC[col], sw, arrow=col, dash=dash, start_arrow=both)


def label(s, x, y, t, size=6.2, fill=C['muted'], anchor='middle', weight=400, mono=False, italic=False):
    s.text(x, y, t, size=size, fill=fill, anchor=anchor, weight=weight, mono=mono, italic=italic)


def chip(s, x, y, n):
    s.circle(x, y, 6.5, C['paper'], C['red'], 1.0)
    label(s, x, y + 2.3, str(n), size=6.2, fill=C['red'], weight=700)


def group(s, x, y, w, h, title, fill=C['grey_bg'], stroke=C['line'], tsize=6.8, tcol=C['ink']):
    s.rect(x, y, w, h, fill, stroke, sw=0.9, rx=5)
    label(s, x + 7, y + 11, title, size=tsize, anchor='start', weight=700, fill=tcol)


def hl(s, x, y, w, h):
    s.raw(f'<rect class="hl" x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" stroke="{C["red"]}" stroke-width="1.6"/>')


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


# ---------------------------------------------------------------- 1.2 life of a release
@fig('lifecycle')
def _():
    s = Svg(600, 206, 'f12', 'The life of one software release from the integration lab through test, production and the field to a workshop years later')
    stations = [
        ('Integration lab', ['component drops', 'nightly builds', 'bench tests'], 'work', 2, 'days'),
        ('HIL farm', ['regression, network', 'and fault injection'], 'work', 10, 'nights'),
        ('Test vehicles', ['drives, climate,', 'endurance, EMC'], 'work', 12, 'weeks'),
        ('Release', ['candidate, gates,', 'sign-off, archive'], 'run', 13, 'one day'),
        ('Plant (EOL)', ['flash, keys, coding,', 'calibration, test'], 'wait', 13, 'seconds per car'),
        ('In the field', ['logs, DTCs, OTA', 'updates, rollback'], 'ok', 7, '10 to 15 years'),
        ('Workshop', ['tester, guided fault', 'finding, reflash'], 'ok', 14, 'years later'),
    ]
    w, gap, x0, y = 76, 9, 10, 46
    for i, (t, rows, k, ch, dur) in enumerate(stations):
        x = x0 + i * (w + gap)
        s.box(x, y, w, 56, t, rows, kind=k, size=5.6, tsize=6.6)
        label(s, x + w / 2, y + 68, dur, size=5.6, fill=C['muted'], italic=True)
        chip(s, x + w - 4, y - 2, ch)
        if i:
            arrow(s, x - gap + 1, y + 28, x - 1, y + 28, 'k', 1.0)
    label(s, 10, 16, 'Release 4.12 of the camera ECU software', size=7.2, fill=C['ink'], anchor='start', weight=700)
    label(s, 10, 28, 'same binary, same version number, from the first integration build to a workshop reflash a decade later', size=6.2, anchor='start')
    # feedback loop
    s.path('M 552 128 C 552 170, 470 182, 300 182 C 120 182, 48 170, 48 128', C['red'], 1.0, arrow='r', dash='4 3')
    label(s, 300, 176, 'field issues flow back: DTC statistics, logs, returned parts → root cause → next release', size=6.2, fill=C['red'])
    label(s, 300, 198, 'red numbers: sections of this chapter that explain each station', size=5.6, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 2.1 the integrated stack
@fig('stack')
def _():
    s = Svg(600, 326, 'f21', 'The integrated software stack of a camera ECU with a system-on-chip and a safety microcontroller, coloured by owner')
    leg = [('OEM', 'lock'), ('ECU supplier: function teams', 'run'), ('ECU supplier: platform team', 'work'),
           ('silicon and OS vendors', 'wait'), ('third party / open source', 'idle')]
    x = 12
    for t, k in leg:
        f, st, _ = KIND[k]
        s.rect(x, 8, 10, 10, f, st, rx=2)
        label(s, x + 14, 16, t, size=6.0, anchor='start', fill=C['ink'])
        x += 24 + len(t) * 3.3
    group(s, 10, 28, 380, 262, 'System-on-chip (application cores, GPU, ISP, DSP/NPU)', C['paper'], C['line'])
    rows = [
        (44, [('Perception apps', 'run', 120), ('Surround / rear view', 'run', 120), ('Diag and update client', 'work', 110)]),
        (78, [('Middleware: Adaptive AUTOSAR or ROS-like framework, SOME/IP, DLT, persistency', 'work', 362)]),
        (112, [('Vision runtime: ISP tuning, inference engine, GPU', 'wait', 210), ('Open-source libs (OpenCV, protobuf)', 'idle', 146)]),
        (146, [('OS: QNX or Linux, drivers, BSP (camera, display, PCIe, Ethernet)', 'wait', 362)]),
        (180, [('Hypervisor (optional): partitions, virtual devices', 'wait', 362)]),
        (214, [('Boot chain: ROM, secondary bootloaders, firmware for subsystems', 'wait', 362)]),
    ]
    for y, items in rows:
        x = 18
        for t, k, w in items:
            s.box(x, y, w, 28, None, [t], kind=k, size=5.9)
            x += w + 6
    s.box(18, 250, 362, 30, 'Hardware: SoC, DDR, UFS/eMMC, deserialiser, Ethernet PHY/switch', [], kind='idle', size=5.8, tsize=6.2)
    group(s, 404, 28, 186, 262, 'Safety microcontroller', C['paper'], C['line'])
    mrows = [(44, 'Vehicle functions, plausibility', 'run'), (78, 'RTE (generated)', 'work'),
             (112, 'BSW: COM, Dcm/Dem, NvM, EcuM, WdgM', 'work'), (146, 'AUTOSAR OS', 'wait'),
             (180, 'MCAL (CAN, SPI, Flash, Wdg)', 'wait'), (214, 'Flash bootloader + HSM firmware', 'wait')]
    for y, t, k in mrows:
        s.box(412, y, 170, 28, None, [t], kind=k, size=5.9)
    s.box(412, 250, 170, 30, 'MCU, CAN FD transceivers, SBC', [], kind='idle', size=5.8, tsize=6.2)
    # OEM inputs
    arrow(s, 391, 128, 403, 128, 'k', 1.0, both=True)
    label(s, 397, 120, 'SPI', size=5.4, fill=C['ink'], anchor='middle')
    s.box(10, 296, 580, 24, None, ['OEM inputs that configure every layer: communication matrix (DBC/ARXML), diagnostic specification (CDD/ODX), security keys, variant coding, requirements'],
          kind='lock', size=5.9)
    return s.render()


# ---------------------------------------------------------------- 3.2 start-up critical path (interactive)
FIGS['boot'] = dyn(600, 248, 'f32', 'Start-up dependency graph of a camera ECU drawn as a timeline with the critical path in red', 'boot-dyn')


# ---------------------------------------------------------------- 3.3 service lifecycle
@fig('svclife')
def _():
    s = Svg(600, 174, 'f33', 'States of a supervised service: starting, running, degraded, stopping, failed, with restart and escalation')
    st = [(20, 70, 'Not started', 'idle'), (120, 70, 'Starting', 'wait'), (230, 70, 'Running', 'ok'), (350, 70, 'Degraded', 'wait'),
          (470, 70, 'Stopping', 'idle'), (350, 128, 'Failed', 'bad')]
    for x, y, t, k in st:
        s.box(x, y, 92, 30, t, [], kind=k, size=6, tsize=7)
    arrow(s, 112, 85, 120, 85, 'k')
    arrow(s, 212, 85, 230, 85, 'k')
    label(s, 221, 64, 'reports', size=5.6)
    label(s, 221, 71, 'ready', size=5.6)
    arrow(s, 322, 80, 350, 80, 'm')
    arrow(s, 350, 90, 322, 90, 'g')
    label(s, 336, 64, 'input lost /', size=5.4, fill=C['amber_d'])
    label(s, 336, 71, 'recovered', size=5.4, fill=C['green_d'])
    s.path('M 442 85 L 470 85', C['muted'], 1.0, arrow='a')
    label(s, 456, 64, 'shutdown', size=5.4)
    label(s, 456, 71, 'request', size=5.4)
    arrow(s, 166, 100, 350, 140, 'r', 1.0)
    label(s, 238, 132, 'start-up timeout', size=5.6, fill=C['red'])
    arrow(s, 276, 100, 370, 128, 'r', 1.0)
    label(s, 300, 112, 'crash, missed', size=5.6, fill=C['red'], anchor='end')
    label(s, 300, 119, 'deadline', size=5.6, fill=C['red'], anchor='end')
    s.path('M 442 143 C 614 143, 614 48, 380 48 L 200 48 C 176 48, 166 54, 166 68', C['teal'], 1.0, arrow='t', dash='3 2')
    label(s, 380, 43, 'restart (budget: e.g. 3 restarts in 60 s)', size=5.8, fill=C['teal_d'])
    label(s, 396, 168, 'budget exhausted → escalate: function group off, safe state, ECU reset', size=5.8, fill=C['red'], anchor='middle')
    label(s, 20, 20, 'One service as the platform sees it', size=7, fill=C['ink'], anchor='start', weight=700)
    label(s, 20, 31, 'systemd, QNX SLM or Adaptive Execution and State Management implement the same idea', size=6, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 4.1 release anatomy
@fig('release')
def _():
    s = Svg(600, 186, 'f41', 'What one release of the camera ECU contains: binaries, data, descriptions and evidence')
    group(s, 10, 10, 580, 168, 'Release 4.12.0 (one identifier, archived for the life of the vehicle)', C['paper'], C['line'], tsize=7)
    cols = [
        ('Binaries (signed)', 'work', ['SoC boot chain images', 'hypervisor + OS image', 'root file system (A/B)', 'applications, Adaptive packages',
                                       'MCU application + bootloader', 'neural-network models']),
        ('Data (signed)', 'run', ['calibration defaults', 'parameter sets per variant', 'coding defaults',
                                  'model thresholds', 'DLT non-verbose catalogue']),
        ('Descriptions', 'wait', ['ODX/PDX for the tester', 'flash container (ODX-F)', 'A2L for calibration tools', 'ARXML extracts, manifests',
                                  'compatibility matrix']),
        ('Evidence', 'ok', ['release note, known issues', 'test reports (HIL, vehicle)', 'SBOM and licences', 'build record: commits,',
                            'toolchain, container digest']),
    ]
    w = 136
    for i, (t, k, rows) in enumerate(cols):
        x = 20 + i * (w + 8)
        f, st, tc = KIND[k]
        s.rect(x, 30, w, 112, f, st, rx=4)
        label(s, x + w / 2, 44, t, size=7, fill=tc, weight=700)
        for j, r in enumerate(rows):
            label(s, x + 8, 60 + j * 16, '· ' + r, size=6.0, fill=C['ink'], anchor='start')
    label(s, 300, 156, 'identified in the ECU by version DIDs (e.g. 0xF189, 0xF195), part numbers (0xF187, 0xF188) and, for type-approved', size=6.0, fill=C['ink'])
    label(s, 300, 168, 'functions, the RXSWIN; every item traceable to the commit, the tools and the tests that produced it', size=6.0, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 4.3 memory layout
@fig('memlayout')
def _():
    s = Svg(600, 222, 'f43', 'Memory layout of the microcontroller flash and of the SoC storage with A/B slots')
    label(s, 150, 14, 'MCU internal flash (e.g. 8 MB)', size=7, fill=C['ink'], weight=700)
    parts = [('Flash bootloader (FBL)', 'never updated in the field (or only via a backup copy)', 18, 'bad'),
             ('Application header', 'version, CRC/signature, "valid" marker', 12, 'wait'),
             ('Application code', 'erased and reprogrammed by the FBL', 70, 'work'),
             ('Calibration / parameters', 'separately flashable logical block', 24, 'run'),
             ('NvM / data flash emulation', 'DTCs, counters, coding: kept on update', 26, 'ok'),
             ('HSM area', 'keys, secure boot table; not host-writable', 16, 'lock')]
    y = 24
    for t, d, h, k in parts:
        s.box(20, y, 120, h, None, [t], kind=k, size=5.6)
        label(s, 146, y + h / 2 + 2, d, size=5.6, anchor='start', fill=C['muted'])
        y += h + 2
    label(s, 450, 14, 'SoC storage (UFS/eMMC, e.g. 64 GB)', size=7, fill=C['ink'], weight=700)
    sparts = [('Boot partitions', 'bootloaders, A and B copies', 18, 'bad'),
              ('Slot A: kernel + rootfs 4.11', 'read-only, dm-verity', 34, 'ok'),
              ('Slot B: kernel + rootfs 4.12', 'written by the updater', 34, 'wait'),
              ('Models, apps (A/B or packages)', 'updated per software cluster', 22, 'work'),
              ('Persistent data', 'calibration, logs, crash dumps', 22, 'run'),
              ('RPMB / secure storage', 'rollback counters, keys', 14, 'lock')]
    y = 24
    for t, d, h, k in sparts:
        s.box(318, y, 132, h, None, [t], kind=k, size=5.6)
        label(s, 456, y + h / 2 + 2, d, size=5.6, anchor='start', fill=C['muted'])
        y += h + 2
    label(s, 300, 216, 'The update mechanism decides the layout: what is never overwritten, what has two copies, and what must survive an update.', size=6.0, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 5.2 flash sequence (stepper)
@fig('flashseq')
def _():
    rowh = 37
    s = Svg(600, 42 + 10 * rowh + 8, 'f52', 'Sequence diagram of a UDS flash session between tester and ECU with ten steps', svg_id='flashseq', cls='g-dim')
    s.raw('<style>#flashseq [data-step]:not(.on) .hl{opacity:0}</style>')
    xt, xa, xb = 110, 330, 500
    bottom = 42 + 10 * rowh + 2
    for x, t, k in [(xt, 'Tester', 'work'), (xa, 'ECU application', 'run'), (xb, 'ECU flash bootloader', 'wait')]:
        s.box(x - 60, 8, 120, 20, t, [], kind=k, size=6, tsize=6.8)
        s.line(x, 28, x, bottom, C['line'], 0.8, dash='3 2')
    msgs = [
        (1, 'xa', ['10 03', '31 01 02 03', '85 02', '28 03 01'], ['50 03 …', '71 01 02 03 00', 'C5 02', '68 03'],
         'pre-programming: extended session, check preconditions, DTC setting off, communication off'),
        (2, 'xa', ['10 02'], ['50 02 … (now from the bootloader)'], 'programming session: the application hands over to the bootloader'),
        (3, 'xb', ['27 11', '27 12 <key>'], ['67 11 <seed>', '67 12'], 'security access (or 29 authentication with certificates)'),
        (4, 'xb', ['2E F1 98 <tester id>'], ['6E F1 98'], 'write fingerprint: who programs, when'),
        (5, 'xb', ['31 01 FF 00 44 <addr> <size>'], ['7F 31 78', '71 01 FF 00 00'], 'erase: "response pending" while the flash is erased'),
        (6, 'xb', ['34 00 44 <addr> <size>', '36 01 <data> … 36 nn', '37'], ['74 20 01 02', '76 01 … 76 nn', '77'], 'request download, transfer data blocks, exit'),
        (7, 'xb', ['31 01 02 02 <CRC/signature>'], ['71 01 02 02 00'], 'check memory: integrity and signature'),
        (8, 'xb', ['31 01 FF 01'], ['71 01 FF 01 00'], 'check programming dependencies: all blocks consistent'),
        (9, 'xb', ['11 01'], ['51 01'], 'hard reset: the bootloader starts the new application'),
        (10, 'xa', ['10 03', '28 00 01', '85 01', '14 FF FF FF', '10 01'], ['positive responses'], 'post-programming: communication and DTCs on, clear DTCs, default session'),
    ]
    y = 38
    ys = {}
    for n, tgt, req, rsp, note in msgs:
        ys[n] = y
        x2 = xa if tgt == 'xa' else xb
        s.g(n)
        hl(s, 6, y - 5, 588, rowh - 1)
        s.end()
        label(s, 16, y + 9, str(n), size=7, fill=C['red'], weight=700, anchor='start')
        arrow(s, xt, y + 6, x2 - 2, y + 6, 'k', 0.9)
        label(s, (xt + x2) / 2, y + 3, ' · '.join(req), size=5.6, fill=C['ink'], mono=True)
        arrow(s, x2, y + 18, xt + 2, y + 18, 't', 0.9, dash='3 2')
        label(s, (xt + x2) / 2, y + 15, ' · '.join(rsp), size=5.6, fill=C['teal_d'], mono=True)
        label(s, (xt + x2) / 2, y + 27, note, size=5.4, fill=C['muted'], italic=True)
        y += rowh
    y2, y9, y10 = ys[2], ys[9], ys[10]
    s.path(f'M {xa} {y2 + 8} C {xa + 50} {y2 + 8}, {xb - 50} {y2 + 14}, {xb} {y2 + 14}', C['amber'], 1.0, arrow='m')
    label(s, 415, y2 + 4, 'jump', size=5.4, fill=C['amber_d'])
    s.path(f'M {xb} {y9 + 24} C {xb - 50} {y9 + 26}, {xa + 50} {y10 - 2}, {xa} {y10}', C['amber'], 1.0, arrow='m')
    label(s, 452, y9 + 42, 'new application', size=5.4, fill=C['amber_d'])
    return s.render()


# ---------------------------------------------------------------- 5.3 flash time (interactive)
FIGS['flash'] = dyn(600, 66, 'f53', 'Breakdown of the time to flash an ECU into fixed steps, erase, transfer, programming and verification', 'flash-dyn')


# ---------------------------------------------------------------- 6.2 chain of trust
@fig('trust')
def _():
    s = Svg(600, 238, 'f62', 'Chain of trust from the boot ROM and fused key hash through bootloaders, hypervisor, kernel and verified file system to signed applications, and the HSM-based secure boot of the microcontroller')
    label(s, 10, 14, 'System-on-chip: each stage verifies the next before running it', size=7, fill=C['ink'], anchor='start', weight=700)
    st = [('Boot ROM', ['immutable code', 'root key hash', 'in OTP fuses'], 'bad'),
          ('Bootloader 1', ['signed by OEM/', 'supplier key'], 'wait'),
          ('Bootloader 2', ['DDR init,', 'loads next'], 'wait'),
          ('Hypervisor', ['signed image'], 'wait'),
          ('Kernel + DT', ['signed; holds the', 'rootfs root hash'], 'work'),
          ('Root file system', ['dm-verity: hash', 'tree checked', 'per block on read'], 'work'),
          ('Apps, models, data', ['signed packages,', 'checked at install', 'and at load'], 'run')]
    w, gap = 76, 8
    for i, (t, rows, k) in enumerate(st):
        x = 10 + i * (w + gap)
        s.box(x, 26, w, 58, t, rows, kind=k, size=5.5, tsize=6.4)
        if i:
            arrow(s, x - gap + 1, 55, x - 1, 55, 'r', 1.1)
    label(s, 300, 98, 'verification = hash of the next image + signature check with a public key whose hash is anchored in the previous stage', size=6.0, fill=C['ink'])
    label(s, 300, 109, 'anti-rollback: each image carries a security version; fuses or RPMB hold the minimum version allowed', size=6.0, fill=C['ink'])
    label(s, 10, 132, 'Microcontroller: the HSM checks the host flash before the host cores start', size=7, fill=C['ink'], anchor='start', weight=700)
    s.box(10, 144, 110, 58, 'HSM core', ['own ROM and flash,', 'keys never leave it'], kind='lock', size=5.6)
    s.box(150, 144, 120, 58, 'Bootloader (FBL)', ['MAC/signature', 'checked by HSM'], kind='wait', size=5.6)
    s.box(300, 144, 120, 58, 'Application', ['checked by HSM', '(at start or in', 'the background)'], kind='work', size=5.6)
    s.box(450, 144, 140, 58, 'On failure', ['host held in reset, or', 'keys locked: no SecOC,', 'no diagnostics unlock'], kind='bad', size=5.6)
    arrow(s, 120, 173, 150, 173, 'r', 1.1)
    arrow(s, 270, 173, 300, 173, 'r', 1.1)
    arrow(s, 420, 173, 450, 173, 'r', 1.0, dash='3 2')
    label(s, 300, 222, 'Secure boot decides what runs; it does not protect a running system. Debug ports, diagnostics and updates need their own locks.', size=6.0, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 7.2 OTA flow
@fig('ota')
def _():
    s = Svg(600, 262, 'f72', 'Over-the-air update flow from the OEM backend through the telematics unit and the vehicle update master to the ECUs')
    s.box(10, 30, 120, 76, 'OEM backend', ['campaign, eligibility', '(VIN, RXSWIN, versions)', 'signed packages', 'reports'], kind='lock', size=5.6)
    s.box(170, 30, 110, 76, 'Telematics unit', ['cellular link', 'download in the', 'background, resume'], kind='work', size=5.6)
    s.box(320, 30, 130, 76, 'Update master', ['V-UCM or OEM client', 'checks dependencies,', 'preconditions, consent', 'orchestrates install'], kind='run', size=5.6)
    arrow(s, 130, 60, 170, 60, 'k', 1.2, both=True)
    label(s, 150, 54, 'TLS', size=5.6, fill=C['ink'])
    arrow(s, 280, 60, 320, 60, 'k', 1.2)
    s.box(480, 18, 110, 40, 'HMI', ['driver consent,', 'progress'], kind='idle', size=5.6)
    arrow(s, 450, 50, 480, 40, 'a', 1.0, both=True)
    targets = [(40, 'SoC (camera ECU)', ['A/B slots, UCM,', 'install in background']), (190, 'Safety MCU', ['UDS flash via', 'the master']),
               (340, 'Zone ECUs (CAN)', ['UDS flash, dual-bank', 'or bootloader only']), (470, 'Infotainment', ['own A/B update', 'system'])]
    for x, t, rows in targets:
        s.box(x, 150, 120, 46, t, rows, kind='wait', size=5.6)
        arrow(s, 385, 106, x + 60, 150, 'm', 0.9)
    label(s, 300, 210, 'in-vehicle distribution: DoIP / SOME/IP over Ethernet, UDS over CAN through the gateway', size=6, fill=C['amber_d'])
    steps = ['1 campaign', '2 download + verify', '3 preconditions: parked, battery, consent', '4 install', '5 activate together', '6 verify, commit or roll back', '7 report']
    x = 10
    for t in steps:
        w = 8 + len(t) * 3.2
        s.rect(x, 222, w, 16, C['teal_bg'], C['teal'], rx=3)
        label(s, x + w / 2, 233, t, size=5.8, fill=C['teal_d'])
        x += w + 5
    label(s, 300, 255, 'UN R156: the OEM operates a certified software update management system and documents every update per vehicle type', size=5.8, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 7.3 A/B with rollback: sequence
@fig('abseq')
def _():
    s = Svg(600, 300, 'f73a', 'Sequence diagram of an A/B update with health check and rollback')
    xs = [('Update client', 70, 'run'), ('Slot B storage', 200, 'idle'), ('Bootloader', 330, 'wait'), ('New software in B', 460, 'work'), ('Health monitor', 560, 'ok')]
    for t, x, k in xs:
        w = 92 if x != 560 else 70
        s.box(x - w / 2, 8, w, 20, t, [], kind=k, size=6, tsize=6.4)
        s.line(x, 28, x, 294, C['line'], 0.8, dash='3 2')
    rows = [
        (40, 70, 200, 'k', 'write image (A keeps running)', False),
        (56, 200, 70, 't', 'read back, hash OK', True),
        (72, 70, 330, 'k', 'set target B, upgrade_available=1, bootcount=0', False),
        (92, 70, 70, 'a', 'wait for safe moment, reboot', False),
        (112, 330, 330, 'a', 'bootcount=1 (< limit), boot B', False),
        (128, 330, 460, 'k', 'verify signatures, start B', False),
        (148, 460, 560, 'k', 'alive within window', False),
    ]
    for y, x1, x2, c, t, dash in rows:
        if x1 == x2:
            s.rect(x1 - 3, y - 6, 6, 12, C['paper'], C['muted'], rx=1)
            label(s, x1 + 8, y + 2, t, size=5.8, fill=C['ink'], anchor='start')
        else:
            arrow(s, x1, y, x2 - (2 if x2 > x1 else -2), y, c, 0.9, dash='3 2' if dash else None)
            label(s, (x1 + x2) / 2, y - 3, t, size=5.8, fill=C['ink'])
    s.rect(14, 160, 572, 54, C['green_bg'], C['green'], rx=4)
    label(s, 22, 171, 'alt: healthy', size=6, fill=C['green_d'], anchor='start', weight=700)
    arrow(s, 560, 184, 72, 184, 'g', 0.9)
    label(s, 316, 181, 'health OK → commit: upgrade_available=0, bootcount=0; B is the good slot, A stays as fallback', size=5.8, fill=C['green_d'])
    arrow(s, 72, 202, 330, 202, 'g', 0.9)
    label(s, 200, 199, 'clear trial flags', size=5.8, fill=C['green_d'])
    s.rect(14, 220, 572, 70, C['red_bg'], C['red'], rx=4)
    label(s, 22, 231, 'alt: unhealthy or no boot', size=6, fill=C['red'], anchor='start', weight=700)
    arrow(s, 560, 244, 72, 244, 'r', 0.9)
    label(s, 316, 241, 'health failed → client sets target A and reboots', size=5.8, fill=C['red'])
    s.rect(327, 252, 6, 12, C['paper'], C['muted'], rx=1)
    label(s, 340, 261, 'or: B hangs, watchdog resets, bootcount reaches limit → bootloader boots A', size=5.8, fill=C['red'], anchor='start')
    s.rect(67, 274, 6, 12, C['paper'], C['muted'], rx=1)
    label(s, 80, 283, 'report failure with logs to the backend; campaign paused', size=5.8, fill=C['red'], anchor='start')
    return s.render()


FIGS['ab'] = dyn(600, 106, 'f73', 'A/B update state: two slots, the boot target and the bootloader environment, for a chosen failure', 'ab-dyn')


# ---------------------------------------------------------------- 8.2 DoIP
@fig('doip')
def _():
    s = Svg(600, 262, 'f82', 'DoIP message flow between a tester, the gateway acting as DoIP entity, an Ethernet ECU and a CAN ECU behind the gateway')
    xs = [('Tester 0x0E80', 70, 'work'), ('Gateway 0x1010 (DoIP entity)', 240, 'run'), ('Camera ECU 0x1A10 (Ethernet)', 410, 'wait'), ('Door ECU (CAN)', 545, 'idle')]
    for t, x, k in xs:
        w = 118 if x < 500 else 90
        s.box(x - w / 2, 8, w, 20, t, [], kind=k, size=6, tsize=6.2)
        s.line(x, 28, x, 256, C['line'], 0.8, dash='3 2')
    rows = [
        (44, 70, 240, 'k', 'UDP 0x0001 vehicle identification request', False),
        (60, 240, 70, 't', 'UDP 0x0004 announcement: VIN, logical address, EID', True),
        (80, 70, 240, 'k', 'TCP 13400 · 0x0005 routing activation (source 0x0E80)', False),
        (96, 240, 70, 't', '0x0006 response, code 0x10: routing activated', True),
        (116, 70, 240, 'k', '0x8001 diagnostic message 0E80→1A10: 22 F1 89', False),
        (132, 240, 70, 't', '0x8002 ack (gateway accepted it)', True),
        (132, 240, 410, 'k', 'forwarded (switch / routing)', False),
        (150, 410, 70, 't', '0x8001 1A10→0E80: 62 F1 89 "04.12.0"', True),
        (176, 70, 240, 'k', '0x8001 0E80→door ECU: 19 02 08', False),
        (192, 240, 545, 'k', 'ISO-TP on CAN: 03 19 02 08 …', False),
        (210, 545, 240, 't', 'ISO-TP: 10 0B 59 02 FF … (multi-frame)', True),
        (226, 240, 70, 't', '0x8001 response with the reassembled UDS message', True),
    ]
    for y, x1, x2, c, t, dash in rows:
        arrow(s, x1, y, x2 - (2 if x2 > x1 else -2), y, c, 0.9, dash='3 2' if dash else None)
        label(s, (x1 + x2) / 2, y - 3, t, size=5.6, fill=C['ink'] if c == 'k' else C['teal_d'])
    label(s, 300, 250, 'Header of every DoIP message: version 0x02 (2012) or 0x03 (2019), inverse version, payload type (2 bytes), payload length (4 bytes)', size=5.8, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 8.3 DCM and DEM
@fig('dcmdem')
def _():
    s = Svg(600, 238, 'f83', 'Inside a Classic ECU: the diagnostic communication manager with its session, dispatcher and processing layers, and the diagnostic event manager with debouncing, event memory and NvM')
    s.box(10, 20, 110, 40, 'CanTp / DoIP', ['transport, segments'], kind='idle', size=5.6)
    s.box(10, 76, 110, 40, 'PduR', ['routes diagnostic PDUs'], kind='idle', size=5.6)
    arrow(s, 65, 60, 65, 76, 'a', 0.9, both=True)
    group(s, 140, 10, 200, 150, 'Dcm', C['navy_bg'], C['ink'])
    s.box(150, 28, 180, 36, 'DSL: session layer', ['sessions, S3 timer, P2 and 0x78,', 'one request at a time'], kind='work', size=5.4)
    s.box(150, 70, 180, 36, 'DSD: dispatcher', ['service allowed in this session', 'and security level? else NRC'], kind='work', size=5.4)
    s.box(150, 112, 180, 40, 'DSP: processing', ['DIDs, RIDs, IO control, upload,', 'jump to bootloader, 0x19/0x14'], kind='work', size=5.4)
    arrow(s, 120, 96, 150, 46, 'a', 0.9, both=True)
    arrow(s, 240, 64, 240, 70, 'a', 0.8)
    arrow(s, 240, 106, 240, 112, 'a', 0.8)
    s.box(140, 178, 200, 44, 'SWCs and BSW', ['DID read/write callbacks via RTE,', 'routines, IO control'], kind='run', size=5.6)
    arrow(s, 240, 152, 240, 178, 't', 0.9, both=True)
    group(s, 370, 10, 220, 150, 'Dem', C['amber_bg'], C['amber'], tcol=C['amber_d'])
    s.box(380, 28, 200, 36, 'Event status and debouncing', ['counter or time based; FDC −128…+127'], kind='wait', size=5.4)
    s.box(380, 70, 200, 36, 'Event memory', ['DTC status bytes, snapshots, extended', 'data, occurrence and aging counters'], kind='wait', size=5.4)
    s.box(380, 112, 200, 40, 'Operation cycles, displacement', ['power, ignition, warm-up cycles;', 'priority when memory is full'], kind='wait', size=5.4)
    arrow(s, 480, 64, 480, 70, 'a', 0.8)
    arrow(s, 340, 132, 370, 88, 'k', 0.9, both=True)
    label(s, 356, 150, '0x19 / 0x14', size=5.4, fill=C['ink'])
    s.box(370, 178, 104, 44, 'Monitors', ['SWCs, BSW: report', 'pre-failed / passed'], kind='run', size=5.4)
    s.box(486, 178, 104, 44, 'NvM, FiM', ['store at shutdown;', 'inhibit functions'], kind='ok', size=5.4)
    arrow(s, 422, 178, 422, 152, 't', 0.9)
    arrow(s, 538, 160, 538, 178, 'g', 0.9, both=True)
    label(s, 300, 234, 'Diagnostic description (CDD/ODX) → generated Dcm/Dem configuration; the same description goes to the tester', size=5.8, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 9.2 DLT message layout
@fig('dltmsg')
def _():
    s = Svg(600, 200, 'f92', 'Bytes of one recorded DLT message: storage header, standard header, extended header and verbose payload')
    parts = [
        ('Storage header (file only), 16 B', '44 4C 54 01 | 4E 0A B5 69 | 4F 04 0B 00 | 43 41 4D 31',
         '"DLT"+0x01 · seconds · microseconds (logger clock) · ECU "CAM1"', 'idle'),
        ('Standard header, 16 B (big-endian)', '3D | 05 | 00 4D | 43 41 4D 31 | 00 00 00 00 | 00 02 3F 14',
         'HTYP 0x3D: extended hdr, ECU id, session id, timestamp, version 1 · counter 5 · length 77 · ECU · session · 14.7220 s', 'work'),
        ('Extended header, 10 B', '31 | 04 | 43 41 4D 53 | 4C 49 4E 4B',
         'MSIN 0x31: verbose, type log, level 3 = warn · 4 arguments · application "CAMS" · context "LINK"', 'run'),
        ('Payload, 51 B (verbose, little-endian)', '00 02 00 00 0F 00 "lock lost port\\0" | 41 00 00 00 01 | 00 02 00 00 0B 00 "crc errors\\0" | 43 00 00 00 25 00 00 00',
         'string (type 0x200, length 15) · uint8 = 1 · string · uint32 = 37', 'wait'),
    ]
    y = 12
    for t, hexs, expl, k in parts:
        f, st, tc = KIND[k]
        s.rect(10, y, 580, 42, f, st, rx=4)
        label(s, 18, y + 12, t, size=6.6, fill=tc, anchor='start', weight=700)
        label(s, 18, y + 24, hexs, size=5.8, fill=C['ink'], anchor='start', mono=True)
        label(s, 18, y + 35, expl, size=5.6, fill=C['muted'], anchor='start')
        y += 46
    return s.render()


# ---------------------------------------------------------------- 9.4 health supervision
@fig('health')
def _():
    s = Svg(600, 214, 'f94', 'Layers of supervision: application checkpoints, platform health management, internal watchdogs, the safety microcontroller and an external window watchdog')
    group(s, 10, 10, 330, 196, 'SoC', C['paper'], C['line'])
    s.box(20, 28, 150, 40, 'Applications', ['checkpoints: alive, deadline,', 'logical (order of steps)'], kind='run', size=5.4)
    s.box(180, 28, 150, 40, 'Health manager (PHM)', ['evaluates checkpoints,', 'decides recovery'], kind='work', size=5.4)
    arrow(s, 170, 48, 180, 48, 'k', 0.9)
    s.box(180, 84, 150, 40, 'State / execution mgmt', ['restart process, switch', 'function group, degrade'], kind='work', size=5.4)
    arrow(s, 255, 68, 255, 84, 'k', 0.9)
    s.box(20, 84, 150, 40, 'Watchdog daemon', ['serves the HW watchdog', 'only if PHM reports OK'], kind='wait', size=5.4)
    arrow(s, 180, 104, 170, 104, 'k', 0.9)
    s.box(20, 140, 150, 40, 'SoC hardware watchdog', ['timeout → SoC reset,', 'reset reason stored'], kind='bad', size=5.4)
    arrow(s, 95, 124, 95, 140, 'r', 0.9)
    s.box(180, 140, 150, 40, 'Heartbeat to the MCU', ['SPI/IPC message with', 'counter and status'], kind='wait', size=5.4)
    group(s, 360, 10, 230, 196, 'Safety MCU and power', C['paper'], C['line'])
    s.box(370, 28, 210, 46, 'SoC supervision (Classic SWC)', ['checks heartbeat timing and content;', 'on loss: safe state on the bus,', 'then power-cycle the SoC'], kind='run', size=5.4)
    arrow(s, 330, 160, 370, 56, 'm', 0.9)
    s.box(370, 88, 210, 40, 'WdgM (Classic)', ['alive/deadline/logical supervision', 'of the MCU tasks'], kind='work', size=5.4)
    s.box(370, 140, 210, 46, 'External window watchdog (SBC)', ['must be served neither too early nor', 'too late; can cut the MCU supply'], kind='bad', size=5.4)
    arrow(s, 475, 128, 475, 140, 'r', 0.9)
    return s.render()


# ---------------------------------------------------------------- 10.3 benches
@fig('benches')
def _():
    s = Svg(600, 176, 'f103', 'Three levels of test setup: desk bench, hardware-in-the-loop rack and vehicle')
    cols = [
        ('Desk bench', 'work', ['ECU + lab power supply', 'CAN/Ethernet interface', 'CANoe: restbus + diagnostics', '1–4 real cameras or a', 'video injection box',
                                'debugger, DLT viewer'], 'one developer, minutes'),
        ('HIL rack', 'run', ['real-time simulator: vehicle,', 'restbus, programmable supply', 'camera injection synchronised', 'to the simulated scene',
                             'fault injection: open, short,', 'voltage drops, bus errors'], 'automated, every night'),
        ('Vehicle', 'ok', ['the real car, real optics,', 'real EMC and temperature', 'data logger records bus,', 'camera and DLT in sync',
                           'drives, climate, endurance', 'campaigns'], 'weeks, expensive, realistic'),
    ]
    w = 186
    for i, (t, k, rows, foot) in enumerate(cols):
        x = 10 + i * (w + 11)
        f, st, tc = KIND[k]
        s.rect(x, 10, w, 138, f, st, rx=5)
        label(s, x + w / 2, 26, t, size=7.4, fill=tc, weight=700)
        for j, r in enumerate(rows):
            label(s, x + 10, 46 + j * 15, r, size=6.0, fill=C['ink'], anchor='start')
        label(s, x + w / 2, 140, foot, size=6.0, fill=tc, italic=True)
        if i:
            arrow(s, x - 10, 80, x - 1, 80, 'k', 1.1)
    label(s, 300, 166, 'Same test cases, same diagnostic description, same DLT catalogue at all three levels: a failure found on the HIL can be replayed on the desk.', size=6.0, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 11.1 debug access
@fig('debug')
def _():
    s = Svg(600, 232, 'f111', 'Debug and trace access: a probe on the JTAG or SWD port and a trace port, with CoreSight components inside the SoC and the debug access of the microcontroller')
    s.box(10, 80, 100, 74, 'Debug probe', ['e.g. TRACE32,', 'J-Link, iSYSTEM;', 'USB/Ethernet to PC'], kind='work', size=5.6)
    group(s, 150, 10, 300, 212, 'SoC (Arm CoreSight)', C['paper'], C['line'])
    for i in range(3):
        s.box(162 + i * 94, 28, 84, 36, f'Core {i}', ['+ ETM (instr. trace)'], kind='run', size=5.4)
    s.box(162, 84, 120, 30, 'Debug access port (DAP)', ['run control, memory'], kind='wait', size=5.4)
    s.box(300, 84, 140, 30, 'STM / ITM', ['software instrumentation'], kind='idle', size=5.4)
    s.box(162, 130, 120, 30, 'TPIU / high-speed port', ['off-chip trace'], kind='idle', size=5.4)
    s.box(300, 130, 140, 30, 'Funnel → ETF / ETR', ['buffer on chip or in DDR'], kind='idle', size=5.4)
    s.box(162, 178, 278, 34, 'Debug authentication', ['fuses: debug off in production; unlock with a signed challenge'], kind='bad', size=5.4)
    for i in range(3):
        s.path(f'M {204 + i * 94} 64 L {204 + i * 94} 72 L 446 72 L 446 140 L 440 140', C['muted'], 0.6)
    s.line(446, 140, 441, 140, C['muted'], 0.6, arrow='a')
    arrow(s, 370, 114, 370, 130, 'a', 0.8)
    arrow(s, 300, 145, 282, 145, 'a', 0.8)
    arrow(s, 110, 99, 162, 99, 'k', 1.2, both=True)
    label(s, 136, 94, 'JTAG / SWD', size=5.6, fill=C['ink'])
    arrow(s, 162, 145, 111, 145, 't', 1.2)
    label(s, 136, 140, 'trace', size=5.6, fill=C['teal_d'])
    group(s, 470, 10, 120, 140, 'MCU (e.g. TriCore)', C['paper'], C['line'])
    s.box(478, 28, 104, 34, 'DAP / JTAG', ['run control, flash'], kind='wait', size=5.4)
    s.box(478, 68, 104, 34, 'MCDS / trace', ['on-chip trace', 'of cores and buses'], kind='idle', size=5.4)
    s.box(478, 108, 104, 34, 'Lock', ['password or', 'challenge-response'], kind='bad', size=5.4)
    return s.render()


# ---------------------------------------------------------------- 12.2 leak (interactive)
FIGS['leak'] = dyn(600, 162, 'f122', 'Resident memory of a process sampled once a minute during a soak test, with a fitted trend line', 'leak-dyn')


# ---------------------------------------------------------------- 13.1 integration calendar
@fig('calendar')
def _():
    s = Svg(600, 300, 'f131', 'A typical integration calendar: release train over sample phases and the weekly integration cycle')
    label(s, 10, 14, 'Project level: a release train every 4 weeks, aligned with the OEM integration steps', size=7, fill=C['ink'], anchor='start', weight=700)
    x0, x1 = 40, 590
    months = 18
    X = lambda m: x0 + m / months * (x1 - x0)
    phases = [(0, 6, 'B-sample software', 'work'), (6, 13, 'C-sample software', 'run'), (13, 16, 'release candidates, PPAP', 'wait'),
              (16, 18, 'SOP, then SOP+n', 'ok')]
    for a, b, t, k in phases:
        s.box(X(a), 24, X(b) - X(a) - 2, 18, None, [t], kind=k, size=5.8)
    for m in range(0, months + 1):
        s.line(X(m), 46, X(m), 50, C['muted'], 0.6)
        if m % 3 == 0:
            label(s, X(m), 58, f'M{m}', size=5.6)
    for m in range(0, months + 1):
        s.circle(X(m), 70, 3, C['teal_bg'], C['teal'], 0.9)
    label(s, x0 - 4, 73, 'releases', size=5.6, anchor='end')
    for m, t in [(5.5, 'feature freeze B'), (12.5, 'feature freeze C'), (15.5, 'code freeze')]:
        s.line(X(m), 22, X(m), 80, C['red'], 1.0, dash='3 2')
        label(s, X(m), 88, t, size=5.6, fill=C['red'])
    label(s, 10, 112, 'One cycle of the integration team (repeats weekly; the 4-week release adds a stabilisation week)', size=7, fill=C['ink'], anchor='start', weight=700)
    days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']
    lanes = [('Component teams', 'run'), ('Integration', 'work'), ('Test / HIL', 'wait'), ('Release / customer', 'ok')]
    for j, (t, k) in enumerate(lanes):
        label(s, 96, 146 + j * 34, t, size=6.2, fill=C['ink'], anchor='end', weight=700)
    dw = 96
    for i, d in enumerate(days):
        label(s, 110 + i * dw + dw / 2, 128, d, size=6.4, fill=C['ink'], weight=700)
        s.line(110 + i * dw, 132, 110 + i * dw, 270, C['line'], 0.6, dash='2 2')
    items = [
        (0, 0, 0.6, 'drops by noon', 'run'), (0, 3, 1.0, 'fix integration findings', 'run'),
        (1, 0.6, 0.6, 'merge, build', 'work'), (1, 1.2, 0.9, 'triage, bisect', 'work'), (1, 3.0, 0.6, 'tag RC', 'work'),
        (2, 1.0, 2.0, 'HIL regression (nights), bench', 'wait'), (2, 3.6, 1.0, 'RC tests, vehicle', 'wait'),
        (3, 2.0, 1.0, 'status, known issues', 'ok'), (3, 4.4, 0.6, 'deliver', 'ok'),
    ]
    for lane, start, dur, t, k in items:
        x = 110 + start * dw
        s.box(x + 1, 136 + lane * 34, dur * dw - 2, 24, None, [t], kind=k, size=5.6)
    label(s, 300, 290, 'Integration is a heartbeat: fixed delivery deadlines, a known build time, a known test window, and a release that leaves on the same day every cycle.', size=6, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 14.1 after-sales loop
@fig('aftersales')
def _():
    s = Svg(600, 236, 'f141', 'The after-sales loop from a customer complaint through the workshop, part analysis and root cause to a fix delivered over the air or in the workshop')
    nodes = [
        (20, 20, 'Customer complaint', ['"rear camera black', 'on cold mornings"'], 'idle'),
        (170, 20, 'Workshop', ['tester reads DTCs,', 'snapshots, versions;', 'guided fault finding'], 'work'),
        (330, 20, 'Repair', ['reflash to latest,', 'or replace the ECU', '(code, calibrate)'], 'work'),
        (470, 20, 'Returned part', ['supplier analysis;', '"no fault found"', 'is common'], 'wait'),
        (470, 140, 'Root cause (8D)', ['reproduce: climate', 'chamber, logs, trace'], 'bad'),
        (330, 140, 'Fix and release', ['regression, sign-off,', 'R156 impact check'], 'run'),
        (170, 140, 'Delivery', ['OTA campaign or', 'workshop action'], 'ok'),
        (20, 140, 'Field monitoring', ['DTC statistics from', 'the fleet, warranty data'], 'ok'),
    ]
    for x, y, t, rows, k in nodes:
        s.box(x, y, 120, 64, t, rows, kind=k, size=5.6)
    for a, b in [((140, 52), (170, 52)), ((290, 52), (330, 52)), ((450, 52), (470, 52)), ((530, 84), (530, 140)),
                 ((470, 172), (450, 172)), ((330, 172), (290, 172)), ((170, 172), (140, 172)), ((80, 140), (80, 84))]:
        arrow(s, a[0], a[1], b[0], b[1], 'k', 1.0)
    label(s, 300, 226, 'The quality of each step depends on what the release put into the ECU years earlier: DTCs, snapshots, logs, version DIDs.', size=6, fill=C['ink'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
