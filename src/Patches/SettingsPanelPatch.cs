using System;
using FFThaiTranslation2.Core;
using FFThaiTranslation2.Typography;
using FFThaiTranslation2.Ui;

namespace FFThaiTranslation2.Patches
{
    // postfix targets: UISettingsPanel.SetInitialState / SetLanguageToggles (B-38)
    internal static class SettingsPanelPatch
    {
        public static void OnSetInitialState(object __instance)
        {
            try
            {
                LanguageToggle.CreateOrSync(__instance);
                FontService.ScanNow();
            }
            catch (Exception e) { ModLog.Error("[LANG] " + e); }
        }

        public static void OnSetLanguageToggles(object __instance)
        {
            try { LanguageToggle.Sync(__instance); }
            catch (Exception e) { ModLog.Error("[LANG] " + e); }
        }
    }
}
