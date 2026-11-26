"""Figures for ch/autosar.html (inline SVG). Run through tools/write/assemble.py.

The interactive figures (consistency, sdtime) are SVGs with an empty <g id="...-dyn"> filled by interactive.js;
the same JS model runs in node (experiments/check_interactive.js) to check the numbers quoted in the text.
"""
from pathlib import Path

from svglib import Svg, Timeline, C, KIND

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
    """Small numbered circle pointing to a chapter."""
    s.circle(x, y, 6.5, C['paper'], C['red'], 1.0)
    label(s, x, y + 2.3, str(n), size=6.4, fill=C['red'], weight=700)


def group(s, x, y, w, h, title, fill=C['grey_bg'], stroke=C['line'], tsize=6.8, tcol=C['ink']):
    s.rect(x, y, w, h, fill, stroke, sw=0.9, rx=5)
    label(s, x + 7, y + 11, title, size=tsize, anchor='start', weight=700, fill=tcol)


def hl(s, x, y, w, h):
    s.raw(f'<rect class="hl" x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" stroke="{C["red"]}" stroke-width="1.6"/>')


# ---------------------------------------------------------------- 1.4 running example
@fig('example')
def _():
    s = Svg(600, 236, 'f11', 'The running example: gear signal from the transmission controller through a Classic ECU to Adaptive '
            'applications and a Linux application')
    s.box(10, 70, 92, 46, 'Transmission ECU', ['measures gear', 'sends every 20 ms'], kind='idle', size=5.8)
    arrow(s, 102, 93, 146, 93, 'm', 1.6)
    label(s, 124, 87, 'CAN FD', size=5.8, fill=C['amber_d'], weight=700)
    # Classic ECU
    group(s, 146, 18, 150, 200, 'Safety MCU · Classic AUTOSAR', C['amber_bg'], C['amber'], tcol=C['amber_d'])
    s.box(158, 34, 126, 34, 'RearViewManager SWC', ['ports, runnables'], kind='work', size=5.6)
    chip(s, 288, 36, 3)
    s.box(158, 76, 126, 30, 'RTE (generated) + OS', ['tasks, events, buffers'], kind='work', size=5.6)
    chip(s, 288, 78, 4)
    chip(s, 288, 96, 5)
    s.box(158, 114, 126, 40, 'BSW: COM, PduR, CanIf', ['MCAL CAN driver', 'link to the SoC'], kind='work', size=5.6)
    chip(s, 288, 116, 6)
    s.box(158, 162, 126, 44, 'Configured from ARXML', ['ECU extract, BSW config,', 'generated code'], kind='idle', size=5.6)
    chip(s, 288, 164, 7)
    arrow(s, 296, 70, 334, 70, 't', 1.6)
    label(s, 315, 64, 'SPI / Eth', size=5.6, fill=C['teal_d'], weight=700)
    # SoC
    group(s, 334, 18, 256, 200, 'System-on-chip', C['grey_bg'], C['line'])
    group(s, 344, 32, 150, 140, 'VM 1 · QNX + Adaptive', C['teal_bg'], C['teal'], tsize=6.2, tcol=C['teal_d'])
    s.box(352, 48, 134, 26, 'EM · SM · PHM', ['start, states, supervision'], kind='work', size=5.4)
    chip(s, 490, 50, 8)
    s.box(352, 80, 134, 34, 'RearView app (skeleton)', ['offers RearViewService', 'manifests bind it'], kind='work', size=5.4)
    chip(s, 490, 82, 9)
    chip(s, 490, 100, 11)
    s.box(352, 120, 134, 26, 'Display app (proxy)', ['subscribes'], kind='work', size=5.4)
    s.box(352, 150, 134, 16, 'ara::com · SOME/IP · IPC', [], kind='idle', size=5.4)
    group(s, 500, 32, 82, 140, 'VM 2 · Linux', C['violet_bg'], C['violet'], tsize=6.2, tcol=C['violet'])
    s.box(506, 60, 70, 52, 'Navigation', ['non-AUTOSAR,', 'vsomeip client'], kind='lock', size=5.2)
    chip(s, 541, 124, 12)
    arrow(s, 486, 158, 541, 112, 'k', 0.9, dash='3 2')
    s.rect(344, 178, 238, 16, C['navy_bg'], C['ink'], rx=3)
    label(s, 463, 189, 'Hypervisor (static partitioning of cores, memory, devices)', size=5.6, fill=C['ink'], weight=600)
    chip(s, 576, 202, 13)
    label(s, 300, 230, 'Numbers in red circles: the chapter that explains the step', size=5.8, fill=C['red'])
    return s.render()


