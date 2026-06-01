# -*- coding: utf-8 -*-
"""Финальный оффлайн-аудит расширения Marketing Transcript Quiz Assistant.
Проверяет целостность файлов, манифест, чанки, согласованность дефолтов и
наличие ключевых фактов в базе. Сетевые/браузерные вещи — отдельным чек-листом."""
import json, re, io, os, sys

ERR, WARN, OK = [], [], []
def err(m): ERR.append(m)
def warn(m): WARN.append(m)
def ok(m): OK.append(m)

# ---------- 1. файлы на месте ----------
NEEDED = ["manifest.json", "background.js", "content.js", "gemini_client.js",
          "transcript_retrieval.js", "options.html", "options.js",
          "data/transcript_chunks.json"]
for f in NEEDED:
    (ok if os.path.exists(f) else err)(f"файл присутствует: {f}")

# ---------- 2. manifest ----------
mani = json.load(open("manifest.json", encoding="utf-8"))
(ok if mani.get("manifest_version") == 3 else err)("manifest_version = 3")
cs = (mani.get("content_scripts") or [{}])[0]
(ok if "content.js" in (cs.get("js") or []) else err)("content_scripts → content.js")
(ok if mani.get("background", {}).get("service_worker") == "background.js" else err)("service_worker = background.js")
(ok if any("generativelanguage" in h for h in mani.get("host_permissions", [])) else err)("host_permissions → Gemini endpoint")
(ok if "storage" in mani.get("permissions", []) else err)("permissions → storage")
war = mani.get("web_accessible_resources", [])
flat = [r for blk in war for r in blk.get("resources", [])]
(ok if "data/transcript_chunks.json" in flat else err)("web_accessible_resources → data/transcript_chunks.json")

# ---------- 3. чанки ----------
chunks = json.load(open("data/transcript_chunks.json", encoding="utf-8"))
(ok if len(chunks) == 128 else err)(f"чанков ровно 128 (факт: {len(chunks)})")
ids = [c["id"] for c in chunks]
(ok if len(ids) == len(set(ids)) else err)("id чанков уникальны")
slides = [c["slide"] for c in chunks]
(ok if sorted(slides) == list(range(1, 129)) else err)("слайды 1..128 присутствуют без пропусков")
empty = [c["slide"] for c in chunks if not c["text"].strip() or "Slajd" not in c["text"][:12]]
(ok if not empty else err)(f"у всех чанков непустой корректный text" + (f" — проблемные: {empty}" if empty else ""))
MISSING = {16, 18, 28, 36, 45, 57, 62, 89}
bad_missing = [c["slide"] for c in chunks if c["slide"] in MISSING and "Status" not in c["text"]]
(ok if not bad_missing else warn)("8 отсутствующих слайдов помечены Status" + (f" — без метки: {bad_missing}" if bad_missing else ""))

# ---------- 4. ключевые факты есть в базе (модель сможет их прочитать) ----------
blob = "\n".join(c["text"] for c in chunks)
FACTS = {
    "слайд 48 (czas oglądania)": ["0,90", "1,17"],
    "слайд 52 (ad blockers рейтинг)": ["Ghana 6,6", "POLSKA 32,1", "Indonezja 39,7"],
    "слайд 59 (social PL)": ["27,1 mln", "71,3%"],
    "слайд 65 (źródło o markach)": ["Nigeria 98,7", "Belgia 41,3"],
    "слайд 20 (top strony)": ["GOOGLE.COM", "ALLEGRO.PL"],
    "слайд 76 (Bianchi rates)": ["0,283", "0,244"],
    "слайд 100 (typy influencerów)": ["youtuberzy", "streamerzy"],
    "слайд 101 (platformy)": ["57,1%", "11,6%"],
    "слайд 104 (obserwujący)": ["Filipiny", "Rosja 6,7"],
    "слайд 108 (ER)": ["2,19", "1,73"],
    "слайд 111 (fraud)": ["58,5%"],
    "слайд 121 (formaty reklamy)": ["SEM", "29,2%", "Ogłoszenia"],
    "цитаты Kotler/Drucker": ["meeting needs", "make selling"],
}
for label, needles in FACTS.items():
    miss = [n for n in needles if n not in blob]
    (ok if not miss else err)(f"факты в базе — {label}" + (f" | НЕТ: {miss}" if miss else ""))

# ---------- 5. согласованность дефолтов между файлами ----------
bg = io.open("background.js", encoding="utf-8").read()
oj = io.open("options.js", encoding="utf-8").read()
oh = io.open("options.html", encoding="utf-8").read()

def grab(pattern, text):
    m = re.search(pattern, text)
    return m.group(1) if m else None

bg_model = grab(r'modelChain:\s*"([^"]+)"', bg)
oj_model = grab(r'modelChain:\s*"([^"]+)"', oj)
oh_model = grab(r'<textarea id="modelChain"[^>]*>([^<]+)</textarea>', oh)
(ok if bg_model == oj_model == oh_model else warn)(
    f"дефолтная цепочка моделей согласована (bg/options.js/html)"
    + ("" if bg_model == oj_model == oh_model else f" | bg={bg_model} oj={oj_model} oh={oh_model}"))
# не должно быть несуществующих моделей в дефолтах
for bad in ("gemini-3.1-pro", "gemini-3.5-flash"):
    present = any(bad in (bg_model or "") for _ in [0]) or bad in (oj_model or "") or bad in (oh_model or "")
    (warn if present else ok)(f"в дефолтах нет несуществующей модели '{bad}'")

bg_trig = grab(r'triggerWords:\s*"([^"]+)"', bg)
oj_trig = grab(r'triggerWords:\s*"([^"]+)"', oj)
(ok if bg_trig == oj_trig else warn)(f"trigger words согласованы" + ("" if bg_trig == oj_trig else f" | bg={bg_trig} oj={oj_trig}"))

# ---------- 6. ключевые механизмы на месте ----------
gc = io.open("gemini_client.js", encoding="utf-8").read()
(ok if "safeParseGemini" in gc and "maxOutputTokens: 8192" in gc else err)("устойчивый парсер + бюджет токенов 8192")
(ok if "пинг-понг" in bg and "trustModel" in bg else err)("ping-pong loop + trustModel в background.js")
(ok if "retrieveEvidenceMulti" in io.open("transcript_retrieval.js", encoding="utf-8").read() else err)("multi-query RAG (retrieveEvidenceMulti)")
ct = io.open("content.js", encoding="utf-8").read()
(ok if "viewportScore" in ct else err)("выбор вопроса по вьюпорту (viewportScore)")

# ---------- отчёт ----------
print("=" * 60)
print(" ФИНАЛЬНЫЙ ОФФЛАЙН-АУДИТ")
print("=" * 60)
for m in OK:   print("  [OK]  ", m)
for m in WARN: print("  [WARN]", m)
for m in ERR:  print("  [ERR] ", m)
print("-" * 60)
print(f" PASS={len(OK)}  WARN={len(WARN)}  ERR={len(ERR)}")
print("=" * 60)
sys.exit(1 if ERR else 0)
