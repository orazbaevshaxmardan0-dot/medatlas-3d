# MedAtlas 3D — go-to-market strategiyasi (qoralama v0.1)

_Sana: 2026-12-14._ Raqamlar va farazlar: [sources.md](sources.md), [financial_model.xlsx](../finance/financial_model.xlsx).

## 1. Ustuvor segmentlar

| #   | Segment                                  | Nega birinchi                                                                                               | Xaridor / foydalanuvchi                           | Kanal                                                                                            |
| --- | ---------------------------------------- | ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| 1   | Anatomiya kafedrasi (1–2-kurs)           | Anatomiya shu kurslarda o'qitiladi; kafedra mudiri qaror qabul qilishga eng yaqin odam                      | Kafedra mudiri, o'quv ishlari prorektori / talaba | Bevosita uchrashuv, bepul pilot                                                                  |
| 2   | Xorijiy tibbiyot talabalari (16 476, F2) | Ingliz tilida o'qiydi, xalqaro platformalarni biladi; to'lashga tayyorlik yuqoriroq bo'lishi mumkin (faraz) | Talabaning o'zi                                   | Talabalar uyushmalari, ingliz tilidagi Telegram/Instagram guruhlari, universitet xalqaro bo'limi |
| 3   | O'zbek tilida o'qiydigan talabalar (B2C) | Universitet litsenziyasi orqali keladi; organik o'sish                                                      | Talaba                                            | Bepul tarif, Telegram, tengdoshlar tavsiyasi                                                     |
| 4   | Tibbiyot kollejlari                      | Anatomiya fani bor; soni ko'p (tekshirilmagan)                                                              | Kollej direksiyasi                                | Pilotdan keyin                                                                                   |
| 5   | Qo'shni davlatlar (ru)                   | Til qo'shilgandan keyin                                                                                     | Universitetlar                                    | 2-yildan                                                                                         |

## 2. Joylashtirish (positioning)

> **Talaba uchun:** "Anatomiyani o'z tilingizda, 3D'da o'rganing. AI-ustoz har javobga manba ko'rsatadi."
>
> **Kafedra uchun:** "Preparatlar yetishmaydigan joyda talabalar mustaqil ishlaydi. Siz esa ularning natijasini ko'rasiz. Kontentni kafedra ekspertlari tasdiqlaydi."

**Va'da qilinmaydigan narsalar:**

- tibbiy tashxis yoki davolash;
- "to'liq atlas" (hozircha faqat muchalar suyaklari);
- hali o'lchanmagan natijalar, masalan "baho X % oshadi".

## 3. Bosqichlar

### 0-bosqich: tayyorgarlik (pilotdan oldin, 4–6 hafta ⚠️)

**Infratuzilma:**

- server, domen, SMTP, TLS ([runbook](../deploy/runbook.md));
- haqiqiy LLM eval (ruxsatingiz bilan) va model tanlovi.

**Kontent va hujjatlar:**

- 1 ta anatomiya eksperti kontentni tasdiqlaydi;
- foydalanish shartlari va maxfiylik siyosati (huquqshunos);
- rozilik varag'i ([pilot rejasi](../pilot/pilot-plan.md)).

**Tadqiqot:** 10+ talaba va 3+ o'qituvchi bilan intervyu ([interview_guide.md](../research/interview_guide.md)).

### 1-bosqich: birinchi pilot (1 semestr)

- **Kim bilan:** 1 universitet, 1 kafedra, 20–40 talaba, bepul.
- **Hamkorlik paketi:** [03_university_partnership.md](03_university_partnership.md).
- **O'lchanadigan narsalar:** haftalik faollik, viktorina natijalari, AI'dan foydalanish va 👍 ulushi, SUS, fikrlar.
- **Narx testi:**
  - pilot oxirida Van Westendorp so'rovnomasi;
  - "erta qo'llab-quvvatlovchi" Pro'ni oldindan sotib olish taklifi (ixtiyoriy).
- **Natija:** case study va kafedra mudirining yozma fikri (ruxsat bilan).

### 2-bosqich: birinchi pullik shartnomalar (2–3 semestr)

- Pilot universitetiga yillik litsenziya taklifi.
- Yana 2–4 ta tibbiyot OTMi bilan uchrashuv; har biriga 1 semestr bepul pilot.
- Xorijiy talabalar uchun ingliz tilidagi landing sahifasi va Pro.
- Talabalar orasida elchilar dasturi: Pro bepul beriladi, evaziga fikr-mulohaza va tadbirlar.

### 3-bosqich: kengayish

