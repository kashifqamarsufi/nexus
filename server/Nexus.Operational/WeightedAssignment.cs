namespace Nexus.Operational;

public static class WeightedAssignment
{
    public static double CalculateDistance(double lat1, double lng1, double lat2, double lng2)
    {
        const double R = 6371;
        var dLat = (lat2 - lat1) * Math.PI / 180;
        var dLng = (lng2 - lng1) * Math.PI / 180;
        var a = Math.Sin(dLat / 2) * Math.Sin(dLat / 2) +
                Math.Cos(lat1 * Math.PI / 180) * Math.Cos(lat2 * Math.PI / 180) *
                Math.Sin(dLng / 2) * Math.Sin(dLng / 2);
        var c = 2 * Math.Asin(Math.Sqrt(Math.Clamp(a, 0, 1)));
        return R * c;
    }

    public static (double Score, Dictionary<string, double> Breakdown) Score(
        double? lat, double? lng, double warehouseLat, double warehouseLng,
        double performance, double rating, string vehicle, int deliveries)
    {
        var breakdown = new Dictionary<string, double>();
        double score = 0;

        if (lat is { } dLat && lng is { } dLng)
        {
            var distanceToPickup = CalculateDistance(dLat, dLng, warehouseLat, warehouseLng);
            var distanceScore = Math.Max(0, 100 - distanceToPickup * 5);
            breakdown["distance"] = distanceScore * 0.35;
            score += breakdown["distance"];
        }
        else breakdown["distance"] = 0;

        breakdown["performance"] = performance * 0.25;
        score += breakdown["performance"];

        breakdown["rating"] = rating * 20 * 0.2;
        score += breakdown["rating"];

        var vehicleBonus = vehicle == "motorcycle" ? 100 : vehicle == "car" ? 80 : 60;
        breakdown["vehicle"] = vehicleBonus * 0.1;
        score += breakdown["vehicle"];

        var experienceScore = Math.Min(100, deliveries / 10.0);
        breakdown["experience"] = experienceScore * 0.1;
        score += breakdown["experience"];

        // The verified controller ranks this two-decimal score, then compares IDs ordinally.
        return (Math.Round(score * 100, MidpointRounding.ToEven) / 100, breakdown);
    }

}
