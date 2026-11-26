#!/usr/bin/env python3
"""Every derived number quoted in the bare-metal chapter. Run: python3 fw_numbers.py > fw_numbers_output.txt"""
import math

print('== UART baud rate error (oversampling 16 and 8, integer divider)')
for fclk in (80e6, 16e6):
    for baud in (115200, 921600, 1e6):
        for ov in (16, 8):
            div = round(fclk / (ov * baud)); act = fclk / (ov * div)
            print(f'  fclk {fclk/1e6:.0f} MHz baud {baud:>8.0f} ov{ov:<2}: div {div:4d} actual {act:10.1f} error {100*(act-baud)/baud:+6.2f} %')
print('  tolerance: a 10-bit frame must not drift more than about half a bit at the last sample -> ~ +/-4-5 % total, ~2 % per side')

print('== PWM: timer clock 200 MHz')
for f in (1e3, 20e3, 100e3, 1e6):
    counts = 200e6 / f
    print(f'  {f/1e3:7.0f} kHz: ARR+1 = {counts:8.0f} counts -> {math.log2(counts):5.1f} bit duty resolution')

print('== ADC sampling time for 1/4 LSB settling at 12 bit: t >= (Rs+Radc)*C*ln(2^(N+2))')
for rs in (1e3, 10e3, 50e3):
    t = (rs + 1e3) * 5e-12 * math.log(2 ** 14)
    print(f'  Rs {rs/1e3:4.0f} kOhm, Radc 1 kOhm, C 5 pF: {t*1e9:6.0f} ns')

print('== I2C pull-up: rise time 30->70 % = 0.8473 RC')
for mode, tr in (('100 kHz', 1000e-9), ('400 kHz', 300e-9), ('1 MHz', 120e-9)):
    for c in (50e-12, 100e-12, 200e-12):
        print(f'  {mode:7s} tr<={tr*1e9:5.0f} ns, Cbus {c*1e12:3.0f} pF: Rmax {tr/(0.8473*c)/1e3:6.2f} kOhm')
print(f'  Rmin at 3.3 V, VOL 0.4 V, 3 mA sink: {(3.3-0.4)/3e-3:.0f} Ohm')

print('== SPI burst of the running example: 1 command byte + 16 data bytes')
for f in (1e6, 10e6, 20e6):
    print(f'  SCK {f/1e6:4.0f} MHz: {17*8/f*1e6:6.1f} us on the wire')
print(f'  CPU-driven at ~0.3 us of code per byte (300 MHz, ~100 cycles with ISR entry/exit): {17*0.3:.1f} us of CPU per burst, x1000/s = {17*0.3*1000/1e4:.2f} % CPU (DMA: ~2 short ISRs instead)')

print('== CAN: 8-byte standard frame')
nom = 1 + 11 + 1 + 1 + 1 + 4 + 64 + 15 + 1 + 1 + 1 + 7 + 3     # incl. 3-bit interframe space
stuffable = 1 + 11 + 1 + 1 + 1 + 4 + 64 + 15
worst = nom + (stuffable - 1) // 4
for br in (125e3, 500e3):
    print(f'  {br/1e3:.0f} kbit/s: {nom} bits nominal ({nom/br*1e6:.0f} us), worst stuffed {worst} bits ({worst/br*1e6:.0f} us); 100 Hz -> bus load {100*worst/br*100:.2f} %')
print('  bit timing 80 MHz CAN clock, 500 kbit/s: prescaler 10 -> tq 125 ns, 16 tq = 1 sync + 13 tseg1 + 2 tseg2, sample point 87.5 %')

print('== Interrupt latency and clocks')
for f in (48e6, 300e6, 600e6):
    print(f'  {f/1e6:4.0f} MHz: 12 cycles = {12/f*1e9:5.1f} ns; 1 ms tick = {f/1e3:.0f} cycles')
for ta in (25e-9,):
    for f in (24e6, 72e6, 168e6, 300e6):
        print(f'  flash access {ta*1e9:.0f} ns at {f/1e6:.0f} MHz: {max(0, math.ceil(ta*f) - 1)} wait states')

print('== Watchdog: 32 kHz LSI, prescaler 32 -> 1 kHz; reload 100 -> 100 ms; window 75..100 ms')
print(f'  timeout = {100 / (32000/32) * 1e3:.0f} ms')

print('== Stack frames (bytes): basic 8 words =', 8*4, '; extended with FP: 8 + 17 FP words (S0-S15, FPSCR, reserved) + ... =', 26*4)

print('== Cache line padding: 16-byte DMA buffer occupies one 32-byte line; align and size to 32')
