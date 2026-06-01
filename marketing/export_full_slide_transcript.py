from __future__ import annotations

import html
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_PDF = ROOT / "source" / "Marketing internetowy 2025-2.pdf"
KNOWLEDGE_FILE = ROOT / "baza_wiedzy.txt"
OUTPUT_DIR = ROOT / "slide_export_audit"
WORK_DIR = OUTPUT_DIR / "work"
OUTPUT_FILE = OUTPUT_DIR / "marketing_internetowy_128_slides_full_transcript.md"
JSON_FILE = OUTPUT_DIR / "slide_manifest.json"
EXPECTED_SLIDES = set(range(1, 129))

MANUAL_VISUAL_TRANSCRIPTIONS = {
    7: {
        "title": "Korzystanie z Internetu w Polsce",
        "text": "\n".join(
            [
                "Korzystanie z Internetu w Polsce",
                "Źródło: WeAreSocial (2025) Digital 2025 Poland / DataReportal",
                "Średni dzienny czas korzystania z mediów i urządzeń:",
                "- INTERNET (TOTAL): 6H 26M",
                "- INTERNET: MOBILE PHONE: 3H 18M",
                "- TV (TOTAL): 3H 11M",
                "- INTERNET: LAPTOP, DESKTOP, OR TABLET: 3H 09M",
                "- TV: LINEAR OR BROADCAST: 2H 02M",
                "- SOCIAL MEDIA: 1H 54M",
                "- RADIO: BROADCAST: 1H 44M",
                "- MUSIC STREAMING: 1H 22M",
                "- PRESS (TOTAL): 1H 13M",
                "- TV: STREAMING OR ONLINE: 1H 09M",
                "- PRESS: ONLINE: 0H 46M",
                "- PODCASTS: 0H 46M",
                "- GAMES CONSOLE: 0H 45M",
                "- PRESS: PHYSICAL PRINT: 0H 27M",
            ]
        ),
        "notes": [
            "Slajd zawiera poziomy wykres słupkowy DataReportal/GWI z dziennym czasem korzystania z Internetu, TV, social mediów, radia, muzyki, prasy, podcastów i konsoli.",
            "Tekst wykresu został ręcznie przepisany z lokalnego renderu strony PDF, ponieważ warstwa tekstowa PDF zawierała tylko tytuł i źródło.",
        ],
    },
    8: {
        "title": "Gdzie konsumenci szukają marek?",
        "text": "\n".join(
            [
                "Gdzie konsumenci szukają marek?",
                "Źródło: WeAreSocial (2026) Digital 2026 Poland / DataReportal",
                "Miejsca wyszukiwania informacji o markach:",
                "- SEARCH ENGINES: 57.0%",
                "- CONSUMER REVIEWS: 44.7%",
                "- PRICE COMPARISON SITES: 42.4%",
                "- SOCIAL NETWORKS: 36.0%",
                "- PRODUCT & BRAND WEBSITES: 28.9%",
                "- MOBILE APPS: 23.1%",
                "- SPECIALIST REVIEW SITES: 19.7%",
                "- DISCOUNT VOUCHER SITES: 15.3%",
                "- Q&A SITES: 14.0%",
                "- BRAND & PRODUCT BLOGS: 12.8%",
                "- FORUMS & MESSAGE BOARDS: 12.8%",
                "- VIDEO SITES: 9.7%",
                "- MESSENGER SERVICES: 9.6%",
                "- VLOGS: 8.5%",
                "- ONLINE PINBOARDS: 8.4%",
            ]
        ),
        "notes": [
            "Slajd zawiera poziomy wykres słupkowy DataReportal/GWI pokazujący źródła informacji o markach.",
            "Tekst wykresu został ręcznie przepisany z lokalnego renderu strony PDF, ponieważ warstwa tekstowa PDF zawierała tylko tytuł i źródło.",
        ],
    },
    116: {
        "title": "EverydayMe — próbki i konkursy",
        "text": "\n".join(
            [
                "EverydayMe",
                "Stworzona dla Ciebie przez P&G",
                "Zarejestruj się | Zaloguj się | ikona kłódki/konta",
                "Menu: Home | Cashback i kupony | Próbki i konkursy | Artykuły | Mistrzowie codzienności",
                "Breadcrumb: home > próbki-konkursy",
                "Odbierz darmowe próbki i wygrywaj nagrody w konkursach z EverydayMe",
                "Regularnie dodajemy nowe konkursy i okazje otrzymania darmowych próbek. Sprawdź!",
                "Dzięki EverydayMe zakupy produktów codziennego użytku to okazja na wyjątkowe nagrody. "
                "Wybierz promocyjne artykuły, zarejestruj paragon i odpowiedz na pytanie konkursowe. "
                "Do wygrania m.in. sprzęt elektroniczny, vouchery na wycieczki, bilety na koncerty, "
                "zestawy kosmetyków i więcej. Regularnie sprawdzaj naszą stronę, by nie przegapić żadnej okazji.",
                "Już teraz zapoznaj się z aktualnymi konkursami:",
                "Zakładki: Aktualne konkursy | Zakończone konkursy",
                "Widoczne kafle konkursów:",
                "- Always: ZOSTAŃ NASZĄ AMBASADORKĄ! Poczuj się wyjątkowo z naszą najlepszą ochroną. Zostań 1 z 1000...",
                "- Oral-B: KONKURS. Kup jednorazowo 2 pasty Oral-B, zarejestruj paragon i wygrywaj nagrody!",
                "- Fairy: Przetestuj moc kapsułek do zmywarki Fairy Platinum Plus. Naczynia lśnią jak...",
            ]
        ),
        "notes": [
            "Slajd jest pełnostronicowym screenshotem strony EverydayMe z ofertą darmowych próbek i konkursów.",
            "Układ: pasek nawigacji u góry, duży centralny nagłówek, opis tekstowy, zakładki konkursów i trzy widoczne kafle promocyjne na dole.",
        ],
    },
    119: {
        "title": "Huawei Brand Lover",
        "text": "\n".join(
            [
                "HUAWEI",
                "MAKE IT POSSIBLE",
                "HUAWEI BRAND LOVER",
                "Menu: COSA FA UN HUAWEI BRAND LOVER? | COSA FA UN HUAWEI REGIONAL BRAND LOVER? | I NOSTRI BRAND LOVER | DIVENTA UNO DI NOI | LOGIN | ikona udostępniania",
                "Huawei Brand Lover",
                "Pronto a diventare il prossimo Huawei Brand Lover?",
                "Facci sentire tutta la tua passione per il mondo Huawei e scopri cosa abbiamo riservato per te.",
                "Button: Candidati ora",
                "Dolne kafle: Chi è il Huawei Brand Lover | Chi è il Huawei Regional Brand Lover",
            ]
        ),
        "notes": [
            "Slajd jest screenshotem landing page programu Huawei Brand Lover.",
            "Układ: logo Huawei u góry, czerwono-pomarańczowy hero z sylwetką osoby fotografującej telefonem o zachodzie słońca, duży biały nagłówek i czerwony przycisk CTA.",
        ],
    },
}


