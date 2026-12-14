# DBCLS'ga litsenziya so'rovi — QORALAMA (yuborilmagan)

_Tayyorlangan: 2026-12-14. **Hali hech kimga yuborilmagan.** Yuborishdan oldin foydalanuvchi qabul
qiluvchi manzilni va matnni tasdiqlashi kerak. Huquqshunosga ham ko'rsatish tavsiya etiladi._

**Kimga:** DBCLS / NBDC Human Database va arxiv bo'limi. Aloqa manzilini faqat rasmiy sahifadan
oling: https://dbarchive.biosciencedbc.jp/index-e.html ("Contact"). Manzilni bu yerga
taxmin qilib yozmadik.

**Ilova qilinadigan narsalar:** litsenziya sahifasi va README'ning sanali nusxalari (PDF),
`MODEL_LICENSE_REGISTER.md` dagi 1–5-bandlar.

**Nega kerak:** ADR-027 bo'yicha BodyParts3D modellari DBCLS'ning yozma javobi va huquqshunos
xulosasidan keyingina git'ga va serverga joylanadi. Ungacha boshqa serverlarda demo model ochiladi.

---

**Subject:** BodyParts3D Release 4.0 — confirmation of CC BY 4.0 for commercial educational use

Dear BodyParts3D / DBCLS team,

We are developing MedAtlas 3D, a web-based anatomy learning platform for medical students. We
would like to use BodyParts3D Release 4.0 OBJ files (`isa_BP3D_4.0_obj_99.zip`, bone concepts)
in it, and we ask you to confirm a few points about the licence.

The platform would be offered to universities and students as a paid subscription. We do not
redistribute the original OBJ files. We convert them into optimised web models (mesh
simplification, level-of-detail versions, compression) and show them in the browser with this
attribution:

> BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0
> International. Models were modified by MedAtlas 3D.

and the citation Mitsuhashi N, et al., Nucleic Acids Res. 2008 (PMID 18835852).

Our questions:

1. Does CC BY 4.0 apply to the Release 4.0 OBJ files as downloaded today, including use in a
   commercial (paid) educational service?
2. The README links to the CC BY-SA 2.1 Japan licence text, while the licence page and the archive
   notice state CC BY 4.0. Can we treat the README link as outdated?
3. The licence page says permission should be requested for parts not covered by the licence.
   Are any parts of the BodyParts3D data (meshes, concept lists, FMA mappings) not covered by
   CC BY 4.0?
4. Is the attribution text above sufficient, or would you like a different wording or a link?

A short written reply would let us document the licence properly before release. Thank you for
making BodyParts3D available.

Kind regards,
[Ism, familiya]
[Lavozim], MedAtlas 3D
[Aloqa manzili]

---

## Yuborilgandan keyin

- [ ] Yuborilgan sana va manzilni `MODEL_LICENSE_REGISTER.md` ning "Choralar" bandiga yozing.
- [ ] Javobni (PDF yoki .eml) `docs/licenses/evidence/` ga saqlang.
- [ ] Javob ijobiy bo'lsa va huquqshunos rozi bo'lsa: ADR-027 ni yoping. Shundan keyin model fayllari
      serverga joylanadi (git LFS yoki S3; alohida qaror).
