# FFThaiTranslation2

Thai language mod for **Farthest Frontier** (MelonLoader 0.7.0 / Unity 2022.3 Mono) — a from-scratch rewrite of [FFThaiTranslation](../FFThaiTranslation), built to a written architecture with QA gates from day one.

**Status:** Phase 1 skeleton spike verified in game (2026-09-19) — v2 injects Thai into I2 successfully (`[I2] TOTAL by-key 1`); Phase 2 (runtime core) is next. No translations or font yet.

- Feature scope: parity with mod #1 (I2 injection, in-game language toggle + persistence, Sarabun-PUA typography, non-I2 texts, missing-term diagnostics).
- Translations: blind re-translation from the English source with multi-agent review — mod #1's Thai is used only as a post-hoc diff signal.
- Mod #1 remains the shipping version until v2 surpasses it.

Specs live in `doc/` (see `AGENTS.md` for ground rules).
