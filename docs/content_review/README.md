# Anatomik nomlarni ekspert tekshiruvi

_Tayyorlangan: 2026-12-14. Hech bir nom hali tasdiqlanmagan: hammasi `draft`._

Platformadagi 119 ta suyak, 137 ta mushak, 24 ta suyak belgisi, 25 ta ichki a'zo va 52 ta qon tomir nomi (lotincha, inglizcha, o'zbekcha) qoralama holatida. Saytda ular
"Qoralama — mutaxassis tekshirmagan" belgisi bilan chiqadi. Testlardagi savollar ham shu nomlardan
yasalgan va "Tekshirilmagan savol" deb belgilangan. Nomni faqat anatomiya eksperti tasdiqlay oladi
(PRD US-802/803: muallif o'z matnini tasdiqlamaydi).

## Ekspertga beriladigan fayl

[`anatomy_names_review.csv`](anatomy_names_review.csv) — Excel'da ochiladi (UTF-8).

| Ustun | Kim to'ldiradi |
|---|---|
| `kod` … `holat` | Tayyor (seed'dan), o'zgartirilmaydi |
| `eslatma` | Biz: shubhali yoki yangi qo'shilgan nomlar (13 ta) |
| `ekspert_lotincha_togri` | Ekspert: `ha` yoki `yo'q` |
| `ekspert_ozbekcha_taklif` | Ekspert: to'g'ri o'zbekcha atama (qoralama to'g'ri bo'lsa bo'sh qoladi) |
| `ekspert_izoh`, `ekspert_ismi`, `sana` | Ekspert |

Eslatma ustunida alohida ko'rilishi so'ralganlar: vomer ("Dimog' suyagi"), processus xiphoideus
("Xanjarsimon o'simta"), concha nasalis inferior, to'sh suyagi qismlari, atlas/axis nomlanishi,
dumg'aza va dum suyagi (bu ikkisining 3D modeli boshqa manbadan, NIH 3D 3DPX-016830, olingan va
BodyParts3D skeletiga moslangan — joylashuvini ham ko'rish kerak).

Faylni qayta yaratish: [`make_review_sheet.py`](make_review_sheet.py) (seed CSV'dan).

## Javob kelgach

1. Ekspert to'ldirgan faylni `docs/content_review/` ga sanasi bilan saqlang
   (masalan `anatomy_names_review_2027-01-15_<familiya>.csv`).
2. Tuzatishlar `backend/seeds/verified/limb_bones_draft.csv` ga kiritiladi (`uz_name_draft`,
   kerak bo'lsa `latin_name`). Seed qayta ishga tushirilganda tasdiqlangan tarjima `draft` ga
   qaytarilmaydi (loader shunday yozilgan).
3. Tasdiqlashni ilovaning o'zida `content_reviewer` roli bilan qiling (admin → kontent):
   holat `draft → in_review → approved`. Ekspertga `content_reviewer` rolini admin beradi.
   Shunda kim va qachon tasdiqlagani audit jurnalida qoladi.
4. Savollar banki nomlardan qayta yasaladi (`python -m app.seeds`); `draft` savollar avtomatik
   yangilanadi, reviewer ko'rib chiqqan savollarga tegilmaydi.

## Ochiq

- [ ] Ekspert tanlash va unga fayl yuborish — foydalanuvchida.
- [ ] Ekspert xulosasini seed'ga kiritish va ilovada tasdiqlash.
