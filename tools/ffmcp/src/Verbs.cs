using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using MelonLoader;
using UnityEngine;

namespace FFMcp
{
    /// <summary>Verb implementations. Everything here runs on the Unity main thread.</summary>
    internal static class Verbs
    {
        public static string Execute(string verb, string arg)
        {
            switch (verb)
            {
                case "ping": return Ping();
                case "state": return State();
                case "console": return Console(arg);
                case "cheat": return Cheat(arg);
                case "call": return CallVerb(arg);
                case "time": return Time(arg);
                case "load": return Load(arg);
                case "screenshot": return Screenshot(arg);
                case "dump": return Dump(arg);
                case "log": return Log(arg);
                case "lqa": return Lqa(arg);
                case "help": return Help();
                default: return Json.Err("unknown verb '" + verb + "'");
            }
        }

        // ---------- ping ----------

        private static string Ping()
        {
            return Json.Ok(Json.Obj(
                Json.S("mod", "FFMcpBridge"),
                Json.S("version", Plugin.Version),
                Json.B("inGame", Plugin.InGame),
                Json.S("unity", Application.unityVersion),
                Json.N("port", Bridge.Port),
                Json.N("handled", Bridge.Handled),
                Json.S("lastError", Bridge.LastError)));
        }

        // ---------- state ----------

        private static string State()
        {
            var tm = Re.Singleton("TimeManager");
            var date = Re.Get(tm, "currentDate");

            int villagers = 0;
            try
            {
                var vt = Re.Type("Villager");
                if (vt != null) villagers = UnityEngine.Object.FindObjectsOfType(vt).Length;
            }
            catch { }

            var gold = Re.Long(Re.Get(Re.Singleton("ExpenseManager"), "currentGoldStored"));
            var peak = Re.Long(Re.Get(Re.Singleton("ResourceManager"), "highestVillagerPopulation"));

            return Json.Ok(Json.Obj(
                Json.B("inGame", Plugin.InGame),
                Json.N("year", Re.Long(Re.Get(date, "year"))),
                Json.N("month", Re.Long(Re.Get(date, "month"))),
                Json.N("day", Re.Long(Re.Get(date, "dayOfMonth"))),
                Json.N("dayOfYear", Re.Long(Re.Get(date, "dayOfYear"))),
                Json.S("timeOfDay", Re.Str(Re.Get(date, "timeOfDay"))),
                Json.B("paused", (Re.Get(Re.Singleton("GameManager"), "paused") is bool gp && gp) ||
                                  (Re.Get(tm, "simulationPaused") is bool tp && tp)),
                Json.N("villagers", villagers),
                Json.N("peakPopulation", peak),
                Json.N("gold", gold)));
        }

        // ---------- console ----------

        private static string Console(string arg)
        {
            string cmd = (arg ?? string.Empty).Trim();
            string rest = string.Empty;
            int sp = cmd.IndexOf(' ');
            if (sp > 0) { rest = cmd.Substring(sp + 1); cmd = cmd.Substring(0, sp); }
            if (cmd.Length == 0) cmd = "status";

            var dc = Re.Singleton("SickDev.DevConsole.DevConsole");
            if (dc == null) return Json.Err("DevConsole not found (not in a map?)");

            switch (cmd)
            {
                case "status":
                {
                    var settings = Re.Get(dc, "settings") ?? StaticGet(dc.GetType(), "settings");
                    var openKey = Re.Str(Re.Get(settings, "openKey"));
                    int count = 0;
                    try
                    {
                        var cm = Re.Get(dc, "commandsManager") ?? StaticGet(dc.GetType(), "commandsManager");
                        var arr = cm?.GetType().GetMethod("GetCommands")?.Invoke(cm, null) as Array;
                        if (arr != null) count = arr.Length;
                    }
                    catch { }
                    return Json.Ok(Json.Obj(
                        Json.B("open", Re.Get(dc, "isOpen") is bool o && o),
                        Json.S("openKey", openKey),
                        Json.N("commandCount", count)));
                }
                case "open": Call(dc, "Open"); return Json.Ok(Json.Obj(Json.S("result", "open")));
                case "close": Call(dc, "Close"); return Json.Ok(Json.Obj(Json.S("result", "close")));
                case "toggle": Call(dc, "ToggleOpen"); return Json.Ok(Json.Obj(Json.S("result", "toggle")));
                case "list": return ListCommands(dc, rest);
                case "exec":
                    if (rest.Length == 0) return Json.Err("usage: console exec <command line>");
                    Call(dc, "ExecuteIfCommand", rest);
                    return Json.Ok(Json.Obj(Json.S("executed", rest)));
                default:
                    return Json.Err("usage: console status|open|close|toggle|exec <line>");
            }
        }

