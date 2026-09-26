using System;
using System.Collections.Generic;
using System.Text;

namespace FFThaiTranslation2.Typography
{
    // Longest-match cluster encoder (design 2026-09-21 §3.2). Pure by contract:
    // this file must NOT reference Unity/MelonLoader/Harmony — it is compiled into
    // both the mod (net472) and the net10 parity harness (tools/parity_check).
    //
    // Map values are appended verbatim: they must be the PUA characters themselves
    // (the parity harness converts cluster_map.json "E000" hex to chars on load).
    public static class ThaiClusterEncoder
    {
        private const char PuaFirst = '\uE000';
        private const char PuaLast = '\uF8FF';

        public static string Encode(string text, IReadOnlyDictionary<string, string> map, int maxKeyLength)
        {
            if (string.IsNullOrEmpty(text) || map == null || map.Count == 0) return text;

            var sb = new StringBuilder(text.Length);
            for (int i = 0; i < text.Length;)
            {
                int max = Math.Min(maxKeyLength, text.Length - i);
                bool matched = false;
                for (int len = max; len >= 1; len--) // longest-match
                {
                    if (map.TryGetValue(text.Substring(i, len), out var pua))
                    {
                        sb.Append(pua);
                        i += len;
                        matched = true;
                        break;
                    }
                }
                if (!matched)
                {
                    sb.Append(text[i]); // unknown cluster / non-Thai / PUA: copy through
                    i++;
                }
            }
            return sb.ToString();
        }

        // Any cluster PUA already present — full BMP private-use range E000–F8FF
        // (idempotence guard for the TMP patch; must cover future map growth).
        public static bool IsEncoded(string s)
        {
            if (s == null) return false;
            for (int i = 0; i < s.Length; i++)
                if (s[i] >= PuaFirst && s[i] <= PuaLast) return true;
            return false;
        }

        public static bool HasThai(string s)
        {
            if (s == null) return false;
            for (int i = 0; i < s.Length; i++)
                if (s[i] >= '\u0E00' && s[i] <= '\u0E7F') return true;
            return false;
        }
    }
}
