# MedAtlas 3D

AI yordamidagi virtual tibbiy anatomiya laboratoriyasi: interaktiv 3D modellar, manbaga asoslangan AI ustoz va testlar. O'zbek va ingliz tillarida.

> **Faqat ta'lim maqsadida.** Platforma tashxis qo'ymaydi, davolash tavsiya qilmaydi va bemor ma'lumotlarini yig'maydi.

Loyiha holati va qarorlar: [PROJECT_STATUS.md](PROJECT_STATUS.md). Hujjatlar: [docs/](docs/).

## Tuzilma

```
backend/            FastAPI (Python 3.12, uv) — modulli monolit
  app/core/         config, logging, middleware, xatolar (RFC 9457), DB
  app/modules/      domen modullari: system, auth, users, anatomy, models3d, ai, quiz, progress, feedback, admin, audit
  alembic/          migratsiyalar
  tests/            pytest
frontend/           React 19 + TypeScript + Vite + Tailwind 4
  src/app/          router, layout
  src/components/   UI komponentlar (shadcn/ui uslubi)
  src/lib/          api client, i18n, mavzu (theme)
  src/locales/      uz / en tarjimalar
  src/pages/        sahifalar
  src/features/explorer/  3D Atlas (R3F sahna, ro'yxat, info panel, store)
  src/features/      auth, tutor, quiz, dashboard, account, admin
  public/models/    demo model (GLB + manifest)
  e2e/, e2e-prod/   Playwright: dev E2E va production smoke
assets-pipeline/    OBJ → GLB, meshopt, LOD, validator (Node)
deploy/             Nginx (TLS, CSP), Prometheus qoidalari, deploy/backup/restore skriptlari
docs/               discovery, PRD, SRS, OpenAPI, DB sxemasi, dizayn, deploy runbook, pilot rejasi,
                    startup hujjatlari (docs/startup), moliyaviy model (docs/finance),
                    nomlarni ekspert tekshiruvi (docs/content_review), litsenziyalar (docs/licenses)
docker-compose.yml       PostgreSQL+pgvector, Redis (faqat dev)
docker-compose.prod.yml  production stack (bitta server)
.github/workflows/  CI (backend, frontend, E2E, xavfsizlik) va CD (deploy.yml)
```

## Talablar

| Vosita         | Versiya                  | Tekshirish       |
| -------------- | ------------------------ | ---------------- |
| Git            | istalgan                 | `git --version`  |
| Python         | 3.12 (uv o'zi o'rnatadi) | `uv python list` |
| uv             | 0.5+                     | `uv --version`   |
| Node.js        | 20.19+ yoki 22.12+       | `node -v`        |
| Docker Desktop | WSL 2 bilan              | `docker info`    |

Windows'da Docker Desktop **WSL 2** talab qiladi. Agar `docker info` xato bersa, PowerShell'ni **administrator** sifatida ochib quyidagini bajaring va kompyuterni qayta yoqing:

```powershell
wsl --install
```

## 1. Muhit o'zgaruvchilari

```powershell
Copy-Item .env.example .env
```

`.env` faylida kamida `POSTGRES_PASSWORD` va `JWT_SECRET` qiymatlarini to'ldiring. Agar kompyuterda PostgreSQL alohida o'rnatilgan bo'lsa (5432 band), `POSTGRES_PORT=5433` qiling. Tasodifiy maxfiy kalit yaratish:

```powershell
uv run --no-project python -c "import secrets; print(secrets.token_urlsafe(48))"
```

`.env` git'ga tushmaydi (`.gitignore`). Maxfiy kalitlarni kodga yozmang.

## 2. Infratuzilma (PostgreSQL, Redis)

```powershell
docker compose up -d
```

```powershell
docker compose ps
```

Ikkala servis `healthy` holatida bo'lishi kerak.

> Host sifatida `localhost` emas, `127.0.0.1` ishlatiladi: Windows'da `localhost` avval IPv6 (`::1`) ga urinadi va ulanish ~2 s kechikadi.

## 3. Backend

```powershell
cd backend
```

```powershell
uv sync
```

```powershell
uv run alembic upgrade head
```

Ma'lumotnoma ma'lumotlarini yuklash (63 suyak, uz/en nomlar — **qoralama**, mutaxassis tekshirmagan; `frontend/public/models` dagi modellar). Qayta ishga tushirish xavfsiz (idempotent):

```powershell
uv run python -m app.seeds
```

Seed savollar bankini ham tuzadi (201 ta avtomatik savol, `draft` — ekspert tasdiqlashi kerak) va 4 ta test.

