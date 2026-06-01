# -*- coding: utf-8 -*-
"""Generuje test HTML (multi-select, styl Moodle) z malymi, precyzyjnymi i
podchwytliwymi pytaniami. Fakty pochodza z marketing_internetowy_128_slides_full_transcript.md.
Opcje oznaczone (True) sa poprawne. Punktacja: trzeba zaznaczyc DOKLADNIE wszystkie poprawne i zadnej blednej."""
import html, io

# (stem, [(tekst, czy_poprawna), ...])
Q = [
 ("„Meeting needs profitably” — czyje to ujęcie marketingu?",
  [("Philip Kotler", True), ("Peter Drucker", False), ("Grzegorz Mazurek", False),
   ("Theodore Levitt", False), ("Seth Godin", False)]),

 ("„Celem marketingu jest sprawienie, by sprzedawanie stało się zbędne” — kto?",
  [("Peter Drucker", True), ("Philip Kotler", False), ("Grzegorz Mazurek", False),
   ("David Ogilvy", False)]),

 ("Definicja e-marketingu („proces planowania… działań marketingowych w Internecie…”) pochodzi od:",
  [("Grzegorz Mazurek", True), ("Philip Kotler", False), ("Ewa Frąckiewicz", False),
   ("Dariusz Kaznowski", False)]),

 ("Reklama online – łączny czas oglądania (PBC 2017). Zaznacz prawidłowe wartości:",
  [("kontent internetowy: 0,90 s", True), ("kontent prasowy: 1,17 s", True),
   ("kontent internetowy: 1,17 s", False), ("kontent prasowy: 0,90 s", False)]),

 ("Udział cyfrowych formatów reklamowych w Polsce (IAB) — największy udział ma:",
  [("SEM — 29,2%", True), ("Display — 25,5%", False), ("Ogłoszenia — 20,3%", False),
   ("Wideo — 19,2%", False)]),

 ("Media społecznościowe w Polsce (DataReportal). Zaznacz prawdziwe:",
  [("27,1 mln użytkowników", True), ("71,3% populacji", True),
   ("17,1 mln użytkowników", False), ("61,3% populacji", False)]),

 ("Zaliczenie — minimalny wynik testu wymagany do zaliczenia:",
  [("36/70 pkt", True), ("35/70 pkt", False), ("51/70 pkt", False), ("30/70 pkt", False)]),

 ("Zaliczenie — ocena bardzo dobra (5) odpowiada przedziałowi:",
  [("91–100 pkt", True), ("90–100 pkt", False), ("81–90 pkt", False), ("71–80 pkt", False)]),

 ("Model PESO — do EARNED MEDIA należą:",
  [("Online PR", True), ("SEM (SEO)", True), ("Reklama online", False),
   ("Strona internetowa", False), ("Social media", False)]),

 ("Model PESO — do OWNED MEDIA należą:",
  [("Strona internetowa", True), ("E-mail marketing", True), ("Mobile marketing", True),
   ("Social media", False), ("Online PR", False)]),

 ("Bianchi (2019) — najwyższy WSKAŹNIK UDOSTĘPNIEŃ (share rate) ma kategoria:",
  [("Celebrities (0,244)", True), ("Live transmissions (0,050)", False),
   ("External articles (0,169)", False), ("Contests (0,113)", False)]),

 ("Bianchi (2019) — najwyższy WSKAŹNIK KOMENTARZY (comment rate) ma kategoria:",
  [("Live transmissions (0,283)", True), ("Celebrities (0,040)", False),
   ("Contests (0,123)", False), ("Product characteristics (0,031)", False)]),

 ("Modele rozliczeń reklamy online — zaznacz prawidłowe dopasowania:",
  [("CPM — koszt za 1000 odsłon", True), ("CPC — koszt za kliknięcie", True),
   ("CPA — koszt za określoną akcję", True), ("CPM — koszt za kliknięcie", False),
   ("Flat fee — płatność za 1000 odsłon", False)]),

 ("Odmiany modelu CPA (cost per action) to:",
  [("CPL — cost per lead", True), ("CPS — cost per sales", True),
   ("CPC — cost per click", False), ("CPM — cost per mille", False)]),

 ("Kryteria targetowania reklamy online (Kaznowski 2007):",
  [("technologiczne", True), ("demograficzne", True), ("behawioralne", True),
   ("psychograficzne", False), ("geolokalizacyjne", False)]),

 ("Korzystanie z ad blockerów (Digital 2025). Zaznacz prawdziwe:",
  [("Polska ~32%", True), ("średnia światowa ~31%", True),
   ("najniższy wskaźnik: Ghana (~6,6%)", True),
   ("Polska ~21%", False), ("najwyższy wskaźnik: Japonia", False)]),

 ("Typy influencerów wg liczby obserwujących (piramida). Zaznacz prawidłowe:",
  [("NANO: 1K–10K", True), ("MEGA: 1M+", True), ("MICRO: 10K–100K", True),
   ("MACRO: 100K–250K", False), ("MEDIUM: 250K–1M", False)]),

 ("Zaangażowanie a wielkość influencera (HypeAuditor). Zaznacz prawdziwe:",
  [("najwyższe ER mają nano-influencerzy", True),
   ("najwyższy odsetek fałszowania liczby obserwujących mają mega/celebrities", True),
   ("najwyższe ER mają mega-influencerzy", False),
   ("fałszowanie obserwujących najczęstsze u nano", False)]),

 ("Bianchi jest recenzentką czasopism naukowych:",
  [("„Computers in Human Behavior”", True), ("„Journal of Research in Interactive Marketing”", True),
   ("„Journal of Marketing Communications”", True), ("„Journal of Marketing”", False),
   ("„Harvard Business Review”", False)]),

 ("Media społecznościowe jako źródło informacji o markach (Digital 2026). Zaznacz prawdziwe:",
  [("Polska ~61%", True), ("średnia światowa ~72%", True),
   ("najwyżej: Nigeria (~99%)", True), ("Polska ~72%", False)]),
]

