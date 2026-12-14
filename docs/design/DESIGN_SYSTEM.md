# MedAtlas 3D — Design System v0.1

_2026-12-09 · Phase 3_
_Vizual canvas: https://claude.ai/artifact/FvZ6jiDDWVdWX6FgksrCBf (shaxsiy, faqat egasi koʻradi)_
_Tokenlar: [design-tokens.json](design-tokens.json) · Prototip manbalari: [prototypes/](prototypes/)_

## 1. Brend

| Element | Qaror |
|---|---|
| Nomi | MedAtlas 3D (🔍 savdo belgisi va domen tekshiruvi — Phase 1 vazifasi) |
| Slogan | Explore. Learn. Understand. |
| Logo | Yumaloq kvadrat ichida "M" monogrammasi va qiya orbita (3D aylantirishni bildiradi). Hozircha SVG eskiz; yakuniy logo dizaynerga topshiriladi |
| Xarakter | Aniq · Tinch · Oʻz tilida |
| Asosiy rejim | Dark (3D modelni ajratib koʻrsatish uchun); Light rejim — ekvivalent tokenlar bilan |

## 2. Prinsiplar
1. **Fan birinchi oʻrinda** — har bir matnda tekshiruv holati (Tasdiqlangan / Tekshiruvda / Demo) va manba koʻrinadi.
2. **Model — sahna markazi** — panellar past kontrastli; rang faqat tanlov, holat va harakat uchun.
3. **Oʻz tilida** — lotincha terminlar doim *Source Serif 4 Italic*; oʻzbek matnida `ʻ` (U+02BB) va `ʼ` (U+02BC) ishlatiladi (i18n fayllarida ham).

## 3. Ranglar (asosiylari)

| Token | Dark | Light | Ishlatilishi |
|---|---|---|---|
| bg | `#07111F` | `#F5F8FC` | Sahifa foni |
| surface | `#0B1A2E` | `#FFFFFF` | Panellar |
| surface-raised | `#12263F` | `#FFFFFF` + soya | Kartalar, bubble'lar |
| border | `#1E3A5F` / `#23406A` | `#D6E0EC` | Chegaralar |
| text | `#E8F1FA` | `#0B1A2E` | Asosiy matn |
| text-muted | `#9DB2C8` | `#4A5D75` | Ikkinchi darajali matn |
| accent | `#2DD4BF` | `#0F766E` | Tanlov, asosiy CTA (dark), havolalar |
| primary (light CTA) | — | `#0369A1` | Light rejim asosiy tugmasi |
| 3D hover | `#7DD3FC` | `#0369A1` | Mesh hover konturi |
| 3D selected | `#2DD4BF` + glow | `#0F766E` | Tanlangan mesh |
| bone | `#E9E1D3` | `#E9E1D3` | Suyak materiali |

Holat ranglari (success/warning/danger) faqat belgi (✓ ◔ ✕ ▲ ▼) bilan birga ishlatiladi — hech qachon faqat rang bilan emas.

**Kontrast (taxminiy, WCAG):** text/surface ≈ 15:1, text-muted/surface ≈ 8:1, accent/surface ≈ 9:1 (dark). `#6B819A` faqat disabled holat va katta matn uchun. Phase 4'da avtomatik tekshiruv (axe-core) bilan tasdiqlanadi.

**Grafiklar:** bitta seriyali grafiklarda faqat `accent` ishlatiladi. Ikki va undan ortiq seriyali grafiklar uchun alohida kategorial palitra kerak boʻladi: `#2DD4BF` va `#38BDF8` juftligi bir-biridan yetarlicha farq qilmaydi (validator: normal koʻrishda ΔE 12.1, talab ≥ 15).

## 4. Tipografiya

| Rol | Shrift | Oʻlcham / qator |
|---|---|---|
| Display | Plus Jakarta Sans 800 | 48/56 |
| H1 | Plus Jakarta Sans 700 | 32/40 |
| H2 | Plus Jakarta Sans 700 | 22/30 |
| Lotin termin | Source Serif 4 Italic | 20/28 (kontekstga qarab) |
| Body | Inter 400 | 16/26 |
| Small | Inter 400 | 14/22 |
| Caption / label | JetBrains Mono 500, 0.08em | 11–12 |

Barcha shriftlar SIL Open Font License ostida. Production'da Google Fonts CDN emas, **self-hosted** (`@fontsource/*` paketlari) ishlatiladi — CSP talabiga (SRS SEC-05) mos.

## 5. Layout

| Element | Qiymat |
|---|---|
| Topbar | 64 px |
| Explorer chap panel | 288 px |
| Explorer oʻng panel | 360 px |
| AI Tutor paneli | 340 px, viewport ustida suzib turadi, yigʻiladi |
| 3D toolbar | Viewport pastida markazda, 52 px |
| Kontent kengligi (Dashboard, Landing) | max 1200–1280 px |
| Breakpointlar | ≥1280 desktop (3 panel) · 768–1279 planshet (oʻng panel → pastki drawer) · <768 mobil (cheklangan rejim: roʻyxat + maʼlumot, 3D ixtiyoriy) |
| Touch target | ≥ 44 px |

## 6. Komponentlar (shadcn/ui asosida moslashtiriladi)

Button (primary / secondary / ghost / icon), Input + Search (Ctrl K), Badge (holatlar), Segmented control (til, mintaqa), Slider (shaffoflik), Tree item (koʻz belgisi bilan), Card, Stat tile, Progress bar, Toolbar, AI message + citation chip, Question navigator, Timer, Accordion (FAQ), Toast, Dialog.

## 7. Harakat

UI holatlari 150 ms, panellar 220 ms, kamera uchishi 500 ms. `prefers-reduced-motion` yoqilganda animatsiyalar oʻchiriladi va kamera darhol oʻtadi.

## 8. Ekranlar (canvas'da)

| Artboard | Holat |
|---|---|
| Brend va Design System | ✅ |
| 3D Anatomy Explorer (chap daraxt, viewport, toolbar, AI panel, maʼlumot paneli) | ✅ interaktiv (AI panel tweak orqali yoqiladi/oʻchiriladi) |
| Student Dashboard | ✅ |
| Test — "3D modelda toping" (suyaklarni bosib tanlash ishlaydi) | ✅ interaktiv |
| Landing page | ✅ |
| Login / Register, Natija sahifasi, Admin (review navbati), Light rejim ekranlari, planshet/mobil | ⏳ keyingi iteratsiya |

## 9. Cheklovlar
- Suyak illyustratsiyalari — stilizatsiyalangan **eskiz**, anatomik aniq emas. Haqiqiy koʻrinish Phase 5'da BodyParts3D modellari bilan.
- Explorer'dagi "Yelka suyagi" matni demo sifatida belgilangan; ekspert tekshiruvidan oʻtmagan.
- Dashboard raqamlari — namuna maʼlumotlar.
- Brauzerda ochib skrinshot bilan tekshirilmagan; oʻlchamlar kod boʻyicha hisoblab tekshirilgan.
