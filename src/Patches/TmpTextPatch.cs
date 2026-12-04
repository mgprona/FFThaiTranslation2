using System.Collections.Generic;
using System.Threading;
using FFThaiTranslation2.Core;
using FFThaiTranslation2.Typography;
using TMPro;

namespace FFThaiTranslation2.Patches
{
    // B-71..B-77: postfix บน TMP_Text.text — non-I2, [EN?] diagnostic, cluster encoder
    internal static class TmpTextPatch
    {
        private static readonly HashSet<string> SeenEnglish = new HashSet<string>();
        private static readonly char[] IgnoredEnChars = { '{', '<', '\n' };
        private static int _encodedGroups;
        private static int _unmapped;

        public static int EncodedGroups => Volatile.Read(ref _encodedGroups);
        public static int Unmapped => Volatile.Read(ref _unmapped);

        public static void Postfix(TMP_Text __instance)
        {
            long t0 = PerfProbe.Now;
            try
            {
                string text = __instance.text;
                if (string.IsNullOrEmpty(text)) return; // B-72

                // B-73: ข้อความ non-I2 (ชื่อไอเทม/อุปกรณ์ จาก game data) — EN→TH exact match
                if (LanguageState.IsThai && TranslationStore.NonI2Count > 0 && !ThaiClusterEncoder.HasThai(text)
                    && text.Length < 64 && TranslationStore.TryGetNonI2(text, out string translated))
                {
                    string replaced = ThaiClusterEncoder.Encode(translated, ClusterMap.Map, ClusterMap.MaxKeyLength);
                    // ห้ามเขียนทับด้วยค่าเดิม: คีย์ที่ map เป็นตัวเอง (เช่น PageUp) จะทำให้ setter เรียกซ้ำไม่จำกัด (incident 2026-09-20)
                    if (replaced != text) __instance.text = replaced;
                    return;
                }

                // B-74: [EN?] เก็บข้อความอังกฤษที่ยังไม่มีในทั้ง 2 ชั้น (ครั้งเดียวต่อข้อความ)
                if (LanguageState.IsThai && !ThaiClusterEncoder.HasThai(text) && text.Length >= 3 && text.Length < 64
                    && text.IndexOfAny(IgnoredEnChars) < 0 && HasLetter(text) && AllowedChars(text))
                {
                    if (SeenEnglish.Add(text)) ModLog.EnQuestion(text.TrimEnd());
                }

                if (!ThaiClusterEncoder.HasThai(text) || ThaiClusterEncoder.IsEncoded(text)) return; // B-75/B-76
                string encoded = ThaiClusterEncoder.Encode(text, ClusterMap.Map, ClusterMap.MaxKeyLength);
                if (encoded != text) { __instance.text = encoded; Interlocked.Increment(ref _encodedGroups); }
                else Interlocked.Increment(ref _unmapped);
            }
            catch
            {
                // hot path: ห้ามให้ patch นี้ทำให้ UI พัง — ปล่อยข้อความเดิม
            }
            finally
            {
                PerfProbe.Record("TmpTextPatch.Postfix", t0);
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
