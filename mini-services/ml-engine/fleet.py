"""Synthetic fleet v1. Coordinates are 100 m street nodes, times seconds from decision."""
from dataclasses import dataclass, replace, asdict
import itertools
import math
import random
import time
from scipy.optimize import linear_sum_assignment
from fleet_models import estimate

VERSION = "fleet-1"
POLICIES = ("nearest", "weighted", "greedy", "joint")


@dataclass(frozen=True)
class Driver:
    id: str
    pos: int
    mode: str
    capacity: int
    end: int
    active: bool = True
    age: int = 0
    busy: bool = False
    workload: int = 0
    performance: int = 75
    rating: float = 4.5
    deliveries: int = 0


@dataclass(frozen=True)
class Hub:
    id: str
    pos: int
    stock: int
    active: bool = True


@dataclass(frozen=True)
class Order:
    id: str
    pos: int
    ready: int
    due: int
    high: bool = False
    vehicle: str = ""
    units: int = 1
    strict: bool = True
    picked: bool = False
    override: str = ""
    previous: str = ""
    cold: bool = False


@dataclass(frozen=True)
class Frame:
    drivers: tuple
    hubs: tuple
    orders: tuple
    paused: bool = False


@dataclass(frozen=True)
class Route:
    driver: str
    hub: str
    orders: tuple
    units: int
    seconds: tuple
    distance: int
    cost: float
    features: tuple
    predictions: tuple


def carbon(mode, km):
    # Scenario assumptions, g CO2e/vehicle-km, not a measured or regulatory inventory.
    if not math.isfinite(km) or km < 0:
        raise ValueError("Invalid distance")
    grams = {"bike": 0, "van": 200}[mode]*km
    return grams, grams*.7, grams*1.3


def penalty(o):
    return 7200 if o.high else 2400


def route(d, h, orders, model):
    units = sum(o.units for o in orders)
    if (not d.active or d.busy or not 0 <= d.age <= 300 or not h.active
            or not 1 <= len(orders) <= 4 or units > min(h.stock, d.capacity)
            or any(o.picked or o.units < 1 or o.vehicle and o.vehicle != d.mode
                   or o.override and o.override != d.id for o in orders)):
        return None
    approach = abs(d.pos-h.pos)
    pickup = max(12*approach, max(o.ready for o in orders))
    distance, pos, clock = approach, h.pos, pickup
    ends, vectors, predictions = [], [], []
    cost = 0
    for i, o in enumerate(orders):
        leg = abs(pos-o.pos)
        travel = 12*leg + (pickup if i == 0 else 0)
        distance += leg
        clock += 12*leg+120
        pos = o.pos
        # Hard feasibility never depends on a learned mean.
        if clock > d.end or o.strict and clock > o.due:
            return None
        vector = (travel, int(d.mode == "bike"), int(o.cold), i+1, int(o.high))
        risk, expected, source = estimate(None if o.cold else model, vector)
        # Charge for work already committed at the decision, consistently for solo and pooled trips.
        cost += expected + 2*max(0, clock-o.due) + 1200*risk + 45*d.workload
        if o.previous and d.id != o.previous:
            cost += 300
        predictions.append((risk, expected, source))
        vectors.append(vector)
        ends.append(clock)
    return Route(d.id, h.id, tuple(o.id for o in orders), units, tuple(ends), distance,
                 round(cost, 6), tuple(vectors), tuple(predictions))


def candidates(f, model):
    return [r for o in sorted(f.orders, key=lambda o: (not o.high, o.due, o.id))
            if not f.paused or o.override
            for d in f.drivers for h in f.hubs if (r := route(d, h, [o], model))]


def check(f, routes):
    drivers = {d.id: d for d in f.drivers}
    hubs = {h.id: h for h in f.hubs}
    orders = {o.id: o for o in f.orders}
    used, assigned = set(), set()
    for r in routes:
        if (r.driver in used or assigned.intersection(r.orders)
                or len(set(r.orders)) != len(r.orders) or r.driver not in drivers
                or r.hub not in hubs or not set(r.orders) <= orders.keys()):
            return False
        h = hubs[r.hub]
        if f.paused and not all(orders[k].override == r.driver for k in r.orders):
            return False
        expected = route(drivers[r.driver], h, [orders[k] for k in r.orders], None)
        if not expected or (expected.units, expected.seconds, expected.distance) != (r.units, r.seconds, r.distance):
            return False
        hubs[r.hub] = replace(h, stock=h.stock-r.units)
        used.add(r.driver)
        assigned.update(r.orders)
    return True


def proposal(routes):
    """The API revalidates these identities under its writer lock."""
    return {"routes": [dict(driver=r.driver, hub=r.hub, orders=list(r.orders)) for r in routes]}


