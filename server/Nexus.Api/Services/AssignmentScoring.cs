using Nexus.Api.Models;

namespace Nexus.Api.Services;

public static class AssignmentScoring
{
    public static double CalculateDistance(double lat1, double lng1, double lat2, double lng2) =>
        Operational.WeightedAssignment.CalculateDistance(lat1, lng1, lat2, lng2);

    public static (double Score, Dictionary<string, double> Breakdown) CalculateDriverScore(
        Driver driver, Order order, Warehouse warehouse) =>
        Operational.WeightedAssignment.Score(driver.Lat, driver.Lng, warehouse.Lat, warehouse.Lng,
            driver.PerformanceScore, driver.Rating, driver.VehicleType, driver.TotalDeliveries);
    public static string DistrictFromAddress(string address)
    {
        const string suffix = " District";
        var idx = address.IndexOf(suffix, StringComparison.Ordinal);
        if (idx > 0) return address[..idx];
        return "Riyadh";
    }
}
