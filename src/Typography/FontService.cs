using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using FFThaiTranslation2.Core;
using MelonLoader;
using TMPro;
using UnityEngine;

namespace FFThaiTranslation2.Typography
{
    // แตกฟอนต์ embedded 10 น้ำหนัก + TMP fallback + weight table + late-font guard (B-51..B-58, G-02)
    internal static class FontService
    {
        private static readonly string[] Styles =
        {
            "Thin", "ExtraLight", "Light", "Regular", "Medium",
            "SemiBold", "Bold", "ExtraBold", "Italic", "BoldItalic",
        };

        // slot ของ fontWeightTable = TmpFontWeights.TableIndex (index 1..9); ไม่มี Black → ExtraBold
        private static readonly TMPro.FontWeight[] WeightSlots =
        {
            TMPro.FontWeight.Thin, TMPro.FontWeight.ExtraLight, TMPro.FontWeight.Light,
            TMPro.FontWeight.Regular, TMPro.FontWeight.Medium, TMPro.FontWeight.SemiBold,
            TMPro.FontWeight.Bold, TMPro.FontWeight.Heavy, TMPro.FontWeight.Black,
        };
        private static readonly string[] SlotStyles =
            { "Regular", "Regular", "Regular", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "ExtraBold" };
        private static readonly string[] SlotItalicStyles =
            { null, null, null, "Italic", null, null, "BoldItalic", null, null };

        private static readonly Dictionary<string, TMP_FontAsset> _assets = new Dictionary<string, TMP_FontAsset>();
        private static readonly Dictionary<int, bool> _thaiMaterialIsHeavy = new Dictionary<int, bool>();
        private static readonly HashSet<int> _tunedFallbackIds = new HashSet<int>();
        private static readonly FieldInfo WeightTableField = typeof(TMP_FontAsset).GetField(
            "m_FontWeightTable", BindingFlags.NonPublic | BindingFlags.Instance);
        private static TMP_FontAsset _regular;
        private static string _cacheDir;
        private static bool _coroutineStarted;
        private static bool _weightFailureLogged;
        private static float _nextLateScan;
        private const float FallbackScanInterval = 30f;

        public static void ExtractBundledFonts() // B-51, C7: อิง Assembly.Location
        {
            try
            {
                string modDir = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
                _cacheDir = Path.Combine(modDir, "_FFThai2Cache");
                Directory.CreateDirectory(_cacheDir);

                int ready = 0;
                foreach (string style in Styles)
                {
                    string name = "Sarabun-" + style + "-thai.ttf";
                    using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("FFThaiTranslation2.fonts." + name))
                    {
                        if (stream == null) { ModLog.Error("[FONT] embedded asset missing: " + name); continue; }
                        using (var fs = File.Create(Path.Combine(_cacheDir, name)))
                            stream.CopyTo(fs);
                        ready++;
                    }
                }
                ModLog.Font($"Thai assets ready: {ready}");
            }
            catch (Exception e) { ModLog.Error("[FONT] Extract failed: " + e.Message); }
        }

        public static void EnsureFallbackOnce() // B-54: เริ่มครั้งเดียวต่อ session
        {
            if (_coroutineStarted) return;
            _coroutineStarted = true;
            MelonCoroutines.Start(FixFontCoroutine());
        }

        private static IEnumerator FixFontCoroutine()
        {
            yield return new WaitForSeconds(2f);
            CreateThaiAssets();
            if (_regular == null) { ModLog.Font("No Thai font available"); yield break; }
            ScanNow();
        }

        private static void CreateThaiAssets()
        {
            if (string.IsNullOrEmpty(_cacheDir)) return;
            foreach (string style in Styles)
            {
                var font = CreateFontFromFile(Path.Combine(_cacheDir, "Sarabun-" + style + "-thai.ttf"), style);
                if (font == null) { ModLog.Error("[FONT] create failed: Sarabun-" + style); continue; }
                font.name = "FFThai-" + style; // B-57
                UnityEngine.Object.DontDestroyOnLoad(font);
                _assets[style] = font;
            }
            _assets.TryGetValue("Regular", out _regular);
        }

        // G-02 (audit §5.1): สแกนฟอนต์ทันทีเมื่อโหลด scene / เปิด Settings และ fallback ทุก 30s ใน OnUpdate
        public static void ScanNow()
        {
            if (_regular == null) return;
            _nextLateScan = Time.unscaledTime + FallbackScanInterval;
            ApplyToAllFonts();
        }

