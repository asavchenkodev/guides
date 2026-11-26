"""Generate the running scenario of simulation-validation.html with scenariogeneration (pip install scenariogeneration):
OpenDRIVE road, OpenSCENARIO XML 1.3 scenario (child crossing behind a parked car) and a parameter-variation file.
Run: python3 scenario_gen.py  -> out/ped_behind_parked_car.xosc, out/straight_road.xodr, out/sweep.xosc"""
from pathlib import Path
from scenariogeneration import xosc, xodr

OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)

# Road: 300 m straight, one lane each way plus a parking lane (-2) and nothing else; 3.5 m lanes.
road = xodr.create_road([xodr.Line(300)], id=0, left_lanes=1, right_lanes=2, lane_width=3.5)
odr = xodr.OpenDrive("straight_road")
odr.add_road(road)
odr.adjust_roads_and_lanes()
odr.write_xml(str(OUT / "straight_road.xodr"))

pd = xosc.ParameterDeclarations()
pd.add_parameter(xosc.Parameter("EgoSpeed", xosc.ParameterType.double, "11.11"))       # 40 km/h
pd.add_parameter(xosc.Parameter("PedSpeed", xosc.ParameterType.double, "1.39"))        # 5 km/h (child)
pd.add_parameter(xosc.Parameter("LateralGap", xosc.ParameterType.double, "2.9"))      # child to ego centre line, m

bb_car = xosc.BoundingBox(1.9, 4.6, 1.5, 1.4, 0, 0.75)
fa = xosc.Axle(0.52, 0.66, 1.6, 2.8, 0.33)
ra = xosc.Axle(0.0, 0.66, 1.6, 0.0, 0.33)
ego = xosc.Vehicle("ego_car", xosc.VehicleCategory.car, bb_car, fa, ra, 50, 4, 9.5)
parked = xosc.Vehicle("parked_van", xosc.VehicleCategory.van, xosc.BoundingBox(2.0, 5.2, 2.2, 1.6, 0, 1.1), fa, ra, 0, 0, 0)
child = xosc.Pedestrian("child", 25, xosc.PedestrianCategory.pedestrian, xosc.BoundingBox(0.35, 0.3, 1.15, 0, 0, 0.58))

ents = xosc.Entities()
ents.add_scenario_object("Ego", ego)
ents.add_scenario_object("ParkedVan", parked)
ents.add_scenario_object("Child", child)

init = xosc.Init()
step = xosc.TransitionDynamics(xosc.DynamicsShapes.step, xosc.DynamicsDimension.time, 0)
init.add_init_action("Ego", xosc.TeleportAction(xosc.LanePosition(20, 0, -1, 0)))
init.add_init_action("Ego", xosc.AbsoluteSpeedAction("$EgoSpeed", step))
init.add_init_action("ParkedVan", xosc.TeleportAction(xosc.LanePosition(80, 0, -2, 0)))
# Child stands in the parking lane just past the van's front, hidden from the ego by the van.
init.add_init_action("Child", xosc.TeleportAction(xosc.LanePosition(83.2, 0.6, -2, 0, xosc.Orientation(h=1.5708))))

# Event: start the child so that, without braking, it would meet the ego centre line (Euro NCAP-style
# timing: the encounter is critical at every speed). When the ego is that far behind the child, the child walks across the road at PedSpeed.
cross = xosc.Trajectory("cross_road", False)
cross.add_shape(xosc.Polyline([], [xosc.LanePosition(83.2, 0.6, -2, 0), xosc.LanePosition(83.2, 0, 1, 0)]))
walk = xosc.Event("child_starts_walking", xosc.Priority.override)
walk.add_action("walk_speed", xosc.AbsoluteSpeedAction("$PedSpeed", step))
walk.add_action("walk_path", xosc.FollowTrajectoryAction(cross, xosc.FollowingMode.position))
walk.add_trigger(xosc.EntityTrigger("ego_close", 0, xosc.ConditionEdge.rising,
                                    xosc.RelativeDistanceCondition("${$EgoSpeed * $LateralGap / $PedSpeed}", xosc.Rule.lessThan,
                                                                   xosc.RelativeDistanceType.longitudinal, "Child"),
                                    "Ego"))
man = xosc.Maneuver("child_crossing")
man.add_event(walk)
mg = xosc.ManeuverGroup("child_group")
mg.add_actor("Child")
mg.add_maneuver(man)
act = xosc.Act("crossing_act", xosc.ValueTrigger("start", 0, xosc.ConditionEdge.none,
                                                  xosc.SimulationTimeCondition(0, xosc.Rule.greaterThan)))
act.add_maneuver_group(mg)
story = xosc.Story("ped_behind_parked_car")
story.add_act(act)

stop = xosc.ConditionGroup()
stop.add_condition(xosc.ValueTrigger("timeout", 0, xosc.ConditionEdge.none,
                                     xosc.SimulationTimeCondition(15, xosc.Rule.greaterThan), "stop"))
stop2 = xosc.ConditionGroup()
stop2.add_condition(xosc.EntityTrigger("collision", 0, xosc.ConditionEdge.rising, xosc.CollisionCondition("Child"), "Ego", triggeringpoint="stop"))
stoptrig = xosc.Trigger("stop")
stoptrig.add_conditiongroup(stop)
stoptrig.add_conditiongroup(stop2)
sb = xosc.StoryBoard(init, stoptrig)
sb.add_story(story)

sce = xosc.Scenario("Pedestrian crossing behind a parked car", "guides book", pd, ents, sb,
                    xosc.RoadNetwork(roadfile="straight_road.xodr"), xosc.Catalog())
sce.write_xml(str(OUT / "ped_behind_parked_car.xosc"))

# Logical scenario -> concrete scenarios: deterministic sweep over two parameters.
det = xosc.Deterministic()
det.add_single_distribution("EgoSpeed", xosc.DistributionRange(1.39, xosc.Range(2.78, 16.7)))    # 10..60 km/h, 5 km/h steps; 16.67 would drop 60 km/h (2.78+10*1.39=16.68)
det.add_single_distribution("PedSpeed", xosc.DistributionRange(0.5, xosc.Range(0.5, 2.5)))
pvd = xosc.ParameterValueDistribution("sweep ego and child speed", "guides book", "ped_behind_parked_car.xosc", det)
pvd.write_xml(str(OUT / "sweep.xosc"))

for f in sorted(OUT.iterdir()):
    print(f.name, f.stat().st_size, "bytes", sum(1 for _ in f.open()), "lines")