Birinchi admin yoki reviewer (hisob avval ro'yxatdan o'tgan bo'lishi kerak):

```powershell
uv run python -m app.modules.users.grant you@example.com admin
```

O'chirilgan hisoblarni 30 kundan keyin to'liq tozalash (kuniga bir marta ishga tushiring):

```powershell
uv run python -m app.modules.users.purge
```

```powershell
uv run uvicorn app.main:app --reload --port 8000
```

- Liveness: http://localhost:8000/api/v1/health → `{"status":"ok"}`
- Readiness: http://localhost:8000/api/v1/ready → DB va Redis ishlasa 200, aks holda 503
- API hujjatlari (faqat dev): http://localhost:8000/api/v1/docs

Tekshiruvlar (integratsion testlar Docker'dagi PostgreSQL va Redis bilan ishlaydi; ular `<POSTGRES_DB>_test` alohida bazasini yaratadi va har safar migratsiya + seed qiladi):

```powershell
docker compose up -d db redis
```

```powershell
$env:REQUIRE_INTEGRATION = "1"; uv run pytest
```

`REQUIRE_INTEGRATION` bo'lmasa va DB ishlamasa, integratsion testlar o'tkazib yuboriladi (skip).

### AI tutor bilim bazasi (Phase 7)

Manba: _Gray's Anatomy_ (1918, 20-nashr), AQShda jamoat mulki — qoʻl-oyoq suyaklari boʻlimlari. Batafsil: [knowledge-base/README.md](knowledge-base/README.md). Ajratilgan matn (`knowledge-base/grays1918/*.md`) repoda bor; uni bazaga yuklash (seed'dan keyin; qayta ishga tushirish xavfsiz):

```powershell
uv run python -m app.knowledge.ingest
```

`.env` da `EMBEDDING_PROVIDER=fake` boʻlsa kalitsiz ishlaydi (sifat past, faqat sinov uchun). Haqiqiy rejim: `LLM_PROVIDER=anthropic`, `EMBEDDING_PROVIDER=voyage` va `EMBEDDING_API_KEY` ni `.env` ga oʻzingiz yozing; Anthropic uchun `ant auth login` (yoki `ANTHROPIC_API_KEY`). Embedding provayderi oʻzgarsa ingest qayta ishga tushiriladi (oʻzi aniqlaydi).

Baholash toʻplami (58 savol; haqiqiy provayderlarda har ishga tushirish pullik, ~58 LLM soʻrovi):

```powershell
uv run python -m tests.ai_eval.run_eval --out eval.json
```

Development'da email yuborilmaydi: tasdiqlash va parol tiklash havolalari backend logiga `DEV EMAIL (not sent)` bilan chiqadi.

```powershell
uv run ruff check . ; uv run ruff format --check . ; uv run mypy app
```

> **Uzun yo'l muammosi (Windows).** Agar loyiha papkasining yo'li juda uzun bo'lsa, `uv run` paytida `DLL load failed ... слишком большую длину` yoki `filename too long` xatosi chiqishi mumkin (260 belgili MAX_PATH chegarasi). Yechim: loyihani qisqa yo'lga ko'chiring (masalan, `C:\dev\medatlas`) yoki virtual muhitni qisqa yo'lga qo'ying:
>
> ```powershell
> $env:UV_PROJECT_ENVIRONMENT = "C:\venvs\medatlas"
> ```

## 4. Frontend

```powershell
cd frontend
```

```powershell
npm install
```

```powershell
npm run dev
```

http://localhost:5173 ochiladi. `/explorer` — 3D Atlas (hozircha **sxematik demo model**), `/status` — backend holati. Kirgandan keyin: `/app` — kabinet, `/app/quiz` — testlar va xato javoblarni takrorlash, `/app/settings` — maʼlumotlarni eksport qilish va hisobni o'chirish, `/admin` — kontent tekshiruvi (`content_reviewer` yoki `admin` roli).

Tekshiruvlar:

```powershell
npm run lint ; npm run typecheck ; npm test ; npm run build
```

## 4a. E2E, a11y, yuklama va xavfsizlik testlari (Phase 9)

E2E testlar (Playwright + axe-core) o'zining backend'ini **:8001** da va Vite'ni **:5174** da ishga tushiradi. Ular `<POSTGRES_DB>_e2e` alohida bazasini har safar qaytadan yaratadi va soxta AI provayderlaridan foydalanadi (kalit kerak emas, pullik so'rov yo'q). Sizning :8000/:5173 serverlaringiz va ma'lumotlaringizga tegmaydi. Avval Docker'da `db` va `redis` ishlab turishi kerak.

Brauzerlarni bir marta o'rnatish:

```powershell
cd frontend
```

```powershell
npx playwright install chromium firefox webkit
```

Hammasi (Chromium — to'liq; Firefox, WebKit, 768px planshet — `@smoke`):

```powershell
npm run e2e
```

Faqat Chromium:

```powershell
npm run e2e -- --project=chromium
```

Yuklama testi (NFR-03, k6 Docker'da). Avval E2E backend'ini alohida oynada, production'dagidek bir nechta worker bilan ishga tushiring (`backend` papkasida). Yuklama testi 50 ta akkaunt yaratadi, shuning uchun auth limiti faqat shu muhitda oshiriladi:

```powershell
$env:APP_ENV="test"; $env:POSTGRES_DB="medatlas_e2e"; $env:LLM_PROVIDER="fake"; $env:EMBEDDING_PROVIDER="fake"; $env:EMAIL_PROVIDER="file"; $env:REDIS_URL="redis://127.0.0.1:6379/1"; $env:AUTH_COOKIE_SECURE="false"; $env:AUTH_RATE_LIMIT_PER_MINUTE="1000"; uv run python -m tests.e2e_server --port 8001 --workers 4
```

Keyin ildiz papkada:

```powershell
Get-Content loadtest/api.js | docker run --rm -i -e API=http://host.docker.internal:8001/api/v1 grafana/k6 run -
```

Xavfsizlik: maxfiy kalitlar skani (gitleaks) va bog'liqliklar auditi:

```powershell
docker run --rm -v "${PWD}:/repo" ghcr.io/gitleaks/gitleaks:latest dir /repo --config /repo/.gitleaks.toml --redact
```

```powershell
cd frontend; npm audit; cd ..
```

```powershell
cd backend; uv export --locked --no-dev --no-hashes --format requirements-txt -o req.txt; uvx pip-audit -r req.txt --disable-pip --no-deps; Remove-Item req.txt; cd ..
```

US → SRS → test bog'lanishlari: [docs/testing/traceability.md](docs/testing/traceability.md).

## 4b. Production (Phase 10)

Serverga joylash bo'yicha to'liq qo'llanma: [docs/deploy/runbook.md](docs/deploy/runbook.md). Pilot rejasi: [docs/pilot/pilot-plan.md](docs/pilot/pilot-plan.md).

Production stack'ni lokal kompyuterda sinash mumkin: self-signed TLS, `https://localhost:8443`. Buning uchun `.env.production` kerak (gitignore'da). Uni `.env.production.example` asosida yarating.

Lokal sinov uchun `.env.production` qiymatlari:

- `DOMAIN=localhost`;
- `APP_PUBLIC_URL` va `APP_CORS_ORIGINS`: `https://localhost:8443`;
- `HTTP_PORT=8080`, `HTTPS_PORT=8443`.

Production validatori ikki narsani talab qiladi: haqiqiy AI provayderlar va SMTP. Lokal sinovda AI kalitlari o'rniga placeholder qo'ysangiz bo'ladi: AI javoblari xato beradi, qolgan qismi ishlaydi. `SMTP_HOST` ham mavjud bo'lmagan host bo'lishi mumkin: email yuborilmaydi, ro'yxatdan o'tish buzilmaydi.

```powershell
docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build
docker compose -f docker-compose.prod.yml --env-file .env.production run --rm backend python -m app.seeds
cd frontend
$env:PROD_INSECURE_TLS="1"; npx playwright test -c playwright.prod.config.ts
```

Monitoring: `docker compose ... --profile monitoring up -d prometheus`, so'ng `http://127.0.0.1:9090/alerts`. `/metrics` faqat ichki tarmoqda.

To'xtatish (`-v` ma'lumotlarni ham o'chiradi):

```powershell
docker compose -f docker-compose.prod.yml --env-file .env.production --profile monitoring down
```

## 4c. Startup hujjatlari (Phase 11)

Biznes-reja, GTM, universitet hamkorligi va investor taqdimoti [docs/startup/](docs/startup/) papkasida. Moliyaviy model: [docs/finance/financial_model.xlsx](docs/finance/financial_model.xlsx). Kirish qiymatlari faqat `Farazlar` varag'ida o'zgartiriladi. Faktlar va farazlar reestri: [docs/startup/sources.md](docs/startup/sources.md).

## 5. 3D modellar (assets-pipeline)

Batafsil: [assets-pipeline/README.md](assets-pipeline/README.md).

```powershell
cd assets-pipeline
```

```powershell
npm install ; npm test ; npm run build:demo
```

## Konvensiyalar

- API: `/api/v1`, xatolar `application/problem+json` (RFC 9457), har javobda `X-Request-ID`.
- Loglar JSON formatda; parol, token va AI xabar matni loglanmaydi.
- O'zbek matnida `ʻ` (U+02BB) va `ʼ` (U+02BC) ishlatiladi (`oʻ`, `gʻ`, `taʼlim`). Test buni tekshiradi.
- Demo ma'lumotlar (`backend/seeds/demo`) va tekshirilgan ilmiy ma'lumotlar (`backend/seeds/verified`) alohida saqlanadi.
- 3D modellar faqat tijoriy foydalanishga ruxsat beruvchi litsenziya bilan: [docs/licenses/MODEL_LICENSE_REGISTER.md](docs/licenses/MODEL_LICENSE_REGISTER.md).

## Litsenziya va atributsiya

Kod litsenziyasi: [GNU AGPL-3.0](LICENSE). Kodni o'zgartirib tarmoq xizmati sifatida ishga tushirgan har kim o'zgartirilgan kodini ham shu litsenziya bilan ochishi shart. 3D modellar va anatomik ma'lumotlar o'z litsenziyasi ostida (pastda), ular kod litsenziyasiga kirmaydi; BodyParts3D va NIH 3D modellari repoda yo'q (ADR-027). Anatomik 3D modellar uchun atributsiya: _BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International_.
