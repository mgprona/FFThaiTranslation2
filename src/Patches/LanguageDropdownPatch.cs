using FFThaiTranslation2.Core;

namespace FFThaiTranslation2.Patches
{
    // postfix target: SetLanguageDropdown.OnValueChanged (B-39) — หน้า start screen
    // ตั้ง CurrentLanguage ตรงๆ โดยไม่ผ่าน persistence ของม็อด จึงต้อง sync + save ที่นี่
    internal static class LanguageDropdownPatch
    {
        public static void Postfix()
        {
            try
            {
                LanguageState.Refresh();
                PreferencesStore.SaveCurrentLanguage();
            }
            catch { }
        }
    }
}
