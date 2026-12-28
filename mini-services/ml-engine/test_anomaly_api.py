"""Replay a disposable canonical outbox without writing back decisions or alerts."""
from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest
import uuid

from anomaly import Event, Monitor

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"simulation"))
from runner import platform


class Outbox(unittest.TestCase):
    def test_telemetry_scope_and_replay(self):
        with platform() as (request, query):
            def write(path, at, body, actor="planner", key=None, expected=(200,)):
                return request("/v1/"+path, at, body, actor, key or uuid.uuid4(), expected)
            write("simulation/drivers/d/shift", 90, {"onDuty": True})
            clock = {}
            for t in range(100, 521, 60):
                ping = dict(lat=0, lng=0, speed=0, heading=0,
                            occurredAt=datetime.fromtimestamp(t, timezone.utc).isoformat())
                if t == 100:
                    write("drivers/other/telemetry", t, ping, "sensor", expected=(403,))
                key = uuid.uuid4()
                path = "drivers/d/telemetry"
                result = write(path, t, ping, "sensor", key)
                self.assertEqual(result, write(path, t, ping, "sensor", key))
                if t == 100:
                    order = write("orders", 101, dict(orderCode="example", vendorName="Synthetic",
                                  customerAddress="Fixture", pickupWarehouseId="w",
                                  customerLat=.01, customerLng=0))
                    path = "orders/"+order["id"]
                    write(path+"/dispatch", 102, {})
                    write(path+"/events", 103, dict(action="accept"), "sensor")
                    write(path+"/events", 104, dict(action="pickup"), "sensor")
                else:
                    clock[result["eventId"]] = t
            rows = query("""SELECT event_id, entity_id, extract(epoch FROM occurred_at)::int,
                        payload->>'lat', payload->>'lng', delivery.id, delivery.status
                    FROM ops.event JOIN ops.deployment USING(operator_id)
                    JOIN ops.delivery delivery ON delivery.driver_id=entity_id
                    WHERE data_class='synthetic' AND kind='telemetry' AND source='driver'
                        AND occurred_at >= (SELECT p.occurred_at FROM ops.event p
                            WHERE p.operator_id=deployment.operator_id AND p.entity_id=delivery.id
                              AND p.entity_type='order' AND p.kind='pickup') ORDER BY cursor""")
            self.assertEqual(len(rows.splitlines()), 7)
            before = query("SELECT count(*) FROM ops.event")
            m = Monitor({order["id"]: ("d", 0)}, reviewer="planner")
            for row in rows.splitlines():
                event, driver, at, lat, lng, oid, state = row.split("|")
                # Database receipt is wall time. Use the captured simulation request clock
                # and explicit fixture accuracy because the canonical GPS payload lacks it.
                m.ingest(Event(tenant="synthetic", source="simulation", event=event,
                               order=oid, driver=driver, zone=0, occurred=int(at), received=clock[event],
                               state=state, duty="driving", lat=float(lat), lng=float(lng), accuracy=5.))
            incident, = m.incidents
            self.assertEqual(incident.kind, "stall")
            m.ack(incident.id, "planner", 521)
            self.assertEqual(query("SELECT count(*) FROM ops.event"), before)
            self.assertEqual(query("SELECT count(*) FROM ops.alert"), "0")
            self.assertEqual(query("SELECT status FROM ops.delivery"), "picked_up")


if __name__ == "__main__":
    unittest.main()
