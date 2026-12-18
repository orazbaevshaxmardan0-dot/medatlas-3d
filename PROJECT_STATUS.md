# MedAtlas 3D — PROJECT_STATUS

_Oxirgi yangilanish: 2026-12-14_

## Joriy bosqich

**Phase 11 — Startup Development** · biznes-reja, GTM, universitet hamkorlik paketi, moliyaviy model (Excel, 3 ssenariy) va investor taqdimoti tayyorlandi. Barcha prognozlar faraz va alohida belgilangan. **Tasdiqlandi (2026-12-14)**. Barcha 11 bosqich yakunlandi; keyingi ish — pilot, eval va foydalanuvchida qolgan vazifalar.

## Bosqichlar

| Phase | Nomi                         | Holat                                                                                                                                           |
| ----- | ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| 1     | Research & Product Discovery | 🟡 Hujjat tasdiqlandi; intervyu/ekspert/huquqshunos vazifalari davom etmoqda                                                                    |
| 2     | System Design                | ✅ Tasdiqlandi (2026-12-09). PRD ochiq savollari bo'yicha takliflar qabul qilindi: `teacher` roli MVP'da faqat DB'da, demo model — yuqori mucha |
| 3     | UI/UX Design                 | ✅ Tasdiqlandi (2026-12-10)                                                                                                                     |
| 4     | Project Initialization       | ✅ Tasdiqlandi (2026-12-10)                                                                                                                     |
| 5     | 3D Engine                    | ✅ Tasdiqlandi (2026-12-10). BodyParts3D modeli lokal qurilgan, git'ga kiritilmagan (ADR-027)                                                   |
| 6     | Backend Development          | ✅ Tasdiqlandi (2026-12-10)                                                                                                                     |
| 7     | AI Integration               | ✅ Tasdiqlandi (2026-12-12). Haqiqiy API kalitlari bilan eval hali o'tkazilmagan (kalitlar foydalanuvchida)                                     |
| 8     | Educational Modules          | ✅ Tasdiqlandi (2026-12-14)                                                                                                                     |
| 9     | Testing                      | ✅ Tasdiqlandi (2026-12-14): backend 131/131, frontend 68/68, E2E 17 passed, 1 skipped                                                          |
| 10    | Deployment & Launch          | ✅ Tasdiqlandi (2026-12-14). Server/domen/SMTP/AI kalitlari foydalanuvchida                                                                     |
| 11    | Startup Development          | ✅ Tasdiqlandi (2026-12-14)                                                                                                                     |

## Arxitektura qarorlari (tasdiqlangan: 2026-12-09)

