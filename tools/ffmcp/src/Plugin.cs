using System;
using System.IO;
using System.Security.Cryptography;
using MelonLoader;
using UnityEngine;

[assembly: MelonInfo(typeof(FFMcp.Plugin), "FFMcp Bridge", FFMcp.Plugin.Version, "mennz")]
[assembly: MelonGame("Crate Entertainment", "Farthest Frontier")]

namespace FFMcp
{
    /// <summary>
    /// Loopback control bridge so an external agent can read game state and drive the developer console
    /// without touching keyboard, mouse or window focus.
    /// All game calls stay on the main thread; the socket thread only parses and enqueues.
    /// </summary>
    public class Plugin : MelonMod
    {
        public const string Version = "0.1.0";
        public static Plugin Instance { get; private set; }

        /// <summary>True while the "Map" scene is active — every manager reference needs this.</summary>
        public static bool InGame { get; private set; }

        public override void OnInitializeMelon()
        {
            Instance = this;
            Config.Initialize();

            // Unity throttles the main loop when the window is not focused; the bridge must keep ticking.
            Application.runInBackground = true;
            LoggerInstance.Msg($"[FFMcp] runInBackground={Application.runInBackground}");

            if (!Config.Enabled.Value)
            {
                LoggerInstance.Msg("[FFMcp] bridge disabled in preferences (FFMcp.Enabled=false)");
                return;
            }

            string token = Config.Token.Value;
            if (string.IsNullOrEmpty(token))
            {
                token = NewToken();
                Config.Token.Value = token;
                MelonPreferences.Save();
            }

            Bridge.Start(Config.Port.Value, token);
            LoggerInstance.Msg($"[FFMcp] {Version} ready — token written to UserData\\MelonPreferences.cfg under [FFMcp]");
        }

        public override void OnUpdate()
        {
            Application.runInBackground = true;
            Bridge.Pump();
            TimeControl.Tick();
        }

        public override void OnSceneWasInitialized(int buildIndex, string sceneName)
        {
            InGame = sceneName == "Map";
            Re.Invalidate();
            if (!InGame) { TimeControl.OnSceneExit(); return; }
            LoggerInstance.Msg("[FFMcp] map scene ready");
        }

        public override void OnApplicationQuit() => Bridge.Stop();

        private static string NewToken()
        {
            var bytes = new byte[16];
            using (var rng = RandomNumberGenerator.Create()) rng.GetBytes(bytes);
            return BitConverter.ToString(bytes).Replace("-", string.Empty).ToLowerInvariant();
        }
    }
}
