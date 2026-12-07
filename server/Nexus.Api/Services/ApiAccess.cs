using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text;

namespace Nexus.Api.Services;

public static class ApiAccess
{
    public static async Task Invoke(HttpContext context, Func<Task> next)
    {
        var request = context.Request;
        var header = request.Headers.Authorization.ToString();
        string credential = "";
        if (AuthenticationHeaderValue.TryParse(header, out var auth) &&
            auth.Scheme.Equals("Basic", StringComparison.OrdinalIgnoreCase) && auth.Parameter != null)
        {
            try { credential = Encoding.UTF8.GetString(Convert.FromBase64String(auth.Parameter)); }
            catch (FormatException) { }
        }
        var parts = credential.Split(':', 2);
        var expected = parts[0] switch
        {
            "operator" => Environment.GetEnvironmentVariable("NEXUS_OPERATOR_PASSWORD"),
            "reader" => Environment.GetEnvironmentVariable("NEXUS_READER_PASSWORD"),
            _ => null
        };
        if (parts.Length != 2 || string.IsNullOrEmpty(expected) ||
            !CryptographicOperations.FixedTimeEquals(Hash(expected), Hash(parts[1])))
        {
            context.Response.Headers.WWWAuthenticate = "Basic realm=\"NEXUS\", charset=\"UTF-8\"";
            context.Response.Headers.CacheControl = "no-store";
            context.Response.StatusCode = StatusCodes.Status401Unauthorized;
            return;
        }
        if (!HttpMethods.IsGet(request.Method) && !HttpMethods.IsHead(request.Method))
        {
            var site = request.Headers["Sec-Fetch-Site"].ToString();
            var origin = request.Headers.Origin.ToString();
            if (parts[0] != "operator" || site is not ("" or "none" or "same-origin") ||
                (origin.Length > 0 && origin != $"{request.Scheme}://{request.Host}"))
            {
                context.Response.StatusCode = StatusCodes.Status403Forbidden;
                return;
            }
        }
        await next();
    }

    private static byte[] Hash(string value) => SHA256.HashData(Encoding.UTF8.GetBytes(value));
}
