from pathlib import Path
from svglib import Svg, Timeline, C, KIND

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


@fig('pipeline')
def _():
    s = Svg(600, 250, 'f11', 'The virtual validation loop for one scenario: scenario files feed the scenario engine, the simulator '
            'world drives sensor models, the software under test reads them and commands the vehicle model, and an evaluator '
            'turns the run into a verdict for CI')
    s.box(10, 20, 108, 62, 'Scenario files', ['OpenSCENARIO .xosc', 'OpenDRIVE .xodr', 'parameters, seed'], kind='idle', size=6.2)
    s.box(140, 20, 120, 62, 'Scenario engine', ['places actors', 'fires triggers', '"child walks when car', 'is 23 m away"'], kind='work', size=6.2)
    s.box(282, 20, 150, 62, 'Simulator world', ['road, van, child, ego', 'physics + traffic agents', 'time master: step 5 ms'], kind='work', size=6.2)
    s.box(454, 20, 136, 62, 'Sensor models', ['camera: render + lens + noise', 'radar / lidar models', 'occlusion by the van'], kind='work', size=6.2)
    s.box(454, 120, 136, 70, 'Software under test', ['perception: detect child', 'tracker: confirm, velocity', 'AEB: TTC < 1.4 s -> brake'], kind='run', size=6.2)
    s.box(282, 120, 150, 70, 'Vehicle model', ['brake actuator: 150 ms', 'dead time, jerk ramp', 'longitudinal dynamics'], kind='work', size=6.2)
    s.box(140, 120, 120, 70, 'Evaluator', ['collision? impact speed', 'min gap, TTC, decel.', 'pass criteria'], kind='ok', size=6.2)
    s.box(10, 120, 108, 70, 'CI verdict', ['JUnit report', 'KPI dashboard', 'traceable to', 'requirement'], kind='idle', size=6.2)
    s.line(118, 51, 140, 51, C['teal'], 1.2, arrow='t')
    s.line(260, 51, 282, 51, C['teal'], 1.2, arrow='t')
    s.line(432, 51, 454, 51, C['teal'], 1.2, arrow='t')
    s.line(522, 82, 522, 120, C['teal'], 1.2, arrow='t')
    s.line(454, 155, 432, 155, C['teal'], 1.2, arrow='t')
    s.path('M 357 120 L 357 82', C['teal'], 1.2, arrow='t')
    s.line(282, 170, 260, 170, C['muted'], 1.0, arrow='a', dash='3 2')
    s.line(140, 155, 118, 155, C['muted'], 1.0, arrow='a')
    s.text(456, 105, 'images, detections', size=5.8, fill=C['muted'], anchor='start')
    s.text(443, 148, 'brake', size=5.8, fill=C['muted'])
    s.text(362, 104, 'ego motion', size=5.8, fill=C['muted'], anchor='start')
    s.text(271, 182, 'logs', size=5.8, fill=C['muted'])
    s.rect(276, 10, 320, 190, fill='none', stroke=C['teal'], sw=0.8, rx=6, extra='stroke-dasharray="5 3"')
    s.text(436, 214, 'closed loop: what the car does changes what the sensors see next', size=6.2, fill=C['teal_d'])
    s.text(300, 238, 'Everything left of the dashed frame is test infrastructure; inside it, one simulated step repeats every few milliseconds.', size=6, fill=C['muted'])
    return s.render()