def saving(f, r):
    return sum(penalty(o) for o in f.orders if o.id in r.orders)-r.cost


def matching(f, options):
    # Rectangular assignment with a private unserved option for every order.
    if not f.orders:
        return []
    best = {}
    for r in sorted(options, key=lambda r: (r.cost, r.hub)):
        best.setdefault((r.orders[0], r.driver), r)
    costs = [[best[o.id, d.id].cost if (o.id, d.id) in best else 1e9 for d in f.drivers]
             + [penalty(o)]*len(f.orders) for o in f.orders]
    rows, cols = linear_sum_assignment(costs)
    chosen = []
    for i, j in sorted(zip(rows, cols), key=lambda ij: not f.orders[ij[0]].high):
        if j < len(f.drivers):
            r = best[f.orders[i].id, f.drivers[j].id]
            if check(f, chosen+[r]):
                chosen.append(r)
    return chosen


def greedy(f, options, policy):
    drivers = {d.id: d for d in f.drivers}
    hubs = {h.id: h for h in f.hubs}
    def rank(r):
        d = drivers[r.driver]
        km = abs(d.pos-hubs[r.hub].pos)*.1
        # Both fixture vehicles use the legacy non-car/non-motorcycle bonus.
        score = max(0, 100-5*km)*.35+d.performance*.25+d.rating*20*.2+6+min(100, d.deliveries/10)*.1
        return ({"nearest": km, "weighted": -round(score*100)/100, "greedy": r.cost}[policy], d.id, r.hub)
    selected = []
    for _, group in itertools.groupby(options, lambda r: r.orders):
        for r in sorted(group, key=rank):
            if check(f, selected+[r]):
                selected.append(r)
                break
    return selected


def plan(f, model=None, policy="joint", budget=250, nodes=30000):
    start = time.monotonic()
    options = candidates(f, model)
    fallback = greedy(f, options, "greedy" if policy == "joint" else policy)
    if policy != "joint":
        return fallback, policy
    if budget is not None and budget <= 0:
        return fallback, "timeout"
    incumbent = matching(f, options)
    def value(routes):
        return sum(saving(f, r) for r in routes)
    if value(fallback) > value(incumbent):
        incumbent = fallback
    best = value(incumbent)
    groups = []
    singles = {(r.driver, r.hub, r.orders[0]): r for r in options}
    remaining = nodes
    def tick():
        nonlocal remaining
        remaining -= 1
        if remaining < 0 or budget is not None and (time.monotonic()-start)*1000 >= budget:
            raise TimeoutError
    def visit(index, selected, gain):
        nonlocal best, incumbent
        tick()
        if gain > best+1e-6:
            best, incumbent = gain, selected
        if index == len(groups):
            return
        for r, improvement in groups[index]:
            if check(f, selected+[r]):
                visit(index+1, selected+[r], gain+improvement)
        visit(index+1, selected, gain)
    try:
        for d in f.drivers:
            choices = {}
            for h in f.hubs:
                eligible = [o for o in f.orders if (d.id, h.id, o.id) in singles]
                for size in range(1, min(d.capacity, h.stock, len(eligible), 4)+1):
                    for batch in itertools.permutations(eligible, size):
                        tick()
                        r = route(d, h, batch, model)
                        if not r or saving(f, r) <= 0:
                            continue
                        if size > 1 and r.cost >= sum(singles[d.id, h.id, o.id].cost for o in batch):
                            continue
                        key = (h.id, tuple(sorted(r.orders)))
                        if key not in choices or r.cost < choices[key].cost:
                            choices[key] = r
            groups.append(sorted(((r, saving(f, r)) for r in choices.values()), key=lambda x: -x[1]))
        visit(0, [], 0)
    except TimeoutError:
        return fallback, "timeout"
    return incumbent, "joint"


def scenario(seed):
    rng = random.Random(f"{VERSION}/{seed}")
    drivers = tuple(Driver(f"d{i}", rng.randrange(21), "bike" if i == 0 else "van",
                           (1, 2, 4)[i], rng.choice((1100, 1800, 2400)), busy=rng.random() < .12,
                           age=rng.choice((0, 10, 20, 30, 360)), workload=rng.randrange(4),
                           performance=rng.randrange(60, 100), rating=rng.randint(35, 50)/10,
                           deliveries=rng.randrange(500)) for i in range(3))
    hubs = (Hub("a", 3, rng.randrange(1, 6)), Hub("b", 17, rng.randrange(1, 6)))
    orders = tuple(Order(f"o{i}", rng.randrange(21), rng.randrange(0, 360), rng.randrange(350, 1700),
                         high=i == 0, vehicle="van" if i == 1 else "", units=2 if i == 1 else 1,
                         strict=i % 3 != 2, cold=rng.random() < .2) for i in range(5))
    return Frame(drivers, hubs, orders)


