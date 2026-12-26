using System.Text.Json;

namespace Nexus.Operational;

public static class DispatchService
{
    private sealed record Candidate(string Id, string Code, string Name, string Vehicle, int Total, double Rating,
        double Performance, double Lat, double Lng, string Warehouse, string Pickup, double WarehouseLat,
        double WarehouseLng, double CustomerLat, double CustomerLng);

    public static async Task<string> Create(Store db, Actor actor, Guid key, NewOrder order)
    {
        if (new[]{order.OrderCode,order.VendorName,order.CustomerAddress,order.PickupWarehouseId}.Any(string.IsNullOrWhiteSpace))
            throw new ApiError(400,"Order code, vendor, address and warehouse are required");
        var id = Guid.NewGuid().ToString("N");
        var result = await db.Value("""
            INSERT INTO ops.delivery(id,code,vendor,address,warehouse_id,destination,priority,status,created_at,updated_at)
            VALUES($1,$2,$3,$4,$5,ops.point($6,$7),$8,'pending',now(),now())
            RETURNING jsonb_build_object('id',id,'orderCode',code,'status',status)::text
            """,id,order.OrderCode,order.VendorName,order.CustomerAddress,order.PickupWarehouseId,order.CustomerLng,order.CustomerLat,order.Priority);
        await db.Emit("order",id,"created",actor,key,result!);
        return result!;
    }

    internal static async Task ReportBlocked(Store db, Actor actor, Guid key, string id, string reason)
    {
        // The deployment lock serializes this check with dispatch and alert resolution.
        var alert = await db.Value("""
            INSERT INTO ops.alert(id,type,severity,message,action,order_id,resolved,created_at,updated_at)
            SELECT $1,'dispatch_blocked','high',$2,'Check availability and GPS, then retry or assign an eligible driver manually.',
                $3,false,now(),now()
            WHERE NOT EXISTS (SELECT FROM ops.alert WHERE order_id=$3 AND type='dispatch_blocked' AND NOT resolved)
            RETURNING id
            """,Guid.NewGuid().ToString(),reason,id);
        if (alert != null)
            await db.Emit("alert",alert,"dispatch_blocked",actor,key,JsonSerializer.Serialize(new {orderId=id,reason}));
    }

    private static async Task ResolveBlocked(Store db, Actor actor, Guid key, string id)
    {
        var alert = await db.Value("""
            UPDATE ops.alert SET resolved=true,updated_at=now()
            WHERE order_id=$1 AND type='dispatch_blocked' AND NOT resolved RETURNING id
            """,id);
        if (alert != null) await db.Emit("alert",alert,"resolved",actor,key,"{}");
    }

