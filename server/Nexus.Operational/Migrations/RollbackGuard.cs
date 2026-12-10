using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

namespace Nexus.Operational;

[DbContext(typeof(OperationsDb))]
[Migration("202612100001_RollbackGuard")]
public sealed class RollbackGuard : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.Sql("""
            ALTER TABLE ops.import_baseline ADD COLUMN changed boolean NOT NULL DEFAULT true;
            ALTER TABLE ops.import_baseline ALTER COLUMN changed SET DEFAULT false;

            CREATE FUNCTION ops.guard_write() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                IF NOT EXISTS (SELECT 1 FROM ops.deployment WHERE writable FOR UPDATE) THEN
                    RAISE EXCEPTION 'Database fenced for rollback' USING ERRCODE='55000';
                END IF;
                UPDATE ops.import_baseline SET changed=true WHERE NOT changed;
                RETURN NULL;
            END $$;
            """);
        foreach (var table in new[] { "warehouse", "driver", "delivery", "alert", "receipt", "decision",
                     "offer", "event", "outcome", "location_observation", "import_record" })
            migrationBuilder.Sql($"""
                CREATE TRIGGER guard_write BEFORE INSERT OR UPDATE OR DELETE OR TRUNCATE ON ops.{table}
                FOR EACH STATEMENT EXECUTE FUNCTION ops.guard_write();
                """);
    }

    protected override void Down(MigrationBuilder migrationBuilder) =>
        throw new NotSupportedException("Preserve the canonical database and use the fenced rollback procedure.");
}
