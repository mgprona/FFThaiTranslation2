using MelonLoader;

namespace FFThaiTranslation2.Core
{
    // จุดเดียวที่ถือ MelonLogger.Instance — prefix ตาม ADR-8 เพื่อเทียบ log กับ mod #1
    // Spike มีแค่ I2 — Phase 2 เพิ่ม Pref/Lang/Font/Dump helpers
    internal static class ModLog
    {
        private static MelonLogger.Instance _log;

        public static void Init(MelonLogger.Instance logger) => _log = logger;

        public static void Raw(string message) => _log?.Msg(message);
        public static void I2(string message) => _log?.Msg("[I2] " + message);
    }
}