| #       | Qaror                                                                                              | Asos                                                                                                            |
| ------- | -------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| ADR-001 | Modulli monolit (FastAPI)                                                                          | MVP uchun kichik jamoa, tez ishlab chiqish                                                                      |
| ADR-002 | PostgreSQL + pgvector (alohida vektor DB yo'q)                                                     | Bitta DB, soddaroq infra                                                                                        |
| ADR-003 | Frontend: React + TS + Vite + R3F + Zustand + TanStack Query                                       | Talab qilingan stack, 3D uchun deklarativ yondashuv                                                             |
| ADR-004 | AI streaming uchun SSE (WebSocket MVP'da yo'q)                                                     | Soddalik                                                                                                        |
| ADR-005 | MVP modellari: **BodyParts3D (CC BY 4.0)** to'g'ridan-to'g'ri; Z-Anatomy MVP'da ishlatilmaydi      | 2026-12-09 tekshiruvi: BodyParts3D CC BY 4.0 ga o'tgan (ShareAlike yo'q); Z-Anatomy CC BY-SA + ayrim NC qismlar |
| ADR-006 | LLM provayderi abstraksiya orqali; kalitlar faqat backend `.env` da                                | Xavfsizlik, provayderni almashtirish imkoni                                                                     |
| ADR-007 | Demo seed (`seeds/demo`) va tekshirilgan kontent (`seeds/verified`) ajratiladi, `is_demo` bayrog'i | Ilmiy ma'lumotni demo'dan ajratish                                                                              |

## Bajarilgan ishlar

- [x] `docs/01_PRODUCT_DISCOVERY.md` — 15 bo'limli discovery (tasdiqlandi).
- [x] `docs/licenses/MODEL_LICENSE_REGISTER.md` — BodyParts3D, Z-Anatomy, Open Anatomy rasmiy sahifalardan tekshirildi.
- [x] `backend/seeds/verified/limb_bones_draft.csv` — 63 ta suyak turi (32 yuqori + 31 pastki muchalar), lotin/en/uz. **Holat: draft**, ekspert tekshiruvi kerak; `fma_id` bo'sh.
- [x] `docs/research/competitor_matrix.md` — 7 raqobatchi × 33 funksiya (tekshirilmagan qoralama, narxlarsiz).
- [x] `docs/research/interview_guide.md` — talaba, o'qituvchi, rahbariyat uchun savolnoma.

### Phase 2 (2026-12-09)

- [x] `docs/02_PRD.md` — 8 epic, ~45 user story, qabul mezonlari, metrikalar, reliz rejasi.
- [x] `docs/03_SRS.md` — FE/3D/pipeline/BE/auth/qidiruv/quiz/RAG talablari, NFR, ruxsatlar matritsasi, xavfsizlik, test strategiyasi.
- [x] `docs/architecture/user_flows.md` — sayt xaritasi va 7 ta asosiy oqim (Mermaid).
- [x] `docs/api/openapi.yaml` — OpenAPI 3.1, 52 ta path. Tekshiruv: 57 ta `$ref` havolasining hammasi mavjud komponentga olib boradi (dependency'siz Node skripti). To'liq OpenAPI validator bilan **hali tekshirilmagan**.
- [x] `docs/architecture/database_schema.sql` — 30 ta jadval (MVP), indekslar, cheklovlar. FK nishonlari tekshirildi. 2026-12-10: PGlite (PostgreSQL 19 WASM) + pgvector'da xatosiz ishga tushdi; pg16'da (Docker/CI) hali tekshirilmagan.

### Phase 2 qarorlari

| #       | Qaror                                                                                                                                                                |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-008 | Xatolar formati RFC 9457 (`application/problem+json`)                                                                                                                |
| ADR-009 | Access token xotirada, refresh token httpOnly cookie + rotatsiya va reuse detection                                                                                  |
| ADR-010 | Quiz: savollar urinish boshida serverda tanlanib `attempt_questions`da saqlanadi (Discovery'dagi `attempt_answers` shu jadvalga birlashtirildi); ball faqat serverda |
| ADR-011 | Kontent workflow: draft → in_review → approved; tasdiqlovchi muallif bo'lishi mumkin emas (DB CHECK)                                                                 |
| ADR-012 | RAG: gibrid qidiruv (pgvector + full-text, RRF); yetarli kontekst bo'lmasa LLM chaqirilmaydi                                                                         |
| ADR-013 | Ro'yxatdan o'tishda band email uchun 409 (UX uchun), enumeration — rate limit bilan cheklanadi                                                                       |

### Phase 3 (2026-12-09)

- [x] Dizayn canvas'i (shaxsiy artifact): https://claude.ai/artifact/FvZ6jiDDWVdWX6FgksrCBf — Brend/Design System, Explorer, Dashboard, Test (3D'da toping), Landing.
- [x] `docs/design/DESIGN_SYSTEM.md` — brend, prinsiplar, ranglar, tipografiya, layout, komponentlar, cheklovlar.
- [x] `docs/design/design-tokens.json` — Phase 4'da Tailwind/CSS o'zgaruvchilariga aylantiriladi (JSON sintaksisi tekshirildi).
- [x] `docs/design/prototypes/` — canvas fayllarining nusxasi.
- Tekshiruv: o'lchamlar kod bo'yicha hisoblab tekshirildi va 4 ta artboard tuzatildi. Brauzerda skrinshot bilan tekshirilmagan.

### Phase 3 qarorlari

| #       | Qaror                                                                                                                       |
| ------- | --------------------------------------------------------------------------------------------------------------------------- |
| ADR-014 | Dark rejim asosiy (3D uchun), light rejim ekvivalent tokenlar bilan                                                         |
| ADR-015 | Shriftlar: Plus Jakarta Sans / Inter / Source Serif 4 Italic (lotin terminlari) / JetBrains Mono; production'da self-hosted |
| ADR-016 | O'zbek matnida ʻ (U+02BB) va ʼ (U+02BC); qidiruvda barcha apostrof variantlari normallashtiriladi (SRS SR-03)               |
| ADR-017 | Test vaqtida 3D yorliqlar va hover nomlari o'chiriladi (SRS 3D-12)                                                          |

### Phase 4 (2026-12-10)

- [x] Repo asosi: `git init` (main), `.gitignore`, `.editorconfig`, `.gitattributes`, `.env.example` (maxfiy qiymatlarsiz), `README.md`.
- [x] `docker-compose.yml`: pgvector/pgvector:pg16, redis:7-alpine; portlar faqat 127.0.0.1; healthcheck'lar. MinIO olib tashlandi: `minio/minio` image'i Docker Hub'da endi ochiq emas (pull access denied); S3 muqobili Phase 5'da tanlanadi.
- [x] Backend: FastAPI ilova fabrikasi, pydantic-settings (production'da JWT_SECRET ≥32, debug taqiqlangan), JSON log, `X-Request-ID`, xavfsizlik header'lari, RFC 9457 xato handler'lari, async SQLAlchemy, `/api/v1/health`, `/api/v1/ready` (DB+Redis, 2s timeout, 503), Alembic + 0001 migratsiya (citext, pg_trgm, unaccent, vector).
- [x] Frontend: Vite 8 + React 19 + TS 6 + Tailwind 4 (dizayn tokenlari CSS o'zgaruvchilari sifatida, dark/light), shadcn uslubidagi Button (cva), React Router 7, TanStack Query 5, Zustand (theme), i18next (uz/en), self-hosted shriftlar (@fontsource), Landing (vaqtinchalik), `/status`, 404.
- [x] CI: `.github/workflows/backend-ci.yml` (ruff, mypy, pytest, alembic up/down/up, sxemani haqiqiy pgvector:pg16'da tekshirish), `frontend-ci.yml` (lint, prettier, tsc, vitest, build). **GitHub'da hali ishga tushirilmagan.**

#### Phase 4 — haqiqatda bajarilgan tekshiruvlar

| Tekshiruv                                                    | Natija                                                                                                                                                                   |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Backend `pytest`                                             | ✅ 16/16 (health, ready 200/503, request-id, problem+json 404/409/422/500, config)                                                                                       |
| `ruff check`, `ruff format --check`, `mypy --strict`         | ✅                                                                                                                                                                       |
| `alembic upgrade head --sql` (offline)                       | ✅ to'g'ri SQL hosil qildi                                                                                                                                               |
| uvicorn + curl                                               | ✅ health 200, ready 503 (DB/Redis yo'q — kutilgan), 404 problem+json, CORS                                                                                              |
| Frontend `vitest`                                            | ✅ 15/15 (api client, locale kalitlari mosligi, ʻ tekshiruvi, sahifalar, til almashtirish)                                                                               |
| ESLint, Prettier, `tsc`, `vite build`                        | ✅                                                                                                                                                                       |
| Brauzer: `/status` sahifasi haqiqiy backend bilan            | ✅ API "Ishlayapti", DB/Redis "Ishlamayapti"                                                                                                                             |
| `database_schema.sql`                                        | ✅ PGlite 0.6.3'da (PostgreSQL 19, WASM) + citext/pg_trgm/unaccent/pgvector: 30 jadval, 74 indeks, 7 enum, rollar seed, HNSW, CHECK'lar. **pg16'da emas** — Docker kerak |
| `docker compose up` (db, redis)                              | ✅ ikkalasi `healthy` (WSL 2 o'rnatilgandan keyin)                                                                                                                       |
| Alembic upgrade → downgrade → upgrade haqiqiy DB'da          | ✅ `0001 (head)`                                                                                                                                                         |
| `database_schema.sql` haqiqiy PostgreSQL 16.16 + pgvector'da | ✅ 30 jadval, 74 indeks                                                                                                                                                  |
| Brauzer `/status`: API, DB, Redis                            | ✅ uchalasi ham "Operational"                                                                                                                                            |
| GitHub Actions                                               | ❌ hali GitHub'da ishga tushirilmagan                                                                                                                                    |

### Phase 4 qarorlari

| #       | Qaror                                                                                                                                    |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-018 | Python paketlari `uv` bilan (`uv.lock`), Node paketlari `npm` (`package-lock.json`)                                                      |
| ADR-019 | Readiness tekshiruvlari ilova fabrikasiga in'ektsiya qilinadi — unit testlar DB'siz ishlaydi; integratsiya CI'da haqiqiy servislar bilan |
| ADR-020 | Frontend `.env`ni repo ildizidan o'qiydi (`envDir: '..'`); brauzerga faqat `VITE_*` o'tadi                                               |
| ADR-021 | `dangerouslySetInnerHTML` ESLint bilan taqiqlangan (SRS SEC-03)                                                                          |

### Phase 5 (2026-12-10)

- [x] `assets-pipeline/`: CSV va OBJ parser, glTF qurish (gltf-transform), dedup/weld, **meshopt** siqish, LOD1 (meshoptimizer simplify), validator (SRS AP-04), `manifest.json` (sha256, hajm, uchburchaklar, litsenziya), CLI: `build-demo`, `obj-to-glb`, `validate`.
- [x] Sxematik demo model: 32 ta yuqori mucha suyagi (o'ng qo'l), `is_demo: true`, nomlar `limb_bones_draft.csv`dan (o'zbekcha nomlar ʻ ga normallashtirilgan, holati **draft**).
- [x] Frontend `/explorer`: R3F + Drei, `frameloop="demand"`, OrbitControls, Bounds bilan kameraning uchishi (0,5 s), 3D'da tanlash (drag ≠ click), hover outline, tanlangan suyak yorlig'i, izolyatsiya (oldingi holat tiklanadi), yashirish, rentgen rejimi, qidiruv (barcha apostrof variantlari), guruhlangan ro'yxat (klaviatura bilan), info panel (lotin/uz/en, "qoralama" belgisi), klaviatura (Esc/F/I/H/X), WebGL2 bo'lmasa xabar va 2D muqobil, demo ogohlantirish banneri, atributsiya.
- [x] CI: `.github/workflows/assets-pipeline-ci.yml` (GitHub'da hali ishga tushirilmagan).

#### Phase 5 — haqiqatda bajarilgan tekshiruvlar

| Tekshiruv                             | Natija                                                                                                                                                                                                                                                 |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Pipeline `node --test`                | ✅ 15/15 (CSV, OBJ, o'q/masshtab, mapping, validator xatolari, obj-to-glb CLI, buzilgan GLB aniqlanishi)                                                                                                                                               |
| Demo model build + validate           | ✅ 32 mesh; LOD0 89 KB / 13 488 uchburchak, LOD1 94 KB / 7 532                                                                                                                                                                                         |
| Frontend vitest                       | ✅ 37/37 (yangi: 22 — qidiruv, manifest, mapping, store, ExplorerPage)                                                                                                                                                                                 |
| ESLint, Prettier, tsc, vite build     | ✅ (3D chunk alohida: 1,03 MB, gzip 275 KB, faqat /explorer'da yuklanadi)                                                                                                                                                                              |
| Brauzer (haqiqiy WebGL)               | ✅ dastlabki ko'rinish, ro'yxatdan va 3D'dan tanlash, kamera uchishi, yorliq, rentgen, reset                                                                                                                                                           |
| Tashqi CDN so'rovlari                 | ✅ 0 ta (100 resursning hammasi localhost)                                                                                                                                                                                                             |
| Haqiqiy BodyParts3D OBJ (2026-12-10)  | ✅ yuklab olindi (zip butunligi tekshirildi), mapping 32/32 avtomatik, konvertatsiya + validator OK (LOD0 334 KB / 42 330 uchburchak), `/explorer?model=upper_limb` da ko'rildi: umumiy ko'rinish, ro'yxatdan tanlash, kaft usti suyagiga yaqinlashish |
| Mapping'ning anatomik to'g'riligi     | ⚠️ faqat ko'z bilan, mutaxassis tekshirmagan                                                                                                                                                                                                           |
| Mobil/sensor ekran, past quvvatli GPU | ❌ tekshirilmagan                                                                                                                                                                                                                                      |

#### Phase 5 — ma'lum cheklovlar

- Demo model kichik bo'lgani uchun LOD1 bayt bo'yicha LOD0'dan kichik emas (uchburchaklar 44% kam); frontend LOD0'ni ishlatadi. LOD tanlash mantig'i haqiqiy model bilan qo'shiladi.
- ~~Ma'lumotlar statik manifest'dan~~ — Phase 6'da `GET /api/v1/models/{code}` va `/structures?model=` ga o'tkazildi.
- 3D-12 (`find_in_3d`da nomlarni yashirish): `labelFor=null` imkoniyati bor, test rejimi Phase 8'da ulanadi.

### Phase 5 qarorlari

| #       | Qaror                                                                                                                                                                                                                                                                 |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-022 | Litsenziyali modellar tayyor bo'lguncha dvigatel **sxematik demo** geometriyada ishlab chiqiladi; UI'da doimiy "DEMO" banneri, manifest'da `is_demo`                                                                                                                  |
| ADR-023 | SRS AP-02 dagi Blender bosqichi Node (gltf-transform + three) bilan almashtirildi; Blender ixtiyoriy                                                                                                                                                                  |
| ADR-024 | Siqish faqat meshopt (Draco yo'q): dekoder bundle ichida, tashqi CDN yo'q (3D-01)                                                                                                                                                                                     |
| ADR-025 | Phase 5'da modellar `frontend/public/models` dan statik beriladi; S3-mos xotira Phase 6/10'da                                                                                                                                                                         |
| ADR-026 | Store kaliti — struktura kodi (`bone.humerus`), mesh_key emas; bir struktura l/r mesh'larga ega bo'lishi mumkin                                                                                                                                                       |
| ADR-027 | BodyParts3D mapping'i skript bilan qoralama sifatida tuziladi (`make-bp3d-mapping.mjs`), CSV git'da; manba OBJ va tayyor GLB git'ga kirmaydi, DBCLS tasdig'i va huquqshunos xulosasidan keyin kiritiladi. Model `?model=upper_limb` orqali tanlanadi (Phase 6'da API) |

### Phase 6 (2026-12-10)

- [x] Migratsiya `0002_core_tables`: `docs/architecture/database_schema.sql` dan foydalanuvchilar, rollar, refresh/email tokenlar, anatomiya (tuzilmalar, tarjimalar, versiyalar, bog'lanishlar, manbalar), 3D modellar (fayllar, mesh mapping), audit_logs — 16 jadval, 3 enum. Downgrade bor.
- [x] SQLAlchemy 2 modellari (UUIDv7), ORM ↔ migratsiya mosligi testda tekshiriladi.
- [x] Auth (`/auth/register|login|refresh|logout|verify-email|resend-verification|forgot-password|reset-password`): Argon2id, JWT HS256 (15 daqiqa), refresh token — tasodifiy 256 bit, DB'da faqat SHA-256; httpOnly + Secure + SameSite=Strict cookie, `Path=/api/v1/auth`; rotatsiya va qayta ishlatishda butun oilani bekor qilish; Origin tekshiruvi; Redis sliding-window rate limit (10/daqiqa/IP); email tokenlar bir martalik (24 soat / 30 daqiqa), havolada token `#token=` fragmentida; noma'lum email uchun ham bir xil javob.
- [x] `/me` (GET/PATCH), `require_roles` (rollar har so'rovda DB'dan o'qiladi), audit yozuvlari (IP faqat HMAC xesh ko'rinishida).
- [x] Anatomiya: `/systems`, `/structures` (system/region/model filtrlari), `/structures/{id}`, `/search` (pg_trgm + unaccent, barcha apostrof variantlari, xatoga chidamli). Matn faqat tasdiqlangan tarjimadan beriladi.
- [x] 3D: `/models`, `/models/{code}` — mehmonlar faqat `is_demo_allowed` modelni oladi, qolganlari 401.
- [x] Seed: `uv run python -m app.seeds` — 63 suyak, 126 tarjima (holati **draft**), demo va BodyParts3D modellari (agar lokal qurilgan bo'lsa), idempotent.
- [x] Frontend: kirish, ro'yxatdan o'tish (shartlar va "tashxis qo'ymaydi" ogohlantirishi), email tasdiqlash, parolni tiklash sahifalari; access token faqat xotirada; 401 da bir marta refresh va qayta urinish; parallel refresh'lar birlashtiriladi (Web Locks); sahifa yuklanganda sessiya cookie'dan tiklanadi; `?next=` faqat sayt ichidagi yo'l; Explorer ma'lumotni API'dan oladi, yopiq modelda "Kirish" taklifi; 4xx xatolarda qayta urinilmaydi.
- [x] CI: `backend-ci.yml` — integratsion testlar majburiy (`REQUIRE_INTEGRATION=1`), coverage ≥ 70%, seed ikki marta (GitHub'da hali ishga tushirilmagan).

#### Phase 6 — haqiqatda bajarilgan tekshiruvlar

| Tekshiruv                                                                    | Natija                                                                                                                                                                                                                            |
| ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Alembic upgrade → downgrade base → upgrade (Docker PostgreSQL 16 + pgvector) | ✅                                                                                                                                                                                                                                |
| ORM ↔ DB `compare_metadata`                                                  | ✅ 0 farq (testda ham)                                                                                                                                                                                                            |
| Seed ikki marta                                                              | ✅ 63 tuzilma, 126 tarjima, 2 model, 64 mesh mapping; takrorlanishlar yo'q                                                                                                                                                        |
| Backend pytest                                                               | ✅ 57/57 (27 unit + 30 integratsion: auth oqimlari, refresh reuse, Origin, rate limit 429 + Retry-After, RBAC, profil, qidiruv, mehmon/kirgan foydalanuvchi, qoralamalarni yashirish, seed xatolari, Redis limiter); coverage 88% |
| Servislarsiz ishga tushirish                                                 | ✅ integratsion testlar skip; `REQUIRE_INTEGRATION=1` bilan xato beradi                                                                                                                                                           |
| ruff, ruff format, mypy (strict)                                             | ✅                                                                                                                                                                                                                                |
| Frontend vitest                                                              | ✅ 49/49 (yangi: 11 — API mijoz, refresh/retry, dedup, open redirect, kirish/ro'yxatdan o'tish/tasdiqlash sahifalari, yopiq model)                                                                                                |
| ESLint, Prettier, tsc, vite build                                            | ✅                                                                                                                                                                                                                                |
| Brauzer + haqiqiy backend                                                    | ✅ ro'yxatdan o'tish → `upper_limb` ochildi; sahifa qayta yuklanganda sessiya tiklandi (ortiqcha 401 so'rovsiz); chiqish → refresh 401, model yana yopiq. Sinov foydalanuvchisi keyin o'chirildi                                  |
| Haqiqiy email yuborish                                                       | ❌ provayder yo'q (dev'da logga yoziladi)                                                                                                                                                                                         |
| GitHub Actions'da ishga tushirish                                            | ❌ repo hali yo'q                                                                                                                                                                                                                 |
| Yuklama (load) testi, xavfsizlik skaneri                                     | ❌ Phase 9                                                                                                                                                                                                                        |

#### Phase 6 — ma'lum cheklovlar

- Model fayllari hali `frontend/public/models` dan beriladi (`MODEL_FILES_BASE_URL=/models/`); S3 Phase 10'da.
- Logout va parol o'zgarishi boshqa ochiq tab'larga darhol bildirilmaydi (access token 15 daqiqagacha amal qiladi).
- `DELETE /me`, `/me/export`, email o'zgartirish, admin endpointlari hali yo'q (ADR-030).

### Phase 6 qarorlari

| #       | Qaror                                                                                                                                                                                                                                                                                                                                                                                                                           |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-028 | `CONTENT_EXPOSE_DRAFTS`: `true` bo'lsa tekshirilmagan (draft) nomlar hammaga "qoralama" belgisi bilan ko'rsatiladi (dev/pilot); `false` bo'lsa faqat `content_reviewer`/`admin` ko'radi. Production'da standart qiymat Phase 10'da hal qilinadi. API shartnomasiga kengaytmalar: `StructureSummary.region/sort_order/review_status`, `Model3DDetail.source_name/review_status` (ixtiyoriy maydonlar, `openapi.yaml` yangilandi) |
| ADR-029 | Access token faqat xotirada (localStorage emas); refresh — httpOnly cookie. Refresh bir martalik va qayta ishlatish sessiyani yopgani uchun frontend refresh'larni tab ichida birlashtiradi va tab'lar orasida Web Locks bilan navbatga qo'yadi                                                                                                                                                                                 |
| ADR-030 | MVP'dan keyingi bosqichlarga qoldirildi: `DELETE /me` va `/me/export` (Phase 8, maxfiylik siyosati bilan birga), admin CRUD (Phase 8), haqiqiy email provayderi va S3 (Phase 10)                                                                                                                                                                                                                                                |

### Phase 7 (2026-12-10 — 2026-12-11)

- [x] Migratsiya `0003_ai_tables`: `knowledge_documents`, `knowledge_chunks` (pgvector `vector(1024)`, HNSW cosine, `tsvector` GIN, `structure_group`), `ai_conversations`, `ai_messages`, `ai_message_feedback`. Downgrade bor.
- [x] Provayderlar (SRS AI-01/02): `LLMProvider` — Anthropic (`claude-opus-5-5`, streaming, `effort`, server tomonidagi refusal fallback yoqilgan); `EmbeddingProvider` — Voyage `voyage-4` (REST, 1024 o'lcham). `fake` provayderlar oflayn testlar uchun; production ularni rad etadi. Kalitlar faqat `.env` da.
- [x] Bilim bazasi: Gray's Anatomy (1918) — qo'l-oyoq suyaklari, 42 bo'lim (≈33 ming so'z), OCR tozalash, 1918 atamalari uchun izoh; ingest (≈450 token bo'laklar, 15% overlap, sarlavhada lat/en/uz nomlar), idempotent (`content_hash`). Manba reyestri: `knowledge-base/README.md`.
- [x] RAG (SRS §3.8): email tasdiqlangan bo'lishi (403), kunlik limit Redis'da (429, xato bo'lsa sarflanmaydi), qoidaviy klinik filtr (uz/en/ru) — LLM chaqirilmaydi; gibrid qidiruv (vektor 20 + leksik 20 → RRF → 6, tanlangan suyakka ustunlik, faqat ko'rinadigan statusdagi manbalar); yetarlilik chegarasi; prompt `tutor_v1` (manba matni ko'rsatma emas, har faktga [n], tashxis/davolash yo'q, marker javoblar shablonga almashtiriladi); iqtiboslar tekshiriladi (`grounded`); javob `ai_messages` ga model, prompt versiyasi, token va kechikish bilan yoziladi. SSE: meta/delta/citations/done/error.
- [x] API: `/ai/quota`, `/ai/conversations` (CRUD), `/ai/conversations/{id}/messages` (SSE), `/ai/messages/{id}/feedback`.
- [x] Baholash to'plami `backend/tests/ai_eval/dataset.jsonl` — 58 savol (oddiy, iqtibos, bazada yo'q, klinik, injection, mavzudan tashqari) va `run_eval` (grounding rate, refusal correctness, citation accuracy, prompt leak).
- [x] Frontend: Explorer'da AI tutor paneli (oqimli javob, manbalar va "tekshirilmagan" belgisi, daraja, limit, baho, mehmon/tasdiqlanmagan holatlar, xato matnlari), uz/en.

#### Phase 7 — haqiqatda bajarilgan tekshiruvlar

| Tekshiruv                                                          | Natija                                                                                                                                                                                                                                                                                                                                |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Alembic 0002 → 0003 → 0002 → 0003                                  | ✅                                                                                                                                                                                                                                                                                                                                    |
| ORM ↔ DB `compare_metadata` (vector turi bilan)                    | ✅ 0 farq                                                                                                                                                                                                                                                                                                                             |
| Gray's ajratish (sha256 tekshiruvi) va ingest ikki marta           | ✅ 42 hujjat, 137 bo'lak; ikkinchi marta 0 qayta hisoblash                                                                                                                                                                                                                                                                            |
| Backend pytest                                                     | ✅ 100/100 (yangi: 32 unit — guard, chunking, RRF, iqtibos, prompt escaping, Voyage so'rov shakli, Anthropic xato/parametrlar, OCR tozalash, eval to'plami; 11 integratsion — to'liq SSE oqimi, klinik shablon, marker, noto'g'ri iqtibos, provayder xatosi limitni sarflamasligi, model refusal, limit 429, ruxsatlar); coverage 88% |
| ruff, ruff format, mypy (strict)                                   | ✅                                                                                                                                                                                                                                                                                                                                    |
| Backend pytest qayta (2026-12-12, Docker qayta ishga tushirilgach) | ✅ 100/100, coverage 88%                                                                                                                                                                                                                                                                                                              |
| Frontend vitest                                                    | ✅ 55/55 (yangi: 6 — SSE parser, hodisalar, panel holatlari, oqim + manba + baho, xatolar)                                                                                                                                                                                                                                            |
| ESLint, Prettier, tsc, vite build                                  | ✅                                                                                                                                                                                                                                                                                                                                    |
| Brauzer + haqiqiy backend (fake provayderlar)                      | ✅ ro'yxatdan o'tish → email tasdiqlash → Noʻxatsimon suyak → savol → oqimli javob, [1] Gray's (1918) "tekshirilmagan", limit 1/20; sinov foydalanuvchisi o'chirildi                                                                                                                                                                  |
| Eval fake provayderlar bilan                                       | ✅ pipeline ishlaydi (sifat o'lchovi emas: fake LLM mavzudan tashqari/bazada yo'q savollarni aniqlay olmaydi)                                                                                                                                                                                                                         |
| Haqiqiy Anthropic va Voyage chaqiruvlari, haqiqiy eval             | ❌ kalitlar yo'q; pullik — foydalanuvchi ruxsati bilan                                                                                                                                                                                                                                                                                |

#### Phase 7 — ma'lum cheklovlar

- Gray's 1918: OCR xatolari va jadval parchalari qolgan (~20 qisqa parcha); 1918 atamalari; ekspert tekshirmagan (`draft`). Faqat AQShda jamoat mulki — boshqa yurisdiksiyalar huquqshunos savoli.
- Bilim bazasi inglizcha; o'zbekcha savollar ko'p tilli embedding va lotin/ingliz nomlar orqali topiladi — sifatini haqiqiy eval ko'rsatadi.
- "Bazada yo'q" va mavzudan tashqari savollar asosan LLM markeri bilan aniqlanadi; leksik moslik yetarlilik chegarasini yumshatadi.
- Suhbatlar ro'yxati UI'da hali yo'q (API bor); panel sahifa yangilanganda yangi suhbat boshlaydi.
- `AI_DAILY_LIMIT=20` — vaqtinchalik qiymat (PRD ochiq savoli).

### Phase 7 qarorlari

| #       | Qaror                                                                                                                                                                                    |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-031 | `knowledge_chunks.structure_group`: guruh bo'limlari (kaft usti, kaft, barmoq falangalari, tovon usti...) bitta suyakka bog'lanmaydi; qidiruv guruh bo'yicha ham ustunlik beradi         |
| ADR-032 | `Citation.review_status` kengaytmasi: tekshirilmagan manba UI'da belgilanadi                                                                                                             |
| ADR-033 | LLM — Anthropic `claude-opus-5-5` (effort `medium`, server tomonidagi refusal fallback yoqilgan); embedding — Voyage `voyage-4`, 1024 o'lcham. Ikkalasi ham `.env` orqali almashtiriladi |
| ADR-034 | Birinchi bilim manbai — Gray's Anatomy 1918 (PD-US). OpenStax A&P 2e rad etildi (CC BY-NC-SA + AI uchun yozma ruxsat)                                                                    |
| ADR-035 | Shablon javoblar (klinik, bazada yo'q, mavzudan tashqari) va provayder xatolari limitni sarflamaydi; klinik qoidalar LLM'dan oldin ishlaydi                                              |

### Phase 8 (2026-12-12)

- [x] Migratsiya `0004_quiz_progress`: `quizzes`, `questions`, `answers`, `quiz_questions`, `quiz_attempts`, `attempt_questions`, `student_progress`, `study_time_daily`, `content_feedback` (+ enumlar). DDL `database_schema.sql` dan; downgrade bor; ORM ↔ sxema testi o'tadi.
- [x] Savollar banki seed'dan avtomatik tuziladi (`app/seeds/quiz.py`): 201 savol (126 single, 63 find_in_3d, 6 multi, 6 match) va 4 test (yuqori mucha, kaft usti, pastki mucha, aralash). Faqat DB'dagi lotin/uz/en nomlar va guruhlar ishlatiladi, yangi ilmiy da'vo yo'q. Hammasi `draft`: ekspert tasdiqlashi kerak.
- [x] Quiz API (QZ-01..07): savollar serverda tasodifiy tanlanadi va `attempt_questions` ga yoziladi; to'g'ri javob topshirilguncha yuborilmaydi (match uchun har urinishga xos noaniq id'lar); `PUT` idempotent; muddat + 5 s dan keyin javob 409; baholash serverda (single 1/0, multi qisman, find_in_3d, match ulushi); topshirishda `student_progress.mastery` shu tranzaksiyada yangilanadi; sahifa yangilansa urinish davom etadi; muddati o'tgan urinish avtomatik `expired` bo'ladi.
- [x] Progress API: `POST /progress/views` (vaqt + ko'rishlar, kunlik vaqt), `GET /progress/summary` (mastery formulasi PRD E7, guruhlar, haftalik vaqt, oxirgi testlar, qoidaga asoslangan tavsiyalar), `/bookmarks`.
- [x] Akkaunt: `GET /me/export` (JSON), `DELETE /me` (parol bilan; darhol anonimlashtirish, progress/AI suhbatlar o'chiriladi), `python -m app.modules.users.purge` (30 kundan keyin to'liq o'chirish), `python -m app.modules.users.grant <email> <role>` (birinchi admin/reviewer).
- [x] `POST /feedback` (xato haqida xabar) va admin API: tekshiruv navbati, workflow (submit/approve/request_changes/archive, four-eyes, audit log, `content_versions` snapshot), tuzilmalar ro'yxati va tarjima tahriri, savollar ro'yxati va matn tahriri, feedback navbati, foydalanuvchilar (rol/bloklash), audit log.
- [x] Frontend: `/app` (kabinet), `/app/quiz`, `/app/quiz/:id` (taymer, avtomatik topshirish, navigator, 3D'da toping — yorliqlarsiz), `/app/quiz/:id/result` (to'g'ri javoblar, tushuntirish, 3D'da ko'rsatish), `/app/settings` (eksport, o'chirish), `/admin` (alohida chunk, FE-06). 3D Atlasda ko'rish vaqti hisoblanadi, "Saqlash" va "Xato haqida xabar berish" tugmalari. Kirish talab qilinadigan sahifalar alohida chunk'larda.

#### Phase 8 — haqiqatda bajarilgan tekshiruvlar

| Tekshiruv                                                         | Natija                                                                                                                                                                                                                                                                                                                                                        |
| ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Migratsiya 0004 upgrade → downgrade → upgrade (Docker PostgreSQL) | ✅                                                                                                                                                                                                                                                                                                                                                            |
| Backend ruff, ruff format, mypy app                               | ✅                                                                                                                                                                                                                                                                                                                                                            |
| Backend pytest                                                    | ✅ 124/124 (yangi: 11 unit — baholash, seed generatori, tavsiyalar; 13 integratsion — to'liq urinish, qisman/noto'g'ri javob, muddat va egalik, pastki mucha testida 3D yo'q, ko'rishlar → kabinet, saqlanganlar, xato xabari, eksport/o'chirish/purge, four-eyes workflow, tarjima tahriri, feedback navbati, admin foydalanuvchilar va audit); coverage 83% |
| Frontend vitest                                                   | ✅ 66/66 (yangi 11: javob yordamchilari, mehmonni login'ga yo'naltirish, test boshlash, javob saqlash + topshirish + natija, vaqt tugaganda avtomatik topshirish, kabinet, ko'rish vaqtini yuborish, admin ruxsati va four-eyes xabari, akkauntni o'chirish)                                                                                                  |
| ESLint, Prettier, tsc, vite build                                 | ✅ (asosiy bundle 492 KB; 3D chunk avvalgidek 1,03 MB)                                                                                                                                                                                                                                                                                                        |
| Brauzer (lokal dev, foydalanuvchining mavjud hisobida)            | ✅ kabinet, testlar ro'yxati, admin → "ruxsat yo'q", kaft usti testi ochildi va taymer ishladi. ⚠️ "3D'da toping" savolida sahna yashirin panelda ochilganda bo'sh qoldi; ko'rinish o'zgarganda qayta chizish qo'shildi, lekin brauzerda qayta tekshirilmagan                                                                                                 |

#### Phase 8 — ma'lum cheklovlar

- Savollar avtomatik va `draft`: talabalarga `CONTENT_EXPOSE_DRAFTS=true` bo'lgandagina "Tekshirilmagan savol" belgisi bilan ko'rinadi. Production'dan oldin ekspert tasdiqlashi kerak.
- Admin MVP'da: savollarning faqat matni va qiyinligi tahrirlanadi (javoblar muharriri, yangi savol yaratish, manbalar CRUD, modellar ko'rinishi, bilim bazasini qayta indekslash, tuzilma yaratish/tahrirlash — Phase 9 da).
- `side_sensitive` savollar yo'q (seed'dagi barcha suyaklar `side = none`).
- Purge buyrug'i hali rejalashtirilmagan (cron/job — Phase 10).
- "AI bilan xatolarimni tahlil qilish" tugmasi (US-605) qo'shilmagan.

### Phase 8 qarorlari

| #       | Qaror                                                                                                                                                                                                                        |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-036 | Savollar banki seed ma'lumotlaridan deterministik tuziladi (uuid5), `draft` holatida; reviewer tegib o'tgan savollarni qayta seed o'zgartirmaydi                                                                             |
| ADR-037 | Match savollarida o'ng tomon id'lari har urinish uchun `sha256(attempt:pair)` — juftlik id'lardan o'qilmaydi                                                                                                                 |
| ADR-038 | `DELETE /me`: noto'g'ri parol — 403 `INVALID_PASSWORD` (401 emas: klient tokenni yangilab qayta urinmasligi uchun); o'quv ma'lumotlari va AI suhbatlar darhol o'chiriladi, anonim user qatori 30 kundan keyin purge qilinadi |
| ADR-039 | Muddati o'tgan urinish o'qilganda yoki yangisi boshlanganda avtomatik baholanadi (`expired`); davomiylik muddat bilan cheklanadi                                                                                             |

### Phase 9 (2026-12-14)

- [x] **E2E (Playwright 1.66)** `frontend/e2e/`: talaba yo'li (ro'yxatdan o'tish → email havolasi → Explorer'da suyak tanlash → AI tutor (fake LLM) javobi va manbasi → test → natija → kabinet), kirish huquqlari, til almashtirish. O'z backend'i :8001 da (`tests/e2e_server.py`, `<POSTGRES_DB>_e2e` bazasi va alohida Redis db har safar tozalanadi), Vite :5174 da; dev serverlarga tegmaydi. Email havolalari `EMAIL_PROVIDER=file` orqali o'qiladi (production'da taqiqlangan).
- [x] **A11y (NFR-07)**: axe-core WCAG 2.1 A/AA — 6 ta mehmon sahifasi va kirgan foydalanuvchining 5 holati (kabinet, testlar, test topshirish, sozlamalar, Explorer); canvas chetlatilgan. "Asosiy qismga oʻtish" havolasi qo'shildi (WCAG 2.4.1) va klaviatura testi.
- [x] **Brauzer matritsasi (NFR-06)**: Chromium — hammasi; WebKit va 768 px planshet — `@smoke`; Firefox — CI'da (Linux).
- [x] **Yuklama (NFR-03)**: `loadtest/api.js` (k6, Docker), 50 VU × 2 daqiqa 45 soniya, har bir VU o'z akkaunti bilan.
- [x] **Xavfsizlik (NFR-08, SEC-07/08)**: gitleaks (`.gitleaks.toml`), npm audit, pip-audit, OWASP ZAP API scan (OpenAPI bo'yicha); API'ga `Content-Security-Policy`, `Cross-Origin-Resource-Policy`, production'da `Strict-Transport-Security` qo'shildi.
- [x] **NFR-10**: lokalizatsiya testiga `{{placeholder}}` mosligi qo'shildi.
- [x] CI: `.github/workflows/e2e-ci.yml`, `security-ci.yml` (haftalik ham). **CI'da hali ishga tushirilmagan** — GitHub repo yo'q.
- [x] `docs/testing/traceability.md` — US → SRS → test.

#### Phase 9 — testlar topgan va tuzatilgan xatolar

| #   | Xato                                                                                                                                                                                                                        | Tuzatish                                                                                  |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| 1   | Sahifa yuklanishidagi `/auth/refresh` login bilan bitta limitni (10/min) ishlatardi: ~10 marta yangilagan foydalanuvchi login'dan ham bloklanardi                                                                           | Refresh uchun alohida limit, 60/min (ADR-040)                                             |
| 2   | Refresh so'rovi paytida sahifa yangilansa yoki boshqa sahifaga o'tilsa, brauzer yangi cookie'ni olmay qolardi va eski token "o'g'irlangan" deb butun sessiya bekor qilinardi (E2E bazasida 2 ta soxta `auth.refresh_reuse`) | 30 s grace oynasi: vorisi ishlatilmagan token qayta kelsa, yangi token beriladi (ADR-041) |
| 3   | Argon2 (~60 ms) event loop'da ishlardi: har login/ro'yxatdan o'tish shu worker'dagi barcha so'rovlarni to'xtatardi                                                                                                          | `asyncio.to_thread` (ADR-042)                                                             |
| 4   | ZAP: CORP header yo'q                                                                                                                                                                                                       | `Cross-Origin-Resource-Policy: same-origin` (ADR-043)                                     |

#### Phase 9 — haqiqatda bajarilgan tekshiruvlar

| Tekshiruv                                                  | Natija                                                                                                                                                                                                             |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Backend ruff, ruff format, mypy app                        | ✅                                                                                                                                                                                                                 |
| Backend pytest                                             | ✅ 131/131 (yangi 7: refresh limiti, grace oynasi ×2, Argon2 event loop'ni bloklamasligi, file email sender ×2, xavfsizlik headerlari), coverage 84%                                                               |
| Frontend ESLint, Prettier, tsc (e2e ham), Vitest, build    | ✅ 68/68                                                                                                                                                                                                           |
| Playwright E2E (Chromium, WebKit, 768 px planshet)         | ✅ 17 passed, 1 skipped (WebKit klaviatura); Firefox — lokal ishga tushmadi (cheklovlarga qarang)                                                                                                                  |
| k6, 4 worker, 50 VU (lokal noutbuk, Docker Desktop)        | ✅ barcha 7 endpoint p95 < 300 ms (eng sekini `/structures` 118 ms; umumiy p95 76 ms), xatolar 0% (41 365 so'rov, 244 so'rov/s). 1 worker'da ❌ p95 331–404 ms (to'yinish) — production'da bir nechta worker kerak |
| OWASP ZAP API scan (lokal, :8001)                          | ✅ 120 PASS, 0 WARN, 0 FAIL                                                                                                                                                                                        |
| gitleaks (ishchi daraxt)                                   | ✅ sizib chiqish yo'q (3 ta soxta signal — bo'sh `KEY=` va testdagi soxta token — aniq allowlist bilan)                                                                                                            |
| npm audit (frontend, assets-pipeline), pip-audit (backend) | ✅ 0 zaiflik                                                                                                                                                                                                       |

#### Phase 9 — ma'lum cheklovlar

- **Firefox lokal ishga tushmadi**: Playwright'ning Firefox build'i bu Windows build'ida (26300) "side-by-side configuration is incorrect" xatosini beradi. Tizimga hech narsa o'rnatilmadi; Firefox CI'da (ubuntu) tekshiriladi.
- WebKit klaviatura testi o'tkazib yuboriladi: Safari kabi standart holatda Tab havolalarga o'tmaydi.
- k6 natijasi lokal noutbukda (k6, backend, PostgreSQL va Redis bitta mashinada); staging'da qayta o'lchanadi (Phase 10). Lighthouse (NFR-01) va FPS (NFR-02) o'lchanmagan — staging va real GPU kerak.
- ZAP faqat API'ni skanerladi; frontend CSP/HSTS Nginx'da (Phase 10).
- E2E'da `find_in_3d` savollari javobsiz qoldiriladi (canvas'da pikselga bosish CI'da barqaror emas); 3D tanlash unit testlarda.
- **Phase 8 hisobotida Phase 9 ga deb aytilgan admin qismlari (javoblar muharriri, savol yaratish, manbalar CRUD, modellar ko'rinishi, qayta indekslash, tuzilma tahriri) bu bosqichda yozilmadi** — Phase 9 test va topilgan xatolarga sarflandi; Phase 10 rejasiga ko'chirildi.

### Phase 9 qarorlari

| #       | Qaror                                                                                                                                                                                                                                                                                                                                   |
| ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-040 | `/auth/refresh` — alohida per-IP limit (`REFRESH_RATE_LIMIT_PER_MINUTE=60`); login/ro'yxatdan o'tish/parol tiklash limiti (10/min) o'zgarmadi                                                                                                                                                                                           |
| ADR-041 | Refresh rotatsiyasi: almashtirilganiga `REFRESH_REUSE_GRACE_SECONDS` (30 s) bo'lmagan va vorisi ishlatilmagan token — javobi yo'qolgan so'rov; yangi token beriladi, ishlatilmagan voris bekor qilinadi (oilada bitta tirik token). Grace'dan keyin, logout'dan keyin yoki voris ishlatilgan bo'lsa — butun oila bekor qilinadi (AU-04) |
| ADR-042 | Request handler'larda parol hash'i faqat `hash_password_async` / `verify_password_async` (thread) orqali                                                                                                                                                                                                                                |
| ADR-043 | API javoblari: `CSP: default-src 'none'; frame-ancestors 'none'` (dev `/docs` bundan mustasno), `CORP: same-origin`, HSTS faqat production'da                                                                                                                                                                                           |
| ADR-044 | E2E alohida muhitda: `APP_ENV=test`, `<db>_e2e`, Redis db ≠ 0, fake AI, `EMAIL_PROVIDER=file`; launcher boshqa sharoitda ishlashdan bosh tortadi                                                                                                                                                                                        |

### Phase 10 — Deployment & Launch (2026-12-14)

**Maqsad:** platformani bitta serverga xavfsiz joylash va pilotga tayyorlash. Phase 8/9 dan qolgan admin qismlari, profil (US-204) va pilot fikr-mulohazasi ham shu bosqichda yozildi.

Bajarilgan ishlar:

- **Admin kontent (backend + UI).** Barcha o'zgarishlar audit qilinadi.
  - Tuzilma tahriri: lotincha nom, FMA, guruh, demo. `code`/`side` o'zgarmaydi (ADR-045).
  - Tuzilma ↔ manba bog'lanishlari.
  - Manbalar CRUD. Ishlatilgan manba o'chirilmaydi (409 REFERENCE_IN_USE).
  - Savol yaratish va tahrirlash: uz/en, single/multi/match/find_in_3d, javob id'lari saqlanadi. Ishlatilgan savolning baholash kaliti o'zgarmaydi (ADR-046).
  - Modellar ko'rinishi: litsenziya, fayllar, meshsiz tuzilmalar. Mesh bog'lanishini o'zgartirish faqat admin uchun.
  - Bilimlar bazasi holati va inkremental qayta indekslash: faqat admin, advisory lock bilan.
- **Profil** (US-204): ism, til, kurs, fakultet — Sozlamalar sahifasida.
- **Pilot fikr-mulohazasi:**
  - "Fikr bildirish" dialogi: mavzu, 1–5 baho, matn. Faqat sahifa yo'li saqlanadi (query/fragment saqlanmaydi).
  - `product_feedback` jadvali (migratsiya 0005).
  - Admin "Pilot fikrlari" sahifasi: xulosa, triaj, CSV eksport (faqat admin, shaxsiy ma'lumotsiz, formula injection'dan himoyalangan).
  - Hisob o'chirilganda `user_id` NULL qilinadi; ma'lumot eksportiga qo'shilgan.
- **Email:** SMTP provayderi (stdlib, STARTTLS/SSL). Production validatori SMTP, https va haqiqiy jo'natuvchini talab qiladi. Email yuborilmasa, ro'yxatdan o'tish buzilmaydi (ADR-047).
- **Monitoring:**
  - `/metrics` (prometheus-client): so'rovlar/latency route shabloni bo'yicha, AI javob natijalari, email natijalari. Multiprocess rejim.
  - Prometheus profili va alert qoidalari (API down, 5xx > 2 %, p95 > 300 ms, AI va email xatolari).
- **Production stack** (`docker-compose.prod.yml`): db, redis, migrate, backend (uvicorn workerlari, read-only, non-root, cap_drop), web (Nginx), certbot, purge (kunlik), backup (kunlik pg_dump), prometheus.
- **Nginx:**
  - TLS (Mozilla intermediate), HTTP→HTTPS, HSTS, qat'iy CSP (`script-src 'self' 'wasm-unsafe-eval'`), `/api` proxy (SSE uchun buferlashsiz).
  - `/metrics` tashqariga yopiq. Immutable kesh.
  - IP anonimlashtirilgan JSON log. Yumshoq rate limit (sinf NAT ortida bo'lishi mumkin).
- **Skriptlar:** `deploy.sh`, `init-letsencrypt.sh`, `restore.sh`, `backup-loop.sh`. CD: `.github/workflows/deploy.yml` (GHCR image'lar, qo'lda SSH rollout, `production` environment).
- **Hujjatlar:** `docs/deploy/runbook.md`, `docs/pilot/pilot-plan.md` (qoralama), `.env.production.example`.
- **Smoke test:** `frontend/playwright.prod.config.ts` + `e2e-prod/` — ishlab turgan production stack'ni tekshiradi.

#### Phase 10 — tekshiruv natijalari

| Tekshiruv                                                            | Natija                                                                                                                                              |
| -------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| Backend ruff, ruff format, mypy app                                  | ✅                                                                                                                                                  |
| Backend pytest                                                       | ✅ 149/149 (yangi: admin kontent 7, SMTP/metrikalar, production config), coverage 82%                                                               |
| Frontend ESLint, Prettier, tsc, Vitest, build                        | ✅ 75/75 (yangi: admin tablari 4, profil, fikr dialogi, 3D error boundary)                                                                          |
| Playwright E2E (dev stack: Chromium, WebKit, planshet)               | ✅ 17 passed, 1 skipped                                                                                                                             |
| Production image'lar build (backend 381 MB, web 89 MB)               | ✅                                                                                                                                                  |
| Lokal production stack (`APP_ENV=production`, self-signed TLS :8443) | ✅ migratsiya 0001→0005, seed, `/ready` ok, HTTP→HTTPS 301, xavfsizlik headerlari                                                                   |
| Production smoke (`e2e-prod`, Chromium)                              | ✅ 2/2: headerlar, `/metrics` yopiq, immutable kesh; 3D model, ro'yxatdan o'tish, profil, fikr dialogi, qayta yuklashda sessiya; CSP buzilishi yo'q |
| k6 production backend image'iga (2 worker, compose tarmog'i ichida)  | ✅ barcha endpoint p95 < 300 ms (eng sekini 232 ms), xatolar 0%, 202 so'rov/s. Lokal Docker Desktop — server o'lchovi emas                          |
| Prometheus                                                           | ✅ target up, 6 alert qoidasi yuklandi, route bo'yicha metrikalar ikki worker'dan yig'ildi                                                          |
| Email xatosi (SMTP_HOST mavjud emas)                                 | ✅ ro'yxatdan o'tish ishladi, `medatlas_emails_total{result="failed"}` oshdi, logda "email not sent"                                                |
| Zaxira nusxa → tiklash (alohida bazaga)                              | ✅ sonlar bir xil (63 tuzilma, 201 savol, 54 foydalanuvchi, alembic 0005)                                                                           |
| gitleaks (ishchi daraxt)                                             | ✅ sizib chiqish yo'q                                                                                                                               |

Smoke test 3 ta haqiqiy xatoni topdi va ular tuzatildi:

1. meshopt dekoderi WebAssembly ishlatadi — CSP'ga `'wasm-unsafe-eval'` qo'shildi (`unsafe-eval` emas).
2. Model yuklanmasa butun sahifa yiqilardi — `SceneErrorBoundary` qo'shildi (Explorer va find_in_3d).
3. Vite kichik shriftlarni `data:` URI qilib qo'yardi — CSP bloklardi; shriftlar endi alohida fayl.

#### Phase 10 — ma'lum cheklovlar

- **Haqiqiy server, domen, Let's Encrypt, SMTP va AI kalitlari bilan sinov o'tkazilmagan** — bular foydalanuvchida (runbook 0-bo'lim). `init-letsencrypt.sh` va CD rollout ishga tushirilmagan.
- `.github/workflows/deploy.yml` GitHub'da ishlamagan (repo yo'q).
- OpenAPI hujjati (`docs/api/openapi.yaml`) yangi admin/pilot endpointlariga moslashtirildi; Redocly: 0 xato, 118 ogohlantirish (asosan uslub, masalan operationId yo'qligi).
- Lighthouse va FPS (NFR-01/02) o'lchanmagan — haqiqiy server va GPU kerak.
- S3 ishlatilmaydi: model fayllari web image ichida Nginx'dan beriladi (ADR-050).
- Monitoring alertlari faqat Prometheus UI'da; xabar yuborish (Alertmanager yoki uptime xizmati) sozlanmagan.
- Firefox lokal ishga tushmaydi (Phase 9 dagi sabab).

### Phase 10 qarorlari

| #       | Qaror                                                                                                                                                                                  |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-045 | Tuzilma `code` va `side` admin'da tahrirlanmaydi (seed CSV, mesh_map va progress kalitlari ularga bog'liq)                                                                             |
| ADR-046 | Urinishlarda ishlatilgan savolning baholash kaliti (tur, nishon, javob id/to'g'riligi, juftlik id'lari) o'zgarmaydi: 409 QUESTION_IN_USE — o'tgan natijalar joriy kalitdan hisoblanadi |
| ADR-047 | Commit'dan keyingi email xatosi so'rovni buzmaydi: log + `medatlas_emails_total{result="failed"}`; foydalanuvchi qayta yuborishi mumkin                                                |
| ADR-048 | Metrikalar route shabloni bo'yicha (`/structures/{structure_id}`), xom yo'l emas; `/metrics` faqat ichki tarmoqda                                                                      |
| ADR-049 | Bitta server, Docker Compose; tashqariga faqat Nginx 80/443. TLS — Let's Encrypt webroot; birinchi ishga tushishda vaqtinchalik self-signed                                            |
| ADR-050 | Model fayllari web image ichida, Nginx'dan; S3/CDN — trafik o'sganda (Phase 11)                                                                                                        |
| ADR-051 | Frontend CSP: `script-src 'self' 'wasm-unsafe-eval'` (meshopt), inline yo'q, `data:` faqat rasm uchun; shriftlar inline qilinmaydi                                                     |
| ADR-052 | Nginx rate limit faqat yumshoq flood himoyasi; asosiy limitlar API'da. Pilot ro'yxatdan o'tish sessiyasida (bitta NAT IP) `AUTH_RATE_LIMIT_PER_MINUTE` vaqtincha oshiriladi            |
| ADR-053 | Pilot fikri shaxsiy ma'lumotsiz eksport qilinadi; sahifa faqat yo'l sifatida saqlanadi                                                                                                 |

### Phase 11 — Startup Development (2026-12-14)

**Hujjatlar:**

| Fayl                                                                                   | Mazmuni                                                                   |
| -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| [docs/startup/sources.md](docs/startup/sources.md)                                     | Manbali faktlar (F1–F11) va farazlar (A1–A7) reestri                      |
| [docs/startup/01_business_plan.md](docs/startup/01_business_plan.md)                   | Biznes-reja                                                               |
| [docs/startup/02_go_to_market.md](docs/startup/02_go_to_market.md)                     | Bozorga chiqish strategiyasi                                              |
| [docs/startup/03_university_partnership.md](docs/startup/03_university_partnership.md) | Pilot taklifi, uchrashuv rejasi, memorandum tuzilmasi (yuridik matn emas) |
| [docs/finance/financial_model.xlsx](docs/finance/financial_model.xlsx)                 | 5 yillik model, 3 ssenariy, faqat formulalar                              |
| [docs/startup/pitch-deck.md](docs/startup/pitch-deck.md)                               | Investor taqdimoti (13 slayd, artifact havolasi)                          |

**Tekshiruv:**

- `financial_model.xlsx` `formulas` kutubxonasi bilan qayta hisoblandi: formulalarda xato yo'q.
- Excel'ni o'zida ochib tekshirilmadi, chunki bu mashinada LibreOffice yo'q; fayl ochilganda Excel uni o'zi qayta hisoblaydi.
- Bazaviy natijalar: daromad 2027 yilda $12,0k, 2031 yilda $94,8k; 5 yil ichida ijobiy EBITDA yo'q; 5 yillik moliyalashtirish ehtiyoji ≈ $425k.

**Phase 11 — ma'lum cheklovlar:**

- O'zbekistondagi tibbiyot talabalari soni ochiq manbalarda topilmadi (A1).
- Narxlar, konversiya, maoshlar va token sarfi — faraz; ular pilot va pullik eval bilan tekshiriladi.
- IT Park imtiyozlarining muddati va 2026-12 dagi o'zgarishlar ziddiyatli. Buxgalter yoki huquqshunos tekshirishi kerak.
- Memorandum tuzilmasi huquqshunos ko'rigidan o'tmagan.

### Phase 11 qarorlari

| ADR     | Qaror                                                                                                                                                                                                                                                                                                                     |
| ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR-054 | Bozor hajmi "top-down" ulush orqali emas, "bottom-up" (universitetlar × o'rinlar × narx) hisoblanadi, chunki tibbiyot talabalari soni tasdiqlanmagan                                                                                                                                                                      |
| ADR-055 | Asosiy daromad — universitetga o'rin bo'yicha litsenziya; Student Pro qo'shimcha. Xorijiy tibbiyot talabalari alohida segment                                                                                                                                                                                             |
| ADR-056 | AI modeli tarif bo'yicha (taklif): pullik tarif va universitet uchun Sonnet 5.5 + prompt keshlash, bepul tarif uchun Haiku 5.5. Kodda hali o'zgartirilmagan; tanlov o'zbek tilidagi eval natijasiga bog'liq (`LLM_MODEL`)                                                                                                 |
| ADR-057 | Startup hujjatlarida har bir raqam fakt (F, manba bilan) yoki faraz (A, ⚠️) deb belgilanadi; moliyaviy modelda farazlar sariq kataklarda                                                                                                                                                                                  |
| ADR-058 | `/explorer` (`?model=` siz): tizimga kirgan foydalanuvchiga `upper_limb` (BodyParts3D), mehmonga demo. Serverda to'liq model o'rnatilmagan bo'lsa (404) demo ochiladi (2026-12-14, foydalanuvchi so'rovi)                                                                                                                 |
| ADR-059 | Butun skelet: seed 63 → 118 struktura (bosh skeleti 15, umurtqa pog'onasi 25, ko'krak qafasi 15; o'zbekcha nomlar qoralama). Yangi `skeleton` modeli (BodyParts3D, 201 mesh, lokal, git'ga kirmaydi — ADR-027); kirgan foydalanuvchi uchun standart. Dum suyagi va eshitish suyakchalari BodyParts3D'da yo'q (2026-12-14) |
| ADR-060 | Dum suyagi: BodyParts3D'ning "sacrum" fayli dum suyagini ham o'z ichiga oladi, shuning uchun dumg'aza va dum suyagi NIH 3D 3DPX-016830 (CC BY 4.0) juftligidan olinadi va BodyParts3D sacrum'iga ICP bilan moslanadi (`align-to-reference.mjs`, simmetrik xato 4,04 mm, masshtab 1,061). Seed 119 struktura, model 202 mesh. Eshitish suyakchalari: tijoratga ruxsat beruvchi manba topilmadi — qo'shilmadi (2026-12-14) |
| ADR-061 | Pastki muchalar, bosh skeleti, umurtqa pog'onasi va ko'krak qafasi testlari `skeleton` modeliga ulandi: "3D'da top" savollari faqat shu modelda mesh'i bor suyaklar uchun beriladi, model o'rnatilmagan serverda faqat matnli savollar qoladi (2026-12-14) |
| ADR-062 | Mushak tizimi, 1-qadam: yuqori muchaning 48 mushagi (`backend/seeds/verified/muscles_draft.csv`, nomlar qoralama), `muscular` tizimi; seed CSV'larida ixtiyoriy `system` ustuni, API'da `system` maydoni. Yangi `musculoskeletal` modeli = skelet + mushaklar (BodyParts3D, 298 mesh, LOD0 8,6 MB — SRS chegarasi 15 MB ichida; lokal, git'ga kirmaydi — ADR-027); kirgan foydalanuvchi uchun standart, bo'lmasa `skeleton`, keyin demo. Saytda mushaklar alohida rangda, "Suyaklar/Mushaklar" qatlam tugmalari. Testlar tizim bo'yicha ajratildi, yangi "Yuqori muchalar mushaklari" testi. BodyParts3D'da kurakning keng mushagi (latissimus dorsi) yo'q; kalta bukuvchi mushak fayllari tomoni teskari nomlangan — geometriya bo'yicha tuzatildi (2026-12-14) |
| ADR-063 | Mushak tizimi, 2-qadam: pastki muchaning 48 mushagi (jami 96 mushak, 215 tuzilma). `musculoskeletal` modeli v2 (394 mesh, LOD0 11,2 MB; versiya brauzer keshi uchun oshirildi). Kichik yaqinlashtiruvchi mushak katta yaqinlashtiruvchining qismi sifatida; oyoq panjasining chuvalchangsimon va tovon suyaklararo mushaklari bittadan tuzilma. BodyParts3D'da tovonning orqa suyaklararo mushaklari va barmoqlarning kalta yozuvchisi (extensor digitorum brevis) yo'q. Yangi "Pastki muchalar mushaklari" testi (2026-12-14) |
| ADR-064 | Kod ochiq: GNU AGPL-3.0 (`LICENSE`), public GitHub repo `medatlas-3d`. 3D modellar, .env va sinov bazalari repoga kirmaydi (2026-12-14) |
| ADR-065 | Bosqichli yuklash: LOD0 4 MB dan katta bo'lsa, sayt avval LOD1 ni ko'rsatadi, LOD0 ni orqa fonda yuklab, React transition bilan almashtiradi (kamera joyida qoladi). Brauzer "Save-Data" so'rasa, faqat LOD1. 3D atlas va "3D'da top" savollarida (2026-12-15) |
| ADR-066 | Mushak tizimi, 3-qadam: tana (14) va bosh-bo'yin (27) mushaklari, jami 137 mushak, 256 tuzilma; yangi sohalar `trunk`, `head_neck`, 5 ta guruh, 2 ta yangi test. Diafragma — juft bo'lmagan yagona mesh; qovurg'alararo mushaklar BodyParts3D'da ikki tomon uchun bitta nom bilan, tomoni geometriya bo'yicha ajratiladi; umurtqa yonidagi mushaklar ustun bo'yicha birlashtirildi. LOD0 15 MB chegarasiga sig'ishi uchun har bir mesh 12 000 uchburchakdan oshsa soddalashtiriladi (`--lod0-max-triangles`; kurak, g'alvirsimon va bir necha bosh suyagi ham biroz soddalashdi); `musculoskeletal` v3: 475 mesh, LOD0 14,4 MB, LOD1 9,1 MB. BodyParts3D'da yo'q: chaynov va mimika mushaklari, qorinning to'g'ri, ichki qiyshiq va ko'ndalang mushaklari, belning kvadrat mushagi, ko'p bo'lakli mushak, orqa chiqaruvchi mushak (levator ani), bo'yinning uzun mushagi. Model chegaraga yaqin: keyingi tizimlar (a'zolar, tomirlar, nervlar) alohida model fayllari bo'ladi (2026-12-15) |
| ADR-067 | Suyak belgilari: 24 ta (yuqori mucha 9, pastki mucha 12, bosh va umurtqa 3), `backend/seeds/verified/landmarks_draft.csv`, alohida `landmark` tizimi (suyak testlariga aralashmaydi; model qaysi tizimga tegishli ekanini belgilamaydi). BodyParts3D'da belgilar mesh sifatida yo'q, shuning uchun pipeline (`src/landmarks.mjs`) har birini suyak geometriyasidan qoida bo'yicha hisoblaydi (yo'nalish bo'yicha eng chekka nuqta, kerak bo'lsa suyakning yuqori/pastki qismida) va 6 mm sariq shar-mesh qo'shadi: tanlash, ajratish, "3D'da top" o'zgarishsiz ishlaydi, bazaga yangi jadval kerak emas. Nuqtalar taxminiy — nomlar bilan birga ekspert tekshiruvi kerak. `skeleton` v2 va `musculoskeletal` v4 belgilar bilan; saytda "Belgilar" qatlami, rentgen rejimida ham ko'rinadi; yangi "Suyak belgilari" testi skelet modelida (2026-12-15) |
| ADR-068 | Ichki a'zolar: 25 ta (ko'krak qafasi 5, qorin bo'shlig'i 15, chanoq bo'shlig'i 4, bosh va bo'yin 1), `backend/seeds/verified/organs_draft.csv`, yangi `visceral` tizimi va `abdomen`, `pelvis` sohalari. BodyParts3D is-a ro'yxatida ba'zi a'zolar faqat qismlar bilan berilgan: yurak — kameralar devori, jigar — Couinaud segmentlari, och va yonbosh ichak — ko'p bo'laklar; `scripts/make-bp3d-organ-mapping.mjs` ularni bitta mesh qiladi (juft a'zolar tomoni OBJ markazi bo'yicha tekshiriladi). Model `viscera` v1 = skelet + a'zolar (232 mesh, LOD0 4,4 MB), faqat lokal (ADR-027). BodyParts3D 4.0 da o'pka to'qimasi, butun miya (faqat pushtalar), sigmasimon ichak, ko'r ichak, jigar va qalqonsimon bez yaxlit holda yo'q; ayol jinsiy a'zolari yo'q. Saytda "A'zolar" qatlami va alohida rang; "Ichki a'zolar" testi. Nomlar qoralama — ekspert tekshiruvi kerak (2026-12-16) |
| ADR-069 | Qon tomirlar: 52 ta (30 arteriya, 22 vena; ko'krak qafasi 10, bosh va bo'yin 5, yuqori mucha 10, qorin 12, chanoq 6, pastki mucha 9), `backend/seeds/verified/vessels_draft.csv`, yangi `vascular` tizimi. Arteriya yoki vena ekani kod prefiksidan (`artery.*`, `vein.*`) olinadi: arteriyalar qizil, venalar ko'k. Mapping `scripts/make-bp3d-vessel-mapping.mjs` (a'zolar bilan umumiy `runMapping`); juft tomirlar tomoni OBJ markazi bo'yicha tekshirilgan. Tomirlar alohida model emas: `viscera` v2 = skelet + a'zolar + tomirlar (319 mesh, LOD0 6,8 MB), qatlamlar bilan alohida ko'rsatiladi. Yo'q: tashqi uyqu va tashqi bo'yinturuq tomirlari, son chuqur arteriyasi, kichik boldir arteriyasi (BodyParts3D'da yaxlit nom bilan topilmadi). "Qon tomirlar" testi. Nomlar qoralama — ekspert tekshiruvi kerak (2026-12-16) |
| ADR-070 | Takrorlash (spaced repetition), Leitner usuli: istalgan testda xato javob berilgan savol 1-qutiga tushadi va darhol takrorlashga chiqadi; to'g'ri javob uni bir quti yuqoriga ko'taradi (keyingi takrorlash 1, 3, 7, 14 kundan keyin), 5-qutida to'g'ri javob kartani yopadi; xato javob istalgan qutidan 1-qutiga qaytaradi. Javobsiz savollar kartani o'zgartirmaydi; qisman ball (multi, match) xato hisoblanadi. Jadval `review_cards` (migratsiya 0006), API `GET/POST /quiz/review`; takrorlash urinishi yashirin `review` testiga tegishli (ro'yxatda yo'q, birinchi ishlatilganda yaratiladi), vaqt chegarasi yo'q, bir martada 20 tagacha savol, javob va yakunlash oddiy urinish endpointlari orqali. "3D'da top" savolining modeli kartada saqlanadi (`attempt_questions.model_code`). Kartalar eksportga kiradi va hisob o'chirilganda o'chadi. Panel testlar sahifasida va kabinetda (statistika ostida) ko'rsatiladi. Interval qiymatlari klassik Leitner sxemasiga asoslangan dastlabki tanlov, pilotda tekshirilmagan (2026-12-18) |

## 1-hafta: qolgan vazifalar

| #   | Vazifa                                                                                                       | Mas'ul                 | Holat                                                                                     |
| --- | ------------------------------------------------------------------------------------------------------------ | ---------------------- | ----------------------------------------------------------------------------------------- |
| 1   | DBCLS'ga yozma so'rov (Release 4.0 fayllari CC BY 4.0 ostidami?) + ToS PDF'ni o'qish + sahifalarni arxivlash | Foydalanuvchi / Claude | ⏳ xat qoralamasi tayyor: `docs/licenses/dbcls_inquiry_draft.md` (yuborilmagan)            |
| 2   | BodyParts3D OBJ fayllarini yuklab olish va ko'rish                                                           | Claude                 | ✅ yuklab olindi va konvertatsiya qilindi (2026-12-10); sifatni mutaxassis ko'rishi kerak |
| 3   | CSV'ni anatomiya ekspertiga topshirish (uz nomlari)                                                          | Foydalanuvchi          | ⏳ ekspert fayli tayyor: `docs/content_review/` (119 nom, hammasi qoralama)                |
| 4   | Raqobatchilar matritsasini rasmiy saytlar orqali tekshirish                                                  | Claude + foydalanuvchi | ⏳                                                                                        |
| 5   | 5+ talaba va 2+ o'qituvchi bilan intervyu                                                                    | Foydalanuvchi          | ⏳                                                                                        |
| 6   | Huquqshunos konsultatsiyasi                                                                                  | Foydalanuvchi          | ⏳                                                                                        |
| 7   | "MedAtlas" nomi / domen tekshiruvi                                                                           | Foydalanuvchi          | ⏳                                                                                        |
| 8   | Ishlab chiqish muhiti: Node 26, uv 0.12, Python 3.12, WSL 2, Docker 29.8                                     | Foydalanuvchi          | ✅                                                                                        |
| 9   | GitHub repository (private)                                                                                  | Foydalanuvchi          | ⏳                                                                                        |

## Ochiq savollar / xavflar

- BodyParts3D README'dagi litsenziya havolasi eski CC BY-SA 2.1 JP sahifasiga olib boradi — ziddiyat.
- Yuklab olinadigan OBJ fayllar faqat "99% polygon reduction" — mayda suyaklar uchun sifat yetarlimi?
- `Os coxae` BodyParts3D'da bitta mesh yoki ilium/ischium/pubis bo'laklari sifatida berilganmi — parts list orqali tekshiriladi.
- S3-mos xotira — Phase 11 ga qoldirildi (ADR-050); hozir model fayllari Nginx'dan.
- Email: SMTP qo'llab-quvvatlanadi; qaysi tranzaksion pochta provayderi va domen tasdig'i (SPF/DKIM) — foydalanuvchida.
- Server provayderi, domen, resurslar hajmi — foydalanuvchida; runbookdagi 2 vCPU / 4 GB faqat taxmin.
- ~~BodyParts3D birliklari va o'qlari~~ — tasdiqlandi: mm, +Z yuqori, −Y old, −X o'ng (2026-12-10).
- BodyParts3D modeli (`frontend/public/models/upper_limb/`) litsenziya tekshiruvi yopilguncha git'ga kiritilmaydi (ADR-027); `/explorer` standart holda demo modelni ochadi.
- AI tutor haqiqiy provayderlar bilan sinalmagan: Anthropic (`ant auth login` yoki `ANTHROPIC_API_KEY`) va Voyage kaliti foydalanuvchi tomonidan `.env` ga yoziladi, keyin pullik eval.
- Gray's 1918 ning O'zbekiston va boshqa life+70 mamlakatlardagi huquqiy holati — huquqshunos.
- PRD ochiq savollari: AI limitlari qiymati; MVP'da `teacher` rolini UI'da ko'rsatish; demo model tanlovi.

## Kod holati

Phase 4 skeleti, Phase 5 3D dvigateli va Phase 6 backend (auth, anatomiya va model API, frontend ulanishi) yozilgan va lokal tekshirilgan. Phase 7 AI tutor (RAG) yozilgan va oflayn provayderlar bilan tekshirilgan. Phase 8 testlar, kabinet, progress, akkaunt boshqaruvi va minimal admin yozilgan va lokal tekshirilgan. Phase 9 E2E, a11y, yuklama va xavfsizlik testlari lokal ishga tushirilgan. Phase 10 admin kontent, profil, pilot fikri, SMTP, metrikalar va production stack yozilgan; production stack lokal (self-signed TLS) sinovdan o'tgan, haqiqiy serverda emas. Phase 11 da kod o'zgarmadi, faqat startup hujjatlari va moliyaviy model qo'shildi. Phase 11 dan keyin: kirgan foydalanuvchiga haqiqiy model (ADR-058), butun skelet (ADR-059), dum suyagi (ADR-060), skelet testlarida "3D'da top" (ADR-061), yuqori va pastki mucha, tana, bosh va bo'yin mushaklari (ADR-062, ADR-063, ADR-066), suyak belgilari (ADR-067), ichki a'zolar (ADR-068), qon tomirlar (ADR-069), takrorlash tizimi (ADR-070). Kod GitHub'da ochiq (AGPL-3.0), CI ish oqimlari GitHub Actions'da ishlaydi.

- Lokal production sinovi: `.env.production` (gitignore'da) bilan `docker compose -f docker-compose.prod.yml --env-file .env.production up -d`, keyin `PROD_INSECURE_TLS=1 npx playwright test -c playwright.prod.config.ts`.

- Email development'da yuborilmaydi: havolalar backend logida `DEV EMAIL (not sent)`.
- Bu kompyuterda alohida PostgreSQL 18 o'rnatilgan va 5432-portni band qilgan; Docker'dagi DB `POSTGRES_PORT=5433` da ishlaydi.
- DB/Redis host'i `127.0.0.1` (Windows'da `localhost` → `::1` ~2 s kechikish, readiness timeout'ga tushardi).
- Ma'lum muammo: Windows'da juda uzun papka yo'lida `.venv` DLL'lari yuklanmaydi (MAX_PATH). Yechim README'da.
