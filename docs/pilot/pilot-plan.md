# MedAtlas 3D — pilot rejasi (qoralama)

> Holat: **qoralama**. Ishtirokchilar soni, muddat va maqsad ko'rsatkichlari quyida faqat taklif.
> Ular tasdiqlangan yoki o'lchangan qiymat emas. Pilotdan oldin o'quv muassasasi bilan kelishib, aniq qiymatlarni yozing.

## 1. Maqsad

Real talabalar bilan ikki narsani tekshirish:

1. **Foydalilik:** 3D atlas, viktorina va AI-tutor yuqori muchcha (upper limb) anatomiyasini o'rganishga yordam beradimi?
2. **Ishonchlilik:** production stack (NFR-01 p95 < 300 ms, mavjudlik, email, AI xarajati) real yuklamada qanday ishlaydi?

MVP chegarasi: faqat yuqori muchcha suyaklari, uz/en tillari.

## 2. Ishtirokchilar va rozilik

- **Taklif:** bitta tibbiyot oliygohining 1–2-kurs talabalari, kichik guruh (masalan, 20–40 kishi), 2–4 hafta.
- **Ixtiyoriylik:** qatnashish ixtiyoriy va baholarga ta'sir qilmaydi.
- **Rozilik varag'i.** Ro'yxatdan o'tishdan oldin talabaga quyidagilar tushuntiriladi:
  - qanday ma'lumot yig'iladi: email, ism, ixtiyoriy kurs/fakultet, o'quv faolligi, viktorina natijalari, AI savollari, fikr-mulohazalar;
  - qayerda saqlanadi va qancha vaqt;
  - hisobni o'chirish va ma'lumotni yuklab olish qanday bo'ladi (Sozlamalar sahifasi).
    Rozilik matnini muassasa va yurist ko'rib chiqishi kerak.
- **Bemor ma'lumoti yo'q.** Platforma tashxis qo'ymaydi va davolash tavsiya qilmaydi (AI guardrail). Fikr formasida ham bemor ma'lumotini yozmaslik so'raladi.
- **Kontent:** tuzilma nomlarining bir qismi hali "draft" (ekspert ko'rigidan o'tmagan). Pilotda `CONTENT_EXPOSE_DRAFTS=true`, shuning uchun bunday nomlar belgisi bilan ko'rsatiladi. Talabalarga buni oldindan ayting.

## 3. Fikr-mulohaza yig'ish

| Kanal                                              | Nima                                                                      | Qayerda ko'riladi                                                         |
| -------------------------------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| Ilovadagi "Fikr bildirish" tugmasi                 | mavzu (taklif/xatolik/kontent/yoqdi/boshqa), 1–5 baho, matn, sahifa yo'li | `/admin` → Pilot fikrlari; CSV eksport (faqat admin, shaxsiy ma'lumotsiz) |
| Kontent xatosi ("xato bildirish", tuzilma kartasi) | aniq tuzilma bo'yicha xato                                                | `/admin` → Fikrlar                                                        |
| AI javobi bahosi (👍/👎)                           | javob sifati                                                              | `ai_messages.rating`                                                      |
| Yakuniy so'rovnoma (tashqi forma)                  | SUS (System Usability Scale) + ochiq savollar                             | pilot jamoasi                                                             |
| 5–8 ta qisqa intervyu                              | chuqur tushuncha                                                          | pilot jamoasi (yozuvlar faqat rozilik bilan)                              |

**Triaj:** reviewer har kuni yangi fikrlarni ko'rib chiqadi va har birini "Hal qilindi" yoki "Rad etildi" deb belgilaydi. Xatoliklar issue'ga aylantiriladi.

## 4. O'lchanadigan ko'rsatkichlar

Maqsad qiymatlari pilotdan oldin kelishiladi; quyidagi jadval ularni yozish uchun shablon.

| Ko'rsatkich                                          | Manba                                        | Maqsad (kelishiladi)             |
| ---------------------------------------------------- | -------------------------------------------- | -------------------------------- |
| Faol foydalanuvchilar (haftalik)                     | `study_sessions`                             | …                                |
| O'rtacha o'rganish vaqti / talaba                    | `study_sessions.seconds`                     | …                                |
| Viktorina: birinchi va oxirgi urinish natijasi farqi | `quiz_attempts`                              | …                                |
| AI: javoblar, "manbada yo'q" ulushi, 👍 ulushi       | `medatlas_ai_answers_total`, `ai_messages`   | …                                |
| AI xarajati / talaba / hafta                         | Anthropic + Voyage panellari (haqiqiy hisob) | …                                |
| SUS bali                                             | so'rovnoma                                   | …                                |
| API p95, 5xx ulushi, uzilishlar                      | Prometheus                                   | p95 < 300 ms (NFR-01), 5xx < 2 % |
| Email yetkazish xatolari                             | `medatlas_emails_total{result="failed"}`     | 0 ga yaqin                       |

## 5. Jadval (taklif)

1. **−1 hafta:**
   - server, domen va TLS (runbook);
   - zaxiradan tiklashni sinash;
   - admin hisobi;
   - kontent ko'rigi;
   - rozilik matni.
2. **0-hafta:** 15 daqiqalik tanishtiruv, ro'yxatdan o'tish.
3. **1–3-haftalar:** erkin foydalanish; har hafta fikrlar triaji va kichik tuzatishlar (deploy.sh).
4. **Oxirgi hafta:** so'rovnoma, intervyular, CSV eksport, metrikalar hisoboti.
5. **Pilotdan keyin:**
   - natijalar hisoboti;
   - kirish yoki o'chirish so'rovlari bajarilganini tekshirish;
   - Phase 11 rejasiga kiritiladigan o'zgarishlar.

## 6. To'xtatish mezonlari

Quyidagi holatlarda pilot to'xtatiladi yoki cheklanadi:

- AI tashxis yoki davolash tavsiyasi bergani aniqlansa;
- shaxsiy ma'lumot sizib chiqsa;
- kontentda jiddiy anatomik xato topilsa.

Bunday holatda AI'ni o'chirish yoki tegishli kontentni yashirish kerak. Keyin sababini tahlil qilib, ishtirokchilarga xabar beriladi.