        private static string ListCommands(object dc, string filter)
        {
            var cm = Re.Get(dc, "commandsManager");
            var arr = cm?.GetType().GetMethod("GetCommands")?.Invoke(cm, null) as Array;
            var names = new System.Collections.Generic.List<string>();
            if (arr != null)
            {
                foreach (var c in arr)
                {
                    var n = Re.Str(Re.Get(c, "name"));
                    var cn = Re.Str(Re.Get(c, "className"));
                    var full = string.IsNullOrEmpty(cn) ? n : cn + "." + n;
                    if (string.IsNullOrEmpty(filter) || full.IndexOf(filter, StringComparison.OrdinalIgnoreCase) >= 0)
                        names.Add(full);
                }
            }
            return Json.Ok(Json.Obj(
                Json.N("count", names.Count),
                Json.S("names", string.Join(",", names.Take(400)))));
        }

        // ---------- cheat ----------
        private static string Cheat(string arg)
        {
            if (!Config.AllowCheat.Value)
                return Json.Err("cheat verb disabled (FFMcp.AllowCheat=false in MelonPreferences)");
            if (string.IsNullOrEmpty(arg)) return ListCheats();

            var parts = arg.Split('|');
            string name = parts[0].Trim();
            var rawArgs = parts.Skip(1).ToArray();

            var cm = Re.Singleton("CheatManager");
            if (cm == null) return Json.Err("CheatManager not found (not in a map?)");

            var methods = cm.GetType().GetMethods(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)
                .Where(m => m.Name == name && m.GetParameters().Length == rawArgs.Length)
                .ToArray();
            if (methods.Length == 0)
                return Json.Err("no method '" + name + "' with " + rawArgs.Length + " arg(s); call 'cheat' with no args to list");

            Exception last = null;
            foreach (var m in methods)
            {
                try
                {
                    var ps = m.GetParameters();
                    var converted = new object[ps.Length];
                    bool ok = true;
                    for (int i = 0; i < ps.Length; i++)
                    {
                        if (!TryConvert(rawArgs[i], ps[i].ParameterType, out converted[i])) { ok = false; break; }
                    }
                    if (!ok) continue;
                    var result = m.Invoke(cm, converted);
                    return Json.Ok(Json.Obj(Json.S("called", name), Json.S("result", Re.Str(result))));
                }
                catch (Exception e) { last = e; }
            }
            return Json.Err("invoke failed: " + (last?.InnerException?.Message ?? last?.Message ?? "no matching overload"));
        }

        private static string ListCheats()
        {
            var cm = Re.Singleton("CheatManager");
            if (cm == null) return Json.Err("CheatManager not found");
            var names = cm.GetType()
                .GetMethods(BindingFlags.Instance | BindingFlags.Public)
                .Where(m => !m.IsSpecialName && m.DeclaringType == cm.GetType())
                .Select(m => m.Name + "/" + m.GetParameters().Length)
                .Distinct().OrderBy(x => x);
            return Json.Ok(Json.Obj(Json.S("methods", string.Join(",", names))));
        }

