"""Text normalisation shared by seeding and search (SRS SR-03, ADR-016)."""

from __future__ import annotations

import re
import unicodedata

OKINA = "\u02bb"  # modifier letter turned comma: o-okina / g-okina
TUTUQ = "\u02bc"  # modifier letter apostrophe: tutuq belgisi
# ASCII apostrophe, grave, left/right single quotes, okina, tutuq
APOSTROPHES = "'`\u2018\u2019" + OKINA + TUTUQ
_APOS_RE = re.compile(f"[{re.escape(APOSTROPHES)}]")
_OG_RE = re.compile(r"([oOgG])'")


def normalize_uz_apostrophes(text: str) -> str:
    """Display form: o/g + U+02BB, tutuq belgisi as U+02BC (same rule as the pipeline)."""
    unified = _APOS_RE.sub("'", text)
    return _OG_RE.sub("\\1" + OKINA, unified).replace("'", TUTUQ)


def normalize_search(text: str) -> str:
    """Search key: no apostrophes, no diacritics, lower case, single spaces."""
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    no_apos = _APOS_RE.sub("", stripped)
    return " ".join(no_apos.lower().split())
