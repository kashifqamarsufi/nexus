"""Evaluate only on a new, private loopback deployment. No external API URL is accepted."""
import argparse
import base64
from contextlib import contextmanager
from datetime import datetime, timezone
import heapq
import itertools
import json
import os
from pathlib import Path
import socket
import subprocess
import time
import urllib.error
import urllib.request
import uuid

from scenarios import fingerprint, generate, metrics, route, validate

DLL = Path(__file__).resolve().parents[1] / "server/Nexus.Api/bin/Debug/net8.0/Nexus.Api.dll"


@contextmanager
def platform(fleet=None):
    if os.environ["PGHOST"] != "127.0.0.1" or os.getenv("PGHOSTADDR") or os.getenv("PGSERVICE"):
        raise ValueError("Use a disposable IPv4 loopback cluster")
    name = "sim_" + uuid.uuid4().hex
    env = {k: v for k, v in os.environ.items() if not k.lower().startswith(("accounts__", "aspnetcore_", "kestrel__"))}
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    env.update(OperatorId="sim-"+name, DataClass="synthetic", SimulationClock="true", ASPNETCORE_URLS=base,
               ConnectionStrings__Operations=f"Host=127.0.0.1;Port={int(env['PGPORT'])};Database={name};"
               f"Username={env['PGUSER']};Password={env['PGPASSWORD']};Timezone=UTC")
    for account, role in [("planner", "operator"), ("sensor", "driver")]:
        env[f"Accounts__{account}__Role"] = role
        env[f"Accounts__{account}__Password"] = uuid.uuid4().hex
    env["Accounts__sensor__DriverId"] = "d"
    if fleet is None:
        fleet = {"d": "bike"}
    for driver, vehicle in fleet.items():
        if not driver.isascii() or not driver.isalnum() or vehicle not in ("bike", "van"):
            raise ValueError("Invalid synthetic driver")
        account = "sensor"+driver
        env[f"Accounts__{account}__Role"] = "driver"
        env[f"Accounts__{account}__Password"] = uuid.uuid4().hex
        env[f"Accounts__{account}__DriverId"] = driver
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(path, now=None, body=None, actor="planner", key=None, expected=(200,)):
        token = base64.b64encode((actor+":"+env[f"Accounts__{actor}__Password"]).encode()).decode()
        headers = {"Authorization": "Basic "+token, "Content-Type": "application/json",
                   "Simulation-Time": str(now), "Idempotency-Key": str(key)}
        req = urllib.request.Request(base+path, None if body is None else json.dumps(body).encode(), headers)
        try:
            response = opener.open(req, timeout=15)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            if response.status not in expected:
                raise RuntimeError(path, response.status, response.read()[:150])
            return json.loads(response.read() or b"{}")

    def query(statement):
        return subprocess.check_output(["psql", "-XAt", "-v", "ON_ERROR_STOP=1", "-d", name, "-c", statement],
                                       env=env, text=True).strip()

    subprocess.run(["createdb", name], check=True, env=env)
    process = None
    try:
        subprocess.run(["dotnet", str(DLL), "migrate"], env=env, check=True, stdout=subprocess.DEVNULL)
        # Only initial master data is provisioned here. All operational writes go through HTTP.
        query("INSERT INTO ops.warehouse VALUES('w','Synthetic',NULL,true,ops.point(0,0),now(),now())")
        for driver, vehicle in fleet.items():
            query(f"""INSERT INTO ops.driver(id,code,name,vehicle,active,status,warehouse_id,created_at,updated_at)
                VALUES('{driver}','{driver}','Fixture','{vehicle}',false,'idle','w',now(),now())""")
        process = subprocess.Popen(["dotnet", str(DLL)], env=env, stdout=subprocess.DEVNULL)
        for _ in range(150):
            try:
                request("/health/ready")
                break
            except OSError:
                if process.poll() is not None:
                    raise RuntimeError("Fixture API exited")
                time.sleep(.2)
        else:
            raise TimeoutError("Fixture API unavailable")
        yield request, query
    finally:
        if process and process.poll() is None:
            process.terminate()
            process.wait(timeout=20)
        subprocess.run(["dropdb", "--force", name], check=True, env=env)


def evaluate(data):
    validate(data)
    if data["split"] == "test":
        raise ValueError("Sealed test partition")
    with platform() as (request, query):
        return simulate(data, request, query)


