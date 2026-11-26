"""Microscopic traffic with SUMO (pip install eclipse-sumo traci): a 2 km two-lane road, 1800 veh/h, driven step by
step through TraCI like a co-simulation would. Compares car-following models and checks seed determinism.
Run: python3 sumo_traffic.py"""
import subprocess, time, hashlib, statistics as st
from pathlib import Path
import traci, sumolib

D = Path(__file__).resolve().parent / "out" / "sumo"
D.mkdir(parents=True, exist_ok=True)
net = D / "road.net.xml"
subprocess.run([sumolib.checkBinary("netgenerate"), "--grid", "--grid.x-number", "2", "--grid.y-number", "1",
                "--grid.x-length", "2000", "--default.lanenumber", "2", "--default.speed", "13.89",
                "--no-turnarounds", "true", "-o", str(net)], check=True, capture_output=True)

def routes(model):
    p = D / f"{model}.rou.xml"
    p.write_text(f"""<routes>
  <vType id="car" carFollowModel="{model}" accel="2.6" decel="4.5" sigma="0.5" tau="1.0" length="4.6" minGap="2.5" maxSpeed="16"/>
  <flow id="f" type="car" from="A0B0" to="A0B0" begin="0" end="600" vehsPerHour="1800" departLane="best" departSpeed="max"/>
</routes>""")
    return p

def run(model, seed, step=0.05):
    traci.start([sumolib.checkBinary("sumo"), "-n", str(net), "-r", str(routes(model)), "--step-length", str(step),
                 "--seed", str(seed), "--no-step-log", "true", "--no-warnings", "true"])
    speeds, headways, h = [], [], hashlib.sha256()
    t0 = time.perf_counter(); n = 0
    while traci.simulation.getTime() < 600:
        traci.simulationStep(); n += 1
        for vid in traci.vehicle.getIDList():
            v = traci.vehicle.getSpeed(vid); speeds.append(v)
            lead = traci.vehicle.getLeader(vid, 100)
            if lead and v > 1: headways.append(lead[1] / v)
            if n % 100 == 0: h.update(f"{vid}{traci.vehicle.getPosition(vid)}".encode())
    wall = time.perf_counter() - t0
    arrived = traci.simulation.getArrivedNumber()
    traci.close()
    return dict(model=model, seed=seed, steps=n, wall=wall, rtf=600 / wall, mean_v=st.mean(speeds) * 3.6,
                p5_headway=sorted(headways)[len(headways) // 20], hash=h.hexdigest()[:12])

import sys
RUNS = [("Krauss", 1), ("Krauss", 1)] if sys.argv[1:] == ["det"] else [("Krauss", 1), ("Krauss", 1), ("Krauss", 2), ("IDM", 1)]
for model, seed in RUNS:
    r = run(model, seed)
    print(f"{r['model']:6s} seed={r['seed']}  steps={r['steps']}  mean speed {r['mean_v']:.1f} km/h  "
          f"5th-pct time headway {r['p5_headway']:.2f} s  {r['rtf']:.0f}x real time  state hash {r['hash']}")
