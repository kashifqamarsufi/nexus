using System.Text.Json;

namespace Nexus.Operational;

public record Trip(string Driver, string Hub, string[] Orders);
public record Proposal(Trip[] Routes);

internal static class FleetService
{
    public static async Task<string> Commit(Store db, Actor actor, Guid key, Proposal proposal)
    {
        if (db.Clock == null || proposal.Routes is not { Length: >0 and <=32 })
            throw new ApiError(400,"Expected a bounded simulation proposal");
        var results = new List<JsonElement>();
        var drivers = new HashSet<string>(StringComparer.Ordinal);
        var orders = new HashSet<string>(StringComparer.Ordinal);
        foreach (var trip in proposal.Routes) {
            if (trip == null || trip.Orders is not { Length: >0 and <=4 } ||
                !drivers.Add(trip.Driver) || trip.Orders.Any(id=>string.IsNullOrEmpty(id) || !orders.Add(id)))
                throw new ApiError(409,"Duplicate or oversized trip");
            // Rebuild the route from authoritative positions, shift, readiness and inventory.
            // No cost, timing, capacity or eligibility supplied by the solver is trusted.
            var reserved = await db.Value("""
                WITH stops AS (
                    SELECT f.*, s.seq, v.capacity,v.shift_end,d.vehicle AS mode,w.point AS hub,
                        o.destination,d.point AS origin,
                        lag(o.destination,1,w.point) OVER (ORDER BY s.seq) AS previous
                    FROM unnest($1::text[]) WITH ORDINALITY s(id,seq)
                    JOIN ops.delivery o ON o.id=s.id AND o.status='pending'
                    JOIN ops.fleet_order f ON f.order_id=o.id
                    JOIN ops.driver d ON d.id=$2 AND d.active AND d.status='idle' AND d.point IS NOT NULL
                    JOIN ops.fleet_driver v ON v.driver_id=d.id
                    JOIN ops.warehouse w ON w.id=$3 AND w.active
                    WHERE o.destination IS NOT NULL AND (f.vehicle IS NULL OR f.vehicle=d.vehicle)
                      AND (f.override_driver IS NULL OR f.override_driver=d.id)
                      AND (f.override_driver IS NOT NULL OR (SELECT automatic_dispatch FROM ops.deployment))
                ), times AS (
                    SELECT *, greatest(max(ready) OVER (),$4::bigint+ceil(ST_Distance(origin,hub)*0.12))
                        + sum(120+ceil(ST_Distance(previous,destination)*0.12)) OVER (ORDER BY seq) AS finish
                    FROM stops
                ), totals AS (
                    SELECT sum(units)::int AS needed FROM times
                    HAVING count(*)=cardinality($1) AND sum(units)<=min(capacity)
                        AND bool_and(finish<=shift_end AND (deadline IS NULL OR finish<=deadline))
                )
                UPDATE ops.fleet_hub h SET stock=stock-t.needed FROM totals t
                WHERE h.warehouse_id=$3 AND h.stock>=t.needed RETURNING h.stock
                """,trip.Orders,trip.Driver,trip.Hub,db.Clock.Value.ToUnixTimeSeconds());
            if (reserved == null) throw new ApiError(409,"Infeasible trip");
            var group = Guid.NewGuid();
            for (var i=0; i<trip.Orders.Length; i++) {
                var id=trip.Orders[i];
                await db.Value("UPDATE ops.delivery SET warehouse_id=$2,fleet_route=$3,stop_number=$4 WHERE id=$1",
                    id,trip.Hub,group,i+1);
            }
            foreach (var id in trip.Orders) {
                var response=await DispatchService.Assign(db,actor,key,id,new Dispatch(trip.Driver),group);
                results.Add(JsonSerializer.Deserialize<JsonElement>(response));
            }
        }
        return JsonSerializer.Serialize(new {offers=results});
    }
}
