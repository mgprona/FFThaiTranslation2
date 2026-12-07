using System;
using FFThaiTranslation2.Core;
using FFThaiTranslation2.Typography;
using TMPro;
using UnityEngine;

namespace FFThaiTranslation2.Patches
{
    // Postfix on TMP_MaterialManager.GetFallbackMaterial overloads (manual registration, ADR-3)
    internal static class TmpMaterialPatch
    {
        private static bool _errorLogged;

        public static void PostfixByFontAsset(TMP_FontAsset fontAsset, Material __result)
        {
            try
            {
                if (FontService.TryGetThaiHeavy(fontAsset, out bool isHeavy))
                    FontService.TuneFallbackMaterial(__result, isHeavy);
            }
            catch (Exception e) { LogOnce(e); }
        }

        public static void PostfixByMaterial(Material targetMaterial, Material __result)
        {
            try
            {
                if (FontService.TryGetThaiHeavy(targetMaterial, out bool isHeavy))
                    FontService.TuneFallbackMaterial(__result, isHeavy);
            }
            catch (Exception e) { LogOnce(e); }
        }

        private static void LogOnce(Exception e)
        {
            if (_errorLogged) return;
            _errorLogged = true;
            ModLog.Warning("[FONT] fallback material tune failed: " + e.Message);
        }
    }
}