        private static bool TryConvert(string raw, Type type, out object value)
        {
            value = null;
            try
            {
                if (type == typeof(string)) { value = raw; return true; }
                if (raw == "null" && !type.IsValueType) { value = null; return true; }
                if (type == typeof(int)) { value = int.Parse(raw, CultureInfo.InvariantCulture); return true; }
                if (type == typeof(uint)) { value = uint.Parse(raw, CultureInfo.InvariantCulture); return true; }
                if (type == typeof(float)) { value = float.Parse(raw, CultureInfo.InvariantCulture); return true; }
                if (type == typeof(double)) { value = double.Parse(raw, CultureInfo.InvariantCulture); return true; }
                if (type == typeof(bool)) { value = raw == "1" || raw.Equals("true", StringComparison.OrdinalIgnoreCase); return true; }
                if (type.IsEnum) { value = Enum.Parse(type, raw, true); return true; }
                return false;
            }
            catch { return false; }
        }

        // ---------- time ----------

        /// <summary>time status | time advance &lt;days&gt; [speed] | time reset</summary>
        private static string Time(string arg)
        {
            var parts = (arg ?? string.Empty).Trim().Split(' ');
            string sub = parts.Length > 0 && parts[0].Length > 0 ? parts[0] : "status";

            switch (sub)
            {
                case "status":
                    return TimeControl.Status();
                case "reset":
                    return TimeControl.Reset();
                case "advance":
                {
                    int days = 1;
                    float speed = 20f;
                    if (parts.Length > 1) int.TryParse(parts[1], out days);
                    if (parts.Length > 2) float.TryParse(parts[2], NumberStyles.Float, CultureInfo.InvariantCulture, out speed);
                    return TimeControl.Advance(days, speed);
                }
                default:
                    return Json.Err("usage: time status|advance <days> [speed]|reset");
            }
        }

        // ---------- screenshot ----------

        /// <summary>Captures the game backbuffer (works while the window is occluded).</summary>
        private static string Screenshot(string arg)
        {
            try
            {
                string mono = Directory.GetParent(Application.dataPath)?.FullName ?? string.Empty;
                string dir = Path.Combine(mono, "UserData", "FFMcp", "shots");
                Directory.CreateDirectory(dir);
                string file = Path.Combine(dir, "shot_" + DateTime.Now.ToString("yyyyMMdd_HHmmss_fff") + ".png");
                ScreenCapture.CaptureScreenshot(file);
                return Json.Ok(Json.Obj(Json.S("path", file)));
            }
            catch (Exception e) { return Json.Err(e.Message); }
        }

        // ---------- call ----------

        /// <summary>call TypeName|Method|arg1|arg2 — invokes a method on a live singleton (main thread).</summary>
        private static string CallVerb(string arg)
        {
            if (!Config.AllowCheat.Value)
                return Json.Err("call verb disabled (FFMcp.AllowCheat=false)");

            var parts = (arg ?? string.Empty).Split('|');
            if (parts.Length < 2) return Json.Err("usage: call TypeName|Method|arg1|arg2");

            string typeName = parts[0].Trim();
            string methodName = parts[1].Trim();
            var rawArgs = parts.Skip(2).ToArray();

            var target = Re.Singleton(typeName);
            var type = target?.GetType() ?? Re.Type(typeName);
            if (type == null) return Json.Err("type not found: " + typeName);

            var methods = type.GetMethods(BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)
                .Where(m => m.Name == methodName && m.GetParameters().Length == rawArgs.Length)
                .ToArray();
            if (methods.Length == 0)
                return Json.Err("no method " + typeName + "." + methodName + " with " + rawArgs.Length + " arg(s)");

            Exception last = null;
            foreach (var m in methods)
            {
                try
                {
                    var ps = m.GetParameters();
                    var converted = new object[ps.Length];
                    bool ok = true;
                    for (int i = 0; i < ps.Length; i++)
                        if (!TryConvert(rawArgs[i], ps[i].ParameterType, out converted[i])) { ok = false; break; }
                    if (!ok) continue;

                    var instance = m.IsStatic ? null : target;
                    if (!m.IsStatic && instance == null) return Json.Err("no live instance of " + typeName);
                    var result = m.Invoke(instance, converted);
                    return Json.Ok(Json.Obj(Json.S("called", typeName + "." + methodName), Json.S("result", Re.Str(result))));
                }
                catch (Exception e) { last = e; }
            }
            return Json.Err("invoke failed: " + (last?.InnerException?.Message ?? last?.Message ?? "no matching overload"));
        }