def run_text_command(args: list[str]) -> str:
    return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL)


def pdfinfo() -> dict[str, str]:
    raw = run_text_command(["pdfinfo", str(SOURCE_PDF)])
    info = {}
    for line in raw.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            info[key.strip()] = value.strip()
    return info


def layout_text() -> str:
    return run_text_command(["pdftotext", "-layout", str(SOURCE_PDF), "-"])


def xml_text() -> str:
    return run_text_command(["pdftohtml", "-xml", "-stdout", str(SOURCE_PDF)])


def move_generated_source_images() -> int:
    """Moves pdftohtml-generated image files out of the source PDF directory."""
    image_dir = OUTPUT_DIR / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    moved = 0
    for path in SOURCE_PDF.parent.glob(f"{SOURCE_PDF.stem}-*"):
        if not path.is_file():
            continue
        target = image_dir / path.name
        if target.exists():
            target.unlink()
        path.rename(target)
        moved += 1
    return moved


def leading_spaces(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def is_outer_slide_marker(line: str) -> bool:
    stripped = line.strip()
    return bool(re.fullmatch(r"\d+", stripped)) and leading_spaces(line) == 0


def clean_layout_chunk(chunk_lines: list[str]) -> str:
    while chunk_lines and not chunk_lines[0].strip():
        chunk_lines.pop(0)
    while chunk_lines and not chunk_lines[-1].strip():
        chunk_lines.pop()
    return "\n".join(line.rstrip() for line in chunk_lines)


def parse_layout_slides(raw_text: str) -> dict[int, dict]:
    slides: dict[int, dict] = {}

    for pdf_page, page in enumerate(raw_text.split("\f"), start=1):
        lines = page.splitlines()
        start = 0
        for index, line in enumerate(lines):
            if not is_outer_slide_marker(line):
                continue
            slide_number = int(line.strip())
            chunk = clean_layout_chunk(lines[start:index])
            if chunk:
                slides[slide_number] = {
                    "slide": slide_number,
                    "pdf_page": pdf_page,
                    "raw_text": chunk,
                }
            start = index + 1

    return slides


def parse_xml_slide_assets(raw_xml: str) -> dict[int, dict]:
    root = ET.fromstring(raw_xml)
    assets: dict[int, dict] = {}

    for page in root.findall("page"):
        page_number = int(page.attrib["number"])
        markers = []
        text_nodes = page.findall("text")
        image_nodes = page.findall("image")

        for text_node in text_nodes:
            text = "".join(text_node.itertext()).strip()
            left = int(float(text_node.attrib.get("left", "0")))
            top = int(float(text_node.attrib.get("top", "0")))
            if re.fullmatch(r"\d+", text) and left <= 130:
                markers.append((int(text), top))

        markers.sort(key=lambda item: item[1])
        previous_top = -1
        for slide_number, marker_top in markers:
            region_top = previous_top
            region_bottom = marker_top + 28
            images = []
            texts = []

            for image_node in image_nodes:
                top = int(float(image_node.attrib.get("top", "0")))
                height = int(float(image_node.attrib.get("height", "0")))
                center = top + height / 2
                if region_top < center <= region_bottom:
                    images.append(
                        {
                            "top": top,
                            "left": int(float(image_node.attrib.get("left", "0"))),
                            "width": int(float(image_node.attrib.get("width", "0"))),
                            "height": height,
                            "src": Path(image_node.attrib.get("src", "")).name,
                        }
                    )

            for text_node in text_nodes:
                top = int(float(text_node.attrib.get("top", "0")))
                text = html.unescape("".join(text_node.itertext()).strip())
                if text and region_top < top <= region_bottom:
                    texts.append(text)

            assets[slide_number] = {
                "pdf_page": page_number,
                "image_count": len(images),
                "images": images,
                "xml_text_count": len(texts),
            }
            previous_top = marker_top

    return assets


def plain_words(text: str) -> list[str]:
    return re.findall(r"[\wąćęłńóśźżĄĆĘŁŃÓŚŹŻ%]+", text.lower(), flags=re.UNICODE)


def title_from_raw(raw_text: str) -> str:
    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped == "25/04/26":
            continue
        if re.fullmatch(r"\d+", stripped):
            continue
        return stripped
    return "(brak czytelnego tytułu)"


def slide_title(slide_number: int, raw_text: str) -> str:
    manual = MANUAL_VISUAL_TRANSCRIPTIONS.get(slide_number)
    if manual:
        return manual["title"]
    return title_from_raw(raw_text)


def describe_visuals(raw_text: str, asset_info: dict) -> list[str]:
    normalized = raw_text.lower()
    notes = []
    image_count = asset_info.get("image_count", 0)
    images = asset_info.get("images", [])

    if image_count:
        large_images = [
            image for image in images
            if image.get("width", 0) >= 120 and image.get("height", 0) >= 80
        ]
        notes.append(
            f"Obiekty graficzne w regionie slajdu: {image_count}; większe obrazy/fotografie: {len(large_images)}."
        )
        for image in large_images[:8]:
            notes.append(
                "  - obraz: "
                f"{image['src']} | pozycja x={image['left']}, y={image['top']} | "
                f"rozmiar {image['width']}x{image['height']} px w eksporcie XML"
            )
    else:
        notes.append("Obiekty graficzne w regionie slajdu: 0 według warstwy XML PDF.")

    if all(word in normalized for word in ["attention", "interest", "action", "usage", "advocacy"]):
        notes.append(
            "Diagram customer journey/KPI: ATTENTION i INTEREST są w górnym rzędzie, "
            "ACTION w centrum, USAGE w dolnym lewym obszarze, ADVOCACY w dolnym prawym obszarze."
        )

    if "cecha" in normalized and "marketing tradycyjny" in normalized and "marketing internetowy" in normalized:
        notes.append(
            "Tabela porównawcza: kolumny CECHA, MARKETING TRADYCYJNY, MARKETING INTERNETOWY; "
            "wiersze obejmują m.in. grupy docelowe, kontakt z konsumentem, wiedzę o kliencie, "
            "personalizację, zaufanie, markę, promocję, dystrybucję, dostęp do informacji, zasięg, czas, organizację, kontrolę i koszty."
        )

    if "4p" in normalized:
        notes.append(
            "Diagram marketing mix: centralny punkt 4P, wokół którego rozmieszczono opisy produktu, ceny, dystrybucji i promocji online."
        )

    if "paid" in normalized and "owned" in normalized and "earned" in normalized:
        notes.append("Diagram/model mediów PESO: paid, owned, earned oraz zwykle shared/social media.")

    if "%" in raw_text or "proc." in normalized:
        notes.append("Slajd zawiera wartości procentowe/liczbowe; wszystkie czytelne liczby pozostawiono w transkrypcji RAW.")

    return notes


def source_page_image_range(slides: dict[int, dict]) -> str:
    pages = sorted({slide["pdf_page"] for slide in slides.values()})
    if not pages:
        return "brak"
    return f"{pages[0]}-{pages[-1]} ({len(pages)} stron PDF)"


def coverage_audit(slides: dict[int, dict]) -> dict:
    full_text = "\n".join(
        slide["raw_text"] + "\n" + MANUAL_VISUAL_TRANSCRIPTIONS.get(slide_number, {}).get("text", "")
        for slide_number, slide in slides.items()
    )
    knowledge_text = KNOWLEDGE_FILE.read_text(encoding="utf-8") if KNOWLEDGE_FILE.exists() else ""

    full_words = plain_words(full_text)
    knowledge_words = plain_words(knowledge_text)
    full_counter = Counter(full_words)
    knowledge_counter = Counter(knowledge_words)

    common_unique = set(full_counter) & set(knowledge_counter)
    full_unique = set(full_counter)
    knowledge_unique = set(knowledge_counter)
    common_total = sum(min(full_counter[word], knowledge_counter[word]) for word in common_unique)

    weak_slides = []
    knowledge_set = set(knowledge_words)
    for slide_number, slide in sorted(slides.items()):
        slide_words = [word for word in plain_words(slide["raw_text"]) if len(word) > 3]
        if not slide_words:
            coverage = 0
        else:
            coverage = sum(1 for word in slide_words if word in knowledge_set) / len(slide_words)
        if coverage < 0.35:
            weak_slides.append({"slide": slide_number, "coverage": round(coverage, 3), "title": slide_title(slide_number, slide["raw_text"])})

    return {
        "full_word_count": len(full_words),
        "knowledge_word_count": len(knowledge_words),
        "full_unique_words": len(full_unique),
        "knowledge_unique_words": len(knowledge_unique),
        "unique_overlap_ratio_vs_full": round(len(common_unique) / len(full_unique), 4) if full_unique else 0,
        "token_overlap_ratio_vs_full": round(common_total / len(full_words), 4) if full_words else 0,
        "weak_slide_coverage_count": len(weak_slides),
        "weak_slide_coverage": weak_slides[:30],
    }


def build_markdown(slides: dict[int, dict], assets: dict[int, dict], info: dict[str, str], audit: dict) -> str:
    present = set(slides)
    missing = sorted(EXPECTED_SLIDES - present)
    extra = sorted(present - EXPECTED_SLIDES)

    lines = [
        "# Marketing internetowy 2025-2 — pełna transkrypcja slajdów 1–128",
        "",
        "## Metadane i kontrola kompletności",
        "",
        f"- Źródło: `{SOURCE_PDF}`",
        f"- Data wygenerowania: {datetime.now().isoformat(timespec='seconds')}",
        f"- PDF Creator: {info.get('Creator', 'n/a')}",
        f"- PDF Producer: {info.get('Producer', 'n/a')}",
        f"- PDF pages: {info.get('Pages', 'n/a')}",
        f"- PDF page size: {info.get('Page size', 'n/a')}",
        f"- Zakres stron PDF wykorzystany w eksporcie: {source_page_image_range(slides)}",
        f"- Wykryte numery slajdów w PDF: {len(present)} / 128",
        f"- Brakujące numery slajdów w tym PDF: {missing if missing else 'brak'}",
        f"- Nadmiarowe numery slajdów: {extra if extra else 'brak'}",
        "",
        "Uwaga audytowa: źródłowy PDF jest handoutem PowerPoint na stronach A4, a nie plikiem PPTX. "
        "Zawiera widoczne ramki slajdów z numerami 1–128, ale w samym PDF brakuje kilku numerów "
        "slajdów wskazanych powyżej. Bez oryginalnego PPTX nie da się odzyskać treści slajdów, których PDF nie zawiera.",
        "",
        "## Audyt względem `marketing/baza_wiedzy.txt`",
        "",
        f"- Słowa w pełnym eksporcie: {audit['full_word_count']}",
        f"- Słowa w baza_wiedzy.txt: {audit['knowledge_word_count']}",
        f"- Unikalne słowa w pełnym eksporcie: {audit['full_unique_words']}",
        f"- Unikalne słowa w baza_wiedzy.txt: {audit['knowledge_unique_words']}",
        f"- Pokrycie unikalnych słów pełnego eksportu przez baza_wiedzy.txt: {audit['unique_overlap_ratio_vs_full']:.2%}",
        f"- Pokrycie wszystkich tokenów pełnego eksportu przez baza_wiedzy.txt: {audit['token_overlap_ratio_vs_full']:.2%}",
        f"- Slajdy słabo reprezentowane w baza_wiedzy.txt (<35% tokenów >3 znaki): {audit['weak_slide_coverage_count']}",
        "",
        "Największe luki względem bazy wiedzy:",
    ]

    if audit["weak_slide_coverage"]:
        for item in audit["weak_slide_coverage"]:
            lines.append(f"- Slajd {item['slide']}: {item['coverage']:.1%} — {item['title']}")
    else:
        lines.append("- brak dużych luk według progu audytu")

    lines.extend([
        "",
        "## Pełny eksport slajd po slajdzie",
        "",
        "Format każdego slajdu:",
        "- `RAW TRANSKRYPCJA`: tekst z `pdftotext -layout`, zachowujący kolumny, liczby, znaki i kolejność możliwie najbliżej PDF.",
        "- `OPIS WIZUALNY`: automatycznie przypisane obrazy/diagramy na podstawie warstwy XML PDF oraz rekonstrukcja najważniejszych układów.",
        "",
    ])

    for slide_number in range(1, 129):
        slide = slides.get(slide_number)
        if not slide:
            lines.extend(
                [
                    f"---",
                    "",
                    f"## Slajd {slide_number}",
                    "",
                    "**Status:** Brak widocznego slajdu o tym numerze w źródłowym PDF.",
                    "",
                    "Ten numer jest pominięty w handout PDF. Potrzebny oryginalny PPTX lub pełniejszy eksport, żeby odzyskać treść.",
                    "",
                ]
            )
            continue

        asset_info = assets.get(slide_number, {"image_count": 0, "images": []})
        visual_notes = describe_visuals(slide["raw_text"], asset_info)
        title = slide_title(slide_number, slide["raw_text"])
        manual = MANUAL_VISUAL_TRANSCRIPTIONS.get(slide_number)

        lines.extend(
            [
                "---",
                "",
                f"## Slajd {slide_number}: {title}",
                "",
                f"- PDF page: {slide['pdf_page']}",
                f"- Wykryte obiekty graficzne: {asset_info.get('image_count', 0)}",
                "",
                "### RAW TRANSKRYPCJA",
                "",
                "```text",
                slide["raw_text"],
                "```",
                "",
            ]
        )
        if manual:
            lines.extend(
                [
                    "### MANUALNA TRANSKRYPCJA Z OBRAZU / SCREENSHOTA",
                    "",
                    "```text",
                    manual["text"],
                    "```",
                    "",
                ]
            )

        lines.extend(
            [
                "### OPIS WIZUALNY / REKONSTRUKCJA",
                "",
            ]
        )
        for note in visual_notes:
            lines.append(f"- {note}")
        if manual:
            for note in manual["notes"]:
                lines.append(f"- {note}")
        lines.append("")

    return "\n".join(lines)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    info = pdfinfo()
    raw_layout = layout_text()
    raw_xml = xml_text()
    moved_images = move_generated_source_images()
    slides = parse_layout_slides(raw_layout)
    assets = parse_xml_slide_assets(raw_xml)
    audit = coverage_audit(slides)

    (WORK_DIR / "pdftotext_layout_raw.txt").write_text(raw_layout, encoding="utf-8")
    (WORK_DIR / "pdftohtml.xml").write_text(raw_xml, encoding="utf-8")

    markdown = build_markdown(slides, assets, info, audit)
    OUTPUT_FILE.write_text(markdown + "\n", encoding="utf-8")
    JSON_FILE.write_text(
        json.dumps(
            {
                "source": str(SOURCE_PDF),
                "pdfinfo": info,
                "extracted_image_files_moved": moved_images,
                "detected_slides": sorted(slides),
                "missing_slides": sorted(EXPECTED_SLIDES - set(slides)),
                "audit": audit,
                "slides": [
                    {
                        "slide": slide_number,
                        "pdf_page": slides[slide_number]["pdf_page"],
                        "title": slide_title(slide_number, slides[slide_number]["raw_text"]),
                        "image_count": assets.get(slide_number, {}).get("image_count", 0),
                    }
                    for slide_number in sorted(slides)
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"detected_slides={len(slides)}")
    print(f"missing_slides={sorted(EXPECTED_SLIDES - set(slides))}")
    print(f"output={OUTPUT_FILE}")
    print(f"manifest={JSON_FILE}")


if __name__ == "__main__":
    main()
