using System.Globalization;
using System.Text;

namespace FFMcp
{
    /// <summary>Minimal JSON emitter. Values only; nothing here parses JSON.</summary>
    internal static class Json
    {
        public static string Esc(string s)
        {
            if (string.IsNullOrEmpty(s)) return string.Empty;
            var sb = new StringBuilder(s.Length + 16);
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': break;
                    case '\t': sb.Append(' '); break;
                    default:
                        if (c < 32) sb.Append(' '); else sb.Append(c);
                        break;
                }
            }
            return sb.ToString();
        }

        public static string S(string k, string v) => "\"" + k + "\":\"" + Esc(v) + "\"";
        public static string N(string k, long v) => "\"" + k + "\":" + v.ToString(CultureInfo.InvariantCulture);
        public static string F(string k, float v) => "\"" + k + "\":" + v.ToString("0.###", CultureInfo.InvariantCulture);
        public static string B(string k, bool v) => "\"" + k + "\":" + (v ? "true" : "false");

        public static string Obj(params string[] parts) => "{" + string.Join(",", parts) + "}";

        public static string Ok(string body) => Obj(B("ok", true), "\"body\":" + body);
        public static string Err(string message) => Obj(B("ok", false), S("error", message));
    }
}
