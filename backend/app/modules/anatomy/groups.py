"""Display names of structure groups and regions (dashboard, quizzes).

Upper-limb names match the frontend locales. Lower-limb and axial-skeleton Uzbek names are
drafts awaiting the anatomy expert's review (Phase 1 task 3), like the structure names themselves.
"""

from __future__ import annotations

GROUP_NAMES: dict[str, dict[str, str]] = {
    "shoulder_girdle": {"uz": "Yelka kamari", "en": "Shoulder girdle"},
    "arm": {"uz": "Yelka", "en": "Arm"},
    "forearm": {"uz": "Bilak", "en": "Forearm"},
    "carpus": {"uz": "Kaft usti", "en": "Carpus"},
    "metacarpus": {"uz": "Kaft", "en": "Metacarpus"},
    "hand_phalanges": {"uz": "Qoʻl barmoqlari falangalari", "en": "Phalanges of the hand"},
    "pelvic_girdle": {"uz": "Chanoq kamari", "en": "Pelvic girdle"},
    "thigh": {"uz": "Son", "en": "Thigh"},
    "knee": {"uz": "Tizza", "en": "Knee"},
    "leg": {"uz": "Boldir", "en": "Leg"},
    "tarsus": {"uz": "Oyoq kafti usti", "en": "Tarsus"},
    "metatarsus": {"uz": "Oyoq kafti", "en": "Metatarsus"},
    "foot_phalanges": {"uz": "Oyoq barmoqlari falangalari", "en": "Phalanges of the foot"},
    "neurocranium": {"uz": "Miya qutisi", "en": "Neurocranium"},
    "viscerocranium": {"uz": "Yuz skeleti", "en": "Viscerocranium"},
    "hyoid": {"uz": "Til osti suyagi", "en": "Hyoid bone"},
    "cervical_vertebrae": {"uz": "Boʻyin umurtqalari", "en": "Cervical vertebrae"},
    "thoracic_vertebrae": {"uz": "Koʻkrak umurtqalari", "en": "Thoracic vertebrae"},
    "lumbar_vertebrae": {"uz": "Bel umurtqalari", "en": "Lumbar vertebrae"},
    "sacrum": {"uz": "Dumgʻaza va dum suyagi", "en": "Sacrum and coccyx"},
    "sternum": {"uz": "Toʻsh suyagi", "en": "Sternum"},
    "ribs": {"uz": "Qovurgʻalar", "en": "Ribs"},
    "girdle_muscles": {"uz": "Yelka kamari mushaklari", "en": "Muscles of the pectoral girdle"},
    "shoulder_muscles": {"uz": "Yelka boʻgʻimi mushaklari", "en": "Muscles of the shoulder"},
    "arm_muscles": {"uz": "Yelka mushaklari", "en": "Muscles of the arm"},
    "forearm_anterior_muscles": {
        "uz": "Bilakning oldingi mushaklari",
        "en": "Anterior forearm muscles",
    },
    "forearm_posterior_muscles": {
        "uz": "Bilakning orqa mushaklari",
        "en": "Posterior forearm muscles",
    },
    "hand_muscles": {"uz": "Qoʻl panjasi mushaklari", "en": "Muscles of the hand"},
    "hip_muscles": {
        "uz": "Chanoq-son boʻgʻimi mushaklari",
        "en": "Muscles of the hip",
    },
    "thigh_anterior_muscles": {
        "uz": "Sonning oldingi mushaklari",
        "en": "Anterior thigh muscles",
    },
    "thigh_medial_muscles": {
        "uz": "Sonning medial mushaklari",
        "en": "Medial thigh muscles",
    },
    "thigh_posterior_muscles": {
        "uz": "Sonning orqa mushaklari",
        "en": "Posterior thigh muscles",
    },
    "leg_anterior_muscles": {
        "uz": "Boldirning oldingi mushaklari",
        "en": "Anterior leg muscles",
    },
    "leg_lateral_muscles": {
        "uz": "Boldirning lateral mushaklari",
        "en": "Lateral leg muscles",
    },
    "leg_posterior_muscles": {
        "uz": "Boldirning orqa mushaklari",
        "en": "Posterior leg muscles",
    },
    "foot_muscles": {
        "uz": "Oyoq panjasi mushaklari",
        "en": "Muscles of the foot",
    },
    "neck_muscles": {"uz": "Boʻyin mushaklari", "en": "Muscles of the neck"},
    "suboccipital_muscles": {"uz": "Ensa osti mushaklari", "en": "Suboccipital muscles"},
    "eye_muscles": {"uz": "Koʻz mushaklari", "en": "Extraocular muscles"},
    "back_muscles": {"uz": "Orqa mushaklari", "en": "Muscles of the back"},
    "thorax_abdomen_muscles": {
        "uz": "Koʻkrak va qorin mushaklari",
        "en": "Muscles of the thorax and abdomen",
    },
    "upper_limb_landmarks": {"uz": "Yuqori mucha suyak belgilari", "en": "Upper limb landmarks"},
    "lower_limb_landmarks": {"uz": "Pastki mucha suyak belgilari", "en": "Lower limb landmarks"},
    "axial_landmarks": {"uz": "Bosh va umurtqa belgilari", "en": "Skull and spine landmarks"},
    "thoracic_organs": {"uz": "Koʻkrak qafasi aʼzolari", "en": "Thoracic organs"},
    "digestive_organs": {"uz": "Hazm aʼzolari", "en": "Digestive organs"},
    "urinary_organs": {"uz": "Siydik ayirish aʼzolari", "en": "Urinary organs"},
    "endocrine_organs": {"uz": "Ichki sekretsiya bezlari", "en": "Endocrine glands"},
    "genital_organs": {"uz": "Jinsiy aʼzolar", "en": "Genital organs"},
    "head_neck_organs": {"uz": "Bosh va boʻyin aʼzolari", "en": "Organs of the head and neck"},
    "thoracic_vessels": {"uz": "Koʻkrak qafasi tomirlari", "en": "Thoracic vessels"},
    "head_neck_vessels": {"uz": "Bosh va boʻyin tomirlari", "en": "Vessels of the head and neck"},
    "upper_limb_vessels": {"uz": "Yuqori mucha tomirlari", "en": "Vessels of the upper limb"},
    "abdominal_vessels": {"uz": "Qorin boʻshligʻi tomirlari", "en": "Abdominal vessels"},
    "pelvic_vessels": {"uz": "Chanoq tomirlari", "en": "Pelvic vessels"},
    "lower_limb_vessels": {"uz": "Pastki mucha tomirlari", "en": "Vessels of the lower limb"},
}
REGION_NAMES: dict[str, dict[str, str]] = {
    "upper_limb": {"uz": "Yuqori mucha", "en": "Upper limb"},
    "lower_limb": {"uz": "Pastki mucha", "en": "Lower limb"},
    "skull": {"uz": "Bosh skeleti", "en": "Skull"},
    "vertebral_column": {"uz": "Umurtqa pogʻonasi", "en": "Vertebral column"},
    "thorax": {"uz": "Koʻkrak qafasi", "en": "Thorax"},
    "trunk": {"uz": "Tana", "en": "Trunk"},
    "head_neck": {"uz": "Bosh va boʻyin", "en": "Head and neck"},
    "abdomen": {"uz": "Qorin boʻshligʻi", "en": "Abdomen"},
    "pelvis": {"uz": "Chanoq boʻshligʻi", "en": "Pelvis"},
}


def pick(texts: dict[str, str] | None, locale: str) -> str:
    """Text in the requested locale, else English, else Uzbek, else any."""
    if not texts:
        return ""
    for key in (locale, "en", "uz"):
        if texts.get(key):
            return texts[key]
    return next(iter(texts.values()), "")


def group_name(group: str, locale: str) -> str:
    return pick(GROUP_NAMES.get(group), locale) or group.replace("_", " ")
