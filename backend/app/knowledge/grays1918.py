"""Extract limb-bone sections from Gray's Anatomy (20th ed., 1918) OCR text.

Source: Internet Archive item ``anatomyofhumanbo1918gray`` (Lea & Febiger, 1918; scan of the
Harold B. Lee Library copy), file ``anatomyofhumanbo1918gray_djvu.txt``. The 1918 edition is in
the public domain in the United States (published before 1929). Status in other jurisdictions
is recorded as an open legal question in PROJECT_STATUS.md.

The OCR text is not edited by hand: this script cuts fixed line ranges (pinned to the file's
SHA-256), drops page headers, figure captions and figure labels, and re-joins hyphenated lines.
Remaining OCR mistakes are expected and are listed as a known limitation.

    uv run python -m app.knowledge.grays1918 \
        ../knowledge-base/source/grays1918/anatomyofhumanbo1918gray_djvu.txt
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SOURCE_SHA256 = "0a12f47784dfa17b349dd39bdfa0ac24a6876e9e74c481f1e217e36e3ade07a6"
SOURCE_URL = "https://archive.org/details/anatomyofhumanbo1918gray"
REFERENCE = {
    "title": "Anatomy of the Human Body",
    "authors": "Henry Gray; edited by Warren H. Lewis",
    "publisher": "Lea & Febiger, Philadelphia",
    "year": "1918",
    "edition": "20th",
    "url": SOURCE_URL,
    "license": "Public domain (US)",
}
DEFAULT_OUT = Path(__file__).resolve().parents[3] / "knowledge-base" / "grays1918"


@dataclass(frozen=True)
class Section:
    slug: str
    start: int  # 1-based first line of the section heading
    structure_code: str | None = None
    group: str | None = None
    # 1918 terms that differ from Terminologia Anatomica (shown to the model and the user)
    term_note: str | None = None


# Ordered by line; a section ends where the next one starts. END closes the last one.
SECTIONS: tuple[Section, ...] = (
    Section("clavicle", 17576, "bone.clavicle"),
    Section("scapula", 17715, "bone.scapula"),
    Section("humerus", 18044, "bone.humerus"),
    Section("ulna", 18462, "bone.ulna"),
    Section("radius", 18790, "bone.radius"),
    Section("hand_and_carpus", 18946, group="carpus"),
    Section(
        "scaphoid",
        18968,
        "bone.scaphoid",
        term_note="1918: 'navicular bone of the hand' = scaphoid (Os scaphoideum)",
    ),
    Section("lunate", 19109, "bone.lunate"),
    Section(
        "triquetrum",
        19176,
        "bone.triquetrum",
        term_note="1918: 'triangular bone' = triquetrum (Os triquetrum)",
    ),
    Section("pisiform", 19202, "bone.pisiform"),
    Section(
        "trapezium",
        19213,
        "bone.trapezium",
        term_note="1918: 'greater multangular' = trapezium (Os trapezium)",
    ),
    Section(
        "trapezoid",
        19265,
        "bone.trapezoid",
        term_note="1918: 'lesser multangular' = trapezoid (Os trapezoideum)",
    ),
    Section("capitate", 19322, "bone.capitate"),
    Section("hamate", 19397, "bone.hamate"),
    Section("metacarpus", 19422, group="metacarpus"),
    Section("metacarpal_1", 19477, "bone.metacarpal_1"),
    Section("metacarpal_2", 19498, "bone.metacarpal_2"),
    Section("metacarpal_3", 19510, "bone.metacarpal_3"),
    Section("metacarpal_4", 19519, "bone.metacarpal_4"),
    Section("metacarpal_5", 19526, "bone.metacarpal_5"),
    Section("hand_phalanges", 19603, group="hand_phalanges"),
    Section("hand_ossification", 19668, group="carpus"),
    Section(
        "hip_bone",
        19706,
        "bone.hip_bone",
        term_note="1918: 'innominate bone' = hip bone (Os coxae)",
    ),
    Section("femur", 20346, "bone.femur"),
    Section("patella", 21200, "bone.patella"),
    Section("tibia", 21266, "bone.tibia"),
    Section("fibula", 21638, "bone.fibula"),
    Section("foot_and_tarsus", 21843, group="tarsus"),
    Section("calcaneus", 21860, "bone.calcaneus"),
    Section("talus", 22069, "bone.talus"),
    Section("cuboid", 22237, "bone.cuboid"),
    Section("navicular", 22296, "bone.navicular"),
    Section(
        "cuneiform_medial",
        22366,
        "bone.cuneiform_medial",
        term_note="1918: 'first (internal) cuneiform' = medial cuneiform",
    ),
    Section(
        "cuneiform_intermediate",
        22407,
        "bone.cuneiform_intermediate",
        term_note="1918: 'second (middle) cuneiform' = intermediate cuneiform",
    ),
    Section(
        "cuneiform_lateral",
        22460,
        "bone.cuneiform_lateral",
        term_note="1918: 'third (external) cuneiform' = lateral cuneiform",
    ),
    Section("metatarsus", 22536, group="metatarsus"),
    Section("metatarsal_1", 22555, "bone.metatarsal_1"),
    Section("metatarsal_2", 22575, "bone.metatarsal_2"),
    Section("metatarsal_3", 22653, "bone.metatarsal_3"),
    Section("metatarsal_4", 22668, "bone.metatarsal_4"),
    Section("metatarsal_5", 22675, "bone.metatarsal_5"),
    Section("foot_phalanges", 22698, group="foot_phalanges"),
)
END = 22869  # "The Sesamoid Bones" (not part of the MVP)

# Frequent OCR slips in this scan; only unambiguous whole-word fixes.
OCR_FIXES = {
    "hone)": "bone)",
    "Coxse": "Coxae",
    "limate": "lunate",
    "jmsterior": "posterior",
    "yroximal": "proximal",
    "cayut": "caput",
    "hamaium": "hamatum",
    "baMs": "basis",
    "capitulwn": "capitulum",
}
_FIX_RE = re.compile("|".join(re.escape(k) for k in OCR_FIXES))
# "Fig. 207." and its OCR variants ("Fio.", "FiQ.", "Fia", "FlG.", "Pia."), at the start of
# a block or after a figure label; also a caption whose "Fig." was lost ("283. — ...").
_FIG_RE = re.compile(r"(^|\s)[FP][il1][a-zA-Z]s?\.?\s*\d+\s*\.|^-?\d{3}\.\s*[—-]")
# Footnotes: "> Wood, Heath's Dictionary ...", "2 Edinburgh Medical Journal, 1895."
_FOOTNOTE_RE = re.compile(r"^(>|\d\s+[A-Z][^.]*\b1[89]\d\d\.$)")
_LOWER_RE = re.compile(r"[a-z]")


def _normalize(line: str) -> str:
    line = line.replace("{", "(").replace("}", ")").replace("^", "")
    line = _FIX_RE.sub(lambda m: OCR_FIXES[m.group(0)], line)
    return re.sub(r"\s+", " ", line).strip()


def _join_lines(lines: list[str]) -> str:
    text = ""
    for line in lines:
        if not text:
            text = line
        elif text.endswith("-") and line[:1].islower():
            text = text[:-1] + line  # "circum-" + "ference"
        else:
            text = f"{text} {line}"
    return text


def _is_noise(text: str) -> bool:
    """Figure labels and ossification tables that survive OCR as loose text."""
    words = text.split()
    letters = sum(ch.isalpha() for ch in text)
    if letters < 0.75 * len(text.replace(" ", "")):
        return True  # "'TMT:ur' ''' '.'' )Z", "Unite 18-20 yr. | m"
    if len(words) < 40 and _FIG_RE.search(text):
        return True  # label line followed by its caption: "Tuberosity Fig. 264. — Left calcaneus"
    if len(words) < 12 and not text.endswith("."):
        return True  # "For lesser multangular", "Appears 10th year; unites after puberty"
    return len(words) < 4  # "Posterior surface."


def clean_section(raw_lines: list[str]) -> list[str]:
    """Raw OCR lines → paragraphs without page headers, figure captions or figure labels."""
    blocks: list[list[str]] = [[]]
    for raw in raw_lines:
        line = _normalize(raw)
        if line:
            blocks[-1].append(line)
        elif blocks[-1]:
            blocks.append([])

    paragraphs: list[str] = []
    for block in blocks:
        if not block or _FIG_RE.search(block[0]) or _FOOTNOTE_RE.match(block[0]):
            continue  # figure caption (with its continuation lines)
        kept = [ln for ln in block if _LOWER_RE.search(ln)]  # page headers are upper-case only
        if not kept:
            continue
        text = _join_lines(kept)
        if _is_noise(text):
            continue
        if paragraphs and text[:1].islower() and not paragraphs[-1].endswith((".", ":", ";")):
            paragraphs[-1] = _join_lines([paragraphs[-1], text])  # paragraph split by a page break
        else:
            paragraphs.append(text)
    return paragraphs


def render(section: Section, paragraphs: list[str], end_line: int) -> str:
    meta = {
        "slug": section.slug,
        "structure_code": section.structure_code or "",
        "structure_group": section.group or "",
        "term_note": section.term_note or "",
        "source_lines": f"{section.start}-{end_line}",
        "source_sha256": SOURCE_SHA256,
        **{f"reference_{k}": v for k, v in REFERENCE.items()},
    }
    front = "\n".join(f"{k}: {v}" for k, v in meta.items())
    return f"---\n{front}\n---\n\n" + "\n\n".join(paragraphs) + "\n"


def extract(source: Path, out_dir: Path) -> list[Path]:
    data = source.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != SOURCE_SHA256:
        raise SystemExit(f"unexpected source file (sha256 {digest}); line ranges would be wrong")
    lines = data.decode("utf-8").splitlines()
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    bounds = [s.start for s in SECTIONS[1:]] + [END]
    for section, next_start in zip(SECTIONS, bounds, strict=True):
        end_line = next_start - 1
        paragraphs = clean_section(lines[section.start - 1 : end_line])
        path = out_dir / f"{section.slug}.md"
        path.write_text(render(section, paragraphs, end_line), encoding="utf-8")
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    paths = extract(args.source, args.out)
    print(f"wrote {len(paths)} sections to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
