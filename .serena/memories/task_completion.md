# Task completion checklist

For code changes in this project:
- Preserve the user's local data JSON/TXT/HTML files unless explicitly asked to change them.
- Do not expose the hardcoded API key in responses, logs, or memories.
- Run `python3 -m py_compile bot1.py dump_html.py` after Python edits as the minimum syntax check.
- If behavior changes affect Selenium interaction, manual/browser verification requires a Chrome instance running with `--remote-debugging-port=9222` and an open quiz/review page.
- There is no git repository here, no configured test suite, and no lint/format commands discovered.