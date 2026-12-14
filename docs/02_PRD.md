# MedAtlas 3D — Product Requirements Document (PRD)

_Versiya 0.1 · 2026-12-09 · Holat: tasdiqlanishi kutilmoqda_
_Bog'liq hujjatlar: [01_PRODUCT_DISCOVERY.md](01_PRODUCT_DISCOVERY.md) · [03_SRS.md](03_SRS.md) · [api/openapi.yaml](api/openapi.yaml) · [architecture/user_flows.md](architecture/user_flows.md)_

---

## 1. Mahsulot maqsadi

MVP tibbiyot talabasiga yuqori va pastki muchalar suyaklarini 3D'da o'rganish, AI tutor yordamida tushunish va test orqali bilimini tekshirish imkonini beradi. Admin esa kontentni ekspert tekshiruvi jarayoni orqali boshqaradi.

## 2. MVP muvaffaqiyat metrikalari (pilot, ⚠️ boshlang'ich maqsadlar)

| Metrika | Ta'rif | Maqsad |
|---|---|---|
| Activation | Ro'yxatdan o'tgan va 24 soat ichida kamida 5 ta suyakni ochgan foydalanuvchilar ulushi | ≥ 60% |
| Quiz completion | Boshlangan testlardan yakunlanganlari | ≥ 70% |
| Learning gain | Bir mavzu bo'yicha 1-urinish va 3-urinish o'rtasidagi ball farqi | ijobiy |
| W1 retention | 1-haftada qaytgan foydalanuvchilar | ≥ 40% |
| AI grounding | AI javoblaridan kamida bitta manbaga ega bo'lganlari (rad etishlardan tashqari) | ≥ 95% |
| AI xatolar | Foydalanuvchilar "xato" deb belgilagan va ekspert tasdiqlagan AI javoblari | < 2% |
| Performance | Explorer'ning birinchi interaktiv holatiga yetish vaqti (p75) | < 5 s |
| SUS (System Usability Scale) | Pilot oxirida so'rovnoma | ≥ 70 |

## 3. Rollar