- Tibbiyot kollejlari.
- Rus tili va qo'shni davlatlar.
- LMS integratsiyasi (Moodle/LTI) — agar universitetlar talab qilsa.

## 4. Kanallar va taktikalar

| Kanal                        | Segment            | Taktika                                                                 | O'lchov                                |
| ---------------------------- | ------------------ | ----------------------------------------------------------------------- | -------------------------------------- |
| Bevosita sotuv               | Kafedra, prorektor | 30 daqiqalik demo (o'z noutbukida), pilot taklifi, bir sahifalik taklif | Uchrashuvlar → pilotlar → shartnomalar |
| Ilmiy-amaliy konferensiyalar | O'qituvchilar      | Stend yoki ma'ruza: "AI va 3D anatomiya ta'limida"                      | Kontaktlar soni                        |
| Telegram kanal / guruhlar    | Talabalar          | "Kun suyagi" postlari, viktorinalar, platformaga havola                 | Ro'yxatdan o'tishlar (UTM)             |
| Talabalar tashkilotlari      | Talabalar          | Imtihon oldidan bepul "mashq haftasi"                                   | Faol foydalanuvchilar                  |
| Xorijiy talabalar jamoalari  | Xorijiy talabalar  | Ingliz tilidagi demo, elchilar                                          | Pro konversiyasi                       |
| Kontent marketing            | Hamma              | Bepul atlas sahifalari (SEO), lotin–o'zbek lug'ati                      | Organik trafik                         |

## 5. Narx va sotuv qoidalari

Narxlar faraz; ular pilotda tekshiriladi.

- **Universitet:**
  - o'rin bo'yicha yillik narx, minimal o'rinlar soni bilan;
  - birinchi semestr bepul pilot;
  - narx shartnomada so'mda belgilanadi; kursni sana bilan ko'rsatib qayd etish kerak.
- **Talaba:** oylik va semestrlik Pro. Talaba guvohnomasi bo'yicha chegirma yo'q, chunki narx allaqachon mahalliy.
- **To'lov:** mahalliy to'lov tizimlari. Tanlov va komissiya tarifi hali tekshirilmagan (modelda 3 % faraz). Universitetlar uchun bank o'tkazmasi va hisob-faktura.
- **Davlat xaridlari:** davlat OTMlari xaridni qonunchilik bo'yicha amalga oshiradi (davlat xaridlari tartibi 🔍). Buni birinchi uchrashuvda so'rash kerak, chunki u sotuv siklini belgilaydi.

## 6. Voronka va maqsadlar

Birinchi 12 oy uchun bazaviy ssenariy (faraz):

| Bosqich                                  | Maqsad              |
| ---------------------------------------- | ------------------- |
| Kafedralar bilan uchrashuv               | 10                  |
| Bepul pilotlar                           | 2–3                 |
| Pullik universitet shartnomalari         | 1–2                 |
| Ro'yxatdan o'tgan bepul foydalanuvchilar | 3 000               |
| Pro (mahalliy + xorijiy)                 | ≈ 190 (model, 2027) |

## 7. Asosiy metrikalar (har oy)

- **Faollik:** faol talabalar (haftalik, oylik), o'rtacha o'rganish vaqti.
- **Universitetlar:**
  - pilot → pullik konversiyasi;
  - litsenziya o'rinlaridan foydalanish ulushi (faol o'rinlar / sotilgan o'rinlar).
- **B2C:** Pro konversiyasi va churn.
- **AI:**
  - xarajat — bitta xabar va bitta faol foydalanuvchi uchun (Prometheus + provayder paneli);
  - "manbada yo'q" ulushi.
- **Fikrlar:** NPS yoki SUS, pilot fikrlari soni va hal qilinganlar ulushi.

## 8. Xavflar

GTM'ga tegishlilari:

| Xavf                                                       | Belgi                          | Javob                                                                        |
| ---------------------------------------------------------- | ------------------------------ | ---------------------------------------------------------------------------- |
| Kafedra pilotga rozi, lekin sotib olmaydi                  | Pilotdan keyin 2 oy javob yo'q | Xaridni kim hal qilishini erta aniqlash (prorektor, bo'lim); kichikroq paket |
| Talabalar faqat imtihon oldidan kiradi                     | Faollik mavsumiy               | Semestrlik Pro; o'qituvchi topshiriqlari (keyingi versiya)                   |
| Xorijiy talabalar Kenhub/Complete Anatomy'ni afzal ko'radi | Konversiya < 0,5 %             | Farqni o'lchash: mahalliy o'quv dasturi, narx; segmentni qayta baholash      |
