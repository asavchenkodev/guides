"""Figures for ch/linux.html (inline SVG). Run through tools/write/assemble.py."""
from svglib import Svg, Timeline, C, KIND

FIGS = {}
NB = '\u00a0'


def ind(rows):
    """Keep leading spaces of code lines (SVG collapses normal spaces)."""
    return [NB * (len(r) - len(r.lstrip(' '))) + r.lstrip(' ') for r in rows]


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


# ---------------------------------------------------------------- chapter 1
@fig('kernel-map')
def _():
    s = Svg(520, 268, 'f11', 'Map of the Linux kernel between applications and hardware')
    # user space
    s.rect(8, 8, 504, 62, C['teal_bg'], C['teal'], rx=5)
    s.text(16, 21, 'User space (EL0) — each process in its own virtual address space', size=7.2, weight=700, anchor='start', fill=C['teal_d'])
    for i, name in enumerate(['camera service', 'perception', 'diagnostics', 'systemd', 'shell, tools']):
        s.box(16 + i * 99, 27, 91, 18, None, [name], 'run', size=6.6)
    s.box(16, 49, 487, 15, None, ['C library (glibc / musl) · libstdc++ · libdrm · libv4l2 · middleware: thin wrappers that end in system calls'], 'idle', size=6.3)
    # boundary
    s.line(8, 82, 512, 82, C['red'], 1.3, dash='5 3')
    s.text(260, 78.5, 'system call interface: read · write · ioctl · mmap · clone · futex · epoll_wait …  (≈450 calls)', size=6.6, fill=C['red'], weight=700)
    # kernel
    s.rect(8, 86, 504, 116, C['navy_bg'], C['ink'], rx=5)
    s.text(16, 99, 'Kernel space (EL1) — one shared address space, full privilege', size=7.2, weight=700, anchor='start')
    subs = [
        ('Processes', ['tasks, clone/exec', 'scheduler classes', 'signals, cgroups']),
        ('Memory', ['page tables, faults', 'page allocator, slab', 'page cache, reclaim']),
        ('Files', ['VFS, ext4, tmpfs', 'block layer, blk-mq', 'procfs, sysfs']),
        ('Networking', ['sockets, TCP/UDP', 'IP, routing, netfilter', 'qdisc, NAPI']),
        ('Drivers', ['V4L2, DRM, ALSA', 'I²C, SPI, PCIe, USB', 'netdev, CAN, GPIO']),
    ]
    for i, (t, rows) in enumerate(subs):
        s.box(16 + i * 99, 106, 91, 56, t, rows, 'work', size=6.2)
    s.box(16, 168, 487, 26, 'Architecture core', ['exception vectors · interrupt controller (GIC) · timers · MMU and cache maintenance · context switch'], 'idle', size=6.2)
    # hardware
    s.rect(8, 214, 504, 46, C['grey_bg'], C['line'], rx=5)
    s.text(16, 226, 'Hardware', size=7.2, weight=700, anchor='start', fill=C['muted'])
    for i, name in enumerate(['CPU cores, MMU', 'DRAM', 'eMMC / UFS', 'Ethernet, CAN', 'CSI-2, ISP, GPU']):
        s.box(16 + i * 99, 232, 91, 20, None, [name], 'idle', size=6.6)
    for i in range(5):
        x = 61.5 + i * 99
        s.line(x, 196, x, 230, C['muted'], 0.9, arrow='a', start_arrow=True)
    return s.render()


