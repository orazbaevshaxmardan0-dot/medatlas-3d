# MedAtlas 3D — Software Requirements Specification (SRS)

_Versiya 0.1 · 2026-12-09 · MVP (v0.1) uchun_
_Bog'liq hujjatlar: [02_PRD.md](02_PRD.md) · [api/openapi.yaml](api/openapi.yaml) · [architecture/database_schema.sql](architecture/database_schema.sql) · [architecture/user_flows.md](architecture/user_flows.md)_

---

## 1. Kirish

### 1.1. Maqsad
Bu hujjat MVP'ning texnik talablarini belgilaydi: komponentlar, interfeyslar, ma'lumotlar, xavfsizlik va sifat mezonlari. Kod yozishda va testlarni rejalashtirishda shu hujjatga asoslaniladi.

### 1.2. Atamalar
| Atama | Ma'nosi |
|---|---|
| Structure | Anatomik tuzilma (masalan, `bone.humerus`). `side` bilan birga noyob: chap va o'ng yelka suyagi — ikki xil yozuv |
| Mesh key | GLB fayl ichidagi node nomi (masalan, `BP_humerus_L`) |
| Chunk | Bilimlar bazasining indekslangan matn bo'lagi |
| Approved | Ekspert tasdiqlagan kontent |
| RAG | Retrieval-Augmented Generation |

### 1.3. Konventsiyalar
`MUST` — majburiy, `SHOULD` — tavsiya etiladi, `MAY` — ixtiyoriy.

---

## 2. Tizim konteksti

```mermaid
flowchart LR
    S[Talaba / Mehmon] -->|HTTPS| W[Web SPA]
    R[Reviewer / Admin] -->|HTTPS| W
    W -->|REST /api/v1, SSE| A[FastAPI]
    W -->|GET GLB/KTX2| O[(Object storage / CDN)]
    A --> P[(PostgreSQL + pgvector)]
    A --> RD[(Redis)]
    A --> L[LLM API]
    A --> E[Embedding modeli]
    A --> M[Email provayder]
    A --> SE[Xatolar monitoringi]
```

Tashqi bog'liqliklar (LLM, embedding, email) adapter interfeyslari orqali ulanadi. Testlarda ular fake implementatsiya bilan almashtiriladi.

---

## 3. Komponentlar va ularning talablari

### 3.1. Frontend (SPA)