        // ---------- dump ----------

        private static string Dump(string arg)
        {
            string name = (arg ?? string.Empty).Trim();
            if (name.Length == 0) return Json.Err("usage: dump <TypeName>");

            var target = Re.Singleton(name);
            if (target == null) return Json.Err("no live instance of '" + name + "'");

            return Json.Ok(Json.Obj(
                Json.S("type", target.GetType().FullName ?? name),
                Json.S("fields", Re.Dump(target, 120))));
        }

        // ---------- load ----------

        /// <summary>load [path|Folder/Name] — starts a save from the main menu; no arg means the last one used.</summary>
        private static string Load(string arg)
        {
            if (Plugin.InGame) return Json.Err("already in a map; go back to the main menu first");

            string target = (arg ?? string.Empty).Trim().Trim('"');
            if (target.Length == 0)
                target = Re.Str(CallStatic("SaveManager", "GetLastUsedSavedGame"));
            else if (File.Exists(target))
            {
                // ...\Save\<folder>\<name>.sav -> "<folder>/<name>": the game indexes saves relative to Save/.
                string folder = Path.GetFileName(Path.GetDirectoryName(target));
                target = (string.IsNullOrEmpty(folder) ? string.Empty : folder + "/") + Path.GetFileNameWithoutExtension(target);
            }
            if (target.Length == 0) return Json.Err("no save given and none used yet");

            var meta = CallStatic("SaveManager", "LoadMetaData", target);
            if (meta == null) return Json.Err("save not found: " + target);

            var ssm = Re.Singleton("StartSceneManager");
            if (ssm == null) return Json.Err("StartSceneManager not found (not at the main menu?)");
            if (!TryCall(ssm, "StartGame", new[] { meta, (object)true }))
                return Json.Err("StartGame failed for " + target);

            return Json.Ok(Json.Obj(Json.S("loading", target), Json.B("started", true)));
        }

        private static object CallStatic(string typeName, string method, params object[] args)
        {
            var t = Re.Type(typeName);
            if (t == null) return null;
            try
            {
                var m = t.GetMethods(BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)
                    .FirstOrDefault(x => x.Name == method && x.GetParameters().Length == args.Length);
                return m?.Invoke(null, args);
            }
            catch (Exception e)
            {
                MelonLogger.Warning($"[FFMcp] {typeName}.{method} failed: {e.InnerException?.Message ?? e.Message}");
                return null;
            }
        }

        private static bool TryCall(object target, string method, object[] args)
        {
            try
            {
                var m = target.GetType()
                    .GetMethods(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)
                    .FirstOrDefault(x => x.Name == method && x.GetParameters().Length == args.Length);
                if (m == null) return false;
                m.Invoke(target, args);
                return true;
            }
            catch (Exception e)
            {
                MelonLogger.Warning($"[FFMcp] {method} failed: {e.InnerException?.Message ?? e.Message}");
                return false;
            }
        }

        // ---------- log ----------

        private static string Log(string arg)
        {
            int lines = 40;
            int.TryParse((arg ?? string.Empty).Trim(), out lines);
            if (lines <= 0) lines = 40;
            if (lines > 500) lines = 500;

            try
            {
                string mono = Directory.GetParent(Application.dataPath)?.FullName ?? string.Empty;
                string path = Path.Combine(mono, "MelonLoader", "Latest.log");
                if (!File.Exists(path)) return Json.Err("log not found: " + path);

                // MelonLoader keeps Latest.log open; a plain read is denied unless we share.
                var all = new List<string>();
                using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                using (var reader = new StreamReader(fs, Encoding.UTF8))
                {
                    string line;
                    while ((line = reader.ReadLine()) != null) all.Add(line);
                }

                var tail = new StringBuilder();
                foreach (var line in all.Skip(Math.Max(0, all.Count - lines)))
                    tail.AppendLine(line);
                return Json.Ok(Json.Obj(Json.S("path", path), Json.S("text", tail.ToString())));
            }
            catch (Exception e) { return Json.Err(e.Message); }
        }

