from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RAW_TEXT = ROOT / "generated" / "slides_raw.txt"
SLIDES_DIR = ROOT / "slides_pages"
KNOWLEDGE_FILE = ROOT / "baza_wiedzy.txt"
FLASHCARDS_FILE = ROOT / "flashcards.txt"
EMPTY_ANSWERS_FILE = ROOT / "answer_database.json"


def clean_lines(page_text: str) -> list[str]:
    lines: list[str] = []
    for raw_line in page_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{2}", line):
            continue
        if re.fullmatch(r"\d{1,3}", line):
            continue
        if re.fullmatch(r"\d{1,3}\s+\d{1,3}", line):
            continue
        if re.fullmatch(r"\d{1,3}\s*/\s*\d{1,3}", line):
            continue
        lines.append(re.sub(r"\s+", " ", line))
    return lines


def choose_title(lines: list[str], page_number: int) -> str:
    for line in lines:
        lowered = line.lower()
        if lowered.startswith(("źródło:", "source:", "żródło:")):
            continue
        if len(line) <= 5:
            continue
        return line
    return f"Strona PDF {page_number}"


def split_bullets(lines: list[str]) -> tuple[str, list[str]]:
    if not lines:
        return "", []

    title = choose_title(lines, 0)
    bullets = [line for line in lines if line != title]
    return title, bullets


def write_slide_pages(pages: list[str]) -> None:
    SLIDES_DIR.mkdir(parents=True, exist_ok=True)
    for old_file in SLIDES_DIR.glob("page_*.txt"):
        old_file.unlink()

    for index, page_text in enumerate(pages, start=1):
        lines = clean_lines(page_text)
        title, bullets = split_bullets(lines)
        body = [f"# PDF page {index:03d}: {title}", ""]
        body.extend(bullets)
        (SLIDES_DIR / f"page_{index:03d}.txt").write_text("\n".join(body).strip() + "\n", encoding="utf-8")


def build_knowledge(pages: list[str]) -> str:
    sections = [
        "BAZA WIEDZY: MARKETING INTERNETOWY",
        "Źródło: Marketing internetowy 2025-2.pdf",
        "",
    ]

    for index, page_text in enumerate(pages, start=1):
        lines = clean_lines(page_text)
        if not lines:
            continue

        title, bullets = split_bullets(lines)
        sections.append(f"## PDF page {index:03d}: {title}")
        for bullet in bullets:
            sections.append(f"- {bullet}")
        sections.append("")

    return "\n".join(sections).strip() + "\n"


def build_flashcards(pages: list[str]) -> str:
    cards: list[str] = []
    for index, page_text in enumerate(pages, start=1):
        lines = clean_lines(page_text)
        if len(lines) < 2:
            continue

        title, bullets = split_bullets(lines)
        answer_lines = [line for line in bullets if not line.lower().startswith(("źródło:", "source:", "żródło:"))]
        if not answer_lines:
            continue

        answer = "; ".join(answer_lines[:8])
        if len(answer) > 1200:
            answer = answer[:1197].rstrip() + "..."
        cards.append(f"Q: Co warto wiedzieć o: {title}?\nA: {answer}\n")

    return "\n".join(cards).strip() + "\n"


def main() -> None:
    raw = RAW_TEXT.read_text(encoding="utf-8", errors="replace")
    pages = [page for page in raw.split("\f") if clean_lines(page)]

    write_slide_pages(pages)
    KNOWLEDGE_FILE.write_text(build_knowledge(pages), encoding="utf-8")
    FLASHCARDS_FILE.write_text(build_flashcards(pages), encoding="utf-8")
    EMPTY_ANSWERS_FILE.write_text(json.dumps([], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"pages={len(pages)}")
    print(f"knowledge={KNOWLEDGE_FILE}")
    print(f"flashcards={FLASHCARDS_FILE}")
    print(f"answers={EMPTY_ANSWERS_FILE}")


if __name__ == "__main__":
    main()
