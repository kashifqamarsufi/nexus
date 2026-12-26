using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

namespace Nexus.Operational;

[DbContext(typeof(OperationsDb))]
[Migration("202612270001_FleetReservations")]
public sealed class FleetReservations : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder) => migrationBuilder.Sql("""
        CREATE EXTENSION IF NOT EXISTS btree_gist;
        CREATE TABLE ops.fleet_driver (
            driver_id text PRIMARY KEY REFERENCES ops.driver, capacity int NOT NULL CHECK(capacity BETWEEN 1 AND 1000),
            shift_end bigint NOT NULL);
        CREATE TABLE ops.fleet_hub (
            warehouse_id text PRIMARY KEY REFERENCES ops.warehouse, stock int NOT NULL CHECK(stock>=0));
        CREATE TABLE ops.fleet_order (
            order_id text PRIMARY KEY REFERENCES ops.delivery, units int NOT NULL CHECK(units BETWEEN 1 AND 1000),
            ready bigint NOT NULL, deadline bigint, vehicle text, override_driver text REFERENCES ops.driver);
        ALTER TABLE ops.delivery ADD COLUMN fleet_route uuid, ADD COLUMN stop_number int,
            ADD CONSTRAINT route_stop CHECK (
                (fleet_route IS NULL AND stop_number IS NULL) OR
                (fleet_route IS NOT NULL AND stop_number IS NOT NULL AND stop_number BETWEEN 1 AND 4)),
            ADD UNIQUE(fleet_route,stop_number);
        -- Unbatched orders retain distinct reservation identities. Only the same trip can share a driver.
        ALTER TABLE ops.delivery ADD CONSTRAINT exclusive_trip EXCLUDE USING gist
            (driver_id WITH =, (coalesce('trip:'||fleet_route::text,'single:'||id)) WITH <>)
            WHERE (status IN ('offered','assigned','picked_up'));
        DROP INDEX ops.driver_reservation;
        CREATE INDEX active_trip ON ops.delivery(driver_id) WHERE status IN ('offered','assigned','picked_up');
        DO $$ DECLARE t text; BEGIN
            FOREACH t IN ARRAY ARRAY['fleet_order','fleet_driver','fleet_hub'] LOOP
                EXECUTE format('CREATE TRIGGER guard_write BEFORE INSERT OR UPDATE OR DELETE OR TRUNCATE
                    ON ops.%I FOR EACH STATEMENT EXECUTE FUNCTION ops.guard_write()',t);
            END LOOP;
        END $$;
        """);

    protected override void Down(MigrationBuilder migrationBuilder) =>
        throw new NotSupportedException("Preserve reservations and use the fenced restore procedure.");
}
