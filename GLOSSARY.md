# FFThaiTranslation2

ม็อดแปลไทยของ Farthest Frontier ที่แจกผ่าน Steam Workshop คำศัพท์ในไฟล์นี้ใช้ตรงกันทั้ง specs, issue และ commit

## Game builds

**Mono build**:
เกมเวอร์ชันที่ Steam เปิดจากตัวเลือก "Farthest Frontier (Mono)" ซึ่งเป็น build เดียวที่ MelonLoader โหลดม็อดได้ ผู้ใช้ต้องเลือกใช้ build นี้เองเพื่อเห็นภาษาไทย
_Avoid_: Mono version, เวอร์ชั่น mono

**IL2CPP build**:
เกมเวอร์ชันปกติที่ Steam เปิดเป็นค่าเริ่มต้น ม็อดไม่ถูกโหลดใน build นี้ ผู้ใช้จึงไม่เห็นตัวเลือกภาษาไทย
_Avoid_: เวอร์ชันธรรมดา, build ปกติ

## Distribution

**Workshop item**:
หน้าม็อดเดียวบน Steam Workshop (id `3721110458`) ที่ผู้ใช้ subscribe เพื่อรับ **Deployed DLL** ทุกเวอร์ชัน
_Avoid_: mod page, Steam mod

**Deployed DLL**:
ไฟล์ `FFThaiTranslation.dll` ที่อยู่ในโฟลเดอร์ `Mods` ของ **Mono build** และถูกโหลดจริงตอนเล่น ไม่ใช่ไฟล์ใน `bin\Release`
_Avoid_: ตัวม็อด, mod file

## Translation sources

**I2 term**:
ข้อความที่เกมเก็บเป็นคู่ key กับข้อความอังกฤษในระบบ I2 Localization และม็อดแปลโดยอิง key
_Avoid_: by-key string, localized string

**Non-I2 string**:
ข้อความที่เกมแสดงโดยไม่ผ่านระบบ I2 จึงแปลโดยจับคู่ข้อความอังกฤษตรงตัวเท่านั้น
_Avoid_: hardcoded string, dynamic text

**Missing term**:
**I2 term** ที่มีอยู่ในเกมที่กำลังรัน แต่ยังไม่มีคำแปลในม็อด
_Avoid_: untranslated key, new key
