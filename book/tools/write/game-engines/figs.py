"""Figures of ch/game-engines.html (topic 29). Numbers in f-4-1 come from experiments/dod_bench_output.txt."""
import math
from pathlib import Path
from svglib import Svg, Timeline, C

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


def arrow(s, x1, y1, x2, y2, col='t', color=None, dash=None, sw=1.1):
    s.line(x1, y1, x2, y2, color or {'t': C['teal'], 'r': C['red'], 'a': C['amber'], 'k': C['ink'], 'g': C['green'], 'm': C['muted']}[col], sw, arrow=col, dash=dash)


# ---------------------------------------------------------------- 1.1 engine layers
@fig('engine-layers')
def _():
    s = Svg(600, 262, 'f11', 'Layers of a game engine runtime from the platform layer up to rendering, with the tools column beside them')
    W = 455
    s.box(20, 222, W, 32, 'Platform layer', ['OS, window and swap chain, file I/O, threads, high-resolution timer, input devices, GPU device'], kind='idle', size=6.3)
    s.box(20, 182, W, 32, 'Core', ['allocators and pools · containers · math (vectors, quaternions) · logging · profiling markers · job system'], kind='lock', size=6.3)
    s.box(20, 142, W, 32, 'Resources', ['asset registry and IDs · async loading · streaming · reference-counted handles · hot reload'], kind='wait', size=6.3)
    s.box(20, 102, W, 32, 'World', ['entities and components (or an object tree) · transform hierarchy · events · gameplay scripts'], kind='run', size=6.3)
    xs = [20, 112, 204, 296, 388]
    for x, (t, r) in zip(xs, [('Physics', 'collision, solver'), ('Animation', 'poses, blending'), ('AI / navigation', 'paths, behaviour'), ('Audio', '3D sources, mix'), ('Networking', 'replication')]):
        s.box(x, 58, 87, 36, t, [r], kind='work', size=6.2)
    s.box(20, 14, 270, 36, 'Renderer', ['visibility · draw lists · render graph · GPU API'], kind='ok', size=6.2)
    s.box(296, 14, 87, 36, 'UI', ['menus, HUD'], kind='ok', size=6.2)
    s.box(388, 14, 87, 36, 'Audio output', ['device mixing'], kind='ok', size=6.2)
    s.box(492, 14, 96, 240, 'Tools (editor side)', ['', 'level editor', 'asset importers', 'cookers per platform', 'profiler and', 'frame debugger', 'build and', 'packaging', '', 'often more code', 'than the runtime'], kind='idle', size=6.2)
    s.line(483, 20, 483, 250, C['line'], 0.8, dash='2 2')
    return s.render()


# ---------------------------------------------------------------- 2.1 accumulator interactive
FIGS['ts-plot'] = dyn(600, 178, 'f21', 'Frame timeline of a fixed-timestep loop: frames on the wall clock with their update and render work, number of fixed steps per frame, and the time owed in the accumulator', 'ts-dyn')


