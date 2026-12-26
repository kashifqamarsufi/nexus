"""Select using validation MAE, then require the frozen selection before evaluating test."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
from research import SEED, VERSION, generate, fingerprint, memory
from eta import train, compare, select


def fit():
    rows, cal, val = (generate(k) for k in ("train", "calibrate", "validation"))
    bundle = train(rows, cal)
    results = compare(bundle, val)
    bundle["selected"] = select(results)
    manifest = dict(version=VERSION, seed=SEED, model=bundle["provenance"],
                    selected=bundle["selected"], criterion="validation MAE, declaration order on ties",
                    validation=results, datasets={r[0].partition: fingerprint(r) for r in (rows, cal, val)})
    return bundle, manifest


def breakdown(bundle, rows):
    groups = {}
    for row in rows:
        x = row.x
        subset = "missing" if x.site is None else "seen" if memory(x, bundle["history"]).support else "unseen"
        for key in {subset, row.condition, x.vehicle, f"zone-{x.zone}", "peak" if x.peak else "offpeak"}:
            groups.setdefault(key, []).append(row)
    results = {key: compare(bundle, group) for key, group in groups.items()}
    expired = [replace(o, end=o.end-90*86400) for o in bundle["history"]]
    results["stale"] = compare(dict(bundle, history=expired), rows)
    return results


def evaluate(bundle, selection):
    _, expected = fit()
    if selection != expected or bundle["selected"] != expected["selected"] or bundle["provenance"] != expected["model"]:
        raise ValueError("Selection mismatch")
    rows = generate("test")
    return dict(selection=selection, test_sha256=fingerprint(rows), results=compare(bundle, rows),
                slices=breakdown(bundle, rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("selection", type=Path)
    parser.add_argument("--evaluate", type=Path)
    args = parser.parse_args()
    model, manifest = fit()
    if args.evaluate:
        report = evaluate(model, json.loads(args.selection.read_text()))
        with args.evaluate.open("x") as f:
            json.dump(report, f, sort_keys=True, allow_nan=False)
        print(report["test_sha256"], fingerprint(report))
        for name, values in report["results"].items():
            print(name, values)
    else:
        with args.selection.open("x") as f:
            json.dump(manifest, f, sort_keys=True, allow_nan=False)
        print(manifest["selected"], manifest["model"], manifest["datasets"])
        for name, values in manifest["validation"].items():
            print(name, values)
