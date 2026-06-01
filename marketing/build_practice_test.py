from __future__ import annotations

import html
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
HTML_FILE = ROOT / "practice_test_21.html"
DB_FILE = ROOT / "practice_answer_database_21.json"


QUESTIONS = [
    {
        "question": "Pytanie 1: Co najlepiej charakteryzuje e-marketing?",
        "options": [
            "planowanie i realizację działań marketingowych w Internecie",
            "zaspokajanie potrzeb klientów przy równoczesnym osiąganiu celów organizacji",
            "wyłącznie ręczną sprzedaż poza Internetem",
            "wykorzystanie kanałów cyfrowych do komunikacji i dystrybucji wartości",
            "brak możliwości mierzenia efektów działań",
        ],
        "correct": [0, 1, 3],
    },
    {
        "question": "Pytanie 2: Klasyczny proces decyzyjny nabywcy obejmuje:",
        "options": [
            "świadomość",
            "poszukiwanie informacji",
            "ocenę alternatyw",
            "zakup",
            "ambasadorstwo jako osobny etap obowiązkowy",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 3: W nowoczesnej ścieżce klienta po etapie świadomości mogą wystąpić:",
        "options": [
            "zainteresowanie",
            "zakup",
            "użytkowanie",
            "ambasadorstwo",
            "magazynowanie zapasów",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 4: Które cechy są typowe dla promocji online?",
        "options": [
            "duży zasięg",
            "dwustronny i interaktywny kontakt z konsumentem",
            "mierzalność działań",
            "brak targetowania",
            "ograniczenie do jednego miejsca i czasu",
        ],
        "correct": [0, 1, 2],
    },
    {
        "question": "Pytanie 5: Jakie typy mediów obejmuje model PESO?",
        "options": [
            "paid",
            "earned",
            "shared",
            "owned",
            "borrowed",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 6: Jakie działania zwykle mieszczą się w SEM?",
        "options": [
            "SEO",
            "kampanie paid search",
            "działania zwiększające widoczność w wyszukiwarkach",
            "druk katalogów jako główny kanał",
            "wyłącznie mailing bez strony docelowej",
        ],
        "correct": [0, 1, 2],
    },
    {
        "question": "Pytanie 7: Kiedy mówimy o retargetingu?",
        "options": [
            "ponowne docieranie do osób, które były już na stronie",
            "wykorzystanie wcześniejszego zachowania użytkownika do emisji reklamy",
            "komunikację z osobami, które wykonały określoną akcję",
            "wysyłanie tej samej wiadomości do całej populacji bez segmentacji",
            "wyłącznie organiczne pozycjonowanie strony",
        ],
        "correct": [0, 1, 2],
    },
    {
        "question": "Pytanie 8: Na jakie kryteria warto patrzeć przy wyborze influencerów?",
        "options": [
            "dopasowanie do grupy docelowej",
            "wiarygodność w odniesieniu do tematu",
            "poziom zaangażowania społeczności",
            "zgodność z wartościami marki",
            "zupełny brak autentyczności obserwujących",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 9: Jakie KPI mogą pasować do etapu zainteresowania?",
        "options": [
            "liczba kliknięć",
            "liczba komentarzy",
            "CTR",
            "CPC",
            "stan magazynowy w hurtowni",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 10: Co mogą mierzyć wskaźniki advocacy?",
        "options": [
            "udział użytkowników, którzy udostępnili wpis",
            "relację udostępnień do liczby osób, które zobaczyły post",
            "skłonność odbiorców do rekomendowania lub wzmacniania przekazu",
            "wyłącznie koszt jednego kliknięcia",
            "liczbę wszystkich użytkowników Internetu w kraju",
        ],
        "correct": [0, 1, 2],
    },
    {
        "question": "Pytanie 11: Jakie działania mogą należeć do content marketingu?",
        "options": [
            "tworzenie wartościowych treści dla określonej grupy odbiorców",
            "dystrybucję treści w kanałach cyfrowych",
            "budowanie relacji i zaufania przez edukację",
            "publikowanie treści bez celu i bez odbiorcy",
            "całkowitą rezygnację z analizy efektów",
        ],
        "correct": [0, 1, 2],
    },
    {
        "question": "Pytanie 12: Co jest ważne w e-mail marketingu?",
        "options": [
            "segmentacja bazy",
            "personalizacja komunikatu",
            "zgoda odbiorcy i zgodność z zasadami prywatności",
            "mierzenie otwarć, kliknięć i konwersji",
            "wysyłka do przypadkowych adresów bez zgody",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 13: Do czego może służyć marketing w mediach społecznościowych?",
        "options": [
            "budowania społeczności",
            "obsługi dialogu z odbiorcami",
            "dystrybucji treści",
            "monitorowania reakcji i zaangażowania",
            "gwarantowania identycznej skuteczności każdej kampanii",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 14: Jakie dane często analizuje się w analityce internetowej?",
        "options": [
            "źródła ruchu",
            "konwersje",
            "zachowanie użytkowników na stronie",
            "współczynniki klikalności i kosztów",
            "wyłącznie kolor logo konkurencji",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 15: Na czym może opierać się dobre targetowanie kampanii?",
        "options": [
            "cechach demograficznych",
            "zainteresowaniach",
            "zachowaniach użytkowników",
            "kontekście emisji komunikatu",
            "losowaniu odbiorców bez żadnych kryteriów",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 16: Jakie są podstawowe zalety reklamy online?",
        "options": [
            "możliwość optymalizacji kampanii",
            "mierzalność wyników",
            "szybka modyfikacja komunikatu",
            "precyzyjniejsze kierowanie przekazu",
            "brak jakichkolwiek danych o odbiorcach",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 17: Z czym są związane działania SEO?",
        "options": [
            "treścią strony",
            "strukturą i techniczną dostępnością strony",
            "linkowaniem i autorytetem domeny",
            "dopasowaniem do intencji użytkownika",
            "kupowaniem każdej pozycji organicznej w aukcji reklamowej",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 18: Co powinien wspierać landing page w kampanii?",
        "options": [
            "jasny cel konwersji",
            "spójność z komunikatem reklamy",
            "czytelne wezwanie do działania",
            "pomiar efektów kampanii",
            "ukrycie najważniejszej akcji przed użytkownikiem",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 19: Jakie elementy są istotne w lejku marketingowym?",
        "options": [
            "pozyskanie uwagi",
            "budowanie zainteresowania",
            "doprowadzenie do działania lub konwersji",
            "utrzymanie relacji po zakupie",
            "ignorowanie etapu po zakupie w każdej branży",
        ],
        "correct": [0, 1, 2, 3],
    },
    {
        "question": "Pytanie 20: Na czym może bazować optymalizacja kampanii online?",
        "options": [
            "testach wariantów komunikatu",
            "analizie kosztu i jakości ruchu",
            "porównaniu konwersji między kanałami",
            "dopasowaniu stawek, kreacji i grup odbiorców",
            "całkowitym braku danych o wynikach",
        ],
        "correct": [0, 1, 2, 3],
    },
]


STYLE = """
body{margin:0;background:#f6f7f9;color:#102529;font-family:Arial,sans-serif;font-size:18px}
.page{display:grid;grid-template-columns:220px minmax(0,1fr);gap:32px;padding:28px 40px}
.info{border:1px solid #c7d0d9;border-radius:3px;background:#fff;padding:18px 16px;align-self:start;position:sticky;top:18px}
.info h3{margin:0 0 18px;font-size:22px}.state,.grade{margin:14px 0}.questionflag{color:#2d7437;margin-top:20px}
.que{margin-bottom:28px}.formulation{background:#e6f5f7;border-radius:10px;padding:28px 36px}
.qtext{font-size:25px;line-height:1.25;margin-bottom:28px}.answer{display:grid;gap:16px;max-width:980px}
.r0,.r1{display:grid;grid-template-columns:22px 34px minmax(0,1fr);align-items:start;gap:14px;min-height:30px}
input[type=checkbox]{width:18px;height:18px;margin-top:3px}.answernumber{font-weight:700}label{line-height:1.35}
.feedback{display:none;margin-top:18px;border-radius:8px;padding:18px 22px;background:#fff1d9;color:#98651d;font-size:20px}
.feedback.visible{display:block}.correct .formulation{background:#e9f8ef}.incorrect .formulation{background:#faeeee}
.submitbtns{display:flex;align-items:center;gap:12px;padding:0 40px 44px 292px}
.submitbtns input{border:0;border-radius:4px;background:#0f6cbf;color:white;padding:12px 18px;font-size:16px}
.submitbtns input[name=next]{background:#315f75}#summary{font-weight:700;margin-left:8px}
"""


def answer_letter(index: int) -> str:
    return f"{chr(97 + index)}."


def render_question(index: int, item: dict) -> str:
    correct_ids = ",".join([f"q{index}_answer{option_index}" for option_index in item["correct"]])
    rows = []
    for option_index, option in enumerate(item["options"]):
        row_class = "r0" if option_index % 2 == 0 else "r1"
        input_id = f"q{index}_answer{option_index}"
        rows.append(
            f'<div class="{row_class}"><input type="checkbox" name="{input_id}" id="{input_id}">'
            f'<span class="answernumber">{answer_letter(option_index)}</span>'
            f'<label for="{input_id}">{html.escape(option)}</label></div>'
        )

    correct_text = ", ".join([item["options"][option_index] for option_index in item["correct"]])
    return f"""
    <div id="question-local-{index}" class="que multichoice deferredfeedback" data-correct="{correct_ids}">
      <div class="page">
        <div class="info">
          <h3 class="no">Pytanie <span class="qno">{index}</span></h3>
          <div class="state">Jeszcze nie sprawdzono</div>
          <div class="grade">Punkty: 0,00 z 1,00</div>
          <div class="questionflag">Oflaguj pytanie</div>
        </div>
        <div class="content">
          <div class="formulation clearfix">
            <div class="qtext">{html.escape(item["question"])}</div>
            <fieldset class="ablock no-overflow visual-scroll-x">
              <div class="answer">
                {"".join(rows)}
              </div>
            </fieldset>
          </div>
          <div class="outcome clearfix">
            <div class="feedback"><div class="rightanswer">Poprawna odpowiedź: {html.escape(correct_text)}</div></div>
          </div>
        </div>
      </div>
    </div>"""


def build_html() -> str:
    questions_html = "\n".join(render_question(index, item) for index, item in enumerate(QUESTIONS, start=1))
    return f"""<!doctype html>
<html lang="pl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Marketing internetowy - test próbny 21</title>
  <style>{STYLE}</style>
</head>
<body>
  <form id="quiz-form" class="questionflagsaveform" autocomplete="off">
    {questions_html}
    <div class="submitbtns">
      <input type="submit" value="Sprawdź">
      <input type="button" name="next" value="następna strona">
      <span id="summary"></span>
    </div>
  </form>
  <script>
    const sorted = (items) => items.slice().sort();
    document.querySelector("#quiz-form").addEventListener("submit", (event) => {{
      event.preventDefault();
      let correctCount = 0;
      const questions = [...document.querySelectorAll(".que")];
      for (const block of questions) {{
        const expected = sorted(block.dataset.correct.split(","));
        const checked = sorted([...block.querySelectorAll("input:checked")].map((input) => input.id));
        const isCorrect = checked.length === expected.length && checked.every((id, index) => id === expected[index]);
        if (isCorrect) correctCount += 1;
        block.querySelector(".state").textContent = isCorrect ? "Poprawnie" : "Niepoprawnie";
        block.querySelector(".grade").textContent = `Punkty: ${{isCorrect ? "1,00" : "0,00"}} z 1,00`;
        block.querySelector(".feedback").classList.add("visible");
        block.classList.toggle("correct", isCorrect);
        block.classList.toggle("incorrect", !isCorrect);
      }}
      document.querySelector("#summary").textContent = `Wynik: ${{correctCount}}/${{questions.length}}`;
    }});
    document.querySelector('input[name="next"]').addEventListener("click", (event) => {{
      event.currentTarget.name = "finish";
      event.currentTarget.value = "zakończ podejście";
    }});
  </script>
</body>
</html>
"""


def build_database() -> list[dict]:
    database = []
    for index, item in enumerate(QUESTIONS, start=1):
        correct_answers = [item["options"][option_index] for option_index in item["correct"]]
        database.append(
            {
                "page": index,
                "question": item["question"],
                "correct_answers": correct_answers,
            }
        )
    return database


def main() -> None:
    HTML_FILE.write_text(build_html(), encoding="utf-8")
    DB_FILE.write_text(json.dumps(build_database(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"questions={len(QUESTIONS)}")
    print(f"html={HTML_FILE}")
    print(f"database={DB_FILE}")


if __name__ == "__main__":
    main()