def replan(f, previous, picked, model, hysteresis=120):
    """Reprice proposals against current availability. Stock is net of committed pickups."""
    locked = [r for r in previous if picked.intersection(r.orders)]
    reserved = {key for r in locked for key in r.orders}
    occupied = {r.driver for r in locked}
    remaining = replace(f, drivers=tuple(d for d in f.drivers if d.id not in occupied),
                        orders=tuple(o for o in f.orders if o.id not in reserved))
    candidate, _ = plan(remaining, model)
    drivers = {d.id: d for d in remaining.drivers}
    hubs = {h.id: h for h in remaining.hubs}
    orders = {o.id: o for o in remaining.orders}
    old = []
    for r in previous:
        if r in locked:
            continue
        if r.driver not in drivers or r.hub not in hubs or not set(r.orders) <= orders.keys():
            return locked+candidate
        current = route(drivers[r.driver], hubs[r.hub], [orders[k] for k in r.orders], model)
        if not current:
            return locked+candidate
        old.append(current)
    gain = sum(saving(remaining, r) for r in candidate)-sum(saving(remaining, r) for r in old)
    return locked+(old if check(remaining, old) and gain <= hysteresis else candidate)


def rollout(f, policy, model, seed, timings=None):
    # Common random numbers keyed by physical events, independent of solver traversal.
    orders = {o.id: o for o in f.orders}
    drivers = {d.id: d for d in f.drivers}
    hubs = {h.id: h for h in f.hubs}
    free = {d.id: d.end if d.busy else 0 for d in f.drivers}
    load = {d.id: 0 for d in f.drivers}
    logs, observations = [], []
    delivered = on_time = failed = rejected = violations = batches = 0
    km = grams = 0.
    for t in (0, 300, 600):
        if not orders:
            break
        frame = Frame(tuple(replace(d, busy=free[d.id] > t, end=d.end-t) for d in drivers.values()),
                      tuple(hubs.values()), tuple(replace(o, ready=max(0, o.ready-t), due=o.due-t)
                                                 for o in orders.values()), f.paused)
        started = time.perf_counter_ns()
        # Fixed work bound makes offline policy comparisons independent of host contention.
        routes, status = plan(frame, model, policy, budget=None)
        if timings is not None:
            timings.append((time.perf_counter_ns()-started)/1e6)
        if not check(frame, routes):
            raise ValueError("Constraint violation")
        # A busy driver's eventual position and future release time are not decision features.
        visible = replace(frame, drivers=tuple(d for d in frame.drivers if not d.busy))
        logs.append(dict(t=t, policy=policy+"-1", status=status, frame=asdict(visible),
                         eligible=[asdict(r) for r in candidates(frame, model)],
                         chosen=[asdict(r) for r in routes]))
        for r in routes:
            d, h = drivers[r.driver], hubs[r.hub]
            reject = random.Random(f"{seed}/{d.id}/{r.orders[0]}/{t}/reject").random() < .06
            if reject:
                rejected += len(r.orders)
                for key, x in zip(r.orders, r.features):
                    orders[key] = replace(orders[key], previous=d.id)
                    observations.append(dict(seed=seed, t=t, selected=True, order=key, driver=d.id,
                                             x=x, failed=True, outcome="reject", seconds=None))
                continue
            batches += int(len(r.orders) > 1)
            hubs[h.id] = replace(h, stock=h.stock-r.units)
            finish = t
            for key, x in zip(r.orders, r.features):
                o = orders.pop(key)
                rng = random.Random(f"{seed}/{key}/service")
                service = rng.randint(65, 95)+20*o.cold+5*(d.mode == "bike")
                finish += x[0]+service
                violations += int(finish > d.end or o.strict and finish > o.due)
                failure = rng.random() < .03+.18*o.cold+.08*(d.mode == "bike")+.0002*x[0]
                delivered += int(not failure)
                failed += int(failure)
                on_time += int(not failure and finish <= o.due)
                load[d.id] += 1
                observations.append(dict(seed=seed, t=t, completed=finish, selected=True, order=key, driver=d.id,
                                         x=x, failed=failure, outcome="fail" if failure else "complete",
                                         seconds=x[0]+service))
            free[d.id] = finish
            drivers[d.id] = replace(d, pos=o.pos, workload=d.workload+len(r.orders))
            km += r.distance/10
            grams += carbon(d.mode, r.distance/10)[0]
    return dict(delivered=delivered, on_time=on_time, failed=failed, unserved=len(orders), rejected=rejected,
                km=km, grams=grams, load=load, batches=batches, violations=violations,
                hours=sum(d.end for d in f.drivers)/3600, observations=observations, logs=logs)