        public static void Tick()
        {
            if (_regular == null || Time.unscaledTime < _nextLateScan) return;
            ScanNow();
        }

        public static void ApplyToAllFonts()
        {
            int fallbackAdded = 0, weightsUpdated = 0;
            foreach (var f in Resources.FindObjectsOfTypeAll<TMP_FontAsset>())
            {
                if (f == null || IsThaiAsset(f)) continue;
                if (f.fallbackFontAssetTable == null) f.fallbackFontAssetTable = new List<TMP_FontAsset>();
                var fallback = FallbackFor(f);
                if (fallback != null && !HasThaiFallback(f.fallbackFontAssetTable))
                {
                    f.fallbackFontAssetTable.Add(fallback);
                    fallbackAdded++;
                } // B-58
                if (EnsureWeightTables(f)) weightsUpdated++;
            }
            if (fallbackAdded > 0) ModLog.Font($"Thai fallback added to {fallbackAdded} TMP fonts");
            if (weightsUpdated > 0) ModLog.Font($"weight tables updated on {weightsUpdated} TMP fonts");
        }

        private static TMP_FontAsset CreateFontFromFile(string path, string style) // B-56
        {
            try
            {
                if (!File.Exists(path)) return null;
                Font f = new Font(path);
                if (f == null) return null;
                var asset = TMP_FontAsset.CreateFontAsset(f, 90, 9,
                    UnityEngine.TextCore.LowLevel.GlyphRenderMode.SDFAA, 1024, 1024, AtlasPopulationMode.Dynamic);
                if (asset == null) return null;
                asset.isMultiAtlasTexturesEnabled = true;

                if (asset.material != null)
                {
                    bool isHeavy = IsHeavyStyle(style);
                    asset.material.name = "FFThai-" + style;
                    if (asset.material.HasProperty(ShaderUtilities.ID_Sharpness))
                        asset.material.SetFloat(ShaderUtilities.ID_Sharpness, 0.35f);
                    if (asset.material.HasProperty(ShaderUtilities.ID_FaceDilate))
                        asset.material.SetFloat(ShaderUtilities.ID_FaceDilate, isHeavy ? 0.03f : 0.08f);
                    _thaiMaterialIsHeavy[asset.material.GetInstanceID()] = isHeavy;
                }
                if (asset.atlasTexture != null)
                {
                    asset.atlasTexture.anisoLevel = 4;
                    asset.atlasTexture.mipMapBias = -0.5f;
                }
                return asset;
            }
            catch { return null; }
        }

        // TMP maps FontWeight enum (100..900) to fontWeightTable index 1..9
        // (TMP_FontAssetUtilities.GetCharacterFromFontAsset_Internal switch) — pure + guard-tested
        private static int WeightTableIndex(TMPro.FontWeight w) => TmpFontWeights.TableIndex((int)w);

        // ARCHITECTURE: TMP เจอ <b> → FontWeight.Bold → อ่าน m_FontWeightTable ช่อง 700 (index 7)
        // เติมทุก slot 1-9 จากฟอนต์ไทยจริง + italic slot 400 (Italic) / 700 (BoldItalic) — คืนค่า true เมื่อมีการเปลี่ยน
        private static bool EnsureWeightTables(TMP_FontAsset f)
        {
            try
            {
                if (WeightTableField == null) { LogWeightFailure("m_FontWeightTable not found"); return false; }
                var table = WeightTableField.GetValue(f) as Array;
                if (table == null || table.Length < 10)
                {
                    var resized = Array.CreateInstance(typeof(TMP_FontWeightPair), 10);
                    if (table != null) Array.Copy(table, resized, table.Length);
                    table = resized;
                    WeightTableField.SetValue(f, table);
                }

                bool changed = false;
                for (int i = 0; i < WeightSlots.Length; i++)
                {
                    int idx = WeightTableIndex(WeightSlots[i]);
                    var pair = (TMP_FontWeightPair)table.GetValue(idx);
                    var regular = AssetFor(SlotStyles[i]);
                    var italic = AssetFor(SlotItalicStyles[i]);
                    bool slotChanged = false;
                    if (regular != null && pair.regularTypeface != regular) { pair.regularTypeface = regular; slotChanged = true; }
                    if (italic != null && pair.italicTypeface != italic) { pair.italicTypeface = italic; slotChanged = true; }
                    if (slotChanged)
                    {
                        table.SetValue(pair, idx);
                        changed = true;
                    }
                }
                return changed;
            }
            catch (Exception e) { LogWeightFailure(e.Message); return false; }
        }

