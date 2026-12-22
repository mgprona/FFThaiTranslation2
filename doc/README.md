# doc/ index

`doc/` มีเฉพาะ spec ที่ใช้งานจริง ส่วนแผน/ผลงาน/audit ลงวันที่อยู่ใน [`history/`](history/) (บันทึกเหตุการณ์ ไม่ใช่ความจริงปัจจุบัน) ถ้าเอกสารใน `history/` ขัดกับ spec ให้ถือ spec

## Specs (ความจริงปัจจุบัน)

| ไฟล์ | เรื่อง |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | โครง runtime C# และสัญญาระหว่าง module |
| [BEHAVIOR_SPEC.md](BEHAVIOR_SPEC.md) | พฤติกรรมที่ mod ต้องทำ (B-xx) |
| [TRANSLATION_SYSTEM.md](TRANSLATION_SYSTEM.md) | ระบบแปล: ไฟล์ต้นทาง, glossary, pipeline |
| [FONT_PIPELINE.md](FONT_PIPELINE.md) | pipeline ฟอนต์ cluster 10 น้ำหนัก |
| [FONT_TMP_THAI_GUIDE.md](FONT_TMP_THAI_GUIDE.md) | คู่มือไทยบน TextMeshPro (นำกลับไปใช้ได้) |
| [QA_GATES.md](QA_GATES.md) | นิยาม gate G1-G6 และเงื่อนไขการรัน |
| [RELEASE_PLAN.md](RELEASE_PLAN.md) | ขั้นตอน release และนโยบาย Workshop item |
| [RESEARCH_NOTES.md](RESEARCH_NOTES.md) | บันทึกการค้นคว้าเอกสารภายนอก (Phase 0) |

## ที่อยู่ของ fact (แต่ละอย่างมีบ้านเดียว ที่อื่นลิงก์ ไม่คัดลอกตัวเลข)

| Fact | บ้านเดียว | หมายเหตุ |
|---|---|---|
| จำนวน by-key / non-I2 / glossary version | [`README.md`](../README.md) (บรรทัด Status) | ตัวเลขจริงมาจาก artifact (`translations_by_key.json`, `translations/_non_i2.json`, `translations/_glossary.json`); สำเนาสาธารณะใน `workshop/DESCRIPTION_*.md` ต้องตรงกัน |
| เลขเวอร์ชัน | `FFThaiTranslation2.csproj` | ต้องตรงกับ MelonInfo และ log (ตรวจโดย G6) |
| นิยาม gate G1-G6 | [QA_GATES.md](QA_GATES.md) | |
| Workshop item / ขั้นตอน release | [RELEASE_PLAN.md](RELEASE_PLAN.md) §1, §3 | |

ตัวเลข ณ เวลาหนึ่งในบันทึก release (`releases/`) และ `history/` เป็นหลักฐานของเวลานั้น ไม่ต้องแก้ตามค่าปัจจุบัน (เช่น non-I2 704 ในบันทึกเก่า)

## Release notes

[`releases/`](releases/) บันทึกต่อเวอร์ชัน (v1.0.x เป็นเลขของสายเริ่มต้น ส่วนเลข public ปัจจุบันคือสาย 4.x) `v4.0.2.md` เป็นรายการสิ่งที่เปลี่ยน (ข้ามไม่ปล่อยแยก รวมเข้า v4.0.3)

## History (อ่านเพื่อดูที่มา ไม่ใช่เพื่อทำตาม)

| ไฟล์ | ประเภท |
|---|---|
| [2026-09-19-phase1-spike-plan.md](history/2026-09-19-phase1-spike-plan.md) | แผน Phase 1 |
| [2026-09-19-phase2-runtime-core.md](history/2026-09-19-phase2-runtime-core.md) | ผล Phase 2 |
| [2026-09-19-phase3-font-pipeline-plan.md](history/2026-09-19-phase3-font-pipeline-plan.md) | แผน Phase 3 |
| [2026-09-19-phase3-font-pipeline.md](history/2026-09-19-phase3-font-pipeline.md) | ผล Phase 3 |
| [2026-09-19-phase4-progress-audit.md](history/2026-09-19-phase4-progress-audit.md) | audit Phase 4 |
| [2026-09-19-phase4-translation-pipeline-plan.md](history/2026-09-19-phase4-translation-pipeline-plan.md) | แผน Phase 4 |
| [2026-09-20-diff-vs-mod1.md](history/2026-09-20-diff-vs-mod1.md) | รายงานเทียบกับ mod #1 |
| [2026-09-20-phase4-g5-smoke.md](history/2026-09-20-phase4-g5-smoke.md) | smoke ในเกม Phase 4 |
| [2026-09-20-phase5-qa-automation-plan.md](history/2026-09-20-phase5-qa-automation-plan.md) | แผน Phase 5 |
| [2026-09-20-phase5-result.md](history/2026-09-20-phase5-result.md) | ผล Phase 5 |
| [2026-09-21-font-cluster-overhaul-design.md](history/2026-09-21-font-cluster-overhaul-design.md) | ดีไซน์ cluster overhaul (spec ฟอนต์ปัจจุบันอ้างถึง) |
| [2026-09-21-font-cluster-overhaul-plan.md](history/2026-09-21-font-cluster-overhaul-plan.md) | แผน cluster overhaul |
| [2026-09-21-phase6-release-plan.md](history/2026-09-21-phase6-release-plan.md) | แผน release Phase 6 |
| [2026-09-21-spike-s1-bold.md](history/2026-09-21-spike-s1-bold.md) | spike ตัวหนา |
| [2026-09-26-inplace-replacement-plan.md](history/2026-09-26-inplace-replacement-plan.md) | แผนอัปทับ Workshop item เดิม (v4.0.0) |
| [2026-09-26-translation-quality-audit.md](history/2026-09-26-translation-quality-audit.md) | audit คุณภาพคำแปล |
| [2026-11-24-mqm-lqa-audit.md](history/2026-11-24-mqm-lqa-audit.md) | audit MQM-LQA |
| [2026-12-22-keepclarity-thai-upstream.md](history/2026-12-22-keepclarity-thai-upstream.md) | ส่งแพ็กไทยเข้า Keep Clarity อัปสตรีม (PR #1) |
