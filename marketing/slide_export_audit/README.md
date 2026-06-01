# Slide Export Audit

This folder contains the full extraction of `marketing/source/Marketing internetowy 2025-2.pdf`.

- `marketing_internetowy_128_slides_full_transcript.md` — one-file slide-by-slide transcript and audit.
- `slide_manifest.json` — machine-readable extraction manifest.
- `rendered_pages/page-##.png` — rendered PDF handout pages for visual verification.
- `images/` — image objects extracted by `pdftohtml`.
- `work/pdftotext_layout_raw.txt` — raw `pdftotext -layout` output.
- `work/pdftohtml.xml` — raw `pdftohtml -xml` output.

Important: the source PDF is a PowerPoint handout with 60 PDF pages and visible slide numbers 1-128. The PDF contains 120 visible slide frames; slide numbers 16, 18, 28, 36, 45, 57, 62, and 89 are not present in the PDF export.
