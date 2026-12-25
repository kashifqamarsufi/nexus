"""Stage 3 inputs are fixed before any dispatch. Times are UTC epoch seconds."""
import hashlib
import json
import math
import random

NAMES = ("normal", "peak", "shortage", "gps_loss", "disruption", "reject", "failure", "recovery")


def partition(split):
    start = 1704067200 + ("train", "validation", "test").index(split) * 30 * 86400
    return start, start + 8 * 86400


def fingerprint(data):
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def generate(seed, split):
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("Expected unsigned seed")
    start, _ = partition(split)
    cases = []
    for index, name in enumerate(NAMES):
        rng = random.Random(f"v1:{seed}:{split}:{name}")
        base = start + index * 86400
        orders = []
        for i in range(6 if name == "peak" else 2):
            arrival = base + 10 + i * (3 if name == "peak" else 1000) + rng.randrange(3)
            orders.append(dict(code=f"{split}-{name}-{i}", arrival=arrival,
                               ready=arrival+rng.randint(45, 120), service=rng.randint(10, 35),
                               lat=rng.randint(1, 8)/1000, lng=rng.randint(1, 8)/1000,
                               response="reject" if name == "reject" and not i else
                                        "expire" if name == "recovery" and not i else "accept",
                               failure=name == "failure" and not i))
        cases.append(dict(name=name, start=base, shift_end=base+(0 if name == "shortage" else 1800),
                          gps_from=base+(2000 if name == "gps_loss" else 60 if name == "recovery" else 0),
                          travel_multiplier=3 if name == "disruption" else 1, orders=orders))
    return dict(version=1, source="nexus-seeded-v1", seed=seed, split=split,
                scenarios=cases, **{"class": "synthetic"})


def validate(data):
    # The synthetic v1 contract is closed. Reject additions, edits and split reassignment.
    if not isinstance(data, dict) or fingerprint(data) != fingerprint(generate(data.get("seed"), data.get("split"))):
        raise ValueError("Scenario does not match generator provenance")


def read_manifest(manifest):
    data = manifest["data"]
    validate(data)
    if manifest["sha256"] != fingerprint(data):
        raise ValueError("Input digest mismatch")
    return data


def ingest(records, adapt, source, data_class, as_of):
    """Map provider observations into the closed v1 GPS schema. Live data remains disabled."""
    if data_class != "synthetic" or not source or type(as_of) is not int:
        raise ValueError("Unsupported dataset")
    rows, seen = [], set()
    for record in records:
        row = adapt(record)
        if (set(row) != {"id", "occurred", "received", "kind", "lat", "lng"}
                or row["kind"] != "gps" or not isinstance(row["id"], str)
                or not row["id"] or row["id"] in seen
                or any(type(row[k]) is not int for k in ("occurred", "received"))
                or not 0 <= row["occurred"] <= row["received"] <= as_of
                or any(type(row[k]) not in (float, int) for k in ("lat", "lng"))
                or not (-90 <= row["lat"] <= 90 and -180 <= row["lng"] <= 180)):
            raise ValueError("Invalid or unavailable observation")
        seen.add(row["id"])
        rows.append(dict(row))
    rows.sort(key=lambda row: (row["received"], row["id"]))
    return dict(version=1, source=source, data_class=data_class, as_of=as_of,
                records=rows, sha256=fingerprint(rows))


def route(a, b, adapter=None):
    for lat, lng in (a, b):
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise ValueError("Invalid position")
    if adapter:
        try:
            seconds = adapter(a, b)
            if type(seconds) in (int, float) and math.isfinite(seconds) and seconds >= 0:
                return math.ceil(seconds), "adapter"
        except OSError:
            pass
    x, y = map(math.radians, a)
    u, v = map(math.radians, b)
    h = math.sin((x-u)/2)**2 + math.cos(x)*math.cos(u)*math.sin((y-v)/2)**2
    return math.ceil(2*6371*math.asin(math.sqrt(min(1, h)))*120), "degraded_haversine_30kmh"


def metrics(split, rows):
    start, stop = partition(split)
    durations = []
    failed = 0
    for row in rows:
        arrival, observed, decision, end = (row[k] for k in ("arrival", "observed", "decision", "end"))
        if not start <= arrival <= observed < stop:
            raise ValueError("Outside partition")
        if row["driver"] is None:
            if any(x is not None for x in (row["outcome"], decision, end)):
                raise ValueError("Unobserved outcome")
            continue
        if not observed <= decision <= end < stop:
            raise ValueError("Future input or overlapping label window")
        if row["outcome"] == "complete":
            durations.append(end-arrival)
        elif row["outcome"] == "fail":
            failed += 1
        else:
            raise ValueError("Unknown outcome")
    return dict(orders=len(rows), delivered=len(durations), failed=failed,
                pending=len(rows)-len(durations)-failed,
                completion=len(durations)/len(rows) if rows else None,
                mean_delivery_seconds=sum(durations)/len(durations) if durations else None)
