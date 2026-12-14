# Knowledge base (AI tutor sources)

Every text here must have a license that allows commercial use, including use by an AI
system. Each source is listed in the register below before it is ingested.

## Source register

| Source | Use | License / status | Checked | Open questions |
|---|---|---|---|---|
| Henry Gray, *Anatomy of the Human Body*, 20th ed., ed. Warren H. Lewis, Lea & Febiger, Philadelphia, 1918. Scan: [archive.org/details/anatomyofhumanbo1918gray](https://archive.org/details/anatomyofhumanbo1918gray), file `anatomyofhumanbo1918gray_djvu.txt` (OCR), sha256 `0a12f477…e07a6` | Osteology of the upper and lower limb (42 sections, ≈33 000 words) | Public domain in the US (published 1918) | 2026-12-10 | Life+70 countries: editor W. H. Lewis died 1964, so the edition may stay protected there until 2034. Uzbekistan is not settled — **lawyer** (Phase 1 task 6). Not reviewed by an anatomy expert: stays `draft`. |
| ~~OpenStax *Anatomy and Physiology 2e*~~ | — | CC BY-NC-SA 4.0 and AI use needs written permission → **rejected** | 2026-12-10 | — |

## Layout

- `source/` — downloaded originals (git-ignored, large). Re-download:
  `https://archive.org/download/anatomyofhumanbo1918gray/anatomyofhumanbo1918gray_djvu.txt`
- `grays1918/*.md` — sections extracted by `backend/app/knowledge/grays1918.py`
  (front matter: structure code or group, 1918 term note, source line range, source hash).

Regenerate and load (from `backend/`):

```powershell
uv run python -m app.knowledge.grays1918 ..\knowledge-base\source\grays1918\anatomyofhumanbo1918gray_djvu.txt
```

```powershell
uv run python -m app.knowledge.ingest
```

## Known limitations

- OCR text: some figure labels, ossification-table fragments and misspellings remain
  (about 20 short fragments across 42 files). Citations show the snippet so a reader can judge.
- 1918 terminology differs from Terminologia Anatomica (e.g. "greater multangular" =
  trapezium); each section carries a `term_note` and the tutor prompt asks for modern terms.
- Phalanges, sesamoids and the hand/foot overview are group sections (`structure_group`),
  not tied to one structure.