        private static string Lqa(string arg)
        {
            string lang = string.Empty;
            try
            {
                var lm = Re.Type("I2.Loc.LocalizationManager");
                if (lm != null)
                {
                    var prop = lm.GetProperty("CurrentLanguage", BindingFlags.Static | BindingFlags.Public);
                    if (prop != null) lang = prop.GetValue(null, null) as string ?? string.Empty;
                }
            }
            catch { }

            int active = 0, thai = 0, pua = 0, rawOnly = 0, truncated = 0;
            var truncatedSamples = new List<string>();
            var rawSamples = new List<string>();

            foreach (var t in UnityEngine.Object.FindObjectsOfType<TMPro.TMP_Text>())
            {
                if (t == null || !t.gameObject.activeInHierarchy) continue;
                string txt = t.text;
                if (string.IsNullOrEmpty(txt)) continue;
                active++;

                bool hasThai = false, hasPua = false;
                for (int i = 0; i < txt.Length; i++)
                {
                    char c = txt[i];
                    if (c >= '\u0E00' && c <= '\u0E7F') hasThai = true;
                    else if (c >= '\uE000' && c <= '\uF8FF') hasPua = true;
                }
                if (hasThai || hasPua) thai++;
                if (hasPua) pua++;
                if (hasThai && !hasPua)
                {
                    rawOnly++;
                    if (rawSamples.Count < 20)
                        rawSamples.Add("\"" + Json.Esc(t.gameObject.name + ": " + TruncateSnippet(txt, 60)) + "\"");
                }
                if (t.isTextTruncated || t.isTextOverflowing)
                {
                    truncated++;
                    if (truncatedSamples.Count < 20)
                        truncatedSamples.Add("\"" + Json.Esc(t.gameObject.name + ": " + TruncateSnippet(txt, 60)) + "\"");
                }
            }

            return Json.Ok(Json.Obj(
                Json.S("language", lang),
                Json.N("activeTexts", active),
                Json.N("thaiTexts", thai),
                Json.N("puaEncodedTexts", pua),
                Json.N("rawThaiOnly", rawOnly),
                Json.N("truncatedCount", truncated),
                "\"truncatedSamples\":[" + string.Join(",", truncatedSamples) + "]",
                "\"rawSamples\":[" + string.Join(",", rawSamples) + "]"));
        }

        private static string TruncateSnippet(string s, int max)
        {
            s = s.Replace("\r", " ").Replace("\n", " ");
            return s.Length <= max ? s : s.Substring(0, max) + "...";
        }

        private static string Help()
        {
            return Json.Ok(Json.Obj(Json.S("verbs",
                "ping | state | console status|open|close|toggle|list|exec <line> | cheat [Name|arg1|arg2] | call Type|Method|args | time status|advance <days> [speed]|reset | load [path] | screenshot | dump <TypeName> | log [n] | lqa")));
        }

        // ---------- helpers ----------

        private static object StaticGet(Type type, string prop)
        {
            try
            {
                var p = type.GetProperty(prop, BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
                if (p != null) return p.GetValue(null, null);
            }
            catch { }
            return null;
        }

        private static object Call(object target, string method, params object[] args)
        {
            try
            {
                var m = target.GetType()
                    .GetMethods(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)
                    .FirstOrDefault(x => x.Name == method && x.GetParameters().Length == args.Length);
                return m?.Invoke(target, args);
            }
            catch (Exception e)
            {
                MelonLogger.Warning($"[FFMcp] {method} failed: {e.InnerException?.Message ?? e.Message}");
                return null;
            }
        }
    }
}
