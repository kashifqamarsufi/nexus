"""Synthetic corridor pickups. UTC seconds, half-open buckets, immutable arrival identities."""
from dataclasses import dataclass
import numpy as np

START = 1736121600  # Monday 2025-01-06 UTC
STEP = 1800
CENTRES = (0, 8, 16, 24)  # fleet-1 street nodes, 100 m each
ZONES = range(len(CENTRES))
SEED = 6107
VERSION = "corridor-demand-1"


def zone(node):
    if not 0 <= node <= 24:
        raise ValueError("Outside corridor")
    return min(ZONES, key=lambda z: abs(CENTRES[z]-node))


@dataclass(frozen=True)
class Arrival:
    key: str
    at: int
    zone: int
    outcome: str  # Synthetic scenario mark, never a feature


@dataclass(frozen=True)
class Forecast:
    at: int
    zone: int
    minutes: int
    count: float
    lower: float
    upper: float
    model: str
    degraded: bool = False
    version: str = VERSION


class History:
    """Bucket completeness is supplied by the source, never inferred from a lack of orders."""
    def __init__(self, events, size, missing=(), watermarks=None):
        self.events = tuple(events)
        self.buckets = [[] for _ in range(size)]
        self.counts = np.zeros((size, len(ZONES)), dtype=int)
        self.ready = np.zeros_like(self.counts, dtype=np.int64)
        self.ready[:] = START+(np.arange(size)[:, None]+1)*STEP
        for (i, z), at in (watermarks or {}).items():
            if not 0 <= i < size or z not in ZONES or not self.ready[i, z] <= at <= self.ready[i, z]+2*STEP:
                raise ValueError("Invalid completeness timestamp")
            self.ready[i, z] = at
        for i, z in missing:
            if not 0 <= i < size or z not in ZONES:
                raise ValueError("Invalid outage")
            self.ready[i, z] = -1
        seen = set()
        for e in self.events:
            i = (e.at-START)//STEP
            if not e.key or e.key in seen or e.zone not in ZONES or not 0 <= i < size:
                raise ValueError("Invalid arrival")
            self.buckets[i].append(e)
            self.counts[i, e.zone] += 1
            seen.add(e.key)

    def target(self, i, z, h):
        if z not in ZONES or h not in (1, 2, 4) or not 0 <= i <= len(self.buckets)-h:
            raise ValueError("Invalid target")
        if (self.ready[i:i+h, z] < 0).any():
            return None
        return int(self.counts[i:i+h, z].sum())

    def features(self, i, z):
        if z not in ZONES or not 0 <= i <= len(self.buckets):
            raise ValueError("Invalid origin")
        now = START+i*STEP

        def history(k, length, end=i):
            a = max(0, end-length)
            b = max(0, end)
            times = self.ready[a:b, k]
            return self.counts[a:b, k][(times >= 0) & (times <= now)]

        past = history(z, 48)
        roll = history(z, 6)
        adjacent = [history(k, 6) for k in ZONES if abs(k-z) == 1]
        neighbours = np.concatenate(adjacent)
        def mean(x):
            return float(x.mean()) if len(x) else 0.
        return [int(past[-1]) if len(past) else 0, mean(roll), mean(past), len(roll),
                mean(neighbours), i % 48, i//48 % 7, z, mean(history(z, 1, i-1)),
                len(past), *[mean(history(z, 1, i-47+j)) if len(history(z, 1, i-47+j))
                             else mean(roll) for j in range(4)]]


def synthetic(days):
    events, missing, delayed = [], [], {}
    for i in range(days*48):
        day, slot = divmod(i, 48)
        for z in ZONES:
            rng = np.random.default_rng([SEED, i, z])
            peak = 22 <= slot < 28 or 35 <= slot < 41
            hot = (0 if slot < 30 else 1) if day < 30 else (1 if slot < 30 else 2)
            rate = (0.08 if z == 3 else .55 + .6*(day % 7 >= 5) + peak*(1+5*(z == hot)))
            if slot < 12:
                rate *= .15
            if rng.random() < .018:
                missing.append((i, z))
            elif rng.random() < .12:
                delayed[i, z] = START+(i+int(rng.integers(2, 4)))*STEP
            for j in range(rng.poisson(rate)):
                state = rng.choice(["cancelled", "rejected", "unserved", "open"], p=[.04, .05, .02, .89])
                events.append(Arrival(f"{i}/{z}/{j}", START+i*STEP+int(rng.integers(STEP)), z, str(state)))
    return History(events, days*48, missing, delayed)
