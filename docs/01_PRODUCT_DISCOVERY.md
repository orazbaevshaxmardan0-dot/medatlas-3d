# MedAtlas 3D — Phase 1: Product Discovery & Initial Plan

> **Explore. Learn. Understand.**
> Hujjat versiyasi: 0.1 (qoralama) · Sana: 2026-12-09 · Holat: tasdiqlanishi kutilmoqda

**Belgilar:**
- ✅ **Fakt** — umumiy ma'lum yoki tekshirish oson bo'lgan ma'lumot.
- ⚠️ **Faraz** — tekshirilishi shart bo'lgan taxmin (bozor hajmi, narx, muddat, xarajat).
- 🔍 **Tekshirish kerak** — qaror qabul qilishdan oldin manbadan tasdiqlanishi lozim.

Ushbu hujjatdagi barcha raqamlar (xarajat, muddat, foydalanuvchi soni) **faraz** hisoblanadi va bozor tadqiqoti hamda pilot natijalari asosida yangilanadi.

---

## 1. Executive Summary

**MedAtlas 3D** — tibbiyot talabalari va o'qituvchilari uchun inson anatomiyasini interaktiv 3D modellar, virtual laboratoriyalar, manbaga asoslangan AI-tutor va adaptiv testlar orqali o'rgatuvchi SaaS platforma.

| Parametr | Qiymat |
|---|---|
| Yo'nalish | MedTech · EdTech · AI · Interactive 3D |
| Model | B2C (Student Pro / Teacher Pro) + B2B (University Enterprise) |
| Birinchi bozor | O'zbekiston (keyin Markaziy Osiyo va MDH) |
| Tillar (MVP) | O'zbek, ingliz → keyin rus, qoraqalpoq |
| Birinchi platforma | Web (desktop + planshet) |
| MVP qamrovi | Yuqori va pastki muchalar suyaklari, AI Tutor, testlar, dashboard |
| Asosiy farq | Mahalliy tillar + manbaga bog'langan AI + o'qituvchi/universitet ish jarayonlari |

**Muhim chegara:** MedAtlas 3D — ta'lim vositasi. U klinik tashxis qo'ymaydi, davolash tavsiya qilmaydi va shifokor o'rnini bosmaydi. Bu cheklov mahsulot matnlarida, AI tizim promptida va foydalanish shartlarida qayd etiladi.

---

## 2. Problem Statement

### 2.1. Asosiy muammolar (⚠️ intervyular orqali tasdiqlanishi kerak)

1. **Kadavr va anatomik preparatlarga cheklangan kirish.** Ko'plab tibbiyot ta'lim muassasalarida amaliy anatomiya uchun materiallar yetarli emas yoki faqat dars vaqtida mavjud.
2. **2D darsliklar fazoviy tasavvurni yomon shakllantiradi.** Anatomiya — 3D fan; suyak yuzalari, bo'g'imlar va munosabatlarni tekis rasmdan tushunish qiyin.
3. **Til to'sig'i.** Xalqaro 3D anatomiya platformalari asosan ingliz tilida; o'zbek va qoraqalpoq tilidagi sifatli interaktiv kontent deyarli yo'q (🔍 raqobatchilar tahlilida tasdiqlansin).
4. **Narx.** Xalqaro premium platformalar mahalliy talabalar to'lov qobiliyatiga mos kelmasligi mumkin (🔍 hozirgi narxlar va mintaqaviy narxlash tekshirilsin).
5. **O'qituvchi uchun nazorat vositalari yo'qligi.** O'qituvchi talabalarning mustaqil ishini, xatolarini va o'zlashtirishini raqamli kuzatish imkoniga ega emas.
6. **Umumiy AI chatbotlar ishonchsiz.** Ular manbasiz javob beradi, anatomik faktlarni to'qib chiqarishi (hallucination) mumkin.

### 2.2. Muammo bayonoti (bir jumlada)

> O'zbekiston va mintaqadagi tibbiyot talabalari anatomiyani fazoviy tushunish uchun o'z tilida, arzon, ilmiy ishonchli va o'qituvchi nazorati bilan bog'langan interaktiv vositaga ega emas.

---

## 3. Value Proposition

| Segment | Og'riq nuqtasi | MedAtlas 3D qiymati |
|---|---|---|
| Talaba | Fazoviy tushunish qiyin, til to'sig'i, imtihonga tayyorlanish | O'z tilida 3D atlas, 4 tilli terminologiya (uz/lat/en/ru), AI tutor, test va xatolar tahlili |
| O'qituvchi | Mustaqil ishni nazorat qilish qiyin | Guruhlar, topshiriqlar, avtomatik baholash, hisobotlar (Excel/PDF) |
| Universitet | Kadavr/preparat yetishmasligi, raqamlashtirish talablari | Korporativ litsenziya, markaziy boshqaruv, foydalanish statistikasi |
| Mustaqil o'rganuvchi | Ishonchli manba topish qiyin | Manbaga bog'langan, ekspert tekshiruvidan o'tgan kontent |

**UVP:** *"Inson anatomiyasini o'z tilingizda, 3D'da va manbaga asoslangan AI ustoz bilan o'rganing — o'qituvchingiz esa natijangizni real vaqtda ko'radi."*

---

## 4. Maqsadli auditoriya va User Personas

### 4.1. Segmentlar (ustuvorlik bo'yicha)

