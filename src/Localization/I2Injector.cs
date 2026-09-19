using System;
using System.Collections;
using FFThaiTranslation2.Core;
using MelonLoader;
using UnityEngine;

namespace FFThaiTranslation2.Localization
{
    // Spike: คำทดสอบ 1 คำ — โครง coroutine ตาม B-03..B-10, B-25..B-28
    // ตั้งใจเว้น (Phase 2): วน term เต็ม + chunk 500/frame (B-24), watcher re-inject (B-11),
    // MissingTermDumper + LanguageState.Refresh + ApplyLastLanguage (B-29)
    internal static class I2Injector
    {
        private static bool _injectRunning; // B-04 — เจ้าของเดียวตาม state table

        public static void Start(string testWord)
        {
            if (_injectRunning || string.IsNullOrEmpty(testWord)) return; // B-04 + G-01 (gate บนโหลดสำเร็จ)
            MelonCoroutines.Start(Run(testWord));
        }

        // Wrapper: catch exception ที่โยนออกมาจาก iterator ได้ (C# ห้าม yield ใน try/catch)
        // RunCore ใช้ try/finally เพื่อรีเซ็ต flag เสมอตาม B-10
        private static IEnumerator Run(string testWord)
        {
            var inner = RunCore(testWord);
            while (true)
            {
                bool hasNext;
                try
                {
                    hasNext = inner.MoveNext();
                }
                catch (Exception e) // B-09: exception ต้องไม่หายเงียบ
                {
                    ModLog.I2("inject failed: " + e);
                    yield break;
                }
                if (!hasNext) yield break;
                yield return inner.Current;
            }
        }

        private static IEnumerator RunCore(string testWord)
        {
            _injectRunning = true;
            try
            {
                if (!GameBridge.RequiredTypesPresent()) yield break; // B-12

                var sources = GameBridge.GetSourcesSnapshot();
                if (sources == null || sources.Length == 0)
                {
                    ModLog.I2("No source available"); // B-13
                    yield break;
                }

                // B-06: poll readiness ทุก 0.5s สูงสุด 60 ครั้ง (30s)
                for (int tries = 1; !GameBridge.IsI2Ready(); tries++)
                {
                    if (tries >= 60)
                    {
                        ModLog.I2("LocalizationManager not ready after 30s — skipping injection (will retry on next scene load / term growth)");
                        yield break;
                    }
                    yield return new WaitForSeconds(0.5f);
                }

                // B-07: รอ term count นิ่ง 4 รอบติด (0.5s), สูงสุด 120 รอบ — ดึง sources ใหม่ทุกรอบ (B-93: source ที่ 2 โผล่หลัง boot)
                int last = -1, stable = 0;
                for (int polls = 0; polls < 120; polls++)
                {
                    yield return new WaitForSeconds(0.5f);
                    var nowSources = GameBridge.GetSourcesSnapshot();
                    if (nowSources == null) continue;
                    sources = nowSources;
                    int now = GameBridge.TotalTerms(sources);
                    if (now > 0 && now == last) { if (++stable >= 4) break; }
                    else { stable = 0; last = now; }
                }
                if (last <= 0)
                {
                    ModLog.I2("nothing injected — term data may have changed, check dump");
                    yield break;
                }
                ModLog.I2($"sources ready — {last} terms across {sources.Length} source(s)"); // B-08

                int byKeyTotal = 0, fallbackTotal = 0, expandedTotal = 0, errorsTotal = 0;

                for (int s = 0; s < sources.Length; s++) // B-15: inject ทุก source
                {
                    var src = sources[s];
                    if (src == null) continue; // B-15: source เสีย → ข้ามเฉพาะตัว

                    int thaiIdx = GameBridge.EnsureThaiLanguage(src); // B-16..B-18
                    int termsN = 0, byKey = 0, fallback = 0, expanded = 0, errors = 0;

                    if (thaiIdx >= 0)
                    {
                        var snapshot = GameBridge.GetTermsSnapshot(src); // B-25
                        if (snapshot != null)
                        {
                            termsN = snapshot.Length;
                            // Spike: เขียนคำทดสอบลง term Text ตัวแรกของ source 0 เท่านั้น
                            if (s == 0)
                            {
                                foreach (var term in snapshot)
                                {
                                    if (!GameBridge.IsInjectableTextTerm(term)) continue;
                                    if (GameBridge.SetTermTranslation(term, thaiIdx, testWord, out var expandedArray))
                                    {
                                        byKey = 1;
                                        if (expandedArray) expanded = 1;
                                        ModLog.I2($"spike overwrote term '{GameBridge.GetTermKey(term)}'");
                                    }
                                    else errors = 1;
                                    break;
                                }
                            }
                        }
                    }

                    ModLog.I2($"source {s}: Thai @ {thaiIdx} | terms {termsN} | expanded {expanded} | by-key {byKey} | fallback {fallback}"); // B-27
                    byKeyTotal += byKey; fallbackTotal += fallback; expandedTotal += expanded; errorsTotal += errors;
                    yield return null; // B-26: yield ระหว่าง source
                }

                ModLog.I2($"TOTAL by-key {byKeyTotal} | fallback {fallbackTotal} | expanded {expandedTotal} | errors {errorsTotal}"); // B-28
                if (byKeyTotal + fallbackTotal == 0)
                    ModLog.I2("nothing injected — term data may have changed, check dump"); // B-28
            }
            finally
            {
                _injectRunning = false; // B-10: รีเซ็ต flag เสมอ (timeout/exception)
            }
        }
    }
}
