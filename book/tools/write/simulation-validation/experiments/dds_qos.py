"""Real DDS QoS behaviour with Eclipse Cyclone DDS (pip install cyclonedds), the default RMW of several ROS 2 releases.
Run: python3 dds_qos.py   Prints the numbers quoted in Section 2.4 of simulation-validation.html."""
import re
import time
from dataclasses import dataclass
from cyclonedds.domain import DomainParticipant
from cyclonedds.topic import Topic
from cyclonedds.pub import DataWriter
from cyclonedds.sub import DataReader
from cyclonedds.core import Qos, Policy
from cyclonedds.idl import IdlStruct
from cyclonedds.util import duration


@dataclass
class Detection(IdlStruct, typename="perception::Detection"):
    seq: int
    range_m: float


REL = Policy.Reliability.Reliable(duration(milliseconds=100))
BE = Policy.Reliability.BestEffort
VOL = Policy.Durability.Volatile
TL = Policy.Durability.TransientLocal


def run(name, wq, rq, n=20, late=False, settle=0.3):
    dp = DomainParticipant(0)
    tp = Topic(dp, "objects_" + re.sub(r"\W", "_", name), Detection)
    r = None
    if not late:
        r = DataReader(dp, tp, qos=Qos(*rq))
    w = DataWriter(dp, tp, qos=Qos(*wq))
    time.sleep(settle)
    for i in range(n):
        w.write(Detection(seq=i, range_m=30.0 - i * 0.5))
    if late:
        time.sleep(0.1)
        r = DataReader(dp, tp, qos=Qos(*rq))
    time.sleep(settle)
    got = [s.seq for s in r.take(N=1000)]
    inc = r.get_requested_incompatible_qos_status()
    m = r.get_subscription_matched_status()
    print(f"{name:34s} matched={m.current_count} incompatible={inc.total_count} received={len(got):3d} "
          f"first..last={got[:1]}..{got[-1:]}")


H1, H10, HALL = Policy.History.KeepLast(1), Policy.History.KeepLast(10), Policy.History.KeepAll
print("-- reliability (request-vs-offered: reader may not ask for more than the writer offers)")
run("writer BE, reader RELIABLE", [BE, VOL, H10], [REL, VOL, H10])
run("writer RELIABLE, reader BE", [REL, VOL, H10], [BE, VOL, H10])
run("writer RELIABLE, reader RELIABLE", [REL, VOL, H10], [REL, VOL, H10])
print("-- durability: late-joining reader (20 samples written before it exists, writer keeps last 5)")
run("writer TL depth5, late reader TL", [REL, TL, Policy.History.KeepLast(5)], [REL, TL, H10], late=True)
DS5 = Policy.DurabilityService(duration(seconds=0), Policy.History.KeepLast(5), -1, -1, -1)
run("same + durability_service depth5", [REL, TL, Policy.History.KeepLast(5), DS5], [REL, TL, H10], late=True)
run("writer TL depth5, late reader VOLATILE", [REL, TL, Policy.History.KeepLast(5)], [REL, VOL, H10], late=True)
run("writer VOLATILE, late reader TL", [REL, VOL, H10], [REL, TL, H10], late=True)
print("-- history depth: 100 samples written, reader takes once afterwards")
run("reader KEEP_LAST(1)", [REL, VOL, HALL], [REL, VOL, H1], n=100)
run("reader KEEP_LAST(10)", [REL, VOL, HALL], [REL, VOL, H10], n=100)
run("reader KEEP_ALL", [REL, VOL, HALL], [REL, VOL, HALL], n=100)
