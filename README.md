# FFThaiTranslation2

Thai language mod for **Farthest Frontier** (MelonLoader 0.7.0, Unity 2022.3 Mono build) — a from-scratch rewrite of FFThaiTranslation (mod #1) with a written architecture and QA gates built in from day one. Single-DLL distribution (`FFThaiTranslation2.dll`, everything embedded), shipped as an in-place update on the original Workshop item [`3721110458` — Thai Translation / แปลไทย](https://steamcommunity.com/workshop/filedetails/?id=3721110458).

**Status:** v4.0.3 released (tag `v4.0.3`, gates G1–G6 + G5 smoke recorded in `doc/releases/v4.0.3.md`). Full Thai translation — **5,467 by-key + 707 non-I2 strings**, glossary v11 (`translations/_glossary.json`) — plus a warm-up batch for the game 1.2 beta already landed on `main`. Numbers in this line are the single home for counts (see `doc/README.md`).

## What it does

- **I2 injection** — registers a `"Thai"` language into every I2 source at runtime and fills Thai terms (by-key first, English fallback), so the whole game UI switches to Thai.
- **10-weight Sarabun cluster font pipeline** — Thai clusters are pre-shaped with HarfBuzz at build time and baked per weight; a longest-match encoder maps Thai text to Private Use Area glyphs at runtime, preserving the game's SDF sharpness/dilate and matching TMP fallback weight per font. No runtime shaping rules.
- **Settings integration** — in-game Thai toggle + dropdown support, language persistence across sessions, and sync to the game's `SettingsManager`.
- **Non-I2 texts** — exact-match English→Thai for game-data strings (item/building names) set directly on `TMP_Text`, with `[EN?]` diagnostics for anything still missing.
- **Conflict guard** — refuses to load alongside mod #1 (both inject Thai into I2 and patch the same UI). Remove the old mod #1 DLL from `Mods\` first.

## Translations

- **Blind re-translation** from the English source: mod #1's Thai is never an input, only a post-hoc diff signal (`tools/diff_vs_mod1.py`) after a batch is locked.
- Source of truth: per-category JSON in `translations/` (`{ "I2Key": { "en": "...", "th": "..." } }`), terminology locked in `_glossary.json` (style rules S-01–S-10). `tools/build_translations.py` generates the root `translations_by_key.json` (gitignored) that gets embedded at build time — never edit generated files.
- QA before every batch/commit: `python -X utf8 tools/check_translations.py` must report blockers = 0. Gates G1–G6 are defined in `doc/QA_GATES.md`.

## Keep Clarity fleet pack (upstream, parked)

`translations/upstream/keepclarity/` holds a complete Thai pack for the Keep Clarity fleet (the Full Frontier Collection, Workshop `3735123018`): **1,845 terms** across 9 mods, canonical `thai.txt` here with an `en.txt` snapshot for reference. Phase 1 (Keep Clarity only, 362 terms + registering `"Thai"` in upstream `LanguageNames`) is open as [sagedragoon79/KeepClarity#1](https://github.com/sagedragoon79/KeepClarity/pull/1); the full-fleet pack is parked in this repo until upstream agrees, then synced with one command:

```powershell
python -X utf8 tools/sync_upstream_thai.py --check    # validate keys/placeholders
python -X utf8 tools/sync_upstream_thai.py --target <KeepClarityClone>\src\Localization\packs
```

Details and edit flow: `doc/history/2026-12-22-keepclarity-thai-upstream.md`.

## Build & deploy

```powershell
dotnet build -c Release   # also regenerates translations_by_key.json and verifies embedded resources (G-03)
```

Deploy = copy `bin\Release\FFThaiTranslation2.dll` to the game's `Mods\` folder **as `FFThaiTranslation.dll`** (same filename as mod #1, so Workshop subscribers update in place); verify the deployed hash matches the build (`tools/release_check.py`, gate G6). Perf-probe builds (`-p:PerfProbe=true`) are for measurement only — never deploy them.

**In-game testing:** launch via **Play in Steam client** only (that opens the Mono build with MelonLoader). Do not run the `.exe` directly — Steam will also spawn an IL2CPP instance and the two collide.

## Repo layout

| Path | What |
|---|---|
| `src/` | C# runtime (`net472`, MelonLoader 0.7.0) — see `doc/ARCHITECTURE.md` |
| `translations/` | Translation source of truth, `_glossary.json`, `_non_i2.json`, upstream Keep Clarity pack |
| `tools/` | Python toolchain: translation/font pipelines, QA gates, release checks |
| `assets/` | Bundled Sarabun fonts (10 weights) |
| `doc/` | Specs (`BEHAVIOR_SPEC`, `ARCHITECTURE`, `TRANSLATION_SYSTEM`, `FONT_PIPELINE`, `QA_GATES`, `RELEASE_PLAN`); index in `doc/README.md` |
| `workshop/` | Workshop description sources, preview, screenshots |

Ground rules (hard rules, environment, build flow) live in [`AGENTS.md`](AGENTS.md).

Maintained by MennzKTR.
