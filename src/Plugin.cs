using System.Reflection;
using FFThaiTranslation2.Core;
using FFThaiTranslation2.Localization;
using FFThaiTranslation2.Patches;
using FFThaiTranslation2.Typography;
using MelonLoader;

[assembly: MelonInfo(typeof(FFThaiTranslation2.Plugin), "FF Thai Translation 2", "1.0.0", "MennzKTR")]
[assembly: MelonGame("Crate Entertainment", "Farthest Frontier")]

namespace FFThaiTranslation2
{
    // Entry + composition root (ARCHITECTURE §7) — ไม่มี business logic
    public class Plugin : MelonMod
    {
        public override void OnInitializeMelon()
        {
            ModLog.Init(LoggerInstance);
            ModLog.Raw("FF Thai Translation 2 v1.0.0"); // B-88: version 3 จุด (csproj/MelonInfo/log)

            FontService.ExtractBundledFont(); // B-01 ลำดับ init
            if (!TranslationStore.Load(Assembly.GetExecutingAssembly())) return; // B-84: by-key ว่าง = bail ก่อน prefs/patches
            PreferencesStore.Init();
            PatchRegistrar.ApplyAll();
        }

        public override void OnSceneWasLoaded(int buildIndex, string sceneName) // B-03
        {
            if (TranslationStore.ByKeyCount == 0) return; // G-01
            I2Injector.Start();
            FontService.EnsureFallbackOnce(); // B-54
        }

        public override void OnUpdate()
        {
            I2Injector.Tick(); // B-11
            FontService.Tick(); // G-02
        }
    }
}
