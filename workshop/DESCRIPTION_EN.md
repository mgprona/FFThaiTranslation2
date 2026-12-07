Thai Translation for Farthest Frontier — FF Thai Translation 2 (v4.0.2)

**IMPORTANT — Mono build required (otherwise Thai will not appear)**
MelonLoader mods only run on **Farthest Frontier (Mono)** (Steam's default launch option is the IL2CPP build, which does not load mods).
1. Install MelonLoader 0.7.0 into the **Mono build** folder (`...\Farthest Frontier (Mono)\`).
2. In Steam: **Library → Right-click Farthest Frontier → Properties → General → Launch Options → Play Farthest Frontier (Mono)** (or choose **Farthest Frontier (Mono)** whenever clicking Play) — **launch via Steam Play only** (do not run the `.exe` directly).
3. Subscribe on Steam Workshop, then in game go to `Settings → Language → ไทย` (if language resets after upgrading from v3.x, re-select Thai once).
- **Manual fallback (if Workshop fails to load the mod):** Copy `FFThaiTranslation.dll` manually to `...\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)\Mods\` (and remove any duplicate/older Thai translation DLL from `Mods\`).

A from-scratch Thai translation mod for Farthest Frontier covering all in-game text, with a 10-weight Thai font and a HarfBuzz-baked cluster system built for the game.

Coverage
- Core I2 strings (menus, town building, tutorials, tech tree, UI): 5,345 entries — 100%
- Non-I2 runtime strings (items, occupations, proper nouns, etc.): 707 entries
- Total: 6,052 strings
- Domain glossary: 349 terms + 11 proper nouns (v10)

Highlights
- Blind re-translation from the English source (no reuse of other mods) with multi-pass review and a shared glossary
- Sarabun font (SIL OFL 1.1, 10 weights) converted to HarfBuzz-baked PUA clusters for accurate Thai vowel/tone-mark positioning and true bold text
- Switch Thai/English in Settings → Language; choice persists across restarts
- Runtime fallback covers strings outside the I2 system (items, occupations, proper nouns)

Credits / License
- Font: Sarabun — SIL Open Font License 1.1 (see assets/Sarabun-OFL.txt)
- Mod & translation: MennzKTR
