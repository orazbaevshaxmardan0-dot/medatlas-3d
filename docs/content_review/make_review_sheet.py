"""Expert review worksheet for the anatomy names (docs/content_review/README.md).

Run from the repository root: python docs/content_review/make_review_sheet.py
Reads the bone, muscle and landmark seed CSVs (backend/seeds/verified); writes
anatomy_names_review.csv
(UTF-8 with BOM so Excel opens it correctly). It never changes review_status: only an expert
approves names.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEEDS = [
    ROOT / "backend" / "seeds" / "verified" / "limb_bones_draft.csv",
    ROOT / "backend" / "seeds" / "verified" / "muscles_draft.csv",
    ROOT / "backend" / "seeds" / "verified" / "landmarks_draft.csv",
    ROOT / "backend" / "seeds" / "verified" / "organs_draft.csv",
    ROOT / "backend" / "seeds" / "verified" / "vessels_draft.csv",
]
OUT = Path(__file__).resolve().parent / "anatomy_names_review.csv"

REGION = {
    "upper_limb": "Yuqori muchalar",
    "lower_limb": "Pastki muchalar",
    "skull": "Bosh skeleti",
    "vertebral_column": "Umurtqa pog'onasi",
    "thorax": "Ko'krak qafasi",
}
OTHER_SOURCE = (
    "3D: NIH 3D 3DPX-016830 (boshqa manba, BodyParts3D'ga moslangan) — joylashuvini ham ko'ring"
)
STERNUM_PART = "To'sh suyagi qismi alohida tuzilma sifatida berilgan — nomini tekshiring"
GROUP_AS_ONE = "Bir guruh mushak bitta tuzilma sifatida berilgan (BodyParts3D)"
PROPER_NAME = "Xususiy nom va tartib raqamli nom — qaysi biri asosiy bo'lishi kerak"
NOTES = {
    "bone.vomer": "\"Dimog' suyagi\" — o'zbek darsliklaridagi atama bilan solishtiring",
    "bone.xiphoid": "\"Xanjarsimon o'simta\" — atama to'g'riligini tekshiring",
    "bone.coccyx": f"Yangi qo'shilgan; {OTHER_SOURCE}",
    "bone.sacrum": OTHER_SOURCE,
    "bone.inferior_nasal_concha": "Atama to'g'riligini tekshiring",
    "bone.sternum_manubrium": STERNUM_PART,
    "bone.sternum_body": STERNUM_PART,
    "bone.vertebra_c1": f"Atlas: {PROPER_NAME}",
    "bone.vertebra_c2": f"Axis: {PROPER_NAME}",
    "muscle.coracobrachialis": "\"Tumshuq-yelka mushagi\" — atama to'g'riligini tekshiring",
    "muscle.lumbricals_hand": GROUP_AS_ONE,
    "muscle.dorsal_interossei_hand": GROUP_AS_ONE,
    "muscle.palmar_interossei": GROUP_AS_ONE,
}
HEADER = [
    "kod",
    "soha",
    "guruh",
    "lotincha",
    "inglizcha",
    "ozbekcha_qoralama",
    "juft",
    "holat",
    "eslatma",
    "ekspert_lotincha_togri (ha/yoq)",
    "ekspert_ozbekcha_taklif",
    "ekspert_izoh",
    "ekspert_ismi",
    "sana",
]


def main() -> None:
    rows: list[dict[str, str]] = []
    for seed in SEEDS:
        with seed.open(encoding="utf-8") as f:
            rows += list(csv.DictReader(f))
    unknown = sorted(set(NOTES) - {r["code"] for r in rows})
    if unknown:
        raise SystemExit(f"notes for unknown codes: {unknown}")
    with OUT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        for r in rows:
            w.writerow(
                [
                    r["code"],
                    REGION.get(r["region"], r["region"]),
                    r["group"],
                    r["latin_name"],
                    r["en_name"],
                    r["uz_name_draft"],
                    "ha" if r["bilateral"] == "true" else "yo'q",
                    r["review_status"],
                    NOTES.get(r["code"], ""),
                    *[""] * 5,
                ]
            )
    print(f"{len(rows)} rows -> {OUT.name}")


if __name__ == "__main__":
    main()
