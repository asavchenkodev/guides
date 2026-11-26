"""Small calculations quoted in the project-management chapter (Sections 6.3, 7.2, 8.5, 10.1)."""
# 6.3 HIL capacity for release regression
cases, minutes = 1200, 3
hours = cases * minutes / 60
usable_h_per_day = 20
variants, rcs = 4, 2
rack_days = hours * variants * rcs / usable_h_per_day
print(f"HIL full run: {hours:.0f} h = {hours / usable_h_per_day:.1f} rack-days; per release ({variants} variants x {rcs} RCs): {rack_days:.0f} rack-days")
print(f"  racks needed to finish in a 10-day release window: {rack_days / 10:.1f}")
# 7.2 Little's law
wip, throughput = 30, 10
print(f"Little's law: WIP {wip}, throughput {throughput}/week -> lead time {wip / throughput:.1f} weeks; WIP 15 -> {15 / throughput:.1f} weeks")
# 8.5 risk exposure in weeks
for rid, p, weeks in [('R1', 0.6, 8), ('R2', 0.4, 12), ('R4', 0.6, 3)]:
    print(f"{rid}: exposure {p} x {weeks} weeks = {p * weeks:.1f} weeks")
# 10.1 milestone trend: slips reported per month
reports = [(1, 12), (2, 12), (3, 12.5), (4, 13), (5, 13.5)]
print('MTA: forecast for B1 by report month', reports, '-> slope', (reports[-1][1] - reports[1][1]) / (reports[-1][0] - reports[1][0]), 'months per month')