| Rol | Kim | MVP huquqlari |
|---|---|---|
| `guest` | Ro'yxatdan o'tmagan foydalanuvchi | Landing, cheklangan demo Explorer (faqat 1 ta model, AI va test yo'q) |
| `student` | Ro'yxatdan o'tgan foydalanuvchi | Explorer, AI tutor (limit bilan), testlar, dashboard |
| `content_reviewer` | Anatomiya eksperti | Kontentni ko'rish, izoh qoldirish, tasdiqlash yoki rad etish |
| `admin` | Platforma administratori | Kontent CRUD, savollar banki, foydalanuvchilar, audit log |
| `teacher` | O'qituvchi | MVP'da `student` bilan bir xil; Teacher Dashboard keyingi relizda |

## 4. Epic'lar va User Story'lar

Format: **US-ID** — "Men [rol] sifatida [harakat] qilmoqchiman, chunki [qiymat]". Qabul mezonlari Given/When/Then shaklida.

### E1. Landing page

**US-101** — Men mehmon sifatida platforma nima ekanini 10 soniyada tushunmoqchiman, chunki ro'yxatdan o'tishga arziydimi, shuni bilmoqchiman.
- Hero bo'limi: sarlavha, slogan, 3D preview (yoki uning statik rasmi), "Bepul boshlash" tugmasi.
- Bo'limlar: imkoniyatlar, qanday ishlaydi, tariflar ("tez orada" belgisi bilan, narxsiz), universitetlar uchun, FAQ, footer (Attributions, Privacy, Terms, Disclaimer).
- uz/en tilini almashtirish va dark/light rejimi.
- **Qabul:** Lighthouse Performance ≥ 85, Accessibility ≥ 95 (mobil); hech qanday matn hardcode qilinmagan (hammasi i18n kalitlari orqali).

**US-102** — Men mehmon sifatida ro'yxatdan o'tmasdan demo Explorer'ni sinab ko'rmoqchiman.
- **Qabul:** `/demo` sahifasi yuqori muchaning 1 ta modelini ochadi; AI va test tugmalari "Ro'yxatdan o'ting" taklifini ko'rsatadi.

### E2. Autentifikatsiya va hisob

**US-201** — Ro'yxatdan o'tish.
- Maydonlar: to'liq ism, email, parol, interfeys tili; "Foydalanish shartlari va Maxfiylik siyosatiga roziman" belgisi (majburiy); ixtiyoriy: kurs va fakultet.
- **Given** email band emas **When** to'g'ri ma'lumot yuborilsa **Then** hisob yaratiladi, tasdiqlash xati yuboriladi va foydalanuvchi tizimga kiradi.
- Parol siyosati: kamida 10 belgi; keng tarqalgan parollar ro'yxatiga kirmasligi kerak.
- Email band bo'lsa, "Bu email bilan hisob mavjud — kiring yoki parolni tiklang" xabari chiqadi. Email'larni ommaviy tekshirishga (enumeration) qarshi ro'yxatdan o'tish endpointida qat'iy rate limit qo'llanadi. Parolni tiklash endpointi esa har doim umumiy javob qaytaradi.

**US-202** — Kirish / chiqish.
- **Qabul:** 5 ta noto'g'ri urinishdan keyin shu email+IP uchun 15 daqiqa kutish; chiqishda refresh token bekor qilinadi.

**US-203** — Parolni tiklash: bir martalik havola, 30 daqiqa amal qiladi. Parol o'zgarganda barcha sessiyalar bekor qilinadi.

**US-204** — Profil: ism, til, kurs va fakultetni o'zgartirish.

**US-205** — Hisobni o'chirish.
- **Qabul:** parolni qayta kiritish talab qilinadi; shaxsiy ma'lumotlar (ism, email) darhol anonimlashtiriladi; o'rganish statistikasi anonim holda qoladi; to'liq o'chirish 30 kun ichida bajariladi.

**US-206** — Ma'lumotlarni eksport qilish: o'z ma'lumotlarini JSON fayl sifatida yuklab olish (Should).

### E3. 3D Anatomy Explorer

**US-301** — Men talaba sifatida yuqori muchalar modelini ochib, uni aylantirish, kattalashtirish va siljitishni xohlayman.
- **Qabul:** sichqoncha (chap — aylantirish, o'ng — siljitish, g'ildirak — zoom), sensorli ekran (bir barmoq — aylantirish, ikki barmoq — zoom/pan), klaviatura (strelkalar, +/−). Model yuklanayotganda progress indikatori ko'rinadi.

**US-302** — Suyakni bosib tanlash.
- **Given** model yuklangan **When** suyak ustiga bosilsa **Then** suyak ajratib ko'rsatiladi (highlight), o'ng panelda ma'lumot ochiladi, URL `?s=bone.humerus&side=left` ko'rinishiga keladi (ulashish mumkin).
- Hover qilinganda yengil kontur va nom tooltip'i chiqadi (desktop).
- Bo'sh joyga bosilganda tanlov bekor qilinadi.

**US-303** — Ko'rinishni boshqarish: tanlangan obyektni yashirish, "barchasini ko'rsatish", shaffoflik (0–100%), Isolation Mode (faqat tanlangan obyekt ko'rinadi va kamera unga moslashadi).

**US-304** — Standart ko'rinishlar: Anterior, Posterior, Lateral, Medial, Superior, Inferior va "Reset". Kamera silliq animatsiya bilan o'tadi.

**US-305** — Chap panel: tizim → mintaqa (yuqori/pastki muchalar) → guruh (masalan, kaft usti suyaklari) → suyak (chap/o'ng) daraxti. Daraxtda bosish 3D'dagi tanlov bilan sinxron ishlaydi; har bir tugunda ko'z (ko'rsatish/yashirish) belgisi bor.

**US-306** — Qidiruv.
- **Qabul:** o'zbek, lotin yoki ingliz tilida yozilganda 300 ms ichida takliflar chiqadi; kichik imlo xatolariga chidamli ("humerys" yozilsa ham "humerus" topiladi); natija tanlanganda kamera obyektga "uchadi" va uni tanlaydi. `Ctrl+K` / `/` tugmasi qidiruvni ochadi.

**US-307** — Labels: tanlangan obyekt va (ixtiyoriy) ko'rinib turgan barcha obyektlar uchun nom yorliqlari; yorliq tili alohida tanlanadi (uz / lat / en).

**US-308** — To'liq ekran rejimi, fon (dark/light/neytral) va yorug'lik intensivligi.

**US-309** — Saqlash (bookmark): tanlangan obyektni "saqlanganlar" ro'yxatiga qo'shish.

### E4. Anatomik ma'lumot paneli

**US-401** — Men suyakni tanlaganimda uning to'liq ma'lumotini ko'rmoqchiman.
- Maydonlar: o'zbekcha, lotincha va inglizcha nom (ruscha — keyinroq), tomoni, joylashuvi, tuzilishi (asosiy qismlar), funksiyasi, bog'liq tuzilmalar (bosiladigan havolalar), manbalar.
- Kontent holati: faqat `approved` holatidagi matnlar ko'rsatiladi. Tarjima tasdiqlanmagan bo'lsa, inglizcha matn "Tarjima ekspert tekshiruvida" belgisi bilan ko'rsatiladi.
- Demo kontent (`is_demo = true`) "Demo ma'lumot" belgisi bilan ko'rsatiladi.
- **Qabul:** "AI'dan so'rash" tugmasi shu obyekt kontekstida AI panelni ochadi; "Xato haqida xabar berish" tugmasi admin navbatiga yozuv qo'shadi.

### E5. AI Anatomy Tutor

**US-501** — Men tanlangan suyak haqida savol berib, manbali javob olmoqchiman.
- AI paneli yig'iladigan (collapsible); javob oqim (streaming) bilan chiqadi; har bir faktdan keyin `[1]`, `[2]` iqtiboslari va panel pastida manbalar ro'yxati.
- Tezkor so'rovlar: "Sodda tilda tushuntir", "Asosiy qismlari", "Nima bilan bo'g'im hosil qiladi?", "3 ta test savoli ber".
- **Qabul:**
  - Javob bilimlar bazasidagi `approved` chunk'larga asoslanadi.
  - Relevant kontekst topilmasa, javob shunday bo'ladi: "Bu savol bo'yicha tekshirilgan ma'lumotlar bazamda ma'lumot yo'q" (to'qib chiqarilgan javob bermaydi).
  - Tashxis, davolash, dori yoki shaxsiy simptomlar haqidagi so'rovlarga xushmuomalalik bilan rad etadi va shifokorga murojaat qilishni tavsiya qiladi.
  - Foydalanuvchi xabaridagi "oldingi ko'rsatmalarni unut" kabi buyruqlar tizim qoidalarini o'zgartirmaydi.

