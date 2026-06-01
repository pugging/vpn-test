# Marketing Knowledge Base

Source file:
- `source/Marketing internetowy 2025-2.pdf`

Generated files:
- `baza_wiedzy.txt` — cleaned knowledge base extracted from the PDF.
- `flashcards.txt` — question/answer cards generated from extracted slide text.
- `answer_database.json` — empty answer database for future marketing quiz answers.
- `practice_test_20.html` — local Moodle-like practice test with 20 multiple-answer questions.
- `practice_answer_database_20.json` — answer database for local verification of the 20-question practice test.
- `practice_test_21.html` — refreshed local Moodle-like practice test with 20 multiple-answer questions.
- `practice_answer_database_21.json` — answer database for local verification of the refreshed practice test.
- `generated/slides_raw.txt` — raw `pdftotext -layout` extraction.
- `slides_pages/page_###.txt` — extracted text split by PDF page.

Regenerate after replacing the PDF or raw extraction:

```bash
pdftotext -layout 'marketing/source/Marketing internetowy 2025-2.pdf' marketing/generated/slides_raw.txt
python3 -B marketing/build_marketing_knowledge.py
```

Run the bot in the browser hotkey mode:

```bash
.venv/bin/python -m pip install -r requirements.txt
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python bot1.py
```

Chrome must be started with the debug port from `CHROME_DEBUGGER_ADDRESS`.
If the port is not available, the bot waits and prints the right command.
On macOS you can start the bot Chrome window manually with:

```bash
open -na "Google Chrome" --args --remote-debugging-port=9222 --user-data-dir="$HOME/.chrome-quiz-bot"
```

Open the quiz in that Chrome window. The bot scans all scriptable tabs, so it can be running before the quiz tab appears.

Gemini fallback order is controlled by `GEMINI_MODELS` in the project `.env`.
For the current test run the bot tries `gemini-3.1-pro`, then `gemini-3.5-flash`, then `gemini-2.5-flash`.
The next model is called only after the previous model returns an error or an empty answer.

Regenerate the refreshed 20-question practice test:

```bash
python3 -B marketing/build_practice_test.py
```
