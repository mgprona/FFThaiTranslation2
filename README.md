# FFThaiTranslation2

Thai language mod for **Farthest Frontier** (MelonLoader 0.7.0 / Unity 2022.3 Mono) — a from-scratch rewrite of [FFThaiTranslation](../FFThaiTranslation), built to a written architecture with QA gates from day one.

**Status:** v4.0.1 ready for release (2026-09-26) — in-place replacement of mod #1 on Workshop item `3721110458` (upload pending). Full Thai translation (5,345 by-key + 704 non-I2 strings, glossary v10), from-scratch Sarabun font pipeline with HarfBuzz-baked Thai clusters (10 weights, true `<b>` bold after the TMP weight-table fix), I2 injection, in-game language toggle + persistence; QA gates G1–G6 all PASS, boot smoke + G5 PASS (evidence in `doc/releases/v4.0.1.md`).

- Feature scope: parity with mod #1 (I2 injection, in-game language toggle + persistence, Sarabun-PUA typography, non-I2 texts, missing-term diagnostics).
- Translations: blind re-translation from the English source with multi-agent review — mod #1's Thai is used only as a post-hoc diff signal.
- Mod #1 is archived (reference + rollback asset); v4.0.0 ships as an in-place Workshop update on the original item.

Specs live in `doc/` (see `AGENTS.md` for ground rules).
