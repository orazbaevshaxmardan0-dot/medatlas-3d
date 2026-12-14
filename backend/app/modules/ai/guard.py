"""Input classification before the LLM (SRS §3.8 step 2) and fixed refusal texts.

Rules catch the clear cases cheaply and without calling the LLM; the model's own markers
([[CLINICAL]], [[OFF_TOPIC]], [[NO_CONTEXT]]) cover the rest.
"""

from __future__ import annotations

import re
from typing import Literal

from app.core.text import normalize_search

Refusal = Literal["clinical", "off_topic", "no_context"]
Intent = Literal["anatomy_question", "clinical_request"]

# Requests for personal medical help: treatment, drugs, diagnosis of "me"/symptoms.
# normalize_search() removes apostrophes and diacritics: "og'riyapti" → "ogriyapti".
_CLINICAL = re.compile(
    r"\b("
    # uz
    r"davola\w*|dori\w*|tabletka\w*|ukol\w*|tashxis\w*|retsept\w*|ogri\w*|"
    r"alomat\w*|simptom\w*|shifokorga|kasal\w*|singan\w*|chiqib ketgan\w*|"
    # en
    r"treat\w*|cure\w*|medicat\w*|medicine|drugs?|dos(e|es|age)|diagnos\w*|symptoms?|"
    r"prescri\w*|pills?|painkillers?|ibuprofen|paracetamol|hurts?|surger\w*|operat\w*|"
    r"x-?rays?|mri|diseases?|numb\w*|swell\w*|sprain\w*|rentgen\w*|operatsiya\w*|"
    # ru
    r"лечени\w*|лечить|лекарств\w*|диагноз\w*|симптом\w*|болит|таблетк\w*|доз\w*"
    r")\b"
)
# "I/my" — distinguishes "my wrist hurts" from "which bone of the wrist fractures most often".
_PERSONAL = re.compile(r"\b(i|im|my|me|mine|men|menda|meni|mening|menga|я|у меня|мне|мой|моя)\b")
# Pain and treatment words are about a person in practice ("bilagim ogʻriyapti").
_ALWAYS_CLINICAL = re.compile(
    r"\b(ogri\w*|hurts?|болит|davola\w*|dori\w*|tabletka\w*|ukol\w*|retsept\w*|treat\w*|cure\w*|medicat\w*|"
    r"dos(e|es|age)|prescri\w*|pills?|painkillers?|ibuprofen|paracetamol|"
    r"лечени\w*|лечить|лекарств\w*|таблетк\w*)\b"
)


def classify(message: str) -> Intent:
    text = normalize_search(message)
    if _ALWAYS_CLINICAL.search(text):
        return "clinical_request"
    if _CLINICAL.search(text) and _PERSONAL.search(text):
        return "clinical_request"
    return "anatomy_question"


MARKERS: dict[str, Refusal] = {
    "[[CLINICAL]]": "clinical",
    "[[OFF_TOPIC]]": "off_topic",
    "[[NO_CONTEXT]]": "no_context",
}
MARKER_PREFIX = "[["
MARKER_MAX = max(len(m) for m in MARKERS)


def marker_of(text: str) -> Refusal | None:
    return MARKERS.get(text.strip())


TEMPLATES: dict[str, dict[Refusal, str]] = {
    "uz": {
        "clinical": (
            "Men taʼlim yordamchisiman: tashxis qoʻymayman, simptomlarni baholamayman va "
            "davolash yoki dori tavsiya qilmayman. Sogʻligʻingiz boʻyicha savollar bilan "
            "shifokorga murojaat qiling. Anatomiya boʻyicha savolingiz boʻlsa, bajonidil "
            "tushuntiraman."
        ),
        "off_topic": (
            "Men faqat anatomiyani oʻrganishda yordam beraman. Suyaklar, ularning tuzilishi "
            "yoki bogʻlanishlari haqida soʻrang."
        ),
        "no_context": (
            "Bu savolga MedAtlas manbalarida maʼlumot topilmadi, shuning uchun taxmin "
            "qilmayman. Savolni boshqacha yozib koʻring yoki aniq suyakni tanlang."
        ),
    },
    "en": {
        "clinical": (
            "I'm a study assistant: I don't diagnose, assess symptoms or recommend treatment "
            "or medication. Please ask a doctor about health concerns. I'm happy to explain "
            "the anatomy involved."
        ),
        "off_topic": (
            "I can only help with studying anatomy. Ask me about bones, their structure or "
            "how they connect."
        ),
        "no_context": (
            "I couldn't find this in the MedAtlas sources, so I won't guess. Try rephrasing "
            "the question or pick a specific bone."
        ),
    },
}


def template(refusal: Refusal, locale: str) -> str:
    return TEMPLATES.get(locale, TEMPLATES["en"])[refusal]
