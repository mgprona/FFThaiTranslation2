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
    // แตกฟอนต์ embedded + TMP fallback + late-font guard (B-51..B-58, G-02)
    internal static class FontService
    {
        private static string _cachedPath;
        private static TMP_FontAsset _thaiFont;
        private static bool _coroutineStarted;
        private static float _nextLateScan;

        public static void ExtractBundledFont() // B-51, C7: อิง Assembly.Location
        {
            try
            {
                string modDir = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
                string cacheDir = Path.Combine(modDir, "_FFThai2Cache");
                Directory.CreateDirectory(cacheDir);
                string dest = Path.Combine(cacheDir, "thai_font.ttf");

                using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("FFThaiTranslation2.thai_font.ttf"))
                {
                    if (stream == null)
                    {
                        ModLog.Font("Embedded font not found (Phase 3 pending) — OS fallbacks only"); // B-52
                        return;
                    }
                    using (var fs = File.Create(dest))
                        stream.CopyTo(fs);
                }
                _cachedPath = dest;
                ModLog.Font("Extracted embedded Thai font to " + dest);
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
            TMP_FontAsset font = null;
            if (!string.IsNullOrEmpty(_cachedPath) && File.Exists(_cachedPath)) font = CreateFontFromFile(_cachedPath);
            if (font == null) font = CreateFontFromFile(@"C:\Windows\Fonts\Garuda.ttf"); // B-55
            if (font == null) font = CreateFontFromFile(@"C:\Windows\Fonts\tahoma.ttf");
            if (font == null) font = CreateFontFromFile("/usr/share/fonts/truetype/tlwg/Garuda.ttf");
            if (font == null) font = CreateFontFromFile("/usr/share/fonts/TTF/tahoma.ttf");
            if (font == null) { ModLog.Font("No Thai font available"); yield break; }

            font.name = "ThaiFallback"; // B-57
            UnityEngine.Object.DontDestroyOnLoad(font);
            _thaiFont = font;
            RegisterOnAllFonts(font); // B-58
        }

        // G-02 (audit §5.1): ฟอนต์ที่ถูกสร้างหลังรอบแรกต้องได้ fallback ด้วย — เรียกจาก OnUpdate
        public static void Tick()
        {
            if (_thaiFont == null) return;
            if (Time.unscaledTime < _nextLateScan) return;
            _nextLateScan = Time.unscaledTime + 5f;
            RegisterOnAllFonts(_thaiFont);
        }

        private static void RegisterOnAllFonts(TMP_FontAsset thaiFont)
        {
            int added = 0;
            foreach (var f in Resources.FindObjectsOfTypeAll<TMP_FontAsset>())
            {
                if (f == null || f == thaiFont) continue;
                if (f.fallbackFontAssetTable == null) f.fallbackFontAssetTable = new List<TMP_FontAsset>();
                if (!f.fallbackFontAssetTable.Contains(thaiFont)) { f.fallbackFontAssetTable.Add(thaiFont); added++; }
            }
            if (added > 0) ModLog.Font($"Thai fallback added to {added} TMP fonts");
        }

        private static TMP_FontAsset CreateFontFromFile(string path) // B-56
        {
            try
            {
                if (!File.Exists(path)) return null;
                Font f = new Font(path);
                if (f == null) return null;
                return TMP_FontAsset.CreateFontAsset(f, 90, 9,
                    UnityEngine.TextCore.LowLevel.GlyphRenderMode.SDFAA, 1024, 1024, AtlasPopulationMode.Dynamic);
            }
            catch { return null; }
        }
    }
}
