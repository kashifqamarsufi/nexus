"""Export a consistent disposable Prisma/SQLite snapshot to a new private file."""
import argparse
import datetime
import json
import pathlib
import sqlite3

parser = argparse.ArgumentParser()
parser.add_argument("database", type=pathlib.Path)
parser.add_argument("output", type=pathlib.Path)
parser.add_argument("--operator", required=True)
args = parser.parse_args()
tables = {}
with sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True) as db:
    db.row_factory = sqlite3.Row
    db.execute("BEGIN")
    for name in ("warehouses", "drivers", "orders", "alerts", "heatmap_snapshots", "settings", "driver_pings", "route_segments"):
        columns = {col[1]: col[2].upper() for col in db.execute(f'PRAGMA table_info("{name}")')}
        rows = []
        for raw in db.execute(f'SELECT * FROM "{name}" ORDER BY id'):
            row = dict(raw)
            for key, value in row.copy().items():
                if columns[key] in ("DATETIME", "TIMESTAMP") and value is not None:
                    if isinstance(value, (int, float)):
                        instant = datetime.datetime.fromtimestamp(value / 1000, datetime.timezone.utc)
                    else:
                        instant = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
                        if instant.tzinfo is None:
                            instant = instant.replace(tzinfo=datetime.timezone.utc)
                    row[key] = instant.astimezone(datetime.timezone.utc).isoformat()
                if columns[key] == "BOOLEAN" and value is not None:
                    if value not in (0, 1):
                        raise ValueError(f"Invalid boolean in {name}.{key}")
                    row[key] = bool(value)
            rows.append(row)
        tables[name] = rows
with args.output.open("x", encoding="utf-8") as out:
    json.dump(dict(version=1, provider="sqlite", dataClass="synthetic", operatorId=args.operator, tables=tables), out)