@fig('rosgraph')
def _():
    s = Svg(600, 262, 'f21', 'ROS 2 graph of the software-in-the-loop setup: nodes as boxes, topics as rounded amber labels, '
            'plus one service and one action')
    def node(x, y, t, sub, kind='run', w=110):
        s.box(x, y, w, 34, t, [sub], kind=kind, size=5.9, tsize=6.8)
    def topic(x, y, w, t):
        s.rect(x, y, w, 16, fill=C['amber_bg'], stroke=C['amber'], sw=0.8, rx=8)
        s.text(x + w / 2, y + 10.8, t, size=5.9, mono=True)
    node(10, 60, '/sim_bridge', 'simulator <-> ROS 2', 'work')
    node(250, 14, '/detector', 'image -> objects')
    node(250, 94, '/tracker', 'confirm + velocity')
    node(250, 174, '/aeb', 'decide, brake request')
    node(480, 94, '/evaluator', 'metrics, verdict', 'ok')
    node(480, 174, '/rosbag2_recorder', 'every topic -> MCAP', 'idle')
    node(10, 174, '/scenario_runner', 'action server', 'work')
    s.box(10, 228, 110, 28, 'CI test job', ['action client'], kind='idle', size=5.9, tsize=6.6)
    topic(130, 26, 110, '/camera/front/image')
    topic(370, 40, 100, '/perception/objects')
    topic(370, 120, 100, '/tracks')
    topic(130, 194, 110, '/vehicle/brake_cmd')
    topic(480, 50, 110, '/ground_truth/objects')
    A = dict(color=C['amber'], sw=1.0, arrow='m')
    s.line(120, 70, 130, 38, **A); s.line(240, 34, 250, 31, **A)
    s.line(360, 36, 370, 46, **A); s.line(410, 56, 345, 94, **A)
    s.line(360, 112, 370, 125, **A); s.line(470, 126, 480, 118, **A); s.line(400, 136, 345, 174, **A)
    s.line(250, 196, 240, 200, **A); s.line(150, 194, 85, 94, **A)
    s.path('M 65 60 L 65 6 L 535 6 L 535 50', **A); s.line(535, 66, 535, 94, **A)
    s.line(65, 228, 65, 208, C['violet'], 1.1, arrow='a')
    s.text(72, 222, 'action run_scenario: goal, feedback, result', size=5.7, anchor='start', fill=C['violet'])
    s.line(40, 174, 40, 94, C['navy_bg'], 1.4, arrow=None)
    s.line(40, 174, 40, 96, C['ink'], 0.9, arrow='a')
    s.text(44, 140, 'service', size=5.7, anchor='start', fill=C['muted'])
    s.text(44, 148, '/load_scenario', size=5.7, anchor='start', fill=C['muted'], mono=True)
    s.text(124, 110, '/sim_bridge also publishes /clock', size=5.7, anchor='start', fill=C['muted'])
    s.text(124, 118, 'and /tf; every node reads /clock', size=5.7, anchor='start', fill=C['muted'])
    s.text(124, 126, '(use_sim_time = true)', size=5.7, anchor='start', fill=C['muted'])
    return s.render()


@fig('stack')
def _():
    s = Svg(600, 215, 'f22', 'ROS 2 software layers from the application node down to DDS or Zenoh and the transport')
    rows = [('Your node (C++ / Python)', 'callbacks: on_image(), on_timer(); publishers, subscriptions, services, actions', 'run'),
            ('rclcpp / rclpy', 'language client libraries: executors, node API, type adaptation', 'work'),
            ('rcl (C)', 'shared logic: names, parameters, time (ROS time vs sim time), graph queries', 'work'),
            ('rmw interface', 'thin C API every middleware must implement: create_publisher, take, wait ...', 'wait'),
            ('rmw_fastrtps  |  rmw_cyclonedds  |  rmw_connextdds  |  rmw_zenoh', 'one is chosen per process with RMW_IMPLEMENTATION', 'idle'),
            ('DDS / RTPS  (or Zenoh)', 'discovery (SPDP, SEDP), QoS, serialisation (CDR), reliability protocol', 'idle'),
            ('UDP multicast / unicast, shared memory', 'loopback or Ethernet; shared memory for large messages on one host', 'idle')]
    for i, (t, sub, k) in enumerate(rows):
        y = 10 + i * 28
        s.box(20, y, 210, 24, t, [], kind=k, size=6.2, tsize=6.6)
        s.text(240, y + 15, sub, size=6, anchor='start', fill=C['muted'])
    s.line(14, 10, 14, 94, C['teal'], 1.2)
    s.text(10, 52, 'ROS 2', size=6, anchor='end', fill=C['teal_d'])
    s.line(14, 122, 14, 206, C['muted'], 1.2)
    s.text(10, 166, 'middleware', size=6, anchor='end', fill=C['muted'])
    return s.render().replace('viewBox="0 0 600 215"', 'viewBox="-40 0 640 215"')


@fig('simarch')
def _():
    s = Svg(600, 230, 'f31', 'Inside a driving simulator: a time master steps the scenario engine, world, physics, traffic and sensor '
            'rendering, and bridges connect the software under test')
    s.box(10, 10, 580, 26, 'Time master: advance sim time by one step (e.g. 50 ms), wait for every participant, repeat', [], kind='lock', size=6.4)
    s.box(10, 50, 130, 76, 'Scenario engine', ['reads OpenSCENARIO', 'triggers, actions', 'stop conditions'], kind='work', size=6.1)
    s.box(155, 50, 140, 76, 'World state', ['actors, poses, lights', 'map (OpenDRIVE + 3D)', 'weather, time of day'], kind='work', size=6.1)
    s.box(310, 50, 130, 76, 'Physics + agents', ['vehicle dynamics', 'collision detection', 'traffic / pedestrian AI'], kind='work', size=6.1)
    s.box(455, 50, 135, 76, 'Sensor simulation', ['GPU rendering (camera)', 'ray casting (lidar)', 'radar model'], kind='work', size=6.1)
    s.box(10, 150, 180, 56, 'Bridges / interfaces', ['ROS 2, ASAM OSI, FMI, TCP API', 'carry sensor data out, controls in'], kind='idle', size=6.1)
    s.box(210, 150, 170, 56, 'Software under test', ['containers, ECU, or model', 'gets only what a car would get'], kind='run', size=6.1)
    s.box(400, 150, 190, 56, 'Recorder + ground truth', ['every actor, every step', 'labels, logs for the evaluator'], kind='ok', size=6.1)
    for x in (140, 295, 440):
        s.line(x, 88, x + 15, 88, C['teal'], 1.1, arrow='t')
    s.line(522, 126, 522, 150, C['muted'], 1.0, arrow='a')
    s.line(100, 126, 100, 150, C['muted'], 1.0, arrow='a', start_arrow=True)
    s.line(190, 178, 210, 178, C['teal'], 1.1, arrow='t', start_arrow=True)
    s.text(300, 222, 'CARLA, Gazebo, Isaac Sim and the commercial tools differ in fidelity and interfaces, not in this basic structure.', size=6, fill=C['muted'])
    return s.render()


