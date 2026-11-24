using System;
using MelonLoader;
using UnityEngine;

namespace FFMcp
{
    /// <summary>
    /// Accelerates the game's own clock instead of faking dates: the timeScales array is widened and
    /// TimeManager.SetTimeScale drives the normal simulation, so day/month/year events still fire in order.
    /// </summary>
    internal static class TimeControl
    {
        private static float[] _originalScales;
        private static float _targetAbsDay;
        private static bool _running;
        private static bool _easing;

        public static string Status()
        {
            var tm = Re.Singleton("TimeManager");
            if (tm == null) return Json.Err("TimeManager not found");
            return Json.Ok(Json.Obj(
                Json.S("absDay", AbsDay(tm).ToString("0.##")),
                Json.S("date", DateText(tm)),
                Json.B("advancing", _running),
                Json.N("remainingDays", _running ? (long)Math.Max(0f, _targetAbsDay - AbsDay(tm)) : 0),
                Json.S("timeScale", Re.Str(Time.timeScale))));
        }

        /// <summary>Advance the calendar by whole days, using a widened time scale.</summary>
        public static string Advance(int days, float speed)
        {
            var tm = Re.Singleton("TimeManager");
            if (tm == null) return Json.Err("TimeManager not found");
            if (days <= 0) return Json.Err("days must be > 0");
            // The game pauses itself when the window loses focus; advancing means the clock must move.
            var gm = Re.Singleton("GameManager");
            if (gm != null && Re.Get(gm, "paused") is bool paused && paused) Call(gm, "SetPaused", false);

            var scales = Re.Get(tm, "timeScales") as float[];
            if (scales == null || scales.Length == 0) return Json.Err("timeScales not readable");

            if (_originalScales == null) _originalScales = (float[])scales.Clone();

            float s = speed <= 1f ? 20f : speed;
            scales[scales.Length - 1] = s;
            Call(tm, "SetTimeScale", (uint)(scales.Length - 1), true);

            _targetAbsDay = AbsDay(tm) + days;
            _running = true;
            _easing = false;
            MelonLogger.Msg($"[FFMcp] time.advance {days}d at x{s} -> target day {_targetAbsDay}");
            return Json.Ok(Json.Obj(
                Json.B("started", true),
                Json.S("targetAbsDay", _targetAbsDay.ToString("0.##")),
                Json.S("timeScale", s.ToString("0.##"))));
        }

        /// <summary>Restore the original time scale and stop advancing.</summary>
        public static string Reset()
        {
            Restore();
            _running = false;
            _easing = false;
            return Json.Ok(Json.Obj(Json.B("reset", true), Json.S("timeScale", Re.Str(Time.timeScale))));
        }

        /// <summary>Called every frame from the plugin; stops the acceleration once the target day is reached.</summary>
        public static void Tick()
        {
            if (!_running) return;
            var tm = Re.Singleton("TimeManager");
            if (tm == null) { _running = false; _easing = false; Restore(); return; }

            // The game pauses itself when the window loses focus; an explicit advance must outrun that.
            var gm = Re.Singleton("GameManager");
            if (gm != null && Re.Get(gm, "paused") is bool paused && paused) Call(gm, "SetPaused", false);

            float remaining = _targetAbsDay - AbsDay(tm);
            if (remaining <= 0f)
            {
                Restore();
                _running = false;
                _easing = false;
                MelonLogger.Msg($"[FFMcp] time.advance finished at {DateText(tm)}");
                return;
            }

            // At x20 a frame can cover more than a day; drop to normal speed for the last stretch so
            // the calendar lands on the requested day instead of overshooting.
            if (!_easing && remaining <= 2f) { Restore(); _easing = true; }
        }

        public static void OnSceneExit()
        {
            if (_running) Restore();
            _running = false;
            _easing = false;
        }

        private static void Restore()
        {
            if (_originalScales == null) return;
            var tm = Re.Singleton("TimeManager");
            var scales = tm == null ? null : Re.Get(tm, "timeScales") as float[];
            if (scales != null && scales.Length == _originalScales.Length)
                Array.Copy(_originalScales, scales, _originalScales.Length);
            if (tm != null) Call(tm, "SetTimeScale", 1u, true);
            _originalScales = null;
        }

        private static float AbsDay(object tm)
        {
            var d = Re.Get(tm, "currentDate");
            float day = 1f;
            try { day = Convert.ToSingle(Re.Get(d, "day")); } catch { }
            return Re.Long(Re.Get(d, "year")) * 360f + (Re.Long(Re.Get(d, "month")) - 1) * 30f + day;
        }

        private static string DateText(object tm)
        {
            var d = Re.Get(tm, "currentDate");
            return Re.Str(Re.Get(d, "year")) + "-" + Re.Str(Re.Get(d, "month")) + "-" + Re.Str(Re.Get(d, "dayOfMonth"));
        }

        private static object Call(object target, string method, params object[] args)
        {
            try
            {
                var m = target.GetType().GetMethod(method, System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic);
                return m?.Invoke(target, args);
            }
            catch (Exception e) { MelonLogger.Warning("[FFMcp] " + method + " failed: " + e.Message); return null; }
        }
    }
}
