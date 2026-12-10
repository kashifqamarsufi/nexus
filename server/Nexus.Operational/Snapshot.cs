using System.Text.Json;
using Npgsql;

namespace Nexus.Operational;

public static class Snapshot
{
    public static async Task Import(NpgsqlDataSource data,string path,string identity,string dataClass)
    {
        // Legacy snapshots at this stage are supported only on disposable synthetic deployments.
        using var file=File.OpenRead(path);
        using var snapshot=await JsonDocument.ParseAsync(file);
        var root=snapshot.RootElement;
        if(dataClass!="synthetic" || root.GetProperty("dataClass").GetString()!=dataClass ||
            root.GetProperty("operatorId").GetString()!=identity || root.GetProperty("version").GetInt32()!=1)
            throw new InvalidDataException("Snapshot identity or version mismatch");
        var tables=root.GetProperty("tables");
        var expected=new HashSet<string>{"warehouses","drivers","orders","alerts","heatmap_snapshots","settings"};
        switch(root.GetProperty("provider").GetString()) {
            case "sqlite": expected.UnionWith(new[]{"driver_pings","route_segments"});break;
            case "sqlserver": break;
            default: throw new InvalidDataException("Unknown snapshot provider");
        }
        if(!expected.SetEquals(tables.EnumerateObject().Select(t=>t.Name))) throw new InvalidDataException("Incomplete snapshot");
        await using var conn=await data.OpenConnectionAsync();
        await using var tx=await conn.BeginTransactionAsync();
        var db=new Store(conn,tx);
        await db.Value("SELECT singleton FROM ops.deployment FOR UPDATE");
        if(await db.Value("""
            SELECT 1 WHERE EXISTS(SELECT FROM ops.warehouse UNION ALL SELECT FROM ops.driver UNION ALL SELECT FROM ops.delivery
            UNION ALL SELECT FROM ops.alert UNION ALL SELECT FROM ops.import_record UNION ALL SELECT FROM ops.event
            UNION ALL SELECT FROM ops.import_baseline)
            """)!=null) throw new InvalidOperationException("Import requires a fresh target");
        foreach(var table in tables.EnumerateObject()) {
            foreach(var row in table.Value.EnumerateArray())
                await db.Value("INSERT INTO ops.import_record VALUES($1,$2,$3::jsonb)",table.Name,row.GetProperty("id").GetString(),row.GetRawText());
        }
        using var sql=typeof(Snapshot).Assembly.GetManifestResourceStream("Nexus.Operational.Migrations.import.sql")!;
        using var reader=new StreamReader(sql);
        await db.Value(await reader.ReadToEndAsync());
        foreach(var (legacy,canonical) in new[]{("drivers","driver"),("orders","delivery"),("alerts","alert"),("warehouses","warehouse")}) {
            var count=await db.Value($"SELECT count(*) FROM ops.{canonical}");
            if(count!=tables.GetProperty(legacy).GetArrayLength().ToString())
                throw new InvalidDataException("Import count mismatch");
        }
        await db.Value("INSERT INTO ops.import_baseline(singleton) VALUES(true)");
        await tx.CommitAsync();
    }

    public static async Task FenceRollback(NpgsqlDataSource data)
    {
        await using var conn=await data.OpenConnectionAsync();
        await using var tx=await conn.BeginTransactionAsync();
        var db=new Store(conn,tx);
        await db.Value("SELECT singleton FROM ops.deployment FOR UPDATE");
        if(await db.Value("SELECT 1 FROM ops.import_baseline WHERE NOT changed")==null ||
            await db.Value("SELECT 1 WHERE EXISTS(SELECT FROM ops.event) OR EXISTS(SELECT FROM ops.receipt)")!=null)
            throw new InvalidOperationException("Rollback refused. Preserve the canonical database and reconcile subsequent writes.");
        await db.Value("UPDATE ops.deployment SET writable=false");
        await tx.CommitAsync();
    }
}
