# -*- coding: utf-8 -*-
"""Rebuild data/transcript_chunks.json from the enriched master transcript.

The extension's RAG reads data/transcript_chunks.json — NOT the .md. After adding
manual OCR (chart/table data: country rankings, pie %, etc.) to the master .md,
the chunks were stale, so Gemini had no evidence for those facts (e.g. Ghana on the
ad-blocker slide). This flattens every slide block (RAW + MANUAL + OPIS) into one
chunk so all that data is searchable again.

Chunk format (matches the original): {id, slide, title, text}, text begins
"Slajd N: title" and ends with "---", with markdown headers/fences/metadata stripped.
"""
import json, re, io, shutil, datetime

MASTER = "../marketing/slide_export_audit/marketing_internetowy_128_slides_full_transcript.md"
OUT_JSON = "data/transcript_chunks.json"
OUT_MD = "data/transcript.md"

SKIP_PREFIXES = ("- PDF page:", "- Wykryte obiekty graficzne:")
SKIP_EXACT = {"```text", "```", "---"}

def clean_lines(body):
    out = []
    for raw in body.split("\n"):
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("### "):          # section headers
            continue
        if stripped in SKIP_EXACT:                # code fences / separators
            continue
        if stripped.startswith(SKIP_PREFIXES):    # per-slide metadata bullets
            continue
        out.append(raw.rstrip())
    return out

def main():
    text = io.open(MASTER, encoding="utf-8").read()
    # split into (header, number, body) triples
    parts = re.split(r'(^## Slajd (\d+)\b.*$)', text, flags=re.M)

    chunks = []
    i = 1
    while i < len(parts):
        header = parts[i].strip()
        num = int(parts[i + 1])
        body = parts[i + 2]
        i += 3

        # title = text after "## Slajd N: " ; for missing slides ("## Slajd 16") -> "Slajd N"
        m = re.match(r'## Slajd \d+(?::\s*(.*))?$', header)
        title_part = (m.group(1).strip() if m and m.group(1) else "")
        title = title_part if title_part else f"Slajd {num}"

        first_line = f"Slajd {num}: {title_part}".rstrip() if title_part else f"Slajd {num}:"
        content = clean_lines(body)
        chunk_text = "\n".join([first_line, *content, "---"])

        chunks.append({
            "id": f"slide-{num:03d}",
            "slide": num,
            "title": title,
            "text": chunk_text
        })

    chunks.sort(key=lambda c: c["slide"])

    # backup then write
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    try:
        shutil.copyfile(OUT_JSON, f"data/transcript_chunks.backup_{stamp}.json")
    except FileNotFoundError:
        pass

    with io.open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(chunks, fh, ensure_ascii=False, indent=2)

    # keep the reference .md copy in sync too
    shutil.copyfile(MASTER, OUT_MD)

    print(f"Wrote {len(chunks)} chunks → {OUT_JSON}")
    print(f"Backup: data/transcript_chunks.backup_{stamp}.json")
    # quick self-check on the slide that was failing
    s52 = next(c for c in chunks if c["slide"] == 52)
    print("slide 52 text length:", len(s52["text"]), "| contains 'Ghana':", "Ghana" in s52["text"], "| 'POLSKA':", "POLSKA" in s52["text"])

if __name__ == "__main__":
    main()
