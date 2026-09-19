using System;
using System.Collections.Generic;
using System.IO;
using FFThaiTranslation2.Core;
using Newtonsoft.Json;

namespace FFThaiTranslation2.Localization
{
    // B-79..B-82: dump คีย์ที่ยังไม่มีคำแปล (rewritten ทุก injection)
    internal static class MissingTermDumper
    {
        private static readonly string[] ExcludedPrefixes =
        {
            "VillagerNames", "SettlementNames", "MilitaryCompanyNames" // B-80 — ห้ามเพิ่ม prefix อื่น
        };

        public static void Dump(object[] sources)
        {
            try
            {
                var missing = new SortedDictionary<string, string>(StringComparer.Ordinal);

                foreach (var src in sources)
                {
                    if (src == null) continue;
                    var terms = GameBridge.GetTermsSnapshot(src);
                    if (terms == null) continue;

                    foreach (var term in terms)
                    {
                        if (!GameBridge.IsInjectableTextTerm(term)) continue;
                        string key = GameBridge.GetTermKey(term);
                        if (string.IsNullOrEmpty(key) || TranslationStore.HasKey(key)) continue;

                        bool excluded = false;
                        foreach (var prefix in ExcludedPrefixes)
                            if (key.StartsWith(prefix, StringComparison.Ordinal)) { excluded = true; break; }
                        if (excluded) continue;

                        missing[key] = GameBridge.GetTermEnglish(term) ?? "";
                    }
                }

                string path = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "UserData", "ffthai2_missing_terms.json");
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                File.WriteAllText(path, JsonConvert.SerializeObject(missing, Formatting.Indented));
                if (missing.Count > 0)
                    ModLog.Dump($"{missing.Count} untranslated-by-key terms -> {path}");
            }
            catch (Exception e) { ModLog.Warning("[DUMP] missing-terms dump failed: " + e.Message); }
        }
    }
}
