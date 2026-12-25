using System.Text.Json;
using Npgsql;

namespace Nexus.Operational;

public sealed class Store(NpgsqlConnection connection, NpgsqlTransaction transaction)
{
    public static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);
    public DateTimeOffset? Clock { get; private init; }

    public async Task<string?> Value(string sql, params object?[] values)
    {
        await using var command = new NpgsqlCommand(sql, connection, transaction);
        foreach (var value in values)
            command.Parameters.Add(new NpgsqlParameter { Value = value ?? DBNull.Value });
        var result = await command.ExecuteScalarAsync();
        return result == null || result is DBNull ? null : Convert.ToString(result, System.Globalization.CultureInfo.InvariantCulture);
    }

    public async Task<Guid> Emit(string entity, string id, string kind, Actor actor, Guid request,
        string payload, DateTimeOffset? occurred = null)
    {
        var eventId = Guid.NewGuid();
        await Value("""
            INSERT INTO ops.event(event_id,operator_id,entity_type,entity_id,version,kind,actor,source,occurred_at,trace_id,payload)
            SELECT $1,deployment.operator_id,$2,$3,
                (SELECT coalesce(max(version),0)+1 FROM ops.event WHERE entity_type=$2 AND entity_id=$3),
                $4,$5,$6,coalesce($7::timestamptz,now()),$8,$9::jsonb FROM ops.deployment deployment
            """, eventId,entity,id,kind,actor.Name,actor.Role,(occurred ?? Clock)?.UtcDateTime,request,payload);
        return eventId;
    }

    public static async Task<IResult> Command<T>(HttpContext http, NpgsqlDataSource data, string operation, T body,
        Func<Store,Actor,Guid,Task<string>> execute)
    {
        var actor = (Actor)http.Items["actor"]!;
        if (!Guid.TryParse(http.Request.Headers["Idempotency-Key"], out var key) || key == Guid.Empty)
            throw new ApiError(400, "Expected a UUID Idempotency-Key");
        var clock=http.Items["simulationTime"] as DateTimeOffset?;
        var payload = clock == null ? JsonSerializer.Serialize(body, Json) : JsonSerializer.Serialize(new {clock,body},Json);
        await using var connection = await data.OpenConnectionAsync(http.RequestAborted);
        await using var transaction = await connection.BeginTransactionAsync(http.RequestAborted);
        var db = new Store(connection, transaction) { Clock=clock };
        // One short writer transaction per operator DB also gives outbox cursors commit order.
        await db.Value("SET LOCAL lock_timeout = '5s'");
        if (await db.Value("SELECT operator_id FROM ops.deployment WHERE writable FOR UPDATE") == null)
            throw new ApiError(503, "Database identity unavailable");
        var previous = await db.Value("""
            SELECT CASE WHEN fingerprint=sha256(convert_to(($4::jsonb)::text,'UTF8'))
                THEN jsonb_build_object('status',status,'body',response)::text ELSE '' END
            FROM ops.receipt WHERE actor=$1 AND operation=$2 AND request_id=$3
            """, actor.Name,operation,key,payload);
        if (previous == "") throw new ApiError(409, "Request identity already has another payload");
        if (previous != null) {
            using var receipt=JsonDocument.Parse(previous);
            var saved=receipt.RootElement;
            await transaction.CommitAsync(http.RequestAborted);
            return Results.Text(saved.GetProperty("body").GetRawText(),"application/json",
                statusCode:saved.GetProperty("status").GetInt32());
        }
        if (clock != null && await db.Value("SELECT 1 FROM ops.event WHERE occurred_at>$1 LIMIT 1",clock) != null)
            throw new ApiError(409,"Simulation clock moved backwards");
        var status=200;
        string response;
        await transaction.SaveAsync("decision",http.RequestAborted);
        try {
            response=await execute(db,actor,key);
        } catch (ApiError conflict) when (conflict.Status==409) {
            await transaction.RollbackAsync("decision",http.RequestAborted);
            if (conflict.PendingOrderId is string orderId)
                await DispatchService.ReportBlocked(db,actor,key,orderId,conflict.Message);
            status=409;
            response=JsonSerializer.Serialize(new {error=conflict.Message,traceId=http.TraceIdentifier});
        }
        response=(await db.Value("""
            INSERT INTO ops.receipt(actor,operation,request_id,fingerprint,response,status)
            VALUES($1,$2,$3,sha256(convert_to(($4::jsonb)::text,'UTF8')),$5::jsonb,$6)
            RETURNING response::text
            """, actor.Name,operation,key,payload,response,status))!;
        await transaction.CommitAsync(http.RequestAborted);
        return Results.Text(response,"application/json",statusCode:status);
    }
}
