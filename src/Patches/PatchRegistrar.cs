using System;
using System.Reflection;
using FFThaiTranslation2.Core;
using HarmonyLib;
using TMPro;
using UnityEngine;

namespace FFThaiTranslation2.Patches
{
    // Manual registration เท่านั้น (ADR-3): assembly ต้องไม่มี [HarmonyPatch] — target หาย = degrade
    internal static class PatchRegistrar
    {
        public static void ApplyAll()
        {
            var harmony = new HarmonyLib.Harmony("com.mennz.ffthai2");

            try
            {
                var setter = AccessTools.PropertySetter(typeof(TMP_Text), "text");
                if (setter != null)
                    harmony.Patch(setter, postfix: new HarmonyMethod(AccessTools.Method(typeof(TmpTextPatch), nameof(TmpTextPatch.Postfix))));
                else
                    ModLog.Warning("[PATCH] TMP_Text.text setter not found — adjuster disabled");
            }
            catch (Exception e) { ModLog.Warning("[PATCH] TMP text patch failed: " + e.Message); }

            TryPatch(harmony,
                AccessTools.Method(typeof(TMP_MaterialManager), "GetFallbackMaterial", new[] { typeof(TMP_FontAsset), typeof(Material), typeof(int) }),
                typeof(TmpMaterialPatch), nameof(TmpMaterialPatch.PostfixByFontAsset), "TMP_MaterialManager.GetFallbackMaterial(fontAsset)");
            TryPatch(harmony,
                AccessTools.Method(typeof(TMP_MaterialManager), "GetFallbackMaterial", new[] { typeof(Material), typeof(Material) }),
                typeof(TmpMaterialPatch), nameof(TmpMaterialPatch.PostfixByMaterial), "TMP_MaterialManager.GetFallbackMaterial(material)");

            TryPatch(harmony, GameBridge.GetPanelSetInitialStateMethod(), typeof(SettingsPanelPatch), nameof(SettingsPanelPatch.OnSetInitialState), "UISettingsPanel.SetInitialState");
            TryPatch(harmony, GameBridge.GetPanelSetLanguageTogglesMethod(), typeof(SettingsPanelPatch), nameof(SettingsPanelPatch.OnSetLanguageToggles), "UISettingsPanel.SetLanguageToggles");
            TryPatch(harmony, GameBridge.GetDropdownOnValueChangedMethod(), typeof(LanguageDropdownPatch), nameof(LanguageDropdownPatch.Postfix), "SetLanguageDropdown.OnValueChanged");
        }

        private static void TryPatch(HarmonyLib.Harmony harmony, MethodInfo target, Type patchType, string postfixName, string label)
        {
            if (target == null)
            {
                ModLog.Warning("[PATCH] " + label + " not found — feature degraded");
                return;
            }
            try
            {
                harmony.Patch(target, postfix: new HarmonyMethod(AccessTools.Method(patchType, postfixName)));
            }
            catch (Exception e) { ModLog.Warning("[PATCH] " + label + " failed: " + e.Message); }
        }
    }
}
