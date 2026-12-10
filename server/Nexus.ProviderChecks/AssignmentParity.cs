using System.Text.Json;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Nexus.Api.Controllers;
using Nexus.Api.Data;
using Nexus.Api.Models;

internal static class AssignmentParity
{
    private sealed record Candidate(string Id, double? Lng, double Performance=75, double Rating=4.5,
        int Age=5, string Status="idle", bool Active=true);
    private sealed record Scenario(string Case, Candidate[] Drivers, string? Expected, string? Manual=null,
        double? Destination=1, bool WarehouseActive=true, double? CanonicalScore=null);

    public static async Task Verify(NexusDbContext db, string fixtures, string reference)
    {
        var cases=JsonSerializer.Deserialize<Scenario[]>(await File.ReadAllTextAsync(fixtures),
            new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
        using var expected=JsonDocument.Parse(await File.ReadAllTextAsync(reference));
        foreach (var scenario in cases)
        {
            db.Warehouses.Add(new Warehouse {Id="w", Name="Fixture", IsActive=scenario.WarehouseActive});
            foreach (var c in scenario.Drivers)
                db.Drivers.Add(new Driver {Id=c.Id, DriverCode=c.Id, Name=c.Id, VehicleType="motorcycle",
                    Lat=c.Lng.HasValue?0:null, Lng=c.Lng, PerformanceScore=c.Performance, Rating=c.Rating,
                    Status=c.Status, IsActive=c.Active, LastPingAt=DateTime.UtcNow.AddSeconds(-c.Age)});
            db.Orders.Add(new Order {Id="o", OrderCode="o", VendorName="Fixture", CustomerAddress="Fixture",
                PickupWarehouseId="w", CustomerLat=scenario.Destination.HasValue?0:null, CustomerLng=scenario.Destination});
            await db.SaveChangesAsync();
            db.ChangeTracker.Clear();
            var result=await new AssignController(db).Post(new("o",scenario.Manual));
            var order=await db.Orders.AsNoTracking().SingleAsync();
            if (order.DriverId!=scenario.Expected || order.Status!=(scenario.Expected==null?"pending":"assigned"))
                throw new InvalidOperationException($"Legacy reservation differs for {scenario.Case}");
            if (result is OkObjectResult ok && scenario.Expected!=null)
            {
                var actual=JsonSerializer.SerializeToElement(ok.Value, new JsonSerializerOptions {
                    ReferenceHandler=System.Text.Json.Serialization.ReferenceHandler.IgnoreCycles }).GetProperty("assignment");
                var baseline=expected.RootElement.GetProperty(scenario.Case);
                if (actual.GetProperty("baseEta").GetInt32()!=baseline.GetProperty("eta").GetInt32() ||
                    actual.GetProperty("score").GetDouble()!=(scenario.CanonicalScore??baseline.GetProperty("score").GetDouble()))
                    throw new InvalidOperationException($"Legacy ETA or score differs for {scenario.Case}");
                foreach (var field in baseline.GetProperty("breakdown").EnumerateObject())
                    if (Math.Abs(actual.GetProperty("breakdown").GetProperty(field.Name).GetDouble()-field.Value.GetDouble())>1e-9)
                        throw new InvalidOperationException($"Legacy factor differs for {scenario.Case}");
            }
            else if (scenario.Expected!=null || result is not ConflictObjectResult)
                throw new InvalidOperationException($"Unexpected legacy response for {scenario.Case}");
            await db.Orders.ExecuteDeleteAsync();
            await db.Drivers.ExecuteDeleteAsync();
            await db.Warehouses.ExecuteDeleteAsync();
        }
        Console.WriteLine($"PASS {db.Database.ProviderName} {cases.Length} legacy policy parity cases");
    }
}
