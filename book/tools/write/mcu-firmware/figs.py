"""Figures for ch/mcu-firmware.html (bare-metal microcontroller firmware)."""
from pathlib import Path
from svglib import Svg, C, Timeline

HERE = Path(__file__).resolve().parent
FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


# ---------------------------------------------------------------- 1.1 block diagram of the running example
@fig('mcu-block')
def _():
    s = Svg(600, 300, 'f11', 'Block diagram of the running example: a Cortex-M7 microcontroller with its core, memories, '
            'bus matrix, DMA and peripherals, connected to an IMU over SPI, a CAN transceiver and a debug probe')
    s.rect(130, 14, 340, 272, fill=C['paper'], stroke=C['ink'], sw=1.1, rx=6)
    s.text(300, 27, 'Microcontroller (one chip)', size=7.2, weight=600)
    s.box(142, 36, 150, 78, 'Cortex-M7 core, 300 MHz', ['NVIC: interrupt controller', 'MPU: memory protection',
          'FPU, SysTick timer', 'I-cache and D-cache 16 KB each', 'debug: FPB, DWT, ITM'], kind='run', size=6, align='start')
    s.box(304, 36, 154, 78, 'Memories', ['flash 1 MB: code and constants', 'ITCM 64 KB: fast code',
          'DTCM 128 KB: fast data, stack', 'SRAM 512 KB: buffers, .data, .bss', 'backup RAM: survives reset'],
          kind='idle', size=6, align='start')
    s.rect(142, 124, 316, 18, fill=C['navy_bg'], stroke=C['ink'], sw=0.8, rx=3)
    s.text(300, 136, 'bus matrix (AXI/AHB): who may access which memory or peripheral', size=6.3)
    s.line(217, 114, 217, 124, C['ink'], 1.0)
    s.line(381, 114, 381, 124, C['ink'], 1.0)
    s.box(142, 152, 92, 52, 'DMA controller', ['moves bytes between', 'peripherals and RAM', 'without the CPU'],
          kind='work', size=5.9)
    s.box(244, 152, 214, 52, 'Clocks, reset and power', ['PLL and clock gates per peripheral', 'reset causes, brown-out detector',
          'independent and window watchdogs'], kind='idle', size=5.9)
    s.line(188, 142, 188, 152, C['ink'], 1.0)
    s.line(351, 142, 351, 152, C['ink'], 1.0)
    per = [('SPI1', 'IMU data'), ('GPIO/EXTI', 'IMU data-ready'), ('FDCAN1', 'CAN controller'), ('TIM', 'PWM, capture'),
           ('ADC', 'supply voltage'), ('USART', 'debug log'), ('I2C', 'EEPROM')]
    for i, (a, b) in enumerate(per):
        x = 142 + i * 45.4
        s.box(x, 220, 42, 34, a, [b], kind='ok' if i < 3 else 'idle', size=5.6, tsize=6.2)
        s.line(x + 21, 212, x + 21, 220, C['muted'], 0.8)
    s.line(142, 212, 458, 212, C['muted'], 0.9)
    s.text(300, 210, 'peripheral bus (APB): registers at 0x4000_0000 and up', size=5.9, fill=C['muted'])
    s.line(300, 204, 300, 204, C['muted'], 0.9)
    s.text(300, 272, 'every peripheral: registers + clock enable + pins + interrupt line + DMA request', size=6,
           fill=C['muted'], italic=True)
    # external parts
    s.box(14, 160, 96, 60, 'IMU sensor', ['gyro + accelerometer', 'SPI up to 10 MHz', 'INT pin: data ready'],
          kind='work', size=5.9)
    s.line(110, 178, 142, 237, C['teal'], 1.1, arrow='t', start_arrow=True)
    s.line(110, 206, 186, 254, C['amber'], 1.0, arrow=None, dash='3 2')
    s.text(102, 247, 'INT', size=5.8, fill=C['amber_d'])
    s.box(490, 196, 96, 44, 'CAN transceiver', ['CAN_H / CAN_L', 'to the vehicle bus'], kind='idle', size=5.9)
    s.line(278, 254, 278, 262, C['teal'], 1.0)
    s.path('M 278 262 L 482 262 L 482 230 L 490 230', C['teal'], 1.0, arrow='t')
    s.box(490, 40, 96, 52, 'Debug probe', ['SWD: 2 wires', 'SWO: trace output', 'reset line'], kind='idle', size=5.9)
    s.line(490, 66, 470, 66, C['muted'], 1.0, arrow='m')
    s.box(490, 110, 96, 50, 'Supply', ['12 V battery -> regulator', '3.3 V with supervisor', 'reset if too low'],
          kind='idle', size=5.9)
    s.line(490, 135, 458, 170, C['muted'], 1.0, arrow='m')
    s.box(14, 40, 96, 60, 'Running example', ['1 kHz: read IMU burst', 'filter yaw rate, accel', '100 Hz: CAN frame 0x1A0'],
          kind='ok', size=5.9)
    return s.render()


# ---------------------------------------------------------------- 1.2 Armv7-M address map
@fig('addr-map')
def _():
    s = Svg(600, 264, 'f12', 'The fixed 4 GB address map of Armv7-M: code, SRAM, peripheral, external RAM, external device '
            'and system regions, with their default memory attributes and what lives there in the running example')
    regs = [('0x0000_0000', 'Code', 'Normal, cacheable, executable', 'flash, ITCM, boot alias of the vector table'),
            ('0x2000_0000', 'SRAM', 'Normal, cacheable, executable', 'DTCM, SRAM: stack, .data, .bss, DMA buffers'),
            ('0x4000_0000', 'Peripheral', 'Device, never execute', 'SPI1, FDCAN1, timers, GPIO, DMA registers'),
            ('0x6000_0000', 'External RAM', 'Normal, cacheable', 'external memory controller (unused here)'),
            ('0xA000_0000', 'External device', 'Device, never execute', 'external peripherals (unused here)'),
            ('0xE000_0000', 'System (PPB)', 'Strongly-ordered, never execute', 'NVIC, SysTick, SCB, MPU, debug units')]
    hs = [34, 34, 34, 44, 44, 34]
    y = 16
    for (addr, name, attr, use), h in zip(regs, hs):
        kind = {'Code': 'run', 'SRAM': 'ok', 'Peripheral': 'work', 'System (PPB)': 'lock'}.get(name, 'idle')
        s.box(110, y, 120, h - 3, name, [], kind=kind, size=6.6)
        s.text(102, y + 6, addr, size=6, anchor='end', mono=True)
        s.text(244, y + h / 2 - 2, attr, size=6.2, anchor='start')
        s.text(244, y + h / 2 + 7, use, size=6, anchor='start', fill=C['muted'])
        y += h
    s.text(102, y + 2, '0xFFFF_FFFF', size=6, anchor='end', mono=True)
    s.text(170, y + 14, 'not to scale: each region below 0xE000_0000 is 0.5 or 1 GB', size=6, fill=C['muted'], italic=True)
    s.box(470, 30, 118, 120, 'Why fixed?', ['every Cortex-M part from', 'every vendor puts NVIC,', 'SysTick and SCB at the',
          'same addresses, so a', 'compiler, an RTOS port and', 'a debugger work on all of', 'them; vendors fill the',
          'other regions'], kind='idle', size=6, align='start')
    return s.render()