# ---------------------------------------------------------------- 3.1 SWC anatomy
@fig('swc')
def _():
    s = Svg(600, 224, 'f31', 'Anatomy of the RearViewManager software component: ports, runnables, RTE events and port access')
    group(s, 150, 22, 300, 168, 'RearViewManager · ApplicationSwComponentType', C['paper'], C['ink'])
    label(s, 158, 44, 'internal behaviour', size=5.8, anchor='start', italic=True)
    ports = [('R', 'Gear', 70), ('R', 'VehicleSpeed', 132)]
    for kind, name, y in ports:
        s.rect(143, y - 6, 14, 12, C['teal_bg'], C['teal'], rx=1.5)
        label(s, 150, y + 2, kind, size=6, fill=C['teal_d'], weight=700)
        label(s, 138, y - 9, name, size=6.2, anchor='end', fill=C['ink'], weight=600)
        label(s, 138, y + 1, 'Gear_I · last-is-best' if name == 'Gear' else 'VehicleSpeed_I', size=5.4, anchor='end')
        label(s, 138, y + 9, 'alive timeout, init value' if name == 'Gear' else 'init 0xFFFF (invalid)', size=5.4, anchor='end')
    s.rect(443, 94, 14, 12, C['amber_bg'], C['amber'], rx=1.5)
    label(s, 450, 102, 'P', size=6, fill=C['amber_d'], weight=700)
    label(s, 462, 91, 'RearViewReq', size=6.2, anchor='start', fill=C['ink'], weight=600)
    label(s, 462, 101, 'RearViewReq_I', size=5.4, anchor='start')
    label(s, 462, 109, 'to the SoC link', size=5.4, anchor='start')
    runs = [('RearViewManager_Init', 'InitEvent', 52), ('RearViewManager_OnGear', 'DataReceivedEvent (Gear)', 92),
            ('RearViewManager_Run', 'TimingEvent 20 ms', 132)]
    for name, ev, y in runs:
        s.box(270, y, 130, 24, name, [], kind='run', size=5.8, tsize=6.0)
        s.rect(180, y + 6, 82, 12, C['amber_bg'], C['amber'], rx=6)
        label(s, 221, y + 14.5, ev, size=5.2, fill=C['amber_d'], weight=600)
        arrow(s, 262, y + 12, 270, y + 12, 'm', 0.9)
    # port access lines
    for y0, y1 in [(70, 104), (70, 144), (132, 144)]:
        s.path(f'M157,{y0} C200,{y0} 230,{y1} 270,{y1}', C['teal'], 0.7, dash='2 2')
    for y0 in (64, 104, 144):
        s.path(f'M400,{y0} C420,{y0} 425,100 443,100', C['amber'], 0.7, dash='2 2')
    label(s, 300, 172, 'per-instance memory: last decision · exclusive areas: none · multiple instantiation: no', size=5.6)
    s.rect(150, 196, 300, 16, C['navy_bg'], C['ink'], rx=3)
    label(s, 300, 207, 'RTE: implements the ports, calls the runnables from OS tasks', size=5.8, fill=C['ink'], weight=600)
    label(s, 70, 196, 'dashed: which runnable', size=5.4)
    label(s, 70, 204, 'accesses which port', size=5.4)
    return s.render()


