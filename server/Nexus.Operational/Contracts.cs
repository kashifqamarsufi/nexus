using System.Text.Json.Serialization;

namespace Nexus.Operational;

public record NewOrder(string OrderCode, string VendorName, string CustomerAddress, string PickupWarehouseId,
    [property: JsonRequired] double CustomerLat, [property: JsonRequired] double CustomerLng, string Priority = "normal");
public record Dispatch(string? DriverId = null);
public record Shift([property: JsonRequired] bool OnDuty);
public record Transition(string Action);
public record Position(
    [property: JsonRequired] double Lng,
    [property: JsonRequired] double Lat,
    [property: JsonRequired] double Speed,
    [property: JsonRequired] double Heading,
    [property: JsonRequired] DateTimeOffset OccurredAt);
public record Actor(string Name, string Role, string? DriverId);
public sealed class ApiError(int status, string message, string? pendingOrderId = null) : Exception(message)
{
    public int Status { get; } = status;
    public string? PendingOrderId { get; } = pendingOrderId;
}
