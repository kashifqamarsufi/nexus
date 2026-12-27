"""Simulation only. Proposals never reserve an operational driver."""
from dataclasses import replace
import math
from demand import CENTRES, ZONES, STEP, START, VERSION, zone
from fleet import Driver, Frame, Hub, Order, check, plan

POLICIES = ("none", "demand", "constrained")


def available(d):
    return d.active and not d.busy and d.capacity >= 1 and 0 <= d.age <= 300 and d.end >= 300


def moves(policy, drivers, forecasts, consent, recent, now):
    if policy not in POLICIES:
        raise ValueError(policy)
    if policy == "none" or [f.zone for f in forecasts] != list(ZONES):
        return {}
    if any(f.degraded or f.at != now or f.minutes != 30 or f.version != VERSION
           or not 0 <= f.lower <= f.count <= f.upper < math.inf for f in forecasts):
        return {}
    supply = [sum(available(d) and zone(d.pos) == z for d in drivers) for z in ZONES]
    result = {}
    for d in sorted(drivers, key=lambda driver: driver.id):
        if not available(d) or d.id not in consent or d.id in recent:
            continue
        origin = zone(d.pos)
        if policy == "constrained" and supply[origin]-1 < forecasts[origin].lower:
            continue
        best, dest = 0., origin
        for f in forecasts:
            distance = abs(CENTRES[f.zone]-d.pos)
            if distance*12+300 > d.end:
                continue
            if policy == "demand":
                value = f.count-forecasts[origin].count
            else:
                # One service slot per available driver. Charge travel in 5-minute slots.
                value = f.lower-supply[f.zone]-distance*12/300
            if value > best:
                best, dest = value, f.zone
        if dest != origin:
            supply[origin] -= 1
            supply[dest] += 1
            result[d.id] = dest
    return result


def simulate(data, start, forecasts, policy):
    # Three stagger-free 8 h shifts per day, four recurring driver profiles.
    load = [0]*4
    served = cancelled = arrivals = wait = empty = busy = count = 0
    for index, fs in enumerate(forecasts):
        now = START+(start+index)*STEP
        if index % 16 == 0:
            end = now+min(16, len(forecasts)-index)*STEP
            drivers = {str(j): Driver(str(j), CENTRES[j], "van", 1, end) for j in ZONES}
            free = {key: now for key in drivers}
            recent = set()

        def snapshot(t):
            return [replace(d, busy=free[d.id] > t, end=end-t) for d in drivers.values()]

        consent = {"0", "1", "3"}
        requests = moves(policy, snapshot(now), fs, consent, recent, now)
        for key, dest in requests.items():
            d = drivers[key]
            distance = abs(d.pos-CENTRES[dest])
            finish = now+12*distance
            if (key not in consent or key in recent or free[key] > now or finish+300 > end
                    or not d.active or d.capacity < 1 or not 0 <= d.age <= 300):
                raise ValueError("Unsafe move")
            free[key] = finish
            drivers[key] = replace(d, pos=CENTRES[dest])
            empty += distance
            count += 1
        recent = set(requests)
        for event in sorted(data.buckets[start+index], key=lambda e: (e.at, e.key)):
            arrivals += 1
            if event.outcome == "cancelled":
                cancelled += 1
                continue
            hub = CENTRES[event.zone]
            # Local delivery, 15 minute hard window. No advance view of other arrivals.
            drop = hub+3 if hub < 24 else hub-3
            frame = Frame(tuple(snapshot(event.at)), (Hub("pickup", hub, 1),),
                          (Order(event.key, drop, 0, 900),))
            routes, _ = plan(frame, budget=None)
            if not check(frame, routes):
                raise ValueError("Infeasible service")
            if not routes or event.outcome in ("rejected", "unserved"):
                continue
            r, = routes
            d = drivers[r.driver]
            approach = abs(d.pos-hub)
            wait += 12*approach
            empty += approach
            busy += r.seconds[0]
            free[d.id] = event.at+r.seconds[0]
            drivers[d.id] = replace(d, pos=drop, workload=d.workload+1)
            served += 1
            load[int(d.id)] += 1
    return dict(arrivals=arrivals, served=served, cancelled=cancelled, unserved=arrivals-served-cancelled,
                service_rate=served/(arrivals-cancelled) if arrivals > cancelled else None,
                wait_s=wait/served if served else None, empty_km=empty/10, moves=count,
                utilization=busy/(4*STEP*len(forecasts)), load=load, violations=0)
