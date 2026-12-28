"""Incident-level matching on isolated synthetic episodes. No operational authority."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import mean
import sys

from anomaly import Event, Rules, Monitor, ACTIONS, VERSION
from research import fingerprint

SIM = Path(__file__).resolve().parents[2]/"simulation"
sys.path.insert(0, str(SIM))
from anomaly_scenarios import generate_incidents, SEED

COUNT = 12
RECOVERY = 180


def score(labels, alerts, deliveries, cases=None):
    results = {}
    for kind in ACTIONS:
        truth = [l for l in labels if l[0] == kind]
        predictions = sorted((a for a in alerts if a[0] == kind), key=lambda a: a[2])
        matched = set()
        unmatched = []
        levels = ("warning", "high")
        table = {level: dict.fromkeys(levels, 0) for level in levels}
        duplicates = 0
        latency, recovery, severity = [], [], []
        for _, obj, at, resolved, level in predictions:
            for j, (_, subject, start, stop, expected) in enumerate(truth):
                if subject == obj and start <= at < stop:
                    if j in matched:
                        duplicates += 1
                        unmatched.append(obj)
                    else:
                        matched.add(j)
                        latency.append(at-start)
                        recovery.append(resolved is not None and stop <= resolved <= stop+RECOVERY)
                        severity.append(level == expected)
                        table[expected][level] += 1
                    break
            else:
                unmatched.append(obj)
        tp, n, m = len(matched), len(predictions), len(truth)
        results[kind] = dict(labels=m, alerts=n, missed=m-tp, false=n-tp,
                             precision=tp/n if n else None, recall=tp/m if m else None,
                             f1=2*tp/(m+n) if m+n else None,
                             false_per_delivery=(n-tp)/deliveries, alerts_per_delivery=n/deliveries,
                             duplicates=duplicates, duplicate_rate=duplicates/n if n else None,
                             latency_s=mean(latency) if tp else None,
                             severity_match=mean(severity) if tp else None, severity_table=table,
                             recovery=mean(recovery) if tp else None)
        if cases is not None:
            missed = [l[1] for j, l in enumerate(truth) if j not in matched]
            results[kind]["errors"] = {
                key: dict(Counter(cases[index]["name"] for index, _ in objects))
                for key, objects in (("missed", missed), ("false", unmatched))}
    return results


def evaluate(split, count):
    cases = generate_incidents(split, count)
    annotations, predictions, trace = [], [], []
    deliveries = 0
    for index, case in enumerate(cases):
        stream = [Event(tenant="synthetic", source="simulation", **x) for x in case["events"]]
        objects = {e.order: (e.driver, e.zone) for e in stream}
        deliveries += len(objects)
        monitor = Monitor(objects)
        # Independent clock ticks also expose silent gaps in transmission.
        tick = case["start"]
        for e in sorted(stream, key=lambda x: x.received):
            while tick < e.received:
                monitor.advance(tick)
                tick += 15
            monitor.ingest(e)
        monitor.advance(case["start"]+1799)
        trace.append(monitor.incidents)
        for kind, subject, *rest in case["labels"]:
            annotations.append((kind, (index, subject), *rest))
        for i in monitor.incidents:
            closed = i.audit[-1].at if i.status == "resolved" else None
            predictions.append((i.kind, (index, i.subject), i.audit[0].at, closed, i.severity))
    metrics = score(annotations, predictions, deliveries, cases)
    errors = {k: v.pop("errors") for k, v in metrics.items()}
    return dict(dataset=fingerprint(cases), trace=fingerprint(trace), deliveries=deliveries,
                start=cases[0]["start"], end=cases[-1]["start"]+1799,
                metrics=metrics, errors=errors)


def freeze():
    files = [Path(__file__), Path(__file__).with_name("anomaly.py"), SIM/"anomaly_scenarios.py",
             SIM/"scenarios.py", Path(__file__).with_name("requirements.txt")]
    return dict(version=VERSION, seed=SEED, count=COUNT, rules=Rules().model_dump(),
                sources={p.name: hashlib.sha256(p.read_text(encoding="utf8").encode()).hexdigest()
                         for p in files},
                development=evaluate("train", COUNT), validation=evaluate("validation", COUNT))


def future(saved, current):
    if fingerprint(saved) != fingerprint(current):
        raise ValueError("Changed development inputs or rules")
    return evaluate("test", COUNT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--evaluate", type=Path)
    args = parser.parse_args()
    manifest = freeze()
    if args.evaluate:
        result = future(json.loads(args.manifest.read_text()), manifest)
        output = args.evaluate
        print(result["deliveries"], result["dataset"], result["trace"])
        print(json.dumps(result["metrics"], sort_keys=True))
        print(json.dumps(result["errors"], sort_keys=True))
    else:
        result, output = manifest, args.manifest
    with output.open("x") as stream:
        json.dump(result, stream, sort_keys=True, allow_nan=False)
    print("Incident fingerprint", fingerprint(result))