# ---------------------------------------------------------------- 4.1 consistency (interactive)
@fig('consistency')
def _():
    s = Svg(600, 150, 'f41', 'Explicit versus implicit RTE communication: two reads of the vehicle speed in a preempted task',
            svg_id='cons-svg')
    s.raw('<g id="cons-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 5.1 task states
@fig('taskstates')
def _():
    s = Svg(600, 210, 'f51', 'OSEK task states and a short scheduling trace')
    st = {'suspended': (60, 105), 'ready': (160, 45), 'running': (260, 105), 'waiting': (160, 165)}
    for k, (x, y) in st.items():
        kind = {'suspended': 'idle', 'ready': 'wait', 'running': 'run', 'waiting': 'lock'}[k]
        s.box(x - 36, y - 13, 72, 26, k, [], kind=kind, size=6.4, tsize=6.8, rx=12)
    arrow(s, 76, 92, 128, 58, 'k')
    label(s, 88, 70, 'activate', size=5.8, anchor='end', fill=C['ink'])
    arrow(s, 190, 58, 244, 92, 'k')
    label(s, 228, 68, 'start', size=5.8, anchor='start', fill=C['ink'])
    s.path('M240,92 C220,72 206,66 196,62', C['amber'], 0.9, arrow='m')
    label(s, 214, 86, 'preempt', size=5.8, fill=C['amber_d'])
    arrow(s, 224, 110, 96, 110, 'k')
    label(s, 160, 106, 'terminate', size=5.8, fill=C['ink'])
    arrow(s, 246, 118, 192, 156, 'm')
    label(s, 236, 146, 'wait (extended only)', size=5.6, anchor='start', fill=C['violet'])
    arrow(s, 150, 152, 150, 59, 'k', dash='3 2')
    label(s, 146, 132, 'release:', size=5.6, anchor='end', fill=C['ink'])
    label(s, 146, 140, 'SetEvent', size=5.6, anchor='end', fill=C['ink'])
    label(s, 160, 198, 'basic tasks: 3 states · extended tasks: 4 states', size=6, fill=C['ink'], weight=600)
    # trace
    s.rect(318, 8, 276, 196, C['paper'], C['line'], rx=4)
    label(s, 326, 20, 'Trace (priority: High 10 > Ext 5 > Low 1)', size=6.2, anchor='start', fill=C['ink'], weight=700)
    tl = Timeline(s, ['ISR (cat 2)', 'Task_High', 'Task_Ext', 'Task_Low'], x0=372, y0=30, lane_h=22, gap=10, t0=0, t1=8, x1=586)
    tl.seg(2, 0, 1, 'run', 'run', size=5.6)
    tl.seg(2, 1, 5, 'waiting', 'lock', size=5.6)
    tl.seg(3, 1, 3, 'run', 'run', size=5.6)
    tl.seg(0, 3, 3.3, '', 'bad')
    tl.seg(1, 3.3, 5, 'run', 'run', size=5.6)
    tl.seg(3, 3, 6, 'ready (preempted)', 'wait', size=5.4)
    tl.seg(2, 4.5, 5, '', 'wait')
    tl.seg(2, 5, 6, 'run', 'run', size=5.6)
    tl.seg(3, 6, 7.5, 'run', 'run', size=5.6)
    tl.arrow(0, 3.3, 1, 3.3, 'r')
    label(s, tl.x(3.3) + 3, tl.y(0) + 30, 'ActivateTask', size=5.2, anchor='start', fill=C['red'])
    tl.arrow(1, 4.5, 2, 4.5, 't')
    label(s, tl.x(4.5) + 3, tl.y(1) + 30, 'SetEvent', size=5.2, anchor='start', fill=C['teal_d'])
    tl.axis([0, 2, 4, 6, 8], ' ms')
    return s.render()


# ---------------------------------------------------------------- 5.2 schedule table
@fig('schedtable')
def _():
    s = Svg(600, 176, 'f52', 'A 10 ms schedule table with expiry points activating 1, 5 and 10 ms tasks at offsets')
    tl = Timeline(s, ['Task_1ms', 'Task_5ms', 'Task_10ms'], x0=70, y0=40, lane_h=20, gap=10, t0=0, t1=20, x1=588)
    for k in range(20):
        tl.seg(0, k, k + 0.25, '', 'run')
    for k in (0, 5, 10, 15):
        tl.seg(1, k + 0.25, k + 1.05, '5', 'work', size=5.4)
    for base in (0, 10):
        tl.seg(2, base + 2.25, base + 3, '', 'ok')
        tl.seg(2, base + 3, base + 3.25, '', 'wait')
        tl.seg(2, base + 3.25, base + 4, '', 'ok')
        tl.seg(2, base + 4, base + 4.25, '', 'wait')
        tl.seg(2, base + 4.25, base + 4.9, '', 'ok')
    for k in range(20):
        x = tl.x(k)
        acts = ['1']
        if k % 5 == 0:
            acts.append('5')
        if k % 10 == 2:
            acts.append('10')
        s.line(x, 28, x, 36, C['ink'] if len(acts) > 1 else C['line'], 0.8)
        if len(acts) > 1:
            label(s, x + 1, 25, 'EP' + str(k % 10) + ': T' + ',T'.join(acts), size=5.2, fill=C['ink'], anchor='start')
    s.rect(tl.x(0), 12, tl.x(10) - tl.x(0), 6, C['teal_bg'], C['teal'], rx=2)
    s.rect(tl.x(10), 12, tl.x(20) - tl.x(10), 6, C['teal_bg'], C['teal'], rx=2)
    label(s, tl.x(5), 10, 'schedule table round 1 (period 10 ms)', size=5.6, fill=C['teal_d'])
    label(s, tl.x(15), 10, 'round 2', size=5.6, fill=C['teal_d'])
    tl.axis([0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20], ' ms')
    label(s, 330, 170, 'green: Task_10ms runs from offset 2 ms; amber: preempted by Task_1ms', size=5.8)
    return s.render()


# ---------------------------------------------------------------- 6.1 BSW module map
@fig('bswmap')
def _():
    s = Svg(600, 262, 'f61', 'Classic basic software modules by layer and stack')
    rows = {'svc': (66, 62), 'abs': (132, 40), 'mcal': (176, 40)}
    s.rect(10, 8, 580, 20, C['grey_bg'], C['line'], rx=3)
    label(s, 300, 21, 'Application software components (SWCs)', size=6.4, fill=C['ink'], weight=600)
    s.rect(10, 34, 580, 22, C['navy_bg'], C['ink'], rx=3)
    label(s, 300, 48, 'RTE (generated per ECU)  ·  SchM (BSW scheduler)', size=6.6, fill=C['ink'], weight=700)
    for key, lab in (('svc', 'Services'), ('abs', 'ECU abstraction'), ('mcal', 'MCAL')):
        y, h = rows[key]
        label(s, 12, y + h / 2 + 2, lab, size=5.8, anchor='start', weight=700, fill=C['ink'])
    cols = [
        ('System', 62, 100, ['OS · EcuM · BswM', 'WdgM · StbM · Det'], ['WdgIf'], ['Mcu · Gpt · Wdg']),
        ('Memory', 166, 68, ['NvM'], ['MemIf · Fee · Ea'], ['Fls · Eep']),
        ('Crypto', 238, 62, ['Csm · KeyM'], ['CryIf'], ['Crypto driver', '(HSM)']),
        ('Diagnostics', 304, 62, ['Dcm · Dem', 'FiM'], None, None),
        ('Communication', 370, 150, ['Com · PduR · CanTp · ComM', 'CanNm · SecOC · Sd', 'SoAd · TcpIp · SomeIpTp'],
         ['CanIf · LinIf · FrIf · EthIf', 'CanTrcv · EthTrcv'], ['Can · Lin · Fr · Eth · Spi']),
        ('I/O', 524, 0, None, None, None),
    ]
    for name, x, w, svc, ab, mc in cols:
        if not w:
            continue
        label(s, x + w / 2, 64, name, size=6, fill=C['muted'], weight=700)
        if svc:
            s.box(x, 68, w, 56, None, svc, kind='run', size=5.8)
        if ab:
            s.box(x, 132, w, 40, None, ab, kind='work', size=5.8)
        if mc:
            s.box(x, 176, w, 40, None, mc, kind='wait', size=5.8)
    # I/O hardware abstraction spans services and abstraction
    label(s, 551, 64, 'I/O', size=6, fill=C['muted'], weight=700)
    s.box(526, 68, 50, 104, None, ['IoHwAb'], kind='work', size=5.8)
    s.box(526, 176, 50, 40, None, ['Adc · Dio', 'Pwm · Icu', 'Port'], kind='wait', size=5.4)
    # Diagnostics only in services; CDD column
    s.box(304, 132, 62, 84, None, ['(uses COM', 'and memory', 'stacks)'], kind='idle', size=5.4)
    s.rect(10, 222, 580, 18, '#e8ebef', C['line'], rx=3)
    label(s, 300, 234, 'Microcontroller: CPU cores, MPU, CAN/LIN/Ethernet controllers, ADC, timers, flash, HSM', size=6, fill=C['ink'])
    s.rect(62, 246, 528, 12, C['violet_bg'], C['violet'], rx=3)
    label(s, 326, 255, 'Complex device drivers: may span from the RTE down to the hardware (e.g. injection timing, motor control)',
          size=5.6, fill=C['violet'], weight=600)
    return s.render()


# ---------------------------------------------------------------- 6.3 signal path stepper
@fig('sigstack')
def _():
    s = Svg(600, 252, 'f62', 'A received CAN frame passing through CAN driver, CanIf, PduR, COM and RTE into a runnable',
            svg_id='sigstack', cls='g-dim')
    s.raw('<style>#sigstack [data-step]:not(.on) .hl{opacity:0}</style>')
    label(s, 80, 12, 'Module', size=6.4, fill=C['ink'], weight=700)
    label(s, 300, 12, 'What is called / what happens', size=6.4, fill=C['ink'], weight=700)
    label(s, 520, 12, 'Context', size=6.4, fill=C['ink'], weight=700)
    rows = [
        ('CAN controller (HW)', 'frame stored in a receive message buffer; RX interrupt', 'hardware', 'idle'),
        ('Can (MCAL driver)', 'ISR reads buffer -> CanIf_RxIndication(Mailbox, &PduInfo)', 'category 2 ISR', 'wait'),
        ('CanIf', 'ID -> L-PDU, length check -> PduR_CanIfRxIndication(Id, &PduInfo)', 'ISR', 'work'),
        ('PduR', 'routing table -> Com_RxIndication (or CanTp, or gateway)', 'ISR', 'work'),
        ('Com', 'copy I-PDU; unpack signals, checks, deadline, E2E -> Rte_COMCbk_GearPos()',
         'ISR (immediate) or Com_MainFunctionRx', 'run'),
        ('RTE', 'update buffer; DataReceivedEvent -> SetEvent / ActivateTask', 'callback context', 'work'),
        ('RearViewManager_OnGear', 'Rte_Read_Gear_Gear(&gear) returns RTE_E_OK + value', 'application task', 'ok'),
    ]
    y0, h, gap = 214, 24, 6
    for i, (mod, call, ctx, kind) in enumerate(rows):
        y = y0 - i * (h + gap)
        s.box(14, y, 132, h, None, [mod], kind=kind, size=6.0)
        label(s, 300, y + 15, call, size=5.8, fill=C['ink'], mono=True)
        label(s, 520, y + 15, ctx, size=5.8, fill=C['muted'])
        if i:
            arrow(s, 80, y + h + gap, 80, y + h, 'a', 0.9)
    for i in range(len(rows)):
        y = y0 - i * (h + gap)
        s.g(i + 1)
        hl(s, 10, y - 3, 582, h + 6)
        s.end()
    return s.render()


# ---------------------------------------------------------------- 7.1 workflow
@fig('workflow')
def _():
    s = Svg(600, 250, 'f71', 'The Classic AUTOSAR methodology as a flow of files between OEM, function developers, vendors and supplier')
    # legend
    leg = [('OEM', 'work'), ('function developers', 'run'), ('BSW / MCAL vendors', 'wait'), ('ECU supplier', 'ok')]
    x = 14
    for t, k in leg:
        f_, st, tc = KIND[k]
        s.rect(x, 8, 10, 8, f_, st, rx=1.5)
        label(s, x + 14, 15, t, size=5.8, anchor='start', fill=C['ink'])
        x += 24 + len(t) * 3.4
    s.box(10, 30, 110, 40, 'E/E architecture tool', ['networks, ECUs,', 'frames, signals'], kind='work', size=5.6)
    s.box(140, 30, 110, 40, 'System description', ['.arxml (whole vehicle)'], kind='work', size=5.6)
    s.box(270, 30, 110, 40, 'ECU extract', ['+ diagnostic extract', 'for one ECU'], kind='work', size=5.6)
    arrow(s, 120, 50, 140, 50, 'k')
    arrow(s, 250, 50, 270, 50, 'k')
    s.box(10, 90, 110, 40, 'Simulink / SWC editor', ['function models'], kind='run', size=5.6)
    s.box(140, 90, 110, 40, 'SWC descriptions', ['.arxml + C code'], kind='run', size=5.6)
    arrow(s, 120, 110, 140, 110, 'k')
    arrow(s, 195, 90, 195, 70, 'k')
    label(s, 199, 82, 'mapped into the system', size=5.2, anchor='start')
    s.box(10, 160, 240, 46, 'BSW and MCAL deliveries', ['module definitions (BSWMD, EcucDefs), static code,',
                                                     'generators, configuration plug-ins'], kind='wait', size=5.6)
    # supplier
    group(s, 280, 84, 310, 160, '', C['green_bg'], C['green'], tcol=C['green_d'])
    label(s, 586, 238, 'ECU supplier: configuration, generation, build', size=6.4, anchor='end', weight=700, fill=C['green_d'])
    s.box(292, 100, 136, 52, 'ECU configuration tool', ['import extract, map SWCs and', 'runnables to tasks and cores,',
                                                       'configure BSW (EcucValues)'], kind='ok', size=5.4)
    s.box(444, 100, 136, 52, 'Generators', ['RTE + SchM, OS, COM, PduR,', 'CanIf, NvM, Dem … (.c / .h)'], kind='ok', size=5.4)
    s.box(292, 172, 136, 48, 'Compiler and linker', ['generated + static BSW + MCAL', '+ application code'], kind='ok', size=5.4)
    s.box(444, 172, 136, 48, 'Image (.hex) + A2L', ['flash, measure, calibrate'], kind='ok', size=5.4)
    arrow(s, 325, 70, 340, 100, 'k')
    arrow(s, 250, 120, 292, 120, 'k')
    arrow(s, 250, 183, 292, 135, 'm')
    arrow(s, 428, 126, 444, 126, 'g')
    arrow(s, 512, 152, 360, 172, 'g')
    arrow(s, 428, 196, 444, 196, 'g')
    s.path('M250,198 C265,205 275,205 292,200', C['amber'], 1.0, arrow='m')
    label(s, 140, 228, 'every arrow is a file exchange or a generator run: version it, diff it, automate it', size=5.8, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 8.1 Adaptive clusters
@fig('apclusters')
def _():
    s = Svg(600, 290, 'f81', 'Functional clusters of the Adaptive Platform grouped as in the AUTOSAR R25-11 software architecture')
    for i, t in enumerate(['Rear view', 'Perception', 'Display', 'Diagnostics app']):
        s.box(20 + i * 120, 8, 108, 20, None, [t], kind='run', size=6)
    s.box(500, 8, 88, 20, None, ['non-AUTOSAR app'], kind='lock', size=5.8)
    s.rect(10, 34, 580, 14, C['navy_bg'], C['ink'], rx=3)
    label(s, 300, 44, 'ara:: C++ APIs (Adaptive applications use PSE51 + C++ standard library)', size=6, fill=C['ink'], weight=600)
    groups = [
        ('Runtime', [('Execution Management', 'exec'), ('State Management', 'sm'), ('Log and Trace', 'log'),
                     ('Core', 'core'), ('OS Interface', '')]),
        ('Communication', [('Communication Mgmt', 'com'), ('Raw Data Stream', 'rds · R23-11'), ('Network Mgmt', 'nm'),
                           ('Time Synchronization', 'tsync'), ('Automotive API Gateway', 'R24-11')]),
        ('Storage', [('Persistency', 'per'), ('Remote Persistency', 'R25-11')]),
        ('Security', [('Cryptography', 'crypto'), ('IDS Manager', 'idsm · R21-11'), ('Firewall', 'fw · R22-11')]),
        ('Safety', [('Platform Health Mgmt', 'phm'), ('Safe HW Acceleration', 'shwa · R25-11')]),
        ('Configuration', [('Update and Config Mgmt', 'ucm'), ('Vehicle UCM', 'vucm · R23-11')]),
        ('Diagnostics', [('Diagnostic Mgmt', 'diag · UDS, SOVD')]),
    ]
    pos = [(10, 54), (157, 54), (304, 54), (451, 54), (10, 160), (157, 160), (304, 160)]
    for (gname, items), (x, y) in zip(groups, pos):
        group(s, x, y, 139, 100, gname, C['teal_bg'], C['teal'], tsize=6.4, tcol=C['teal_d'])
        for j, (n, ns) in enumerate(items):
            yy = y + 16 + j * 16.5
            new = 'R2' in ns
            s.rect(x + 6, yy, 127, 14, C['paper'], C['amber'] if new else C['line'], sw=0.9 if new else 0.8, rx=2.5)
            label(s, x + 10, yy + 9.6, n, size=5.7, anchor='start', fill=C['ink'], weight=600)
            if ns:
                label(s, x + 129, yy + 9.6, ns, size=5.0, anchor='end', fill=C['amber_d'] if new else C['muted'], mono=not new)
    group(s, 451, 160, 139, 100, 'Removed', C['grey_bg'], C['line'], tsize=6.4, tcol=C['muted'])
    for j, t in enumerate(['Signal to Service · R19-11', '→ part of com bindings', 'RESTful comm. · R21-11',
                           'Identity and Access Mgmt', '· R23-11 → per interface']):
        label(s, 459, 182 + j * 14, t, size=5.6, anchor='start', fill=C['muted'])
    s.rect(10, 266, 580, 18, '#e8ebef', C['line'], rx=3)
    label(s, 300, 278, 'POSIX operating system (QNX, Linux, PikeOS, INTEGRITY …) on a machine: SoC or virtual machine',
          size=6, fill=C['ink'], weight=600)
    return s.render()


# ---------------------------------------------------------------- 8.3 start-up sequence (stepper)
@fig('apstartup')
def _():
    s = Svg(600, 306, 'f82', 'Sequence diagram of Adaptive start-up from Execution Management to the first event at a client',
            svg_id='apstartup', cls='g-dim')
    s.raw('<style>#apstartup [data-step]:not(.on) .hl{opacity:0}</style>')
    lanes = [('OS', 40), ('EM', 118), ('SM', 196), ('Com + SD', 278), ('PHM', 356), ('RearView app', 444), ('Client (other machine)', 546)]
    X = dict(lanes)
    for n, x in lanes:
        kind = 'lock' if n.startswith('Client') else ('run' if n == 'RearView app' else 'work')
        s.box(x - 38, 8, 76, 18, None, [n], kind=kind, size=5.8)
        s.line(x, 26, x, 300, C['line'], 0.8, dash='3 3')

    def msg(a, b, y, t, col='k', dy=-3, anchor=None):
        xa, xb = X[a], X[b]
        arrow(s, xa, y, xb + (-3 if xb > xa else 3), y, col, 0.9)
        label(s, (xa + xb) / 2, y + dy, t, size=5.4, fill=C['ink'] if col == 'k' else AC[col], anchor=anchor or 'middle')

    def selfnote(a, y, t, col=C['muted']):
        label(s, X[a] + 6, y, t, size=5.3, anchor='start', fill=col)

    msg('OS', 'EM', 42, 'start initial process')
    selfnote('EM', 54, 'read manifests, verify signatures')
    msg('EM', 'Com + SD', 72, 'start (MachineFG = Startup)')
    msg('EM', 'PHM', 82, '', 'a')
    msg('EM', 'SM', 92, 'start SM last', 'a', dy=9)
    msg('Com + SD', 'EM', 110, 'kRunning', 'g')
    msg('SM', 'EM', 120, 'kRunning', 'g')
    msg('SM', 'EM', 140, 'SetState(MachineFG=Running, RearView=Standby)', 'k')
    msg('EM', 'RearView app', 160, 'spawn: uid, prio, affinity, args', 'k')
    selfnote('RearView app', 172, 'Initialize(), skeleton')
    msg('RearView app', 'EM', 184, 'kRunning (within timeout)', 'g')
    msg('EM', 'SM', 194, 'transition done', 'g', dy=9)
    msg('RearView app', 'PHM', 214, 'checkpoints', 't')
    msg('PHM', 'SM', 226, 'violation → recovery', 'r')
    msg('RearView app', 'Com + SD', 246, 'OfferService()', 'k')
    msg('Com + SD', 'Client (other machine)', 258, 'SD OfferService (multicast)', 't')
    msg('Client (other machine)', 'Com + SD', 274, 'SubscribeEventgroup', 'm')
    msg('Com + SD', 'Client (other machine)', 290, 'Ack + field value, then events', 't')
    bands = [(34, 26), (62, 36), (101, 26), (130, 16), (151, 49), (205, 27), (237, 27), (265, 32)]
    for i, (y, h) in enumerate(bands):
        s.g(i + 1)
        hl(s, 4, y, 592, h)
        s.end()
    return s.render()


# ---------------------------------------------------------------- 9.1 ara::com generation
@fig('aracom')
def _():
    s = Svg(600, 214, 'f91', 'From a service interface description to proxy and skeleton classes and a binding')
    s.box(10, 20, 140, 54, 'Service interface (ARXML)', ['events, methods, fields,', 'data types, version'], kind='work', size=5.8)
    s.box(180, 30, 100, 34, 'ara::com generator', ['vendor tool'], kind='idle', size=5.8)
    arrow(s, 150, 47, 180, 47, 'k')
    s.box(312, 10, 130, 34, 'Proxy class', ['for clients'], kind='run', size=5.8)
    s.box(312, 50, 130, 34, 'Skeleton class', ['for servers (implement)'], kind='run', size=5.8)
    s.box(458, 30, 132, 34, 'Binding code', ['serialisers, transport glue'], kind='wait', size=5.8)
    for y in (27, 67):
        arrow(s, 280, 47, 312, y, 'k', 0.9)
    arrow(s, 280, 47, 458, 47, 'k', 0.9, dash='3 2')
    # runtime
    s.box(20, 110, 150, 42, 'Display app', ['proxy.ViewState.Subscribe()', 'proxy.SetViewMode()'], kind='lock', size=5.6)
    s.box(430, 110, 150, 42, 'RearView app', ['skeleton: SetViewMode()', 'ViewState.Send()'], kind='run', size=5.6)
    s.box(200, 106, 200, 50, 'Binding (from the manifest)', ['SOME/IP between machines · IPC locally', 'DDS · signal-based PDUs'],
          kind='wait', size=5.6)
    s.box(200, 168, 200, 34, 'Communication daemon', ['service discovery, registry, routing'], kind='work', size=5.6)
    arrow(s, 170, 131, 200, 131, 'k', both=True)
    arrow(s, 400, 131, 430, 131, 'k', both=True)
    arrow(s, 300, 156, 300, 168, 'a', both=True)
    label(s, 300, 98, 'application code sees only proxies, skeletons and instance specifiers', size=5.8, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 9.4 SD timing (interactive)
@fig('sdtime')
def _():
    s = Svg(600, 214, 'f92', 'SOME/IP service discovery timing: offers, finds, crash detection by TTL and reboot detection',
            svg_id='sd-svg')
    s.raw('<g id="sd-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 11.1 Adaptive toolchain
@fig('apflow')
def _():
    s = Svg(600, 212, 'f111', 'The Adaptive toolchain from design through integration to run time')
    cols = [(10, 'Design and build (application teams)', 'run'), (210, 'Integration (platform / integrator)', 'work'),
            (420, 'Run time (on the machine)', 'ok')]
    for x, t, k in cols:
        f_, st, tc = KIND[k]
        group(s, x, 8, 180 if x < 400 else 170, 196, t, f_, st, tsize=6.2, tcol=tc)
    a = [('Service interfaces, data types', 'application component (ARXML)'), ('ara::com generator', 'proxies, skeletons, bindings'),
         ('Compile + link', 'CMake / Bazel, cross toolchain'), ('Executable', 'binary + its description')]
    for i, (t, r) in enumerate(a):
        s.box(20, 26 + i * 44, 160, 34, t, [r], kind='run', size=5.4, tsize=6)
        if i:
            arrow(s, 100, 26 + i * 44 - 10, 100, 26 + i * 44, 'k', 0.9)
    b = [('Machine design', 'function groups, network, VLANs'), ('Execution + service instance', 'manifests for each process'),
         ('Validate model', 'mappings, IDs, versions'), ('Convert + package', 'run-time format, software package')]
    for i, (t, r) in enumerate(b):
        s.box(220, 26 + i * 44, 160, 34, t, [r], kind='work', size=5.4, tsize=6)
        if i:
            arrow(s, 300, 26 + i * 44 - 10, 300, 26 + i * 44, 'k', 0.9)
    c = [('UCM installs', 'or flashed in the image'), ('EM reads', 'execution manifests'), ('Com daemon reads', 'service instance manifests'),
         ('Other clusters read', 'their configuration')]
    for i, (t, r) in enumerate(c):
        s.box(430, 26 + i * 44, 150, 34, t, [r], kind='ok', size=5.4, tsize=6)
    arrow(s, 180, 175, 220, 175, 'k')
    arrow(s, 380, 175, 430, 43, 'g')
    return s.render()


# ---------------------------------------------------------------- 11.3 instance specifier chain
@fig('specchain')
def _():
    s = Svg(600, 196, 'f112', 'Resolution of an instance specifier through the manifests to a SOME/IP service on the network')
    s.rect(10, 10, 580, 30, C['grey_bg'], C['line'], rx=4)
    label(s, 18, 22, 'C++', size=6, anchor='start', weight=700, fill=C['ink'])
    label(s, 50, 29, 'RearViewServiceSkeleton svc{InstanceSpecifier{"RearViewApp/RootSwc/RearViewPPort"}}; svc.OfferService();',
          size=6.0, anchor='start', mono=True, fill=C['ink'])
    boxes = [
        (10, 58, 'Executable RearViewApp', ['root SWC prototype RootSwc', 'port RearViewPPort'], 'run'),
        (160, 58, 'Port-to-instance mapping', ['process RearViewProcess', 'port → service instance'], 'work'),
        (310, 58, 'Provided SOME/IP instance', ['instance 1', 'SD server config (timing)'], 'work'),
        (460, 58, 'Interface deployment', ['service 0x4A10, v1.2', 'event 0x8001 · UDP'], 'work'),
    ]
    for x, y, t, r, k in boxes:
        s.box(x, y, 130, 46, t, r, kind=k, size=5.6, tsize=6.2)
    for x in (140, 290, 440):
        arrow(s, x, 81, x + 20, 81, 'k')
    arrow(s, 75, 40, 75, 58, 'k')
    s.box(310, 122, 130, 40, 'Network endpoint', ['192.0.2.12, VLAN 40', '(machine design)'], kind='work', size=5.6, tsize=6.2)
    arrow(s, 375, 104, 375, 122, 'k')
    s.box(460, 122, 130, 40, 'On the wire', ['SD offer 0x4A10 / 1 / v1', '192.0.2.12:30501 UDP'], kind='ok', size=5.6, tsize=6.2)
    arrow(s, 440, 142, 460, 142, 'g')
    arrow(s, 525, 104, 525, 122, 'g')
    label(s, 10, 128, 'Each arrow is a reference', size=5.8, anchor='start', fill=C['ink'], weight=600)
    label(s, 10, 138, 'that must exist and match.', size=5.8, anchor='start', fill=C['ink'], weight=600)
    label(s, 10, 152, 'Execution manifest: process, startup config', size=5.6, anchor='start')
    label(s, 10, 162, 'Service instance manifest: mapping, instance,', size=5.6, anchor='start')
    label(s, 10, 172, '   interface deployment', size=5.6, anchor='start')
    label(s, 10, 182, 'Machine manifest / design: endpoints, VLANs', size=5.6, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 12.2 signal-to-service
@fig('s2s')
def _():
    s = Svg(600, 224, 'f121', 'Signal-to-service translation in a gateway')
    label(s, 80, 14, 'Signal world (CAN FD)', size=6.4, fill=C['amber_d'], weight=700)
    pdus = [('TCU_GearInfo · 20 ms', 'Gear (4 bit) · E2E P11'), ('ESC_VehSpeed · 10 ms', 'VehSpeed (16 bit) · E2E P11'),
            ('BCM_Status · 100 ms', 'Ignition, door states')]
    for i, (t, r) in enumerate(pdus):
        s.box(10, 24 + i * 44, 140, 36, t, [r], kind='wait', size=5.6, tsize=6)
        arrow(s, 150, 42 + i * 44, 198, 70 + (i - 1) * 16, 'm', 0.9)
    group(s, 198, 22, 196, 136, 'Gateway translation', C['green_bg'], C['green'], tcol=C['green_d'])
    steps = ['1  check each signal: E2E, timeout, invalid value', '2  aggregate into one record with',
             'status and age per member', '3  publish: on change + at least every 100 ms',
             '4  protect the event (E2E) for the clients', '5  latency: + one gateway cycle']
    for j, t in enumerate(steps):
        label(s, 215 if j == 2 else 206, 44 + j * 17, t, size=5.7, anchor='start', fill=C['ink'])
    label(s, 500, 14, 'Service world (SOME/IP)', size=6.4, fill=C['teal_d'], weight=700)
    s.box(420, 24, 170, 92, 'VehicleStateService', ['field VehicleState {', '  gear, gearStatus,', '  speed, speedStatus,',
                                                     '  timestamp }', 'event GearChanged'], kind='run', size=5.6, tsize=6.2)
    arrow(s, 394, 70, 420, 70, 't', 1.2)
    s.box(420, 126, 170, 32, 'method RequestRearView()', ['from an Adaptive client'], kind='run', size=5.6)
    s.path('M420,150 C380,190 120,190 80,160', C['red'], 1.0, arrow='r', dash='4 2')
    label(s, 250, 200, 'return path: method → signal RearViewReq in a PDU, sent cyclically every 20 ms by the gateway',
          size=5.8, fill=C['red'])
    label(s, 300, 216, 'the gateway terminates the CAN-side E2E check, so it becomes part of the safety chain', size=5.8, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 13.1 HPC arrangements
def _hpc_base(fid, lab):
    return Svg(600, 226, fid, lab)


@fig('hpc-mcu')
def _():
    s = _hpc_base('f131a', 'SoC with one operating system and Adaptive, plus an external safety MCU with Classic')
    group(s, 10, 10, 380, 206, 'System-on-chip', C['grey_bg'], C['line'])
    s.rect(20, 186, 270, 20, C['navy_bg'], C['ink'], rx=3)
    label(s, 155, 199, 'QNX or Linux (one OS image)', size=6.2, fill=C['ink'], weight=600)
    s.rect(20, 160, 270, 20, C['teal_bg'], C['teal'], rx=3)
    label(s, 155, 173, 'Adaptive platform: EM, SM, com, PHM, per, log, diag …', size=5.8, fill=C['teal_d'], weight=600)
    for i, (t, r) in enumerate([('Camera pipeline', 'capture, ISP control'), ('Perception', 'DNN, tracking'),
                                ('Rear view', 'rendering'), ('Diagnostics', 'DIDs, routines')]):
        s.box(20 + (i % 2) * 137, 30 + (i // 2) * 62, 130, 54, t, [r, 'Adaptive application'], kind='run', size=5.6)
    group(s, 300, 30, 80, 176, 'Accelerators', C['paper'], C['line'], tsize=6)
    for j, t in enumerate(['ISP', 'GPU', 'NPU / DLA', 'Video codec']):
        s.box(308, 48 + j * 38, 64, 30, None, [t], kind='idle', size=5.8)
    group(s, 430, 10, 160, 150, 'Safety MCU · Classic AUTOSAR', C['amber_bg'], C['amber'], tcol=C['amber_d'])
    for j, t in enumerate(['SWCs: power, wake-up, NM', 'SoC supervision, safe state', 'RTE + OS (SC3)',
                           'COM, CanIf, link to the SoC', 'MCAL']):
        s.box(440, 28 + j * 25, 140, 20, None, [t], kind='wait', size=5.6)
    arrow(s, 390, 100, 430, 100, 'k', 1.2, both=True)
    label(s, 410, 94, 'SPI / Eth', size=5.4, fill=C['ink'])
    arrow(s, 510, 160, 510, 190, 'm', 1.4)
    label(s, 514, 184, 'CAN FD to the vehicle', size=5.8, anchor='start', fill=C['amber_d'])
    arrow(s, 430, 205, 390, 205, 't', 1.2)
    label(s, 434, 208, 'cameras via SerDes', size=5.6, anchor='start', fill=C['teal_d'])
    return s.render()


@fig('hpc-hyp')
def _():
    s = _hpc_base('f131b', 'SoC with a type-1 hypervisor and virtual machines of different criticality, Classic on the safety island')
    group(s, 10, 10, 580, 206, 'System-on-chip', C['grey_bg'], C['line'])
    s.rect(20, 172, 420, 18, C['navy_bg'], C['ink'], rx=3)
    label(s, 230, 184, 'Type-1 hypervisor: cores, memory (stage-2 MMU), devices (SMMU) statically partitioned', size=5.8,
          fill=C['ink'], weight=600)
    s.rect(20, 194, 420, 14, '#e8ebef', C['line'], rx=3)
    label(s, 230, 204, 'application cores (Cortex-A), GPU, NPU, ISP, DRAM, caches', size=5.6, fill=C['ink'])
    vms = [('VM 1 · QNX + Adaptive', 'ADAS functions', 'ASIL B (decomposed)', 'run'),
           ('VM 2 · Linux', 'connectivity, logging,', 'QM services', 'work'),
           ('VM 3 · Android Automotive', 'cockpit, apps', 'QM', 'lock')]
    for i, (t, r1, r2, k) in enumerate(vms):
        x = 20 + i * 142
        s.box(x, 30, 134, 110, t, [r1, r2], kind=k, size=5.8, tsize=6.2)
    s.rect(20, 146, 420, 18, C['paper'], C['teal'], rx=3)
    label(s, 230, 158, 'inter-VM: shared-memory channels, virtual Ethernet with SOME/IP', size=5.8, fill=C['teal_d'], weight=600)
    group(s, 452, 30, 128, 178, 'Safety island', C['amber_bg'], C['amber'], tcol=C['amber_d'])
    for j, t in enumerate(['Cortex-R lockstep', 'Classic AUTOSAR', 'own clock, power, SRAM', 'CAN FD, watchdog',
                           'supervises the SoC', 'ASIL D']):
        label(s, 516, 58 + j * 22, t, size=5.8, fill=C['amber_d'] if j in (1, 5) else C['ink'], weight=700 if j in (1, 5) else 400)
    return s.render()


@fig('hpc-cvc')
def _():
    s = _hpc_base('f131c', 'Central vehicle computer with two SoCs, an MCU, an Ethernet switch and zone controllers')
    group(s, 124, 10, 352, 150, 'Central vehicle computer', C['grey_bg'], C['line'])
    for i, t in enumerate(['SoC A', 'SoC B']):
        x = 132 + i * 172
        group(s, x, 28, 164, 74, t + ' · hypervisor', C['paper'], C['line'], tsize=6.0)
        s.box(x + 6, 46, 74, 50, None, ['ADAS / AD', 'Adaptive', '(redundant)'] if i == 0 else ['ADAS fallback', 'Adaptive', ''],
              kind='run', size=5.4)
        s.box(x + 84, 46, 74, 50, None, ['body, comfort', 'vECU (Classic)'] if i == 0 else ['cockpit', 'Android'],
              kind='wait' if i == 0 else 'lock', size=5.4)
    s.box(132, 110, 164, 40, 'Multi-core MCU · Classic', ['vehicle interfaces, supervision'], kind='wait', size=5.6)
    s.box(304, 110, 164, 40, 'Ethernet switch (TSN)', ['1–10 Gbit/s to zones'], kind='work', size=5.6)
    zones = [(6, 20, 'Zone front left'), (6, 110, 'Zone rear left'), (504, 20, 'Zone front right'), (504, 110, 'Zone rear right')]
    for x, y, t in zones:
        s.box(x, y, 90, 40, t, ['Classic, I/O, eFuses'], kind='wait', size=5.4)
    for x, y, _ in zones:
        if x < 300:
            arrow(s, 96, y + 20, 124, y + 20, 't', 1.2, both=True)
        else:
            arrow(s, 476, y + 20, 504, y + 20, 't', 1.2, both=True)
    label(s, 60, 76, 'Ethernet backbone', size=5.4, fill=C['teal_d'])
    label(s, 60, 84, 'to the switch', size=5.4, fill=C['teal_d'])
    label(s, 549, 76, 'Ethernet backbone', size=5.4, fill=C['teal_d'])
    label(s, 549, 84, 'to the switch', size=5.4, fill=C['teal_d'])
    label(s, 300, 178, 'SoC A and SoC B monitor each other; on a failure the other provides a degraded function', size=5.8, fill=C['ink'])
    label(s, 300, 192, 'Classic remains at the edges (zones), on the MCU, and as virtual ECUs in partitions', size=5.8, fill=C['ink'])
    label(s, 300, 206, 'services between partitions, SoCs and zones use SOME/IP (or DDS) over the switch', size=5.8, fill=C['ink'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8') if (HERE / 'interactive.js').exists() else ''
