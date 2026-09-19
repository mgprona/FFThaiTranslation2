using System;
using System.Collections;
using System.Reflection;
using HarmonyLib;
using UnityEngine;

namespace FFThaiTranslation2.Core
{
    // จุดเดียวที่ reflect type เกม/I2 (ARCHITECTURE §3/§5) — ทุก API null-safe ไม่ throw
    internal static class GameBridge
    {
        private static readonly Type TManager = AccessTools.TypeByName("I2.Loc.LocalizationManager");
        private static readonly Type TSource = AccessTools.TypeByName("I2.Loc.LanguageSourceData");
        private static readonly Type TTerm = AccessTools.TypeByName("I2.Loc.TermData");
        private static readonly Type TPanel = AccessTools.TypeByName("UISettingsPanel");
        private static readonly Type TDropdown = AccessTools.TypeByName("SetLanguageDropdown");
        private static readonly Type TSettings = AccessTools.TypeByName("SettingsManager");
        private static readonly Type TLocalize = AccessTools.TypeByName("I2.Loc.Localize");

        private static readonly FieldInfo FISources =
            TManager?.GetField("Sources", BindingFlags.Public | BindingFlags.Static);
        private static readonly PropertyInfo PICurrentLanguage =
            TManager?.GetProperty("CurrentLanguage", BindingFlags.Public | BindingFlags.Static);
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

        private static readonly FieldInfo FIToggleEnglish =
            TPanel?.GetField("english", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
        private static readonly FieldInfo FIToggleGroup =
            TPanel?.GetField("languageToggleGroup", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);

        // ---------- I2 readiness / sources ----------

        public static bool RequiredTypesPresent()
        {
            if (TManager != null && FISources != null && PICurrentLanguage != null && TSource != null &&
                FILanguages != null && FITerms != null && TTerm != null && FITermType != null &&
                FITermLanguages != null && MIAddLanguage != null)
                return true;
            ModLog.I2("Required types not found"); // B-12
            return false;
        }

        // B-05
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

        // ---------- language ----------

        public static PropertyInfo GetCurrentLanguageProperty() => PICurrentLanguage;

        // B-36: sync เกม PlayerPrefs (SettingsManager.Instance.currentLanguage) — walk base types
        public static void SyncSettingsManagerLanguage(string lang, Action<string> warn)
        {
            try
            {
                if (TSettings == null) { warn("[PREF] SettingsManager not found — game language pref not synced"); return; }
                object inst = null;
                for (var t = TSettings; t != null && t != typeof(object); t = t.BaseType)
                {
                    var pi = t.GetProperty("Instance", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static);
                    if (pi == null) continue;
                    try { inst = pi.GetValue(null); } catch { }
                    if (inst != null) break;
                }
                if (inst == null) { warn("[PREF] SettingsManager.Instance not found — game language pref not synced"); return; }

                PropertyInfo langProp = null;
                for (var t = TSettings; t != null && t != typeof(object); t = t.BaseType)
                {
                    langProp = t.GetProperty("currentLanguage", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                    if (langProp != null) break;
                }
                if (langProp == null) { warn("[PREF] SettingsManager.currentLanguage not found — game language pref not synced"); return; }
                langProp.SetValue(inst, lang);
            }
            catch (Exception e) { warn($"[PREF] Game language pref sync failed: {e.Message}"); }
        }

        // B-16..B-18 idempotent — คืน index ของ "Thai" หรือ -1
        public static int EnsureThaiLanguage(object source)
        {
            try
            {
                if (!(FILanguages?.GetValue(source) is IList langs)) return -1;

                for (int i = 0; i < langs.Count; i++) // B-16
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

        // ---------- terms ----------

        // B-25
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

        // B-19 + B-20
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
            try { return FITermKey?.GetValue(term) as string; }
            catch { return null; }
        }

        public static string GetTermEnglish(object term)
        {
            try
            {
                return FITermLanguages?.GetValue(term) is string[] langs && langs.Length > 0 ? langs[0] : null;
            }
            catch { return null; }
        }

        // B-21 + B-22: by-key ก่อน; ถ้าช่องไทยว่างและ EN (langs[0]) มี → คัด EN ลงช่องไทย
        // คืน kind = "byKey" | "fallback" | null (reflection ไม่หลุดออกนอก Core)
        public static string FillTerm(object term, int thaiIdx, string byKeyValue, out bool expanded)
        {
            expanded = false;
            try
            {
                if (!(FITermLanguages?.GetValue(term) is string[] langs) || langs.Length == 0) return null;
                if (langs.Length <= thaiIdx)
                {
                    Array.Resize(ref langs, thaiIdx + 1);
                    expanded = true;
                }

                string kind = null;
                if (!string.IsNullOrEmpty(byKeyValue))
                {
                    langs[thaiIdx] = byKeyValue;
                    kind = "byKey";
                }
                else if (string.IsNullOrEmpty(langs[thaiIdx]) && !string.IsNullOrEmpty(langs[0]))
                {
                    langs[thaiIdx] = langs[0];
                    kind = "fallback";
                }

                if (kind != null) FITermLanguages.SetValue(term, langs);
                return kind;
            }
            catch (Exception e)
            {
                ModLog.I2("term error: " + e.Message); // B-23 (caller may rate-limit further)
                return null;
            }
        }

        // ---------- UI panel / dropdown (patch targets + toggle fields) ----------

        public static MethodInfo GetPanelSetInitialStateMethod() => TPanel == null ? null : AccessTools.Method(TPanel, "SetInitialState");
        public static MethodInfo GetPanelSetLanguageTogglesMethod() => TPanel == null ? null : AccessTools.Method(TPanel, "SetLanguageToggles");
        public static MethodInfo GetPanelOnLanguageToggleValueChangedMethod() => TPanel == null ? null : AccessTools.Method(TPanel, "OnLanguageToggleValueChanged");
        public static MethodInfo GetDropdownOnValueChangedMethod() => TDropdown == null ? null : AccessTools.Method(TDropdown, "OnValueChanged");

        public static UnityEngine.UI.Toggle GetPanelToggle(object panel, string fieldName)
        {
            try
            {
                var fi = TPanel?.GetField(fieldName, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                return fi?.GetValue(panel) as UnityEngine.UI.Toggle;
            }
            catch { return null; }
        }

        public static UnityEngine.UI.Toggle GetEnglishToggle(object panel)
        {
            try { return FIToggleEnglish?.GetValue(panel) as UnityEngine.UI.Toggle; }
            catch { return null; }
        }

        public static UnityEngine.UI.ToggleGroup GetLanguageToggleGroup(object panel)
        {
            try { return FIToggleGroup?.GetValue(panel) as UnityEngine.UI.ToggleGroup; }
            catch { return null; }
        }

        // B-43: ลบ I2.Loc.Localize ใน clone (ไม่งั้นมัน re-localize ทับ label "ไทย")
        public static void DestroyI2Localize(GameObject go)
        {
            if (TLocalize == null) return;
            foreach (var component in go.GetComponentsInChildren(TLocalize, true))
                UnityEngine.Object.Destroy(component);
        }
    }
}