def simulate(data, request, query):
    events, rows, identities, queue = [], {}, {}, []
    serial = itertools.count()

    def schedule(at, kind, case, order=None):
        # Equal timestamps use insertion order. Initial GPS precedes arrivals.
        heapq.heappush(queue, (at, next(serial), kind, case, order))

    for case in data["scenarios"]:
        if case["start"] < case["shift_end"]:
            schedule(case["start"], "shift_start", case)
            schedule(case["shift_end"], "shift_end", case)
        for t in range(case["gps_from"], case["shift_end"], 240):
            schedule(t, "gps", case)
        for order in case["orders"]:
            schedule(order["arrival"], "arrival", case, order)

    while queue:
        now, seq, kind, case, order = heapq.heappop(queue)
        code = order["code"] if order else None
        key = uuid.uuid5(uuid.NAMESPACE_URL, f"{data['split']}/{data['seed']}/{seq}/{kind}")
        event = dict(time=now, kind=kind, code=code, scenario=case["name"])
        events.append(event)
        if kind in ("shift_start", "shift_end"):
            request("/v1/simulation/drivers/d/shift", now, {"onDuty": kind == "shift_start"}, key=key)
            continue
        if kind == "gps":
            position = (0, 0.002)
            ping = dict(lat=position[0], lng=position[1], speed=0, heading=0,
                        occurredAt=datetime.fromtimestamp(now, timezone.utc).isoformat())
            if not request("/v1/drivers/d/telemetry", now, ping, "sensor", key)["applied"]:
                raise ValueError("Telemetry not applied")
            continue
        if kind == "arrival":
            payload = dict(orderCode=code, vendorName="Synthetic", customerAddress="Fixture",
                           pickupWarehouseId="w", customerLat=order["lat"], customerLng=order["lng"])
            created = request("/v1/orders", now, payload, key=key)
            if request("/v1/orders", now, payload, key=key) != created:
                raise ValueError("Duplicate create")
            identities[code] = created["id"]
            rows[code] = dict(code=code, arrival=now, observed=now, decision=None, driver=None, end=None, outcome=None)
            schedule(now, "dispatch", case, order)
            continue
        path = "/v1/orders/"+identities[code]
        row = rows[code]
        if kind in ("dispatch", "retry"):
            result = request(path+"/dispatch", now, {}, key=key, expected=(200, 409))
            if "assignment" not in result:
                if result["error"] != "No eligible driver":
                    raise ValueError(result["error"])
                event["kind"] = "blocked"
                if case["name"] == "recovery" and now < case["gps_from"]:
                    schedule(case["gps_from"]+1, "dispatch", case, order)
                continue
            choice = result["assignment"]
            event.update(driver=choice["driverId"], eta=choice["baseEta"], score=choice["score"])
            response = order["response"] if kind == "dispatch" else "accept"
            schedule(now+(120 if response == "expire" else 5), response, case, order)
            row.update(observed=now, decision=now, driver=choice["driverId"])
            continue
        actor = "planner" if kind == "expire" else "sensor"
        state = request(path+"/events", now, {"action": kind}, actor, key)["status"]
        event["state"] = state
        if kind in ("reject", "expire"):
            row.update(driver=None, decision=None)
            schedule(now+1, "retry", case, order)
        elif kind == "accept":
            seconds, event["route"] = route(position, (0, 0))
            schedule(max(order["ready"], now+seconds*case["travel_multiplier"]), "pickup", case, order)
        elif kind == "pickup":
            seconds, event["route"] = route((0, 0), (order["lat"], order["lng"]))
            schedule(now+seconds*case["travel_multiplier"]+order["service"],
                     "fail" if order["failure"] else "complete", case, order)
        else:
            row.update(end=now, outcome=kind)

    stream = []
    while True:
        page = request("/v1/events?after="+str(stream[-1]["cursor"] if stream else 0))
        if not page:
            break
        stream.extend(page)
    names = {value: key for key, value in identities.items()}
    replay, versions = {}, {}
    for item in stream:
        if item["entity_type"] != "order":
            continue
        code = names[item["entity_id"]]
        if item["version"] != versions.get(code, 0)+1:
            raise ValueError("Event stream gap")
        versions[code] = item["version"]
        replay[code] = item["payload"]["status"]
    states = json.loads(query("SELECT json_object_agg(code,status) FROM ops.delivery"))
    if states != replay or set(states) != set(rows):
        raise ValueError("Replay divergence")
    report = metrics(data["split"], list(rows.values()))
    if int(query("SELECT count(*) FROM ops.outcome")) != report["delivered"]+report["failed"]:
        raise ValueError("Outcome mismatch")
    return dict(version=1, inputs=fingerprint(data), policy="legacy-weighted-v1", events=events,
                rows=list(rows.values()), states=states, replay=replay, metrics=report)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--seed", type=int, default=17)
    cli.add_argument("--split", choices=["train", "validation"], default="train")
    args = cli.parse_args()
    data = generate(args.seed, args.split)
    report = evaluate(data)
    with args.output.open("x", encoding="utf8") as output:
        json.dump(dict(data=data, sha256=fingerprint(data), report=report, report_sha256=fingerprint(report)),
                  output, sort_keys=True, allow_nan=False)
    print(report["metrics"], fingerprint(report))