    public static async Task<string> Assign(Store db, Actor actor, Guid key, string id, Dispatch choice, Guid? trip=null)
    {
        var status = await db.Value("SELECT status FROM ops.delivery WHERE id=$1",id);
        if (status == null) throw new ApiError(404,"Order unavailable");
        if (status != "pending") throw new ApiError(409,"Order is no longer pending");
        if (trip == null && await db.Value("SELECT 1 FROM ops.fleet_order WHERE order_id=$1",id) != null)
            throw new ApiError(409,"Fleet constraints required");
        if (choice.DriverId == null && await db.Value("SELECT 1 FROM ops.deployment WHERE automatic_dispatch") == null)
            throw new ApiError(409,"Automatic dispatch paused",id);
        var candidateRows = await db.Value("""
            SELECT coalesce(jsonb_agg(to_jsonb(c)), '[]')::text FROM (
                SELECT d.id, d.code, d.name, d.vehicle, d.total, d.rating, d.performance_score AS performance,
                    ST_X(d.point::geometry) AS lng, ST_Y(d.point::geometry) AS lat,
                    w.id AS warehouse, w.name AS pickup,
                    ST_X(w.point::geometry) AS "warehouseLng", ST_Y(w.point::geometry) AS "warehouseLat",
                    ST_X(o.destination::geometry) AS "customerLng", ST_Y(o.destination::geometry) AS "customerLat"
                FROM ops.delivery o JOIN ops.warehouse w ON w.id=o.warehouse_id
                JOIN ops.driver d ON d.active AND d.point IS NOT NULL AND (d.status='idle' OR
                    (d.status='at_pickup' AND EXISTS (SELECT FROM ops.delivery a WHERE a.fleet_route=$4::uuid
                        AND a.status='offered' AND a.driver_id=d.id)))
                WHERE o.id=$1 AND o.driver_id IS NULL AND w.active AND o.destination IS NOT NULL
                    AND d.last_ping BETWEEN coalesce($3::timestamptz,now())-interval '5 minutes' AND coalesce($3,now())
                    AND ($2::text IS NULL OR d.id=$2)
            ) c
            """,id,choice.DriverId,db.Clock,trip);
        var drivers = JsonSerializer.Deserialize<Candidate[]>(candidateRows!, Store.Json)!;
        var ranked = drivers.Select(d => {
            var rating = WeightedAssignment.Score(d.Lat, d.Lng, d.WarehouseLat, d.WarehouseLng,
                d.Performance, d.Rating, d.Vehicle, d.Total);
            return new { Driver = d, rating.Score, rating.Breakdown };
        }).OrderByDescending(c => c.Score).ThenBy(c => c.Driver.Id, StringComparer.Ordinal).ToArray();
        if (ranked.Length == 0) throw new ApiError(409,"No eligible driver",id);
        var best = ranked[0];
        var selected = best.Driver;
        var driver = selected.Id;
        var km = WeightedAssignment.CalculateDistance(selected.Lat, selected.Lng, selected.WarehouseLat, selected.WarehouseLng)
            + WeightedAssignment.CalculateDistance(selected.WarehouseLat, selected.WarehouseLng, selected.CustomerLat, selected.CustomerLng);
        var minutes = (int)Math.Ceiling(km * 60 / 30);
        var candidates = JsonSerializer.Serialize(ranked.Select(c => new { c.Driver.Id, c.Score, c.Breakdown }), Store.Json);
        var decision = Guid.NewGuid();
        await db.Value("UPDATE ops.driver SET status='at_pickup',updated_at=now() WHERE id=$1",driver);
        await db.Value("UPDATE ops.delivery SET status='offered',driver_id=$2,eta_minutes=$3,assigned_at=now(),updated_at=now() WHERE id=$1",id,driver,minutes);
        await db.Value("INSERT INTO ops.decision VALUES($1,$2,$3,$4,$5::jsonb,$6,$7,now())",
            decision,id,driver,actor.Name,candidates,trip != null ? "fleet-v1" :
                choice.DriverId == null ? "legacy-weighted-v1" : "manual-eligible-v1",minutes);
        await db.Value("INSERT INTO ops.offer VALUES($1,coalesce($2::timestamptz,now())+interval '2 minutes','open')",decision,db.Clock);
        var result = JsonSerializer.Serialize(new {success=true,orderId=id,status="offered",assignment=new {
            id=decision, driverId=driver, driverCode=selected.Code,driverName=selected.Name,
            warehouseId=selected.Warehouse,warehouseName=selected.Pickup,baseEta=minutes, score=best.Score, breakdown=best.Breakdown,
            mlEta=(int?)null,etaSource="straight_line_30_kmh",isBatched=trip != null &&
                await db.Value("SELECT 1 FROM ops.delivery WHERE fleet_route=$1 AND id<>$2",trip,id)!=null,
            timestamp=DateTimeOffset.UtcNow
        }},Store.Json);
        await db.Emit("order",id,"offered",actor,key,result);
        await ResolveBlocked(db,actor,key,id);
        return result;
    }

