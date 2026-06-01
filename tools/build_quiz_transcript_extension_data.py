from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_TRANSCRIPT = ROOT / "marketing" / "slide_export_audit" / "marketing_internetowy_128_slides_full_transcript.md"
EXTENSION_DATA_DIR = ROOT / "quiz_transcript_extension" / "data"


SLIDE_HEADING = re.compile(r"^## Slajd (?P<slide>\d+)(?:: (?P<title>.*))?$", re.MULTILINE)


def clean_chunk_text(section: str) -> str:
    lines: list[str] = []
    in_fence = False

    for raw_line in section.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and stripped.startswith("### "):
            continue
        if not in_fence and stripped.startswith("- PDF page:"):
            continue
        if not in_fence and stripped.startswith("- Wykryte obiekty graficzne:"):
            continue
        if stripped:
            lines.append(line)

    return "\n".join(lines).strip()


def build_chunks(markdown: str) -> list[dict[str, object]]:
    matches = list(SLIDE_HEADING.finditer(markdown))
    chunks: list[dict[str, object]] = []

    for index, match in enumerate(matches):
        slide = int(match.group("slide"))
        title = (match.group("title") or "").strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(markdown)
        section = markdown[start:end]
        text = clean_chunk_text(f"Slajd {slide}: {title}\n{section}")
        if not text:
            continue
        chunks.append(
            {
                "id": f"slide-{slide:03d}",
                "slide": slide,
                "title": title or f"Slajd {slide}",
                "text": text,
            }
        )

    return chunks


def main() -> None:
    markdown = SOURCE_TRANSCRIPT.read_text(encoding="utf-8")
    chunks = build_chunks(markdown)
    EXTENSION_DATA_DIR.mkdir(parents=True, exist_ok=True)
    (EXTENSION_DATA_DIR / "transcript.md").write_text(markdown, encoding="utf-8")
    (EXTENSION_DATA_DIR / "transcript_chunks.json").write_text(
        json.dumps(chunks, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"transcript={EXTENSION_DATA_DIR / 'transcript.md'}")
    print(f"chunks={len(chunks)}")


if __name__ == "__main__":
    main()
