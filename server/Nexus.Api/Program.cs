using System.Text.Json.Serialization;
using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using Nexus.Api.Data;

var builder = WebApplication.CreateBuilder(args);
if (builder.Configuration.GetConnectionString("Operations") is not null)
{
    await Nexus.Operational.OperationalHost.Run(builder, args);
    return;
}

if (!args.Contains("--legacy-fixture") || !builder.Environment.IsDevelopment())
    throw new InvalidOperationException("Configure the Operations connection to run NEXUS.");
var fixture = new SqlConnectionStringBuilder(builder.Configuration.GetConnectionString("DefaultConnection"));
if (!fixture.DataSource.Equals(@"(localdb)\MSSQLLocalDB", StringComparison.OrdinalIgnoreCase)
    || !fixture.InitialCatalog.StartsWith("NexusFixture_", StringComparison.Ordinal)
    || fixture.AttachDBFilename.Length != 0 || !fixture.IntegratedSecurity)
    throw new InvalidOperationException("The legacy fixture requires a named NexusFixture_ database in LocalDB.");

builder.Services.AddControllers()
    .AddJsonOptions(o =>
    {
        o.JsonSerializerOptions.PropertyNamingPolicy = System.Text.Json.JsonNamingPolicy.CamelCase;
        o.JsonSerializerOptions.ReferenceHandler = ReferenceHandler.IgnoreCycles;
    });

builder.Services.AddDbContext<NexusDbContext>(options =>
{
    var cs = builder.Configuration.GetConnectionString("DefaultConnection")
             ?? throw new InvalidOperationException("Connection string 'DefaultConnection' not found.");
    options.UseSqlServer(cs);
});

builder.Services.AddCors(o =>
{
    o.AddDefaultPolicy(p =>
    {
        p.WithOrigins("http://localhost:5173", "http://127.0.0.1:5173")
            .AllowAnyHeader()
            .AllowAnyMethod();
    });
});

var app = builder.Build();

using (var scope = app.Services.CreateScope())
{
    var db = scope.ServiceProvider.GetRequiredService<NexusDbContext>();
    if (await db.Database.EnsureCreatedAsync())
        await DbSeeder.SeedAsync(db);
}

app.UseCors();
app.Use(Nexus.Api.Services.ApiAccess.Invoke);
app.MapControllers();
app.Run();