# ---------------------------------------------------------------- 2.1 reset to main stepper
@fig('boot-steps')
def _():
    s = Svg(600, 230, 'f21', 'Step-through of what happens from reset to main: the core loads SP and PC from the vector '
            'table, then the startup code enables the FPU, copies .data, zeroes .bss, sets VTOR and calls main',
            svg_id='boot-svg')
    s.text(90, 16, 'Flash (0x0000_0000)', size=6.8, weight=600)
    rows = [('0x000', '0x2000_1000  initial SP'), ('0x004', '0x0000_06A9  Reset_Handler'), ('0x008', 'NMI_Handler'),
            ('0x00C', 'HardFault_Handler'), ('...', '...'), ('0x0C0', '.text: code'), ('0xB28', '.data image (4 B)')]
    for i, (a, t) in enumerate(rows):
        y = 24 + i * 19
        kind = 'run' if i < 2 else ('work' if i == 6 else 'idle')
        s.rect(40, y, 120, 17, fill={'run': C['teal_bg'], 'work': C['amber_bg'], 'idle': C['grey_bg']}[kind],
               stroke=C['line'], rx=2)
        s.text(36, y + 11, a, size=5.8, anchor='end', mono=True, fill=C['muted'])
        s.text(100, y + 11, t, size=5.8, mono=True)
    s.text(470, 16, 'RAM (0x2000_0000)', size=6.8, weight=600)
    ram = [('0x2000_0000', '.stack 4 KB (grows down)', 'idle'), ('0x2000_1000', '.data: boot_count_init', 'work'),
           ('0x2000_1004', '.bss: 36 B of zeros', 'ok'), ('0x2000_1040', '.noinit: crash record', 'lock')]
    for i, (a, t, k) in enumerate(ram):
        y = 24 + i * 24
        s.rect(410, y, 120, 22, fill={'idle': C['grey_bg'], 'work': C['amber_bg'], 'ok': C['green_bg'],
               'lock': C['violet_bg']}[k], stroke=C['line'], rx=2)
        s.text(406, y + 13, a, size=5.6, anchor='end', mono=True, fill=C['muted'])
        s.text(470, y + 13, t, size=5.8)
    s.box(200, 24, 170, 120, None, [], kind='idle')
    s.text(285, 37, 'Core', size=6.8, weight=600)
    st = [
        ('1', 'Reset released: hardware reads word 0', 'into MSP and word 1 into PC (Thumb bit set)'),
        ('2', 'Reset_Handler: FPU access on (CPACR),', 'clocks and flash wait states (SystemInit)'),
        ('3', 'Copy .data initial values', 'from flash (LMA) to RAM (VMA)'),
        ('4', 'Zero .bss, paint the stack,', 'point VTOR at the vector table'),
        ('5', 'C++ only: run constructors', '(__libc_init_array), then call main()'),
        ('6', 'main(): init peripherals,', 'enable interrupts, enter the loop'),
    ]
    for k, a, b in st:
        s.g(step=k)
        s.text(285, 52, a, size=6.3)
        s.text(285, 62, b, size=6.3)
        s.end()
    s.raw('<style>#boot-svg [data-step]:not(.on){opacity:0}</style>')
    s.g(step='1')
    s.line(160, 33, 200, 80, C['teal'], 1.2, arrow='t')
    s.line(160, 52, 200, 92, C['teal'], 1.2, arrow='t')
    s.text(285, 90, 'MSP = 0x2000_1000', size=6.3, mono=True)
    s.text(285, 100, 'PC = 0x0000_06A8, Thumb', size=6.3, mono=True)
    s.end()
    s.g(step='2')
    s.text(285, 90, 'SCB_CPACR |= 0xF << 20', size=6.2, mono=True)
    s.text(285, 100, 'PLL on, wait states before speed-up', size=6.2)
    s.end()
    s.g(step='3')
    s.path('M 160 157 C 260 175, 330 70, 410 59', C['amber'], 1.3, arrow='a')
    s.text(285, 100, 'while (dst < &_edata) *dst++ = *src++;', size=5.9, mono=True)
    s.end()
    s.g(step='4')
    s.line(370, 84, 410, 84, C['green'], 1.3, arrow='g')
    s.text(285, 100, 'for (...) *dst++ = 0;', size=6.2, mono=True)
    s.end()
    s.g(step='5')
    s.text(285, 100, 'only if the program has C++ statics', size=6.2)
    s.end()
    s.g(step='6')
    s.text(285, 100, 'measured in QEMU: SP in main 0x2000_0FD0', size=6.0)
    s.end()
    s.text(300, 175, 'Nothing before step 2 may use a global variable: .data and .bss are not valid yet.', size=6.4,
           fill=C['red'])
    s.text(300, 188, 'Nothing before the FPU is enabled may use a float: the first FP instruction would fault.', size=6.4,
           fill=C['red'])
    s.text(300, 210, 'Addresses are from the chapter’s demo firmware (fw.map) running on QEMU mps2-an500 (Cortex-M7).',
           size=6, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 3.1 memory map: sections, LMA and VMA
@fig('mem-map')
def _():
    s = Svg(600, 300, 'f31', 'Memory map of the demo firmware: flash holds the vector table, code, constants and the '
            'initial image of .data; RAM holds the stack with its guard at the bottom, .data, .bss, DMA buffers and '
            'a no-init crash record; the startup code copies .data from its load address to its run address')
    s.text(130, 16, 'FLASH  0x0000_0000, 1 MB (rx)', size=7, weight=600)
    fl = [(0, 22, '.isr_vector', '192 B: SP, Reset_Handler, 46 handlers', 'run'),
          (22, 70, '.text', '2664 B: code (functions)', 'run'),
          (92, 30, '.rodata', 'constants, strings, burst_ref[]', 'idle'),
          (122, 20, '.data image (LMA)', '4 B at 0x0000_0B28', 'work'),
          (142, 110, 'free', '~1 MB left', 'idle')]
    for y, h, a, b, k in fl:
        s.box(50, 26 + y, 160, h - 2, None, [], kind=k)
        s.text(56, 26 + y + 11, a, size=6.4, anchor='start', weight=600)
        if h > 26:
            s.text(56, 26 + y + 21, b, size=5.9, anchor='start', fill=C['muted'])
        else:
            s.text(204, 26 + y + 11, b, size=5.8, anchor='end', fill=C['muted'])
    s.text(46, 30, '0x000', size=5.8, anchor='end', mono=True, fill=C['muted'])
    s.text(46, 52, '0x0C0', size=5.8, anchor='end', mono=True, fill=C['muted'])
    s.text(46, 152, '0xB28', size=5.8, anchor='end', mono=True, fill=C['muted'])

    s.text(450, 16, 'RAM  0x2000_0000, 256 KB (rwx)', size=7, weight=600)
    ram = [(26, '.stack guard (MPU, 256 B)', 'no access: an overflow faults here', 'bad', '0x2000_0000'),
           (56, '.stack 4 KB (MSP)', 'SP starts at the top, grows down', 'idle', '0x2000_0100'),
           (26, '.data', '4 B: boot_count_init', 'work', '0x2000_1000'),
           (26, '.bss', '36 B, zeroed at startup', 'ok', '0x2000_1004'),
           (26, '.dma (32-B aligned)', 'non-cacheable; empty in the demo', 'wait', ''),
           (26, '.noinit', 'crash record, kept on reset', 'lock', '0x2000_1040'),
           (54, 'free (heap if any)', 'from _end = 0x2000_1080', 'idle', '0x2000_1080')]
    y = 26
    for h, a, b, k, adr in ram:
        s.box(370, y, 170, h - 2, None, [], kind=k)
        s.text(376, y + 10, a, size=6.3, anchor='start', weight=600)
        s.text(376, y + 19, b, size=5.8, anchor='start', fill=C['muted'])
        s.text(546, y + 6, adr, size=5.6, anchor='start', mono=True, fill=C['muted'])
        if a == '.data':
            ydata = y
        y += h
    s.path(f'M 210 157 C 280 157, 300 {ydata + 12}, 370 {ydata + 12}', C['amber'], 1.3, arrow='a')
    s.text(290, 150, 'Reset_Handler copies', size=6, fill=C['amber_d'])
    s.text(290, 172, 'LMA -> VMA', size=6, fill=C['amber_d'])
    s.text(300, 282, 'LMA (load address) = where the linker puts the bytes in the image; VMA (virtual/run address) = where the code '
           'expects them at run time.', size=6.1)
    s.text(300, 293, 'For .text they are the same; for .data they differ, and nobody but the startup code moves the bytes.',
           size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.1 read-modify-write race
@fig('rmw-race')
def _():
    s = Svg(600, 168, 'f41', 'Read-modify-write race: main reads GPIO ODR, an interrupt changes another bit of the same '
            'register, main writes back its stale copy and the interrupt\'s change is lost')
    t = Timeline(s, ['main: ODR |= LED', 'ISR: ODR &= ~MOTOR', 'ODR (register)'], x0=110, y0=18, lane_h=22, gap=8,
                 t0=0, t1=10, x1=585)
    t.seg(0, 0.2, 1.6, 'LDR r3, ODR (0b10)', kind='run', size=5.9)
    t.seg(1, 2.0, 3.4, 'LDR (0b10)', kind='work', size=5.9)
    t.seg(1, 3.4, 4.8, 'BIC -> 0b00', kind='work', size=5.9)
    t.seg(1, 4.8, 6.2, 'STR 0b00', kind='work', size=5.9)
    t.seg(0, 6.6, 8.0, 'ORR -> 0b11', kind='run', size=5.9)
    t.seg(0, 8.0, 9.6, 'STR 0b11', kind='bad', size=5.9)
    t.seg(2, 0.0, 6.2, 'MOTOR=1 LED=0 (0b10)', kind='idle', size=5.9)
    t.seg(2, 6.2, 8.8, '0b00', kind='ok', size=5.9)
    t.seg(2, 8.8, 10, '0b11: motor on again', kind='bad', size=5.8)
    t.mark(0, 1.8, 'interrupt', color=C['red'], above=True, size=6)
    s.text(347, 120, 'The ISR switched the motor off; main\'s write-back of its stale copy switched it on again.',
           size=6.4, fill=C['red'])
    s.text(347, 134, 'Fixes: a set/reset register (BSRR: one store, no read), a critical section around the RMW, '
           'or keep the bits in different registers.', size=6.2)
    s.text(347, 148, 'The same race exists between two cores, and between the CPU and a DMA engine writing one word.',
           size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 5.1 exception entry: frame and timeline
@fig('exc-frame')
def _():
    s = Svg(600, 262, 'f51', 'Exception entry on Cortex-M: the hardware pushes eight registers (or 26 with a floating-point '
            'context) onto the current stack while it fetches the vector, then puts EXC_RETURN in LR; measured SP '
            'offsets from the demo firmware in QEMU')
    s.text(110, 16, 'Basic frame (8 words, 32 B)', size=6.8, weight=600)
    regs = ['xPSR', 'PC (return address)', 'LR', 'R12', 'R3', 'R2', 'R1', 'R0']
    for i, r in enumerate(regs):
        y = 24 + i * 16
        s.rect(60, y, 100, 15, fill=C['teal_bg'] if r != 'PC (return address)' else C['amber_bg'], stroke=C['line'], rx=1.5)
        s.text(110, y + 10.5, r, size=6.2)
        s.text(56, y + 10.5, f'SP+{(7 - i) * 4}', size=5.6, anchor='end', mono=True, fill=C['muted'])
    s.text(166, 154, '<- SP in the handler', size=6, anchor='start')
    s.text(166, 28, 'higher addresses', size=5.8, anchor='start', fill=C['muted'])
    s.text(110, 172, 'With an active FP context (CONTROL.FPCA = 1):', size=6.2)
    s.text(110, 181, '+ S0-S15, FPSCR, 1 reserved word above xPSR', size=6.2)
    s.text(110, 190, '= 26 words, 104 B (space reserved; lazy-saved)', size=6.2)
    s.box(20, 200, 190, 52, 'Measured in QEMU (Cortex-M7)', ['main SP 0x2000_0FC0, ISR SP 40 B lower:',
          '32 B frame + 8 B the C ISR pushes itself', 'after an FP instruction: 112 B = 104 + 8',
          'EXC_RETURN 0xFFFFFFF9 / 0xFFFFFFE9'], kind='ok', size=5.8, align='start')
    t = Timeline(s, ['IRQ line', 'bus: stacking', 'bus: vector fetch', 'core'], x0=310, y0=28, lane_h=20, gap=8,
                 t0=0, t1=40, x1=588)
    s.text(450, 16, 'Timing at zero wait states (cycles)', size=6.8, weight=600)
    t.seg(0, 0, 1.5, '', kind='bad')
    t.seg(1, 1, 12, 'push 8 registers', kind='wait', size=5.8)
    t.seg(2, 1, 6, 'read vector', kind='run', size=5.8)
    t.seg(3, 0, 1, '', kind='run')
    t.seg(3, 12, 30, 'ISR first instruction at 12', kind='work', size=5.8)
    t.seg(3, 30, 40, 'exit ~10', kind='wait', size=5.8)
    t.axis([0, 12, 20, 30, 40], '')
    s.text(449, 160, 'LR = EXC_RETURN (0xFFFFFFF9: back to thread mode on MSP)', size=6.1)
    s.text(449, 172, 'BX LR with that value is the return: the core unstacks', size=6.1)
    s.text(449, 190, 'Tail-chaining: next pending ISR starts 6 cycles after', size=6.1, fill=C['teal_d'])
    s.text(449, 200, 'the last one ends, with no unstack and restack.', size=6.1, fill=C['teal_d'])
    s.text(449, 218, 'Late arrival: a higher-priority request during stacking', size=6.1, fill=C['amber_d'])
    s.text(449, 228, 'takes over the same stacking and runs first.', size=6.1, fill=C['amber_d'])
    s.text(449, 246, 'Flash wait states and bus contention add cycles.', size=6.1, fill=C['muted'])
    return s.render()


FIGS['irq-plot'] = dyn(600, 172, 'f53', 'Two interrupts on one timeline: thread, ISR A, ISR B and the core\'s stacking, '
                       'tail-chaining and unstacking, redrawn for the chosen arrival time and priority', 'irq-dyn')


# ---------------------------------------------------------------- 5.4 the 1 ms frame of the running example
@fig('frame-1ms')
def _():
    s = Svg(600, 200, 'f54', 'One cycle of the running example: the IMU raises data-ready, the EXTI ISR starts a DMA SPI '
            'transfer, the DMA-complete ISR flags the main loop, which converts, filters and every tenth time queues '
            'a CAN frame; then the core sleeps until the next interrupt')
    t = Timeline(s, ['IMU INT pin', 'EXTI ISR', 'SPI1 + DMA', 'DMA-done ISR', 'main loop', 'CAN bus', 'core state'],
                 x0=92, y0=12, lane_h=18, gap=5, t0=0, t1=330, x1=588)
    t.seg(0, 0, 14, '', kind='bad')
    t.seg(1, 1, 3, '', kind='work')
    t.seg(2, 3, 18, '', kind='run')
    t.seg(3, 18, 20, '', kind='work')
    t.seg(4, 20, 30, '', kind='run')
    t.seg(4, 30, 34, '', kind='work')
    t.seg(5, 34, 304, 'every 10th cycle: frame 0x1A0, 8 bytes, 222-270 us at 500 kbit/s', kind='wait', size=5.8)
    t.seg(6, 0, 34, 'run', kind='run', size=5.6)
    t.seg(6, 34, 330, 'WFI: sleep until the next interrupt (~97 % of each 1 ms)', kind='idle', size=5.8)
    notes = [(0, 18, 'IMU raises data-ready (EXTI edge)'), (1, 8, 'EXTI ISR: CS low, start SPI RX+TX DMA (~2 us)'),
             (2, 22, 'SPI burst 17 B at 10 MHz: 13.6 us, CPU free'), (3, 24, 'DMA transfer-complete ISR: CS high, set flag'),
             (4, 38, 'main: invalidate cache, convert, filter; every 10th: CAN')]
    for lane, tt, txt_ in notes:
        s.text(t.x(tt), t.y(lane) + 12, txt_, size=5.9, anchor='start', fill=C['muted'])
    t.axis([0, 50, 100, 150, 200, 250, 300], ' us')
    s.text(340, 192, 'The CPU is busy ~35 us per 1 ms; the CAN frame is on the bus on its own, the TX-done interrupt '
           'is optional.', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 6.1 waveforms
def wave(s, x0, y, pts, h=10, color=None, sw=1.0):
    """pts: list of (x, level) with level 0/1; draws a digital waveform."""
    color = color or C['ink']
    lv0 = pts[0][1]
    d = [f'M {x0 + pts[0][0]} {y + (0 if lv0 else h)}']
    for (x, lv), (_, plv) in zip(pts[1:], pts[:-1]):
        d.append(f'L {x0 + x} {y + (0 if plv else h)} L {x0 + x} {y + (0 if lv else h)}')
    s.path(' '.join(d), color, sw)


def bus(s, x, y, w, label, h=10, kind='idle', size=5.8):
    fill = {'idle': C['grey_bg'], 'run': C['teal_bg'], 'work': C['amber_bg'], 'ok': C['green_bg'], 'bad': C['red_bg']}[kind]
    s.path(f'M {x} {y + h/2} L {x + 2} {y} L {x + w - 2} {y} L {x + w} {y + h/2} L {x + w - 2} {y + h} L {x + 2} {y + h} Z',
           C['muted'], 0.7, fill=fill)
    s.text(x + w / 2, y + h - 2.5, label, size=size)


@fig('wave-spi')
def _():
    s = Svg(600, 150, 'f61a', 'SPI mode 3 burst read from the IMU: chip select low, the first byte carries the read bit '
            'and register address on MOSI, then the IMU shifts out 16 data bytes on MISO while SCK toggles')
    x0 = 70
    for i, n in enumerate(['CS', 'SCK', 'MOSI', 'MISO']):
        s.text(60, 26 + i * 26, n, size=6.6, anchor='end', weight=600)
    wave(s, x0, 20, [(0, 1), (12, 0), (500, 1), (515, 1)])
    pts = [(0, 1)]
    for k in range(24):
        pts += [(20 + k * 10, 0), (25 + k * 10, 1)]
    pts += [(270, 1)]
    wave(s, x0, 46, pts)
    s.text(x0 + 290, 54, '... 17 x 8 clocks', size=6, anchor='start', fill=C['muted'])
    pts2 = [(0, 1)]
    for k in range(4):
        pts2 += [(400 + k * 10, 0), (405 + k * 10, 1)]
    pts2 += [(445, 1), (515, 1)]
    wave(s, x0, 46, pts2)
    bus(s, x0 + 18, 72, 80, '0x80 | 0x22: read, reg', kind='work')
    bus(s, x0 + 98, 72, 150, 'don\'t care (0x00 while reading)', kind='idle')
    bus(s, x0 + 98, 98, 80, 'gyro X hi', kind='run')
    bus(s, x0 + 178, 98, 80, 'gyro X lo', kind='run')
    s.text(x0 + 290, 106, '...', size=7, anchor='start')
    bus(s, x0 + 395, 98, 90, 'counter lo (byte 16)', kind='run')
    s.text(300, 128, 'Mode 3 (CPOL=1, CPHA=1): clock idles high, data changes on the falling edge and is sampled on the '
           'rising edge.', size=6.2)
    s.text(300, 140, 'Full duplex: every byte out is a byte in, so a read needs dummy bytes on MOSI. One burst = '
           '17 bytes = 13.6 us at 10 MHz.', size=6.2, fill=C['muted'])
    return s.render()


@fig('wave-i2c')
def _():
    s = Svg(600, 150, 'f61b', 'I2C register read: start condition, 7-bit address with write bit, ACK, register byte, '
            'repeated start, address with read bit, data byte, NACK and stop; the slave may hold SCL low to stretch the clock')
    x0 = 70
    s.text(60, 26, 'SCL', size=6.6, anchor='end', weight=600)
    s.text(60, 56, 'SDA', size=6.6, anchor='end', weight=600)
    pts = [(0, 1), (22, 0)]
    for k in range(9):
        pts += [(30 + k * 12, 1), (36 + k * 12, 0)]
    pts += [(150, 0), (168, 1), (182, 1), (186, 0)]
    for k in range(9):
        pts += [(192 + k * 12, 1), (198 + k * 12, 0)]
    pts += [(305, 0), (330, 0), (338, 1), (350, 1), (354, 0)]
    for k in range(9):
        pts += [(360 + k * 12, 1), (366 + k * 12, 0)]
    pts += [(475, 1), (515, 1)]
    wave(s, x0, 20, pts)
    s.rect(x0 + 305, 16, 25, 18, fill=C['amber_bg'], stroke='none', rx=1)
    s.text(x0 + 317, 12, 'stretch', size=5.6, fill=C['amber_d'])
    wave(s, x0, 50, [(0, 1), (14, 0), (26, 0), (515, 0)], color=C['line'], sw=0.3)
    bus(s, x0 + 26, 50, 96, 'addr 0x50 + W', kind='work', size=5.6)
    bus(s, x0 + 122, 50, 14, 'A', kind='ok', size=5.6)
    bus(s, x0 + 140, 50, 26, 'reg', kind='work', size=5.6)
    bus(s, x0 + 172, 50, 14, 'Sr', kind='bad', size=5.6)
    bus(s, x0 + 188, 50, 96, 'addr 0x50 + R', kind='work', size=5.6)
    bus(s, x0 + 284, 50, 14, 'A', kind='ok', size=5.6)
    bus(s, x0 + 356, 50, 96, 'data from slave', kind='run', size=5.6)
    bus(s, x0 + 452, 50, 14, 'N', kind='idle', size=5.6)
    bus(s, x0 + 470, 50, 18, 'P', kind='bad', size=5.6)
    bus(s, x0 + 2, 50, 18, 'S', kind='bad', size=5.6)
    s.text(300, 86, 'S = start (SDA falls while SCL high), Sr = repeated start, A = ACK (receiver pulls SDA low), '
           'N = NACK, P = stop (SDA rises while SCL high).', size=6.2)
    s.text(300, 100, 'Both lines are open-drain with pull-ups: any device can pull low, nobody drives high. That '
           'makes ACK, arbitration and stretching possible,', size=6.2)
    s.text(300, 110, 'and it makes the rise time an RC curve: 400 kHz allows 300 ns, so 100 pF of bus needs '
           'at most ~3.5 kOhm pull-ups.', size=6.2)
    s.text(300, 126, 'A slave reset mid-byte can hold SDA low forever: recover by clocking SCL up to 9 times as GPIO, '
           'then sending a stop.', size=6.2, fill=C['red'])
    return s.render()


@fig('wave-uart')
def _():
    s = Svg(600, 120, 'f61c', 'UART frame for the byte 0x4B at 8N1: idle high, a start bit, eight data bits least '
            'significant first, a stop bit; the receiver samples each bit in its middle using a clock 16 times the baud rate')
    x0 = 70
    s.text(60, 30, 'TX', size=6.6, anchor='end', weight=600)
    bits = [1, 0] + [(0x4B >> i) & 1 for i in range(8)] + [1, 1]
    w = 40
    pts = [(0, 1)]
    for i, b in enumerate(bits):
        pts.append((i * w + (0 if i else 0), b))
    pts = [(0, 1)] + [(i * w, b) for i, b in enumerate(bits)] + [(len(bits) * w - 10, 1)]
    wave(s, x0, 24, pts, h=12)
    labels = ['idle', 'start', 'b0=1', 'b1=1', 'b2=0', 'b3=1', 'b4=0', 'b5=0', 'b6=1', 'b7=0', 'stop', 'idle']
    for i, l in enumerate(labels):
        s.text(x0 + i * w + w / 2, 50, l, size=5.9, fill=C['muted'] if l == 'idle' else C['ink'])
        if 1 <= i <= 10:
            s.line(x0 + i * w + w / 2, 18, x0 + i * w + w / 2, 40, C['teal'], 0.6, dash='1.5 1.5')
    s.text(300, 70, 'Dotted lines: the receiver resynchronises on the start-bit edge and samples each bit in its middle '
           '(at 8, 24, 40 ... of 16 sub-clocks).', size=6.2)
    s.text(300, 82, 'No clock wire: both sides must agree on the rate. By the stop bit (9.5 bit times later) the '
           'accumulated error must stay under half a bit,', size=6.2)
    s.text(300, 92, 'so the two clocks together may differ by about 5 %; leave each side about 2 %.', size=6.2)
    s.text(300, 108, '80 MHz / (16 x 115200) = 43.4 -> divider 43 -> +0.94 % error; 16 MHz -> divider 9 -> -3.55 %, '
           'too much for comfort.', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 6.2 CAN controller
@fig('can-ctrl')
def _():
    s = Svg(600, 220, 'f62', 'Inside a CAN controller: the CPU writes frames into transmit mailboxes, the controller '
            'picks the lowest identifier, the protocol engine handles bit timing, stuffing, CRC, ACK and error counters, '
            'and received frames pass acceptance filters into receive FIFOs that raise interrupts')
    s.box(16, 30, 92, 150, 'CPU / driver', ['writes ID, DLC,', 'data, sets TXRQ', '', 'reads RX FIFO,', 'releases it', '',
          'ISRs: TX done,', 'RX pending,', 'error / bus-off'], kind='run', size=6)
    s.box(140, 22, 120, 76, 'TX mailboxes (3)', ['#0 ID 0x1A0', '#1 empty', '#2 empty',
          'or a TX FIFO/queue in RAM', '(CAN FD: message RAM)'], kind='work', size=6)
    s.box(140, 110, 120, 80, 'RX side', ['acceptance filters:', 'ID + mask or ID lists', '-> FIFO 0 (3 deep)',
          '-> FIFO 1 (3 deep)', 'overrun if not read'], kind='ok', size=6)
    s.box(292, 22, 120, 52, 'TX arbitration', ['lowest ID of all filled', 'mailboxes goes first', '(or FIFO order)'],
          kind='work', size=6)
    s.box(292, 86, 120, 104, 'Protocol engine', ['bit timing: prescaler,', 'TSEG1, TSEG2, SJW', 'stuffing, CRC, ACK',
          'error counters TEC/REC', 'error-active -> passive', '-> bus-off at TEC > 255'], kind='lock', size=6)
    s.box(444, 86, 66, 52, 'TX / RX pins', ['logic level', '(3.3 V)'], kind='idle', size=6)
    s.box(530, 76, 58, 72, 'Trans-', ['ceiver', 'CAN_H', 'CAN_L', 'bus'], kind='idle', size=6)
    s.line(108, 60, 140, 60, C['teal'], 1.1, arrow='t')
    s.line(140, 150, 108, 150, C['green'], 1.1, arrow='g')
    s.line(260, 48, 292, 48, C['amber'], 1.1, arrow='a')
    s.line(352, 74, 352, 86, C['amber'], 1.1, arrow='a')
    s.line(292, 150, 260, 150, C['green'], 1.1, arrow='g')
    s.line(412, 112, 444, 112, C['ink'], 1.0, arrow='k', start_arrow=True)
    s.line(510, 112, 530, 112, C['ink'], 1.0, arrow='k', start_arrow=True)
    s.text(300, 205, 'Bit timing at 80 MHz, 500 kbit/s: prescaler 10 -> tq = 125 ns; 1 + 13 + 2 = 16 tq; sample point '
           '87.5 %. Physical layer and arbitration on the wire: see the networks chapter.', size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 7.1 DMA and cache coherence stepper
@fig('cache-steps')
def _():
    s = Svg(600, 210, 'f71', 'Step-through of the DMA cache-coherence problem on a Cortex-M7: a cached copy of the '
            'receive buffer goes stale when DMA writes SRAM behind the cache; invalidation fixes reads, cleaning fixes '
            'transmit buffers', svg_id='cache-svg')
    s.raw('<style>#cache-svg [data-step]:not(.on){opacity:0}</style>')
    s.box(20, 30, 150, 110, None, [], kind='run')
    s.text(95, 44, 'CPU + D-cache', size=6.8, weight=600)
    s.box(240, 30, 130, 110, None, [], kind='idle')
    s.text(305, 44, 'SRAM (rx_buf)', size=6.8, weight=600)
    s.box(440, 30, 140, 110, 'DMA + SPI1', ['writes SRAM directly,', 'never sees the cache'], kind='work', size=6)
    s.text(95, 62, 'cache line (32 B)', size=6, fill=C['muted'])
    s.text(305, 62, 'buffer in RAM', size=6, fill=C['muted'])

    def cell(x, y, txt, kind):
        s.rect(x, y, 100, 18, fill={'old': C['grey_bg'], 'new': C['green_bg'], 'bad': C['red_bg'], 'dirty': C['amber_bg']}[kind],
               stroke=C['line'], rx=2)
        s.text(x + 50, y + 12, txt, size=6.2, mono=True)
    s.g(step='1'); cell(45, 70, 'A A A A (old)', 'old'); cell(255, 70, 'A A A A', 'old')
    s.line(240, 79, 170, 79, C['teal'], 1.1, arrow='t'); s.text(205, 74, 'line fill', size=5.8)
    s.text(300, 165, '1. The CPU read rx_buf once (or the buffer was used before): its line is now in the D-cache.', size=6.4)
    s.end()
    s.g(step='2'); cell(45, 70, 'A A A A (old)', 'old'); cell(255, 70, 'B B B B (new)', 'new')
    s.line(440, 79, 370, 79, C['amber'], 1.2, arrow='a'); s.text(405, 74, 'DMA write', size=5.8)
    s.text(300, 165, '2. DMA writes the new IMU burst into SRAM. The cache is not told; its copy still says A.', size=6.4)
    s.end()
    s.g(step='3'); cell(45, 70, 'A A A A  HIT', 'bad'); cell(255, 70, 'B B B B', 'new')
    s.text(300, 165, '3. The CPU reads rx_buf: cache hit, stale data A. The filter processes last millisecond’s '
           'sample again.', size=6.4, fill=C['red'])
    s.end()
    s.g(step='4'); cell(45, 70, '(invalid)', 'old'); cell(255, 70, 'B B B B', 'new')
    s.line(240, 79, 170, 79, C['teal'], 1.1, arrow='t'); s.text(205, 74, 'refill', size=5.8)
    s.text(300, 165, '4. Fix for receive: invalidate the buffer’s lines after DMA completes (SCB_InvalidateDCache_by_Addr), '
           'then read: miss, refill, B.', size=6.2, fill=C['green_d'])
    s.end()
    s.g(step='5'); cell(45, 70, 'F F F F dirty', 'dirty'); cell(255, 70, 'x x x x (old)', 'old')
    s.line(440, 79, 370, 79, C['amber'], 1.2, arrow='a', start_arrow=True); s.text(405, 74, 'DMA read', size=5.8)
    s.text(300, 165, '5. Transmit: the CPU wrote frame F into a write-back cache; SRAM still holds old bytes. Clean '
           '(SCB_CleanDCache_by_Addr)', size=6.2)
    s.text(300, 176, 'before starting the DMA, or the peripheral sends old data.', size=6.2)
    s.end()
    s.g(step='6'); cell(45, 70, 'rx | neighbour', 'bad'); cell(255, 70, 'rx | neighbour', 'old')
    s.text(300, 165, '6. Partial lines: invalidating a 32-B line that also holds another variable throws away that '
           'variable’s unwritten update.', size=6.2, fill=C['red'])
    s.text(300, 176, 'Align DMA buffers to 32 B and round their size up to 32 B; or put them in a non-cacheable MPU region.',
           size=6.2)
    s.end()
    s.text(300, 200, 'Cortex-M7 D-cache: 4-way, 32-byte lines, write-back by default. Cortex-M0/M3/M4 have no '
           'D-cache in the core (some vendors add one on the bus).', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 7.2 MPU regions
@fig('mpu-map')
def _():
    s = Svg(600, 200, 'f72', 'MPU configuration of the running example: overlapping regions with the higher region number '
            'winning; flash read-only and executable, SRAM read-write never-execute, DMA buffers non-cacheable, '
            'peripherals device memory, and a no-access stack guard')
    rows = [('7', 'stack guard 256 B @ 0x2000_0000', 'no access, XN', 'bad'),
            ('6', '.dma 1 KB @ 0x2000_1000 region', 'Normal, non-cacheable, shareable, XN', 'wait'),
            ('3', 'peripherals 512 MB @ 0x4000_0000', 'Device, XN, privileged RW', 'work'),
            ('2', 'SRAM 256 KB @ 0x2000_0000', 'Normal, write-back cacheable, RW, XN', 'ok'),
            ('1', 'flash 1 MB @ 0x0000_0000', 'Normal, cacheable, read-only, executable', 'run'),
            ('bg', 'everything else (PRIVDEFENA)', 'default map for privileged code; unprivileged: fault', 'idle')]
    for i, (n, a, b, k) in enumerate(rows):
        y = 16 + i * 26
        s.box(30, y, 34, 22, n, [], kind=k, size=6.6)
        s.box(72, y, 200, 22, None, [], kind=k)
        s.text(80, y + 14, a, size=6.2, anchor='start')
        s.text(280, y + 14, b, size=6.2, anchor='start')
    s.text(300, 180, 'Overlaps are allowed: where regions overlap, the higher number wins (region 7 cuts a hole in region 2). '
           'Armv7-M: 8 or 16 regions,', size=6.1)
    s.text(300, 191, 'size a power of two from 32 B and base aligned to the size; Armv8-M (M33, M55): base and limit '
           'at 32-B granularity, no power-of-two rule, overlaps fault.', size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 8.1 HardFault walkthrough (stepper)
@fig('hf-walk')
def _():
    s = Svg(600, 250, 'f81', 'Step-through of a real HardFault from the demo firmware: the stacked frame, the fault '
            'status registers and how PC, LR, CFSR and BFAR lead from the crash to a DMA buffer overrun',
            svg_id='hf-svg')
    s.raw('<style>#hf-svg [data-step]:not(.on){opacity:0}</style>')
    s.text(90, 14, 'Stacked frame at 0x2000_0FC8', size=6.6, weight=600)
    fr = [('R0', '0x37012A0C'), ('R1', '0x000001A0'), ('R2', '0x20000FE8'), ('R3', '0x00000008'), ('R12', '0x37012A0C'),
          ('LR', '0x0000057B'), ('PC', '0x000001F6'), ('xPSR', '0x21000000')]
    for i, (r, v) in enumerate(fr):
        y = 20 + i * 15
        s.rect(30, y, 120, 14, fill=C['grey_bg'], stroke=C['line'], rx=1.5)
        s.text(36, y + 10, r, size=6.2, anchor='start', weight=600)
        s.text(144, y + 10, v, size=6.2, anchor='end', mono=True)
    s.text(90, 150, 'Fault status (SCB)', size=6.6, weight=600)
    fs = [('HFSR', '0x40000000'), ('CFSR', '0x00008200'), ('BFAR', '0x37012A0C'), ('EXC_RETURN', '0xFFFFFFF9')]
    for i, (r, v) in enumerate(fs):
        y = 156 + i * 15
        s.rect(30, y, 120, 14, fill=C['grey_bg'], stroke=C['line'], rx=1.5)
        s.text(36, y + 10, r, size=6.2, anchor='start', weight=600)
        s.text(144, y + 10, v, size=6.2, anchor='end', mono=True)

    def hl(y, h=14, color=C['red']):
        s.rect(27, y - 2, 126, h + 4, fill='none', stroke=color, sw=1.6, rx=3)

    def note(lines, color=C['ink']):
        for i, l in enumerate(lines):
            s.text(176, 34 + i * 12, l, size=6.4, anchor='start', fill=color,
                   mono=l.startswith('  '))
    s.g(step='1'); hl(156); hl(201)
    note(['1. Which fault, and from where?', 'HFSR = 0x4000_0000: FORCED. A configurable fault (Bus/Mem/Usage) was',
          'escalated because its own handler is disabled. Look in CFSR for the real cause.',
          'EXC_RETURN = 0xFFFF_FFF9: the fault happened in thread mode on the MSP, so the',
          'frame is on the MSP. xPSR IPSR field = 0: not inside an interrupt handler.'])
    s.end()
    s.g(step='2'); hl(171); hl(186)
    note(['2. What kind of fault?', 'CFSR = 0x0000_8200: BusFault byte = 0x82 -> PRECISERR (bit 9) + BFARVALID (bit 15).',
          'A precise data bus error: the instruction that faulted is exactly the stacked PC,',
          'and BFAR holds the address it tried to access: 0x3701_2A0C. Nothing is mapped there.'])
    s.end()
    s.g(step='3'); hl(110)
    note(['3. Which instruction?', 'PC = 0x0000_01F6. arm-none-eabi-addr2line -f -e fw.elf 0x1F6:',
          '  can_send  app.c:54', 'Disassembly at 0x1F6:', '  ldr r0, [r0, #0]     ; can->TSR, the mailbox-empty check',
          'So can_send read the TSR register through a pointer can = 0x3701_2A0C (R0).'])
    s.end()
    s.g(step='4'); hl(95)
    note(['4. Who called it, with what?', 'LR = 0x0000_057B (Thumb bit set) -> return address 0x57A in main:',
          '  main.c:158   can_send(drv.can, 0x1A0, frame, 8);', 'R1 = 0x1A0 (the CAN id) and R3 = 8 (the length) match',
          'that call. So drv.can itself was wrong when main used it.'])
    s.end()
    s.g(step='5'); hl(20, 14, C['amber'])
    note(['5. Where did 0x3701_2A0C come from?', 'Little-endian bytes 0C 2A 01 37 = IMU temperature (0x0C2A) and frame',
          'counter (0x0137): bytes 12 to 15 of the IMU burst. The DMA moved 16 bytes into',
          'rx[12]; the last 4 landed on the next field, drv.can. Root cause: buffer size',
          'versus DMA count. Fix the size, and assert count <= sizeof(buffer) in the driver.'], C['amber_d'])
    s.end()
    s.text(380, 236, 'All values are the real output of DEMO 3 (experiments/qemu_output.txt).', size=6, fill=C['muted'],
           italic=True)
    return s.render()


# ---------------------------------------------------------------- 8.2 worst-case stack depth
@fig('stack-depth')
def _():
    s = Svg(600, 220, 'f82', 'Worst-case stack depth of the demo firmware: the call tree with each function\'s frame size '
            'from -fstack-usage, the deepest path of 184 bytes (equal to the painted high-water mark), and the extra '
            'frames that nested interrupts add on top')
    nodes = [(20, 20, 'Reset_Handler', 8), (20, 56, 'main', 40), (20, 92, 'app_step', 40),
             (140, 128, 'imu_convert', 8), (140, 152, 'filter_update', 0), (140, 176, 'can_pack', 8),
             (20, 128, 'log_frame', 96), (20, 164, 'uart_puts', 0), (250, 128, 'can_send', 0)]
    hot = {'Reset_Handler', 'main', 'app_step', 'log_frame', 'uart_puts'}
    for x, y, n, b in nodes:
        s.box(x, y, 104, 20, None, [], kind='bad' if n in hot else 'idle')
        s.text(x + 6, y + 13, n, size=6.3, anchor='start', mono=True)
        s.text(x + 98, y + 13, f'{b} B', size=6.3, anchor='end', weight=600)
    s.line(72, 40, 72, 56, C['red'], 1.1, arrow='r')
    s.line(72, 76, 72, 92, C['red'], 1.1, arrow='r')
    s.line(72, 112, 72, 128, C['red'], 1.1, arrow='r')
    s.line(72, 148, 72, 164, C['red'], 1.1, arrow='r')
    s.path('M 124 102 L 132 102 L 132 186 L 140 186', C['muted'], 0.8)
    s.line(132, 138, 140, 138, C['muted'], 0.8)
    s.line(132, 162, 140, 162, C['muted'], 0.8)
    s.path('M 124 102 L 302 102 L 302 128', C['muted'], 0.8, arrow='m')
    s.text(72, 202, 'deepest path: 8 + 40 + 40 + 96 = 184 B', size=6.4, fill=C['red'], weight=600)
    s.text(72, 212, 'painted stack, measured in QEMU: 184 B', size=6.2, fill=C['muted'])
    # stack bar
    s.text(480, 14, 'Budget for the 4 KB main stack', size=6.6, weight=600)
    x, w, y0, scale = 400, 70, 196, 0.25
    y = y0
    for b_, lab, k in [(184, 'thread path: 184 B', 'bad'), (76, 'ISR level 1: 32 + 4 + 40', 'work'),
                       (76, 'ISR level 2 (nested)', 'work'), (76, 'ISR level 3 (nested)', 'work')]:
        h = b_ * scale
        s.rect(x, y - h, w, h, fill={'bad': C['red_bg'], 'work': C['amber_bg']}[k], stroke=C['line'], rx=1)
        s.text(x + w + 6, y - h / 2 + 2, lab, size=6, anchor='start')
        y -= h
    s.rect(x, y - 22, w, 20, fill=C['grey_bg'], stroke=C['line'], rx=2, extra='stroke-dasharray="2 2"')
    s.text(x + w / 2, y - 9, '3684 B spare', size=6)
    s.text(x + w / 2, y0 + 10, 'initial SP (top of stack)', size=5.8, fill=C['muted'])
    s.box(150, 16, 214, 72, 'Rules for the sum', ['one interrupt frame per preemption level,',
          'not per interrupt: same-priority ISRs never nest', '104 B instead of 32 B if FP context is active',
          '+4 B alignment pad, + each ISR\'s own deepest path', '3 levels, no FP: 412 B; with FP: 628 B'],
          kind='idle', size=5.9, align='start')
    return s.render()


# ---------------------------------------------------------------- 9.1 bootloader and the jump
@fig('boot-jump')
def _():
    s = Svg(600, 236, 'f91', 'Flash layout with a bootloader and an application, each with its own vector table, and the '
            'steps the bootloader takes to start the application: check, de-initialise, relocate the vector table, '
            'load the stack pointer, jump')
    lay = [(0, 50, 'Bootloader 32 KB', ['own vector table at 0x0000_0000', 'flash driver, UDS/CAN, checks'], 'lock'),
           (50, 30, 'App header @ 0x0000_8000', ['magic, length, version, CRC-32'], 'work'),
           (80, 60, 'Application', ['vector table @ 0x0000_8100', 'code, constants, .data image'], 'run'),
           (140, 30, 'Data / EEPROM emulation', ['calibration, DTCs, counters'], 'idle')]
    for y, h, t, r, k in lay:
        s.box(30, 20 + y, 190, h - 3, t, r, kind=k, size=6)
    s.text(26, 26, '0x0', size=5.8, anchor='end', mono=True, fill=C['muted'])
    s.text(26, 74, '0x8000', size=5.8, anchor='end', mono=True, fill=C['muted'])
    steps = ['1. Decide: stay (update requested, button, flag in .noinit) or start the app',
             '2. Validate the app: header magic, length, CRC (secure boot: signature)',
             '3. Undo what the bootloader set up: stop SysTick, DMA, peripherals; mask IRQs;',
             '    clear all NVIC enable and pending bits; restore clocks if the app expects reset state',
             '4. SCB->VTOR = 0x0000_8100 (the app\'s vector table)',
             '5. __set_MSP(*(uint32_t *)0x8100): the app\'s initial stack pointer',
             '6. jump to *(uint32_t *)0x8104: the app\'s Reset_Handler (Thumb bit set)',
             '7. The app runs its own startup code as if it came from reset']
    for i, t in enumerate(steps):
        s.text(250, 30 + i * 15, t, size=6.3, anchor='start', fill=C['ink'] if not t.startswith('    ') else C['ink'])
    s.path('M 220 44 C 236 44, 236 120, 220 120', C['teal'], 1.2, arrow='t')
    s.text(300, 212, 'Most "the app works when flashed directly but not behind the bootloader" bugs are step 3 '
           '(an interrupt left enabled fires into the app\'s table', size=6.2, fill=C['red'])
    s.text(300, 223, 'before the app set it up) or step 4 (VTOR not moved, or the app linked for 0x0).', size=6.2,
           fill=C['red'])
    return s.render()


# ---------------------------------------------------------------- 10.1 bytes: padding, endianness, CAN payload
@fig('bytes')
def _():
    s = Svg(600, 200, 'f101', 'Three views of bytes: a C struct with natural alignment (12 bytes) versus packed (7 bytes); '
            'the 32-bit value 0x12345678 in little-endian memory and big-endian on the wire; and the running example\'s '
            'CAN payload with real values')
    W = 30

    def cell(x, y, t, k, w=W):
        s.rect(x, y, w - 1, 18, fill={'pad': C['grey_bg'], 'a': C['teal_bg'], 'b': C['amber_bg'], 'c': C['green_bg'],
               'd': C['violet_bg'], 'r': C['red_bg']}[k], stroke=C['line'], rx=1.5)
        s.text(x + (w - 1) / 2, y + 12, t, size=6, mono=True)
    s.text(16, 26, 'natural', size=6.4, anchor='start', weight=600)
    xs = 110
    for i, (t, k) in enumerate([('type', 'a'), ('pad', 'pad'), ('pad', 'pad'), ('pad', 'pad'), ('val0', 'b'),
                                 ('val1', 'b'), ('val2', 'b'), ('val3', 'b'), ('crc0', 'c'), ('crc1', 'c'),
                                 ('pad', 'pad'), ('pad', 'pad')]):
        cell(xs + i * W, 14, t, k)
    s.text(xs + 12 * W + 6, 26, '12 B: value at offset 4', size=6.2, anchor='start')
    s.text(16, 50, 'packed', size=6.4, anchor='start', weight=600)
    for i, (t, k) in enumerate([('type', 'a'), ('val0', 'b'), ('val1', 'b'), ('val2', 'b'), ('val3', 'b'),
                                 ('crc0', 'c'), ('crc1', 'c')]):
        cell(xs + i * W, 38, t, k)
    s.text(xs + 7 * W + 6, 50, '7 B: value at offset 1 (unaligned)', size=6.2, anchor='start')

    s.text(16, 88, 'little-endian', size=6.4, anchor='start', weight=600)
    s.text(16, 97, 'memory (Cortex-M)', size=5.8, anchor='start', fill=C['muted'])
    for i, t in enumerate(['78', '56', '34', '12']):
        cell(xs + i * W, 80, t, 'b')
    s.text(16, 120, 'big-endian', size=6.4, anchor='start', weight=600)
    s.text(16, 129, 'wire, many sensors', size=5.8, anchor='start', fill=C['muted'])
    for i, t in enumerate(['12', '34', '56', '78']):
        cell(xs + i * W, 112, t, 'b')
    s.text(xs + 4 * W + 8, 92, 'address n, n+1, n+2, n+3 of 0x12345678', size=6.1, anchor='start')
    s.text(xs + 4 * W + 8, 124, 'REV swaps in one instruction; shifts express it portably', size=6.1, anchor='start')

    s.text(16, 160, 'CAN 0x1A0', size=6.4, anchor='start', weight=600)
    s.text(16, 169, 'payload', size=5.8, anchor='start', fill=C['muted'])
    W2 = 50
    for i, (t, k) in enumerate([('F9', 'a'), ('06', 'a'), ('B2', 'b'), ('00', 'b'), ('00', 'pad'), ('00', 'pad'),
                                 ('01', 'd'), ('60', 'r')]):
        cell(xs + i * W2, 152, t, k, W2)
        s.text(xs + i * W2 + 24, 148, f'byte {i}', size=5.6, fill=C['muted'])
    labs = [(xs + 50, 'yaw 1785 = 17.85 deg/s'), (xs + 150, 'accel 178 = 0.178 g'),
            (xs + 325, 'alive 1'), (xs + 375, 'CRC-8')]
    for x, t in labs:
        s.text(x, 184, t, size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 11.1 debug architecture
@fig('debug-arch')
def _():
    s = Svg(600, 220, 'f111', 'Debug architecture of a Cortex-M: the probe talks SWD or JTAG to the debug port, a memory '
            'access port reads and writes memory while the core runs, the core debug unit halts and steps, FPB sets '
            'breakpoints, DWT watchpoints and the cycle counter, ITM sends printf-like data out over SWO')
    s.box(14, 80, 80, 60, 'Probe', ['USB to host', 'GDB server'], kind='idle', size=6)
    s.box(130, 80, 90, 60, 'Debug port', ['SWD: SWDIO, SWCLK', 'or JTAG: 4-5 pins'], kind='run', size=6)
    s.line(94, 104, 130, 104, C['ink'], 1.1, arrow='k', start_arrow=True)
    s.text(112, 98, 'SWD', size=5.8)
    s.box(256, 20, 150, 46, 'MEM-AP', ['read/write any address via', 'the bus matrix, even while running'], kind='run',
          size=6)
    s.box(256, 76, 150, 34, 'Core debug (DHCSR)', ['halt, step, read registers'], kind='work', size=6)
    s.box(256, 118, 150, 34, 'FPB', ['hardware breakpoints (4-8)', ], kind='work', size=6)
    s.box(256, 160, 150, 42, 'DWT', ['watchpoints (2-4 comparators)', 'CYCCNT cycle counter, PC sampling'], kind='work',
          size=6)
    for y in (43, 93, 135, 181):
        s.path(f'M 220 110 C 238 110, 238 {y}, 256 {y}', C['muted'], 0.9, arrow='m')
    s.box(440, 20, 146, 46, 'Memory, peripherals', ['flash, RAM, registers'], kind='idle', size=6)
    s.line(406, 43, 440, 43, C['ink'], 1.0, arrow='k')
    s.box(440, 96, 146, 50, 'ITM', ['32 stimulus ports: a write', 'to a port = a trace packet'], kind='ok', size=6)
    s.box(440, 158, 146, 44, 'TPIU -> SWO pin', ['one-wire trace output', '(ETM: instruction trace, 4+ pins)'],
          kind='ok', size=6)
    s.line(513, 146, 513, 158, C['green'], 1.0, arrow='g')
    s.line(406, 181, 440, 175, C['green'], 0.9, arrow='g')
    s.path('M 586 180 C 600 216, 60 216, 54 140', C['green'], 0.9, dash='3 2', arrow='g')
    s.text(300, 214, 'SWO back to the probe', size=5.8, fill=C['green_d'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
