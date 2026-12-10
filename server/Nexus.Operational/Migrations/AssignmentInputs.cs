using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

namespace Nexus.Operational;

[DbContext(typeof(OperationsDb))]
[Migration("202612100002_AssignmentInputs")]
public sealed class AssignmentInputs : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder) => migrationBuilder.Sql("""
        ALTER TABLE ops.driver ADD COLUMN performance_score double precision NOT NULL DEFAULT 75,
            ADD COLUMN rating double precision NOT NULL DEFAULT 4.5;
        DO $$ BEGIN
            IF EXISTS (SELECT FROM ops.import_record WHERE source_table='drivers') THEN
                UPDATE ops.driver d SET performance_score=(r.original->>'performanceScore')::float8,
                    rating=(r.original->>'rating')::float8
                FROM ops.import_record r WHERE r.source_table='drivers' AND r.source_id=d.id;
            END IF;
        END $$;
        ALTER TABLE ops.outcome RENAME COLUMN delivered_at TO occurred_at;
        ALTER TABLE ops.outcome ADD COLUMN status text NOT NULL DEFAULT 'delivered'
            CHECK(status IN ('delivered','failed','cancelled'));
        ALTER TABLE ops.receipt ADD COLUMN status integer NOT NULL DEFAULT 200 CHECK(status IN (200,409));
        """);

    protected override void Down(MigrationBuilder migrationBuilder) =>
        throw new NotSupportedException("Use a verified restore and the rollback fence.");
}
