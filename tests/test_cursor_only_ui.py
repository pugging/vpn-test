import re
from pathlib import Path


BOT_SOURCE = Path(__file__).resolve().parents[1] / "bot1.py"


def function_source(name):
    source = BOT_SOURCE.read_text(encoding="utf-8")
    match = re.search(
        rf"^def {re.escape(name)}\(.*?\):\n.*?(?=^def |\Z)",
        source,
        flags=re.MULTILINE | re.DOTALL,
    )
    assert match, f"Function {name} was not found"
    return match.group(0)


def test_browser_shift_listener_does_not_inject_visible_overlay():
    source = function_source("install_browser_ui")

    assert "attachShadow" not in source
    assert "shadow.innerHTML" not in source
    assert "document.createElement" not in source
    assert "button" not in source.lower()


def test_blink_dot_does_not_create_visible_dom_artifact():
    source = function_source("blink_dot")

    assert "document.createElement" not in source
    assert "appendChild" not in source
    assert "setInterval" not in source


def test_answer_hint_is_cursor_only():
    source = function_source("mark_browser_hint")

    assert "style.cursor = 'pointer'" in source
    assert "background" not in source
    assert "border" not in source
    assert "outline" not in source


def test_cursor_pointer_is_only_set_by_hint_helper():
    source = BOT_SOURCE.read_text(encoding="utf-8")

    assert source.count("style.cursor = 'pointer'") == 1


def test_browser_hotkey_mode_uses_api_not_answer_database():
    runner_source = function_source("run_browser_ui")
    ai_source = function_source("apply_ai_hint_to_visible_question")

    assert "apply_ai_hint_to_visible_question" in runner_source
    assert "ask_gemini" in ai_source
    assert "load_answer_database" not in runner_source
    assert "apply_db_hints_to_page" not in runner_source
    assert "ANSWER_DATABASE" not in runner_source


def test_default_start_uses_single_browser_hotkey_mode():
    source = function_source("main")

    assert 'env_mode in {"", "7", "ui", "browser-ui", "browser_ui", "hotkey", "browser-hotkey"}' in source
    assert 'if browser_ui_requested and not legacy_mode_requested:\n        mode = "7"' in source
    assert '"--legacy-menu"' in source


def test_gemini_client_uses_current_google_genai_sdk():
    source = (
        function_source("get_gemini_model")
        + function_source("ask_gemini")
        + function_source("generate_gemini_content")
    )

    assert "google.generativeai" not in source
    assert "from google import genai" in source
    assert ".models.generate_content" in source


def test_browser_hotkey_keeps_running_after_stale_elements():
    source = BOT_SOURCE.read_text(encoding="utf-8")
    runner_source = function_source("run_browser_ui")

    assert "StaleElementReferenceException" in source
    assert "except StaleElementReferenceException" in runner_source
    assert "continue" in runner_source


def test_browser_hotkey_logs_request_response_and_timing():
    source = function_source("apply_ai_hint_to_visible_question")

    assert "time.perf_counter()" in source
    assert "get_question_number" in source
    assert "format_options_for_log" in source
    assert "[HOTKEY] Принял запрос" in source
    assert "[HOTKEY] Gemini ответ" in source
    assert "[HOTKEY] Итог" in source
    assert "matched_texts" in source


if __name__ == "__main__":
    for test_name in sorted(name for name in globals() if name.startswith("test_")):
        globals()[test_name]()
