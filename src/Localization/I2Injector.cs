using System;
using System.Collections;
using FFThaiTranslation2.Core;
using MelonLoader;
using UnityEngine;

namespace FFThaiTranslation2.Localization
{
    // B-03..B-30: coroutine ฉีดภาษาไทย + watcher re-inject
    internal static class I2Injector
    {
        private const int ChunkSize = 500; // B-24
        private static bool _injectRunning; // B-04
        private static int _injectedTermTotal = -1;
        private static float _nextTermSyncCheck;

        public static void Start()
        {
            if (_injectRunning) return;
            MelonCoroutines.Start(Run());
        }

        // B-11: เฝ้าการเติบโตของ term ทุก 5s แล้ว re-inject
        public static void Tick()
        {
            if (Time.unscaledTime < _nextTermSyncCheck) return;
            _nextTermSyncCheck = Time.unscaledTime + 5f;
            if (_injectRunning || LanguageState.Prop == null) return; // ยังไม่เคย inject สำเร็จ → รอ scene ปกติ

            var sources = GameBridge.GetSourcesSnapshot();
            int total = GameBridge.TotalTerms(sources);
            if (total > 0 && total != _injectedTermTotal)
            {
                ModLog.I2($"term count changed ({_injectedTermTotal} -> {total}) — re-injecting");
                Start();
            }
        }

        // Wrapper: C# ห้าม yield ใน try/catch — catch exception ที่โยนจาก iterator ด้านนอก
        // RunCore ใช้ try/finally เพื่อรีเซ็ต flag เสมอ (B-10)
        private static IEnumerator Run()
        {
            var inner = RunCore();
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

        private static IEnumerator RunCore()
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

                // B-07: รอ term count นิ่ง 4 รอบติด (0.5s) — กัน 1.1.2a async loader; refresh sources ทุกรอบ (B-93)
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

                for (int s = 0; s < sources.Length; s++) // B-15: ทุก source
                {
                    var src = sources[s];
                    if (src == null) continue;

                    int thaiIdx = GameBridge.EnsureThaiLanguage(src); // B-16..B-18
                    int termsN = 0, byKey = 0, fallback = 0, expanded = 0, errors = 0;

                    if (thaiIdx >= 0)
                    {
                        var snapshot = GameBridge.GetTermsSnapshot(src); // B-25
                        if (snapshot != null)
                        {
                            termsN = snapshot.Length;
                            int processed = 0;
                            foreach (var term in snapshot)
                            {
                                try
                                {
                                    if (GameBridge.IsInjectableTextTerm(term)) // B-19/B-20
                                    {
                                        string key = GameBridge.GetTermKey(term);
                                        string byKeyValue = null;
                                        if (!string.IsNullOrEmpty(key)) TranslationStore.TryGetByKey(key, out byKeyValue);

                                        string kind = GameBridge.FillTerm(term, thaiIdx, byKeyValue, out bool expandedArray); // B-21/B-22
                                        if (kind == "byKey") byKey++;
                                        else if (kind == "fallback") fallback++;
                                        if (expandedArray) expanded++;
                                    }
                                }
                                catch (Exception e)
                                {
                                    if (++errors <= 5) ModLog.I2("term error: " + e.Message); // B-23
                                }
                                if (++processed % ChunkSize == 0) yield return null; // B-24
                            }
                        }
                    }

                    ModLog.I2($"source {s}: Thai @ {thaiIdx} | terms {termsN} | expanded {expanded} | by-key {byKey} | fallback {fallback}"); // B-27
                    byKeyTotal += byKey; fallbackTotal += fallback; expandedTotal += expanded; errorsTotal += errors;
                    yield return null; // B-26
                }

                ModLog.I2($"TOTAL by-key {byKeyTotal} | fallback {fallbackTotal} | expanded {expandedTotal} | errors {errorsTotal}"); // B-28
                if (byKeyTotal + fallbackTotal == 0)
                    ModLog.I2("nothing injected — term data may have changed, check dump");

                var postSources = GameBridge.GetSourcesSnapshot() ?? sources;
                _injectedTermTotal = GameBridge.TotalTerms(postSources); // B-29
                MissingTermDumper.Dump(postSources);
                LanguageState.Refresh();
                PreferencesStore.ApplyLastLanguage();
            }
            finally
            {
                _injectRunning = false; // B-10: รีเซ็ตเสมอ (timeout/exception)
            }
        }
    }
}
