"""Exogenous incident episodes, independent of detector parameters. UTC seconds."""
import random
from scenarios import partition

SEED = 7109
CASES = ("normal", "stall", "sla", "direction", "vendor", "quality", "overlap",
         "detour", "reroute", "waiting", "slow", "traffic", "intermittent")


def delivery(rng, base, case, index):
    start = rng.choice((90, 120, 150))
    end = start+rng.choice((240, 360, 480, 660, 780))
    labels = []
    if case in ("stall", "overlap"):
        labels.append(("stall", "o", base+start, base+end, "high" if end-start >= 600 else "warning"))
    if case in ("sla", "overlap"):
        labels.append(("sla", "o", base+start, base+end, "high"))
    if case == "direction":
        labels.append(("direction", "o", base+start, base+end, "warning"))
    if case == "vendor":
        end = start+rng.choice((510, 690, 780, 900))
        labels.append(("vendor", "o", base+start, base+end, "warning"))
    if case == "quality":
        labels.append(("quality", "o", base+start, base+end, "warning"))
    events = []
    position = 3000
    for t in range(0, 1321, 30):
        active = start <= t < end
        if active and case == "quality" and index % 5 == 0:
            continue
        step = rng.randint(40, 65)
        duty = "driving"
        if active and case in ("stall", "overlap", "waiting", "vendor", "traffic"):
            step = 0
            if case == "waiting":
                duty = rng.choice(("paused", "waiting"))
            if case == "vendor":
                duty = "pickup"
        if active and case in ("direction", "detour", "reroute"):
            step = -rng.randint(12, 30) if index % 4 == 0 else -rng.randint(43, 69)
        position += step
        at = base+t
        x = dict(event=f"p{t}", occurred=at, received=at+rng.randint(0, 4), order="o",
                 driver="d", zone=0, state="assigned" if case == "vendor" and t < end else "picked_up",
                 duty=duty, lat=0., lng=(position+rng.uniform(-6, 6))/111195, accuracy=7.,
                 route="r2" if case == "reroute" and active else "r1",
                 progress=float(6000-position if case == "reroute" and active else position),
                 detour=case == "detour" and active, deadline=base+1800,
                 fallback=150, eta=130, margin=60)
        if active and case in ("sla", "overlap", "slow"):
            x["eta"] = 1800-t+(80 if case != "slow" else -40)
            if index % 4 == 0:
                x.update(eta=None, margin=None, fallback=None)
            elif index % 4 == 1:
                x.update(eta=None, margin=None, fallback=1900-t)
        if active and case == "vendor":
            x.update(arrived=base+start, ready=False if index % 5 else None)
        if active and case == "quality":
            x.update([{}, dict(connected=False), dict(lat=None, lng=None),
                      dict(accuracy=150.), dict(received=at+150)][index % 5])
        if case == "intermittent" and t == 240:
            x["received"] += 75
        if t == 1320:
            x["state"] = "delivered"
        events.append(x)
        if rng.random() < .08:
            events.append(dict(x))
    return events, labels


def cluster(rng, base, outbreak):
    # Ground truth is a shared disruption, not the fraction of failed outcomes.
    n = rng.randint(10, 20)
    count = rng.randint(3, 7) if outbreak else rng.choice((1, 2, 3))
    failures = set(rng.sample(range(n), count))
    events = []
    for j in range(n+30):
        at = base+j*5
        x = dict(event=f"out{j}", order=f"o{j}", driver=f"d{j}", zone=2, occurred=at,
                 received=at, duty="driving", state="failed" if j in failures else "delivered")
        events.append(x)
        if j in failures:
            events.append(dict(x))
    labels = [("cluster", "2", base+min(failures)*5, base+n*5,
               "high" if count >= 6 else "warning")] if outbreak else []
    return events, labels


def generate_incidents(split, count):
    start, stop = partition(split)
    cases = []
    for index in range(count):
        for i, name in enumerate((*CASES, "outbreak", "isolated")):
            base = start+(index*(len(CASES)+2)+i)*1800
            if base+1800 > stop:
                raise ValueError("Outside split")
            rng = random.Random(f"{SEED}/{split}/{index}/{name}")
            if name in CASES:
                events, labels = delivery(rng, base, name, index)
            else:
                events, labels = cluster(rng, base, name == "outbreak")
            cases.append(dict(name=name, start=base, events=events, labels=labels))
    return cases
