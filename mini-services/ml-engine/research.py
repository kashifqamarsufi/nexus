"""Synthetic ETA v1. Coordinates are anonymous intersections on a local street grid."""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import random
from statistics import median

VERSION = "eta-grid-1"
SPLITS = ("train", "calibrate", "validation", "test")
SIZES = (384, 96, 128, 160)
SEED = 4711


def split(name):
    start = 1704067200 + SPLITS.index(name)*12*86400
    return start, start+10*86400


def fingerprint(value):
    data = json.dumps(value, default=asdict, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


@dataclass(frozen=True)
class Input:
    tenant: str
    delivery: str
    at: int
    available: int
    driver: str
    vehicle: str
    zone: int
    site: str | None
    peak: bool
    route: int
    first_leg: int
    route_source: str
    ready_in: int | None


@dataclass(frozen=True)
class Delivery:
    x: Input
    gps: tuple
    destination: tuple
    partition: str
    condition: str
    arrived: int
    ready: int
    pickup: int
    curb: int
    parked: int | None
    door: int
    entered: int
    end: int
    source: str = VERSION


@dataclass(frozen=True)
class Observation:
    tenant: str
    site: str | None
    zone: int
    delivery: str
    end: int
    peak: bool
    vehicle: str
    parking: int | None
    walking: int | None
    access: int
    handoff: int
    total: int
    confidence: float
    source: str = VERSION
    version: int = 1


@dataclass(frozen=True)
class Memory:
    estimate: float
    support: int
    uncertainty: float
    age_seconds: int | None
    version: int = 1


def grid(a, b):
    # Exact shortest path on an orthogonal street network with uniform 150 m edges.
    return 18*sum(abs(i-j) for i, j in zip(a, b, strict=True))


def routing(a, b, router=grid):
    try:
        seconds = router(a, b)
        if type(seconds) in (int, float) and seconds >= 0 and math.isfinite(seconds):
            return math.ceil(seconds), "local-grid-v1"
    except OSError:
        pass
    lat, lng = (math.radians(i*.00135) for i in a)
    y, z = (math.radians(i*.00135) for i in b)
    h = math.sin((lat-y)/2)**2+math.cos(lat)*math.cos(y)*math.sin((lng-z)/2)**2
    return math.ceil(2*6371*math.asin(math.sqrt(min(1, h)))*120), "degraded-haversine"


def generate(name):
    start, stop = split(name)
    rng = random.Random(f"{VERSION}/{SEED}/{name}")
    rows = []
    count = SIZES[SPLITS.index(name)]
    for i in range(count):
        at = start + i*((stop-start)//count)
        vehicle = rng.choice(("bike", "van"))
        driver = vehicle+str(rng.randrange(2))
        site = rng.randrange(32)
        if name != "train" and i % 4 == 0:
            site = 32*SPLITS.index(name)+rng.randrange(12)
        zone = site % 4
        depot = (4, 4)
        origin = (rng.randrange(9), rng.randrange(9))
        dest = (1+site%9, 1+site//9)
        peak = at//3600 % 24 in (7, 8, 9, 16, 17, 18)
        condition = rng.choice(("normal", "normal", "missing", "drift", "outlier", "disruption", "routing_loss"))
        duration_factor = (1.4 if peak else 1)*(1.12 if vehicle == "bike" else 1)
        if condition == "disruption":
            duration_factor *= 1.6
        def travel(a, b):
            return round(grid(a, b)*duration_factor*rng.uniform(.82, 1.18))
        hint = rng.randrange(20, 300)
        ready = at+max(0, hint+rng.randint(-40, 40))
        arrived = at+travel(origin, depot)
        pickup = max(ready, arrived)
        curb = pickup+travel(depot, dest)
        parked = curb+rng.randint(5, 35)+zone*14+25*peak
        door = parked+10+site%7*9+rng.randint(0, 20)
        entered = door+15+(site*17 % 11)*25+rng.randint(0, 18)
        end = entered+rng.randint(15, 60)+(420 if condition == "outlier" else 0)
        gps = (origin[0]+4, origin[1]-3) if condition == "drift" else origin
        router = (lambda a, b: None) if condition == "routing_loss" else grid
        first, source = routing(gps, depot, router)
        last, _ = routing(depot, dest, router)
        missing = condition == "missing"
        x = Input("synthetic", f"{name}-{i}", at, at-1, driver, vehicle, zone,
                  None if missing else f"L{site}", peak, first+last, first, source, None if missing else hint)
        rows.append(Delivery(x, gps, dest, name, condition, arrived, ready, pickup, curb,
                             None if missing else parked, door, entered, end))
    return rows


def duration(row):
    start, stop = split(row.partition)
    if not (start <= row.x.at <= min(row.ready, row.arrived)
            and row.pickup == max(row.ready, row.arrived)
            and row.pickup <= row.curb <= row.door <= row.entered <= row.end < stop
            and (row.parked is None or row.curb <= row.parked <= row.door)):
        raise ValueError("Invalid time sequence or partition crossing")
    return row.end-row.x.at


def observe(row):
    duration(row)
    x = row.x
    return Observation(x.tenant, x.site, x.zone, x.delivery, row.end, x.peak, x.vehicle,
                       None if row.parked is None else row.parked-row.curb,
                       None if row.parked is None else row.door-row.parked,
                       row.entered-row.door, row.end-row.entered, row.end-row.curb,
                       .5 if row.parked is None else 1.)


def memory(x, history):
    eligible = [o for o in history if o.tenant == x.tenant and o.delivery != x.delivery
                and o.version == 1 and 0 < x.at-o.end <= 60*86400]
    prior = median(o.total for o in eligible) if eligible else 240
    zone = [o for o in eligible if o.zone == x.zone]
    local = [o for o in zone if x.site and o.site == x.site]
    for group in (zone, local):
        if not group:
            continue
        center = median(o.total for o in group)
        weights = [o.confidence*2**(-(x.at-o.end)/(30*86400)) for o in group]
        prior = (3*prior+sum(w*max(center-120, min(center+120, o.total))
                             for w, o in zip(weights, group)))/(3+sum(weights))
    spread = median(abs(o.total-prior) for o in local) if local else 120
    return Memory(prior, len(local), max(15, spread)+120/math.sqrt(1+len(local)),
                  min((x.at-o.end for o in local), default=None))


def features(x):
    if (x.tenant != "synthetic" or x.available > x.at or not 0 <= x.first_leg <= x.route <= 86400
            or x.zone not in range(4) or x.vehicle not in ("bike", "van")
            or x.ready_in is not None and not 0 <= x.ready_in <= 86400):
        raise ValueError("Invalid prediction snapshot")
    return [x.route, max(0, (x.ready_in or 0)-x.first_leg), int(x.ready_in is None),
            int(x.vehicle == "bike"), x.zone, int(x.peak), int(x.route_source.startswith("degraded"))]