CSS = """body{margin:0;background:#f6f7f9;color:#102529;font-family:Arial,sans-serif;font-size:18px}
.page{display:grid;grid-template-columns:220px minmax(0,1fr);gap:32px;padding:28px 40px}
.info{border:1px solid #c7d0d9;border-radius:3px;background:#fff;padding:18px 16px;align-self:start;position:sticky;top:18px}
.info h3{margin:0 0 18px;font-size:22px}.state,.grade{margin:14px 0}.questionflag{color:#2d7437;margin-top:20px}
.intro{background:#fff;border:1px solid #c7d0d9;border-radius:8px;margin:24px 40px 0;padding:18px 24px}
.intro h1{margin:0 0 8px;font-size:24px}.intro p{margin:6px 0;font-size:16px;color:#3a4a52}
.que{margin-bottom:28px}.formulation{background:#e6f5f7;border-radius:10px;padding:24px 32px}
.qtext{font-size:22px;line-height:1.25;margin-bottom:24px}.answer{display:grid;gap:14px;max-width:980px}
.r0,.r1{display:grid;grid-template-columns:22px 34px minmax(0,1fr);align-items:start;gap:14px;min-height:30px}
input[type=checkbox]{width:18px;height:18px;margin-top:3px}.answernumber{font-weight:700}label{line-height:1.35}
.feedback{display:none;margin-top:18px;border-radius:8px;padding:16px 20px;background:#fff1d9;color:#98651d;font-size:18px}
.feedback.visible{display:block}.correct .formulation{background:#e9f8ef}.incorrect .formulation{background:#faeeee}
.submitbtns{display:flex;align-items:center;gap:12px;padding:0 40px 44px 292px}
.submitbtns input{border:0;border-radius:4px;background:#0f6cbf;color:white;padding:12px 18px;font-size:16px;cursor:pointer}
.submitbtns input[name=next]{background:#315f75}#summary{font-weight:700;margin-left:8px;font-size:20px}"""

