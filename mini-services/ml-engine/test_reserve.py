"""Canonical fleet contract on a disposable synthetic database."""
import concurrent.futures
import sys
import unittest
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "simulation"))
from runner import platform
from fleet import Driver, Hub, Order, Frame, plan, proposal


class Reserve(unittest.TestCase):
    def test_solver_to_api(self):
        with platform({"v": "van"}) as (request, sql):
            def post(path, body):
                return request("/v1/"+path, 100, body, key=uuid.uuid4())
            post("simulation/drivers/v/shift", {"onDuty": True})
            request("/v1/drivers/v/telemetry", 100, dict(lat=0, lng=.00445, speed=0, heading=0,
                    occurredAt="1970-01-01T00:01:40Z"), "sensorv", uuid.uuid4())
            orders = []
            for i in range(4):
                order = post("orders", dict(orderCode=str(i), vendorName="Synthetic", customerAddress="Fixture",
                    pickupWarehouseId="w", customerLat=0, customerLng=-.00089*i))
                orders.append(Order(order["id"], -i, 30, 1700))
            sql("""INSERT INTO ops.fleet_driver VALUES('v',4,2000);
                INSERT INTO ops.fleet_hub VALUES('w',4);
                INSERT INTO ops.fleet_order SELECT id,1,130,1800,'van',NULL FROM ops.delivery""")
            frame = Frame((Driver("v", 5, "van", 4, 1900),), (Hub("w", 0, 4),), tuple(orders))
            routes, _ = plan(frame)
            offers = post("simulation/fleet", proposal(routes))["offers"]
            self.assertEqual([o["orderId"] for o in offers], list(routes[0].orders))
            self.assertEqual(len(offers), 4)

    def test_transaction(self):
        with platform({"v": "van"}) as (request, sql):
            def post(path, body, t=100, status=(200,), key=None):
                return request("/v1/"+path, t, body, key=key or uuid.uuid4(), expected=status)
            post("simulation/drivers/v/shift", {"onDuty": True})
            request("/v1/drivers/v/telemetry", 100, dict(lat=0, lng=0, speed=0, heading=0,
                    occurredAt="1970-01-01T00:01:40Z"), "sensorv", uuid.uuid4())
            ids = [post("orders", dict(orderCode=str(i), vendorName="Synthetic", customerAddress="Fixture",
                    pickupWarehouseId="w", customerLat=0, customerLng=.001*i))["id"] for i in range(5)]
            sql("""INSERT INTO ops.fleet_driver VALUES('v',4,2300);
                INSERT INTO ops.fleet_hub VALUES('w',4);
                INSERT INTO ops.fleet_order SELECT id,1,130,2200,'van',NULL FROM ops.delivery""")
            api = "simulation/fleet"
            route = dict(driver="v", hub="w", orders=ids[:4])
            plan = dict(routes=[route])
            def offer(body=plan, status=(409,), key=None):
                return post(api, body, status=status, key=key)
            post("orders/"+ids[0]+"/dispatch", {}, status=(409,))
            offer(dict(routes=[dict(route, orders=ids)]))
            offer(dict(routes=[route, route]))
            for table, field, bad, good in [
                    ("deployment", "automatic_dispatch", "false", "true"),
                    ("fleet_driver", "capacity", "2", "4"),
                    ("fleet_driver", "shift_end", "110", "2300"),
                    ("fleet_hub", "stock", "1", "4"),
                    ("fleet_order", "deadline", "160", "2200"),
                    ("fleet_order", "vehicle", "'bike'", "'van'")]:
                sql(f"UPDATE ops.{table} SET {field}={bad}")
                offer()
                sql(f"UPDATE ops.{table} SET {field}={good}")
            sql("""CREATE FUNCTION ops.abort_test() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN RAISE EXCEPTION 'fleet rollback'; END $$;
                CREATE TRIGGER abort_test BEFORE INSERT ON ops.decision FOR EACH ROW EXECUTE FUNCTION ops.abort_test()""")
            key = uuid.uuid4()
            offer(status=(503,), key=key)
            self.assertEqual(sql("SELECT stock FROM ops.fleet_hub"), "4")
            self.assertEqual(sql("SELECT count(*) FROM ops.delivery WHERE status='pending'"), "5")
            sql("DROP TRIGGER abort_test ON ops.decision")
            with concurrent.futures.ThreadPoolExecutor(3) as pool:
                results = list(pool.map(lambda _: offer(status=(200,), key=key), range(3)))
            self.assertEqual(results, [results[0]]*3)
            self.assertTrue(all(o["assignment"]["isBatched"] for o in results[0]["offers"]))
            offer(dict(routes=[dict(route, orders=ids[1:])]), key=key)
            offer()
            self.assertEqual(sql("SELECT count(*) FROM ops.decision"), "4")
            self.assertEqual(sql("SELECT stock FROM ops.fleet_hub"), "0")
            def move(i, action, t, status=(200,)):
                post("orders/"+ids[i]+"/events", {"action": action}, t, status)
            move(0, "reject", 105)
            self.assertEqual(sql("SELECT stock FROM ops.fleet_hub"), "1")
            self.assertNotEqual(sql("SELECT status FROM ops.driver"), "idle")
            for i in range(1, 4):
                move(i, "accept", 110)
            move(1, "pickup", 120, (409,))
            for i in range(1, 4):
                move(i, "pickup", 130)
            move(2, "complete", 150, (409,))
            for i in range(1, 4):
                move(i, "complete", 200*i)
            self.assertEqual(sql("SELECT status FROM ops.driver"), "idle")
            self.assertEqual(sql("SELECT count(*) FROM ops.outcome"), "3")
            sql("UPDATE ops.fleet_order SET override_driver='v'; UPDATE ops.deployment SET automatic_dispatch=false")
            def compete(i):
                return post(api, dict(routes=[dict(route, orders=[ids[i]])]), 610, (200, 409))
            post("simulation/drivers/v/shift", {"onDuty": True}, 601)
            request("/v1/drivers/v/telemetry", 605, dict(lat=0, lng=0, speed=0, heading=0,
                    occurredAt="1970-01-01T00:10:05Z"), "sensorv", uuid.uuid4())
            with concurrent.futures.ThreadPoolExecutor(2) as pool:
                attempts = list(pool.map(compete, (0, 4)))
            self.assertEqual(sum("offers" in result for result in attempts), 1)
            self.assertEqual(sql("SELECT stock FROM ops.fleet_hub"), "0")
            winner = next(r["offers"][0]["orderId"] for r in attempts if "offers" in r)
            key = uuid.uuid4()
            def cancel():
                return post("orders/"+winner+"/events", {"action": "cancel"}, 620, key=key)
            self.assertEqual(cancel(), cancel())
            self.assertEqual(sql("SELECT stock FROM ops.fleet_hub"), "1")
            self.assertEqual(sql("SELECT status FROM ops.driver"), "idle")


if __name__ == "__main__":
    unittest.main()