@fig('levels')
def _():
    s = Svg(600, 215, 'f41', 'Functional, logical and concrete scenarios: from a sentence to parameter ranges to one point that a simulator can run')
    s.box(10, 20, 170, 120, 'Functional', ['"A child steps out from', 'behind a parked car into', 'the path of the ego', 'vehicle in an urban street."', '', 'words; for people'], kind='idle', size=6.2)
    s.box(215, 20, 170, 120, 'Logical', ['ego speed 10 to 60 km/h', 'child speed 3 to 10 km/h', 'van length 4 to 6 m', 'impact point 25 to 75 %', 'day / night, dry / wet', 'ranges + distributions'], kind='work', size=6.2)
    s.box(420, 20, 170, 120, 'Concrete', ['ego 40 km/h', 'child 5 km/h', 'van 5.2 m', 'impact point 50 %', 'day, dry, seed 1', 'one runnable test'], kind='run', size=6.2)
    s.line(180, 80, 215, 80, C['teal'], 1.2, arrow='t'); s.line(385, 80, 420, 80, C['teal'], 1.2, arrow='t')
    s.text(197, 72, 'formalise', size=5.8, fill=C['muted']); s.text(402, 72, 'sample', size=5.8, fill=C['muted'])
    x0, y0 = 240, 152
    for i in range(11):
        for j in range(5):
            s.circle(x0 + i * 12, y0 + j * 10, 1.6, fill=C['teal'], stroke='none')
    s.circle(x0 + 6 * 12, y0 + 2 * 10, 3.6, fill='none', stroke=C['red'], sw=1.1)
    s.text(x0 + 140, y0 + 18, '11 x 5 grid = 55 concrete', size=6, anchor='start', fill=C['muted'])
    s.text(x0 + 140, y0 + 27, 'scenarios from sweep.xosc', size=6, anchor='start', fill=C['muted'])
    s.text(x0 - 6, y0 + 22, 'child', size=5.8, anchor='end', fill=C['muted']); s.text(x0 + 60, y0 + 52, 'ego speed', size=5.8, fill=C['muted'])
    return s.render()


@fig('odr')
def _():
    s = Svg(600, 200, 'f42', 'OpenDRIVE road of the running example in road coordinates: reference line, s along it, t across it, lanes numbered from the centre')
    X = lambda sv: 40 + sv * 5.4
    Y = lambda t: 92 - t * 11
    s.rect(X(0), Y(3.5), 540, 11 * 10.5, fill=C['grey_bg'], stroke='none', rx=0)
    for t, dash, col in [(3.5, None, C['line']), (0, None, C['ink']), (-3.5, '6 5', C['line']), (-7.0, None, C['line'])]:
        s.line(X(0), Y(t), X(100), Y(t), col, 1.2 if t == 0 else 0.9, dash=dash)
    s.text(X(1), Y(1.75) + 2, 'lane 1', size=6, anchor='start'); s.text(X(1), Y(-1.75) + 6, 'lane -1', size=6, anchor='start')
    s.text(X(1), Y(-5.25) + 2, 'lane -2 (parking)', size=6, anchor='start'); s.text(X(40), Y(0) - 3, 'reference line (t = 0)', size=6, anchor='start', fill=C['muted'])
    s.rect(X(77.4), Y(-4.25), 5.2 * 5.4, 2.0 * 11, fill='#c9d1dc', stroke=C['muted'], sw=0.8, rx=2)
    s.text(X(80), Y(-5.25) + 2, 'van', size=5.8)
    s.circle(X(83.2), Y(-5.25 + 0.6), 2.6, fill=C['amber'], stroke='none')
    s.line(X(83.2), Y(-4.65) - 3, X(83.2), Y(1.75), C['amber'], 0.9, arrow='a', dash='2 2')
    s.rect(X(20) - 24.8, Y(-0.8), 24.8, 20.9, fill='none', stroke=C['teal'], sw=1.1, rx=2)
    s.text(X(20) + 4, Y(-1.75) + 2, 'ego, s = 20', size=5.8, anchor='start', fill=C['teal_d'])
    s.line(X(0), 176, X(100), 176, C['muted'], 0.9, arrow='a')
    for sv in range(0, 101, 20):
        s.text(X(sv), 186, f's = {sv}', size=5.8, fill=C['muted'])
    s.line(20, Y(-7), 20, Y(3.5), C['muted'], 0.9, arrow='a')
    s.text(16, Y(3.5) + 4, 't', size=6.4, anchor='end', fill=C['muted'])
    s.text(X(83.2) + 5, Y(-4.65) + 13, 'child: lane -2, s = 83.2, offset 0.6', size=5.8, anchor='start', fill=C['amber_d'])
    s.text(300, 197, 'Geometry of the reference line: line, arc, spiral (clothoid) or cubic polynomial segments; lanes are widths stacked on it.', size=5.8, fill=C['muted'])
    return s.render()