1. **Asosiy (MVP):** 1–2 kurs tibbiyot talabalari (anatomiya fani asosan shu kurslarda o'qitiladi).
2. **Ikkilamchi:** anatomiya kafedrasi o'qituvchilari.
3. **B2B xaridor:** tibbiyot universitetlari va kollejlari rahbariyati (o'quv ishlari prorektori, kafedra mudiri, IT bo'lim).
4. **Keyingi bosqich:** tibbiyot kollejlari, hamshiralik, sport/fizioterapiya ta'limi, mustaqil o'rganuvchilar.

### 4.2. Personalar (⚠️ intervyulardan keyin yangilanadi)

**Persona A — "Dilnoza", 1-kurs talabasi, 18 yosh**
- Smartfon + ba'zan noutbuk; internet tezligi o'zgaruvchan.
- Maqsad: osteologiya bo'yicha nazoratdan o'tish.
- Muammo: lotincha terminlarni yodlash, suyak yuzalari va o'simtalarini fazoda tasavvur qilish.
- Kerak: tez yuklanadigan model, lotincha–o'zbekcha nomlar, mashq testlari.

**Persona B — "Rustam Karimovich", anatomiya kafedrasi dotsenti, 45 yosh**
- 4–6 guruhga dars beradi.
- Muammo: mustaqil ish bajarilganini tekshirish qiyin; preparatlar yetishmaydi.
- Kerak: topshiriq berish, natijalarni guruh kesimida ko'rish, hisobot eksporti.

**Persona C — "Universitet IT/o'quv bo'limi"**
- Kerak: korporativ litsenziya, foydalanuvchilarni ommaviy qo'shish, ma'lumotlar xavfsizligi, hisobotlar, kelajakda LMS (masalan, Moodle) integratsiyasi.

---

## 5. Raqobatchilarni o'rganish rejasi

### 5.1. Raqobatchilar ro'yxati (benchmark)

| Raqobatchi | Turi | O'rganiladigan jihat |
|---|---|---|
| Complete Anatomy | B2C/B2B, 3D atlas | 3D UX, qatlamlar, ta'lim kurslari |
| BioDigital Human | Web 3D platforma, B2B | Web performance, embed, API |
| Visible Body | 3D atlas + kurslar | Quiz mexanikasi, kurs integratsiyasi |
| Primal Pictures | Akademik 3D kontent | Universitet litsenziyalash modeli |
| Kenhub | 2D atlas + video + quiz | Kontent strukturasi, spaced repetition |
| Anatomage | Apparat (virtual dissection table) | Universitetlar sotib olish jarayoni |
| Z-Anatomy | Ochiq manbali atlas | Ochiq modellar sifati |
| Mahalliy yechimlar | 🔍 aniqlanadi | Mahalliy bozordagi alternativalar |

> Biz ushbu platformalarni faqat **funksional benchmark** sifatida o'rganamiz. Dizayn, brend, matnlar va 3D kontent ko'chirilmaydi.

### 5.2. Metodika (1–2 hafta)

1. **Feature matrix:** har bir raqobatchi uchun 40+ funksiya (3D boshqaruv, qatlamlar, quiz turlari, tillar, offline, LMS, AI, narx modeli) — "bor/yo'q/qisman".
2. **UX audit:** asosiy ssenariylar (suyakni topish, ma'lumot o'qish, test topshirish) — necha qadam, qancha vaqt.
3. **Narx tahlili:** rasmiy saytlardagi narxlar, mintaqaviy chegirmalar, universitet litsenziyalari (🔍 har biri sana bilan qayd etiladi).
4. **Til qo'llab-quvvatlash:** o'zbek/rus/qoraqalpoq mavjudligi.
5. **Sharhlar tahlili:** App Store/Google Play sharhlaridan og'riq nuqtalari (shikoyatlar → bizning imkoniyat).
6. **Mahalliy bozor:** 10–15 talaba va 5–7 o'qituvchi bilan intervyu, 1–2 universitet bilan muhokama.

**Natija:** `docs/research/competitor_matrix.xlsx` va `docs/research/interviews_summary.md`.

---

## 6. Startapning farqlovchi xususiyatlari

1. **Mahalliy tillar birinchi o'rinda:** o'zbek (lotin), qoraqalpoq, rus, ingliz + lotin terminologiyasi alohida maydon sifatida.
2. **Manbaga bog'langan AI Tutor (RAG):** har bir javob tekshirilgan bilimlar bazasidan olinadi va manba ko'rsatiladi; ma'lumot bo'lmasa — "bilmayman" deydi.
3. **Ekspert tekshiruvi jarayoni (content review workflow):** har bir anatomik matn va tarjima `draft → review → approved` holatidan o'tadi; kim tasdiqlagani audit logda.
4. **O'qituvchi–talaba aylanasi:** topshiriq → bajarish → avtomatik baholash → xatolar tahlili → o'qituvchi hisoboti.
5. **Mahalliy o'quv dasturiga moslashuv:** mavzular mahalliy anatomiya o'quv rejasi (🔍 kafedralar bilan kelishiladi) tartibida tuziladi.
6. **Yengil web-yechim:** Draco/KTX2 siqish, LOD, progressiv yuklash — o'rtacha internet va noutbuklarda ishlashi uchun.
7. **Mintaqaviy narx:** mahalliy to'lov qobiliyatiga mos tariflar (⚠️ tadqiqotdan keyin).

---

## 7. MVP funksional talablari

### 7.1. Rollar

`student`, `teacher`, `admin` (MVP'da teacher paneli minimal; to'liq Teacher Dashboard — MVP'dan keyin).

### 7.2. Funksional talablar

| ID | Modul | Talab | Ustuvorlik |
|---|---|---|---|
| FR-01 | Landing | Mahsulot tavsifi, tariflar (narxsiz "tez orada"), demo, ro'yxatdan o'tish CTA, uz/en | Must |
| FR-02 | Auth | Email + parol bilan ro'yxatdan o'tish, kirish, chiqish | Must |
| FR-03 | Auth | Access token (qisqa muddatli) + refresh token (httpOnly cookie), rotatsiya | Must |
| FR-04 | Auth | Parolni tiklash (email orqali) | Should |
| FR-05 | Auth | Hisobni o'chirish (shaxsiy ma'lumotlarni o'chirish huquqi) | Must |
| FR-06 | Explorer | GLB modelni yuklash, 360° aylantirish, zoom, pan | Must |
| FR-07 | Explorer | Mesh'ni bosish orqali tanlash (raycasting) va highlight | Must |
| FR-08 | Explorer | Tanlangan obyektni yashirish/ko'rsatish, shaffoflik | Must |
| FR-09 | Explorer | Isolation Mode | Must |
| FR-10 | Explorer | Standart ko'rinishlar (anterior, posterior, lateral, medial, superior, inferior) | Must |
| FR-11 | Explorer | Chap panel: tizim → mintaqa → suyak daraxti | Must |
| FR-12 | Explorer | Labels/markerlar | Should |
| FR-13 | Explorer | To'liq ekran, fon (dark/light) | Should |
| FR-14 | Model | Yuqori muchalar suyaklari (har tomonda 32 ta suyak) | Must |
| FR-15 | Model | Pastki muchalar suyaklari (har tomonda 31 ta suyak) | Must |
| FR-16 | Info panel | Nomi: uz, lat, en (ru — keyin), joylashuvi, tuzilishi, funksiyasi, bog'liq tuzilmalar, manbalar | Must |
| FR-17 | Qidiruv | Har qanday tildagi nom bo'yicha qidiruv (fuzzy), natijani bosganda kamera obyektga uchadi | Must |
| FR-18 | AI Tutor | Tanlangan obyekt kontekstida savol-javob, manbalar bilan | Must |
| FR-19 | AI Tutor | Ma'lumot yetarli bo'lmasa javobdan bosh tortish | Must |
| FR-20 | AI Tutor | Klinik tashxis/dori so'rovlarini rad etish va ta'limiy chegarani tushuntirish | Must |
| FR-21 | AI Tutor | Kunlik so'rov limiti (Free / Pro) | Must |
| FR-22 | Quiz | Bir javobli va ko'p javobli savollar | Must |
| FR-23 | Quiz | "3D modeldan suyakni toping" savol turi | Must |
| FR-24 | Quiz | Nomlarni moslashtirish (lat ↔ uz) | Should |
| FR-25 | Quiz | Vaqt cheklovi, tasodifiy savollar, avtomatik ball | Must |
| FR-26 | Quiz | Natija va xatolar tahlili (to'g'ri javob + tushuntirish) | Must |
| FR-27 | Progress | Urinishlar va o'rganilgan obyektlar DB'da saqlanadi | Must |
| FR-28 | Dashboard | O'rganilgan mavzular, test natijalari, o'zlashtirish %, sarflangan vaqt, zaif mavzular | Must |
| FR-29 | Dashboard | Saqlangan (bookmark) obyektlar | Should |
| FR-30 | Admin | Anatomik obyekt matnlari va tarjimalarini CRUD | Must |
| FR-31 | Admin | Kontent holati: draft/review/approved | Must |
| FR-32 | Admin | Savollar banki CRUD | Must |
| FR-33 | Admin | Foydalanuvchilar ro'yxati, rolni o'zgartirish, bloklash | Should |
| FR-34 | i18n | UI: uz, en; kontent tarjimalari DB'da | Must |
| FR-35 | Legal | Model litsenziyalari va mualliflar "Attributions" sahifasida | Must |

### 7.3. Nofunksional talablar

| ID | Talab | Maqsad (⚠️ boshlang'ich) |
|---|---|---|
| NFR-01 | Birinchi model yuklanishi | 4G/oddiy Wi-Fi'da < 5 s (siqilgan GLB ≤ 8–10 MB) |
| NFR-02 | 3D FPS | O'rta darajadagi noutbukda ≥ 45 FPS |
| NFR-03 | API javob vaqti (AI'dan tashqari) | p95 < 300 ms |
| NFR-04 | AI javobi | Streaming, birinchi token < 3 s |
| NFR-05 | Brauzerlar | Chrome, Edge, Firefox, Safari'ning oxirgi 2 versiyasi (WebGL2) |
| NFR-06 | Accessibility | WCAG 2.1 AA (3D'dan tashqari UI), klaviatura navigatsiyasi |
| NFR-07 | Xavfsizlik | OWASP Top 10 bo'yicha tekshiruv, Argon2id hash, RBAC, rate limiting |
| NFR-08 | Test qamrovi | Backend biznes logikasi ≥ 70%, asosiy e2e ssenariylar |

### 7.4. MVP'ga kirmaydi (ataylab)

Mushak va boshqa tizimlar, to'liq Teacher Dashboard, to'lov tizimi integratsiyasi, mobil ilovalar, VR/AR, rus va qoraqalpoq UI, LMS integratsiyasi, animatsiyali fiziologiya.

---

## 8. Texnologik arxitektura diagrammasi

### 8.1. MVP arxitekturasi (modulli monolit)

MVP uchun mikroservislar **kerak emas**. Bitta FastAPI ilovasi ichida aniq chegaralangan modullar (auth, anatomy, quiz, progress, ai, admin) — keyinchalik kerak bo'lsa ajratish oson.

```mermaid
flowchart LR
    subgraph Client["Brauzer (React + TS + Vite)"]
        UI["UI: Tailwind + shadcn/ui"]
        R3F["3D: React Three Fiber + Drei + Three.js"]
        ST["State: Zustand + TanStack Query"]
        I18N["i18next (uz, en)"]
    end

    subgraph Edge["Nginx (HTTPS, gzip/brotli, static)"]
    end

    subgraph API["FastAPI (modulli monolit)"]
        AUTH["auth"]
        ANAT["anatomy"]
        QUIZ["quiz / progress"]
        AI["ai_tutor (RAG)"]
        ADM["admin / content review"]
        AUD["audit"]
    end

    PG[("PostgreSQL 16 + pgvector")]
    RD[("Redis: cache, rate limit, jobs")]
    S3[("S3-compatible storage: GLB, KTX2, media")]
    LLM["LLM API (provider abstraction)"]
    EMB["Embedding model"]
    CDN["CDN (keyinchalik)"]

    UI --> Edge
    R3F -->|GLB/KTX2| CDN --> S3
    Edge --> API
    API --> PG
    API --> RD
    API -->|presigned URL| S3
    AI --> EMB
    AI --> PG
    AI -->|faqat backenddan| LLM
```

### 8.2. AI Tutor (RAG) oqimi

```mermaid
sequenceDiagram
    participant U as Talaba
    participant FE as Frontend
    participant API as FastAPI /ai
    participant G as Guardrails
    participant V as pgvector
    participant L as LLM API

    U->>FE: Savol + tanlangan structure_id
    FE->>API: POST /ai/conversations/{id}/messages (stream)
    API->>G: Kirish tekshiruvi (limit, mavzu, prompt injection belgilari)
    G-->>API: OK / rad etish
    API->>V: Semantic search (faqat approved chunk'lar) + structure_id filtri
    V-->>API: Top-k chunk + manba metadata
    API->>L: System prompt + kontekst (chunk'lar) + savol
    L-->>API: Javob (stream)
    API->>G: Chiqish tekshiruvi (manba bormi? klinik maslahat yo'qmi?)
    API-->>FE: Javob + iqtiboslar [1][2]
    API->>API: ai_messages ga saqlash (token, latency, manbalar)
```

**RAG prinsiplari:**
- Bilimlar bazasiga faqat litsenziyasi mos va `approved` holatidagi matnlar kiradi.
- Foydalanuvchi matni hech qachon tizim ko'rsatmasi sifatida qabul qilinmaydi (prompt injection'ga qarshi: kontekst va foydalanuvchi kiritmasi aniq ajratiladi).
- Relevantlik chegarasidan past natija bo'lsa — "Bu mavzu bo'yicha tekshirilgan ma'lumotim yo'q".
- LLM provayderi abstraksiya orqali ulanadi (provayder almashtirilishi mumkin); API kalitlari faqat backend `.env` da.
- Embedding modeli o'zbek tilidagi qidiruv sifatini sinab ko'rgandan keyin tanlanadi (🔍 ko'p tilli modellar bo'yicha kichik benchmark — Phase 7).

### 8.3. 3D kontent pipeline

```mermaid
flowchart LR
    A["Manba model (OBJ/STL/BLEND)\nlitsenziya tekshirilgan"] --> B["Blender: tozalash,\nnomlash (mesh_key), orientatsiya"]
    B --> C["Decimation + LOD (LOD0/LOD1)"]
    C --> D["glTF export (GLB)"]
    D --> E["gltf-transform:\nDraco/Meshopt + KTX2"]
    E --> F["Validator: mesh_key ↔ DB\nmapping tekshiruvi"]
    F --> G["S3 + models_3d,\nmodel_mesh_mappings"]
```

### 8.4. Texnologik qarorlar va asoslar

| Qaror | Asos |
|---|---|
| Modulli monolit (FastAPI) | Kichik jamoa, tez ishlab chiqish; aniq modul chegaralari keyinchalik ajratishga imkon beradi |
| PostgreSQL + pgvector | Bitta DB'da relyatsion ma'lumot va vektorlar — MVP'da alohida vektor DB keraksiz |
| Redis | Rate limiting, AI limitlari, cache; fon vazifalari uchun (masalan, ARQ/RQ — Phase 6 da tanlanadi) |
| R3F + Drei | React ekotizimi bilan deklarativ 3D; raycasting, OrbitControls, Bounds tayyor |
| GLB + Draco/Meshopt + KTX2 | Web uchun standart, kichik hajm |
| Zustand (3D holat) + TanStack Query (server holat) | Holatni aniq ajratish |
| shadcn/ui | Kod loyihaga ko'chiriladi — o'z design system'imizga moslashtirish oson |
| WebSocket | MVP'da shart emas; AI streaming uchun SSE yetarli |

---

## 9. Ma'lumotlar bazasi ER-diagrammasi

### 9.1. ER-diagramma (to'liq domen; MVP'da ishlatiladiganlari 9.3 da)

```mermaid
erDiagram
    institutions ||--o{ users : "has"
    roles ||--o{ user_roles : ""
    users ||--o{ user_roles : ""
    users ||--o| student_profiles : ""
    users ||--o| teacher_profiles : ""
    institutions ||--o{ groups : ""
    teacher_profiles ||--o{ groups : "owns"
    groups ||--o{ group_members : ""
    users ||--o{ group_members : ""

    anatomy_systems ||--o{ anatomy_structures : ""
    anatomy_structures ||--o{ anatomy_structures : "parent"
    anatomy_structures ||--o{ anatomy_translations : ""
    anatomy_structures ||--o{ anatomy_structure_references : ""
    anatomy_references ||--o{ anatomy_structure_references : ""
    anatomy_structures ||--o{ anatomy_relations : "from/to"
    models_3d ||--o{ model_mesh_mappings : ""
    anatomy_structures ||--o{ model_mesh_mappings : ""

    anatomy_systems ||--o{ lessons : ""
    lessons ||--o{ laboratory_tasks : ""
    lessons ||--o{ quizzes : ""
    quizzes ||--o{ quiz_questions : ""
    questions ||--o{ quiz_questions : ""
    questions ||--o{ answers : ""
    questions }o--o| anatomy_structures : "target"
    users ||--o{ quiz_attempts : ""
    quizzes ||--o{ quiz_attempts : ""
    quiz_attempts ||--o{ attempt_answers : ""
    users ||--o{ student_progress : ""
    anatomy_structures ||--o{ student_progress : ""
    groups ||--o{ assignments : ""
    assignments }o--o| quizzes : ""
    assignments }o--o| laboratory_tasks : ""

    users ||--o{ ai_conversations : ""
    ai_conversations ||--o{ ai_messages : ""
    knowledge_documents ||--o{ knowledge_chunks : ""
    anatomy_references ||--o{ knowledge_documents : "source"

    users ||--o{ subscriptions : ""
    institutions ||--o{ subscriptions : ""
    subscriptions ||--o{ payments : ""
    users ||--o{ audit_logs : "actor"
```

> Talabda keltirilgan 26 ta jadvalga quyidagi texnik jadvallar qo'shildi: `user_roles` (ko'p rol), `anatomy_relations` (tuzilmalar bog'liqligi), `anatomy_structure_references` (M:N), `quiz_questions` (M:N), `attempt_answers` (xatolar tahlili uchun), `knowledge_documents` / `knowledge_chunks` (RAG), `refresh_tokens` (sessiyalar).

### 9.2. Asosiy jadvallar (kalit maydonlar)

| Jadval | Asosiy ustunlar | Indekslar / cheklovlar |
|---|---|---|
| `users` | id (UUID), email (citext, unique), password_hash, full_name, locale, institution_id FK null, is_active, email_verified_at, created_at, deleted_at | unique(email), idx(institution_id) |
| `roles` | id, code (`student`/`teacher`/`admin`/`content_reviewer`) | unique(code) |
| `user_roles` | user_id FK, role_id FK | PK(user_id, role_id) |
| `refresh_tokens` | id, user_id FK, token_hash, family_id, expires_at, revoked_at, user_agent | idx(user_id), unique(token_hash) |
| `institutions` | id, name, country, type, created_at | |
| `student_profiles` | user_id PK/FK, course_year, faculty | |
| `teacher_profiles` | user_id PK/FK, department, title | |
| `groups` | id, institution_id FK, teacher_id FK, name, academic_year | idx(teacher_id) |
| `group_members` | group_id FK, user_id FK, joined_at | PK(group_id, user_id) |
| `anatomy_systems` | id, code (`skeletal`…), sort_order, is_published | unique(code) |
| `anatomy_structures` | id, system_id FK, parent_id FK null, code (masalan `bone.humerus`), side (`left`/`right`/`none`), latin_name, fma_id null, ta2_id null, status, is_demo | unique(code, side), idx(system_id), idx(parent_id) |
| `anatomy_translations` | id, structure_id FK, locale, name, synonyms text[], location, structure_text, function_text, status (`draft`/`in_review`/`approved`), reviewed_by FK, reviewed_at | unique(structure_id, locale), GIN trigram(name), GIN(synonyms) |
| `anatomy_relations` | from_id FK, to_id FK, relation_type (`articulates_with`, `attaches_to`…) | PK(from_id, to_id, relation_type) |
| `anatomy_references` | id, title, authors, publisher, year, edition, url, license, is_open_license | |
| `anatomy_structure_references` | structure_id FK, reference_id FK, pages | PK |
| `models_3d` | id, code, system_id FK, version, storage_key, lod_level, file_size, triangle_count, source_name, source_url, license (`CC-BY-SA-4.0`…), attribution_text, commercial_use_ok bool, review_status | unique(code, version, lod_level) |
| `model_mesh_mappings` | id, model_id FK, mesh_key (GLB node nomi), structure_id FK | unique(model_id, mesh_key), idx(structure_id) |
| `lessons` | id, system_id FK, slug, sort_order, status | unique(slug) |
| `laboratory_tasks` | id, lesson_id FK, type (`identify`/`assemble`/`match`), config JSONB, status | |
| `quizzes` | id, lesson_id FK null, title, time_limit_sec, randomize, question_count, created_by FK | |
| `questions` | id, type (`single`/`multi`/`find_in_3d`/`match`), structure_id FK null, difficulty, locale_content JSONB, explanation JSONB, status, is_demo | idx(structure_id), idx(type) |
| `answers` | id, question_id FK, content JSONB, is_correct, sort_order | idx(question_id) |
| `quiz_questions` | quiz_id FK, question_id FK, sort_order | PK |
| `quiz_attempts` | id, user_id FK, quiz_id FK, started_at, finished_at, score, max_score, duration_sec | idx(user_id, started_at desc) |
| `attempt_answers` | id, attempt_id FK, question_id FK, given JSONB, is_correct, time_ms | idx(attempt_id) |
| `student_progress` | user_id FK, structure_id FK, first_viewed_at, view_count, time_spent_sec, mastery_score, bookmarked | PK(user_id, structure_id) |
| `assignments` | id, group_id FK, quiz_id FK null, lab_task_id FK null, due_at, created_by FK | idx(group_id, due_at) |
| `ai_conversations` | id, user_id FK, structure_id FK null, title, created_at | idx(user_id, created_at desc) |
| `ai_messages` | id, conversation_id FK, role, content, citations JSONB, model, prompt_version, tokens_in, tokens_out, latency_ms, flagged | idx(conversation_id) |
| `knowledge_documents` | id, reference_id FK, locale, title, license, status | |
| `knowledge_chunks` | id, document_id FK, structure_id FK null, locale, content, embedding vector(N), token_count | HNSW(embedding vector_cosine_ops), idx(structure_id) |
| `subscriptions` | id, user_id FK null, institution_id FK null, plan (`free`/`student_pro`/`teacher_pro`/`enterprise`), status, seats, starts_at, ends_at | CHECK(user_id IS NOT NULL OR institution_id IS NOT NULL) |
| `payments` | id, subscription_id FK, provider, provider_ref, amount_minor, currency, status, created_at | unique(provider, provider_ref) |
| `audit_logs` | id (bigserial), actor_id FK null, action, entity_type, entity_id, diff JSONB, ip_hash, created_at | idx(entity_type, entity_id), idx(created_at) — BRIN |

### 9.3. MVP'da yaratiladigan jadvallar

`users, roles, user_roles, refresh_tokens, anatomy_systems, anatomy_structures, anatomy_translations, anatomy_relations, anatomy_references, anatomy_structure_references, models_3d, model_mesh_mappings, quizzes, questions, answers, quiz_questions, quiz_attempts, attempt_answers, student_progress, ai_conversations, ai_messages, knowledge_documents, knowledge_chunks, audit_logs`

Keyinroq: `institutions, student/teacher_profiles, groups, group_members, lessons, laboratory_tasks, assignments, subscriptions, payments`.

### 9.4. Migration strategiyasi

- **Alembic**, har bir o'zgarish = bitta migratsiya, `autogenerate` natijasi qo'lda ko'rib chiqiladi.
- Nomlash: `YYYYMMDD_HHMM_<qisqa_tavsif>.py`.
- Har bir migratsiyada `downgrade()` yoziladi; CI'da `upgrade head → downgrade base → upgrade head` tekshiruvi.
- Buzuvchi o'zgarishlar **expand → migrate → contract** usulida (avval yangi ustun, keyin ma'lumot ko'chirish, keyin eski ustunni o'chirish).
- Seed ma'lumotlar migratsiyadan **alohida**: `backend/seeds/` (`demo/` va `verified/` papkalari — demo ma'lumot ilmiy ma'lumotdan ajratiladi, `is_demo` bayrog'i bilan).
- `pgvector` kengaytmasi birinchi migratsiyada `CREATE EXTENSION IF NOT EXISTS vector`.

---

## 10. Dastlabki papkalar strukturasi

```
medatlas-3d/
├── README.md
├── PROJECT_STATUS.md
├── .env.example
├── .gitignore
├── .editorconfig
├── docker-compose.yml               # postgres+pgvector, redis, minio (dev)
├── .github/
│   └── workflows/
│       ├── backend-ci.yml
│       └── frontend-ci.yml
├── docs/
│   ├── 01_PRODUCT_DISCOVERY.md
│   ├── 02_PRD.md
│   ├── 03_SRS.md
│   ├── architecture/
│   ├── api/
│   ├── design/
│   ├── research/
│   └── licenses/
│       └── MODEL_LICENSE_REGISTER.md
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   ├── index.html
│   ├── public/
│   │   └── locales/{uz,en}/*.json
│   └── src/
│       ├── main.tsx
│       ├── app/                     # router, providers, layout
│       ├── pages/                   # landing, auth, dashboard, explorer, quiz, admin
│       ├── features/
│       │   ├── auth/
│       │   ├── explorer/            # 3D viewer, panels, toolbar
│       │   │   ├── components/
│       │   │   ├── scene/           # R3F: ModelLoader, Selection, Camera
│       │   │   └── store.ts         # Zustand
│       │   ├── anatomy/
│       │   ├── quiz/
│       │   ├── ai-tutor/
│       │   ├── dashboard/
│       │   └── admin/
│       ├── components/ui/           # shadcn/ui (moslashtirilgan)
│       ├── design-system/           # tokens, theme
│       ├── lib/                     # api client, i18n, utils
│       └── types/
│   └── tests/ (unit: Vitest, e2e: Playwright)
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/                    # config, security, db, logging
│   │   ├── modules/
│   │   │   ├── auth/               # router, schemas, service, models
│   │   │   ├── users/
│   │   │   ├── anatomy/
│   │   │   ├── models3d/
│   │   │   ├── quiz/
│   │   │   ├── progress/
│   │   │   ├── ai_tutor/            # rag, prompts, guardrails, providers
│   │   │   ├── admin/
│   │   │   └── audit/
│   │   └── shared/
│   ├── seeds/{demo,verified}/
│   └── tests/{unit,integration}/
├── assets-pipeline/
│   ├── README.md
│   ├── blender/                     # Blender python skriptlari
│   ├── scripts/                     # gltf-transform, validatsiya
│   ├── source/                      # (git'ga kirmaydi) manba fayllar
│   └── output/                      # (git'ga kirmaydi) tayyor GLB
└── infra/
    ├── nginx/
    └── docker/
```

---

## 11. 12 haftalik Development Roadmap

> ⚠️ Muddatlar **1 full-stack dasturchi + AI yordam + qisman 3D/kontent mutaxassisi** faraziga asoslangan. Agar jamoa kichikroq yoki kontent ekspertizasi kechiksa, roadmap 14–16 haftaga cho'zilishi mumkin. Har bir bosqich sizning tasdig'ingizdan keyin boshlanadi.

| Hafta | Phase | Asosiy natijalar | Qabul mezoni |
|---|---|---|---|
| 1 | 1 · Research | Raqobatchilar matritsasi, 10+ intervyu rejasi, model litsenziya reestri, persona'lar | Hujjatlar tasdiqlandi |
| 2 | 2 · System Design | PRD, SRS, API dizayn (OpenAPI qoralama), user flow'lar | API va DB sxemasi tasdiqlandi |
| 3 | 3 · UI/UX | Brend (logo, ranglar, tipografiya), design tokenlar, Explorer/Dashboard/Quiz wireframe'lari | Figma/HTML prototip tasdiqlandi |
| 4 | 4 · Init | Monorepo, Docker Compose (PG+pgvector, Redis, MinIO), CI, lint/format, FastAPI va Vite skeleti | `docker compose up` + health check + CI yashil |
| 5 | 5 · 3D Engine (1) | Yuqori muchalar modeli pipeline'dan o'tgan, GLB yuklash, kamera, tanlash, highlight | Har bir suyak tanlanadi va to'g'ri ID qaytaradi |
| 6 | 5 · 3D Engine (2) | Pastki muchalar, yashirish/shaffoflik/isolation, standart ko'rinishlar, labels, performance | NFR-01/02 o'lchandi |
| 7 | 6 · Backend (1) | Auth (JWT + refresh), RBAC, users, audit log | Auth integration testlari o'tadi |
| 8 | 6 · Backend (2) | Anatomy API, qidiruv (pg_trgm), admin kontent CRUD + review workflow, seed | Info panel va qidiruv real API bilan ishlaydi |
| 9 | 7 · AI | Bilimlar bazasi, chunking, embeddings, RAG, guardrails, streaming, limitlar | Eval to'plami (50+ savol) bo'yicha manba ko'rsatish va rad etish tekshirildi |
| 10 | 8 · Education | Quiz engine (single/multi/find-in-3D/match), natijalar, Student Dashboard | To'liq quiz ssenariysi e2e testdan o'tadi |
| 11 | 9 · Testing | E2E (Playwright), xavfsizlik tekshiruvi (OWASP), performance, anatomik ekspertiza | Kritik xatolar = 0, ekspert tasdig'i |
| 12 | 10 · Launch | Production deploy, HTTPS, monitoring, backup, pilot guruh (1 universitet, 20–50 talaba ⚠️) | Pilot boshlandi, feedback forma ishlayapti |

Phase 11 (Startup Development: pitch deck, moliyaviy model, GTM) pilot natijalari bilan parallel ravishda 10–14-haftalarda.

---

## 12. Texnik va biznes xavflari

| # | Xavf | Ehtimol | Ta'sir | Kamaytirish choralari |
|---|---|---|---|---|
| T1 | Tijorat uchun mos, sifatli ochiq 3D modellar topilmasligi | O'rta | Yuqori | Litsenziya reestri 1-haftada; zaxira: litsenziyalangan model sotib olish yoki 3D rassom bilan buyurtma (ekspert tekshiruvi bilan) |
| T2 | Litsenziya noaniqligi: BodyParts3D CC BY 4.0 ga o'tgan, lekin eski relizlar/fayllarda CC BY-SA 2.1 JP qayd etilgan; Z-Anatomy'da ShareAlike va NC qismlar bor | O'rta | O'rta | Biznes qiymatni modellarda emas, platforma, kontent, AI va ish jarayonlarida quramiz; huquqshunos maslahati |
| T3 | Brauzerda past performance (eski noutbuklar, sekin internet) | O'rta | Yuqori | Draco/Meshopt, KTX2, LOD, lazy loading, mintaqa bo'yicha model bo'laklari |
| T4 | AI hallucination / noto'g'ri anatomik ma'lumot | O'rta | Yuqori | RAG faqat approved manbalar, relevantlik chegarasi, iqtiboslar, eval pipeline, "xato haqida xabar berish" tugmasi |
| T5 | O'zbek tilida embedding/LLM sifati past | O'rta | O'rta | Ko'p tilli embedding modellarini benchmark qilish, lotin terminlari bo'yicha gibrid qidiruv (BM25 + vektor) |
| T6 | Prompt injection, AI xarajatlarining nazoratsiz o'sishi | O'rta | O'rta | Limitlar, kontekst izolyatsiyasi, Redis rate limit, token monitoring |
| T7 | Tibbiy terminlar tarjimasidagi xatolar | Yuqori | Yuqori | Review workflow, kafedra ekspertlari, har bir tarjimada `reviewed_by` |
| T8 | Bitta dasturchiga bog'liqlik (bus factor) | Yuqori | Yuqori | Hujjatlashtirish, PROJECT_STATUS.md, testlar, toza arxitektura |
| B1 | Talabalarning to'lov qobiliyati past | Yuqori | Yuqori | Freemium, B2B (universitet) asosiy daromad manbai sifatida, mintaqaviy narx |
| B2 | Universitetlarda sotuv sikli uzoq | Yuqori | Yuqori | Bepul pilot, kafedra bilan hamkorlik, grant va davlat dasturlari (🔍) |
| B3 | Xalqaro raqobatchilar mintaqaga lokalizatsiya bilan kirishi | O'rta | O'rta | Mahalliy o'quv dasturi, mahalliy tillar, universitetlar bilan erta hamkorlik |
| B4 | Regulyator talablari (ta'lim kontenti, shaxsiy ma'lumotlar — O'zbekiston "Shaxsga doir ma'lumotlar to'g'risida"gi qonuni, ma'lumotlarni lokalizatsiya qilish talablari 🔍) | O'rta | Yuqori | Huquqshunos bilan tekshirish, minimal ma'lumot yig'ish, hosting joyini to'g'ri tanlash |
| B5 | Foydalanuvchi platformani "tibbiy maslahat" sifatida qabul qilishi | Past | Yuqori | Disclaimer, AI rad etish qoidalari, foydalanish shartlari |
| B6 | Mualliflik huquqi buzilishi (darslik matnlarini ko'chirish) | O'rta | Yuqori | Faqat ochiq litsenziyali yoki o'zimiz yozgan va ekspert tasdiqlagan matnlar; darsliklardan faqat iqtibos/manba havolasi |

---

## 13. 3D modellarni olish va litsenziyalarni tekshirish strategiyasi

### 13.1. Manbalar (🔍 har biri 1-haftada rasmiy sahifadan qayta tasdiqlanadi)

| Manba | Ma'lum bo'lgan litsenziya | Tijorat | Izoh |
|---|---|---|---|
| **BodyParts3D** (DBCLS, Yaponiya) | **CC BY 4.0** (2025-02-27 dan; avval CC BY-SA 2.1 JP) — 2026-12-09 da tekshirildi | Ruxsat (atribusiya) | Erkak tanasi asosida, OBJ, FMA ID bilan bog'langan; ⚠️ README'da eski havola bor — reestrga qarang |
| **Z-Anatomy** | CC BY-SA 4.0; ba'zi qismlar CC BY-NC-SA | Ruxsat (ShareAlike), NC qismlar ❌ | MVP'da to'g'ridan-to'g'ri ishlatilmaydi |
| **Open Anatomy Project** (SPL / Harvard atlaslari) | 3D Slicer License, section B | ⏸ aniqlanmagan | Skelet MVP uchun kerak emas |
| Sketchfab va boshqa marketplace'lar | Har bir model alohida | 🔍 | Faqat tijoratga ruxsat beruvchi litsenziyalar; anatomik aniqlik ekspert tomonidan tekshiriladi |
| Buyurtma (3D rassom) | Mulkiy | Ha (shartnoma bo'yicha) | Eng qimmat, lekin to'liq huquq; ekspert tekshiruvi majburiy |

**MVP tavsiyasi (2026-12-09 da yangilandi):** yuqori va pastki muchalar suyaklari to'g'ridan-to'g'ri **BodyParts3D** (joriy litsenziyasi CC BY 4.0) asosida olinadi. Atribusiya va qilingan o'zgartirishlar "Attributions" sahifasida ko'rsatiladi. Ziddiyatli havola va eski relizlar masalasi DBCLS va huquqshunos orqali yopiladi. Batafsil: [`docs/licenses/MODEL_LICENSE_REGISTER.md`](licenses/MODEL_LICENSE_REGISTER.md).

### 13.2. Har bir model uchun tekshiruv ro'yxati (`MODEL_LICENSE_REGISTER.md`)

1. Manba URL va yuklab olingan sana, fayl xeshi (SHA-256).
2. Litsenziya nomi va versiyasi + litsenziya matni nusxasi.
3. Tijorat maqsadida foydalanish: Ha / Yo'q / Noaniq → **Noaniq = foydalanilmaydi**.
4. Atribusiya matni (aynan talab qilingan shaklda).
5. ShareAlike / NoDerivatives / NonCommercial shartlari.
6. Fayl formati, poligonlar soni, fayl hajmi (xom va optimallashtirilgan).
7. Anatomik aniqlik: ekspert (F.I.Sh., lavozim), sana, izohlar.
8. Brauzer performance o'lchovi (yuklanish vaqti, FPS).
9. Har bir mesh uchun `mesh_key` va `anatomy_structures.code` mosligi.

### 13.3. Qoidalar

- NonCommercial (NC) yoki NoDerivatives (ND) litsenziyali modellar **integratsiya qilinmaydi**.
- Litsenziyasi aniq bo'lmagan model **ishlatilmaydi**.
- AI generatsiya qilgan modellar ekspert tekshiruvisiz "ilmiy aniq" deb ko'rsatilmaydi; UI'da "illyustrativ" belgisi bilan.
- Har bir model versiyasi `models_3d` jadvalida litsenziya maydonlari bilan saqlanadi; `commercial_use_ok = false` bo'lsa, API uni qaytarmaydi.

---

## 14. Taxminiy xarajatlar va resurslar

> ⚠️ **Barcha raqamlar faraz.** Ular yo'nalish berish uchun; aniq qiymatlar provayderlar narxlari va mahalliy maosh bozori tekshirilgandan keyin `docs/finance/financial_model.xlsx` da yangilanadi.

### 14.1. Jamoa (MVP davri, 3 oy)

| Rol | Bandlik | Izoh |
|---|---|---|
| Full-stack dasturchi (siz + AI yordam) | To'liq | Asosiy ishlab chiqish |
| 3D artist / Blender mutaxassisi | Qisman (≈ 4–6 hafta) | Model tozalash, nomlash, optimizatsiya |
| Anatomiya eksperti (kafedra o'qituvchisi) | Qisman (haftasiga bir necha soat) | Kontent va tarjima tekshiruvi |
| UI/UX dizayner | Qisman (≈ 2–3 hafta) | Brend va design system |
| Huquqshunos | Konsultatsiya | Litsenziyalar, shaxsiy ma'lumotlar, ofertalar |

### 14.2. Infratuzilma (MVP / pilot, oylik ⚠️)

| Xarajat | Taxminiy diapazon | Izoh |
|---|---|---|
| VPS / cloud server (2–4 vCPU, 4–8 GB RAM) | ~$20–80 | Docker Compose bilan bitta server pilot uchun yetarli |
| Managed PostgreSQL (ixtiyoriy) | ~$0–50 | Avval o'sha serverda, backup bilan |
| Object storage + CDN | ~$5–30 | GLB fayllar hajmi kichik |
| LLM API | Foydalanishga bog'liq | Limitlar orqali nazorat; 🔍 tanlangan provayder narxi bo'yicha hisoblanadi |
| Domen + email xizmati | ~$2–15 | |
| Monitoring (Sentry free tier / self-hosted) | ~$0–30 | |

### 14.3. Moliyaviy model shabloni (narxlar keyin belgilanadi)

O'zgaruvchilar: `talabalar_soni`, `free→pro konversiya %`, `ARPU (Student Pro)`, `universitet litsenziyalari soni`, `o'rtacha seat narxi`, `AI xarajati / faol foydalanuvchi`, `infra xarajati`, `jamoa xarajati`, `churn %`, `CAC`.
Chiqish: oylik daromad, gross margin, burn rate, break-even nuqtasi — 3 ssenariy (pessimistik / bazaviy / optimistik).

---

## 15. Birinchi haftaning aniq amaliy vazifalari

| # | Vazifa | Kim | Natija (artefakt) | Tayyorlik mezoni |
|---|---|---|---|---|
| 1 | BodyParts3D va Z-Anatomy litsenziyalarini rasmiy saytdan tekshirish, matnlarni saqlash | Men + siz | `docs/licenses/MODEL_LICENSE_REGISTER.md` | Har bir manba uchun 9 banddan iborat ro'yxat to'ldirilgan |
| 2 | Yuqori/pastki muchalar suyaklarini yuklab olib Blender'da ko'rish: mesh soni, poligonlar, nomlar | Siz (Blender) + men (skript) | Hisobot: suyaklar ro'yxati, poligonlar, hajm | 63 ta suyak turi (32+31) mavjudligi tasdiqlangan |
| 3 | Anatomik obyektlar master ro'yxati (code, side, lotin, uz, en) — demo emas, ekspert tekshiradigan qoralama | Men qoralama, ekspert tekshiradi | `seeds/verified/limb_bones_draft.csv` | Ekspertga topshirildi |
| 4 | Raqobatchilar feature-matritsasi | Men | `docs/research/competitor_matrix.md` | 6+ raqobatchi, 40+ funksiya |
| 5 | Intervyu savolnomasi (talaba va o'qituvchi uchun) | Men | `docs/research/interview_guide.md` | 5 ta talaba + 2 o'qituvchi bilan suhbat rejalashtirilgan |
| 6 | Anatomiya kafedrasidan 1 ta ekspert topish (hamkorlik) | Siz | Kelishuv | Ekspert ishtirokka rozi |
| 7 | Huquqshunos bilan qisqa konsultatsiya: CC BY-SA, shaxsiy ma'lumotlar qonuni | Siz | Yozma xulosa | Asosiy savollarga javob olindi |
| 8 | Ishlab chiqish muhitini tekshirish: Node.js LTS, Python 3.12, Docker Desktop, Git, Blender | Siz | Versiyalar ro'yxati | Quyidagi buyruqlar xatosiz ishlaydi |
| 9 | Brend nomi bo'yicha tekshiruv: `medatlas` domeni va savdo belgisi mavjudligi (🔍 — shu nomdagi boshqa mahsulotlar bo'lishi mumkin) | Siz | Domen/nom qarori | Nom tasdiqlangan yoki alternativ tanlangan |
| 10 | GitHub repository yaratish (private) | Siz | Repo URL | Repo mavjud |

### 8-vazifa uchun buyruqlar (PowerShell)

```powershell
node --version
```
```powershell
npm --version
```
```powershell
python --version
```
```powershell
docker --version
```
```powershell
docker compose version
```
```powershell
git --version
```

Kutilayotgan minimal versiyalar: Node.js 20+ (LTS), Python 3.12+, Docker Desktop (WSL2 backend bilan), Git 2.40+, Blender 4.x.

---

## Phase 1 qabul mezonlari

- [ ] Executive Summary, muammo va qiymat taklifi tasdiqlandi.
- [ ] MVP qamrovi (bo'lim 7) tasdiqlandi yoki o'zgartirildi.
- [ ] Arxitektura (modulli monolit) va texnologik stack tasdiqlandi.
- [ ] ER-diagramma asosiy tuzilmasi tasdiqlandi.
- [ ] 1-hafta vazifalari bo'yicha mas'ullar aniqlandi.

**Keyingi bosqich:** Phase 2 — System Design (PRD, SRS, OpenAPI dizayn, user flow'lar, batafsil DB sxemasi).
