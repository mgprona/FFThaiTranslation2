# FFThaiTranslation2

Thai language mod for **Farthest Frontier** (MelonLoader 0.7.0 / Unity 2022.3 Mono) — a from-scratch rewrite of [FFThaiTranslation](../FFThaiTranslation), built to a written architecture with QA gates from day one.

**Status:** v1.0.0 released (2026-09-26) — Phase 6 complete. Full Thai translation (5,345 by-key + 704 non-I2 strings, glossary v8), from-scratch Sarabun font pipeline with HarfBuzz-baked Thai clusters (10 weights, true `<b>` bold), I2 injection, in-game language toggle + persistence; QA gates G1–G6 all PASS; Thai UI verified in-game (screenshots in `workshop/screenshots/`, release evidence in `doc/releases/v1.0.0.md`).

- Feature scope: parity with mod #1 (I2 injection, in-game language toggle + persistence, Sarabun-PUA typography, non-I2 texts, missing-term diagnostics).
- Translations: blind re-translation from the English source with multi-agent review — mod #1's Thai is used only as a post-hoc diff signal.
- Mod #1 remains the shipping version until v2 surpasses it.

Specs live in `doc/` (see `AGENTS.md` for ground rules).