JS = """const sorted = (items) => items.slice().sort();
document.querySelector("#quiz-form").addEventListener("submit", (event) => {
  event.preventDefault();
  let correctCount = 0;
  const questions = [...document.querySelectorAll(".que")];
  for (const block of questions) {
    const expected = sorted(block.dataset.correct.split(","));
    const checked = sorted([...block.querySelectorAll("input:checked")].map((input) => input.id));
    const isCorrect = checked.length === expected.length && checked.every((id, index) => id === expected[index]);
    if (isCorrect) correctCount += 1;
    block.querySelector(".state").textContent = isCorrect ? "Poprawnie" : "Niepoprawnie";
    block.querySelector(".grade").textContent = `Punkty: ${isCorrect ? "1,00" : "0,00"} z 1,00`;
    block.querySelector(".feedback").classList.add("visible");
    block.classList.toggle("correct", isCorrect);
    block.classList.toggle("incorrect", !isCorrect);
  }
  const s = document.querySelector("#summary");
  s.textContent = `Wynik: ${correctCount}/${questions.length}`;
  window.scrollTo({top:0,behavior:"smooth"});
});
document.querySelector('input[name="next"]').addEventListener("click", (event) => {
  event.currentTarget.name = "finish";
  event.currentTarget.value = "zakończ podejście";
});"""

def esc(s): return html.escape(s, quote=True)

blocks = []
for qi, (stem, opts) in enumerate(Q, 1):
    correct_ids = [f"q{qi}_answer{oi}" for oi, (_, ok) in enumerate(opts) if ok]
    correct_txt = [t for t, ok in opts if ok]
    rows = []
    for oi, (txt, ok) in enumerate(opts):
        rid = f"q{qi}_answer{oi}"
        letter = "abcdefgh"[oi]
        rows.append(
            f'<div class="r{oi%2}"><input type="checkbox" name="{rid}" id="{rid}">'
            f'<span class="answernumber">{letter}.</span>'
            f'<label for="{rid}">{esc(txt)}</label></div>')
    blocks.append(f"""    <div id="question-local-{qi}" class="que multichoice deferredfeedback" data-correct="{','.join(correct_ids)}">
      <div class="page">
        <div class="info">
          <h3 class="no">Pytanie <span class="qno">{qi}</span></h3>
          <div class="state">Jeszcze nie sprawdzono</div>
          <div class="grade">Punkty: 0,00 z 1,00</div>
          <div class="questionflag">Oflaguj pytanie</div>
        </div>
        <div class="content">
          <div class="formulation clearfix">
            <div class="qtext">Pytanie {qi}: {esc(stem)}</div>
            <fieldset class="ablock no-overflow visual-scroll-x">
              <div class="answer">
                {''.join(rows)}
              </div>
            </fieldset>
          </div>
          <div class="outcome clearfix">
            <div class="feedback"><div class="rightanswer">Poprawna odpowiedź: {esc(', '.join(correct_txt))}</div></div>
          </div>
        </div>
      </div>
    </div>""")

doc = f"""<!doctype html>
<html lang="pl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Marketing internetowy — test podchwytliwy</title>
  <style>
{CSS}
  </style>
</head>
<body>
  <div class="intro">
    <h1>Marketing internetowy — test podchwytliwy 🪤</h1>
    <p>{len(Q)} pytań wielokrotnego wyboru. Małe, precyzyjne i podchwytliwe — uważaj na bliskie liczby i zamienione nazwiska.</p>
    <p><b>Punktacja:</b> 1 pkt za pytanie tylko gdy zaznaczysz <b>dokładnie</b> wszystkie poprawne odpowiedzi i żadnej błędnej. Niektóre pytania mają jedną poprawną odpowiedź, inne kilka.</p>
  </div>
  <form id="quiz-form" class="questionflagsaveform" autocomplete="off">
{chr(10).join(blocks)}
    <div class="submitbtns">
      <input type="submit" value="Sprawdź">
      <input type="button" name="next" value="następna strona">
      <span id="summary"></span>
    </div>
  </form>
  <script>
{JS}
  </script>
</body>
</html>"""

with io.open("practice_test_tricky.html", "w", encoding="utf-8") as f:
    f.write(doc)
print("Wrote practice_test_tricky.html with", len(Q), "questions")
multi = sum(1 for _, o in Q if sum(1 for _, ok in o if ok) > 1)
print("single-correct:", len(Q)-multi, "| multi-correct:", multi)
