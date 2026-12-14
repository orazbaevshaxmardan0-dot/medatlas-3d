# MedAtlas 3D — biznes-reja (qoralama v0.1)

_Sana: 2026-12-14 · Holat: **qoralama, pilotdan oldin**._

Bu hujjatdagi raqamlar ikki turga bo'linadi:

- **manbasi bor faktlar** — [sources.md](sources.md)dagi F-raqamlar;
- **farazlar** (⚠️) — ular [financial_model.xlsx](../finance/financial_model.xlsx) faylidagi sariq kataklarda turadi.

Prognozlar va'da emas. Ular pilot natijalari bilan qayta hisoblanadi.

## 1. Qisqacha

**MedAtlas 3D** — tibbiyot talabalari uchun inson anatomiyasini o'rgatadigan web-platforma. U o'zbek va ingliz tillarida ishlaydi va uchta asosiy vositadan iborat:

- interaktiv 3D atlas;
- manbaga asoslangan AI-tutor;
- testlar.

Platforma o'qituvchi va universitet uchun ham ishlaydi:

- kontent ekspert tekshiruvidan o'tadi (four-eyes);
- admin panel bor;
- pilot fikr-mulohazasi to'planadi.

|                |                                                                                                                                                                                      |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Holat          | MVP yozilgan va avtomatik testlardan o'tgan: backend 149, frontend 75, E2E 17 test. Production stack lokal sinovdan o'tgan. Haqiqiy serverga hali joylanmagan, foydalanuvchilar yo'q |
| Birinchi bozor | O'zbekistondagi tibbiyot OTMlari va ularning talabalari, shu jumladan xorijiy talabalar                                                                                              |
| Daromad modeli | Universitetga o'rin bo'yicha yillik litsenziya (asosiy) + talaba uchun Pro obuna (qo'shimcha)                                                                                        |
| Keyingi qadam  | Bitta universitetda bepul pilot ([pilot rejasi](../pilot/pilot-plan.md))                                                                                                             |

## 2. Muammo

Discovery'dagi gipotezalar intervyular bilan hali tasdiqlanmagan:

1. Anatomiya 3D fan, lekin talabalar asosan 2D darslik va cheklangan preparatlar bilan o'qiydi.
2. Xalqaro 3D platformalar asosan ingliz tilida. Bu hali tekshirilmagan (A7).
3. Xalqaro narxlar mahalliy daromadga nisbatan baland. Complete Anatomy talaba litsenziyasi yiliga $74,99 (F6). Bu O'zbekistondagi aholi jon boshiga YaIMning ≈ 1,9 % i ($3 968, F5).
4. Umumiy AI chatbotlar anatomiya bo'yicha manbasiz javob beradi.

## 3. Yechim (bugun bor narsa)

| Funksiya                                                                                                                              | Holat                                                                    |
| ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| 3D atlas: yuqori muchcha suyaklari (BodyParts3D, CC BY 4.0); tanlash, izolyatsiya, qidiruv                                            | ✅ yozilgan; pastki muchcha ma'lumotlari seed'da                         |
| AI-tutor: faqat tasdiqlangan manbalardan (Gray's Anatomy 1918) javob beradi, iqtibos bilan; tashxis va davolash savollarini rad etadi | ✅ oflayn provayder bilan sinalgan; haqiqiy LLM bilan eval o'tkazilmagan |
| Testlar: 4 tur, shu jumladan "3D modelda top"                                                                                         | ✅                                                                       |
| Talaba kabineti va progress                                                                                                           | ✅                                                                       |
| Admin: kontent tekshiruvi, savollar muharriri, manbalar, modellar, qayta indekslash, pilot fikrlari                                   | ✅                                                                       |
| O'qituvchi guruhlari va topshiriqlar, LMS integratsiyasi                                                                              | ❌ keyingi versiya (pilot talabiga qarab)                                |

## 4. Bozor

Tibbiyot talabalarining aniq soni ochiq manbalarda topilmadi (A1). Shuning uchun model "bozorning X %i" usulida emas, **pastdan yuqoriga** hisoblaydi: hamkor universitetlar × o'rinlar × narx.

Ma'lum faktlar:

- O'zbekistonda ≈ 1,535 mln oliy ta'lim talabasi bor (2025/26, F1). Tibbiyot ulushi noma'lum.
- 16 476 xorijiy talaba tibbiyotda o'qiydi (F2). Ular ingliz tilida o'qiydi va xalqaro platformalarni biladi. Bu **ikkinchi, alohida segment**: ularning to'lashga tayyorligi yuqoriroq bo'lishi mumkin (faraz).
- Tibbiyotda davlat grant kvotalari 2030/31 gacha har yili kamida 20 % oshishi kutilmoqda. Bu qaror loyihasi haqidagi xabar (F4).

**Kengayish:**

- O'zbekistondagi tibbiyot kollejlari;
- qoraqalpoq va rus tillari;
- qo'shni davlatlar (rus tilida o'qitiladigan tibbiyot OTMlari).

Ularning hajmi hali o'rganilmagan.

## 5. Biznes-model va narx gipotezalari

| Mahsulot                     | Kimga                                       | Narx (⚠️ faraz, bazaviy)                        | Asos                                                                                                                   |
| ---------------------------- | ------------------------------------------- | ----------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| **Universitet litsenziyasi** | Universitet (1–2-kurs, anatomiya kafedrasi) | $10 / o'rin / yil; birinchi semestr bepul pilot | AI xarajati bir o'ringa yiliga ≈ $2,3 (model). Narx tannarxdan ~4 barobar yuqori va xalqaro analogdan ~7 barobar arzon |
| **Student Pro** (mahalliy)   | Talaba                                      | $3/oy, yiliga ~6 oy to'lanadi                   | Pilotda narx testi bilan aniqlanadi (A2)                                                                               |
| **Pro (xorijiy talabalar)**  | Ingliz tilida o'qiydigan talabalar          | $5/oy                                           | Kenhub $26–39/oy (F7), Complete Anatomy ≈ $6,25/oy (F6)                                                                |
| **Bepul**                    | Hamma                                       | 0                                               | 3D atlas, demo testlar, kuniga cheklangan AI (arzon model)                                                             |

**AI tannarxi.** Bu modelning eng muhim topilmasi:

- hozirgi ilova sozlamasi Claude Opus 5.5 ($4 / $20 bir mln token uchun, F10);
- bir xabarga 5 000 kiruvchi va 1 200 chiquvchi token faraz qilinsa, xabar ≈ $0,044 turadi;
- $6/o'rin narxda shuning o'zi universitet daromadining deyarli hammasini yeydi.

Shuning uchun model uchta o'zgarishni faraz qiladi:

- pullik tarifda Sonnet 5.5 ($2 / $10) va prompt keshlash — xabar ≈ $0,019;
- bepul tarifda Haiku 5.5 ($0,10 / $0,50) — xabar ≈ $0,001;
- o'rin narxi $10.

Bu modellarning sifati o'zbek tilida **eval bilan tekshirilishi shart** (pullik; faqat ruxsatingiz bilan). Eval natijasiga qarab ilovadagi `LLM_MODEL` sozlamasi tanlanadi.

## 6. Raqobat

Batafsil: [competitor_matrix.md](../research/competitor_matrix.md) (qoralama, rasmiy saytlarda tekshirish kerak).

|                  | Complete Anatomy | Kenhub         | Visible Body       | MedAtlas 3D                      |
| ---------------- | ---------------- | -------------- | ------------------ | -------------------------------- |
| Talaba narxi     | $74,99/yil (F6)  | $26–39/oy (F7) | $34,99/yil (F8 ⚠️) | $3/oy (faraz)                    |
| 3D               | ✅               | ◐              | ✅                 | ✅ (hozircha muchalar suyaklari) |
| O'zbek tili      | ? (A7)           | ?              | ?                  | ✅                               |
| Manbali AI-tutor | ?                | ?              | ?                  | ✅                               |
| Kontent qamrovi  | to'liq tana      | to'liq tana    | to'liq tana        | **juda tor** — asosiy zaif tomon |

**Ochiq tan olinadigan zaif tomon:** kontent hajmi raqobatchilardan ko'p marta kichik. Farq strategiyasi to'liq atlas emas. U uch narsaga tayanadi:

- mahalliy til;
- mahalliy o'quv dasturiga moslik;
- tekshirilgan manbali AI;
- arzon narx va universitet ish jarayoni.

## 7. Go-to-market

Batafsil: [02_go_to_market.md](02_go_to_market.md) va [03_university_partnership.md](03_university_partnership.md).

1. Bitta universitet kafedrasi bilan bepul pilot (1 semestr, 20–40 talaba).
2. Pilot natijalari asosida case study va kafedra tavsiyasi.
3. Qolgan tibbiyot OTMlariga to'g'ridan-to'g'ri sotuv.
4. Talabalar orasida organik o'sish (Telegram, talabalar tashkilotlari).
5. Xorijiy talabalar segmenti uchun ingliz tilidagi kanallar.

## 8. Jamoa va operatsiyalar

**Hozir:** bitta asoschi-dasturchi. Bu eng katta xavf (bus factor, T8).

Model bo'yicha 5 yilda yollanadiganlar:

- 2 ta dasturchi;
- anatomiya ekspertlari (qisman bandlik);
- hamkorlik bo'yicha menejer;
- dizayner yoki 3D mutaxassis;
- qo'llab-quvvatlash xodimi.

Maoshlar — faraz; mahalliy maosh bozori tekshirilmagan.

**Yuridik tuzilma:** IT Park rezidentligi faraz qilingan. Unda foyda solig'i 0 %, JShDS 7,5 % (F9). Muddat va Toshkentdagi shartlar 2026-12 da o'zgargan bo'lishi mumkin, shuning uchun buxgalter bilan tekshirilsin.

## 9. Moliyaviy prognoz

Prognoz [financial_model.xlsx](../finance/financial_model.xlsx) faylida. Barcha kirish qiymatlari faraz.

| Ko'rsatkich                        | Pessimistik  | Bazaviy      | Optimistik |
| ---------------------------------- | ------------ | ------------ | ---------- |
| Daromad 2027                       | $3,1k        | $12,0k       | $32,0k     |
| Daromad 2029                       | $11,5k       | $50,4k       | $135,6k    |
| Daromad 2031                       | $21,1k       | $94,8k       | $279,8k    |
| Faol universitetlar 2031           | 5,8          | 13,5         | 22,1       |
| Yalpi marja 2031                   | 60 %         | 71 %         | 76 %       |
| EBITDA 2031                        | −$161,6k     | −$115,6k     | +$18,9k    |
| Birinchi ijobiy EBITDA yili        | 5 yilda yo'q | 5 yilda yo'q | 2031       |
| 5 yillik moliyalashtirish ehtiyoji | $549k        | $425k        | $96k       |
| Birinchi 18 oy ehtiyoji (taxminan) | $89k         | $79k         | $46k       |

**Xulosa:**

- Faqat O'zbekiston bozori va hozirgi narx farazlari bilan bazaviy ssenariy 5 yilda o'zini qoplamaydi.
- Xarajatlarning asosiy qismi — jamoa.
- Zararsizlikka yetish uchun quyidagilardan kamida biri kerak:
  - ko'proq universitetlar (kollejlar, qo'shni davlatlar);
  - yuqoriroq o'rin narxi (pilotda tekshiriladi);
  - jamoani sekinroq kengaytirish;
  - grantlar.