    public static async Task<string> Move(Store db, Actor actor, Guid key,string id,string action)
    {
        var state = await db.Value("SELECT status FROM ops.delivery WHERE id=$1",id) ?? throw new ApiError(404,"Order unavailable");
        var driver = await db.Value("SELECT driver_id FROM ops.delivery WHERE id=$1",id);
        if (actor.Role=="driver" && actor.DriverId!=driver) throw new ApiError(403,"Reservation belongs to another driver");
        var next = (state,action) switch {
            ("offered","accept") => "assigned", ("offered","reject" or "expire") => "pending",
            ("assigned","pickup") => "picked_up", ("picked_up","complete") => "delivered",
            ("pending" or "offered" or "assigned","cancel") when actor.Role=="operator" => "cancelled",
            ("assigned" or "picked_up","fail") => "failed", _ => throw new ApiError(409,"Invalid lifecycle transition")
        };
        if (state=="offered") {
            var offerState = action switch {"accept"=>"accepted","reject"=>"rejected","expire"=>"expired",_=>"cancelled"};
            var updated = await db.Value("""
                UPDATE ops.offer f SET state=$2 FROM ops.decision d WHERE f.id=d.id AND d.order_id=$1 AND f.state='open'
                AND ($3!='accept' OR f.expires_at>coalesce($4::timestamptz,now()))
                AND ($3!='expire' OR f.expires_at<=coalesce($4::timestamptz,now())) RETURNING f.id
                """,id,offerState,action,db.Clock);
            if (updated==null) throw new ApiError(409,"Offer expiry or ownership conflict");
        }
        if (action=="pickup" && await db.Value("""
            SELECT 1 FROM ops.fleet_order WHERE order_id=$1 AND ready>$2
            """,id,db.Clock?.ToUnixTimeSeconds()) != null)
            throw new ApiError(409,"Pickup not ready");
        if (action=="complete" && await db.Value("""
            SELECT 1 FROM ops.delivery a JOIN ops.delivery b ON b.fleet_route=a.fleet_route
            WHERE a.id=$1 AND (b.status IN ('offered','assigned') OR b.status='picked_up' AND b.stop_number<a.stop_number)
            """,id)!=null) throw new ApiError(409,"Trip sequence conflict");
        if (state is "offered" or "assigned" && next is "pending" or "cancelled" or "failed")
            await db.Value("""
                UPDATE ops.fleet_hub h SET stock=stock+f.units FROM ops.fleet_order f
                JOIN ops.delivery o ON o.id=f.order_id WHERE o.id=$1 AND o.fleet_route IS NOT NULL AND h.warehouse_id=o.warehouse_id
                """,id);
        await db.Value("""
            UPDATE ops.delivery SET status=$2,updated_at=now(),driver_id=CASE WHEN $2='pending' THEN NULL ELSE driver_id END,
                fleet_route=CASE WHEN $2='pending' THEN NULL ELSE fleet_route END,
                stop_number=CASE WHEN $2='pending' THEN NULL ELSE stop_number END,
                assigned_at=CASE WHEN $2='pending' THEN NULL ELSE assigned_at END,
                eta_minutes=CASE WHEN $2='pending' THEN NULL ELSE eta_minutes END,
                picked_up_at=CASE WHEN $2='picked_up' THEN now() ELSE picked_up_at END,
                delivered_at=CASE WHEN $2='delivered' THEN now() ELSE delivered_at END WHERE id=$1
            """,id,next);
        if (driver!=null) await db.Value("""
            UPDATE ops.driver SET status=CASE
                WHEN EXISTS (SELECT FROM ops.delivery WHERE driver_id=$1 AND status='picked_up') THEN 'delivering'
                WHEN EXISTS (SELECT FROM ops.delivery WHERE driver_id=$1 AND status IN ('assigned','offered')) THEN 'at_pickup'
                ELSE 'idle' END,
            total=total+CASE WHEN $2 IN ('delivered','failed') THEN 1 ELSE 0 END,
            successful=successful+CASE WHEN $2='delivered' THEN 1 ELSE 0 END,updated_at=now() WHERE id=$1
            """,driver,next);
        var result = JsonSerializer.Serialize(new {orderId=id,status=next,action});
        var eventId=await db.Emit("order",id,action,actor,key,result);
        if (next == "cancelled") await ResolveBlocked(db,actor,key,id);
        if (next is "delivered" or "failed" or "cancelled")
            await db.Value("INSERT INTO ops.outcome(order_id,event_id,actor,occurred_at,status) VALUES($1,$2,$3,now(),$4)",
                id,eventId,actor.Name,next);
        return result;
    }
}