| ID | Talab |
|---|---|
| FE-01 | MUST: React 18+, TypeScript `strict: true`, Vite. `any` ishlatilmaydi (ESLint qoidasi). |
| FE-02 | MUST: Marshrutlar: `/`, `/demo`, `/login`, `/register`, `/forgot-password`, `/reset-password`, `/app` (dashboard), `/app/explorer/:modelCode`, `/app/quiz`, `/app/quiz/:attemptId`, `/app/quiz/:attemptId/result`, `/app/settings`, `/admin/*`, `/attributions`, `/privacy`, `/terms`. |
| FE-03 | MUST: Server holati — TanStack Query; UI va 3D holati — Zustand (`explorerStore`: selected, hidden, opacity, isolation, labels, cameraPreset). |
| FE-04 | MUST: Access token faqat xotirada (JS o'zgaruvchisida) saqlanadi, `localStorage`da emas. Refresh token — httpOnly cookie. 401 javobida bitta refresh urinishi va so'rovni qayta yuborish. |
| FE-05 | MUST: Barcha UI matnlari i18next kalitlari orqali (`public/locales/{uz,en}/{common,explorer,quiz,admin}.json`). CI'da kalitlar to'liqligini tekshiruvchi skript. |
| FE-06 | MUST: Admin marshrutlari kodda alohida (lazy-loaded) bo'lakka ajratiladi. |
| FE-07 | SHOULD: Route darajasida code splitting; Three.js faqat Explorer va Quiz sahifalarida yuklanadi. |
| FE-08 | MUST: Dizayn tokenlari (rang, spacing, radius, shadow) CSS o'zgaruvchilari va Tailwind theme orqali; komponentlarda hardcode ranglar ishlatilmaydi. |

### 3.2. 3D Engine

| ID | Talab |
|---|---|
| 3D-01 | MUST: GLB yuklash `useGLTF` (Drei) orqali; Draco/Meshopt dekoderlari va KTX2 transcoder statik fayl sifatida o'zimizning domenimizdan beriladi (tashqi CDN'dan emas). |
| 3D-02 | MUST: Model metadatasi (`GET /models/{code}`) quyidagilarni qaytaradi: `file_url`, `lod` variantlari, `mesh_map: {mesh_key → {structure_id, code, side}}`. Frontend mapping'da yo'q mesh'larni tanlab bo'lmaydigan qiladi va konsolga ogohlantirish yozadi (dev rejimida). |
| 3D-03 | MUST: Tanlash — raycasting (R3F pointer events), faqat ko'rinadigan va opacity > 0.1 bo'lgan mesh'lar. Eng yaqin kesishma tanlanadi. |
| 3D-04 | MUST: Highlight — mesh materiali klonlanadi va emissive rang beriladi (asl material o'zgartirilmaydi); hover uchun yengil outline. |
| 3D-05 | MUST: Kamera — `OrbitControls`; obyektga "uchish" `Bounds`/`CameraControls` bilan, 400–600 ms easing. Standart ko'rinishlar model bounding box'iga nisbatan hisoblanadi. |
| 3D-06 | MUST: Model koordinatalari: +Y yuqoriga, +Z anterior tomonga (pipeline'da normallashtiriladi). |
| 3D-07 | MUST: Isolation — boshqa mesh'lar `visible=false`; chiqishda avvalgi holat tiklanadi. |
| 3D-08 | MUST: Labels — `Html` (Drei) bilan, ekrandagi to'qnashuvlarni oddiy usulda kamaytirish; 30 tadan ortiq yorliq bir vaqtda ko'rsatilmaydi. |
| 3D-09 | SHOULD: `frameloop="demand"` — sahna faqat o'zgarganda qayta chiziladi (batareya va CPU tejaladi). |
| 3D-10 | MUST: WebGL2 mavjud bo'lmasa, tushunarli xabar va 2D muqobil (obyektlar ro'yxati + ma'lumot paneli) ko'rsatiladi. |
| 3D-11 | MUST: Klaviatura bilan tanlash: chap paneldagi daraxt orqali har bir obyektni klaviaturadan tanlash mumkin (3D canvas'ga muqobil). |
| 3D-12 | MUST: `find_in_3d` savolida tanlangan mesh'ning nomi ko'rsatilmaydi (javobni oshkor qilmaslik uchun) — labels va hover tooltip o'chiriladi. |

### 3.3. 3D assets pipeline

| ID | Talab |
|---|---|
| AP-01 | MUST: Kirish — BodyParts3D OBJ fayllari + `parts_list` jadvallari. Mapping fayli `assets-pipeline/mappings/<model>.csv`: `element_file_id, fma_id, structure_code, side, mesh_key`. |
| AP-02 | MUST: Blender skripti (headless, `blender -b -P`): import, nomlash (`mesh_key`), orientatsiya, origin, birlashtirish, glTF eksport. |
| AP-03 | MUST: `gltf-transform` bilan: `dedup`, `weld`, `simplify` (LOD1), `draco` yoki `meshopt`, teksturalar bo'lsa `ktx2`. |
| AP-04 | MUST: Validator: (a) GLB'dagi har bir mesh_key mapping'da bor; (b) mapping'dagi har bir structure DB seed'ida bor; (c) fayl hajmi ≤ chegara; (d) uchburchaklar soni hisoboti. Xato bo'lsa pipeline to'xtaydi (non-zero exit code). |
| AP-05 | MUST: Chiqish: `output/<model_code>/<version>/{lod0,lod1}.glb` + `manifest.json` (hash, hajm, uchburchaklar, litsenziya, atribusiya). |
| AP-06 | MUST: Manba fayllar va chiqishlar git'ga kiritilmaydi; manifest va mapping'lar kiritiladi. |

### 3.4. Backend (FastAPI)

**Modul tuzilishi** (har bir modulda: `router.py`, `schemas.py`, `service.py`, `repository.py`, `models.py`):
`auth`, `users`, `anatomy`, `models3d`, `search`, `quiz`, `progress`, `ai_tutor`, `admin`, `audit`, `feedback`.

| ID | Talab |
|---|---|
| BE-01 | MUST: Python 3.12, FastAPI, SQLAlchemy 2.x (async) + asyncpg, Pydantic v2, Alembic. |
| BE-02 | MUST: API prefiksi `/api/v1`. OpenAPI hujjati avtomatik generatsiya qilinadi va `docs/api/openapi.yaml` bilan CI'da solishtiriladi (contract drift tekshiruvi). |
| BE-03 | MUST: Xato formati — RFC 9457 (`application/problem+json`): `type`, `title`, `status`, `detail`, `instance`, qo'shimcha `code` (masalan, `AUTH_INVALID_CREDENTIALS`) va validatsiya xatolari uchun `errors[]`. |
| BE-04 | MUST: Ro'yxat endpointlari — cursor yoki `page/page_size` (maks. 100) pagination; `X-Total-Count` header yoki javobda `total`. |
| BE-05 | MUST: Tillarni tanlash: `?locale=uz` parametri, bo'lmasa `Accept-Language`, bo'lmasa foydalanuvchi sozlamasi, bo'lmasa `uz`. |
| BE-06 | MUST: Har bir so'rovga `X-Request-ID` (kelgan bo'lsa shuni ishlatadi, aks holda yaratadi); u loglarda va xato javoblarida bo'ladi. |
| BE-07 | MUST: Strukturalangan JSON loglar; parollar, tokenlar, AI xabarlarining to'liq matni loglarga yozilmaydi. |
| BE-08 | MUST: Konfiguratsiya faqat environment o'zgaruvchilari orqali (`pydantic-settings`); `.env.example` barcha kalitlarni qiymatsiz ko'rsatadi. |
| BE-09 | MUST: `GET /health` (liveness) va `GET /ready` (DB va Redis tekshiruvi). |

### 3.5. Autentifikatsiya va avtorizatsiya

| ID | Talab |
|---|---|
| AU-01 | MUST: Parollar Argon2id bilan hash qilinadi (`argon2-cffi`, OWASP tavsiya parametrlari). |
| AU-02 | MUST: Access token — JWT (HS256 yoki EdDSA), muddati 15 daqiqa, claim'lar: `sub`, `roles`, `iat`, `exp`, `jti`. |
| AU-03 | MUST: Refresh token — tasodifiy 256-bit qiymat, DB'da faqat SHA-256 hash; muddati 30 kun; cookie `HttpOnly; Secure; SameSite=Strict; Path=/api/v1/auth`. |
| AU-04 | MUST: Refresh rotatsiyasi: har bir refresh'da yangi token beriladi; eski token qayta ishlatilsa, shu `family_id` ning barcha tokenlari bekor qilinadi (token o'g'irlanganini aniqlash). |
| AU-05 | MUST: CSRF — refresh/logout endpointlari `SameSite=Strict` cookie + `Origin` header tekshiruvi; boshqa endpointlar `Authorization: Bearer` header orqali ishlaydi (cookie'siz), shuning uchun CSRF'ga moyil emas. |
| AU-06 | MUST: RBAC — `require_roles(...)` dependency; ruxsatlar matritsasi 6-bo'limda. Obyekt darajasidagi tekshiruv (masalan, faqat o'z quiz urinishini ko'rish) service qatlamida. |
| AU-07 | MUST: Email tasdiqlash va parol tiklash tokenlari bir martalik, hash'langan, muddatli (24 soat / 30 daqiqa). |
| AU-08 | SHOULD: Tasdiqlanmagan email bilan ham kirish mumkin, lekin AI tutor faqat email tasdiqlangandan keyin ishlaydi (spam va xarajatdan himoya). |

### 3.6. Qidiruv

| ID | Talab |
|---|---|
| SR-01 | MUST: PostgreSQL `pg_trgm` + `unaccent`. Qidiruv maydonlari: `latin_name`, `anatomy_translations.name`, `synonyms` (barcha tillar). |
| SR-02 | MUST: Tartib: aniq prefiks mosligi > trigram o'xshashligi (`similarity ≥ 0.3`) > sinonimlar. Natijada `matched_field` va `matched_locale` qaytariladi. |
| SR-03 | MUST: O'zbek tilidagi apostrof variantlari (`'`, `ʻ`, `ʼ`, `‘`, `’`) qidiruvdan oldin bitta shaklga normallashtiriladi. |
| SR-04 | SHOULD: Natijalar Redis'da 10 daqiqa keshlanadi; kontent o'zgarganda kesh tozalanadi. |

### 3.7. Quiz engine

| ID | Talab |
|---|---|
| QZ-01 | MUST: `POST /quiz/attempts` — urinish yaratiladi, savollar server tomonida tasodifiy tanlanadi va `attempt_questions` jadvalida tartibi bilan saqlanadi (sahifa yangilanganda bir xil savollar). |
| QZ-02 | MUST: Mijozga yuboriladigan savollarda `is_correct` va to'g'ri mesh ko'rsatilmaydi. |
| QZ-03 | MUST: Javoblar `PUT /quiz/attempts/{id}/answers/{question_id}` orqali saqlanadi (idempotent). |
| QZ-04 | MUST: Topshirish — `POST /quiz/attempts/{id}/submit`; ball serverda hisoblanadi; `deadline_at` dan keyin kelgan javoblar qabul qilinmaydi (+5 soniya tarmoq kechikishi uchun). |
| QZ-05 | MUST: Ball hisoblash: `single` — 1/0; `multi` — `max(0, (to'g'ri_tanlangan − noto'g'ri_tanlangan) / jami_to'g'ri)`; `find_in_3d` — tanlangan `structure_id` (va `side`, agar savol tomonga bog'liq bo'lsa) mos kelsa 1; `match` — to'g'ri juftlar ulushi. |
| QZ-06 | MUST: Topshirilgandan keyin `student_progress` yangilanadi (bitta tranzaksiyada). |
| QZ-07 | MUST: Faqat `approved` holatidagi savollar testga tushadi; `is_demo` savollar natijada belgilanadi. |

### 3.8. AI Tutor (RAG)

**Pipeline:**

1. **Kirish tekshiruvi:** autentifikatsiya, email tasdiqlangan, kunlik limit (Redis counter, kalit `ai:quota:{user_id}:{YYYY-MM-DD}`), xabar uzunligi ≤ 2000 belgi.
2. **Mavzu klassifikatsiyasi (qoidalar + LLM):** `anatomy_question | translation | quiz_request | clinical_request | off_topic`. `clinical_request` va `off_topic` uchun tayyor shablon javob qaytariladi (LLM'ga generatsiya uchun yuborilmaydi).
3. **Retrieval:** gibrid qidiruv — vektor (pgvector, cosine, top 20) + leksik (`pg_trgm`/full-text, top 20) → Reciprocal Rank Fusion → top 6. Filtr: `status = approved`; agar `structure_id` berilgan bo'lsa, shu obyekt va bog'liq obyektlar chunk'lariga ustuvorlik.
4. **Yetarlilik chegarasi:** eng yaxshi natija o'xshashligi chegaradan past bo'lsa → "ma'lumot yo'q" javobi (LLM chaqirilmaydi). Chegara eval to'plami asosida sozlanadi.
5. **Generatsiya:** tizim prompti (versiyalangan fayl, `prompts/tutor_v1.md`) + `<context>` bloki ichida chunk'lar (`[1]..[n]` raqamlari bilan) + suhbatning oxirgi 6 ta xabari + savol. Ko'rsatmalar: faqat kontekstga tayanish, har bir faktdan keyin iqtibos, klinik maslahat bermaslik, javob tili = foydalanuvchi tili.
6. **Chiqish tekshiruvi:** iqtibos raqamlari mavjud chunk'larga mos kelishi; iqtibossiz javobga ogohlantirish belgisi qo'yiladi (`grounded=false`) va u eval uchun belgilanadi.
7. **Saqlash:** `ai_messages` — matn, iqtiboslar (`chunk_id`, `reference_id`), `prompt_version`, `model`, tokenlar, kechikish.

| ID | Talab |
|---|---|
| AI-01 | MUST: LLM va embedding provayderlari `LLMProvider` / `EmbeddingProvider` interfeyslari orqali; provayder `.env` orqali tanlanadi. |
| AI-02 | MUST: API kalitlari faqat backendda. |
| AI-03 | MUST: Streaming — SSE (`text/event-stream`), hodisalar: `meta` (conversation_id, message_id), `delta` (matn bo'lagi), `citations`, `done`, `error`. |
| AI-04 | MUST: Prompt injection'ga qarshi: kontekst va foydalanuvchi matni alohida bloklarda; chunk'lar ichidagi ko'rsatmalar bajarilmasligi tizim promptida belgilangan; AI hech qanday tool yoki DB yozish huquqiga ega emas. |
| AI-05 | MUST: Eval to'plami `backend/tests/ai_eval/dataset.jsonl` (kamida 50 savol: oddiy, iqtibos talab qiluvchi, bazada yo'q, klinik, injection urinishlari). Metrikalar: grounding rate, refusal to'g'riligi, iqtibos aniqligi. Prompt yoki model o'zgarganda qayta ishga tushiriladi. |
| AI-06 | MUST: Timeout 60 s; provayder xatosida foydalanuvchiga tushunarli xabar va limit sarflanmaydi. |
| AI-07 | SHOULD: Bir xil (structure, savol, til) uchun javoblarni keshlash — MVP'dan keyin. |

**Chunking:** har bir `anatomy_translation` (approved) bo'limlarga bo'linadi (location, structure, function); har biri alohida chunk, sarlavhasida obyekt nomlari (uz/lat/en) bilan. Uzun manbalar ~400–600 token bo'laklarga, 15% overlap bilan.

### 3.9. Kontent tekshiruvi (workflow)

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> in_review: submit
    in_review --> approved: approve (reviewer, muallif emas)
    in_review --> changes_requested: request changes
    changes_requested --> draft: edit
    approved --> draft: edit (yangi versiya)
    approved --> archived: archive
```

- Har bir o'tish `audit_logs`ga yoziladi (`actor_id`, `from`, `to`, `comment`).
- `content_versions` jadvali tasdiqlangan matnlarning oldingi versiyalarini saqlaydi.
- Kontent `approved` bo'lganda bilimlar bazasini yangilash vazifasi navbatga qo'yiladi.

---

## 4. Ma'lumotlar talablari

- To'liq sxema: [architecture/database_schema.sql](architecture/database_schema.sql).
- Barcha PK — UUID (v7 tavsiya etiladi, vaqt bo'yicha tartiblanadi); `audit_logs` — `bigserial`.
- Barcha vaqt qiymatlari `timestamptz`, UTC.
- Soft delete faqat `users` uchun (`deleted_at`); kontent `archived` holati orqali.
- `is_demo` bayrog'i: `anatomy_structures`, `anatomy_translations`, `questions`. Production'da demo ma'lumotlar alohida seed buyrug'i bilan yuklanadi va UI'da belgilanadi.

### 4.1. Saqlash muddati (retention)
| Ma'lumot | Muddat |
|---|---|
| AI xabarlari | 12 oy, keyin anonimlashtiriladi (⚠️ huquqshunos bilan tasdiqlanadi) |
| Audit log | 24 oy |
| Refresh tokenlar | Muddati tugagach 7 kundan keyin o'chiriladi |
| O'chirilgan hisoblar | 30 kun ichida to'liq o'chiriladi |

### 4.2. Backup
Kunlik `pg_dump` (shifrlangan) + haftalik tiklash sinovi; RPO 24 soat, RTO 4 soat (⚠️ pilot uchun).

---

## 5. Nofunksional talablar

| ID | Kategoriya | Talab | O'lchash usuli |
|---|---|---|---|
| NFR-01 | Performance | LOD0 GLB ≤ 10 MB, LOD1 ≤ 3 MB; Explorer birinchi interaktiv holati p75 < 5 s (Fast 4G profili) | Lighthouse / WebPageTest |
| NFR-02 | Performance | ≥ 45 FPS (integratsiyalashgan GPU'li o'rta darajadagi noutbuk) | `r3f-perf` |
| NFR-03 | Performance | API p95 < 300 ms (AI'dan tashqari), 50 ta bir vaqtdagi foydalanuvchida | k6 yuk testi |
| NFR-04 | AI | Birinchi token < 3 s (p75) | Server metrikalari |
| NFR-05 | Mavjudlik | Pilot davomida 99% (oylik) | Uptime monitoring |
| NFR-06 | Moslik | Chrome, Edge, Firefox, Safari — oxirgi 2 versiya; 1280px+ desktop asosiy, 768px+ planshet, mobil — cheklangan rejim | Playwright matritsasi |
| NFR-07 | Accessibility | WCAG 2.1 AA (canvas'dan tashqari); klaviatura navigatsiyasi; `prefers-reduced-motion` | axe-core CI'da |
| NFR-08 | Xavfsizlik | OWASP ASVS L1; xavfsizlik headerlari (CSP, HSTS, X-Content-Type-Options, Referrer-Policy) | ZAP baseline scan |
| NFR-09 | Sifat | Backend service qatlami ≥ 70% coverage; frontend store va utils ≥ 60% | pytest-cov, Vitest |
| NFR-10 | i18n | Barcha UI matnlari uz va en tillarida 100% | CI skripti |

---

## 6. Ruxsatlar matritsasi (MVP)

| Resurs / harakat | guest | student | content_reviewer | admin |
|---|---|---|---|---|
| Anatomiya ma'lumotlarini o'qish (approved) | demo model | ✅ | ✅ | ✅ |
| Draft kontentni o'qish | ❌ | ❌ | ✅ | ✅ |
| Kontent yaratish/tahrirlash | ❌ | ❌ | ✅ | ✅ |
| Kontentni tasdiqlash | ❌ | ❌ | ✅ (o'zinikini emas) | ✅ (o'zinikini emas) |
| AI tutor | ❌ | ✅ (limit) | ✅ | ✅ |
| Test topshirish | ❌ | ✅ | ✅ | ✅ |
| O'z progressini ko'rish | ❌ | ✅ | ✅ | ✅ |
| Foydalanuvchilarni boshqarish | ❌ | ❌ | ❌ | ✅ |
| Audit log | ❌ | ❌ | ❌ | ✅ |
| Bilimlar bazasini qayta indekslash | ❌ | ❌ | ❌ | ✅ |

---

## 7. Xavfsizlik talablari (qo'shimcha)

| ID | Talab |
|---|---|
| SEC-01 | Rate limiting (Redis, sliding window): auth endpointlari — 10/min/IP; umumiy API — 120/min/foydalanuvchi; AI — kunlik limit + 10/min. |
| SEC-02 | Kirish ma'lumotlari Pydantic orqali qat'iy validatsiya qilinadi (`extra="forbid"`); SQL faqat SQLAlchemy parametrli so'rovlari orqali. |
| SEC-03 | Admin kiritadigan matnlar Markdown sifatida saqlanadi va frontendda xavfsiz renderer (raw HTML o'chirilgan) bilan ko'rsatiladi. `dangerouslySetInnerHTML` ishlatilmaydi. |
| SEC-04 | CORS — faqat frontend domeni ro'yxati. |
| SEC-05 | CSP: `default-src 'self'`; skriptlar faqat o'z domenimizdan; `worker-src 'self' blob:` (Draco/KTX2 worker'lari uchun). |
| SEC-06 | Object storage: modellar ochiq o'qish uchun (ular ochiq litsenziyali); yozish faqat backend/pipeline kaliti orqali. |
| SEC-07 | Dependency audit CI'da: `pip-audit`, `npm audit` (yuqori darajadagi zaifliklarda CI yiqiladi). |
| SEC-08 | Maxfiy kalitlar git'ga kirmasligi — `gitleaks` pre-commit va CI. |
| SEC-09 | Yig'iladigan shaxsiy ma'lumotlar: ism, email, (ixtiyoriy) kurs va fakultet. Bemor ma'lumotlari yig'ilmaydi; AI paneli ham bunday ma'lumot kiritmaslik haqida ogohlantiradi. |

---

## 8. Test strategiyasi

| Daraja | Vosita | Qamrov |
|---|---|---|
| Unit (backend) | pytest | Service qatlami: ball hisoblash, mastery, token rotatsiyasi, workflow o'tishlari, RAG prompt yig'ish |
| Integration (backend) | pytest + httpx + Testcontainers (PostgreSQL + pgvector, Redis) | Har bir endpoint: muvaffaqiyatli holat, validatsiya, 401/403, rate limit |
| Unit (frontend) | Vitest + Testing Library | Store'lar, hook'lar, komponentlar |
| E2E | Playwright | Ro'yxatdan o'tish → Explorer → suyak tanlash → AI savol (fake LLM) → test → dashboard |
| AI eval | Maxsus skript | 3.8 bo'limdagi eval to'plami |
| Performance | k6, Lighthouse CI | NFR-01, NFR-03 |
| Security | OWASP ZAP baseline, pip-audit, npm audit, gitleaks | NFR-08 |
| Kontent | Ekspert checklist | Har bir approved obyekt |

## 9. Kuzatuvlar (traceability)
Har bir PRD user story (US-xxx) kamida bitta SRS talabiga va kamida bitta testga bog'lanadi. Jadval Phase 9 da `docs/testing/traceability.md` da yuritiladi.
