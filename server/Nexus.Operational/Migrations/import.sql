-- Run inside the import transaction after archiving every source row.
INSERT INTO ops.warehouse
SELECT source_id,original->>'name',original->>'city',(original->>'isActive')::boolean,
 ops.point((original->>'lng')::float8,(original->>'lat')::float8),
 (original->>'createdAt')::timestamptz,(original->>'updatedAt')::timestamptz
FROM ops.import_record WHERE source_table='warehouses';
INSERT INTO ops.driver
SELECT source_id,original->>'driverCode',original->>'name',original->>'vehicleType',(original->>'isActive')::boolean,
 original->>'status',original->>'homeWarehouseId',ops.point((original->>'lng')::float8,(original->>'lat')::float8),
 (original->>'lastPingAt')::timestamptz,(original->>'speed')::float8,(original->>'heading')::float8,
 (original->>'totalDeliveries')::integer,(original->>'successfulDeliveries')::integer,
 (original->>'createdAt')::timestamptz,(original->>'updatedAt')::timestamptz,
 (original->>'performanceScore')::float8,(original->>'rating')::float8
FROM ops.import_record WHERE source_table='drivers';
INSERT INTO ops.delivery
SELECT source_id,original->>'orderCode',original->>'vendorName',original->>'customerAddress',
 original->>'pickupWarehouseId',CASE WHEN original->>'status'<>'pending' THEN original->>'driverId' END,
 ops.point((original->>'customerLng')::float8,(original->>'customerLat')::float8),
 original->>'priority',original->>'status',
 CASE WHEN original->>'status'<>'pending' THEN (original->>'baseEtaMinutes')::integer END,
 CASE WHEN original->>'status'<>'pending' THEN (original->>'assignedAt')::timestamptz END,
 (original->>'pickedUpAt')::timestamptz,(original->>'actualDeliveryAt')::timestamptz,
 (original->>'createdAt')::timestamptz,(original->>'updatedAt')::timestamptz
FROM ops.import_record WHERE source_table='orders';
INSERT INTO ops.alert
SELECT source_id,original->>'type',original->>'severity',original->>'message',original->>'recommendedAction',
 original->>'orderId',original->>'driverId',(original->>'isResolved')::boolean,
 (original->>'createdAt')::timestamptz,(original->>'updatedAt')::timestamptz
FROM ops.import_record WHERE source_table='alerts';
