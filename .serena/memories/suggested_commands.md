# Suggested commands

Run the main quiz bot:
```bash
python3 bot1.py
```

Run the HTML dump helper:
```bash
python3 dump_html.py
```

Start Chrome with remote debugging before running either script, for example on macOS:
```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-debug
```

Check Python syntax without running the app:
```bash
python3 -m py_compile bot1.py dump_html.py
```

Inspect JSON database sizes:
```bash
jq 'length' all_questions.json correct_questions.json wrong_questions.json answer_database.json
```

Common local inspection commands on Darwin/macOS:
```bash
ls
rg "pattern"
nl -ba bot1.py | sed -n 'start,endp'
```