using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using FFThaiTranslation2.Core;
using Newtonsoft.Json;

namespace FFThaiTranslation2.Typography
{
    // โหลด cluster_map.json (embedded, generated — ห้ามแก้มือ) เป็น map สำหรับ ThaiClusterEncoder
    internal static class ClusterMap
    {
        private static readonly Dictionary<string, string> Empty = new Dictionary<string, string>();

        public static IReadOnlyDictionary<string, string> Map { get; private set; } = Empty;
        public static int MaxKeyLength { get; private set; }

        public static bool Load(Assembly asm)
        {
            try
            {
                using (var stream = asm.GetManifestResourceStream("FFThaiTranslation2.cluster_map.json"))
                {
                    if (stream == null)
                    {
                        ModLog.Error("[CMP] cluster_map.json not found — encoder disabled");
                        return false;
                    }
                    using (var sr = new StreamReader(stream, System.Text.Encoding.UTF8))
                    {
                        var doc = JsonConvert.DeserializeObject<Document>(sr.ReadToEnd());
                        if (doc?.Entries == null || doc.Entries.Count == 0 || doc.MaxLen <= 0)
                        {
                            ModLog.Error("[CMP] cluster_map.json invalid — encoder disabled");
                            return false;
                        }
                        // entries เก็บเป็น "E000" hex — runtime ต้องถือ char จริง (contract ของ encoder)
                        var map = new Dictionary<string, string>(doc.Entries.Count);
                        foreach (var kv in doc.Entries)
                            map[kv.Key] = ((char)Convert.ToInt32(kv.Value, 16)).ToString();
                        Map = map;
                        MaxKeyLength = doc.MaxLen;
                        ModLog.Cmp($"cluster map: {map.Count} entries (max {MaxKeyLength})");
                        return true;
                    }
                }
            }
            catch (Exception e)
            {
                ModLog.Error("[CMP] cluster map load failed: " + e.Message);
                return false;
            }
        }

        private sealed class Document
        {
            [JsonProperty("max_len")] public int MaxLen { get; set; }
            [JsonProperty("entries")] public Dictionary<string, string> Entries { get; set; }
        }
    }
}
