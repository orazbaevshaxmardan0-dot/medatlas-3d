# MedAtlas 3D — production server runbook

Bitta Linux server (Ubuntu 24.04 LTS yoki shunga o'xshash) uchun. Provayder tanlanmagan: istalgan VPS mos keladi.
Quyidagi resurslar faqat **taxmin**. Ular o'lchanmagan va pilot davomida tekshirilishi kerak: 2 vCPU, 4 GB RAM, 40 GB SSD.

Tuzilma: `web` (Nginx: SPA, 3D fayllar, TLS, `/api` proxy) → `backend` (FastAPI, uvicorn workerlari) → `db` (PostgreSQL + pgvector), `redis`.
Qo'shimcha servislar:

- `migrate`: har deployda Alembic;
- `purge`: kunlik ishlaydi, 30 kundan oshgan o'chirilgan hisoblarni tozalaydi;
- `backup`: kunlik `pg_dump`;
- `certbot`: TLS sertifikatini yangilaydi;
- `prometheus`: ixtiyoriy.

Tashqariga faqat 80/443 portlari ochiladi.

## 0. Siz qiladigan ishlar (hisob, to'lov, kalit)

Bu qadamlarni men siz uchun bajara olmayman:

1. **Domen** sotib oling va DNS'da `A` (ixtiyoriy `AAAA`) yozuvini server IP manziliga yo'naltiring.
2. **Server** oling (SSH kalit bilan kirish; parolli kirishni o'chiring).
3. **SMTP provayder** hisobini oching (tranzaksion pochta). Domeningizni tasdiqlang (SPF/DKIM). SMTP login va parolni oling.
4. **Anthropic** va **Voyage AI** kalitlarini oling. Ular faqat serverdagi `.env.production` fayliga yoziladi.
5. GitHub repo (ixtiyoriy CD uchun). CD sozlamasi 6-bo'limda.

## 1. Serverni tayyorlash

```sh
sudo apt update && sudo apt -y upgrade
# Docker Engine + compose plugin: https://docs.docker.com/engine/install/ubuntu/
sudo usermod -aG docker "$USER"   # keyin qayta kiring
sudo ufw allow OpenSSH && sudo ufw allow 80/tcp && sudo ufw allow 443/tcp && sudo ufw enable
sudo apt -y install unattended-upgrades
```

## 2. Kod va sozlamalar

```sh
sudo mkdir -p /opt/medatlas && sudo chown "$USER" /opt/medatlas
git clone <repo-url> /opt/medatlas && cd /opt/medatlas
cp .env.production.example .env.production && chmod 600 .env.production
nano .env.production        # barcha bo'sh qiymatlarni to'ldiring
```

Maxfiy qiymatlarni yaratish:

```sh
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Bu buyruq bilan `JWT_SECRET`, `AUDIT_IP_SALT` va `POSTGRES_PASSWORD` uchun alohida qiymat yarating.

Backend production rejimida noto'g'ri sozlama bilan **ishga tushmaydi** (config validator). Validator quyidagilarni tekshiradi:

- `fake` AI provayder;
- `console`/`file` email provayderi;
- `http://` manzillari;
- `@localhost` jo'natuvchi;
- qisqa `JWT_SECRET`.

**3D modellar.** BodyParts3D (`frontend/public/models/upper_limb`) litsenziya ko'rigi tugaguncha git'da yo'q (`.gitignore`). Serverda u bo'lmasa, faqat demo model ko'rinadi.
Ko'rikdan keyin fayllarni serverga ko'chiring (`scp -r`) yoki git'ga qo'shing.

## 3. Birinchi ishga tushirish

```sh
sh deploy/scripts/deploy.sh                           # image build, migrate, backend, web
sh deploy/scripts/init-letsencrypt.sh you@example.com # Let's Encrypt sertifikati
```

`deploy.sh` ishga tushganda `web` vaqtinchalik self-signed sertifikat yaratadi (2 kunlik). `init-letsencrypt.sh` uni haqiqiysiga almashtiradi va `certbot` yangilash servisini yoqadi.
Avval sinash uchun `LE_STAGING=1 sh deploy/scripts/init-letsencrypt.sh ...` ishlating.

Ma'lumotlarni yuklash (bir marta). U idempotent, shuning uchun qayta ishga tushirilsa, tasdiqlangan kontent ustidan yozmaydi:

```sh
c="docker compose -f docker-compose.prod.yml --env-file .env.production"
$c run --rm backend python -m app.seeds                       # tuzilmalar, modellar, savollar (draft)
$c run --rm backend python -m app.knowledge.ingest             # bilimlar bazasi (Voyage kaliti kerak)
$c run --rm backend python -m app.modules.users.grant you@example.com admin
```

`grant` faqat ro'yxatdan o'tgan va emailini tasdiqlagan foydalanuvchiga ishlaydi.

## 4. Tekshirish

```sh
curl -fsS https://$DOMAIN/api/v1/health      # {"status":"ok"}
curl -fsS https://$DOMAIN/api/v1/ready       # db + redis
curl -sI https://$DOMAIN/ | grep -i strict-transport-security
```

Brauzerda:

- ro'yxatdan o'tish → email keladi → tasdiqlash;
- `/explorer` 3D model;
- `/admin` paneli.

### Pilot: bitta tarmoqdan ko'p talaba

Universitet tarmog'ida barcha talabalar ko'pincha bitta tashqi IP (NAT) orqali chiqadi. API'ning per-IP limiti (`AUTH_RATE_LIMIT_PER_MINUTE=10`) birgalikdagi ro'yxatdan o'tish sessiyasida yetmay qolishi mumkin.

Sessiyadan oldin limitni vaqtincha oshiring, masalan:

1. `.env.production` faylida `AUTH_RATE_LIMIT_PER_MINUTE=120` qiling.
2. `$c up -d backend` bilan backendni qayta ishga tushiring.
3. Sessiyadan keyin qiymatni qaytaring.

Nginx limitlari yumshoq: auth 60/min, API 50 so'rov/s (ADR-052).

## 5. Monitoring va loglar

```sh
$c --profile monitoring up -d prometheus
ssh -L 9090:127.0.0.1:9090 user@server       # keyin http://127.0.0.1:9090/alerts
$c logs -f backend web                       # JSON loglar; IP oxirgi okteti yashirilgan
```

Ogohlantirish qoidalari `deploy/prometheus/alerts.yml` faylida: API down, 5xx > 2 %, p95 > 300 ms, AI provayder xatolari, email xatolari.
Xabar olish uchun ikki yo'l bor:

- Alertmanager qo'shing;
- tashqi uptime xizmatini `https://$DOMAIN/api/v1/ready` manziliga ulang.

`/metrics` Nginx orqali ochiq emas. Unga faqat ichki tarmoqdagi Prometheus murojaat qiladi.

## 6. Yangilash (CD)

Qo'lda yangilash:

```sh
git pull && sh deploy/scripts/deploy.sh
```

GitHub Actions orqali:

1. `v*` tegi yoki qo'lda ishga tushirish image'larni GHCR'ga yuboradi.
2. `deploy=true` bilan qo'lda ishga tushirilsa, server SSH orqali yangilanadi.
3. Kerakli secretlar `.github/workflows/deploy.yml` boshida yozilgan.
4. `production` environment uchun reviewer tasdig'ini yoqing.

GHCR package xususiy bo'lsa, serverda bir marta login qiling:

```sh
docker login ghcr.io
```

Login uchun faqat `read:packages` huquqli token ishlating.

**Orqaga qaytarish:** avvalgi tegni qayta deploy qiling. Migratsiya orqaga qaytmaydi. Agar sxema o'zgargan bo'lsa, zaxira nusxadan tiklang (7-bo'lim).

## 7. Zaxira nusxa

`backup` servisi har kuni `./backups/medatlas-<vaqt>.dump` faylini yaratadi va `BACKUP_KEEP_DAYS` kundan eskilarini o'chiradi. Nusxalarni serverdan tashqariga ham ko'chiring (masalan, boshqa joyga `rsync`). Bitta disk — bitta xavf.

Tiklash (joriy ma'lumotlarni **o'chiradi**, "RESTORE" deb tasdiqlashni so'raydi):

```sh
sh deploy/scripts/restore.sh backups/medatlas-20261214T030000Z.dump
```

Tiklashni pilotdan oldin kamida bir marta sinab ko'ring. Buni alohida test serverda yoki lokal nusxada qiling.

## 8. Xavfsizlik eslatmalari

- `.env.production` faqat serverda turadi (`chmod 600`). Git'ga yoki chatga yozilmaydi.
- Kalit sizib chiqsa:
  - provayder panelida kalitni almashtiring;
  - `.env.production` faylini yangilang;
  - `deploy.sh`ni qayta ishga tushiring.
  - `JWT_SECRET` almashtirilsa, barcha sessiyalar yopiladi.
- Server yangilanishlari: `unattended-upgrades`. Docker image'lar har deployda qayta yig'iladi; bazaviy image'lar xavfsizlik tuzatishlarini shu orqali oladi.
