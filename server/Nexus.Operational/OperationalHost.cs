using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Npgsql;
namespace Nexus.Operational;

public static class OperationalHost
{
    public static async Task Run(WebApplicationBuilder builder, string[] args)
    {
        var config=builder.Configuration;
        var cs=config.GetConnectionString("Operations") ?? throw new InvalidOperationException("Operations connection required");
        var identity=config["OperatorId"] ?? throw new InvalidOperationException("OperatorId required");
        var dataClass=config["DataClass"] ?? throw new InvalidOperationException("DataClass required");
        if (dataClass is not ("synthetic" or "operational")) throw new InvalidOperationException("Invalid data class");
        builder.Services.AddSingleton(_=>NpgsqlDataSource.Create(cs));
        builder.Services.AddDbContext<OperationsDb>(options=>options.UseNpgsql(cs));
        var app=builder.Build();
        var data=app.Services.GetRequiredService<NpgsqlDataSource>();
        if (args.FirstOrDefault()=="migrate") {
            using var scope=app.Services.CreateScope();
            await scope.ServiceProvider.GetRequiredService<OperationsDb>().Database.MigrateAsync();
            await using var initialize=data.CreateCommand("""
                INSERT INTO ops.deployment(operator_id,data_class,timezone)
                SELECT $1,$2,name FROM pg_timezone_names WHERE name=$3 ON CONFLICT DO NOTHING
                """);
            initialize.Parameters.AddWithValue(identity);
            initialize.Parameters.AddWithValue(dataClass);
            initialize.Parameters.AddWithValue(config["OperatorTimezone"] ?? "UTC");
            await initialize.ExecuteNonQueryAsync();
        }
        async Task VerifyIdentity()
        {
            await using var check=data.CreateCommand("SELECT EXISTS(SELECT FROM ops.deployment WHERE operator_id=$1 AND data_class=$2)");
            check.Parameters.AddWithValue(identity);
            check.Parameters.AddWithValue(dataClass);
            if (!Equals(await check.ExecuteScalarAsync(),true)) throw new InvalidOperationException("Database identity mismatch");
        }
        await VerifyIdentity();
        var simulation = config.GetValue<bool>("SimulationClock");
        if (simulation && (dataClass != "synthetic" || !identity.StartsWith("sim-", StringComparison.Ordinal)))
            throw new InvalidOperationException("Simulation requires a dedicated synthetic operator");
        if (args.FirstOrDefault()=="migrate") return;
        if (args is ["import",var snapshot]) { await Snapshot.Import(data,snapshot,identity,dataClass); return; }
        if (args is ["fence-rollback"]) { await Snapshot.FenceRollback(data); return; }

        app.Use(async (http,next)=>{
            try {
                if (http.Request.Path.StartsWithSegments("/v1")) http.Items["actor"]=ApiAccess.Authenticate(http,config);
                if (simulation && HttpMethods.IsPost(http.Request.Method)) {
                    if (!long.TryParse(http.Request.Headers["Simulation-Time"], out var seconds)
                        || seconds is < 0 or > 253402300799)
                        throw new ApiError(400,"Expected simulation epoch seconds");
                    http.Items["simulationTime"]=DateTimeOffset.FromUnixTimeSeconds(seconds);
                }
                await next();
            } catch (Exception ex) when (ex is ApiError or NpgsqlException) {
                var status=ex switch {
                    ApiError problem => problem.Status,
                    PostgresException {SqlState: "23505" or "23503"} => 409,
                    PostgresException {SqlState: "22023" or "23514" or "23502"} => 400, _ => 503 };
                http.Response.StatusCode=status;
                if(status==401) http.Response.Headers.WWWAuthenticate="Basic realm=\"NEXUS\"";
                await http.Response.WriteAsJsonAsync(new {error=ex is ApiError ? ex.Message : "Operation unavailable",traceId=http.TraceIdentifier});
            }
        });
        app.MapGet("/health/live",()=>Results.Ok());
        app.MapGet("/health/ready",async ()=>{await VerifyIdentity();return Results.Ok();});
        foreach(var pair in Reads.Queries) {
            app.MapGet("/v1/"+pair.Key,async (HttpContext http,int? offset,int? limit,double? lng,double? lat,double? radiusMetres)=>{
                ApiAccess.Require(http,"operator","reader");
                if (offset<0 || limit is <1 or >500) throw new ApiError(400,"Invalid page");
                var query=pair.Value;
                var nearby=lng.HasValue || lat.HasValue || radiusMetres.HasValue;
                if (nearby) {
                    if (pair.Key!="drivers" || lng is null || lat is null || radiusMetres is null ||
                        !double.IsFinite(radiusMetres.Value) || radiusMetres<0)
                        throw new ApiError(400,"Expected a driver search point and non-negative radius in metres");
                    query=Reads.NearbyDrivers;
                }
                await using var cmd=data.CreateCommand("SELECT coalesce(jsonb_agg(to_jsonb(t)),'[]')::text FROM ("+query+" LIMIT $1 OFFSET $2) t");
                cmd.Parameters.AddWithValue(limit??100);
                cmd.Parameters.AddWithValue(offset??0);
                if (nearby) {
                    cmd.Parameters.AddWithValue(lng!.Value);
                    cmd.Parameters.AddWithValue(lat!.Value);
                    cmd.Parameters.AddWithValue(radiusMetres!.Value);
                }
                return Results.Text((string)(await cmd.ExecuteScalarAsync())!,"application/json");
            });
        }
        app.MapGet("/v1/kpis",async (HttpContext http)=>{
            ApiAccess.Require(http,"operator","reader");
            await using var cmd=data.CreateCommand(Reads.Kpis);
            return Results.Text((string)(await cmd.ExecuteScalarAsync())!,"application/json");
        });
        if (simulation) app.MapPost("/v1/simulation/drivers/{id}/shift",(HttpContext http,string id,Shift shift)=>{
            ApiAccess.Require(http,"operator");
            return Store.Command(http,data,"simulation-shift",new {id,shift},async (db,actor,key)=>{
                // A shift boundary changes availability without releasing an active reservation.
                if (await db.Value("UPDATE ops.driver SET active=$2,last_ping=NULL WHERE id=$1 RETURNING id",
                    id,shift.OnDuty)==null) throw new ApiError(404,"Driver unavailable");
                var result=JsonSerializer.Serialize(shift,Store.Json);
                await db.Emit("driver",id,"shift",actor,key,result);
                return result;
            });
        });
        if (simulation) app.MapPost("/v1/simulation/fleet",(HttpContext http,Proposal proposal)=>{
            ApiAccess.Require(http,"operator");
            return Store.Command(http,data,"fleet-v1",proposal,(db,actor,key)=>FleetService.Commit(db,actor,key,proposal));
        });
        app.MapPost("/v1/orders",(HttpContext http,NewOrder order)=>{
            ApiAccess.Require(http,"operator");
            return Store.Command(http,data,"create-order",order,(db,actor,key)=>DispatchService.Create(db,actor,key,order));
        });
        app.MapPost("/v1/orders/{id}/dispatch",(HttpContext http,string id,Dispatch body)=>{
            ApiAccess.Require(http,"operator");
            return Store.Command(http,data,"dispatch",new {id,body},(db,actor,key)=>DispatchService.Assign(db,actor,key,id,body));
        });
        app.MapPost("/v1/orders/{id}/events",(HttpContext http,string id,Transition body)=>{
            ApiAccess.Require(http,"operator","driver");
            return Store.Command(http,data,"transition",new {id,body},(db,actor,key)=>DispatchService.Move(db,actor,key,id,body.Action));
        });
        app.MapPost("/v1/drivers/{id}/telemetry",(HttpContext http,string id,Position body)=>{
            var device=ApiAccess.Require(http,"driver");
            if(device.DriverId!=id) throw new ApiError(403,"Wrong device");
            return Store.Command(http,data,"telemetry",new {id,body},async (db,actor,key)=>{
                if(body.Speed is <0 or >300 || body.Heading is <0 or >360 || body.OccurredAt>(db.Clock ?? DateTimeOffset.UtcNow))
                    throw new ApiError(400,"Invalid telemetry");
                if(await db.Value("SELECT id FROM ops.driver WHERE id=$1 AND active",id)==null) throw new ApiError(404,"Driver unavailable");
                await db.Value("SELECT ops.point($1,$2)::text",body.Lng,body.Lat);
                var changed=await db.Value("""
                    UPDATE ops.driver SET point=ops.point($2,$3),speed=$4,heading=$5,last_ping=$6,updated_at=now()
                    WHERE id=$1 AND (last_ping IS NULL OR last_ping<$6) RETURNING id
                    """,id,body.Lng,body.Lat,body.Speed,body.Heading,body.OccurredAt.UtcDateTime);
                var eventId=await db.Emit("driver",id,"telemetry",actor,key,JsonSerializer.Serialize(body,Store.Json),body.OccurredAt);
                return JsonSerializer.Serialize(new {eventId,applied=changed!=null});
            });
        });
        app.MapPost("/v1/alerts/{id}/resolve",(HttpContext http,string id)=>{
            ApiAccess.Require(http,"operator");
            return Store.Command(http,data,"resolve",new {id},async (db,actor,key)=>{
                if(await db.Value("UPDATE ops.alert SET resolved=true,updated_at=now() WHERE id=$1 AND NOT resolved RETURNING id",id)==null)
                    throw new ApiError(409,"Alert unavailable or resolved");
                await db.Emit("alert",id,"resolved",actor,key,"{}");
                return JsonSerializer.Serialize(new {id,isResolved=true});
            });
        });
        app.MapGet("/v1/events",async (HttpContext http,long? after)=>{
            ApiAccess.Require(http,"operator","reader");
            await using var cmd=data.CreateCommand("""
                SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY cursor),'[]')::text FROM
                (SELECT * FROM ops.event WHERE cursor>$1 ORDER BY cursor LIMIT 100) t
                """);
            cmd.Parameters.AddWithValue(after??0);
            return Results.Text((string)(await cmd.ExecuteScalarAsync())!,"application/json");
        });
        await app.RunAsync();
    }
}