        private static TMP_FontAsset AssetFor(string style)
        {
            if (style != null && _assets.TryGetValue(style, out var asset)) return asset;
            return null;
        }

        private static TMP_FontAsset FallbackFor(TMP_FontAsset f)
        {
            string style = TmpFontWeights.FallbackStyleFor(f.name, f.faceInfo.styleName);
            return AssetFor(style) ?? _regular;
        }

        private static bool HasThaiFallback(List<TMP_FontAsset> list)
        {
            for (int i = 0; i < list.Count; i++)
                if (list[i] != null && IsThaiAsset(list[i])) return true;
            return false;
        }

        private static bool IsThaiAsset(TMP_FontAsset f) =>
            f.name != null && f.name.StartsWith("FFThai-", StringComparison.Ordinal);

        private static bool IsHeavyStyle(string style) =>
            style == "SemiBold" || style == "Bold" || style == "ExtraBold" || style == "BoldItalic";

        private static bool IsHeavyName(string name) =>
            name != null && (name.EndsWith("-SemiBold", StringComparison.Ordinal)
                || name.EndsWith("-Bold", StringComparison.Ordinal)
                || name.EndsWith("-ExtraBold", StringComparison.Ordinal)
                || name.EndsWith("-BoldItalic", StringComparison.Ordinal));

        public static bool TryGetThaiHeavy(TMP_FontAsset f, out bool isHeavy)
        {
            if (f != null && IsThaiAsset(f))
            {
                isHeavy = IsHeavyName(f.name);
                return true;
            }
            isHeavy = false;
            return false;
        }

        public static bool TryGetThaiHeavy(Material targetMat, out bool isHeavy)
        {
            if (targetMat == null) { isHeavy = false; return false; }
            if (_thaiMaterialIsHeavy.TryGetValue(targetMat.GetInstanceID(), out isHeavy)) return true;
            if (targetMat.name != null && targetMat.name.StartsWith("FFThai-", StringComparison.Ordinal))
            {
                isHeavy = IsHeavyName(targetMat.name);
                return true;
            }
            isHeavy = false;
            return false;
        }

        // TMP_MaterialManager.CopyMaterialPresetProperties จะทับค่า material ไทยด้วย preset ของฟอนต์อังกฤษ
        // → คืน _Sharpness / _FaceDilate และลด _OutlineWidth ของฟอนต์อังกฤษไม่ให้ขอบดำกินเส้นสระไทย
        public static void TuneFallbackMaterial(Material mat, bool isHeavy)
        {
            if (mat == null || !_tunedFallbackIds.Add(mat.GetInstanceID())) return;

            if (mat.HasProperty(ShaderUtilities.ID_Sharpness))
                mat.SetFloat(ShaderUtilities.ID_Sharpness, 0.35f);

            float minDilate = isHeavy ? 0.03f : 0.08f;
            bool hasDilate = mat.HasProperty(ShaderUtilities.ID_FaceDilate);
            float curDilate = hasDilate ? mat.GetFloat(ShaderUtilities.ID_FaceDilate) : 0f;

            bool hasOutline = mat.IsKeywordEnabled(ShaderUtilities.Keyword_Outline)
                && mat.HasProperty(ShaderUtilities.ID_OutlineWidth);
            float outline = hasOutline ? mat.GetFloat(ShaderUtilities.ID_OutlineWidth) : 0f;

            if (outline > 0.001f)
            {
                // ขอบดำของฟอนต์อังกฤษหนาเกินสำหรับสโตรกไทย → ลดขอบและดัน _FaceDilate ออกด้านนอกไม่ให้ขอบกินตัวอักษร
                float cappedOutline = Mathf.Min(outline * 0.6f, 0.14f);
                mat.SetFloat(ShaderUtilities.ID_OutlineWidth, cappedOutline);
                if (hasDilate)
                {
                    float compensated = Mathf.Clamp(Mathf.Max(curDilate, minDilate) + cappedOutline * 0.5f, minDilate, 0.22f);
                    mat.SetFloat(ShaderUtilities.ID_FaceDilate, compensated);
                }
            }
            else if (hasDilate && curDilate < minDilate)
            {
                mat.SetFloat(ShaderUtilities.ID_FaceDilate, minDilate);
            }
        }

        private static void LogWeightFailure(string message)
        {
            if (_weightFailureLogged) return;
            _weightFailureLogged = true;
            ModLog.Error("[FONT] weight-table update failed: " + message);
        }
    }
}
