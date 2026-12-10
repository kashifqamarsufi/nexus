using System.Data;
using System.Data.Common;
using System.Text.Json;

internal static class LegacySnapshot
{
    // The caller owns a disposable LocalDB connection. All tables share a single consistent read.
    public static async Task Export(DbConnection connection,string path,string operatorId)
    {
        if(connection.State!=ConnectionState.Open) await connection.OpenAsync();
        await using var tx=await connection.BeginTransactionAsync(IsolationLevel.Serializable);
        var tables=new Dictionary<string,List<Dictionary<string,object?>>>();
        foreach(var name in new[]{"warehouses","drivers","orders","alerts","heatmap_snapshots","settings"}) {
            await using var cmd=connection.CreateCommand();
            cmd.Transaction=tx;
            cmd.CommandText=$"SELECT * FROM [{name}] ORDER BY [Id]";
            await using var rows=await cmd.ExecuteReaderAsync();
            var records=new List<Dictionary<string,object?>>();
            while(await rows.ReadAsync()) {
                var record=new Dictionary<string,object?>();
                for(var i=0;i<rows.FieldCount;i++) {
                    var value=rows.GetValue(i);
                    record[JsonNamingPolicy.CamelCase.ConvertName(rows.GetName(i))]=value switch {
                        DBNull=>null, DateTime utc=>DateTime.SpecifyKind(utc,DateTimeKind.Utc), _=>value
                    };
                }
                records.Add(record);
            }
            tables[name]=records;
        }
        await tx.CommitAsync();
        await using var file=new FileStream(path,FileMode.CreateNew);
        await JsonSerializer.SerializeAsync(file,new {version=1,provider="sqlserver",dataClass="synthetic",operatorId,tables});
    }
}
