# -*- coding: utf-8 -*-
"""Walidator practice_test_tricky.html — sprawdza test 'na wszelki wypadek'.
Trzy warstwy kontroli:
  A. STRUKTURA  – unikalne id, data-correct wskazuje istniejace inputy, sekwencja liter, obecnosc JS.
  B. LOGIKA     – feedback 'Poprawna odpowiedz' == etykiety z data-correct; brak duplikatow/ambiwalencji;
                  niezalezny KLUCZ ODPOWIEDZI (double-entry) zgodny z data-correct.
  C. PUNKTACJA  – symulacja logiki JS: dokladny zestaw => 1 pkt; pusty/wszystko/podzbior => 0 pkt.
  D. FAKTY      – kluczowe wartosci z poprawnych odpowiedzi wystepuja w transkrypcie zrodlowym.
"""
import re, sys, unicodedata, html as _html

HTML = 'practice_test_tricky.html'
SRC  = 'slide_export_audit/marketing_internetowy_128_slides_full_transcript.md'

# ---- Niezalezny KLUCZ ODPOWIEDZI (wpisany recznie, nie z generatora) ----
# qno -> lista fragmentow etykiet, ktore POWINNY byc poprawne (po jednym na poprawna opcje)
KEY = {
 1: ["Philip Kotler"],
 2: ["Peter Drucker"],
 3: ["Grzegorz Mazurek"],
 4: ["internetowy: 0,90 s", "prasowy: 1,17 s"],
 5: ["SEM — 29,2%"],
 6: ["27,1 mln", "71,3% populacji"],
 7: ["36/70 pkt"],
 8: ["91–100 pkt"],
 9: ["Online PR", "SEM (SEO)"],
 10: ["Strona internetowa", "E-mail marketing", "Mobile marketing"],
 11: ["Celebrities (0,244)"],
 12: ["Live transmissions (0,283)"],
 13: ["CPM — koszt za 1000 odsłon", "CPC — koszt za kliknięcie", "CPA — koszt za określoną akcję"],
 14: ["CPL — cost per lead", "CPS — cost per sales"],
 15: ["technologiczne", "demograficzne", "behawioralne"],
 16: ["Polska ~32%", "światowa ~31%", "Ghana"],
 17: ["NANO: 1K–10K", "MEGA: 1M+", "MICRO: 10K–100K"],
 18: ["najwyższe ER mają nano", "fałszowania liczby obserwujących mają mega"],
 19: ["Computers in Human Behavior", "Journal of Research in Interactive Marketing", "Journal of Marketing Communications"],
 20: ["Polska ~61%", "światowa ~72%", "Nigeria"],
}

# ---- Fakty, ktore MUSZA wystapic w transkrypcie (normalizacja usuwa zlamania wierszy) ----
FACTS = [
 "meeting needs", "make selling", "unnecessary",                      # cytaty Kotler/Drucker
 "Grzegorz Mazurek",
 "0,90", "1,17", "eyetracker",                                        # slajd 48
 "29,2%", "25,5%",                                                    # pie IAB
 "27,1 mln", "71,3%",                                                 # social PL
 "36/70", "91-",                                                      # zaliczenie/oceny
 "0,244", "0,283",                                                    # Bianchi rates
 "Cost per mille", "Cost per click", "Cost per action", "cost per lead",
 "Computers in Human Behavior", "Journal of Marketing Communications",
 "youtuberzy", "Influencer Marketing Hub",
]

def norm(s):
    s = unicodedata.normalize('NFC', s)
    return re.sub(r'\s+', ' ', s)

errs, warns, oks = [], [], []
def err(m): errs.append(m)
def warn(m): warns.append(m)
def ok(m): oks.append(m)

t = open(HTML, encoding='utf-8').read()

# rozbij na bloki pytan
qblocks = {}
for m in re.finditer(r'id="question-local-(\d+)"[^>]*data-correct="([^"]*)"(.*?)(?=id="question-local-|<div class="submitbtns")',
                     t, flags=re.S):
    qblocks[int(m.group(1))] = (m.group(2), m.group(3))

# --- A. STRUKTURA ---
all_ids = re.findall(r'<input[^>]*id="([^"]+)"', t)
dups = {x for x in all_ids if all_ids.count(x) > 1}
(err if dups else ok)(f"id inputow unikalne ({len(all_ids)} szt.)" + (f" — DUPLIKATY: {dups}" if dups else ""))

label_fors = re.findall(r'<label for="([^"]+)"', t)
if set(label_fors) != set(all_ids):
    err(f"label.for != input.id (brakuje: {set(all_ids)^set(label_fors)})")
