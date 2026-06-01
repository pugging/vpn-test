# AutomationDrwala2

Narzędzia do nauki i testów marketingowych z asystentem AI (Gemini).

## Struktura

| Katalog | Opis |
|---------|------|
| `vpn/` | Rozszerzenie Chrome — quiz z transkryptem slajdów |
| `chrome_extension/` | Wersja rozszerzenia (legacy) |
| `marketing/` | Testy praktyczne, eksport slajdów, baza odpowiedzi |
| `tools/` | Skrypty budujące dane transkryptu |
| `tests/` | Testy Python |

## Konfiguracja

1. Skopiuj `.env.example` do `.env` i ustaw `GEMINI_API_KEY`.
2. Python: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
3. Rozszerzenie: `chrome://extensions` → Developer mode → Load unpacked → folder `vpn/`

## Uruchomienie bota

```bash
source .venv/bin/activate
python bot1.py
```
