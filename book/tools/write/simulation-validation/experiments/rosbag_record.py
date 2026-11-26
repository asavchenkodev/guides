"""Record the 40 km/h closed-loop run (out/run_40kmh.json from interactive.js) as a real rosbag2 (MCAP) with rosbags,
then read it back like `ros2 bag info`. Run: python3 rosbag_record.py"""
import json, shutil
from pathlib import Path
import numpy as np
from rosbags.rosbag2 import Writer, Reader, StoragePlugin
from rosbags.typesys import Stores, get_typestore

HERE = Path(__file__).resolve().parent
ts = get_typestore(Stores.ROS2_JAZZY)
Clock = ts.types['rosgraph_msgs/msg/Clock']; Time = ts.types['builtin_interfaces/msg/Time']
Header = ts.types['std_msgs/msg/Header']; Point = ts.types['geometry_msgs/msg/Point']
PointStamped = ts.types['geometry_msgs/msg/PointStamped']; Float32 = ts.types['std_msgs/msg/Float32']
Odom = ts.types['nav_msgs/msg/Odometry']
run = json.loads((HERE / 'out/run_40kmh.json').read_text())
bag = HERE / 'out/run_40kmh_bag'
shutil.rmtree(bag, ignore_errors=True)
T0 = 1_000_000_000          # sim time starts at 1 s so that 0 never means "unset"
def stamp(t): ns = T0 + int(round(t * 1e9)); return Time(sec=ns // 10**9, nanosec=ns % 10**9), ns
with Writer(bag, version=9, storage_plugin=StoragePlugin.MCAP) as w:
    c_clock = w.add_connection('/clock', Clock.__msgtype__, typestore=ts)
    c_odom = w.add_connection('/ego/odom', Odom.__msgtype__, typestore=ts)
    c_det = w.add_connection('/perception/child', PointStamped.__msgtype__, typestore=ts)
    c_brk = w.add_connection('/aeb/brake_request', Float32.__msgtype__, typestore=ts)
    last_frame = -1
    for t, xf, v_kmh, cy in run['trace']:                      # trace rows every 20 ms
        st, ns = stamp(t)
        w.write(c_clock, ns, ts.serialize_cdr(Clock(clock=st), Clock.__msgtype__))
        od = Odom.__new__(Odom)
        od = ts.types['nav_msgs/msg/Odometry'](header=Header(stamp=st, frame_id='map'), child_frame_id='base_link',
             pose=ts.types['geometry_msgs/msg/PoseWithCovariance'](pose=ts.types['geometry_msgs/msg/Pose'](
                 position=Point(x=xf, y=0.0, z=0.0), orientation=ts.types['geometry_msgs/msg/Quaternion'](x=0.0, y=0.0, z=0.0, w=1.0)),
                 covariance=np.zeros(36)),
             twist=ts.types['geometry_msgs/msg/TwistWithCovariance'](twist=ts.types['geometry_msgs/msg/Twist'](
                 linear=ts.types['geometry_msgs/msg/Vector3'](x=v_kmh / 3.6, y=0.0, z=0.0),
                 angular=ts.types['geometry_msgs/msg/Vector3'](x=0.0, y=0.0, z=0.0)), covariance=np.zeros(36)))
        w.write(c_odom, ns, ts.serialize_cdr(od, Odom.__msgtype__))
        frame = int(t * 30)
        if run['tConf'] is not None and t >= run['tOut'] and frame != last_frame:   # track messages once published
            last_frame = frame
            w.write(c_det, ns, ts.serialize_cdr(PointStamped(header=Header(stamp=st, frame_id='map'), point=Point(x=83.2, y=cy, z=0.0)), PointStamped.__msgtype__))
        if run['tReq'] is not None and t >= run['tReq']:
            w.write(c_brk, ns, ts.serialize_cdr(Float32(data=1.0), Float32.__msgtype__))

size = sum(f.stat().st_size for f in bag.iterdir())
with Reader(bag) as r:
    print(f"bag: {bag.name}  files: {sorted(f.name for f in bag.iterdir())}  size: {size} bytes")
    print(f"duration: {(r.end_time - r.start_time) / 1e9:.3f} s  start: {r.start_time / 1e9:.3f} s (sim time)  messages: {r.message_count}")
    for c in r.connections:
        print(f"  {c.topic:22s} {c.msgtype:30s} count={c.msgcount}")
    det = [ts.deserialize_cdr(raw, c.msgtype) for c, t, raw in r.messages() if c.topic == '/perception/child'][:1]
    print("first /perception/child:", det[0].header.stamp.sec, det[0].header.stamp.nanosec, round(det[0].point.y, 3))