else:
    ok("kazdy input ma dokladnie jeden powiazany <label for>")

(err if not re.search(r'addEventListener\("submit"', t) else ok)("obecny listener submit (logika JS)")
(err if t.count('id="question-local-') != 20 else ok)(f"liczba pytan = {t.count('id=\"question-local-')}")

# pomocnicze: etykiety opcji w bloku
def options(qno):
    _, body = qblocks[qno]
    opts = {}
    for mm in re.finditer(rf'id="(q{qno}_answer(\d+))">.*?<label[^>]*>(.*?)</label>', body, flags=re.S):
        opts[mm.group(1)] = _html.unescape(mm.group(3)).strip()
    return opts

for qno in range(1, 21):
    if qno not in qblocks:
        err(f"Q{qno}: brak bloku pytania"); continue
    dc_raw, body = qblocks[qno]
    dc = [x for x in dc_raw.split(',') if x]
    opts = options(qno)
    # data-correct wskazuje istniejace inputy
    missing = [x for x in dc if x not in opts]
    if missing: err(f"Q{qno}: data-correct wskazuje nieistniejace id: {missing}")
    # litery sekwencyjne a,b,c...
    idxs = sorted(int(k.split('answer')[1]) for k in opts)
    if idxs != list(range(len(idxs))): err(f"Q{qno}: numeracja opcji nieciagla: {idxs}")
    # B. logika: min 1 poprawna, nie wszystkie
    if len(dc) == 0: err(f"Q{qno}: ZERO poprawnych odpowiedzi")
    elif len(dc) == len(opts): warn(f"Q{qno}: wszystkie opcje oznaczone jako poprawne")
    # duplikaty tekstu opcji
    texts = list(opts.values())
    if len(texts) != len(set(texts)): err(f"Q{qno}: zduplikowane etykiety opcji")
    # feedback == etykiety data-correct
    fb = re.search(r'Poprawna odpowiedź:\s*(.*?)</div>', body, flags=re.S)
    if not fb: err(f"Q{qno}: brak tekstu 'Poprawna odpowiedź'")
    else:
        shown = norm(_html.unescape(fb.group(1)))
        expected = norm(', '.join(opts[i] for i in dc))
        if shown != expected:
            err(f"Q{qno}: feedback != data-correct\n     feedback: {shown}\n     data-cor: {expected}")
    # C. punktacja (symulacja JS: posortowane zbiory rowne)
    def graded(selected): return sorted(selected) == sorted(dc)
    if not graded(dc): err(f"Q{qno}: dokladny zestaw nie zalicza (blad symulacji)")
    if dc and graded([]): err(f"Q{qno}: pusty wybor zalicza (!?)")
    if len(dc) < len(opts) and graded(list(opts)): err(f"Q{qno}: zaznaczenie wszystkiego zalicza (!?)")
    # B. niezalezny klucz
    if qno in KEY:
        keyset = set()
        for frag in KEY[qno]:
            hit = [i for i, txt in opts.items() if frag in txt]
            if len(hit) != 1:
                err(f"Q{qno}: klucz '{frag}' pasuje do {len(hit)} opcji (oczekiwano 1)")
            else: keyset.add(hit[0])
        if keyset and keyset != set(dc):
            kt = ', '.join(sorted(opts[i] for i in keyset))
            dt = ', '.join(sorted(opts[i] for i in dc))
            err(f"Q{qno}: KLUCZ != data-correct\n     klucz:     {kt}\n     w tescie:  {dt}")

if all(q in KEY for q in range(1,21)) and not [e for e in errs if 'KLUCZ' in e]:
    ok("niezalezny klucz odpowiedzi (double-entry) zgodny z data-correct dla 20/20 pytan")

# --- D. FAKTY vs transkrypt ---
try:
    src = norm(open(SRC, encoding='utf-8').read())
    miss = [f for f in FACTS if norm(f) not in src]
    if miss: warn(f"fakty nieodnalezione w transkrypcie (sprawdz recznie): {miss}")
    else: ok(f"wszystkie {len(FACTS)} kluczowe fakty obecne w transkrypcie zrodlowym")
except FileNotFoundError:
    warn(f"nie znaleziono transkryptu {SRC} — pominieto kontrole faktow")

# --- RAPORT ---
print("="*64)
print(" WALIDACJA practice_test_tricky.html")
print("="*64)
for m in oks:   print("  [OK]  ", m)
for m in warns: print("  [WARN]", m)
for m in errs:  print("  [ERR] ", m)
print("-"*64)
print(f" PASS: {len(oks)}   WARN: {len(warns)}   ERR: {len(errs)}")
print("="*64)
sys.exit(1 if errs else 0)
