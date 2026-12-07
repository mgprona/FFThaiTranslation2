using System;

namespace FFThaiTranslation2.Typography
{
    // TMP (Unity.TextMeshPro 3.0.6, TMP_FontAssetUtilities.GetCharacterFromFontAsset_Internal)
    // maps CSS weight -> m_FontWeightTable slot with a switch, NOT weight/100 - 1:
    //   Thin=100 -> 1, ExtraLight=200 -> 2, Light=300 -> 3, Regular=400 -> 4,
    //   Medium=500 -> 5, SemiBold=600 -> 6, Bold=700 -> 7, Heavy=800 -> 8, Black=900 -> 9
    // Index 0 is unused (unknown weights default to 4 in TMP).
    //
    // Pure by contract: this file must NOT reference Unity/MelonLoader/Harmony — it is
    // compiled into both the mod (net472) and the net10 parity harness (tools/parity_check).
    public static class TmpFontWeights
    {
        public static int TableIndex(int cssWeight) => cssWeight / 100;

        // แมปชื่อ/สไตล์ของ TMP_FontAsset เกม → สไตล์ Sarabun fallback ที่สมดุลกับฟอนต์ต้นฉบับ
        // (ฟอนต์เกมที่ชื่อ Bold เช่น NotoSerif-Bold SDF ใช้ SemiBold เพื่อให้สอดคล้องความหนาฟอนต์ serif
        //  และยังเปิดช่วงให้แท็ก <b> ขึ้นไปเป็น Bold 700 ได้ชัดเจน)
        public static string FallbackStyleFor(string fontName, string styleName)
        {
            string hint = (fontName ?? string.Empty) + " " + (styleName ?? string.Empty);
            bool italic = ContainsCI(hint, "Italic") || ContainsCI(hint, "Oblique");
            bool extraHeavy = ContainsCI(hint, "ExtraBold") || ContainsCI(hint, "Black") || ContainsCI(hint, "Heavy");
            bool semiBold = ContainsCI(hint, "SemiBold") || ContainsCI(hint, "DemiBold");
            bool bold = ContainsCI(hint, "Bold");

            if (italic) return (extraHeavy || semiBold || bold) ? "BoldItalic" : "Italic";
            if (extraHeavy) return "Bold";
            if (semiBold || bold) return "SemiBold";
            if (ContainsCI(hint, "Medium")) return "Medium";
            return "Regular";
        }

        private static bool ContainsCI(string haystack, string needle) =>
            haystack.IndexOf(needle, StringComparison.OrdinalIgnoreCase) >= 0;
    }
}
