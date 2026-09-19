using System;
using MelonLoader;

namespace FFThaiTranslation2.Core
{
    // MelonPreferences + sync SettingsManager (B-31..B-36) — setup ห้าม throw (C4/B-32)
    internal static class PreferencesStore
    {
        private static MelonPreferences_Entry<string> _lastLang;

        public static void Init()
        {
            try
            {
                var cat = MelonPreferences.CreateCategory("FFThaiTranslation2");
                // ML 0.7.0: GetEntry<T> คืน null เมื่อไม่มี; CreateEntry ซ้ำ throw (B-97)
                _lastLang = cat.HasEntry("LastLanguage")
                    ? cat.GetEntry<string>("LastLanguage")
                    : cat.CreateEntry<string>("LastLanguage", "");
                ModLog.Pref("Last language: " + (string.IsNullOrEmpty(_lastLang.Value) ? "(none)" : _lastLang.Value));
            }
            catch (Exception e)
            {
                ModLog.Warning("[PREF] Setup failed (language persistence disabled): " + e.Message);
            }
        }

        public static void ApplyLastLanguage() // B-34
        {
            try
            {
                if (_lastLang == null) return;
                string saved = _lastLang.Value;
                if (string.IsNullOrEmpty(saved)) return;
                if (LanguageState.Current == saved) return;
                LanguageState.Set(saved);
                SyncGame(saved);
                ModLog.Pref("Applied saved language: " + saved);
            }
            catch (Exception e) { ModLog.Warning("[PREF] Apply failed: " + e.Message); }
        }

        public static void SaveCurrentLanguage() => SaveLanguage(LanguageState.Current); // B-37

        public static void SaveLanguage(string lang) // B-35
        {
            try
            {
                if (_lastLang == null || string.IsNullOrEmpty(lang)) return;
                if (_lastLang.Value == lang) return;
                _lastLang.Value = lang;
                MelonPreferences.Save();
                ModLog.Pref("Saved language: " + lang);
                SyncGame(lang);
            }
            catch (Exception e) { ModLog.Warning("[PREF] Save failed: " + e.Message); }
        }

        private static void SyncGame(string lang) => GameBridge.SyncSettingsManagerLanguage(lang, msg => ModLog.Warning(msg)); // B-36
    }
}
