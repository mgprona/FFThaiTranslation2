using System;
using System.Reflection;
using FFThaiTranslation2.Core;
using FFThaiTranslation2.Localization;
using FFThaiTranslation2.Patches;
using FFThaiTranslation2.Typography;
using MelonLoader;
using UnityEngine;

[assembly: MelonInfo(typeof(FFThaiTranslation2.Plugin), "FF Thai Translation 2", "4.0.3", "MennzKTR")]
[assembly: MelonGame("Crate Entertainment", "Farthest Frontier")]

namespace FFThaiTranslation2
{
    // Entry + composition root (ARCHITECTURE §7) — ไม่มี business logic
    public class Plugin : MelonMod
    {
        private static float _nextCmpSummary = 30f;

        public override void OnInitializeMelon()
        {
            ModLog.Init(LoggerInstance);
            ModLog.Raw("FF Thai Translation 2 v4.0.3"); // B-88: version 3 จุด (csproj/MelonInfo/log)

            if (HasConflictingMod1())
            {
                ModLog.Error("[CONFLICT] FFThaiTranslation (mod #1) is also loaded — disabling FFThaiTranslation2 to prevent I2/UI conflicts. Remove the old mod #1 DLL from Mods\\.");
                return;
            }

            FontService.ExtractBundledFonts(); // B-01 ลำดับ init
            ClusterMap.Load(Assembly.GetExecutingAssembly());
            if (!TranslationStore.Load(Assembly.GetExecutingAssembly())) return; // B-84: by-key ว่าง = bail ก่อน prefs/patches
            PreferencesStore.Init();
            PatchRegistrar.ApplyAll();
        }

        public override void OnSceneWasLoaded(int buildIndex, string sceneName) // B-03
        {
            if (TranslationStore.ByKeyCount == 0) return; // G-01
            I2Injector.Start();
            FontService.EnsureFallbackOnce(); // B-54
            FontService.ScanNow();
        }

        public override void OnUpdate()
        {
            if (TranslationStore.ByKeyCount == 0) return;
            long t0 = PerfProbe.Now;
            I2Injector.Tick(); // B-11
            PerfProbe.Record("I2Injector.Tick", t0);
            t0 = PerfProbe.Now;
            FontService.Tick(); // G-02
            PerfProbe.Record("FontService.Tick", t0);
            if (Time.unscaledTime >= _nextCmpSummary) // G5': สรุปครั้งเดียวหลัง 30s
            {
                _nextCmpSummary = float.MaxValue;
                ModLog.Cmp($"encoded groups: {TmpTextPatch.EncodedGroups} | unmapped: {TmpTextPatch.Unmapped}");
            }
        }

        private static bool HasConflictingMod1()
        {
            try
            {
                foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
                    if (string.Equals(asm.GetName().Name, "FFThaiTranslation", StringComparison.OrdinalIgnoreCase))
                        return true;
            }
            catch { }
            return false;
        }
    }
}
