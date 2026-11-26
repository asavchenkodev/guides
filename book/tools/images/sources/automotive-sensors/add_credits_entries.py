import json,sys
import os
p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../../img/CREDITS.json')
d=json.load(open(p))
ids={e['id'] for e in d['images']}
new=[{
 "id":"ouster-sdk-os0-frame","files":["automotive-sensors/lidar-frame-strips.jpg","automotive-sensors/lidar-frame-bev.jpg"],
 "route":"reproduce","title":"One frame of an Ouster OS0-128 lidar at a street intersection (SDK test recording OS-0-128-U1_v2.3.0_1024x10)",
 "author":"Ouster, Inc.","source_name":"Ouster SDK repository (tests/pcaps)","source_url":"https://github.com/ouster-lidar/ouster-sdk",
 "license":"BSD-3-Clause","copyright":"Copyright (c) 2018-2026, Ouster, Inc.",
 "license_files":["tools/images/sources/automotive-sensors/LICENSE-ouster-sdk.txt"],
 "original":"tools/images/sources/automotive-sensors/OS-0-128-U1_v2.3.0_1024x10.pcap",
 "original_url":"https://raw.githubusercontent.com/ouster-lidar/ouster-sdk/master/tests/pcaps/OS-0-128-U1_v2.3.0_1024x10.pcap",
 "sha256_original":"70b45e50cc07a14cae450538c03e4ff86a7aeed7d2be44e0fc1f5cb44e0c90a1",
 "modifications":"Raw UDP packets decoded with our numpy code (tools/write/automotive-sensors/experiments/ouster_frame.py, with the sensor metadata OS-0-128-U1_v2.3.0_1024x10.json); range, reflectivity and ambient images of the front half of the sweep, and a bird's-eye rendering of the point cloud.",
 "retrieved":"2026-11-14","used_in":[{"chapter":"automotive-sensors","figures":["f-4-3","f-4-4"]}],"credit_mark":"Ouster"},
 {"id":"boreas-sensor-car","files":["automotive-sensors/boreas-sensor-car.jpg"],"route":"as-is",
 "title":"The Boreas data-collection car (Boreas Road Trip configuration) with labelled sensors",
 "author":"Boreas dataset team, Autonomous Space Robotics Lab (ASRL), University of Toronto","source_name":"pyboreas repository (figs/pyboreas_all.png)",
 "source_url":"https://github.com/utiasASRL/pyboreas","license":"BSD-3-Clause","copyright":"Copyright (c) 2021, ASRL - Autonomous Space Robotics Lab",
 "license_files":["tools/images/sources/automotive-sensors/LICENSE-pyboreas.txt"],
 "original":"tools/images/sources/automotive-sensors/pyboreas_all.png",
 "original_url":"https://raw.githubusercontent.com/utiasASRL/pyboreas/master/figs/pyboreas_all.png",
 "sha256_original":"818b5325339d19d5b87f49662559aff760963f68523fcd3040c947147f084728",
 "modifications":"Right-hand car cropped (x 1296-2400, y 312-1188), transparent background flattened to black, JPEG.",
 "retrieved":"2026-11-14","used_in":[{"chapter":"automotive-sensors","figures":["f-10-1"]}],"credit_mark":"Boreas"}]
added=[e['id'] for e in new if e['id'] not in ids]
d['images'] += [e for e in new if e['id'] not in ids]
if added:
    with open(p,'w') as f: json.dump(d,f,indent=1,ensure_ascii=False); f.write('\n')
print('added',added,'total',len(d['images']))
