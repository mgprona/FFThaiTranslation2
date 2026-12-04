using MelonLoader;

namespace FFThaiTranslation2.Core
{
    // จุดเดียวที่ถือ MelonLogger.Instance — prefix ตาม ADR-8 เพื่อเทียบ log กับ mod #1
    internal static class ModLog
    {
        private static MelonLogger.Instance _log;

        public static void Init(MelonLogger.Instance logger) => _log = logger;

        public static void Raw(string message) => _log?.Msg(message);
        public static void I2(string message) => _log?.Msg("[I2] " + message);
        public static void Pref(string message) => _log?.Msg("[PREF] " + message);
        public static void Lang(string message) => _log?.Msg("[LANG] " + message);
        public static void Font(string message) => _log?.Msg("[FONT] " + message);
        public static void Cmp(string message) => _log?.Msg("[CMP] " + message);
        public static void Perf(string message) => _log?.Msg("[PERF] " + message);
        public static void Dump(string message) => _log?.Msg("[DUMP] " + message);
        public static void EnQuestion(string message) => _log?.Msg("[EN?] " + message);
        public static void Warning(string message) => _log?.Warning(message);
        public static void Error(string message) => _log?.Error(message);
    }
}
