# FFThaiTranslation2

Thai language mod for **Farthest Frontier** (MelonLoader 0.7.0 / Unity 2022.3 Mono) — a from-scratch rewrite of [FFThaiTranslation](../FFThaiTranslation), built to a written architecture with QA gates from day one.

**Status:** Phase 2 runtime core complete (2026-09-19) — full I2 injection, language toggle + persistence, PUA shaper with C#/Python parity gate, font fallback service, missing-terms dump; verified in game (Thai UI + persistence across restart). Translations are a dev fixture; the from-scratch font and real translations come in Phases 3–4.

- Feature scope: parity with mod #1 (I2 injection, in-game language toggle + persistence, Sarabun-PUA typography, non-I2 texts, missing-term diagnostics).
- Translations: blind re-translation from the English source with multi-agent review — mod #1's Thai is used only as a post-hoc diff signal.
- Mod #1 remains the shipping version until v2 surpasses it.

Specs live in `doc/` (see `AGENTS.md` for ground rules).
