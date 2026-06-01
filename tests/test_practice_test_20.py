import importlib.util
from pathlib import Path


MODULE_PATH = Path(__file__).resolve().parents[1] / "marketing" / "build_practice_test.py"


def load_builder():
    spec = importlib.util.spec_from_file_location("build_practice_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_practice_builder_creates_twenty_multiple_answer_questions():
    builder = load_builder()

    assert len(builder.QUESTIONS) == 20
    assert all(len(item["correct"]) >= 2 for item in builder.QUESTIONS)


def test_practice_html_uses_only_checkbox_questions():
    builder = load_builder()
    html = builder.build_html()

    assert html.count('class="que multichoice deferredfeedback"') == 20
    assert 'type="radio"' not in html
    assert html.count('type="checkbox"') >= 80
    assert "practice_test_21" in str(builder.HTML_FILE)
    assert "practice_answer_database_21" in str(builder.DB_FILE)


if __name__ == "__main__":
    for test_name in sorted(name for name in globals() if name.startswith("test_")):
        globals()[test_name]()
