"""Freeze the v1 validation choice before scoring later, paired fleet windows."""
import argparse
import json
from pathlib import Path
import time
import numpy as np
from fleet import VERSION, POLICIES, scenario, rollout
from fleet_models import WINDOWS, collect, qualify, score, fit
from research import fingerprint


def freeze():
    model, summary = qualify()
    digests = {name: fingerprint(collect(name)) for name in ("train", "calibration", "validation")}
    start, count = WINDOWS["validation"]
    trials = [rollout(scenario(i), "joint", model, i) for i in range(start, start+count)]
    violations = sum(r["violations"] for r in trials)
    if violations:
        raise ValueError("Unsafe validation")
    return model, dict(version=VERSION, models=summary, data=digests, validation_violations=violations,
                       windows=WINDOWS, online_deadline_ms=250, offline_nodes=30000)


def comparison_digest(trials):
    """Diagnostic only. Preserve every event and decision, formatting only risk probabilities."""
    normalized = json.loads(json.dumps(trials, allow_nan=False))
    for trial in normalized:
        for window in trial["logs"]:
            for routes in (window["eligible"], window["chosen"]):
                for route in routes:
                    for prediction in route["predictions"]:
                        prediction[0] = format(prediction[0], ".12f")
    return fingerprint(normalized)


def summarize(trials, timings):
    def total(key):
        return sum(r[key] for r in trials)
    orders = sum(len(r["logs"][0]["frame"]["orders"]) for r in trials)
    if total("violations") or orders != total("failed")+total("delivered")+total("unserved"):
        raise ValueError("Inconsistent or unsafe evaluation")
    return dict(orders=orders, on_time=total("on_time")/orders, completion=total("delivered")/orders,
                failed=total("failed"), unserved=total("unserved"), rejected_attempts=total("rejected"),
                km=round(total("km"), 3), estimated_kg=round(total("grams")/1000, 3),
                per_driver_hour=total("delivered")/total("hours"), batches=total("batches"),
                load=[sum(t["load"][d] for t in trials) for d in ("d0", "d1", "d2")],
                timeouts=sum(log["status"] == "timeout" for t in trials for log in t["logs"]),
                violations=total("violations"), median_ms=float(np.median(timings)),
                p90_ms=float(np.quantile(timings, .9)), max_ms=max(timings))


def evaluate(model, manifest, out):
    start, n = WINDOWS["test"]
    frames = {i: scenario(i) for i in range(start, start+n)}
    result = {"manifest": manifest, "input": fingerprint(frames), "policies": {}}
    train = fit(collect("train"))
    if train is not None:
        score(collect("calibration"), train, True)
        result["heldout"] = score(collect("test"), train)
    for policy in POLICIES:
        timings = []
        trials = [rollout(frame, policy, model, i, timings) for i, frame in frames.items()]
        result["policies"][policy] = summarize(trials, timings)
        result["policies"][policy]["trace"] = fingerprint(trials)
        result["policies"][policy]["risk_12dp_trace"] = comparison_digest(trials)
        with (out/f"{policy}.json").open("x") as f:
            json.dump(trials, f, sort_keys=True, allow_nan=False)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("selection", type=Path)
    parser.add_argument("--evaluate", type=Path)
    args = parser.parse_args()
    start = time.perf_counter()
    infer, settings = freeze()
    if args.evaluate:
        if fingerprint(json.loads(args.selection.read_text())) != fingerprint(settings):
            raise ValueError("Changed selection")
        args.evaluate.mkdir()
        result = evaluate(infer, settings, args.evaluate)
        dest = args.evaluate/"report.json"
    else:
        result, dest = settings, args.selection
    with dest.open("x") as f:
        json.dump(result, f, sort_keys=True, allow_nan=False)
    print(json.dumps(result, sort_keys=True), flush=True)
    print("Wall seconds", time.perf_counter()-start)