@fig('storyboard')
def _():
    s = Svg(600, 250, 'f43', 'OpenSCENARIO storyboard of the running example as a tree: Init, one Story with Act, ManeuverGroup, Maneuver, '
            'Event with a start trigger and two actions, and the stop trigger')
    s.box(250, 8, 100, 24, 'Storyboard', [], kind='lock', size=6.4)
    s.box(20, 52, 160, 64, 'Init', ['Ego: teleport s=20, 40 km/h', 'ParkedVan: teleport s=80', 'Child: teleport s=83.2'], kind='idle', size=6)
    s.box(250, 52, 100, 24, 'Story', [], kind='work', size=6.4)
    s.box(420, 52, 160, 64, 'StopTrigger (OR)', ['sim time > 15 s', 'collision Ego - Child'], kind='bad', size=6)
    s.box(250, 92, 100, 24, 'Act', [], kind='work', size=6.4)
    s.box(220, 132, 160, 24, 'ManeuverGroup: actor Child', [], kind='work', size=6.2)
    s.box(250, 172, 100, 24, 'Maneuver', [], kind='work', size=6.4)
    s.box(200, 212, 200, 30, 'Event child_starts_walking', ['priority override, runs once'], kind='run', size=5.9)
    s.box(20, 192, 165, 50, 'StartTrigger', ['RelativeDistance Ego-Child', '< ${$EgoSpeed * $LateralGap', '/ $PedSpeed}  (23.2 m)'], kind='wait', size=5.8)
    s.box(415, 192, 165, 50, 'Actions', ['SpeedAction: $PedSpeed', 'FollowTrajectoryAction:', 'across the road'], kind='ok', size=5.8)
    for (x1, y1, x2, y2) in [(300, 32, 100, 52), (300, 32, 300, 52), (300, 32, 500, 52), (300, 76, 300, 92), (300, 116, 300, 132),
                             (300, 156, 300, 172), (300, 196, 300, 212)]:
        s.line(x1, y1, x2, y2, C['muted'], 0.9)
    s.line(200, 227, 185, 220, C['amber'], 1.0, arrow='m'); s.line(400, 227, 415, 220, C['teal'], 1.0, arrow='t')
    return s.render()


@fig('fidelity')
def _():
    s = Svg(600, 235, 'f51', 'Three fidelity levels of sensor models and where each injects into the software under test')
    s.box(10, 10, 180, 22, 'Ground truth (simulator)', [], kind='lock', size=6.4)
    s.box(410, 50, 180, 70, 'Ideal sensor', ['exact objects in field of view', 'no noise, no misses', 'tests logic downstream'], kind='idle', size=6)
    s.box(210, 50, 180, 70, 'Phenomenological', ['object list + statistics:', 'detection probability, noise,', 'latency, occlusion, ghosts'], kind='work', size=6)
    s.box(10, 50, 180, 70, 'Physical', ['raw data: images, point', 'clouds, radar spectra', 'rendering / ray tracing'], kind='run', size=6)
    s.line(100, 32, 100, 50, C['muted'], 1, arrow='a'); s.path('M 140 32 C 220 36 290 40 300 50', C['muted'], 1, arrow='a'); s.path('M 180 26 C 400 30 490 40 500 50', C['muted'], 1, arrow='a')
    s.box(10, 160, 580, 30, None, [], kind='idle')
    stages = ['raw data / serializer', 'ISP + perception net', 'object list', 'tracking + fusion', 'function (AEB)']
    for i, t in enumerate(stages):
        x = 20 + i * 116
        s.box(x, 165, 100, 20, t, [], kind='run' if i < 2 else 'work', size=6, tsize=6)
        if i < 4:
            s.line(x + 100, 175, x + 116, 175, C['teal'], 1, arrow='t')
    s.text(590, 200, 'software under test, sensor input to function', size=5.8, anchor='end', fill=C['muted'])
    s.line(80, 120, 70, 165, C['muted'], 0.9, arrow='a', dash='3 2')
    s.line(290, 120, 286, 165, C['muted'], 0.9, arrow='a', dash='3 2')
    s.line(470, 120, 402, 165, C['muted'], 0.9, arrow='a', dash='3 2')
    s.text(84, 140, 'Physical -> raw input', size=5.7, anchor='start', fill=C['muted'])
    s.text(294, 140, 'object list', size=5.7, anchor='start', fill=C['muted'])
    s.text(444, 140, 'objects to tracking', size=5.7, anchor='start', fill=C['muted'])
    s.text(300, 208, 'Lower fidelity: fast, cheap, explainable, but cannot find perception bugs. Higher fidelity: tests the perception', size=6, fill=C['muted'])
    s.text(300, 218, 'network itself, but only if the rendered data is close enough to real sensor data (the sim-to-real gap, Chapter 7).', size=6, fill=C['muted'])
    return s.render()


