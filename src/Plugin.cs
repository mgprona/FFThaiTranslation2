using System;
using System.IO;
using System.Reflection;
using FFThaiTranslation2.Core;
using FFThaiTranslation2.Localization;
using MelonLoader;

[assembly: MelonInfo(typeof(FFThaiTranslation2.Plugin), "FF Thai Translation 2", "0.1.0", "MennzKTR")]
[assembly: MelonGame("Crate Entertainment", "Farthest Frontier")]

namespace FFThaiTranslation2
{
    // Entry + composition root (ไม่มี business logic — ARCHITECTURE §2)
    public class Plugin : MelonMod
    {
        internal static string SpikeTestWord = "";

        public override void OnInitializeMelon()
        {
            ModLog.Init(LoggerInstance);
            ModLog.Raw("FF Thai Translation 2 v0.1.0"); // B-88: version 3 จุด (csproj/MelonInfo/log)

            SpikeTestWord = LoadTestWord();
            if (SpikeTestWord.Length == 0)
            {
                ModLog.I2("spike test data missing — injection disabled (G-01)"); // B-84 spirit: bail
                return;
            }
            I2Injector.Start(SpikeTestWord);
        }

        public override void OnSceneWasLoaded(int buildIndex, string sceneName) // B-03: re-inject ทุก scene
        {
            I2Injector.Start(SpikeTestWord);
        }

        private static string LoadTestWord()
        {
            try
            {
                var asm = Assembly.GetExecutingAssembly();
                foreach (var name in asm.GetManifestResourceNames())
                {
                    if (!name.EndsWith("spike_test.txt", StringComparison.Ordinal)) continue;
                    using (var stream = asm.GetManifestResourceStream(name))
                    using (var reader = new StreamReader(stream))
                        return reader.ReadToEnd().Trim();
                }
                ModLog.I2("spike_test resource not found");
            }
            catch (Exception e)
            {
                ModLog.I2("spike_test load failed: " + e.Message);
            }
            return "";
        }
    }
}
