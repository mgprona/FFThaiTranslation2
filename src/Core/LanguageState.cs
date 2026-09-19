using System;
using System.Reflection;

namespace FFThaiTranslation2.Core
{
    // เจ้าของ CurrentLanguage handle + cache IsThai (ARCHITECTURE §4) — hot path ห้าม reflect ต่อ text set
    internal static class LanguageState
    {
        private static PropertyInfo _prop;
        private static bool _isThai;

        public static bool IsThai => _isThai;

        public static PropertyInfo Prop
        {
            get
            {
                if (_prop == null) _prop = GameBridge.GetCurrentLanguageProperty();
                return _prop;
            }
        }

        public static string Current
        {
            get
            {
                try { return Prop?.GetValue(null) as string ?? ""; }
                catch { return ""; }
            }
        }

        public static void Refresh() => _isThai = Current == "Thai";

        public static void Set(string lang)
        {
            try
            {
                Prop?.SetValue(null, lang);
                _isThai = lang == "Thai";
            }
            catch (Exception e) { ModLog.Pref("language set failed: " + e.Message); }
        }

        // ใช้ตอน listener ของ native toggle ถูกเรียกก่อนเกม — บันทึกเฉพาะ flag (B-46)
        public static void NoteExplicitPick(string lang) => _isThai = lang == "Thai";
    }
}