@fig('radar')
def _():
    s = Svg(600, 200, 'f52', 'Side view: the van blocks the camera sight line, but a radar wave can reach the child through the gap under the van '
            'floor by bouncing off the road, and multipath can also create a ghost target')
    s.line(10, 160, 590, 160, C['ink'], 1.2)
    s.rect(50, 126, 80, 32, fill='none', stroke=C['teal'], sw=1.1, rx=4); s.text(80, 147, 'ego', size=6)
    s.circle(131, 146, 2.6, fill=C['red'], stroke='none'); s.text(140, 141, 'radar', size=5.6, anchor='start', fill=C['red'])
    s.circle(118, 130, 2.6, fill=C['teal'], stroke='none'); s.text(118, 121, 'camera', size=5.6, fill=C['teal_d'])
    s.rect(330, 82, 120, 62, fill='#c9d1dc', stroke=C['muted'], sw=0.9, rx=4); s.text(390, 116, 'parked van', size=6)
    s.circle(345, 157, 7, fill=C['ink'], stroke='none'); s.circle(435, 157, 7, fill=C['ink'], stroke='none')
    s.text(390, 154, 'floor gap 0.2-0.3 m', size=5.6, fill=C['muted'])
    s.rect(470, 112, 10, 34, fill=C['amber'], stroke='none', rx=2); s.circle(475, 106, 6, fill=C['amber'], stroke='none')
    s.rect(470, 146, 10, 14, fill=C['amber'], stroke='none', rx=1); s.text(475, 96, 'child (hidden)', size=5.8, fill=C['amber_d'])
    s.line(118, 130, 330, 110, C['teal'], 1.0, dash='4 2'); s.text(232, 131, 'camera sight line: blocked', size=5.8, fill=C['teal_d'])
    s.path('M 131 146 L 300 159 L 470 150', C['red'], 1.0, arrow='r')
    s.text(260, 172, 'road bounce under the van floor: weak, but a real return', size=5.8, fill=C['red'])
    s.path('M 131 144 L 250 70 L 470 128', C['red'], 0.9, dash='2 2', arrow='r')
    s.text(250, 62, 'multipath via another surface: may report a ghost at the wrong range/angle', size=5.8, fill=C['red'])
    s.text(300, 192, 'A camera model that renders occlusion is easy; a radar model that gets these paths right needs ray tracing and material data.', size=6, fill=C['muted'])
    return s.render()


@fig('cosim')
def _():
    s = Svg(600, 196, 'f61', 'Co-simulation in lockstep: each participant advances in its own step size, but all meet at the 50 ms '
            'synchronisation points of the master')
    lanes = ['Master (50 ms)', 'CARLA world 50 ms', 'SUMO traffic 50 ms', 'Vehicle dyn. 1 ms', 'Camera 33 ms']
    tl = Timeline(s, lanes, x0=110, y0=18, lane_h=20, gap=8, t0=0, t1=150, x1=580, label_w=95)
    for k in range(3):
        tl.seg(0, k * 50, k * 50 + 50, f'step {k + 1}', kind='lock', size=6)
        tl.seg(1, k * 50, k * 50 + 50, 'render+physics', kind='work', size=5.8)
        tl.seg(2, k * 50, k * 50 + 50, 'car-following', kind='wait', size=5.8)
    for k in range(150):
        if k % 10 == 0:
            tl.seg(3, k, k + 10, '', kind='run')
    for k, t in enumerate([0, 33.3, 66.7, 100, 133.3]):
        tl.mark(4, t, '', color=C['teal'], above=True, size=5.6)
    for t in (50, 100, 150):
        s.line(tl.x(t), 14, tl.x(t), tl.bottom() + 2, C['red'], 0.9, dash='3 2')
    tl.axis([0, 50, 100, 150], 'ms')
    s.text(110, 180, 'camera frames at 0, 33.3, 66.7, 100, 133.3 ms', size=5.8, anchor='start', fill=C['teal_d'])
    s.text(345, 191, 'Sensor frames fall between sync points: the simulator must render the frame at its true time, or log the offset.', size=6, fill=C['muted'])
    return s.render()


