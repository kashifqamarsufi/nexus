using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

namespace Nexus.Operational;

public sealed class OperationsDb(DbContextOptions<OperationsDb> options) : DbContext(options) { }

[DbContext(typeof(OperationsDb))]
[Migration("202612090001_Initial")]
public sealed class Initial : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        using var file = typeof(Initial).Assembly.GetManifestResourceStream("Nexus.Operational.Migrations.initial.sql")
            ?? throw new InvalidOperationException("Migration resource unavailable");
        using var reader = new StreamReader(file);
        migrationBuilder.Sql(reader.ReadToEnd());
    }

    protected override void Down(MigrationBuilder migrationBuilder) =>
        throw new NotSupportedException("Restore into a separate database. Preserve this database and reconcile subsequent writes before switching.");
}
