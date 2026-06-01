# AutomationDrwala2 overview

Small Python/Selenium automation project for Moodle-like online quizzes. Main entrypoint is `bot1.py`, which attaches to an already-running Chrome instance on remote debugging port 9222 and can either provide AI/database answer hints, auto-click answers, collect review results, or replay answers from `answer_database.json`. `dump_html.py` is a helper that attaches to the same Chrome instance and saves the current page HTML to `page_dump_<timestamp>.html`.

Key local data files:
- `answer_database.json`: canonical database used by DB-Manual and SpeedRun modes; entries have `page`, `question`, `correct_answer`.
- `all_questions.json`: AI-log output; entries have `page`, `question`, `options`, `ai_answer`.
- `correct_questions.json` / `wrong_questions.json`: existing AI/question logs in the workspace, but current Collector code writes to `correct_answers.json` / `wrong_answers.json`.
- `baza_wiedzy.txt` and `flashcards.txt`: Polish knowledge/flashcard text sources.

Security note: `bot1.py` currently contains a hardcoded Gemini API key; do not copy it into summaries or memories.