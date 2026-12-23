using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

namespace Nexus.Operational;

[DbContext(typeof(OperationsDb))]
[Migration("202612230001_DispatchSafeguards")]
public sealed class DispatchSafeguards : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder) => migrationBuilder.Sql("""
        ALTER TABLE ops.deployment ADD COLUMN automatic_dispatch boolean NOT NULL DEFAULT true;
        CREATE TRIGGER outcome_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON ops.outcome
            FOR EACH STATEMENT EXECUTE FUNCTION ops.immutable_event();
        CREATE TRIGGER event_no_truncate BEFORE TRUNCATE ON ops.event
            FOR EACH STATEMENT EXECUTE FUNCTION ops.immutable_event();
        """);

    protected override void Down(MigrationBuilder migrationBuilder) =>
        throw new NotSupportedException("Use a verified restore and the rollback fence.");
}
