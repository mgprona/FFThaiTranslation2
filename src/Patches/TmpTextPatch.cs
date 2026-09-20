using System.Collections.Generic;
using FFThaiTranslation2.Core;
using FFThaiTranslation2.Typography;
using TMPro;

namespace FFThaiTranslation2.Patches
{
    // B-71..B-77: postfix บน TMP_Text.text — non-I2, [EN?] diagnostic, PUA adjuster
    internal static class TmpTextPatch
    {
        private static readonly HashSet<string> SeenEnglish = new HashSet<string>();

        public static void Postfix(TMP_Text __instance)
        {
            try
            {
                string text = __instance.text;
                if (string.IsNullOrEmpty(text)) return; // B-72

                // B-73: ข้อความ non-I2 (ชื่อไอเทม/อุปกรณ์ จาก game data) — EN→TH exact match
                if (LanguageState.IsThai && TranslationStore.NonI2Count > 0 && !ThaiTextShaper.ContainsThai(text)
                    && text.Length < 64 && TranslationStore.TryGetNonI2(text, out string translated))
                {
                    string replaced = ThaiTextShaper.AdjustThaiText(translated);
                    // ห้ามเขียนทับด้วยค่าเดิม: คีย์ที่ map เป็นตัวเอง (เช่น PageUp) จะทำให้ setter เรียกซ้ำไม่จำกัด (incident 2026-09-20)
                    if (replaced != text) __instance.text = replaced;
                    return;
                }

                // B-74: [EN?] เก็บข้อความอังกฤษที่ยังไม่มีในทั้ง 2 ชั้น (ครั้งเดียวต่อข้อความ)
                if (LanguageState.IsThai && !ThaiTextShaper.ContainsThai(text) && text.Length >= 3 && text.Length < 64
                    && text.IndexOfAny(new[] { '{', '<', '\n' }) < 0 && HasLetter(text) && AllowedChars(text))
                {
                    if (SeenEnglish.Add(text)) ModLog.EnQuestion(text.TrimEnd());
                }

                if (!ThaiTextShaper.ContainsThai(text) || ThaiTextShaper.AlreadyAdjusted(text)) return; // B-75/B-76
                string adjusted = ThaiTextShaper.AdjustThaiText(text);
                if (adjusted != text) __instance.text = adjusted;
            }
            catch
            {
                // hot path: ห้ามให้ patch นี้ทำให้ UI พัง — ปล่อยข้อความเดิม
            }
        }

        private static bool HasLetter(string s)
        {
            foreach (var c in s) if (char.IsLetter(c)) return true;
            return false;
        }

        private static bool AllowedChars(string s)
        {
            const string extra = ".,:;!?%'-+/()&";
            foreach (var c in s)
                if (!(char.IsLetterOrDigit(c) || char.IsWhiteSpace(c) || extra.IndexOf(c) >= 0)) return false;
            return true;
        }
    }
}