Bu raqamlar investorga yashirilmasdan, farazlari bilan birga ko'rsatiladi.

## 10. Moliyalashtirish

Taklif — bosqichma-bosqich (summalarni siz belgilaysiz):

1. **Grant va bepul resurslar (hozir).** Masalan:
   - IT Park va davlat innovatsiya dasturlari (🔍 shartlar tekshirilsin);
   - Voyage bepul 200 mln token (F11).
2. **Pre-seed (pilotdan keyin).** Taxminan 18 oylik ish uchun. Model bo'yicha bu bazaviy ssenariyda ~$80k. Mablag' sarflanadigan yo'nalishlar:
   - ikkinchi dasturchi;
   - kontent (mushaklar, organlar);
   - hamkorlik menejeri;
   - 3–5 universitetga chiqish.
3. **Seed.** Faqat quyidagilar isbotlangandan keyin:
   - takroriy universitet shartnomalari;
   - Pro konversiyasi.

## 11. Xavflar

Discovery §12 dagi jadval amal qiladi. Phase 10–11 dan keyingi eng muhimlari:

| Xavf                                  | Kamaytirish                                                                                                    |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| AI tannarxi narxdan yuqori            | Arzonroq model va keshlash (eval bilan); bepul tarifda limit; `medatlas_ai_answers_total` metrikasini kuzatish |
| Universitet sotuv sikli uzoq (B2)     | Bepul pilot; kafedra darajasidagi kichik shartnoma; kollejlar                                                  |
| Kontent tor                           | Ekspert tekshiruvi jarayoni tayyor; keyingi tizimlar uchun kontent byudjeti modelda                            |
| BodyParts3D litsenziya ziddiyati (T2) | DBCLS'ga yozma so'rov, huquqshunos                                                                             |
| Bitta dasturchi (T8)                  | Hujjatlar, testlar, runbook; birinchi yollash — dasturchi                                                      |
| Shaxsiy ma'lumotlar qonunchiligi (B4) | Minimal ma'lumot, bemor ma'lumotisiz, huquqshunos                                                              |

## 12. 12 oylik maqsadlar (milestone'lar)

Muddatlar faraz.

1. Pilot boshlandi, 1 universitet, 20–40 talaba. SUS va metrikalar yig'ildi.
2. Haqiqiy LLM eval o'tkazildi va model tanlandi. AI tannarxi o'lchandi.
3. Pilotdan keyin birinchi pullik universitet shartnomasi.
4. Narx testi: Student Pro uchun to'lashga tayyorlik o'lchandi.
5. Kontent: pastki muchcha va kamida bitta yangi tizim, ekspert tasdiqlagan.
6. BodyParts3D litsenziyasi yozma ravishda tasdiqlandi.
