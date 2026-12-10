using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Nexus.Api.Controllers;
using Nexus.Api.Data;
using Nexus.Api.Models;

var password = Guid.NewGuid().ToString("N");
Environment.SetEnvironmentVariable("NEXUS_OPERATOR_PASSWORD", password);
Environment.SetEnvironmentVariable("NEXUS_READER_PASSWORD", password);
async Task CheckAccess(string role, string method, int expected, string? origin = null)
{
    var context = new Microsoft.AspNetCore.Http.DefaultHttpContext();
    context.Request.Scheme = "https";
    context.Request.Host = new Microsoft.AspNetCore.Http.HostString("fixture.invalid");
    context.Request.Method = method;
    var credential = Convert.ToBase64String(System.Text.Encoding.UTF8.GetBytes($"{role}:{password}"));
    context.Request.Headers.Authorization = $"Basic {credential}";
    if (origin != null) context.Request.Headers.Origin = origin;
    await Nexus.Api.Services.ApiAccess.Invoke(context, () => Task.CompletedTask);
    if (context.Response.StatusCode != expected) throw new Exception($"Unexpected access result for {role} {method}");
}
await CheckAccess("unknown", "GET", 401);
await CheckAccess("reader", "GET", 200);
await CheckAccess("reader", "POST", 403);
await CheckAccess("operator", "POST", 403, "https://other.invalid");
await CheckAccess("operator", "POST", 200, "https://fixture.invalid");
var options = new DbContextOptionsBuilder<NexusDbContext>();
var fixture = "NexusTest_" + Guid.NewGuid().ToString("N");
var sqlServer = args.Contains("--localdb");
var exportIndex = Array.IndexOf(args, "--export-fixture");
if (exportIndex >= 0 && (!sqlServer || exportIndex + 1 >= args.Length))
    throw new ArgumentException("--export-fixture requires --localdb and a new snapshot path");
if (sqlServer)
    options.UseSqlServer($@"Server=(localdb)\MSSQLLocalDB;Database={fixture};Integrated Security=true;TrustServerCertificate=true");
else
    options.UseSqlite($"Data Source={Path.Combine(Path.GetTempPath(), fixture + ".db")}");
await using var db = new NexusDbContext(options.Options);
await db.Database.EnsureCreatedAsync();
try
{
    var parityIndex=Array.IndexOf(args,"--policy-fixtures");
    if (parityIndex>=0)
        await AssignmentParity.Verify(db,args[parityIndex+1],args[parityIndex+2]);
    db.Warehouses.Add(new Warehouse { Id="w", Name="Fixture", Lat=0, Lng=0 });
    db.Drivers.Add(new Driver { Id="d", DriverCode="d", Name="Fixture", Status="idle", Lat=0, Lng=0, LastPingAt=DateTime.UtcNow });
    foreach (var id in new[]{"a","b"})
        db.Orders.Add(new Order { Id=id, OrderCode=id, VendorName="Fixture", CustomerAddress="Fixture", CustomerLat=0, CustomerLng=1, PickupWarehouseId="w" });
    await db.SaveChangesAsync();
    if (exportIndex >= 0)
    {
        db.Orders.Add(new Order { Id="history", OrderCode="history", VendorName="Fixture", CustomerAddress="Test address",
            PickupWarehouseId="w", DriverId="d", CustomerLat=-12.5, CustomerLng=44.25, Status="delivered",
            CreatedAt=new DateTime(2025,1,2,2,0,0,DateTimeKind.Utc), ActualDeliveryAt=new DateTime(2025,1,2,3,4,5,DateTimeKind.Utc) });
        await db.SaveChangesAsync();
        await LegacySnapshot.Export(db.Database.GetDbConnection(), args[exportIndex + 1], "fixture");
    }
    async Task<IActionResult> Assign(string id)
    {
        await using var connection = new NexusDbContext(options.Options);
        return await new AssignController(connection).Post(new(id, null));
    }
    var results = await Task.WhenAll(Task.Run(()=>Assign("a")), Task.Run(()=>Assign("b")));
    if (results.Count(r=>r is OkObjectResult)!=1 || results.Count(r=>r is ConflictObjectResult)!=1)
        throw new Exception("Expected one committed reservation and one conflict");
    var winner = await db.Orders.AsNoTracking().SingleAsync(o=>o.DriverId=="d" && (o.Id=="a" || o.Id=="b"));
    if (winner.BaseEtaMinutes!=223 || await Assign(winner.Id) is not OkObjectResult)
        throw new Exception("ETA or replay mismatch");
    async Task<IActionResult> Complete(string id)
    {
        await using var connection = new NexusDbContext(options.Options);
        return await new SimulateController(connection).Post(new("complete_delivery", id));
    }
    var pending = winner.Id == "a" ? "b" : "a";
    if (await Complete(pending) is not ConflictObjectResult)
        throw new Exception("Pending order completed");
    if (await Complete(winner.Id) is not OkObjectResult || await Complete(winner.Id) is not OkObjectResult)
        throw new Exception("Completion or replay failed");
    var released = await db.Drivers.AsNoTracking().SingleAsync();
    if (released.Status != "idle" || released.TotalDeliveries != 1 || released.SuccessfulDeliveries != 1)
        throw new Exception("Completion counters or released reservation incorrect");
    if (await Assign(winner.Id) is not ConflictObjectResult) throw new Exception("Terminal order reassigned");
    var trigger = sqlServer
        ? "CREATE TRIGGER fail_assignment ON orders AFTER UPDATE AS BEGIN THROW 51000, 'fixture failure', 1; END"
        : "CREATE TRIGGER fail_assignment BEFORE UPDATE ON orders BEGIN SELECT RAISE(ABORT, 'fixture failure'); END";
    await db.Database.ExecuteSqlRawAsync(trigger);
    try
    {
        await Assign(pending);
        throw new Exception("Injected assignment failure was not observed");
    }
    catch (System.Data.Common.DbException error) when (error.Message.Contains("fixture failure")) { }
    if ((await db.Drivers.AsNoTracking().SingleAsync()).Status != "idle" ||
        (await db.Orders.AsNoTracking().SingleAsync(o => o.Id == pending)).Status != "pending")
        throw new Exception("Failed assignment did not roll back both records");
    Console.WriteLine($"PASS {db.Database.ProviderName}: independent connections, single reservation, zero coordinates, ETA, replay, terminal guard");
}
finally
{
    await db.Database.EnsureDeletedAsync();
}
