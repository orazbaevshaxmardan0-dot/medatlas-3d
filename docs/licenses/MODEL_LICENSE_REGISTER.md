# MedAtlas 3D — 3D Model License Register

_Tekshiruv sanasi: 2026-12-09 · Tekshirgan: Claude (dasturiy yordamchi) · Huquqiy xulosa: **hali yo'q** (huquqshunos tasdig'i kerak)_

> Bu reestr huquqiy maslahat emas. U rasmiy sahifalardan olingan ma'lumotni qayd etadi. Tijoratda ishlatishdan oldin huquqshunos ko'rib chiqishi shart.

## Qaror qoidalari

| Holat | Qaror |
|---|---|
| Tijorat ruxsati aniq (CC BY, CC BY-SA, CC0, shartnoma) | ✅ Ishlatish mumkin (shartlarga rioya qilgan holda) |
| NonCommercial (NC) yoki NoDerivatives (ND) | ❌ Integratsiya qilinmaydi |
| Litsenziya noaniq yoki manbalar bir-biriga zid | ⏸ Aniqlangunicha ishlatilmaydi |

---

## 1. BodyParts3D (DBCLS, Yaponiya) — **MVP uchun asosiy nomzod**

| Maydon | Qiymat |
|---|---|
| Manba | https://dbarchive.biosciencedbc.jp/en/bodyparts3d/desc.html (2026-12-10: `/en/bodyparts3d/` 404 qaytaradi) |
| Yuklab olish | https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html → fayllar `https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/` |
| Litsenziya sahifasi | https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html |
| README | https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/README_e.html |
| **Joriy litsenziya** | **CC BY 4.0 International** (litsenziya sahifasi: "Last updated: 2025/02/27") |
| Oldingi litsenziya | CC BY-SA 2.1 Japan (2009–2013 relizlari va ko'plab uchinchi tomon sahifalarida hali shunday ko'rsatilgan) |
| Tijorat | Cheklov ko'rsatilmagan; derivativ yaratish va tarqatishga ruxsat berilgan |
| Majburiy atribusiya (aynan) | `BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International` |
| So'ralgan ilmiy iqtibos | Mitsuhashi N, et al. BodyParts3D: 3D structure database for anatomical concepts. *Nucleic Acids Res.* 2008. PMID 18835852 |
| ShareAlike | CC BY 4.0 da **yo'q** (eski CC BY-SA 2.1 JP da bor edi) |
| Oxirgi ma'lumot relizi | Release 4.0 (2013-06-19) |
| Format | Wavefront OBJ; `isa_BP3D_4.0_obj_99.zip` (136 MB), `partof_BP3D_4.0_obj_99.zip` (62 MB) — ikkalasi ham "99% polygon reduction" |
| Identifikatsiya | FMA ID (concept id) + element file id; `isa_parts_list_e.txt`, `partof_parts_list_e.txt` jadvallari |
| Anatomik asos | Bitta erkak tanasi (bitta shaxs asosidagi model) |
| Ekspert tekshiruvi | ⏳ Kutilmoqda |
| Performance o'lchovi | 2026-12-10: yuqori mucha (o'ng, 32 suyak) → LOD0 334 KB / 42 330 uchburchak, LOD1 203 KB / 21 890 (meshopt). Brauzerda ishlashi ko'rildi; FPS o'lchanmagan |
| OBJ sarlavhalari | 2026-12-10: arxivdagi 2234 ta OBJ'ning hech birida "BY-SA" yozuvi yo'q; sarlavhada faqat `lic.html` ga havola |

### 2026-12-10: arxiv bosh sahifasidagi rasmiy bildirishnoma
https://dbarchive.biosciencedbc.jp/index-e.html — "Important Notice on BodyParts3D License Information": yuklab olinadigan BodyParts3D ma'lumotlari **CC BY 4.0** ga yangilangan; ayrim OBJ fayllar sarlavhasida hali "CC BY-SA 2.1 Japan" yozuvi bor, lekin **amaldagi litsenziya CC BY 4.0**; eng so'nggi fayl tuzatilgan. Bu quyidagi 1–3-bandlarni katta ehtimol bilan hal qiladi (sahifani PDF qilib arxivlash kerak). 4–5-bandlar va DBCLS'ning yozma tasdig'i (tijorat foydalanishi) ochiq qoladi.

