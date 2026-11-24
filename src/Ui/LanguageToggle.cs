using System;
using System.Collections.Generic;
using FFThaiTranslation2.Core;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace FFThaiTranslation2.Ui
{
    // B-38..B-49: สร้าง/ซิงก์ toggle "ไทย" + ผูก listener
    internal static class LanguageToggle
    {
        private static Toggle _thaiToggle;

        private static readonly string[] NativeFields =
        {
            "english", "german", "french", "italian", "korean", "spanish",
            "chineseSimplified", "chineseTraditional", "russian", "polish", "swedish", "czech",
            "portuguese", "japanese", "ukrainian"
        }; // B-45

        public static void CreateOrSync(object panel)
        {
            try
            {
                if (_thaiToggle != null) { Sync(panel); return; } // B-41

                var english = GameBridge.GetEnglishToggle(panel); // B-40
                var group = GameBridge.GetLanguageToggleGroup(panel);
                if (english == null || group == null) return;

                var go = UnityEngine.Object.Instantiate(english.gameObject, english.transform.parent); // B-42
                go.name = "Thai";

                _thaiToggle = go.GetComponent<Toggle>();
                if (_thaiToggle == null)
                {
                    ModLog.Lang("cloned object has no Toggle");
                    UnityEngine.Object.Destroy(go);
                    _thaiToggle = null;
                    return;
                }
                _thaiToggle.group = group;
                _thaiToggle.isOn = false;

                GameBridge.DestroyI2Localize(go); // B-43
                foreach (var label in go.GetComponentsInChildren<TMP_Text>(true))
                    label.text = "ไทย";

                _thaiToggle.onValueChanged.RemoveAllListeners(); // B-44
                var onChanged = GameBridge.GetPanelOnLanguageToggleValueChangedMethod();
                _thaiToggle.onValueChanged.AddListener(on =>
                {
                    if (!on) return;
                    if (onChanged != null) onChanged.Invoke(panel, new object[] { _thaiToggle });
                    else LanguageState.Set("Thai");
                    Sync(panel);
                    PreferencesStore.SaveCurrentLanguage();
                });

                // B-46: listener ของม็อดรันก่อนของเกม → ห้ามอ่าน CurrentLanguage; ใช้ชื่อ toggle
                foreach (var t in EnumerateNativeToggles(panel))
                {
                    var picked = t;
                    picked.onValueChanged.AddListener(on =>
                    {
                        if (!on) return;
                        LanguageState.NoteExplicitPick(picked.gameObject.name);
                        PreferencesStore.SaveLanguage(picked.gameObject.name);
                    });
                }

                go.transform.SetAsLastSibling();
                var rt = go.GetComponent<RectTransform>();
                if (rt != null)
                {
                    // เกมวาง toggle แบบ manual (ไม่มี LayoutGroup) — clone ทับตำแหน่ง english ต้องเลื่อนลงแถวล่างสุด
                    var parent = english.transform.parent;
                    float x = rt.anchoredPosition.x;
                    float lowestY = 0f;
                    for (int i = 0; i < parent.childCount; i++)
                    {
                        var crt = parent.GetChild(i) as RectTransform;
                        if (crt == null) continue;
                        if (crt.anchoredPosition.y < lowestY) lowestY = crt.anchoredPosition.y;
                        if (crt.anchoredPosition.x > 0f) x = crt.anchoredPosition.x;
                    }
                    rt.anchoredPosition = new Vector2(x, lowestY - 30f);
                    ModLog.Lang($"Thai toggle placed at ({rt.anchoredPosition.x}, {rt.anchoredPosition.y})");
                }

                _thaiToggle.SetIsOnWithoutNotify(false);
                Sync(panel);
                ModLog.Lang("Thai toggle added");
            }
            catch (Exception e) { ModLog.Error("[LANG] " + e); }
        }

        public static void Sync(object panel) // B-49
        {
            try
            {
                if (_thaiToggle == null) return;
                LanguageState.Refresh();
                _thaiToggle.SetIsOnWithoutNotify(LanguageState.IsThai);
                if (!LanguageState.IsThai || panel == null) return;

                foreach (var t in EnumerateNativeToggles(panel))
                    t.SetIsOnWithoutNotify(false);
            }
            catch (Exception e) { ModLog.Error("[LANG] " + e); }
        }

        private static IEnumerable<Toggle> EnumerateNativeToggles(object panel)
        {
            var seen = new HashSet<Toggle>();
            foreach (var field in NativeFields)
            {
                var t = GameBridge.GetPanelToggle(panel, field);
                if (t != null && t != _thaiToggle && seen.Add(t))
                    yield return t;
            }
            var english = GameBridge.GetEnglishToggle(panel);
            var group = GameBridge.GetLanguageToggleGroup(panel);
            if (english == null || english.transform.parent == null) yield break;
            foreach (var t in english.transform.parent.GetComponentsInChildren<Toggle>(true))
            {
                if (t == null || t == _thaiToggle) continue;
                if (group != null && t.group != group) continue;
                if (seen.Add(t)) yield return t;
            }
        }
    }
}
