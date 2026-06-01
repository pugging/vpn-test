# Verification Report

## Pass 1 — Source Metadata

- `pdfinfo` reports 60 PDF pages.
- The PDF is a PowerPoint handout on A4 pages, not a native PPTX.
- Visible slide numbers run from 1 to 128.
- Detected visible slide frames: 120.
- Missing slide numbers in the PDF export: 16, 18, 28, 36, 45, 57, 62, 89.

## Pass 2 — Extraction Completeness

- Main transcript sections: 128 headings (`## Slajd ...`).
- Present slide sections with extracted content: 120.
- Missing slide placeholders: 8.
- Rendered visual audit pages: 60 PNG files in `rendered_pages/`.
- Extracted image objects: 633 files in `images/`.
- Generated source image artifacts were moved out of `marketing/source`.

## Pass 3 — Knowledge Base Audit

- Compared `marketing_internetowy_128_slides_full_transcript.md` against `marketing/baza_wiedzy.txt`.
- Full export word count: 5681.
- `baza_wiedzy.txt` word count: 5380.
- Unique-token overlap vs full export: 92.81%.
- Total-token overlap vs full export: 91.41%.
- Biggest remaining gaps: slide 116 (EverydayMe screenshot) and slide 119 (Huawei Brand Lover screenshot), because the original `baza_wiedzy.txt` did not include screenshot-only content.

## Manual Visual Checks

- Slide 1 and slide 2 were checked against rendered page 1.
- Slide 116 was checked visually from rendered page 54 and manually transcribed.
- Slide 119 was checked visually from rendered page 56 and manually transcribed.
- Slides 123-128 were checked through extracted final-page text.
