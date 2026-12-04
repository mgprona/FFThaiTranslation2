using System.Diagnostics;

namespace FFThaiTranslation2.Core
{
    // วัดเวลา tick/hook เฉพาะ build ทดสอบ (dotnet build -c Release -p:PerfProbe=true) — release ไม่มีโค้ดวัด
    internal static class PerfProbe
    {
#if PERF_PROBE
        private const double ThresholdMs = 8.0;
        private static readonly long Start = Stopwatch.GetTimestamp();

        public static long Now => Stopwatch.GetTimestamp();

        public static void Record(string name, long startTicks)
        {
            double ms = (Stopwatch.GetTimestamp() - startTicks) * 1000.0 / Stopwatch.Frequency;
            if (ms < ThresholdMs) return;
            // Stopwatch แทน Time.unscaledTime: Postfix อาจถูกเรียกนอก main thread ซึ่ง Unity API โยน exception
            double t = (Stopwatch.GetTimestamp() - Start) / (double)Stopwatch.Frequency;
            ModLog.Perf($"{name} {ms:F1} ms @ t={t:F1}s");
        }
#else
        public static long Now => 0;

        [Conditional("PERF_PROBE")]
        public static void Record(string name, long startTicks) { }
#endif
    }
}