@fig('dr')
def _():
    s = Svg(600, 190, 'f71', 'Detector accuracy on simulated and on real test data for five training sets (toy experiment)')
    rows = [('sim, clean camera (6000)', 91.6, 64.8), ('sim, randomized (6000)', 88.1, 75.1), ('real only (300)', 75.2, 71.2),
            ('randomized + real (6300)', 87.9, 75.0), ('real, large (6000): ceiling', 87.5, 75.1)]
    X = lambda a: 200 + (a - 50) / 50 * 370
    for i, (lab, a_sim, a_real) in enumerate(rows):
        y = 18 + i * 30
        s.text(192, y + 12, lab, size=6.2, anchor='end')
        s.rect(200, y, X(a_sim) - 200, 9, fill=C['grey_bg'], stroke=C['line'], sw=0.6, rx=1)
        s.rect(200, y + 10, X(a_real) - 200, 9, fill=C['teal'], stroke='none', rx=1)
        s.text(X(a_sim) + 4, y + 7.5, f'{a_sim:.1f} % sim', size=5.8, anchor='start', fill=C['muted'])
        s.text(X(a_real) + 4, y + 17.5, f'{a_real:.1f} % real', size=5.8, anchor='start', fill=C['teal_d'])
    for a in (50, 60, 70, 80, 90, 100):
        s.line(X(a), 168, X(a), 172, C['muted'], 0.8)
        s.text(X(a), 181, f'{a} %', size=5.8, fill=C['muted'])
    s.line(200, 168, 570, 168, C['muted'], 0.8)
    s.text(110, 181, '50 % = guessing', size=5.8, fill=C['muted'])
    return s.render()


@fig('xil')
def _():
    s = Svg(600, 230, 'f81', 'What is real and what is simulated at each X-in-the-loop level')
    cols = ['MIL', 'SIL', 'PIL', 'HIL', 'VIL']
    rows = ['Algorithm / model', 'Production code', 'Target processor', 'ECU hardware + I/O', 'Real sensors', 'Real vehicle', 'Environment, traffic']
    real = [[1, 1, 1, 1, 1], [0, 1, 1, 1, 1], [0, 0, 1, 1, 1], [0, 0, 0, 1, 1], [0, 0, 0, 0, 2], [0, 0, 0, 0, 1], [0, 0, 0, 0, 2]]
    for j, c in enumerate(cols):
        s.text(205 + j * 78 + 34, 18, c, size=7, weight=600)
    for i, r in enumerate(rows):
        y = 26 + i * 24
        s.text(195, y + 14, r, size=6.4, anchor='end')
        for j in range(5):
            v = real[i][j]
            kind = 'run' if v == 1 else ('wait' if v == 2 else 'idle')
            lab = 'real' if v == 1 else ('mixed' if v == 2 else 'simulated')
            s.box(205 + j * 78, y, 68, 20, lab, [], kind=kind, size=6, tsize=6)
    s.text(300, 210, 'Cost and realism grow to the right; the number of test runs per day shrinks by orders of magnitude.', size=6.2, fill=C['muted'])
    s.text(300, 222, 'VIL: real car and sensors on a test track, with virtual targets injected into perception or fused objects.', size=6, fill=C['muted'])
    return s.render()


@fig('sil')
def _():
    s = Svg(600, 230, 'f82', 'Software-in-the-loop setup on a CI runner: simulator container with GPU, bridge, the software under test built '
            'for x86 in its own containers, and an evaluator, all on simulated time')
    s.rect(10, 10, 580, 175, fill='none', stroke=C['line'], sw=0.9, rx=6)
    s.text(20, 24, 'CI runner or cloud node (x86 + GPU), started from a pinned container image per component', size=6.2, anchor='start', fill=C['muted'])
    s.box(24, 36, 150, 70, 'Simulator container', ['CARLA / Isaac / commercial', 'synchronous mode, GPU', 'scenario: .xosc + seed'], kind='work', size=6)
    s.box(200, 36, 120, 70, 'Bridge', ['sim API <-> ROS 2 / OSI', 'publishes /clock', 'waits for SUT step'], kind='lock', size=6)
    s.box(346, 36, 230, 70, 'Software under test (x86 build)', ['same source as the ECU build', 'perception, tracker, AEB as', 'nodes or one process'], kind='run', size=6)
    s.box(24, 126, 150, 50, 'Recorder', ['MCAP / rosbag2', 'ground truth + SUT topics'], kind='idle', size=6)
    s.box(200, 126, 120, 50, 'Evaluator', ['metrics, pass criteria', 'JUnit XML'], kind='ok', size=6)
    s.box(346, 126, 230, 50, 'Stubs and fakes', ['vehicle bus, diagnostics, time sync,', 'calibration file, health monitor'], kind='idle', size=6)
    s.line(174, 70, 200, 70, C['teal'], 1.1, arrow='t', start_arrow=True)
    s.line(320, 70, 346, 70, C['teal'], 1.1, arrow='t', start_arrow=True)
    s.line(260, 106, 260, 126, C['muted'], 1, arrow='a'); s.line(99, 106, 99, 126, C['muted'], 1, arrow='a')
    s.line(461, 106, 461, 126, C['muted'], 1, arrow='a', start_arrow=True)
    s.text(300, 200, 'What SIL tests: logic, integration of components, timing in simulated time, regressions. What it cannot test:', size=6.2, fill=C['muted'])
    s.text(300, 211, 'target CPU/GPU timing, the real compiler and libraries for the ECU, real sensor electronics and the ECU I/O.', size=6.2, fill=C['muted'])
    return s.render()


