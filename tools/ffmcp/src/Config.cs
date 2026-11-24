using MelonLoader;

namespace FFMcp
{
    /// <summary>Every persisted option lives here. Modules never create their own entries.</summary>
    public static class Config
    {
        private static MelonPreferences_Category _cat;
        private static MelonPreferences_Entry<bool> _enabled;
        private static MelonPreferences_Entry<bool> _allowCheat;
        private static MelonPreferences_Entry<int> _port;
        private static MelonPreferences_Entry<string> _token;

        public static MelonPreferences_Entry<bool> Enabled => _enabled;
        public static MelonPreferences_Entry<bool> AllowCheat => _allowCheat;
        public static MelonPreferences_Entry<int> Port => _port;
        public static MelonPreferences_Entry<string> Token => _token;

        public static void Initialize()
        {
            _cat = MelonPreferences.CreateCategory("FFMcp", "Farthest Frontier MCP bridge");
            _enabled = _cat.CreateEntry("Enabled", true, "Enable bridge", "Loopback TCP server for agent control.");
            _allowCheat = _cat.CreateEntry("AllowCheat", true, "Allow cheat verb", "Exposes CheatManager methods over the bridge.");
            _port = _cat.CreateEntry("Port", 47821, "Port", "Must match the MCP server config.");
            _token = _cat.CreateEntry("Token", string.Empty, "Token", "Auto-generated on first run; required by every request.");
        }
    }
}