### ⚠️ Aniqlanishi kerak bo'lgan ziddiyatlar

1. README'ning License bo'limi CC BY 4.0 deb yozadi, lekin havola **CC BY-SA 2.1 JP** sahifasiga olib boradi. `lic.html` esa to'g'ri CC BY 4.0 sahifasiga havola beradi. Bu eskirgan havola bo'lishi ehtimoli yuqori, ammo **tasdiqlanmagan**.
2. Sahifalarda CC BY 4.0 barcha eski relizlarga (shu jumladan Release 4.0 OBJ fayllariga) tatbiq etilishi aniq yozilmagan.
3. OBJ fayllari ichidagi izohlarda eski litsenziya matni bo'lishi mumkin (uchinchi tomon manbalarida shunday qayd etilgan).
4. Litsenziya sahifasida "litsenziya bilan qamrab olinmagan qismlar uchun litsenziardan ruxsat so'rang" degan band bor — qaysi qismlar ekani ko'rsatilmagan.
5. Terms of Service PDF (https://dbarchive.biosciencedbc.jp/files/nbdc_riyou_kiyaku_en.pdf) hali o'qilmagan.

### Choralar
- [ ] Ikkala sahifani sanasi bilan PDF qilib arxivlash (`docs/licenses/evidence/`).
- [ ] Terms of Service PDF'ni o'qish.
- [ ] DBCLS'ga yozma so'rov: "Release 4.0 OBJ fayllari tijorat maqsadida CC BY 4.0 ostida ishlatilishi mumkinmi?" — javobni saqlash.
- [ ] Huquqshunos xulosasi.
- [ ] 99% reduksiyali fayllarning anatomik sifati qo'l va oyoq suyaklari (ayniqsa kaft usti/tovon suyaklari, falangalar) uchun yetarlimi — ekspert bilan ko'rish.

---

## 2. Z-Anatomy — **ikkilamchi; ehtiyotkorlik bilan**

| Maydon | Qiymat |
|---|---|
| Manba | https://github.com/Z-Anatomy/Models-of-human-anatomy, https://github.com/Z-Anatomy/The-blend |
| Litsenziya | CC BY-SA 4.0 International (kod va kontent) |
| Tijorat | Ruxsat, lekin **ShareAlike** — derivativ modellar ham CC BY-SA 4.0 da tarqatilishi kerak |
| Asos | BodyParts3D (README'da hali "CC-BY-SA 2.1 Japan" deb ko'rsatilgan), ta'riflar Wikipedia'ga tayanadi (CC BY-SA) |
| Mualliflar | Gauthier Kervyn (dizayn, 3D, anatomiya), Marcin Zielinski (Python skriptlari) |
| ❌ Muammoli qism | Ba'zi uchinchi tomon kirishlari boshqa shartlarda, masalan ichki quloq modeli **CC BY-NC-SA 4.0** (NonCommercial) |
| Format | Blender (.blend) |
| Ekspert tekshiruvi | ⏳ |

**Qaror:** MVP'da Z-Anatomy modellari to'g'ridan-to'g'ri ishlatilmaydi. Sabablari: ShareAlike sharti va NC qismlarni ajratish xavfi. Ma'lumotnoma (reference) sifatida yoki BodyParts3D'da yetishmaydigan qism uchun, har bir obyektning kelib chiqishi alohida tekshirilgandan keyingina ishlatilishi mumkin.

---

## 3. Open Anatomy Project (SPL / Harvard atlaslari) — **MVP'da ishlatilmaydi**

| Maydon | Qiymat |
|---|---|
| Manba | https://openanatomy.org/ |
| Litsenziya | "3D Slicer License, section B" (masalan, SPL/NAC Brain Atlas, Head and Neck atlas) |
| Tijorat | ⏸ **Aniqlanmagan** — atlas ma'lumotlari uchun section B matni o'qilmagan |
| Qamrov | Asosan MRI/KT segmentatsiyasi (miya, bosh-bo'yin, qorin, tizza, jigar) |
| Izoh | 3D Slicer litsenziyasi Brigham and Women's Hospital yoki Slicer jamoasining mahsulotni qo'llab-quvvatlashini nazarda tutishni ruxsatsiz taqiqlaydi |

**Qaror:** Skelet MVP'si uchun kerak emas. Asab tizimi bosqichida qayta ko'rib chiqiladi.

---

## 4. NIH 3D — "Sacrum+Coccyx_Human Skeleton" (3DPX-016830) — **dumg'aza va dum suyagi uchun ishlatilmoqda**

_Tekshirildi: 2026-12-14, NIH 3D API yozuvi orqali (Claude). Huquqshunos xulosasi: hali yo'q._

| Maydon | Qiymat |
|---|---|
| Manba | https://3d.nih.gov/entries/3DPX-016830 (v3, nashr 2026-10-08) |
| Muallif | "My Segmenter" (NIH 3D'dagi muallif nomi) |
| **Litsenziya** | **CC BY 4.0** (yozuvda: `commercial_use: true`, `attribution_required: true`) |
| Asos | KT (Computed Tomography), Homo sapiens; bemor ma'lumoti platformaga kirmaydi — faqat tayyor mesh |
| Ishlatilgan fayllar | `mysegmenter_coccyx_-nih3d.obj` (7 496 uchburchak), `mysegmenter_sacrum-nih3d.obj` (173 748) — `assets-pipeline/source/nih3d/3DPX-016830/` (git'ga kirmaydi) |
| Nima uchun | BodyParts3D'da dum suyagi alohida yo'q: uning "sacrum" (FJ3393) fayli dum suyagini ham o'z ichiga oladi. Shuning uchun BodyParts3D sacrum'i o'rniga shu juftlik ishlatiladi |
| O'zgartirishlar | Y-up → Z-up, BodyParts3D sacrum'iga ICP bilan o'xshashlik transformatsiyasi (aylantirish + bir xil masshtab 1,061 + siljitish), simmetrik o'rtacha masofa 4,04 mm (`scripts/align-to-reference.mjs`); keyin umumiy quvur (meshopt, LOD) |
| Atribusiya (manifestda) | `sacrum and coccyx: "Sacrum+Coccyx_Human Skeleton" by My Segmenter, NIH 3D 3DPX-016830, CC BY 4.0, aligned and scaled` |
| Cheklov | Boshqa odam tanasidan: shakli va o'lchami BodyParts3D skeletiga to'liq mos emas; joylashuvi taxminan (≈4 mm). Ekspert ko'rib chiqishi kerak |
| Ekspert tekshiruvi | ⏳ Kutilmoqda |

### Eshitish suyakchalari (malleus, incus, stapes)
2026-12-14: BodyParts3D'da ham, NIH 3D qidiruvida ham tijoratga ruxsat beruvchi alohida model topilmadi. Topilgan boshqa nomzodlar NC/ND (❌) yoki CC BY-SA (huquqshunos qarori kerak). Platformaga qo'shilmagan.

---

## Platformadagi "Attributions" sahifasi (qoralama)

```
3D anatomical models are derived from BodyParts3D,
© The Database Center for Life Science licensed under CC Attribution 4.0 International.
Mitsuhashi N, et al. Nucleic Acids Res. 2008. PMID 18835852.
Models were modified by MedAtlas 3D (cleanup, mesh decimation, LOD, compression).
Sacrum and coccyx: "Sacrum+Coccyx_Human Skeleton" by My Segmenter, NIH 3D (3DPX-016830),
licensed under CC BY 4.0; aligned and scaled to the BodyParts3D skeleton by MedAtlas 3D.
```

CC BY 4.0 o'zgartirishlar qilinganini ko'rsatishni talab qiladi — shuning uchun oxirgi qator qo'shildi.

## Manbalar
- https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html
- https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/README_e.html
- https://github.com/Z-Anatomy/Models-of-human-anatomy
- https://github.com/Z-Anatomy/The-blend
- https://openanatomy.org/atlas-pages/atlas-spl-nac-brain.html
- https://slicer.readthedocs.io/en/5.6/user_guide/about.html
- https://3d.nih.gov/entries/3DPX-016830