# ---------------------------------------------------------------- 2.2 frame pipeline
@fig('frame-pipeline')
def _():
    s = Svg(600, 200, 'f22', 'Pipelined frame: game thread, render thread, GPU and display work on different frames at the same time; input to photon spans about three refresh intervals')
    tl = Timeline(s, ['Input', 'Game thread', 'Render thread', 'GPU', 'Display'], x0=80, y0=18, lane_h=20, gap=8, t0=0, t1=84, x1=590)
    for k in range(5):
        t = k * 16.67
        s.line(tl.x(t), 14, tl.x(t), tl.bottom() + 2, C['line'], 0.7, dash='2 2')
    tl.mark(0, 1.5, 'input sampled', color=C['red'])
    tl.seg(1, 1, 12, 'simulate N', kind='run')
    tl.seg(1, 16.67, 29, 'simulate N+1', kind='idle')
    tl.seg(1, 33.3, 45, 'N+2', kind='idle')
    tl.seg(2, 16.67, 25, 'build N', kind='run')
    tl.seg(2, 33.3, 41, 'build N+1', kind='idle')
    tl.seg(3, 25, 40, 'render N', kind='run')
    tl.seg(3, 41.5, 56, 'render N+1', kind='idle')
    tl.seg(4, 50, 66.67, 'scan out N', kind='ok')
    tl.seg(4, 66.67, 83.3, 'scan out N+1', kind='idle')
    tl.arrow(0, 1.5, 4, 58, color='r')
    tl.axis([0, 16.67, 33.3, 50, 66.67, 83.3], unit=' ms', fmt=lambda v: f'{v:.0f}')
    s.text(300, 196, 'Dashed: vsync every 16.7 ms (60 Hz). Coloured boxes follow frame N; red arrow: input to photon ≈ 57 ms. Grey: later frames overlapping it.', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.1 object models
@fig('object-models')
def _():
    s = Svg(600, 232, 'f31', 'Three ways to model game objects: a deep inheritance tree, objects made of components, and an entity component system with data in tables')
    s.text(105, 12, 'A · Deep inheritance', size=7.4, weight=600)
    s.text(300, 12, 'B · Objects with components', size=7.4, weight=600)
    s.text(495, 12, 'C · Entity Component System', size=7.4, weight=600)
    # A
    nodes = {'GameObject': (105, 30), 'Movable': (75, 66), 'Static': (160, 66), 'Character': (40, 102), 'Vehicle': (100, 102),
             'Player': (28, 138), 'Enemy': (84, 138), 'Projectile': (160, 102)}
    edges = [('GameObject', 'Movable'), ('GameObject', 'Static'), ('Movable', 'Character'), ('Movable', 'Vehicle'), ('Movable', 'Projectile'),
             ('Character', 'Player'), ('Character', 'Enemy')]
    for a, b in edges:
        s.line(nodes[a][0], nodes[a][1] + 8, nodes[b][0], nodes[b][1] - 8, C['muted'], 0.8)
    for n, (x, y) in nodes.items():
        s.box(x - 26, y - 8, 52, 16, None, [n], kind='idle', size=6.2)
    s.box(110, 160, 92, 28, None, ['Enemy that drives', 'a vehicle and is static?'], kind='bad', size=6)
    s.line(96, 146, 130, 160, C['red'], 0.8, dash='2 2')
    s.line(110, 110, 150, 160, C['red'], 0.8, dash='2 2')
    s.lines(105, 202, ['new combinations do not fit the tree;', 'shared code drifts up into a huge base class'], size=6, fill=C['muted'])
    # B
    s.rect(225, 26, 150, 128, fill=C['grey_bg'], stroke=C['line'])
    s.text(300, 40, 'GameObject "Enemy"', size=6.6, weight=600)
    for i, (n, d) in enumerate([('Transform', 'position, parent'), ('MeshRenderer', 'mesh, material'), ('Rigidbody', 'mass, velocity'), ('Health', 'hp, Update()'), ('EnemyAI', 'target, Update()')]):
        s.box(235, 50 + i * 20, 130, 17, None, [f'{n} · {d}'], kind='run' if i >= 3 else 'work', size=6)
    s.lines(300, 172, ['behaviour by composition, not by tree;', 'each object and component is its own heap', 'allocation; each script has its own Update()'], size=6, fill=C['muted'])
    # C
    s.box(410, 24, 38, 16, None, ['id 42'], kind='lock', size=6)
    s.text(470, 35, 'entity = just an id', size=6, anchor='start', fill=C['muted'])
    cols = ['Position', 'Velocity', 'Health']
    for j, cname in enumerate(cols):
        x = 410 + j * 60
        s.rect(x, 48, 56, 14, fill=C['teal_bg'], stroke=C['teal'])
        s.text(x + 28, 58, cname, size=6.2, weight=600)
        for i in range(4):
            s.rect(x, 62 + i * 13, 56, 13, fill='#ffffff', stroke=C['line'])
            s.text(x + 28, 71 + i * 13, ['(3,1)', '(0,2)', '100', ][j] if i == 0 else '…', size=5.8, mono=True, fill=C['muted'])
    s.text(495, 126, 'components = plain data in arrays', size=6, fill=C['muted'])
    s.box(410, 136, 176, 18, None, ['Movement system: for (Position, Velocity)'], kind='run', size=6)
    s.box(410, 158, 176, 18, None, ['Damage system: for (Health, Hit)'], kind='run', size=6)
    s.lines(495, 192, ['systems = functions over every entity', 'that has the components they ask for'], size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.2 ECS memory layout (tabs)
def cellrow(s, x, y, labels, w=26, h=13, fill='#ffffff', stroke=C['line'], size=5.8):
    for i, l in enumerate(labels):
        s.rect(x + i * w, y, w, h, fill=fill, stroke=stroke, rx=1)
        s.text(x + i * w + w / 2, y + h - 3.6, l, size=size, mono=True)


@fig('ecs-archetype')
def _():
    s = Svg(600, 200, 'f32a', 'Archetype storage: one table per component combination, each component a column array; the entity index maps an entity to its table and row')
    s.text(60, 14, 'Entity index', size=7, weight=600)
    for i, (e, t) in enumerate([('e1', 'A:0'), ('e2', 'B:0'), ('e3', 'A:1'), ('e4', 'C:0'), ('e5', 'A:2'), ('e6', 'B:1')]):
        cellrow(s, 30, 22 + i * 15, [e, t], w=30, h=14)
    s.text(60, 124, 'entity → (table, row)', size=6, fill=C['muted'])
    tables = [('Table A · {Position, Velocity}', ['Position', 'Velocity'], ['e1', 'e3', 'e5'], 22, True),
              ('Table B · {Position, Velocity, Health}', ['Position', 'Velocity', 'Health'], ['e2', 'e6'], 88, True),
              ('Table C · {Position, Mesh}', ['Position', 'Mesh'], ['e4'], 146, False)]
    for title, cols, ents, y, match in tables:
        s.text(120, y - 4, title, size=6.4, weight=600, anchor='start', fill=C['teal_d'] if match else C['muted'])
        s.rect(120, y, 30, 12, fill=C['grey_bg'], stroke=C['line'], rx=1); s.text(135, y + 8.6, 'entity', size=5.6)
        for j, cname in enumerate(cols):
            s.rect(152 + j * 74, y, 72, 12, fill=C['teal_bg'] if match and cname in ('Position', 'Velocity') else C['grey_bg'], stroke=C['line'], rx=1)
            s.text(152 + j * 74 + 36, y + 8.6, cname + '[ ]', size=5.8, mono=True)
        for i, e in enumerate(ents):
            s.rect(120, y + 12 + i * 12, 30, 12, fill='#ffffff', stroke=C['line'], rx=1); s.text(135, y + 20.6 + i * 12, e, size=5.8, mono=True)
            for j, cname in enumerate(cols):
                s.rect(152 + j * 74, y + 12 + i * 12, 72, 12, fill='#ffffff', stroke=C['line'], rx=1)
                s.text(152 + j * 74 + 36, y + 20.6 + i * 12, f'{cname[0].lower()}[{i}]', size=5.8, mono=True, fill=C['muted'])
    s.box(410, 22, 180, 70, 'Query (Position, Velocity)', ['matches tables A and B (cached)', 'walks each column front to back:', 'contiguous, prefetch-friendly,', 'SIMD-friendly'], kind='run', size=6.1)
    s.box(410, 100, 180, 62, 'Price', ['adding or removing a component', 'moves the entity to another table', '(copy every column of its row)'], kind='wait', size=6.1)
    s.text(500, 180, 'Unity Entities (chunks of 16 KB), Bevy tables, flecs', size=6, fill=C['muted'])
    return s.render()


@fig('ecs-sparse')
def _():
    s = Svg(600, 200, 'f32b', 'Sparse-set storage: each component type has a sparse array indexed by entity id pointing into a packed dense array')
    s.text(20, 16, 'Pool<Velocity>', size=7, weight=600, anchor='start')
    s.text(20, 34, 'sparse (by entity id)', size=6, anchor='start', fill=C['muted'])
    sparse = ['–', '0', '–', '1', '–', '2', '–', '–']
    for i, v in enumerate(sparse):
        s.rect(120 + i * 30, 24, 30, 14, fill=C['grey_bg'] if v == '–' else C['amber_bg'], stroke=C['line'], rx=1)
        s.text(135 + i * 30, 34, v, size=6, mono=True)
        s.text(135 + i * 30, 20, f'e{i}', size=5.6, fill=C['muted'])
    s.text(20, 66, 'dense entity ids', size=6, anchor='start', fill=C['muted'])
    s.text(20, 86, 'dense components', size=6, anchor='start', fill=C['muted'])
    for i, e in enumerate(['e1', 'e3', 'e5']):
        s.rect(120 + i * 40, 56, 40, 14, fill='#ffffff', stroke=C['line'], rx=1); s.text(140 + i * 40, 66, e, size=6, mono=True)
        s.rect(120 + i * 40, 76, 40, 14, fill=C['teal_bg'], stroke=C['teal'], rx=1); s.text(140 + i * 40, 86, f'vel[{i}]', size=6, mono=True)
    for src, dst in [(1, 0), (3, 1), (5, 2)]:
        s.line(135 + src * 30, 38, 140 + dst * 40, 56, C['amber'], 0.8, arrow='a')
    s.text(20, 120, 'Pool<Position>', size=7, weight=600, anchor='start')
    for i, e in enumerate(['e3', 'e0', 'e1', 'e5', 'e7', 'e2']):
        s.rect(120 + i * 40, 128, 40, 14, fill='#ffffff', stroke=C['line'], rx=1); s.text(140 + i * 40, 138, e, size=6, mono=True)
        s.rect(120 + i * 40, 142, 40, 14, fill=C['teal_bg'], stroke=C['teal'], rx=1); s.text(140 + i * 40, 152, f'pos[{i}]', size=6, mono=True)
    s.text(20, 152, 'dense, own order', size=6, anchor='start', fill=C['muted'])
    s.box(400, 20, 190, 64, 'Add / remove a component', ['O(1): append to dense, set sparse;', 'remove = swap with last element.', 'No other component moves.'], kind='run', size=6.1)
    s.box(400, 92, 190, 72, 'Query (Position, Velocity)', ['iterate the smaller pool (Velocity),', 'look up Position through its sparse', 'array: random access per entity', 'unless the pools are sorted together'], kind='wait', size=6.1)
    s.text(495, 182, 'EnTT, Bevy SparseSet storage, specs', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.3 structural change stepper
@fig('ecs-move')
def _():
    s = Svg(600, 196, 'f33', 'Adding a component moves an entity to another archetype table; the hole is filled by swapping in the last row', svg_id='ecsmove')
    s.raw('<style>#ecsmove [data-step]:not(.on){opacity:0}</style>')
    def table(x, y, title, cols, rows):
        s.text(x, y - 5, title, size=6.6, weight=600, anchor='start')
        for j, cn in enumerate(['entity'] + cols):
            s.rect(x + j * 58, y, 56, 13, fill=C['teal_bg'] if j else C['grey_bg'], stroke=C['line'], rx=1)
            s.text(x + j * 58 + 28, y + 9, cn, size=5.9)
        for i, r in enumerate(rows):
            for j, v in enumerate(r):
                s.rect(x + j * 58, y + 13 + i * 13, 56, 13, fill='#ffffff', stroke=C['line'], rx=1)
                s.text(x + j * 58 + 28, y + 22 + i * 13, v, size=5.9, mono=True)
    # step 1: initial
    s.g(step='1')
    table(20, 30, 'Table {Position, Velocity}', ['Position', 'Velocity'], [['e4', 'p4', 'v4'], ['e7', 'p7', 'v7'], ['e2', 'p2', 'v2'], ['e9', 'p9', 'v9']])
    table(330, 30, 'Table {Position, Velocity, Burning}', ['Position', 'Velocity', 'Burning'], [['e5', 'p5', 'v5', 'b5']])
    s.text(300, 150, 'gameplay calls add<Burning>(e7) while the Movement system is iterating table 1', size=6.4, fill=C['red'])
    s.end()
    s.g(step='2')
    table(20, 30, 'Table {Position, Velocity}', ['Position', 'Velocity'], [['e4', 'p4', 'v4'], ['e7', 'p7', 'v7'], ['e2', 'p2', 'v2'], ['e9', 'p9', 'v9']])
    table(330, 30, 'Table {Position, Velocity, Burning}', ['Position', 'Velocity', 'Burning'], [['e5', 'p5', 'v5', 'b5'], ['e7', 'p7', 'v7', 'b7']])
    s.rect(20, 56, 174, 13, fill='none', stroke=C['red'], sw=1.3)
    s.line(196, 62, 330, 75, C['teal'], 1.1, arrow='t')
    s.text(265, 92, 'copy every column, add the new one', size=6.1, fill=C['teal_d'])
    s.end()
    s.g(step='3')
    table(20, 30, 'Table {Position, Velocity}', ['Position', 'Velocity'], [['e4', 'p4', 'v4'], ['e9', 'p9', 'v9'], ['e2', 'p2', 'v2']])
    table(330, 30, 'Table {Position, Velocity, Burning}', ['Position', 'Velocity', 'Burning'], [['e5', 'p5', 'v5', 'b5'], ['e7', 'p7', 'v7', 'b7']])
    s.rect(20, 56, 174, 13, fill='none', stroke=C['amber'], sw=1.3)
    s.text(105, 112, 'swap-remove: the last row (e9) fills the hole', size=6.1, fill=C['amber_d'])
    s.box(20, 124, 260, 30, None, ['entity index updated: e7 → (table 2, row 1),', 'e9 → (table 1, row 1)'], kind='wait', size=6.1)
    s.end()
    s.g(step='4')
    s.box(20, 30, 250, 92, 'Why engines defer it', ['the iterator over table 1 now skips e9', '(it moved into a row already visited)', 'and a pointer to p9 is stale.', 'So add/remove during iteration goes into', 'a command buffer, applied at a sync point.'], kind='bad', size=6.2)
    s.box(330, 30, 250, 92, 'Command buffer', ['frame: Movement · AI · Damage …', 'commands: add<Burning>(e7), despawn(e3)', 'sync point: apply all, update tables', 'Bevy Commands, Unity EntityCommandBuffer,', 'flecs deferred mode'], kind='run', size=6.2)
    s.end()
    return s.render()


# ---------------------------------------------------------------- 3.4 generational handles
@fig('handles')
def _():
    s = Svg(600, 150, 'f34', 'Generational handles: a handle stores a slot index and a generation; destroying an entity bumps the generation so old handles are detected as stale')
    s.text(20, 16, 'Slot array', size=7, weight=600, anchor='start')
    gens = ['g 2', 'g 1', 'g 7', 'g 5→6', 'g 1', 'g 3']
    for i, gtxt in enumerate(gens):
        hot = i == 3
        s.rect(20 + i * 52, 24, 50, 30, fill=C['red_bg'] if hot else C['grey_bg'], stroke=C['red'] if hot else C['line'], rx=2)
        s.text(45 + i * 52, 36, f'slot {i}', size=6, fill=C['muted'])
        s.text(45 + i * 52, 48, gtxt, size=6.2, mono=True)
    s.box(20, 76, 150, 34, 'Handle held by a turret', ['{ index 3, generation 5 }'], kind='idle', size=6.2)
    s.line(110, 76, 176, 55, C['muted'], 0.9, arrow='m')
    s.box(190, 76, 150, 34, 'Lookup after destroy', ['5 ≠ 6 → stale, returns null'], kind='bad', size=6.2)
    s.box(360, 24, 225, 86, 'Why not a raw pointer', ['the enemy died and its slot was reused:', 'a pointer would now point at a different', 'object (or freed memory). The handle is', '8 bytes, copyable, serialisable, and', 'detects reuse with one compare.'], kind='run', size=6.2)
    s.text(300, 138, 'Unity Entity = {Index, Version}; Bevy Entity = {index, generation}; EnTT packs both into one 32- or 64-bit integer', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.5 system schedule
@fig('schedule')
def _():
    s = Svg(600, 196, 'f35', 'A scheduler derives which systems may run in parallel from their declared reads and writes')
    rows = [('Input', '–', 'PlayerIntent'), ('AiThink', 'Position', 'AiIntent'), ('Steering', 'PlayerIntent, AiIntent', 'Velocity'),
            ('Movement', 'Velocity', 'Position'), ('Animation', 'Velocity', 'Pose'), ('Audio', 'Position', 'AudioSource'), ('Collision', 'Position', 'Contacts')]
    s.text(20, 14, 'System', size=6.5, weight=600, anchor='start'); s.text(84, 14, 'reads', size=6.5, weight=600, anchor='start'); s.text(186, 14, 'writes', size=6.5, weight=600, anchor='start')
    for i, (n, r, w) in enumerate(rows):
        y = 28 + i * 20
        s.text(20, y, n, size=6.3, anchor='start', mono=True)
        s.text(84, y, r, size=6, anchor='start', fill=C['teal_d'])
        s.text(186, y, w, size=6, anchor='start', fill=C['red'])
    s.line(15, 18, 250, 18, C['line'], 0.7)
    tl = Timeline(s, ['Worker 1', 'Worker 2', 'Worker 3'], x0=310, y0=24, lane_h=22, gap=8, t0=0, t1=10, x1=590)
    tl.seg(0, 0, 2.2, 'Input', kind='run'); tl.seg(1, 0, 3, 'AiThink', kind='run')
    tl.seg(0, 3, 4.6, 'Steering', kind='work')
    tl.seg(0, 4.6, 7, 'Movement', kind='run'); tl.seg(1, 4.6, 6.4, 'Animation', kind='run')
    tl.seg(0, 7, 8.6, 'Audio', kind='run'); tl.seg(1, 7, 9.6, 'Collision', kind='run')
    for t in (3, 4.6, 7):
        s.line(tl.x(t), 20, tl.x(t), tl.bottom() + 2, C['amber'], 0.8, dash='2 2')
    s.lines(450, 128, ['dashed: a write must finish before anyone reads it.', 'Systems that only read the same data, or write', 'different data, run side by side. Worker 3 idles:', 'the data dependencies, not the core count, limit speed-up.'], size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.1 DOD benchmark
@fig('dod-bench')
def _():
    s = Svg(600, 176, 'f41', 'Measured cost per entity to move two million entities, by memory layout, and cost of spawning bullets with new/delete versus a pool')
    s.text(20, 14, 'Move 2,000,000 entities: x += v·dt (ns per entity, best of 20 runs)', size=7, weight=600, anchor='start')
    data = [('Objects on the heap, virtual Update(), shuffled', 24.39, '112 B object + pointer', 'bad'),
            ('Array of fat structs (hot and cold fields mixed)', 10.56, '104 B per entity', 'wait'),
            ('Array of small structs (hot fields only)', 1.68, '24 B per entity', 'run'),
            ('Structure of arrays (six float arrays)', 1.32, '24 B per entity', 'run')]
    col = {'bad': (C['red_bg'], C['red']), 'wait': (C['amber_bg'], C['amber']), 'run': (C['teal_bg'], C['teal'])}
    for i, (lab, v, by, k) in enumerate(data):
        y = 24 + i * 22
        s.text(20, y + 10, lab, size=6.2, anchor='start')
        w = v / 25 * 180
        s.rect(250, y + 2, w, 13, fill=col[k][0], stroke=col[k][1], rx=1.5)
        s.text(250 + w + 4, y + 11.5, f'{v:.2f} ns  ({by})', size=6.1, anchor='start', mono=True)
    s.text(20, 128, 'Spawn and despawn 3,000,000 bullets (ns per spawn+despawn)', size=7, weight=600, anchor='start')
    for i, (lab, v, k) in enumerate([('new / delete per bullet', 15.6, 'wait'), ('pool with a free list', 3.8, 'run')]):
        y = 136 + i * 18
        s.text(20, y + 10, lab, size=6.2, anchor='start')
        w = v / 25 * 180
        s.rect(250, y + 2, w, 12, fill=col[k][0], stroke=col[k][1], rx=1.5)
        s.text(250 + w + 4, y + 11, f'{v:.1f} ns', size=6.1, anchor='start', mono=True)
    return s.render()


# ---------------------------------------------------------------- 4.2 allocators
@fig('allocators')
def _():
    s = Svg(600, 186, 'f42', 'Three engine allocators: a per-frame linear arena that is reset each frame, a double-buffered version, and a fixed-size pool with an intrusive free list')
    s.text(105, 14, 'Frame arena (linear / bump)', size=7, weight=600)
    xs = [20, 60, 82, 130, 150]
    for (a, b), lab in zip([(20, 60), (60, 82), (82, 130), (130, 150)], ['cull list', 'tmp', 'draw cmds', 'str']):
        s.rect(a, 26, b - a, 18, fill=C['teal_bg'], stroke=C['teal'], rx=1); s.text((a + b) / 2, 38, lab, size=5.8)
    s.rect(150, 26, 40, 18, fill='#ffffff', stroke=C['line'], rx=1)
    s.line(150, 52, 150, 45, C['red'], 1, arrow='r'); s.text(150, 60, 'offset', size=6, fill=C['red'])
    s.lines(105, 76, ['alloc = round up, offset += size', 'free = nothing; reset offset to 0', 'at the end of the frame', 'cost: a few instructions'], size=6.1, fill=C['muted'])
    s.text(300, 14, 'Double-buffered arena', size=7, weight=600)
    s.box(222, 26, 74, 30, 'Arena A', ['frame N writes'], kind='run', size=6)
    s.box(304, 26, 74, 30, 'Arena B', ['frame N−1, read', 'by render thread'], kind='wait', size=6)
    s.lines(300, 76, ['swap A and B each frame and reset', 'the one that is now free: data lives', 'exactly two frames, long enough for', 'a pipelined render thread'], size=6.1, fill=C['muted'])
    s.text(495, 14, 'Pool with free list', size=7, weight=600)
    used = [1, 0, 1, 1, 0, 1, 0]
    for i, u in enumerate(used):
        s.rect(405 + i * 26, 26, 24, 18, fill=C['teal_bg'] if u else '#ffffff', stroke=C['teal'] if u else C['line'], rx=1)
        s.text(417 + i * 26, 38, 'live' if u else 'free', size=5.6, fill=C['ink'] if u else C['muted'])
    s.path('M 417 26 C 417 14, 509 14, 509 26', C['amber'], 0.9, arrow='a')
    s.path('M 509 26 C 509 16, 561 16, 561 26', C['amber'], 0.9, arrow='a')
    s.text(400, 58, 'head →', size=6, anchor='start', fill=C['amber_d']); s.line(426, 55, 432, 45, C['amber'], 0.9, arrow='a')
    s.lines(495, 76, ['equal-size slots; a free slot stores the', 'index of the next free slot in itself', 'alloc = pop head, free = push head', 'no fragmentation, O(1), cache-warm'], size=6.1, fill=C['muted'])
    s.box(20, 136, 560, 40, None, ['Rule of thumb: nothing in the frame loop calls the general-purpose heap. Long-lived assets come from level or streaming heaps,',
                                    'per-frame scratch from the arena, many small same-size objects (bullets, particles, contacts, network packets) from pools.'], kind='idle', size=6.2, align='start')
    return s.render()


# ---------------------------------------------------------------- 5.1 physics step
@fig('physics-step')
def _():
    s = Svg(600, 152, 'f51', 'One physics step: integrate velocities, broad phase, narrow phase, build islands, solve constraints, integrate positions, report events and put still bodies to sleep')
    steps = [('1 Forces', ['gravity, user forces', 'v += a·dt'], 'work'), ('2 Broad phase', ['moving AABBs in a', 'tree / grid / sweep', '→ candidate pairs'], 'run'),
             ('3 Narrow phase', ['exact shape tests', '(SAT, GJK/EPA)', '→ contact manifolds'], 'run'), ('4 Islands', ['groups of touching', 'bodies; sleeping', 'islands are skipped'], 'idle')]
    for i, (t, r, k) in enumerate(steps):
        s.box(20 + i * 146, 14, 128, 54, t, r, kind=k, size=6.1)
        if i: arrow(s, 20 + i * 146 - 18, 41, 20 + i * 146 - 2, 41)
    steps2 = [('5 Solve constraints', ['contacts, joints, friction;', 'sequential impulses,', '8–10 iterations'], 'wait'), ('6 Integrate positions', ['x += v·dt', '(semi-implicit Euler)'], 'work'),
              ('7 Events and sleep', ['contact begin / end', 'callbacks; slow bodies', 'go to sleep'], 'ok')]
    for i, (t, r, k) in enumerate(steps2):
        s.box(93 + i * 146, 86, 128, 54, t, r, kind=k, size=6.1)
        if i: arrow(s, 93 + i * 146 - 18, 113, 93 + i * 146 - 2, 113)
    s.path('M 532 68 C 532 80, 157 74, 157 86', C['teal'], 1.1, arrow='t')
    return s.render()


# ---------------------------------------------------------------- 5.2 integrators phase plot
@fig('integrators')
def _():
    s = Svg(600, 214, 'f52', 'Phase portrait of a mass on a spring stepped at 30 Hz for one second: explicit Euler spirals outward, semi-implicit Euler stays on a closed orbit')
    K, dt, w = 100.0, 1 / 30, 10.0
    def run(kind, n=30):
        x, v, pts = 1.0, 0.0, [(1.0, 0.0)]
        for _ in range(n):
            if kind == 'exp':
                a = -K * x; x += v * dt; v += a * dt
            else:
                v += -K * x * dt; x += v * dt
            pts.append((x, v / w))
        return pts
    cx, cy, sc = 150, 108, 18
    s.line(cx - 92, cy, cx + 92, cy, C['line'], 0.7); s.line(cx, cy - 96, cx, cy + 96, C['line'], 0.7)
    s.text(cx + 92, cy + 10, 'x', size=6.4, fill=C['muted']); s.text(cx + 8, cy - 90, 'v/ω', size=6.4, fill=C['muted'])
    def poly(pts, color, sw=1.1, dash=None):
        d = 'M ' + ' L '.join(f'{cx + p[0] * sc:.1f} {cy - p[1] * sc:.1f}' for p in pts)
        s.path(d, color, sw, dash=dash)
    circ = [(math.cos(t / 60 * 2 * math.pi), math.sin(t / 60 * 2 * math.pi)) for t in range(61)]
    poly(circ, C['muted'], 0.8, dash='2 2')
    pe, ps = run('exp'), run('semi')
    poly([p for p in pe if abs(p[0]) < 5 and abs(p[1]) < 5.2], C['red'], 1.1)
    poly(ps, C['teal'], 1.4)
    s.text(cx, 206, 'one second at 30 Hz (30 steps), k = 100 N/m, m = 1 kg', size=6, fill=C['muted'])
    s.text(330, 30, 'Energy after 10 s (E / E₀), from experiments/integrators.py', size=7, weight=600, anchor='start')
    rows = [('step', 'explicit Euler', 'semi-implicit', 'velocity Verlet'), ('30 Hz', '5.3 × 10¹³', '1.02', '1.00'), ('60 Hz', '1.4 × 10⁷', '1.06', '1.00'), ('120 Hz', '4.0 × 10³', '1.04', '1.00')]
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            s.text(340 + j * 64, 50 + i * 15, v, size=6.2, anchor='start', weight=600 if i == 0 else 400, fill=C['red'] if (j == 1 and i) else C['ink'])
    s.box(330, 120, 260, 70, None, ['red: explicit Euler uses the old velocity to move, so', 'every step adds energy; the orbit spirals out.', 'teal: semi-implicit Euler updates velocity first and', 'moves with the new one; energy oscillates but stays', 'bounded. Dashed: the exact orbit.'], kind='idle', size=6.2, align='start')
    return s.render()


# ---------------------------------------------------------------- 5.3 broad-phase interactive
FIGS['bp-plot'] = dyn(600, 190, 'f53', 'Uniform grid broad phase: circles in a world split into cells, and bars comparing brute-force pair tests with grid insertions, in-cell tests and real overlaps', 'bp-dyn')


# ---------------------------------------------------------------- 5.4 broad-phase methods
@fig('broad-methods')
def _():
    s = Svg(600, 196, 'f54', 'Three broad-phase structures: a uniform grid or spatial hash, sort and sweep along one axis, and a dynamic AABB tree')
    pts = [(30, 40), (52, 48), (110, 35), (140, 100), (150, 110), (70, 120), (40, 140), (120, 150)]
    s.text(100, 14, 'Uniform grid / spatial hash', size=7, weight=600)
    for k in range(5):
        s.line(20 + k * 40, 22, 20 + k * 40, 172, C['line'], 0.6);
    for k in range(5):
        s.line(20, 22 + k * 37.5, 180, 22 + k * 37.5, C['line'], 0.6)
    for x, y in pts:
        s.circle(x, y, 6, fill=C['teal_bg'], stroke=C['teal'])
    s.rect(140, 97.5, 40, 37.5, fill='none', stroke=C['amber'], sw=1.2)
    s.text(100, 186, 'test only pairs in the same or adjacent cells', size=6, fill=C['muted'])
    s.text(300, 14, 'Sort and sweep (x axis)', size=7, weight=600)
    ivs = [(212, 236, 'a'), (226, 252, 'b'), (262, 282, 'c'), (300, 330, 'd'), (318, 340, 'e'), (322, 350, 'f'), (366, 386, 'g')]
    for i, (a, b, l) in enumerate(ivs):
        y = 34 + i * 16
        s.rect(a, y, b - a, 10, fill=C['teal_bg'], stroke=C['teal'], rx=1); s.text(a - 5, y + 8, l, size=6, mono=True)
    s.line(206, 152, 394, 152, C['muted'], 0.8, arrow='m')
    s.lines(300, 166, ['sort interval starts; a pair is a candidate only', 'while the intervals overlap: (a,b), (d,e), (d,f), (e,f)'], size=6, fill=C['muted'])
    s.text(500, 14, 'Dynamic AABB tree (BVH)', size=7, weight=600)
    s.rect(410, 26, 180, 74, fill='none', stroke=C['ink'], sw=0.9)
    s.rect(416, 32, 74, 62, fill='none', stroke=C['amber'], sw=0.9, extra='stroke-dasharray="3 2"')
    s.rect(500, 40, 84, 54, fill='none', stroke=C['amber'], sw=0.9, extra='stroke-dasharray="3 2"')
    for x, y in [(432, 48), (470, 76), (520, 56), (560, 80)]:
        s.circle(x, y, 7, fill=C['teal_bg'], stroke=C['teal'])
    s.circle(500, 118, 4, fill=C['ink'], stroke=C['ink'])
    for x in (460, 540):
        s.line(500, 118, x, 140, C['muted'], 0.8); s.circle(x, 140, 4, fill=C['amber_bg'], stroke=C['amber'])
        for dx in (-14, 14):
            s.line(x, 140, x + dx, 160, C['muted'], 0.8); s.circle(x + dx, 160, 3.5, fill=C['teal_bg'], stroke=C['teal'])
    s.text(500, 182, 'query descends only into boxes it overlaps', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 5.5 tunnelling
@fig('tunnel')
def _():
    s = Svg(600, 158, 'f55', 'Tunnelling: a fast object jumps over a thin wall between two steps; swept tests and speculative contacts prevent it')
    for i, (title, note) in enumerate([('Discrete steps miss the wall', ['at 60 Hz a 600 m/s bullet moves 10 m', 'per step; a 0.2 m wall is never overlapped']),
                                        ('Swept test (CCD)', ['test the segment or swept shape from old to', 'new position; find time of impact, stop there']),
                                        ('Speculative contact', ['create a contact before touching; the solver', 'allows only the velocity that closes the gap'])]):
        x0 = 20 + i * 196
        s.text(x0 + 90, 14, title, size=7, weight=600)
        s.rect(x0 + 100, 26, 8, 70, fill=C['grey_bg'], stroke=C['ink'])
        if i == 0:
            s.circle(x0 + 40, 60, 6, fill=C['teal_bg'], stroke=C['teal']); s.text(x0 + 40, 80, 't', size=6.2)
            s.circle(x0 + 160, 60, 6, fill=C['red_bg'], stroke=C['red']); s.text(x0 + 160, 80, 't + dt', size=6.2)
            s.line(x0 + 48, 60, x0 + 152, 60, C['red'], 0.9, dash='3 2')
        elif i == 1:
            s.circle(x0 + 40, 60, 6, fill=C['teal_bg'], stroke=C['teal'])
            s.rect(x0 + 40, 54, 120, 12, fill=C['amber_bg'], stroke=C['amber'], extra='opacity="0.6"')
            s.circle(x0 + 94, 60, 6, fill=C['teal_bg'], stroke=C['teal'], sw=1.3); s.text(x0 + 94, 80, 'TOI', size=6.2, fill=C['teal_d'])
        else:
            s.circle(x0 + 40, 60, 6, fill=C['teal_bg'], stroke=C['teal'])
            s.line(x0 + 46, 60, x0 + 100, 60, C['teal'], 1.1, arrow='t')
            s.text(x0 + 70, 52, 'gap d', size=6.2, fill=C['teal_d'])
            s.text(x0 + 60, 82, 'v·dt ≤ d allowed', size=6.2, fill=C['muted'])
        s.lines(x0 + 90, 112, note, size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 6.1 transforms
@fig('transforms')
def _():
    s = Svg(600, 176, 'f61', 'Transform hierarchy: each node stores a local transform; world = parent world × local; changing one node marks its subtree dirty')
    nodes = {'Player (root)': (110, 24, False), 'Spine': (110, 60, False), 'Head': (40, 96, False), 'Right arm': (180, 96, True),
             'Hand': (180, 132, True), 'Sword': (180, 164, True)}
    for a, b in [('Player (root)', 'Spine'), ('Spine', 'Head'), ('Spine', 'Right arm'), ('Right arm', 'Hand'), ('Hand', 'Sword')]:
        s.line(nodes[a][0], nodes[a][1] + 8, nodes[b][0], nodes[b][1] - 8, C['muted'], 0.8)
    for n, (x, y, d) in nodes.items():
        s.box(x - 36, y - 8, 72, 16, None, [n], kind='bad' if d else 'idle', size=6.1)
    s.text(232, 99, '← rotated this frame', size=6.1, anchor='start', fill=C['red'])
    s.box(300, 14, 290, 60, 'Each node stores', ['local: position, rotation (quaternion), scale relative to parent', 'world: cached 4×4 (or 3×4) matrix, valid unless dirty', 'world = parent.world × local'], kind='run', size=6.2, align='start')
    s.box(300, 84, 290, 74, 'Dirty flags', ['setting a local transform marks the node and its subtree dirty;', 'world matrices are recomputed once, parents before children,', 'when someone needs them (render, physics sync).', 'Ten edits to the arm in one frame cost one recompute.'], kind='wait', size=6.2, align='start')
    return s.render()


# ---------------------------------------------------------------- 6.2 animation pipeline
@fig('anim-pipeline')
def _():
    s = Svg(600, 168, 'f62', 'Skeletal animation per frame: sample clips, blend poses, apply inverse kinematics, convert to model space, build the skinning palette and skin vertices on the GPU')
    top = [('Clips', ['keyframes per bone', '(compressed curves)'], 'idle'), ('Sample at t', ['lerp positions,', 'slerp / nlerp rotations'], 'work'),
           ('Blend', ['state machine, blend', 'trees, layers, masks'], 'work'), ('Local pose', ['one transform per', 'bone, parent-relative'], 'run')]
    for i, (t, r, k) in enumerate(top):
        s.box(20 + i * 146, 14, 124, 48, t, r, kind=k, size=6.1)
        if i: arrow(s, 20 + i * 146 - 20, 38, 20 + i * 146 - 2, 38)
    bot = [('IK and procedural', ['foot placement, look-at,', 'ragdoll blend'], 'work'), ('Model-space pose', ['walk the skeleton,', 'parents first'], 'run'),
           ('Skinning palette', ['bone model matrix ×', 'inverse bind matrix'], 'run'), ('GPU vertex shader', ['v = Σ wᵢ·Mᵢ·v_bind', '(≤ 4 bones per vertex)'], 'ok')]
    for i, (t, r, k) in enumerate(bot):
        s.box(20 + i * 146, 92, 124, 48, t, r, kind=k, size=6.1)
        if i: arrow(s, 20 + i * 146 - 20, 116, 20 + i * 146 - 2, 116)
    s.path('M 502 62 C 502 80, 82 74, 82 92', C['teal'], 1.1, arrow='t')
    s.text(300, 160, 'CPU or job system per character: everything above the shader; a crowd of 200 characters × 70 bones = 14,000 bone transforms per frame', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 7.1 render frame
@fig('render-frame')
def _():
    s = Svg(600, 214 + 8, 'f71', 'Engine side of rendering: extract render data from the world, determine visibility, build and sort draw lists, run the passes of a render graph, submit to the GPU; plus a 64-bit sort key')
    top = [('World', ['game thread state', 'for frame N'], 'idle'), ('Extract', ['copy what the renderer', 'needs; game moves on'], 'run'),
           ('Visibility', ['frustum and occlusion', 'culling, LOD choice'], 'work'), ('Draw lists', ['per pass; sort by key,', 'batch, instance'], 'work')]
    for i, (t, r, k) in enumerate(top):
        s.box(20 + i * 146, 14, 124, 46, t, r, kind=k, size=6.1)
        if i: arrow(s, 20 + i * 146 - 20, 37, 20 + i * 146 - 2, 37)
    s.text(300, 127, 'Render graph for frame N: passes declare the textures they read and write', size=6.4, fill=C['muted'])
    passes = ['Shadow maps', 'Depth pre-pass', 'G-buffer', 'Lighting', 'Transparent', 'Post-process', 'UI']
    for i, p in enumerate(passes):
        s.box(20 + i * 82, 88, 74, 26, None, [p], kind='ok', size=6.1)
        if i: arrow(s, 20 + i * 82 - 7, 101, 20 + i * 82 - 1, 101)
    s.path('M 502 60 C 502 72, 57 72, 57 88', C['teal'], 1.0, arrow='t')
    s.text(300, 146, 'Sort key: one integer per draw; sorting the integers groups draws that share state', size=6.6, weight=600)
    fields = [('layer', 2, C['grey_bg']), ('pass', 4, C['amber_bg']), ('translucent', 1, C['red_bg']), ('shader / material', 30, C['teal_bg']), ('depth', 24, C['violet_bg']), ('…', 3, C['grey_bg'])]
    x = 20
    for name, bitsn, col in fields:
        w = max(36, bitsn * 7.6)
        s.rect(x, 154, w, 22, fill=col, stroke=C['line'], rx=1)
        s.text(x + w / 2, 164, name, size=6.1); s.text(x + w / 2, 173, f'{bitsn} bits', size=5.6, fill=C['muted'])
        x += w
    s.lines(300, 190, ['opaque: front-to-back depth inside a material (early-z rejects hidden pixels); translucent: flip the translucent bit', 'and invert depth so they sort back-to-front for correct blending'], size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 8.1 assets
@fig('assets')
def _():
    s = Svg(600, 170, 'f81', 'Asset pipeline: source files are imported in the editor, cooked per platform into packages, then loaded asynchronously and streamed at run time behind handles')
    top = [('Source assets', ['.fbx .gltf .png .wav', 'from DCC tools'], 'idle'), ('Import (editor)', ['engine format +', 'metadata, stable GUID'], 'work'),
           ('Cook (per platform)', ['compress textures,', 'strip, bake, build LODs'], 'work'), ('Package', ['pak / bundle files,', 'sorted for streaming'], 'lock')]
    for i, (t, r, k) in enumerate(top):
        s.box(20 + i * 146, 14, 124, 48, t, r, kind=k, size=6.1)
        if i: arrow(s, 20 + i * 146 - 20, 38, 20 + i * 146 - 2, 38)
    bot = [('Async loader', ['I/O thread: read,', 'decompress, upload'], 'run'), ('Resource cache', ['GUID → loaded object,', 'reference counts'], 'run'),
           ('Handles in game', ['Handle<Mesh>: may be', '"still loading"'], 'run'), ('Streaming', ['load and evict by', 'distance and budget'], 'wait')]
    for i, (t, r, k) in enumerate(bot):
        s.box(20 + i * 146, 98, 124, 48, t, r, kind=k, size=6.1)
        if i: arrow(s, 20 + i * 146 - 20, 122, 20 + i * 146 - 2, 122)
    s.path('M 520 62 C 520 80, 82 80, 82 98', C['teal'], 1.1, arrow='t')
    s.text(300, 162, 'top row: build time, offline on the build machine · bottom row: run time, on the player\'s device', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 9.1 network models
@fig('net-models')
def _():
    s = Svg(600, 176, 'f91', 'Two network models: deterministic lockstep where peers exchange only inputs and each runs the whole simulation, and an authoritative server that sends state snapshots')
    s.text(150, 14, 'Deterministic lockstep (inputs only)', size=7, weight=600)
    P = [(70, 50), (230, 50), (70, 130), (230, 130)]
    for a in range(4):
        for b in range(a + 1, 4):
            s.line(P[a][0], P[a][1], P[b][0], P[b][1], C['amber'], 0.8, dash='3 2')
    for i, (x, y) in enumerate(P):
        s.box(x - 42, y - 16, 84, 32, f'Peer {i + 1}', ['full simulation'], kind='run', size=6)
    s.text(150, 168, 'turn N runs when every peer\'s input for N has arrived', size=6, fill=C['muted'])
    s.text(450, 14, 'Authoritative server (state)', size=7, weight=600)
    s.box(400, 70, 100, 40, 'Server', ['the true world'], kind='lock', size=6.2)
    for i, (x, y) in enumerate([(340, 34), (560, 34), (340, 146), (560, 146)]):
        s.box(x - 36, y - 14, 72, 28, f'Client {i + 1}', ['predicts, renders'], kind='idle', size=6)
        sx, sy = (400 if x < 450 else 500), (70 if y < 90 else 110)
        s.line(x + (14 if x < 450 else -14), y + (14 if y < 90 else -14), sx, sy, C['teal'], 0.9, arrow='t')
    s.text(450, 168, 'clients send inputs; server simulates and sends snapshots', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 9.2 prediction stepper
@fig('net-predict')
def _():
    s = Svg(600, 214, 'f92', 'Client-side prediction, server reconciliation and entity interpolation on a time line with 50 ms one-way latency', svg_id='netpred')
    s.raw('<style>#netpred [data-step]:not(.on){opacity:0}</style>')
    X = lambda t: 70 + (t - 10) * 31   # tick -> x, tick = 16.7 ms
    yc, ys = 50, 128
    s.text(20, yc + 3, 'Client', size=7, weight=600, anchor='start'); s.text(20, ys + 3, 'Server', size=7, weight=600, anchor='start')
    s.line(X(10) - 8, yc, X(25.5), yc, C['line'], 0.9); s.line(X(10) - 8, ys, X(25.5), ys, C['line'], 0.9)
    for t in range(10, 26):
        s.line(X(t), yc - 3, X(t), yc + 3, C['muted'], 0.6); s.line(X(t), ys - 3, X(t), ys + 3, C['muted'], 0.6)
        if t % 2 == 0: s.text(X(t), ys + 14, str(t), size=5.8, fill=C['muted'])
    s.text(X(25.5), ys + 14, 'tick', size=5.8, fill=C['muted'], anchor='start')
    s.g(step='1 2 3 4')
    s.circle(X(10), yc, 3.5, fill=C['teal'], stroke=C['teal'])
    s.line(X(10), yc + 4, X(13), ys - 4, C['teal'], 1.0, arrow='t')
    s.text(X(11.5) - 6, 92, 'input #10', size=6, fill=C['teal_d'], anchor='end')
    s.end()
    s.g(step='1')
    s.rect(X(10), yc - 18, X(13) - X(10), 10, fill=C['teal_bg'], stroke=C['teal'], rx=1)
    s.text((X(10) + X(13)) / 2, yc - 10.5, 'predict 10, 11, 12…', size=5.8)
    s.lines(470, 166, ['1 · The client applies its own input at once', '(prediction) instead of waiting 100 ms for the', 'server: the local player feels no lag.'], size=6.2)
    s.end()
    s.g(step='2 3 4')
    s.circle(X(13), ys, 3.5, fill=C['ink'], stroke=C['ink'])
    s.line(X(13), ys - 4, X(16), yc + 4, C['ink'], 1.0, arrow='k')
    s.text(X(14.5) + 8, 92, 'state after #10', size=6, anchor='start')
    s.end()
    s.g(step='2')
    s.lines(470, 166, ['2 · The server applies input #10 when it', 'arrives (tick 13), simulates, and sends back', '"state after input 10".'], size=6.2)
    s.end()
    s.g(step='3')
    s.rect(X(10), yc - 18, X(16) - X(10), 10, fill=C['teal_bg'], stroke=C['teal'], rx=1)
    s.text((X(10) + X(16)) / 2, yc - 10.5, 'predicted 10 … 16', size=5.8)
    s.rect(X(16), yc - 32, X(19) - X(16), 10, fill=C['amber_bg'], stroke=C['amber'], rx=1)
    s.text((X(16) + X(19)) / 2, yc - 24.5, 'reset to server, replay 11–16', size=5.6)
    s.lines(470, 166, ['3 · At tick 16 the snapshot arrives. The client', 'resets to the server state and replays the', 'inputs it sent since #10. Agree: no visible change.'], size=6.2)
    s.end()
    s.g(step='4')
    s.rect(X(19), yc + 8, X(25) - X(19), 10, fill=C['violet_bg'], stroke=C['violet'], rx=1)
    s.text((X(19) + X(25)) / 2, yc + 15.5, 'other players: drawn 100 ms in the past', size=5.6)
    s.lines(470, 166, ['4 · Other players are interpolated between two', 'buffered snapshots, so they move smoothly but', 'late; the server rewinds them to judge a hit.'], size=6.2)
    s.end()
    return s.render()


# ---------------------------------------------------------------- 9.3 rollback
@fig('rollback')
def _():
    s = Svg(600, 138, 'f93', 'Rollback: the game predicts the remote input, and when the real input arrives late and differs, it restores a saved state and re-simulates the frames in one go')
    for f in range(1, 11):
        x = 20 + (f - 1) * 56
        late = 5 <= f <= 7
        s.rect(x, 30, 52, 30, fill=C['amber_bg'] if late else C['grey_bg'], stroke=C['amber'] if late else C['line'], rx=2)
        s.text(x + 26, 42, f'frame {f}', size=6.2)
        s.text(x + 26, 54, 'remote: guess' if late else ('remote: known' if f < 5 else ''), size=5.6, fill=C['muted'])
    s.text(20, 20, 'saved state after every frame (a memcpy of the game state)', size=6.2, anchor='start', fill=C['muted'])
    x8 = 20 + 7 * 56
    s.line(x8 + 26, 80, x8 + 26, 62, C['red'], 1.0, arrow='r')
    s.text(x8 + 26, 90, 'real input for frame 5 arrives', size=6.1, fill=C['red'])
    s.path(f'M {x8 + 10} 62 C {x8 - 40} 112, {20 + 3 * 56 + 40} 112, {20 + 3 * 56 + 30} 62', C['teal'], 1.1, arrow='t')
    s.text(300, 120, 'load state 4, re-simulate 5, 6, 7 with the real input, then simulate 8, all inside frame 8\'s 16.7 ms', size=6.2, fill=C['teal_d'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