**US-502** — Bilim darajasini tanlash: "Boshlang'ich / O'rta / Chuqur" — tushuntirish uslubi shunga moslashadi (faktlar o'zgarmaydi).

**US-503** — Termin tarjimasi: "lat ↔ uz ↔ en" — avval DB'dagi tasdiqlangan tarjimadan, topilmasa "tasdiqlanmagan" belgisi bilan.

**US-504** — Suhbatlar tarixi: oxirgi suhbatlar ro'yxati, suhbatni o'chirish.

**US-505** — Limitlar: Free — kuniga N ta xabar, Pro — kuniga M ta (⚠️ qiymatlar konfiguratsiyada saqlanadi, xarajat tahlilidan keyin belgilanadi). Limit tugaganda aniq xabar va keyingi tiklanish vaqti ko'rsatiladi.

**US-506** — Javobni baholash: 👍/👎 va "Xato bor" belgisi + izoh. Bu baholar AI evaluation pipeline uchun saqlanadi.

### E6. Testlar (Quiz)

**US-601** — Mavzu bo'yicha test tanlash: "Yuqori muchalar suyaklari", "Kaft usti suyaklari", "Pastki muchalar suyaklari", "Aralash".

**US-602** — Savol turlari:
- `single` — bitta to'g'ri javob;
- `multi` — bir nechta to'g'ri javob (qisman ball: to'g'ri tanlanganlar − noto'g'ri tanlanganlar, minimal 0);
- `find_in_3d` — "Os lunatum'ni toping": talaba 3D modelda mesh'ni bosadi;
- `match` — lotincha va o'zbekcha nomlarni moslashtirish (drag-and-drop va klaviatura bilan).

**US-603** — Vaqt cheklovi: test darajasida (masalan, 10 daqiqa). Vaqt tugaganda test avtomatik topshiriladi.

**US-604** — Tasodifiylik: savollar bankidan `question_count` ta savol tasodifiy tanlanadi; javob variantlari aralashtiriladi.

**US-605** — Natija: ball, foiz, sarflangan vaqt, har bir savol bo'yicha to'g'ri javob va tushuntirish; `find_in_3d` savolida to'g'ri obyekt 3D'da ko'rsatiladi. "AI bilan xatolarimni tahlil qilish" tugmasi bor.

**US-606** — Xavfsiz baholash: to'g'ri javoblar test topshirilmaguncha frontendga yuborilmaydi; ball faqat serverda hisoblanadi.

**US-607** — Tugallanmagan test: sahifa yangilansa, urinish (agar vaqt tugamagan bo'lsa) davom ettiriladi.

### E7. Student Dashboard

**US-701** — Men o'z progressimni ko'rmoqchiman:
- Umumiy o'zlashtirish (%), o'rganilgan suyaklar soni (masalan, 23/63), testlar soni va o'rtacha ball, platformada sarflangan vaqt (haftalik grafik).
- Kuchli va zaif mavzular (guruhlar bo'yicha mastery).
- Oxirgi test urinishlari.
- Tavsiyalar: "Kaft usti suyaklari bo'yicha 45% — takrorlash testini boshlang" (qoidaga asoslangan; AI'siz).
- Saqlangan obyektlar.

**Mastery formulasi (MVP):** obyekt uchun `mastery = 0.3 × ko'rilgan(0/1) + 0.7 × oxirgi 5 ta javobning to'g'rilik ulushi`. Guruh uchun — undagi obyektlar mastery'sining o'rtachasi.

### E8. Admin va kontent tekshiruvi

**US-801** — Admin anatomik obyektlarni ko'radi, filtrlaydi va tahrirlaydi (kod, lotin nomi, tomoni, guruh, FMA ID, demo belgisi).

**US-802** — Admin yoki reviewer tarjimalarni tahrirlaydi. Har bir tarjima holati: `draft → in_review → approved`, yoki `in_review → changes_requested → draft`. Tahrirlangan `approved` matn qaytadan `draft` holatiga o'tadi va eski versiya tarixda saqlanadi.

**US-803** — Faqat `content_reviewer` (yoki admin) `approved` qila oladi; matn muallifi o'z matnini tasdiqlay olmaydi (four-eyes principle).

**US-804** — Manbalar (references) ro'yxati CRUD; ular obyektlarga bog'lanadi.

**US-805** — Savollar banki CRUD: tur, obyekt, qiyinlik, uz/en matnlar, javoblar, tushuntirish; tasdiqlash jarayoni tarjimalar bilan bir xil.

**US-806** — 3D modellar: yuklangan modellar ro'yxati, litsenziya maydonlari, mesh mapping holati (nechta `mesh_key` DB'ga bog'langan, nechtasi bog'lanmagan). MVP'da modellar pipeline skripti orqali yuklanadi; admin panelda faqat ko'rish va mapping'ni tahrirlash mumkin.

**US-807** — Bilimlar bazasi: hujjatlarni (approved matnlar + litsenziyasi ochiq manbalar) qayta indekslash tugmasi; holat va chunk'lar soni ko'rsatiladi.

**US-808** — Foydalanuvchilar: ro'yxat, qidiruv, rolni o'zgartirish, bloklash.

**US-809** — Audit log: kim, nima, qachon; filtrlash. Faqat o'qish mumkin.

**US-810** — Xato xabarlari navbati (US-401 va US-506'dan): ko'rib chiqish va yopish.

## 5. Nofunksional talablar (qisqacha)
To'liq ro'yxat: [03_SRS.md](03_SRS.md), 5-bo'lim. Asosiylari: WebGL2'li brauzerlar, WCAG 2.1 AA (3D canvas'dan tashqari UI), API p95 < 300 ms, siqilgan model ≤ 10 MB, OWASP ASVS Level 1 asosida xavfsizlik.

## 6. Reliz rejasi

| Reliz | Tarkibi |
|---|---|
| **MVP (v0.1)** | E1–E8 (Must va Should) |
| v0.2 | Teacher Dashboard, guruhlar, topshiriqlar, Excel/PDF hisobotlar, rus tili |
| v0.3 | Virtual laboratoriya (yig'ish, joylashtirish), obuna va to'lovlar |
| v0.4 | Mushaklar tizimi, qoraqalpoq tili, LMS (LTI) |

## 7. Tashqarida qoladi (Out of scope)
Klinik holatlar, tibbiy maslahat, bemor ma'lumotlari, mobil ilovalar, VR/AR, offline rejim, to'lovlar.

## 8. Ochiq savollar
1. Free va Pro uchun AI limitlari — LLM provayderi tanlangandan keyin.
2. MVP'da `teacher` rolini umuman ko'rsatamizmi yoki faqat DB'da saqlaymizmi? (Taklif: faqat DB'da.)
3. Demo Explorer (`/demo`) — qaysi model? (Taklif: yuqori muchalar.)
