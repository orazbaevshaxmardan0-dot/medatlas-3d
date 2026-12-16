# assets-pipeline

3D modellarni tayyorlash: manba OBJ → nomlangan, yo'naltirilgan GLB → meshopt siqish + LOD1 → validator → `manifest.json` (SRS AP-01..06).

```
src/            csv, obj parser, glTF qurish/optimallash, validator, manifest
scripts/        build-demo.mjs, obj-to-glb.mjs, validate.mjs
mappings/       <model>.csv — element_file_id, fma_id, structure_code, side, mesh_key (git'da)
source/         manba fayllar (git'ga KIRMAYDI)
output/         natijalar (git'ga KIRMAYDI)
test/           node:test
```

## O'rnatish

```powershell
cd assets-pipeline
```

```powershell
npm install
```

## Demo model (sxematik, anatomik emas)

```powershell
npm run build:demo
```

Natija: `frontend/public/models/demo_upper_limb/v1/{lod0.glb, lod1.glb, manifest.json}` (`is_demo: true`).

## Haqiqiy model (BodyParts3D)

Manba: https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html (CC BY 4.0, [MODEL_LICENSE_REGISTER](../docs/licenses/MODEL_LICENSE_REGISTER.md)).

1. `source/bodyparts3d/download/` ga yuklab oling: `isa_element_parts.txt`, `isa_parts_list_e.txt`, `isa_BP3D_4.0_obj_99.zip` (142,7 MB). Server bitta ulanishga ~10 KB/s beradi; Range so'rovlarini qo'llaydi, shuning uchun bo'laklab parallel yuklash tezroq.
2. Arxivni `source/bodyparts3d/extracted/` ga oching (`isa_BP3D_4.0_obj_99/FJ*.obj`, 2234 fayl).
3. Mapping qoralamasi (seed'dagi inglizcha nom → BodyParts3D konsepti, tomon — OBJ markazining X bo'yicha o'rni):

```powershell
node scripts/make-bp3d-mapping.mjs --region upper_limb --side r --element-parts source/bodyparts3d/download/isa_element_parts.txt --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 --out mappings/bodyparts3d_upper_limb.csv
```

4. Konvertatsiya:

```powershell
node scripts/obj-to-glb.mjs --mapping mappings/bodyparts3d_upper_limb.csv --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 --model upper_limb --version 1 --scale 0.001 --z-up
```

5. Frontend'da ko'rish: `output/upper_limb/1` ni `frontend/public/models/upper_limb/1` ga nusxalang va `http://localhost:5173/explorer?model=upper_limb` ni oching (bu papka git'ga kirmaydi).

> 2026-12-10 da haqiqiy fayllarda tasdiqlangan: birliklar **mm** (OBJ sarlavhasida `Bounds(mm)`), yuqori o'q **+Z**, old tomon **−Y**, bemorning o'ng tomoni **−X**. `--z-up` (x, y, z) → (x, z, −y) ni beradi, ya'ni bizning qoida: +Y yuqori, +Z old.

## Butun skelet (`skeleton`)

Seed'dagi barcha 119 suyak, ikkala tomon bilan (202 mesh). Tomon BodyParts3D'ning o'z nomlaridan olinadi ("left femur", "distal phalanx of right thumb"), geometriya o'qilmaydi:

```powershell
node scripts/make-bp3d-skeleton-mapping.mjs --element-parts source/bodyparts3d/download/isa_element_parts.txt --out mappings/bodyparts3d_skeleton.csv
```

Dumg'aza va dum suyagi boshqa manbadan (NIH 3D 3DPX-016830, CC BY 4.0): BodyParts3D'ning "sacrum" fayli (FJ3393) dum suyagini ham o'z ichiga oladi, alohida dum suyagi yo'q. NIH juftligi BodyParts3D sacrum'iga ICP bilan moslanadi (bir marta, `source/extra` ga yoziladi). OBJ fayllarni https://3d.nih.gov/entries/3DPX-016830 dan `source/nih3d/3DPX-016830/sacrum.obj` va `coccyx.obj` nomi bilan yuklab oling:

```powershell
node scripts/align-to-reference.mjs --target-ref source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99/FJ3393.obj --bone source/nih3d/3DPX-016830/sacrum.obj --bone source/nih3d/3DPX-016830/coccyx.obj --out-dir source/extra --prefix NIH3DPX016830_
```

```powershell
node scripts/obj-to-glb.mjs --mapping mappings/bodyparts3d_skeleton.csv --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 --extra-source source/extra --model skeleton --version 1 --scale 0.001 --z-up --attribution "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International; sacrum and coccyx: \"Sacrum+Coccyx_Human Skeleton\" by My Segmenter, NIH 3D 3DPX-016830, CC BY 4.0, aligned and scaled"
```

`output/skeleton/1` ni `frontend/public/models/skeleton/1` ga nusxalang, keyin `uv run python -m app.seeds` (backend). Natija: LOD0 ≈ 4,9 MB / 683 ming uchburchak (NIH dumg'azasi zichroq).

**Eshitish suyakchalari yo'q**: BodyParts3D'da ham, NIH 3D'da ham tijoratga ruxsat beruvchi model topilmadi. Oyoqning 4 ta sesamoid suyagi va ikkinchi hyoid fayli (FJ2772) olinmagan. Moslash sifati: simmetrik o'rtacha masofa 4,04 mm; joylashuvni ekspert ko'rishi kerak.

## Suyaklar va mushaklar (`musculoskeletal`)

Mushaklar seed'i `backend/seeds/verified/muscles_draft.csv` (yuqori va pastki mucha, tana, bosh va bo'yin, 137 ta). Juft bo'lmagan mushak (`bilateral=false`, diafragma) bitta `.m` mesh bo'ladi. Bir nechta qismdan iborat mushaklar (deltasimon, ikki/uch boshli va boshqalar) bitta mesh qilib birlashtiriladi; har bir fayl tomoni OBJ markazi bo'yicha ham tekshiriladi:

```powershell
node scripts/make-bp3d-muscle-mapping.mjs --element-parts source/bodyparts3d/download/isa_element_parts.txt --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 --out mappings/bodyparts3d_muscles.csv
```

```powershell
node scripts/obj-to-glb.mjs --mapping mappings/bodyparts3d_skeleton.csv --mapping mappings/bodyparts3d_muscles.csv --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 --extra-source source/extra --model musculoskeletal --version 4 --scale 0.001 --z-up --lod0-max-triangles 12000 --landmarks ../backend/seeds/verified/landmarks_draft.csv --attribution "<skelet bilan bir xil>"
```

Natija: 475 mesh, LOD0 ≈ 14,4 MB / 1,55 mln uchburchak (SRS chegarasi 15 MB). `--lod0-max-triangles` faqat shu sondan zich meshlarni soddalashtiradi; qolganlari to'liq qoladi. BodyParts3D'da kurakning keng mushagi (latissimus dorsi), tovonning orqa suyaklararo mushaklari va barmoqlarning kalta yozuvchisi yo'q.

## Suyak belgilari (ADR-067)

`--landmarks <csv>` berilsa, `src/landmarks.mjs` qoidalari bo'yicha har bir belgi o'z suyagining geometriyasidan hisoblanadi va modelga 6 mm shar-mesh (`landmark.<kod>.<tomon>`) sifatida qo'shiladi. Suyagi modelda bo'lmagan belgi o'tkazib yuboriladi. Skelet modeli: `--model skeleton --version 2` (faqat `bodyparts3d_skeleton.csv`, `--landmarks` bilan).

## Ichki a'zolar (`viscera`, ADR-068)

A'zolar seed'i `backend/seeds/verified/organs_draft.csv` (25 ta). Yurak (kameralar devori), jigar (Couinaud segmentlari), och va yonbosh ichak (ko'p bo'laklar) bittadan mesh qilib birlashtiriladi:

```powershell
node scripts/make-bp3d-organ-mapping.mjs --element-parts source/bodyparts3d/download/isa_element_parts.txt --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 --out mappings/bodyparts3d_organs.csv
```

```powershell
node scripts/obj-to-glb.mjs --mapping mappings/bodyparts3d_skeleton.csv --mapping mappings/bodyparts3d_organs.csv --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 --extra-source source/extra --model viscera --version 1 --scale 0.001 --z-up --lod0-max-triangles 12000 --seed ../backend/seeds/verified/limb_bones_draft.csv --seed ../backend/seeds/verified/organs_draft.csv --attribution "<skelet bilan bir xil>"
```

BodyParts3D 4.0 da o'pka to'qimasi, yaxlit miya, sigmasimon va ko'r ichak, qalqonsimon bez yo'q.

### Qon tomirlar (ADR-069)

Tomirlar seed'i `backend/seeds/verified/vessels_draft.csv` (52 ta) xuddi shu modelga qo'shiladi (`viscera` v2):

```powershell
node scripts/make-bp3d-vessel-mapping.mjs --element-parts source/bodyparts3d/download/isa_element_parts.txt --source source/bodyparts3d/extracted/isa_BP3D_4.0_obj_99 --out mappings/bodyparts3d_vessels.csv
```

Model buyrug'iga `--mapping mappings/bodyparts3d_vessels.csv --seed ../backend/seeds/verified/vessels_draft.csv` qo'shing va `--version 2` bering. Natija: 319 mesh, LOD0 ≈ 6,8 MB.

## Tekshirish

```powershell
node scripts/validate.mjs ..\frontend\public\models\demo_upper_limb\v1
```

```powershell
npm test
```

Validator xato topsa (mapping'da yo'q mesh, seed'da yo'q struktura, hajm chegarasi, sha256/uchburchaklar mos kelmasligi) exit code 1 bilan to'xtaydi.

## Qarorlar

- Siqish: **EXT_meshopt_compression**. Dekoder `three-stdlib` ichida, brauzer tashqi CDN'ga murojaat qilmaydi (SRS 3D-01). Draco ishlatilmaydi.
- Blender bosqichi (SRS AP-02) Node bilan almashtirildi: import, nomlash, o'q/masshtab, birlashtirish. Blender faqat qo'lda ko'rish uchun ixtiyoriy.
- GLTFLoader nuqtali nomlarni o'zgartiradi (`bone.humerus.r` → `bonehumerusr`); frontend asl nomni `userData.name` dan oladi.
