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
    }
}