# ---------------------------------------------------------------- chapter 2
@fig('syscall')
def _():
    s = Svg(520, 250, 'f21', 'Path of a read system call on arm64 from user space into the kernel and back', svg_id='sc', cls='g-dim')
    s.rect(8, 8, 196, 234, C['teal_bg'], C['teal'], rx=5)
    s.text(106, 21, 'User space, EL0', size=7.5, weight=700, fill=C['teal_d'])
    s.rect(216, 8, 296, 234, C['navy_bg'], C['ink'], rx=5)
    s.text(364, 21, 'Kernel, EL1', size=7.5, weight=700)
    s.line(210, 12, 210, 238, C['red'], 1.3, dash='5 3')
    # step 1
    s.g(step='1')
    s.rect(16, 30, 180, 70, C['paper'], C['teal'], rx=4)
    s.lines(24, 43, ['n = read(fd, buf, 4096);', '', '// glibc wrapper:', 'mov  x0..x2 ← fd, buf, 4096', 'mov  x8, #63   // __NR_read', 'svc  #0'], size=6.6, mono=True, anchor='start', lh=9.2)
    s.end()
    # step 2
    s.g(step='2')
    s.line(196, 92, 224, 44, C['red'], 1.3, arrow='r')
    s.box(226, 30, 278, 34, 'Exception: trap into EL1', ['PC → ELR_EL1, PSTATE → SPSR_EL1, jump to VBAR_EL1 + 0x400'], 'bad', size=6.3)
    s.end()
    s.g(step='3')
    s.box(226, 72, 278, 44, 'Entry code (el0_svc)', ['save x0–x30, SP, PC as pt_regs on the 16 KB kernel stack', 'sys_call_table[x8] → __arm64_sys_read(regs)'], 'work', size=6.3)
    s.end()
    s.g(step='4')
    s.box(226, 124, 278, 44, 'The work: ksys_read → vfs_read → driver', ['check fd and buffer, copy_to_user(); may sleep', '(state S or D) until data arrives — Chapter 5'], 'work', size=6.3)
    s.end()
    s.g(step='5')
    s.box(226, 176, 278, 44, 'Exit path', ['x0 = bytes read or −errno; signals pending? need_resched?', 'restore registers, eret → back to EL0'], 'ok', size=6.3)
    s.line(224, 200, 196, 186, C['green'], 1.3, arrow='g')
    s.rect(16, 160, 180, 66, C['paper'], C['teal'], rx=4)
    s.lines(24, 172, ind(['// back in glibc:', 'if (x0 < 0) {', '    errno = -x0;', '    return -1;', '}', 'return x0;']), size=6.6, mono=True, anchor='start', lh=9.0)
    s.end()
    s.text(106, 130, 'x86-64: syscall, rax = number', size=6.3, fill=C['muted'])
    s.text(106, 140, 'args in rdi, rsi, rdx, r10, r8, r9', size=6.3, fill=C['muted'])
    s.text(364, 234, 'round trip ≈ 0.1–0.3 µs without the work itself', size=6.4, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 3
@fig('task-objects')
def _():
    s = Svg(520, 232, 'f31', 'Threads are tasks that share resources; a forked child gets copies')
    s.text(8, 13, 'Process A, two threads: clone(CLONE_VM | CLONE_FILES | CLONE_THREAD …)', size=6.8, weight=700, anchor='start')
    rows = ['state, prio, policy', 'sched_entity (vruntime)', 'kernel stack, CPU regs']
    s.box(10, 24, 108, 66, 'task_struct', ['pid 812, tgid 812'] + rows, 'run', size=6.1)
    s.box(10, 98, 108, 66, 'task_struct', ['pid 815, tgid 812'] + rows, 'run', size=6.1)
    res = [('mm_struct', ['page tables, VMAs']), ('files_struct', ['fd table']), ('signal, sighand', ['handlers, pending']), ('fs_struct', ['cwd, root'])]
    for i, (t, r) in enumerate(res):
        y = 24 + i * 36
        s.box(168, y, 104, 30, t, r, 'work', size=6.1)
        s.line(118, 57, 168, y + 15, C['teal'], 0.9, arrow='t')
        s.line(118, 131, 168, y + 15, C['teal'], 0.9, arrow='t')
    s.text(143, 176, 'both threads point to the', size=6.2, fill=C['muted'])
    s.text(143, 185, 'same objects: shared memory', size=6.2, fill=C['muted'])
    # child
    s.text(400, 13, 'Process B = fork() of A', size=7, weight=700)
    s.box(300, 24, 92, 66, 'task_struct', ['pid 901, tgid 901', 'parent 812', 'own stack, regs'], 'run', size=6.1)
    res2 = [('mm_struct (copy)', ['same pages, marked', 'read-only: copy-on-write']), ('files_struct (copy)', ['entries point to the', 'same open files'])]
    for i, (t, r) in enumerate(res2):
        y = 24 + i * 50
        s.box(410, y, 102, 42, t, r, 'wait', size=6.1)
        s.line(392, 57, 410, y + 21, C['amber'], 0.9, arrow='m')
    s.box(300, 128, 212, 50, 'execve("/usr/bin/cam")', ['drops the copied mm, maps the new ELF file,', 'builds a fresh stack with argv, envp, auxv;', 'keeps pid, fds (unless O_CLOEXEC), credentials'], 'ok', size=6.1)
    s.line(346, 90, 346, 128, C['green'], 1.0, arrow='g')
    s.text(260, 206, 'Linux has one object for both: a "thread" is a task that shares its mm and fd table, a "process" is a thread group (tgid).', size=6.4, fill=C['muted'])
    s.text(260, 217, 'getpid() returns the tgid, gettid() the task id; /proc/<pid>/task/ lists the threads.', size=6.4, fill=C['muted'])
    return s.render()


@fig('task-states')
def _():
    s = Svg(520, 204, 'f32', 'Task states and transitions as shown by ps')
    def node(x, y, w, t, sub, kind):
        s.box(x, y, w, 34, t, [sub], kind, size=6.2)
    node(14, 80, 74, 'created', 'fork / clone', 'idle')
    node(124, 80, 92, 'R  runnable', 'on a runqueue', 'work')
    node(262, 80, 92, 'R  running', 'on a CPU', 'run')
    node(400, 14, 108, 'S  sleeping', 'interruptible wait', 'wait')
    node(400, 64, 108, 'D  uninterruptible', 'I/O, some locks', 'wait')
    node(400, 114, 108, 'T  stopped', 'SIGSTOP, debugger', 'idle')
    node(400, 160, 108, 'Z  zombie', 'exited, not reaped', 'bad')
    s.line(88, 97, 124, 97, C['muted'], 1, arrow='a')
    s.line(216, 91, 262, 91, C['teal'], 1, arrow='t')
    s.text(239, 86, 'scheduled', size=6, fill=C['teal_d'])
    s.line(262, 104, 216, 104, C['muted'], 1, arrow='a')
    s.text(239, 113, 'preempted', size=6, fill=C['muted'])
    for y in (31, 81, 131, 177):
        s.line(354, 97, 400, y, C['muted'], 0.9, arrow='a')
    s.path('M 400 24 C 300 0, 200 20, 175 80', C['amber'], 0.9, arrow='m', dash='3 2')
    s.path('M 400 74 C 330 60, 250 50, 190 80', C['amber'], 0.9, arrow='m', dash='3 2')
    s.text(70, 34, 'wake-up: event done (S, D)', size=6.1, fill=C['amber_d'])
    s.text(70, 43, 'or signal (S only) → runnable', size=6.1, fill=C['amber_d'])
    s.text(392, 188, 'parent calls wait() → freed;', size=6.1, fill=C['red'], anchor='end')
    s.text(392, 197, 'orphans are reaped by init', size=6.1, fill=C['red'], anchor='end')
    s.text(14, 140, 'load average counts', size=6.1, fill=C['muted'], anchor='start')
    s.text(14, 149, 'R and D tasks: a high load', size=6.1, fill=C['muted'], anchor='start')
    s.text(14, 158, 'with idle CPUs means', size=6.1, fill=C['muted'], anchor='start')
    s.text(14, 167, 'tasks stuck in I/O (D)', size=6.1, fill=C['muted'], anchor='start')
    return s.render()


@fig('runqueue')
def _():
    s = Svg(520, 222, 'f33', 'Per-CPU runqueues with scheduling classes in priority order')
    for c, x in enumerate((10, 278)):
        s.rect(x, 10, 232, 168, C['grey_bg'], C['line'], rx=5)
        s.text(x + 116, 23, f'CPU {c}: struct rq (own lock, own clock)', size=7, weight=700)
        classes = [
            ('stop', 'migration, CPU hot-plug: always first', 'bad'),
            ('deadline', 'SCHED_DEADLINE: earliest deadline first', 'lock'),
            ('realtime', 'SCHED_FIFO / RR: 99 priority lists + bitmap', 'wait'),
            ('fair', 'SCHED_OTHER: EEVDF tree by virtual deadline', 'run'),
            ('idle', 'nothing runnable: WFI / cpuidle', 'idle'),
        ]
        for i, (t, d, k) in enumerate(classes):
            y = 31 + i * 28
            fill, stroke, tc = KIND[k]
            s.rect(x + 8, y, 210, 23, fill, stroke, rx=3)
            s.text(x + 14, y + 10, t, size=6.8, weight=700, anchor='start', fill=tc)
            s.text(x + 14, y + 19, d, size=6.1, anchor='start', fill=C['muted'])
        s.line(x + 225, 36, x + 225, 166, C['ink'], 1.0, arrow='k')
    s.text(258, 100, 'load', size=6.1, fill=C['teal_d'])
    s.text(258, 108, 'balance', size=6.1, fill=C['teal_d'])
    s.line(246, 114, 274, 114, C['teal'], 1, arrow='t', start_arrow=True)
    s.text(260, 192, 'pick_next_task(): ask each class in this order; the first one with a runnable task supplies the next task.', size=6.5)
    s.text(260, 203, 'A higher class always preempts a lower one: one runnable FIFO thread starves all fair tasks on that CPU.', size=6.5, fill=C['muted'])
    s.text(260, 214, 'Timer tick or wake-up sets need_resched; the switch happens on return to user space or at preempt_enable().', size=6.5, fill=C['muted'])
    return s.render()


@fig('nice-share')
def _():
    s = Svg(520, 150, 'f34', 'CPU share of two busy threads with different nice values', svg_id='nice-svg')
    s.text(10, 16, 'Two CPU-bound threads on one core', size=7.5, weight=700, anchor='start')
    s.text(70, 40, 'A (nice 0)', size=7, weight=700, anchor='end')
    s.raw('<text id="nice-blabel" x="70" y="62" text-anchor="end" font-family="Inter, system-ui, sans-serif" font-weight="700" font-size="7" fill="#1f3a5f"></text>')
    s.raw('<g id="nice-slices"></g>')
    s.line(76, 78, 510, 78, C['muted'], 0.7, arrow='a')
    for t in range(0, 121, 20):
        x = 76 + t / 120 * 430
        s.line(x, 76, x, 80, C['muted'], 0.7)
        s.text(x, 88, f'{t} ms', size=6, fill=C['muted'])
    s.text(10, 108, 'Share over a long run', size=7, weight=700, anchor='start')
    s.raw('<g id="nice-bar"></g>')
    s.text(260, 142, 'weight(nice) ≈ 1024 / 1.25^nice; each thread gets weight / sum of weights. Slices of 3 ms, the one with the smaller vruntime runs next.', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 4
@fig('page-walk')
def _():
    s = Svg(520, 228, 'f41', 'Translation of a 48-bit virtual address through four page-table levels', svg_id='pw')
    # address bar
    fields = [('L0', 47, 39, 'teal'), ('L1', 38, 30, 'teal'), ('L2', 29, 21, 'teal'), ('L3', 20, 12, 'teal'), ('offset', 11, 0, 'amber')]
    x = 60
    widths = [72, 72, 72, 72, 96]
    s.text(10, 24, 'VA', size=8, weight=700, anchor='start')
    for i, ((n, hi, lo, k), w) in enumerate(zip(fields, widths)):
        fill = C['teal_bg'] if k == 'teal' else C['amber_bg']
        stroke = C['teal'] if k == 'teal' else C['amber']
        s.raw(f'<g id="pw-f{i}">')
        s.rect(x, 12, w, 22, fill, stroke, rx=2)
        s.end()
        s.raw(f'<text id="pw-b{i}" x="{x + w / 2}" y="9" text-anchor="middle" font-family="Inter, system-ui, sans-serif" font-size="5.8" fill="#5b6678">bits {hi}–{lo}</text>')
        s.raw(f'<text id="pw-v{i}" x="{x + w / 2}" y="27" text-anchor="middle" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="7.2" fill="#1f3a5f"></text>')
        s.text(x + w / 2, 44, n + (' index' if n != 'offset' else ' in page'), size=6.1, fill=C['muted'])
        x += w
    # tables
    names = ['L0 table', 'L1 table', 'L2 table', 'L3 table']
    for i, n in enumerate(names):
        tx = 60 + i * 96
        s.raw(f'<g id="pw-t{i}">')
        s.rect(tx, 72, 70, 112, C['navy_bg'], C['ink'], rx=3)
        s.text(tx + 35, 83, n, size=6.6, weight=700)
        s.text(tx + 35, 92, '512 × 8-byte entries', size=5.6, fill=C['muted'])
        for r in range(8):
            s.rect(tx + 6, 98 + r * 10, 58, 8, C['paper'], C['line'], rx=1, sw=0.5)
        s.rect(tx + 6, 128, 58, 8, C['teal_bg'], C['teal'], rx=1, sw=0.9)
        s.raw(f'<text id="pw-e{i}" x="{tx + 35}" y="134.5" text-anchor="middle" font-family="ui-monospace, Menlo, Consolas, monospace" font-size="5.8" fill="#0b6466"></text>')
        s.end()
        s.line(tx + 64, 132, tx + 96, 132 if i < 3 else 132, C['teal'], 1.0, arrow='t')
    s.raw('<g id="pw-page">')
    s.rect(444, 72, 68, 112, C['amber_bg'], C['amber'], rx=3)
    s.raw('<text id="pw-pagetitle" x="478" y="83" text-anchor="middle" font-family="Inter, system-ui, sans-serif" font-weight="700" font-size="6.6" fill="#9a5c08">4 KB page</text>')
    s.text(478, 92, 'physical frame', size=5.6, fill=C['muted'])
    s.rect(450, 148, 56, 8, C['paper'], C['amber'], rx=1)
    s.text(478, 154.5, 'your byte', size=5.8, fill=C['amber_d'])
    s.end()
    s.raw('<text id="pw-ttbr" x="10" y="104" text-anchor="start" font-family="Inter, system-ui, sans-serif" font-weight="700" font-size="6.6" fill="#1f3a5f">TTBR0</text>')
    s.text(10, 113, '(per process)', size=5.8, fill=C['muted'], anchor='start')
    s.line(40, 120, 60, 132, C['ink'], 1.0, arrow='k')
    s.raw('<text id="pw-note" x="260" y="202" text-anchor="middle" font-family="Inter, system-ui, sans-serif" font-size="6.6" fill="#1f3a5f"></text>')
    s.text(260, 216, 'A TLB hit skips all four memory reads; a miss costs up to four dependent loads (fewer if they hit in the cache).', size=6.3, fill=C['muted'])
    return s.render()


@fig('addr-space')
def _():
    s = Svg(520, 300, 'f42', 'Virtual address space of a 64-bit Linux process')
    X, W = 150, 150
    segs = [
        (12, 26, 'kernel: linear map of RAM, vmalloc, modules', 'idle', 'TTBR1, not accessible from EL0'),
        (40, 16, 'non-canonical hole', None, 'any access faults'),
        (58, 22, 'stack ↓', 'run', '8 MB limit (ulimit -s), guard page'),
        (82, 14, 'vdso, vvar', 'ok', 'kernel code/data mapped for fast calls'),
        (98, 58, 'mmap area ↓', 'work', 'shared libraries, thread stacks, large malloc,'),
        (158, 54, '(free)', None, ''),
        (214, 20, 'heap ↑ (brk)', 'run', 'small malloc blocks'),
        (236, 14, 'data, bss  rw-', 'wait', 'globals'),
        (252, 14, 'rodata  r--', 'wait', 'constants'),
        (268, 14, 'text  r-x', 'wait', 'program code from the ELF file'),
    ]
    s.text(X + W + 10, 136, 'file and dma-buf mappings', size=6.2, anchor='start', fill=C['muted'])
    for y, h, t, k, note in segs:
        if k:
            fill, stroke, tc = KIND[k]
        else:
            fill, stroke, tc = C['paper'], C['line'], C['muted']
        s.rect(X, y, W, h, fill, stroke, rx=2, sw=0.8)
        s.text(X + W / 2, y + h / 2 + 2.4, t, size=6.6, weight=700 if k else 400, fill=tc)
        if note:
            s.text(X + W + 10, y + h / 2 + 2.4, note, size=6.2, anchor='start', fill=C['muted'])
    s.text(X - 8, 16, '0xffff_ffff_ffff_ffff', size=6, mono=True, anchor='end', fill=C['muted'])
    s.text(X - 8, 42, '0xffff_0000_0000_0000', size=6, mono=True, anchor='end', fill=C['muted'])
    s.text(X - 8, 60, '0x0000_ffff_ffff_ffff', size=6, mono=True, anchor='end', fill=C['muted'])
    s.text(X - 8, 290, 'low addresses (PIE: randomised)', size=6.2, anchor='end', fill=C['muted'])
    s.text(X - 8, 120, 'user space:', size=6.3, anchor='end')
    s.text(X - 8, 129, '256 TB with 48-bit', size=6.3, anchor='end')
    s.text(X - 8, 138, 'addresses, own page', size=6.3, anchor='end')
    s.text(X - 8, 147, 'tables per process', size=6.3, anchor='end')
    s.text(X - 8, 170, 'ASLR randomises the', size=6.3, anchor='end', fill=C['muted'])
    s.text(X - 8, 179, 'start of every region', size=6.3, anchor='end', fill=C['muted'])
    s.line(X - 4, 56, X + W + 4, 56, C['red'], 1.1, dash='4 3')
    return s.render()


@fig('page-fault')
def _():
    s = Svg(520, 232, 'f43', 'Demand paging: from malloc to a mapped page through a page fault', svg_id='pf', cls='g-dim')
    s.box(10, 12, 140, 50, 'Your thread', ['p = malloc(64 << 20);', 'p[0] = 1;'], 'run', size=6.6)
    s.box(190, 12, 140, 50, 'MMU + TLB', ['walks the page table', 'for every TLB miss'], 'idle', size=6.4)
    s.box(370, 12, 140, 50, 'Physical memory', ['buddy allocator:', 'free 4 KB frames'], 'idle', size=6.4)
    s.box(10, 120, 140, 60, 'VMA list (mm)', ['[p, p+64 MB) rw-p anon', 'a promise of memory,', 'no pages yet'], 'work', size=6.3)
    s.box(190, 120, 140, 60, 'Page table', ['PTE for p: invalid', '', ''], 'work', size=6.3)
    s.box(370, 120, 140, 60, 'Fault handler', ['do_page_fault →', 'handle_mm_fault →', 'do_anonymous_page'], 'idle', size=6.3)
    s.g(step='1')
    s.line(80, 62, 80, 120, C['teal'], 1.2, arrow='t')
    s.text(84, 92, 'mmap() adds a VMA', size=6.3, fill=C['teal_d'], anchor='start')
    s.text(84, 101, 'RSS unchanged', size=6.3, fill=C['teal_d'], anchor='start')
    s.end()
    s.g(step='2')
    s.line(150, 37, 190, 37, C['ink'], 1.2, arrow='k')
    s.line(260, 62, 260, 120, C['red'], 1.2, arrow='r')
    s.text(264, 92, 'PTE invalid →', size=6.3, fill=C['red'], anchor='start', weight=700)
    s.text(264, 101, 'translation fault', size=6.3, fill=C['red'], anchor='start', weight=700)
    s.line(330, 150, 370, 150, C['red'], 1.2, arrow='r')
    s.end()
    s.g(step='3')
    s.path('M 370 165 C 300 210, 170 210, 150 165', C['ink'], 1.0, arrow='k', dash='3 2')
    s.text(260, 214, 'find the VMA for the address, check permissions', size=6.3, fill=C['ink'])
    s.line(440, 120, 440, 62, C['green'], 1.2, arrow='g')
    s.text(444, 92, 'take a zeroed', size=6.3, fill=C['green_d'], anchor='start')
    s.text(444, 101, 'frame', size=6.3, fill=C['green_d'], anchor='start')
    s.end()
    s.g(step='4')
    s.rect(196, 156, 128, 16, C['green_bg'], C['green'], rx=2)
    s.text(260, 167, 'PTE → frame, rw, valid', size=6.4, fill=C['green_d'], weight=700)
    s.text(80, 196, 'store re-executed: succeeds', size=6.3, fill=C['green_d'], weight=700)
    s.end()
    s.g(step='5')
    s.text(440, 196, 'no VMA → SIGSEGV', size=6.3, fill=C['red'], weight=700)
    s.text(440, 206, 'file page not cached →', size=6.3, fill=C['amber_d'])
    s.text(440, 215, 'major fault: disk I/O, sleep', size=6.3, fill=C['amber_d'])
    s.text(440, 225, 'write to shared COW page → copy', size=6.3, fill=C['amber_d'])
    s.end()
    return s.render()


@fig('dma-views')
def _():
    s = Svg(520, 214, 'f44', 'CPU, MMU, IOMMU and caches: three views of the same frame buffer')
    s.box(10, 12, 120, 44, 'CPU thread', ['virtual address', '0x7f3a_1200_0000'], 'run', size=6.3)
    s.box(10, 76, 120, 34, 'MMU', ['process page tables'], 'idle', size=6.3)
    s.box(10, 130, 120, 34, 'CPU caches (L1–L3)', ['write-back'], 'wait', size=6.3)
    s.box(390, 12, 120, 44, 'DMA engine (CSI-2 Rx)', ['device address (IOVA)', '0x8000_0000'], 'work', size=6.3)
    s.box(390, 76, 120, 34, 'IOMMU / SMMU', ['per-device tables'], 'idle', size=6.3)
    s.box(390, 130, 120, 34, 'interconnect', ['coherent or not?'], 'idle', size=6.3)
    s.line(70, 56, 70, 76, C['ink'], 1, arrow='k')
    s.line(70, 110, 70, 130, C['ink'], 1, arrow='k')
    s.line(450, 56, 450, 76, C['ink'], 1, arrow='k')
    s.line(450, 110, 450, 130, C['ink'], 1, arrow='k')
    s.rect(150, 176, 220, 30, C['grey_bg'], C['ink'], rx=4)
    s.text(260, 189, 'DRAM: 4 KB physical pages, scattered', size=6.8, weight=700)
    for i, x in enumerate((165, 205, 275, 325)):
        s.rect(x, 194, 26, 8, C['teal_bg'], C['teal'], rx=1)
    s.line(70, 164, 165, 194, C['ink'], 1, arrow='k')
    s.line(450, 164, 345, 194, C['ink'], 1, arrow='k')
    s.rect(150, 12, 220, 152, C['grey_bg'], C['line'], rx=4)
    s.text(260, 26, 'What the driver does (DMA API)', size=7, weight=700, fill=C['muted'])
    s.lines(158, 40, [
        'dma_alloc_coherent(): memory both sides',
        '  see without cache maintenance (uncached',
        '  or snooped) — small rings, descriptors',
        '',
        'dma_map_sg(dev, pages, DMA_FROM_DEVICE):',
        '  builds the IOMMU mapping → one IOVA,',
        '  cleans/invalidates CPU caches',
        '  if the device is not coherent',
        '',
        'dma_sync_sg_for_cpu() before the CPU',
        '  reads: drops stale cache lines',
    ], size=6.2, anchor='start', mono=False, lh=9.6, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- chapter 5
@fig('fd-tables')
def _():
    s = Svg(520, 210, 'f51', 'File descriptor table, open file descriptions and inodes')
    s.text(60, 13, 'per process: fd table', size=7, weight=700)
    s.text(230, 13, 'kernel: open file (struct file)', size=7, weight=700)
    s.text(420, 13, 'kernel: inode, page cache', size=7, weight=700)
    def fdt(x, y, title, rows):
        s.rect(x, y, 100, 16 + 13 * len(rows), C['teal_bg'], C['teal'], rx=4)
        s.text(x + 50, y + 11, title, size=6.6, weight=700, fill=C['teal_d'])
        for i, r in enumerate(rows):
            s.rect(x + 6, y + 16 + i * 13, 88, 11, C['paper'], C['line'], rx=1, sw=0.5)
            s.text(x + 10, y + 24 + i * 13, r, size=6.0, anchor='start', mono=True)
    fdt(10, 20, 'process A', ['0 stdin', '1 stdout', '3 calib.bin', '4 socket'])
    fdt(10, 100, 'process B = fork(A)', ['3 calib.bin'])
    fdt(10, 148, 'process C', ['5 calib.bin'])
    s.box(180, 24, 110, 44, 'open file #1', ['offset 4096, O_RDONLY', 'refcount 2'], 'work', size=6.1)
    s.box(180, 140, 110, 44, 'open file #2', ['offset 0, O_RDONLY', 'refcount 1'], 'work', size=6.1)
    s.box(180, 84, 110, 40, 'socket', ['send / receive queues'], 'lock', size=6.1)
    s.box(370, 50, 140, 70, 'inode 33431 (ext4)', ['size, owner, mode, times', 'extent tree → disk blocks', 'address_space: cached', 'pages of this file'], 'idle', size=6.1)
    s.line(104, 66, 180, 44, C['teal'], 1, arrow='t')
    s.line(104, 126, 180, 52, C['amber'], 1, arrow='m')
    s.line(104, 79, 180, 100, C['teal'], 1, arrow='t')
    s.line(104, 174, 180, 162, C['teal'], 1, arrow='t')
    s.line(290, 46, 370, 80, C['ink'], 1, arrow='k')
    s.line(290, 162, 370, 96, C['ink'], 1, arrow='k')
    s.text(112, 138, 'same open file: shared offset', size=6, fill=C['amber_d'], anchor='start')
    s.text(440, 140, 'one inode per file, whoever', size=6.2, fill=C['muted'])
    s.text(440, 149, 'opens it; one page cache', size=6.2, fill=C['muted'])
    s.text(440, 172, 'fork() and dup() share the', size=6.2, fill=C['muted'])
    s.text(440, 181, 'open file (and its offset);', size=6.2, fill=C['muted'])
    s.text(440, 190, 'a second open() does not', size=6.2, fill=C['muted'])
    return s.render()


@fig('read-path')
def _():
    s = Svg(520, 254, 'f52', 'From read() to the disk and back through VFS, page cache, block layer and driver', svg_id='rp', cls='g-dim')
    layers = [
        ('application', 'read(fd, buf, 256 KiB)', 'run'),
        ('VFS', 'vfs_read → f_op->read_iter', 'work'),
        ('filesystem: ext4', 'file offset → disk blocks (extents)', 'work'),
        ('page cache', 'filemap_read: pages by file offset', 'ok'),
        ('block layer (blk-mq)', 'bio → request, merge, I/O scheduler', 'work'),
        ('driver', 'NVMe / UFS / eMMC / virtio-blk', 'work'),
        ('storage device', 'flash translation, DMA to RAM', 'idle'),
    ]
    ys = []
    for i, (n, d, k) in enumerate(layers):
        y = 8 + i * 34
        ys.append(y + 14)
        fill, stroke, tc = KIND[k]
        s.rect(10, y, 196, 28, fill, stroke, rx=3)
        s.text(18, y + 12, n, size=6.9, weight=700, anchor='start', fill=tc)
        s.text(18, y + 22, d, size=6.2, anchor='start', fill=C['muted'])
    TX = 262

    def note(step, row, lines, color, weight=400):
        s.g(step=step)
        for i, r in enumerate(lines):
            s.text(TX, ys[row] - 2 + i * 8.6 - (len(lines) - 1) * 4.3, r, size=6.4, anchor='start', fill=color, weight=weight)
        s.end()
    # arrows: down on x=216, up (hit / done) on x=232, up (completion) on x=248
    s.g(step='1'); s.line(216, ys[0], 216, ys[3] - 6, C['ink'], 1.2, arrow='k'); s.end()
    s.g(step='3'); s.line(216, ys[3], 216, ys[4] - 4, C['amber'], 1.2, arrow='m'); s.end()
    s.g(step='4'); s.line(216, ys[4], 216, ys[6] - 6, C['ink'], 1.2, arrow='k'); s.end()
    s.g(step='2 6'); s.line(232, ys[3], 232, ys[0] + 6, C['green'], 1.2, arrow='g'); s.end()
    s.g(step='5'); s.line(248, ys[6], 248, ys[3] + 6, C['teal'], 1.2, arrow='t'); s.end()
    note('1', 1, ['look up the pages for file offsets 0–256 KiB', 'in this file\'s page cache (an xarray per inode)'], C['ink'])
    note('2', 3, ['hit: copy_to_user() and return —', 'a few µs, no I/O at all'], C['green_d'], 700)
    note('3', 2, ['miss: readahead allocates 64 locked pages;', 'ext4 maps file offsets to disk blocks, builds a bio'], C['amber_d'])
    note('4', 4, ['request issued (block_rq_issue, 512 sectors);', 'driver writes a descriptor, rings the doorbell;', 'the reader sleeps in state D, the CPU runs others'], C['ink'])
    note('5', 6, ['device DMAs the data into the pages, raises an IRQ;', 'softirq completes the request: pages up to date', 'and unlocked, the reader is woken'], C['teal_d'])
    note('6', 0, ['copy 256 KiB to buf, return 262144 — 0.71 ms', 'in the trace below; the next read is a hit'], C['green_d'], 700)
    return s.render()


# ---------------------------------------------------------------- chapter 6
@fig('irq-halves')
def _():
    s = Svg(520, 176, 'f61', 'An interrupt split into a short top half and deferred work')
    t = Timeline(s, ['device', 'CPU 2: hardirq', 'softirq / thread', 'user thread'], x0=84, y0=16, lane_h=20, gap=10, t1=10, x1=505)
    t.seg(0, 0.2, 1.0, 'event', 'ok')
    t.seg(1, 0, 1.2, 'task A', 'idle')
    t.seg(1, 1.2, 2.2, 'top half', 'bad')
    t.seg(1, 2.2, 3.0, 'task A', 'idle')
    t.seg(2, 3.0, 6.0, 'bottom half: heavier work', 'wait')
    t.seg(3, 0, 6.6, 'blocked in poll() / read()', 'idle')
    t.seg(3, 6.9, 10, 'woken, runs, gets the data', 'run')
    t.arrow(0, 1.0, 1, 1.2, 'r', 'IRQ via GIC', dy=-2)
    t.arrow(2, 6.0, 3, 6.9, 't', 'wake_up', dy=-4)
    t.axis([0, 2, 4, 6, 8, 10], ' µs')
    s.text(10, 162, 'top half: interrupts off on this CPU, acknowledge the device, read status, queue the rest — microseconds, never sleeps', size=6.4, anchor='start', fill=C['red'])
    s.text(10, 172, 'bottom half: softirq (network, block, timers), tasklet/BH work, workqueue or threaded IRQ — the latter two may sleep', size=6.4, anchor='start', fill=C['amber_d'])
    return s.render()


@fig('v4l2-path')
def _():
    s = Svg(520, 196, 'f62', 'From a camera frame-end interrupt to a V4L2 buffer in user space', svg_id='v4')
    s.raw('<style>#v4 [data-step]:not(.on){opacity:0}</style>')
    cols = [('queued (driver owns)', 'wait', 10), ('active: DMA writing', 'work', 140), ('done (waiting for DQBUF)', 'ok', 270), ('user owns', 'run', 400)]
    for t, k, x in cols:
        fill, stroke, tc = KIND[k]
        s.rect(x, 12, 110, 82, fill, stroke, rx=4)
        s.text(x + 55, 24, t, size=6.6, weight=700, fill=tc)

    def buf(x, y, label, step):
        s.g(step=step)
        s.rect(x, y, 90, 15, C['paper'], C['ink'], rx=2)
        s.text(x + 45, y + 10.5, label, size=6.3, mono=True)
        s.end()
    buf(20, 32, 'buffer 1', '1 2')
    buf(20, 52, 'buffer 2', '1 2 3 4 5')
    buf(20, 72, 'buffer 3', '1 2 3 4 5')
    buf(20, 32, 'buffer 0', '5')
    buf(150, 32, 'buffer 0', '1 2')
    buf(150, 32, 'buffer 1', '3 4 5')
    buf(280, 32, 'buffer 0 seq 41', '3')
    buf(410, 32, 'buffer 0 seq 41', '4')
    s.g(step='2')
    s.text(195, 62, 'frame 41: lines', size=6.2, fill=C['ink'])
    s.text(195, 71, 'stream into DRAM', size=6.2, fill=C['ink'])
    s.end()
    s.box(10, 108, 160, 46, 'Sensor → CSI-2 Rx → DMA', ['writes lines to the dma address', 'of the active buffer'], 'idle', size=6.2)
    s.box(180, 108, 160, 46, 'IRQ handler (frame end)', ['vb2_buffer_done(): timestamp,', 'sequence, next buffer to DMA'], 'idle', size=6.2)
    s.box(350, 108, 160, 46, 'Capture thread', ['poll() → VIDIOC_DQBUF → use', '→ VIDIOC_QBUF'], 'idle', size=6.2)
    s.g(step='2')
    s.line(90, 108, 180, 48, C['ink'], 1.1, arrow='k')
    s.end()
    s.g(step='3')
    s.line(260, 108, 310, 50, C['red'], 1.1, arrow='r')
    s.end()
    s.g(step='4')
    s.line(380, 40, 410, 40, C['teal'], 1.1, arrow='t')
    s.line(430, 108, 450, 50, C['teal'], 1.1, arrow='t')
    s.end()
    s.g(step='5')
    s.path('M 410 46 C 300 100, 150 100, 112 42', C['teal'], 1.1, arrow='t', dash='3 2')
    s.end()
    s.text(260, 172, 'wake-up to running: 10–100 µs on a loaded system, set by scheduling latency (Chapter 9)', size=6.3, fill=C['muted'])
    s.text(260, 184, 'the sequence counter jumps when the driver had no queued buffer at frame start: check it in every capture loop', size=6.3, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 7
@fig('net-path')
def _():
    s = Svg(520, 272, 'f71', 'From send() to the wire and from the wire to recv()', svg_id='np', cls='g-dim')
    layers = [
        ('socket', 'send buffer · receive queue'),
        ('TCP / UDP', 'segments, ACKs, retransmit timers'),
        ('IP + netfilter', 'route lookup, firewall hooks, MTU'),
        ('neighbour', 'ARP / NDP: next hop → MAC'),
        ('queueing discipline', 'pfifo_fast, fq_codel, mqprio, taprio'),
        ('driver', 'TX ring / RX ring of DMA descriptors'),
        ('NIC + PHY', '100BASE-T1, 1000BASE-T1 …'),
    ]
    for i, (n, d) in enumerate(layers):
        y = 12 + i * 32
        s.rect(170, y, 180, 26, C['navy_bg'], C['ink'], rx=3)
        s.text(260, y + 11, n, size=6.9, weight=700)
        s.text(260, y + 21, d, size=6.0, fill=C['muted'])
    s.text(80, 10, 'transmit: send()', size=7, weight=700)
    s.text(440, 10, 'receive: recv()', size=7, weight=700)
    def note(x, y, rows, color, anchor='start'):
        for i, r in enumerate(rows):
            s.text(x, y + i * 8.6, r, size=6.1, anchor=anchor, fill=color)
    s.g(step='1')
    s.line(160, 22, 160, 66, C['teal'], 1.2, arrow='t')
    note(8, 24, ['copy user data into skbs in the socket', 'send buffer (blocks or EAGAIN if full);', 'TCP cuts segments within cwnd and', 'the peer\'s window, keeps them for', 'retransmission until ACKed'], C['teal_d'])
    s.end()
    s.g(step='2')
    s.line(160, 70, 160, 130, C['teal'], 1.2, arrow='t')
    note(8, 82, ['fib lookup picks interface and gateway;', 'netfilter OUTPUT/POSTROUTING hooks;', 'neighbour table supplies the MAC', '(ARP request first if unknown)'], C['teal_d'])
    s.end()
    s.g(step='3')
    s.line(160, 134, 160, 228, C['teal'], 1.2, arrow='t')
    note(8, 150, ['qdisc queues and schedules the skb;', 'driver writes a TX descriptor, NIC DMAs', 'the frame and sends it; a TX-complete', 'IRQ later frees the skb. send() has', 'returned long before: it only queued'], C['teal_d'])
    s.end()
    s.g(step='4')
    s.line(360, 228, 360, 192, C['amber'], 1.2, arrow='m')
    note(512, 196, ['NIC DMAs the frame into a pre-posted', 'RX buffer, raises an IRQ; the driver', 'masks it and schedules NAPI'], C['amber_d'], 'end')
    s.end()
    s.g(step='5')
    s.line(360, 188, 360, 50, C['amber'], 1.2, arrow='m')
    note(512, 84, ['NET_RX softirq polls up to 64 frames,', 'builds skbs, GRO merges segments;', 'ip_rcv → routing → INPUT hook →', 'tcp_v4_rcv finds the socket, queues', 'data, sends ACK, wakes the reader'], C['amber_d'], 'end')
    s.end()
    s.g(step='6')
    s.line(360, 46, 360, 18, C['green'], 1.2, arrow='g')
    note(512, 22, ['recv() copies from the receive', 'queue into the user buffer'], C['green_d'], 'end')
    s.end()
    s.text(260, 250, 'Time on a 1 GbE link: ~12 µs on the wire for a full 1518-byte frame; the software path costs a few µs per packet', size=6.3, fill=C['muted'])
    s.text(260, 261, 'per direction, more with small packets, firewall rules or a busy softirq', size=6.3, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 8
@fig('boot-chain')
def _():
    s = Svg(520, 196, 'f81', 'Boot chain of an Arm SoC running Linux, with typical durations')
    s.text(10, 13, 'Application processor (Cortex-A)', size=7, weight=700, anchor='start')
    stages = [
        ('Boot ROM', ['in the SoC,', 'verifies the', 'first loader'], '≈ 0.1 s', 'idle'),
        ('SPL / BL2', ['init DRAM,', 'clocks, load', 'next stages'], '0.1–0.3 s', 'work'),
        ('BL31, OP-TEE', ['EL3 monitor,', 'PSCI, secure', 'world'], '< 0.1 s', 'lock'),
        ('U-Boot', ['load Image,', 'DTB, initramfs,', 'set bootargs'], '0.3–1 s', 'wait'),
        ('Linux kernel', ['probe drivers,', 'mount the', 'root fs'], '1–3 s', 'run'),
        ('systemd', ['start services', 'in dependency', 'order'], '1–5 s', 'ok'),
        ('camera app', ['full function', 'on Linux'], '', 'run'),
    ]
    W, G, X0 = 66, 6, 10
    for i, (t, rows, dur, k) in enumerate(stages):
        x = X0 + i * (W + G)
        fill, stroke, tc = KIND[k]
        s.rect(x, 20, W, 62, fill, stroke, rx=4)
        s.text(x + W / 2, 33, t, size=6.5, weight=700, fill=tc)
        for j, r in enumerate(rows):
            s.text(x + W / 2, 46 + j * 8.6, r, size=6.0, fill=C['muted'])
        if dur:
            s.text(x + W / 2, 94, dur, size=6.3, fill=C['ink'], weight=700)
        if i:
            s.line(x - G, 51, x, 51, C['ink'], 0.9, arrow='k')
    s.text(10, 118, 'Real-time core or MCU on the same board', size=7, weight=700, anchor='start')
    s.rect(10, 126, 140, 26, C['red_bg'], C['red'], rx=4)
    s.text(80, 137, 'early camera path', size=6.6, weight=700, fill=C['red'])
    s.text(80, 146, 'RTOS + sensor + display', size=6.0, fill=C['muted'])
    s.rect(156, 126, 354, 26, C['red_bg'], C['red'], rx=4)
    s.text(333, 142, 'rear-view image on screen within ≈ 1–2 s, handed over to Linux later without a black frame', size=6.3, fill=C['red'])
    s.text(260, 170, 'Each stage verifies the signature of the next when secure boot is on (covered in the production and ECU lifecycle chapter).', size=6.3, fill=C['muted'])
    s.text(260, 181, 'Durations are typical for an unoptimised system; tuned systems reach the first application frame in 1–3 s.', size=6.3, fill=C['muted'])
    s.text(260, 192, 'FMVSS 111 requires the rear-view image within 2 s of selecting reverse, which is why it does not wait for Linux.', size=6.3, fill=C['muted'])
    return s.render()


@fig('dt-match')
def _():
    s = Svg(520, 196, 'f82', 'How a device tree node becomes a probed driver')
    s.rect(10, 12, 170, 150, C['grey_bg'], C['line'], rx=4)
    s.text(95, 24, 'board.dts (compiled to .dtb)', size=6.8, weight=700)
    s.lines(18, 38, ind(['&i2c3 {', '  camera@10 {', '    compatible = "sony,imx219";', '    reg = <0x10>;', '    clocks = <&cam_clk>;', '    VANA-supply = <&cam_1v8>;', '    port { endpoint {', '      remote-endpoint =', '          <&csi2_in>;', '      data-lanes = <1 2>;', '    }; };', '  };', '};']), size=6.0, mono=True, anchor='start', lh=9.2)
    s.box(200, 30, 120, 54, 'Kernel at boot', ['unflattens the DTB,', 'creates an i2c_client', 'at address 0x10'], 'work', size=6.2)
    s.box(200, 104, 120, 54, 'Bus core: match', ['compare "compatible"', 'with every registered', 'of_match_table'], 'work', size=6.2)
    s.box(340, 12, 170, 74, 'imx219 driver', ['of_device_id: "sony,imx219"', 'module loaded by udev via', 'MODALIAS=of:N...Csony,imx219'], 'run', size=6.2)
    s.box(340, 96, 170, 80, 'probe(client)', ['get clock + regulators (or', '−EPROBE_DEFER and retry later)', 'power on, read chip ID over I²C', 'register a V4L2 sub-device', 'async-bind to the CSI-2 receiver'], 'ok', size=6.2)
    s.line(180, 60, 200, 56, C['ink'], 1, arrow='k')
    s.line(260, 84, 260, 104, C['ink'], 1, arrow='k')
    s.line(320, 130, 340, 136, C['green'], 1.1, arrow='g')
    s.line(425, 86, 425, 96, C['ink'], 1, arrow='k')
    s.text(95, 182, 'describes what is on the board', size=6.3, fill=C['muted'])
    s.text(425, 188, 'drivers stay generic: same code on every board', size=6.3, fill=C['muted'])
    return s.render()


@fig('bitbake-flow')
def _():
    s = Svg(520, 206, 'f83', 'How Yocto builds an image from layers, recipes and tasks')
    s.text(70, 13, 'Layers (git repositories)', size=7, weight=700)
    for i, (t, d, k) in enumerate([('meta-myproduct', 'your apps, image recipe', 'run'), ('meta-vendor-bsp', 'kernel, U-Boot, firmware, DT', 'wait'),
                                   ('meta-openembedded', 'extra packages', 'work'), ('openembedded-core', 'base recipes + classes', 'idle')]):
        s.box(10, 20 + i * 32, 120, 27, t, [d], k, size=6)
    s.box(150, 20, 110, 56, 'Configuration', ['MACHINE = "my-board"', 'DISTRO = "my-distro"', 'IMAGE_INSTALL += …'], 'idle', size=6.1)
    s.box(150, 88, 110, 59, 'BitBake', ['parses ~thousands of', 'recipes (.bb, .bbappend,', '.bbclass), builds a task', 'dependency graph'], 'work', size=6.1)
    s.line(130, 85, 150, 110, C['ink'], 1, arrow='k')
    s.line(205, 76, 205, 88, C['ink'], 1, arrow='k')
    s.text(390, 13, 'Tasks of one recipe (run in parallel across recipes)', size=7, weight=700)
    tasks = ['fetch', 'unpack', 'patch', 'configure', 'compile', 'install', 'package']
    for i, t in enumerate(tasks):
        x = 276 + i * 34
        s.box(x, 22, 31, 22, None, [t], 'run', size=5.6)
        if i:
            s.line(x - 3, 33, x, 33, C['teal'], 0.9, arrow='t')
    s.line(260, 118, 276, 40, C['ink'], 1, arrow='k')
    s.box(276, 60, 112, 42, 'sstate cache', ['reuse task output when', 'inputs hash is unchanged'], 'lock', size=6.1)
    s.box(400, 60, 112, 42, 'package feed', ['.ipk / .rpm / .deb per', 'recipe and machine'], 'idle', size=6.1)
    s.line(495, 44, 470, 60, C['teal'], 1, arrow='t')
    s.box(276, 118, 236, 34, 'do_rootfs → do_image', ['install packages into a root filesystem → .wic / .ext4 / squashfs'], 'ok', size=6.1)
    s.line(456, 102, 456, 118, C['ink'], 1, arrow='k')
    s.box(276, 162, 112, 34, 'SDK', ['toolchain + sysroot', 'for app developers'], 'idle', size=6.1)
    s.box(400, 162, 112, 34, 'license manifest', ['every package, its', 'licence and version'], 'idle', size=6.1)
    s.line(332, 152, 332, 162, C['ink'], 1, arrow='k')
    s.line(456, 152, 456, 162, C['ink'], 1, arrow='k')
    s.text(70, 160, 'customise by adding', size=6.2, fill=C['muted'])
    s.text(70, 169, 'your own layer with', size=6.2, fill=C['muted'])
    s.text(70, 178, '.bbappend files, never', size=6.2, fill=C['muted'])
    s.text(70, 187, 'by editing vendor layers', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 9
@fig('latency-chain')
def _():
    s = Svg(520, 170, 'f91', 'The components of wake-up latency from an event to the thread running')
    t = Timeline(s, ['hardware', 'kernel', 'RT thread'], x0=70, y0=20, lane_h=22, gap=12, t1=100, x1=505)
    t.mark(0, 4, 'timer / IRQ fires', C['red'])
    t.seg(1, 4, 30, 'IRQs or preemption off', 'bad')
    t.seg(1, 30, 40, 'handler', 'wait')
    t.seg(1, 40, 70, 'non-preemptible section', 'bad')
    t.seg(1, 70, 78, 'switch', 'work')
    t.seg(2, 78, 100, 'thread runs', 'run')
    s.line(t.x(4), 104, t.x(30), 104, C['red'], 1, arrow='r', start_arrow=True)
    s.text(t.x(17), 114, 'interrupt latency', size=6.3, fill=C['red'])
    s.line(t.x(40), 104, t.x(78), 104, C['amber'], 1, arrow='m', start_arrow=True)
    s.text(t.x(59), 114, 'scheduling latency', size=6.3, fill=C['amber_d'])
    s.line(t.x(4), 126, t.x(78), 126, C['ink'], 1, arrow='k', start_arrow=True)
    s.text(t.x(41), 136, 'what cyclictest reports for one cycle', size=6.4, fill=C['ink'], weight=700)
    s.text(260, 154, 'PREEMPT_RT makes most red sections preemptible (sleeping spinlocks, threaded IRQs and softirqs), so the worst case', size=6.3, fill=C['muted'])
    s.text(260, 164, 'shrinks from milliseconds to tens of microseconds. It does not make code faster; the average often gets slightly worse.', size=6.3, fill=C['muted'])
    return s.render()


@fig('latency-hist')
def _():
    import math
    s = Svg(520, 196, 'f92', 'Schematic latency histograms of a stock kernel and a tuned PREEMPT_RT kernel under load')
    X0, X1, Y0, Y1 = 60, 505, 160, 18
    xs = lambda us: X0 + math.log10(us) / 4 * (X1 - X0)     # 1 µs .. 10 ms
    ys = lambda c: Y0 - math.log10(max(c, 1)) / 7 * (Y0 - Y1)
    s.line(X0, Y0, X1, Y0, C['muted'], 0.7, arrow='a')
    s.line(X0, Y0, X0, Y1 - 4, C['muted'], 0.7, arrow='a')
    for us, lab in [(1, '1 µs'), (10, '10 µs'), (100, '100 µs'), (1000, '1 ms'), (10000, '10 ms')]:
        s.line(xs(us), Y0 - 2, xs(us), Y0 + 2, C['muted'], 0.7)
        s.text(xs(us), Y0 + 11, lab, size=6, fill=C['muted'])
    for c in (1, 10, 1000, 100000, 10000000):
        s.text(X0 - 4, ys(c) + 2, f'{c:,}'.replace(',', ' '), size=5.8, anchor='end', fill=C['muted'])
    s.text(X0 - 4, Y1 - 8, 'samples (log)', size=6, anchor='start', fill=C['muted'])

    def curve(peak, width, tail_to, tail_level, color, dash=None):
        pts = []
        for i in range(0, 161):
            lu = i / 40          # 0..4
            us = 10 ** lu
            if us > tail_to:
                break
            body = 7 * math.exp(-((lu - math.log10(peak)) / width) ** 2)
            tail = tail_level * max(0, 1 - (lu - math.log10(peak)) / (math.log10(tail_to) - math.log10(peak))) if lu > math.log10(peak) else 0
            v = max(body, tail)
            if v < 0.05 and lu > math.log10(peak):
                v = 0.05
            pts.append((xs(us), Y0 - v / 7 * (Y0 - Y1)))
        d = 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)
        s.path(d, color, 1.3, dash=dash)
        return pts[-1]
    end_rt = curve(8, 0.22, 60, 2.2, C['teal'])
    end_st = curve(12, 0.3, 4000, 3.2, C['red'], dash='4 2')
    s.line(xs(60), Y0, xs(60), Y1 + 30, C['teal'], 0.8, dash='2 2')
    s.text(xs(60) + 3, Y1 + 30, 'RT max ≈ 60 µs', size=6.3, fill=C['teal_d'], anchor='start', weight=700)
    s.line(xs(4000), Y0, xs(4000), Y1 + 50, C['red'], 0.8, dash='2 2')
    s.text(xs(4000) - 3, Y1 + 50, 'stock max ≈ 4 ms', size=6.3, fill=C['red'], anchor='end', weight=700)
    s.text(xs(16), Y1 + 6, 'both: typical ≈ 5–15 µs', size=6.3, fill=C['ink'], anchor='start')
    s.text(260, 186, 'Schematic, shapes as typically seen on a Cortex-A SoC under stress: the medians are similar, the tails are not. Real-time is about the tail.', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 10
@fig('tool-map')
def _():
    s = Svg(520, 236, 'f101', 'Which debugging and tracing tool looks at which layer')
    layers = [
        ('application code', 'gdb · Valgrind · sanitizers · perf record (user stacks) · uprobes', 'run'),
        ('libraries', 'ltrace · gdb · uprobes in bpftrace', 'run'),
        ('system calls', 'strace · perf trace · bpftrace tracepoint:syscalls', 'wait'),
        ('scheduler, memory, VFS, net', 'ftrace / trace-cmd · perf sched · bpftrace / BCC · /proc', 'work'),
        ('block and network devices', 'biolatency · iostat · ss · ip -s · tcpdump · ethtool -S', 'work'),
        ('drivers, interrupts', 'dmesg · /proc/interrupts · ftrace irq events · dynamic debug', 'work'),
        ('CPU hardware', 'perf stat (PMU counters) · perf c2c · cache, branch, stall events', 'idle'),
    ]
    for i, (n, d, k) in enumerate(layers):
        y = 10 + i * 30
        fill, stroke, tc = KIND[k]
        s.rect(10, y, 150, 25, fill, stroke, rx=3)
        s.text(85, y + 15.5, n, size=6.8, weight=700, fill=tc)
        s.rect(166, y, 344, 25, C['paper'], C['line'], rx=3)
        s.text(174, y + 15.5, d, size=6.4, anchor='start')
    s.text(260, 228, 'Start broad and cheap (top, vmstat, perf stat, /proc), then zoom in with tracing only on the layer that the numbers point to.', size=6.4, fill=C['muted'])
    return s.render()
