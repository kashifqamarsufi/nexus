"""Qualify timestamped ETA observations against the actual simulation host."""
import sys
import unittest
import uuid
from pathlib import Path
from datetime import datetime, timezone
from research import generate, duration

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "simulation"))
from runner import platform


class Replay(unittest.TestCase):
    def test_fleet(self):
        rows = generate("train")[:24]
        fleet = {r.x.driver: r.x.vehicle for r in rows}
        self.assertEqual(len(fleet), 4)
        with platform(fleet) as (request, query):
            for row in rows:
                x = row.x
                def write(path, t, body, role="planner"):
                    key = uuid.uuid5(uuid.NAMESPACE_URL, x.delivery+path+str(body))
                    return request("/v1/"+path, t, body, role, key)
                actor = "sensor"+x.driver
                driver = "simulation/drivers/"+x.driver+"/shift"
                write(driver, x.at-3, {"onDuty": True})
                instant = datetime.fromtimestamp(x.at-2, timezone.utc).isoformat()
                write("drivers/"+x.driver+"/telemetry", x.at-2,
                      dict(lat=(row.gps[0]-4)*.00135, lng=(row.gps[1]-4)*.00135,
                           speed=0, heading=0, occurredAt=instant), actor)
                order = write("orders", x.at-1, dict(orderCode=x.delivery, vendorName="Synthetic",
                    customerAddress="Fixture", pickupWarehouseId="w",
                    customerLat=(row.destination[0]-4)*.00135, customerLng=(row.destination[1]-4)*.00135))
                path = "orders/"+order["id"]
                offer = write(path+"/dispatch", x.at-1, {})
                self.assertEqual(offer["assignment"]["driverId"], x.driver)
                for t, action in [(x.at, "accept"), (row.pickup, "pickup"), (row.end, "complete")]:
                    write(path+"/events", t, {"action": action}, actor)
                write(driver, row.end, {"onDuty": False})
            actual = query("""SELECT extract(epoch FROM max(occurred_at)-min(occurred_at))::int
                FROM ops.event JOIN ops.delivery ON entity_id=id WHERE kind IN ('accept','complete')
                GROUP BY code ORDER BY min(occurred_at)""")
            self.assertEqual(list(map(int, actual.splitlines())), [duration(r) for r in rows])
            self.assertEqual(int(query("SELECT count(*) FROM ops.outcome")), len(rows))


if __name__ == "__main__":
    unittest.main()
