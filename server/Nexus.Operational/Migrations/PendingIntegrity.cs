using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

namespace Nexus.Operational;

[DbContext(typeof(OperationsDb))]
[Migration("202612240001_PendingIntegrity")]
public sealed class PendingIntegrity : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder) => migrationBuilder.Sql("""
        LOCK TABLE ops.delivery IN ACCESS EXCLUSIVE MODE;
        CREATE TABLE ops.pending_history AS
            SELECT id AS order_id, driver_id, assigned_at, eta_minutes, updated_at
            FROM ops.delivery WHERE status='pending'
                AND (driver_id IS NOT NULL OR assigned_at IS NOT NULL OR eta_minutes IS NOT NULL);
        CREATE TRIGGER preserve_history BEFORE INSERT OR UPDATE OR DELETE OR TRUNCATE ON ops.pending_history
            FOR EACH STATEMENT EXECUTE FUNCTION ops.immutable_event();
        DO $$ BEGIN
            IF EXISTS (SELECT FROM ops.pending_history) THEN
                UPDATE ops.delivery SET driver_id=NULL,assigned_at=NULL,eta_minutes=NULL
                WHERE id IN (SELECT order_id FROM ops.pending_history);
            END IF;
        END $$;
        ALTER TABLE ops.delivery ADD CONSTRAINT pending_unassigned CHECK
            (status <> 'pending' OR (driver_id IS NULL AND assigned_at IS NULL AND eta_minutes IS NULL));
        """);

    protected override void Down(MigrationBuilder migrationBuilder) =>
        throw new NotSupportedException("Use a verified restore and the rollback fence.");
}