@fig('hil')
def _():
    s = Svg(600, 260, 'f83', 'Camera ECU hardware-in-the-loop rack: real ECU, rendered video injected over the serializer link, rest-bus and '
            'vehicle dynamics on a real-time computer, power and fault injection, automation PC')
    s.box(220, 90, 160, 80, 'Real ECU (device under test)', ['production hardware + software', 'flashed release candidate', 'believes it is in a car'], kind='run', size=6.1)
    s.box(10, 10, 170, 66, 'Render PC (GPU)', ['simulator renders each camera', 'with lens + sensor model', 'frame-locked to the sim step'], kind='work', size=6)
    s.box(10, 100, 170, 60, 'Video injection unit', ['emulates the camera module:', 'serializer, sensor registers,', 'GMSL / FPD-Link to the ECU'], kind='lock', size=6)
    s.box(420, 10, 170, 66, 'Real-time computer', ['vehicle dynamics at 1 kHz', 'rest-bus simulation:', 'CAN FD / Ethernet messages'], kind='work', size=6)
    s.box(420, 100, 170, 60, 'Bus + I/O interfaces', ['speed, yaw rate, gear on CAN', 'brake request read back', 'PTP time master'], kind='lock', size=6)
    s.box(10, 190, 170, 56, 'Programmable power', ['supply ramps, cranking dips,', 'undervoltage, wake/sleep'], kind='idle', size=6)
    s.box(220, 196, 160, 50, 'Fault injection', ['open/short lines, drop frames,', 'corrupt CRC, cut the link'], kind='bad', size=6)
    s.box(420, 190, 170, 56, 'Automation PC', ['test sequencer, scenarios,', 'logging, verdicts, reports'], kind='ok', size=6)
    s.line(95, 76, 95, 100, C['teal'], 1.1, arrow='t'); s.line(180, 130, 220, 130, C['teal'], 1.1, arrow='t')
    s.text(200, 124, 'video', size=5.6, fill=C['muted'])
    s.line(505, 76, 505, 100, C['muted'], 1, arrow='a', start_arrow=True); s.line(420, 130, 380, 130, C['muted'], 1.1, arrow='a', start_arrow=True)
    s.text(400, 124, 'bus', size=5.6, fill=C['muted'])
    s.line(180, 218, 220, 160, C['muted'], 0.9, arrow='a'); s.line(300, 196, 300, 170, C['red'], 0.9, arrow='r')
    s.line(180, 43, 420, 43, C['muted'], 0.9, dash='3 2', start_arrow=True, arrow='a'); s.text(300, 38, 'shared sim step / time sync', size=5.6, fill=C['muted'])
    s.line(505, 190, 505, 160, C['muted'], 0.9, arrow='a')
    return s.render()


@fig('loops')
def _():
    s = Svg(600, 200, 'f91', 'Open-loop replay versus closed-loop simulation: in replay the recorded world does not react to what the software decides')
    s.text(150, 14, 'Open-loop replay (re-simulation)', size=7, weight=600)
    s.box(10, 26, 110, 50, 'Recorded drive', ['MCAP / MDF4 / dat', 'sensor data + CAN'], kind='idle', size=6)
    s.box(160, 26, 120, 50, 'Software under test', ['new version'], kind='run', size=6)
    s.box(160, 100, 120, 50, 'Compare', ['vs. labels / old version', 'false activations, KPIs'], kind='ok', size=6)
    s.line(120, 51, 160, 51, C['teal'], 1.1, arrow='t'); s.line(220, 76, 220, 100, C['muted'], 1, arrow='a')
    s.text(150, 172, 'The brake command goes nowhere: the car in the', size=6, fill=C['muted'])
    s.text(150, 182, 'recording drove on, whatever the new software decided.', size=6, fill=C['muted'])
    s.line(300, 10, 300, 190, C['line'], 0.8, dash='3 3')
    s.text(450, 14, 'Closed-loop simulation', size=7, weight=600)
    s.box(320, 26, 120, 50, 'Simulator world', ['reacts every step'], kind='work', size=6)
    s.box(470, 26, 120, 50, 'Software under test', ['same version'], kind='run', size=6)
    s.box(400, 100, 120, 50, 'Vehicle model', ['brake -> slower ego', '-> new sensor view'], kind='work', size=6)
    s.line(440, 51, 470, 51, C['teal'], 1.1, arrow='t'); s.path('M 530 76 L 530 125 L 520 125', C['teal'], 1.1, arrow='t')
    s.path('M 400 125 L 380 125 L 380 76', C['teal'], 1.1, arrow='t')
    s.text(455, 172, 'Tests the consequence of decisions, but every pixel', size=6, fill=C['muted'])
    s.text(455, 182, 'and every agent behaviour is a model.', size=6, fill=C['muted'])
    return s.render()


