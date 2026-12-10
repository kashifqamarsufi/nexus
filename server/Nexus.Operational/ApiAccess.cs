using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text;

namespace Nexus.Operational;

public static class ApiAccess
{
    public static Actor Authenticate(HttpContext http,IConfiguration config)
    {
        if (!AuthenticationHeaderValue.TryParse(http.Request.Headers.Authorization,out var header) ||
            !header.Scheme.Equals("Basic",StringComparison.OrdinalIgnoreCase) || header.Parameter==null)
            throw new ApiError(401,"Authentication required");
        string[] parts;
        try { parts=Encoding.UTF8.GetString(Convert.FromBase64String(header.Parameter)).Split(':',2); }
        catch (FormatException) { throw new ApiError(401,"Invalid credentials"); }
        var account=config.GetSection("Accounts").GetChildren().SingleOrDefault(a=>a.Key==parts[0]);
        var secret=account?["Password"];
        if (parts.Length!=2 || string.IsNullOrEmpty(secret) || !CryptographicOperations.FixedTimeEquals(
            SHA256.HashData(Encoding.UTF8.GetBytes(secret)),SHA256.HashData(Encoding.UTF8.GetBytes(parts[1]))))
            throw new ApiError(401,"Invalid credentials");
        var role=account!["Role"];
        if (role is not ("reader" or "operator" or "driver") || role=="driver" && string.IsNullOrEmpty(account["DriverId"]))
            throw new ApiError(403,"Account unavailable");
        if (!HttpMethods.IsGet(http.Request.Method)) {
            var site=http.Request.Headers["Sec-Fetch-Site"].ToString();
            var origin=http.Request.Headers.Origin.ToString();
            if (role=="reader" || site is not ("" or "same-origin" or "none") ||
                (origin.Length>0 && origin!=$"{http.Request.Scheme}://{http.Request.Host}"))
                throw new ApiError(403,"Write forbidden");
        }
        return new Actor(parts[0],role!,account["DriverId"]);
    }

    public static Actor Require(HttpContext http,params string[] roles)
    {
        var actor=(Actor)http.Items["actor"]!;
        return roles.Contains(actor.Role) ? actor : throw new ApiError(403,"Role forbidden");
    }
}
