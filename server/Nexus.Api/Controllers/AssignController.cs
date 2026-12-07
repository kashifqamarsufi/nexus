using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Nexus.Api.Data;
using Nexus.Api.Models;
using Nexus.Api.Services;

namespace Nexus.Api.Controllers;

[ApiController]
[Route("api/assign")]
public class AssignController(NexusDbContext db) : ControllerBase
{
    public record AssignRequest(string? OrderId, string? DriverId);

    [HttpPost]
    public async Task<IActionResult> Post([FromBody] AssignRequest body)
    {
        if (string.IsNullOrEmpty(body.OrderId))
            return BadRequest(new { error = "Missing orderId" });

        await using var transaction = await db.Database.BeginTransactionAsync();
        var order = await db.Orders.AsNoTracking().Include(o => o.Driver).Include(o => o.PickupWarehouse)
            .SingleOrDefaultAsync(o => o.Id == body.OrderId);
        if (order == null) return NotFound(new { error = "Unknown order" });
        if (order.Status == "assigned" && order.DriverId != null && (body.DriverId == null || body.DriverId == order.DriverId))
            return Ok(new { success = true, order, replayed = true });
        if (order.Status != "pending" || order.DriverId != null) return Conflict(new { error = "Order is no longer pending" });

        var warehouse = order.PickupWarehouse;
        if (!warehouse.IsActive || !ValidPoint(warehouse.Lat, warehouse.Lng) || !ValidPoint(order.CustomerLat, order.CustomerLng))
            return Conflict(new { error = "Pickup or delivery location unavailable" });

        var now = DateTime.UtcNow;
        var cutoff = now.AddMinutes(-5);
        var candidates = await db.Drivers.AsNoTracking().Where(d => d.Status == "idle" && d.IsActive &&
            d.LastPingAt >= cutoff && d.LastPingAt <= now && (body.DriverId == null || d.Id == body.DriverId)).ToListAsync();
        var best = candidates.Where(d => ValidPoint(d.Lat, d.Lng))
            .Select(d => new { Driver = d, Result = AssignmentScoring.CalculateDriverScore(d, order, warehouse) })
            .OrderByDescending(x => x.Result.Score).ThenBy(x => x.Driver.Id, StringComparer.Ordinal).FirstOrDefault();
        if (best == null) return Conflict(new { error = "No eligible driver" });

        var driver = best.Driver;
        var reserved = await db.Drivers.Where(d => d.Id == driver.Id && d.IsActive && d.Status == "idle" && d.LastPingAt == driver.LastPingAt)
            .ExecuteUpdateAsync(set => set.SetProperty(d => d.Status, "at_pickup").SetProperty(d => d.UpdatedAt, now));
        if (reserved != 1) return Conflict(new { error = "Driver reservation conflict" });
        var km = AssignmentScoring.CalculateDistance(driver.Lat!.Value, driver.Lng!.Value, warehouse.Lat, warehouse.Lng)
            + AssignmentScoring.CalculateDistance(warehouse.Lat, warehouse.Lng, order.CustomerLat!.Value, order.CustomerLng!.Value);
        var minutes = (int)Math.Ceiling(km * 60 / 30);
        var assigned = await db.Orders.Where(o => o.Id == order.Id && o.Status == "pending" && o.DriverId == null)
            .ExecuteUpdateAsync(set => set.SetProperty(o => o.DriverId, driver.Id).SetProperty(o => o.Status, "assigned")
                .SetProperty(o => o.AssignedAt, now).SetProperty(o => o.BaseEtaMinutes, minutes)
                .SetProperty(o => o.MlEtaMinutes, (int?)null).SetProperty(o => o.UpdatedAt, now));
        if (assigned != 1) return Conflict(new { error = "Order reservation conflict" });
        var committed = await db.Orders.AsNoTracking().Include(o => o.Driver).Include(o => o.PickupWarehouse).SingleAsync(o => o.Id == order.Id);
        await transaction.CommitAsync();
        return Ok(new { success = true, order = committed, assignment = new {
            id = order.Id, driverCode = driver.DriverCode, driverName = driver.Name, warehouseId = warehouse.Id,
            warehouseName = warehouse.Name, score = best.Result.Score, breakdown = best.Result.Breakdown,
            district = AssignmentScoring.DistrictFromAddress(order.CustomerAddress), baseEta = minutes, mlEta = (int?)null,
            etaSource = "straight_line_30_kmh", isBatched = false, timestamp = now.ToString("o")
        }});
    }

    private static bool ValidPoint(double? lat, double? lng) => lat is >= -90 and <= 90 && lng is >= -180 and <= 180;
}
