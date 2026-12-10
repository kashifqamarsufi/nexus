namespace Nexus.Operational;

public static class Reads
{
    private const string Drivers = """
        SELECT id,code AS "driverCode",name,vehicle AS "vehicleType",status,active AS "isActive",
        ST_X(point::geometry) AS lng,ST_Y(point::geometry) AS lat,last_ping AS "lastPingAt",speed,heading,
        total AS "totalDeliveries",successful AS "successfulDeliveries",warehouse_id AS "homeWarehouseId",
        performance_score AS "performanceScore",rating FROM ops.driver
        """;
    public const string NearbyDrivers = Drivers + " WHERE ST_DWithin(point,ops.point($3,$4),$5) ORDER BY code,id";
    public static readonly IReadOnlyDictionary<string,string> Queries = new Dictionary<string,string> {
        ["warehouses"] = """
            SELECT id,name,city,active AS "isActive",ST_X(point::geometry) AS lng,ST_Y(point::geometry) AS lat,
            (SELECT count(*) FROM ops.delivery o WHERE o.warehouse_id=w.id AND status='pending') AS "queueDepth"
            FROM ops.warehouse w ORDER BY name,id
            """,
        ["drivers"] = Drivers + " ORDER BY code,id",
        ["orders"] = """
            SELECT id,code AS "orderCode",vendor AS "vendorName",address AS "customerAddress",status,priority,
            warehouse_id AS "pickupWarehouseId",driver_id AS "driverId",ST_X(destination::geometry) AS "customerLng",
            ST_Y(destination::geometry) AS "customerLat",eta_minutes AS "baseEtaMinutes",created_at AS "createdAt",updated_at AS "updatedAt"
            FROM ops.delivery ORDER BY created_at DESC,id
            """,
        ["alerts"] = """
            SELECT id,type,severity,message,action AS "recommendedAction",order_id AS "orderId",driver_id AS "driverId",
            resolved AS "isResolved", created_at AS "createdAt" FROM ops.alert ORDER BY created_at DESC,id
            """
    };
    public const string Kpis = """
        WITH orders AS (SELECT *, (created_at AT TIME ZONE timezone)::date=(now() AT TIME ZONE timezone)::date AS today
            FROM ops.delivery CROSS JOIN ops.deployment)
        SELECT jsonb_build_object('dailyLoad',count(*) FILTER(WHERE today),
            'fleetSuccessRate',round(100.0*count(*) FILTER(WHERE today AND status='delivered')/nullif(count(*) FILTER(WHERE today),0),1),
            'missedRevenue',null,'activeDrivers',(SELECT count(*) FROM ops.driver WHERE active AND status!='offline'),
            'totalDrivers',(SELECT count(*) FROM ops.driver),'activeOrders',count(*) FILTER(WHERE status IN ('offered','assigned','picked_up')),
            'pendingOrders',count(*) FILTER(WHERE status='pending'),'successfulToday',count(*) FILTER(WHERE today AND status='delivered'),
            'unresolvedAlerts',(SELECT count(*) FROM ops.alert WHERE NOT resolved))::text FROM orders
        """;
}
