using System;
using System.Collections;
using System.Reflection;
using HarmonyLib;

namespace FFThaiTranslation2.Core
{
    // จุดเดียวที่ reflect type เกม/I2 (ARCHITECTURE §3/§5) — ทุก API null-safe ไม่ throw
    // Spike subset — Phase 2 ขยาย: SettingsManager (B-36), per-term diag เต็ม
    internal static class GameBridge
    {
        private static readonly Type TManager = AccessTools.TypeByName("I2.Loc.LocalizationManager");
        private static readonly Type TSource = AccessTools.TypeByName("I2.Loc.LanguageSourceData");
        private static readonly Type TTerm = AccessTools.TypeByName("I2.Loc.TermData");

        private static readonly FieldInfo FISources =
            TManager?.GetField("Sources", BindingFlags.Public | BindingFlags.Static);
        private static readonly FieldInfo FILanguages =
            TSource?.GetField("mLanguages", BindingFlags.Public | BindingFlags.Instance);
        private static readonly FieldInfo FITerms =
            TSource?.GetField("mTerms", BindingFlags.Public | BindingFlags.Instance);
        private static readonly FieldInfo FITermType =
            TTerm?.GetField("TermType", BindingFlags.Public | BindingFlags.Instance);
        private static readonly FieldInfo FITermLanguages =
            TTerm?.GetField("Languages", BindingFlags.Public | BindingFlags.Instance);
        private static readonly FieldInfo FITermKey =
            TTerm?.GetField("Term", BindingFlags.Public | BindingFlags.Instance);
        private static readonly MethodInfo MIAddLanguage =
            TSource?.GetMethod("AddLanguage", new[] { typeof(string) });

        public static bool RequiredTypesPresent()
        {
            if (TManager != null && FISources != null && TSource != null && FILanguages != null &&
                FITerms != null && TTerm != null && FITermType != null && FITermLanguages != null &&
                MIAddLanguage != null)
                return true;
            ModLog.I2("Required types not found"); // B-12
            return false;
        }

        // B-05: Sources ไม่ null, Count>0, [0]!=null, mLanguages Count>0; exception = not ready
        public static bool IsI2Ready()
        {
            try
            {
                if (!(FISources?.GetValue(null) is IList sources) || sources.Count == 0 || sources[0] == null)
                    return false;
                return (FILanguages?.GetValue(sources[0]) as IList)?.Count > 0;
            }
            catch
            {
                return false;
            }
        }

        public static object[] GetSourcesSnapshot()
        {
            try
            {
                if (!(FISources?.GetValue(null) is IList sources)) return null;
                var copy = new object[sources.Count];
                sources.CopyTo(copy, 0);
                return copy;
            }
            catch (Exception e)
            {
                ModLog.I2("GetSources failed: " + e.Message);
                return null;
            }
        }

        // B-07: total term รวมทุก source; -1 เมื่อ error (ทำ stability reset)
        public static int TotalTerms(object[] sources)
        {
            try
            {
                int total = 0;
                foreach (var src in sources)
                    if (FITerms?.GetValue(src) is IList terms) total += terms.Count;
                return total;
            }
            catch
            {
                return -1;
            }
        }

        // B-16..B-18 idempotent — คืน index ของ "Thai" หรือ -1
        public static int EnsureThaiLanguage(object source)
        {
            try
            {
                if (!(FILanguages?.GetValue(source) is IList langs)) return -1;

                for (int i = 0; i < langs.Count; i++) // B-16 idempotent
                {
                    var nameField = langs[i]?.GetType().GetField("Name", BindingFlags.Public | BindingFlags.Instance);
                    if ((nameField?.GetValue(langs[i]) as string) == "Thai") return i;
                }

                int before = langs.Count; // B-17: AddLanguage เป็น void — วัดจาก delta
                try
                {
                    MIAddLanguage.Invoke(source, new object[] { "Thai" });
                    if (langs.Count > before) return langs.Count - 1;
                }
                catch (Exception e)
                {
                    ModLog.I2("AddLanguage threw: " + (e.InnerException?.Message ?? e.Message));
                }

                try // B-18 fallback manual
                {
                    var langType = langs.Count > 0 ? langs[0]?.GetType() : null;
                    if (langType == null) throw new InvalidOperationException("no language row to clone");
                    var newLang = Activator.CreateInstance(langType);
                    langType.GetField("Name", BindingFlags.Public | BindingFlags.Instance)?.SetValue(newLang, "Thai");
                    langType.GetField("Code", BindingFlags.Public | BindingFlags.Instance)?.SetValue(newLang, "th");
                    langs.Add(newLang);
                    return langs.Count - 1;
                }
                catch (Exception e)
                {
                    ModLog.I2("Manual add failed: " + e.Message);
                    return -1;
                }
            }
            catch (Exception e)
            {
                ModLog.I2("EnsureThaiLanguage failed: " + e.Message);
                return -1;
            }
        }

        // B-25: snapshot ด้วย CopyTo ก่อนวนเสมอ (async mutate)
        public static object[] GetTermsSnapshot(object source)
        {
            try
            {
                if (!(FITerms?.GetValue(source) is IList terms)) return null;
                var snapshot = new object[terms.Count];
                terms.CopyTo(snapshot, 0);
                return snapshot;
            }
            catch (Exception e)
            {
                ModLog.I2("GetTerms failed: " + e.Message);
                return null;
            }
        }

        // B-19: TermType==0 (Text) + B-20: Languages ไม่ null/ว่าง
        public static bool IsInjectableTextTerm(object term)
        {
            try
            {
                if (term == null) return false;
                var termType = FITermType?.GetValue(term);
                if (termType == null || Convert.ToInt32(termType) != 0) return false;
                return FITermLanguages?.GetValue(term) is string[] langs && langs.Length > 0;
            }
            catch
            {
                return false;
            }
        }

        public static string GetTermKey(object term)
        {
            try
            {
                return FITermKey?.GetValue(term) as string;
            }
            catch
            {
                return null;
            }
        }

        // B-21: ขยายอาเรย์เป็น thaiIdx+1 ด้วย Array.Resize ก่อนเขียน
        public static bool SetTermTranslation(object term, int thaiIdx, string text, out bool expandedArray)
        {
            expandedArray = false;
            try
            {
                if (!(FITermLanguages?.GetValue(term) is string[] langs)) return false;
                if (langs.Length <= thaiIdx)
                {
                    Array.Resize(ref langs, thaiIdx + 1);
                    expandedArray = true;
                }
                langs[thaiIdx] = text;
                FITermLanguages.SetValue(term, langs);
                return true;
            }
            catch (Exception e)
            {
                ModLog.I2("term error: " + e.Message);
                return false;
            }
        }
    }
}