@fig('lockstep')
def _():
    s = Svg(600, 185, 'f92', 'Free-running versus lockstep execution: in free-running mode frames arrive with jitter and can be dropped; '
            'in lockstep the simulator waits for the software, so every run sees the same sequence')
    lanes = ['Sim frames (free)', 'SUT done (free)', 'Sim frames (lock)', 'SUT done (lock)']
    tl = Timeline(s, lanes, x0=110, y0=18, lane_h=20, gap=10, t0=0, t1=200, x1=580, label_w=100)
    free_done = [(0, 22), (33, 61), (100, 118), (133, 171), (167, 188)]
    for k in range(7):
        t = k * 33.3
        if t < 200:
            tl.seg(0, t, min(200, t + 8), '', kind='work')
            tl.seg(2, t, min(200, t + 8), '', kind='work')
    for a, b in free_done:
        tl.seg(1, a + 8, b, '', kind='run')
    tl.mark(1, 66.7, '', color=C['red'], above=True, size=5.6)
    s.text(tl.x(68), tl.y(1) + 13, 'frame 2 dropped', size=5.6, anchor='start', fill=C['red'])
    for k in range(6):
        t = k * 33.3
        tl.seg(3, t + 8, min(200, t + 26), '', kind='run')
    tl.axis([0, 50, 100, 150, 200], ' ms')
    s.text(580, 163, 'sim time; in lockstep the wall clock may run slower or faster', size=5.8, anchor='end', fill=C['muted'])
    s.text(345, 178, 'Lockstep: identical inputs, identical order, identical verdict on every run.', size=6.2, fill=C['teal_d'])
    return s.render()


@fig('ci')
def _():
    s = Svg(600, 215, 'f103', 'CI pipeline for virtual testing: fast checks on every merge request, the full scenario catalogue nightly, '
            'HIL and vehicle tests for release candidates, all results traced back to requirements')
    stages = [('Merge request', ['build containers', 'unit + component', 'SIL smoke: 50', 'scenarios, 15 min'], 'run', 'minutes, every change'),
              ('Nightly', ['full catalogue:', '10k-100k concrete', 'scenarios, cloud', 'parallel, + replay'], 'work', 'hours, main branch'),
              ('Release candidate', ['HIL regression', 'rack-days', 'timing on target', 'fault injection'], 'lock', 'days, tagged build'),
              ('Release', ['proving ground', 'and vehicle fleet', 'tests, NCAP-style', 'protocols'], 'ok', 'weeks')]
    for i, (t, rows, k, sub) in enumerate(stages):
        x = 10 + i * 150
        s.box(x, 20, 130, 80, t, rows, kind=k, size=6)
        s.text(x + 65, 114, sub, size=5.8, fill=C['muted'])
        if i < 3:
            s.line(x + 130, 60, x + 150, 60, C['teal'], 1.1, arrow='t')
    s.box(10, 135, 580, 34, 'Results store', ['every run: scenario id + parameters + seed + SUT version + sim version -> verdict, KPIs, log link'], kind='idle', size=6)
    for i in range(4):
        s.line(75 + i * 150, 120, 75 + i * 150, 135, C['muted'], 0.9, arrow='a')
    s.text(300, 186, 'Dashboards per requirement and per ODD slice; failed scenarios become regression tests; the safety case cites', size=6, fill=C['muted'])
    s.text(300, 197, 'the coverage and pass rates, not individual runs.', size=6, fill=C['muted'])
    return s.render()


FIGS['cl-plot'] = dyn(600, 250, 'f101', 'Closed-loop run of the running scenario: bird\'s-eye view with the sight line at first visibility '
                      'and the ego speed over time with perception and brake events', 'cl-dyn')
FIGS['sw-plot'] = dyn(600, 222, 'f102', 'Pass/fail map of the logical scenario: ego speed versus perception latency, each cell one '
                      'closed-loop run', 'sw-dyn')
FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
