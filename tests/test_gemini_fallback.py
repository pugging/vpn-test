import contextlib
import io
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import bot1


class FakeResponse:
    def __init__(self, text):
        self.text = text


class FakeModels:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def generate_content(self, model, contents):
        self.calls.append((model, contents))
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return FakeResponse(outcome)


class FakeClient:
    def __init__(self, outcomes):
        self.models = FakeModels(outcomes)


def capture_stdout(fn, *args, **kwargs):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        result = fn(*args, **kwargs)
    return result, output.getvalue()


def test_does_not_call_fallback_when_primary_model_answers():
    client = FakeClient(["primary answer", "fallback should not run"])

    result, output = capture_stdout(
        bot1.generate_gemini_content,
        client,
        "prompt",
        ["gemini-3.5-flash", "gemini-3.1-pro", "gemini-2.5-flash"],
    )

    assert result == ("primary answer", "gemini-3.5-flash")
    assert [model for model, _ in client.models.calls] == ["gemini-3.5-flash"]
    assert "Fallback" not in output


def test_calls_next_model_only_after_api_failure():
    client = FakeClient([RuntimeError("503 overloaded"), "pro answer", "unused"])

    result, output = capture_stdout(
        bot1.generate_gemini_content,
        client,
        "prompt",
        ["gemini-3.5-flash", "gemini-3.1-pro", "gemini-2.5-flash"],
    )

    assert result == ("pro answer", "gemini-3.1-pro")
    assert [model for model, _ in client.models.calls] == ["gemini-3.5-flash", "gemini-3.1-pro"]
    assert "Fallback | gemini-3.5-flash -> gemini-3.1-pro" in output


def test_empty_answer_uses_next_model_once():
    client = FakeClient(["   ", "flash 2.5 answer"])

    result, output = capture_stdout(
        bot1.generate_gemini_content,
        client,
        "prompt",
        ["gemini-3.5-flash", "gemini-2.5-flash"],
    )

    assert result == ("flash 2.5 answer", "gemini-2.5-flash")
    assert [model for model, _ in client.models.calls] == ["gemini-3.5-flash", "gemini-2.5-flash"]
    assert "Fallback | gemini-3.5-flash -> gemini-2.5-flash" in output


def test_default_model_chain_matches_requested_order():
    old_models = bot1.os.environ.pop("GEMINI_MODELS", None)
    old_primary = bot1.GEMINI_MODEL
    bot1.GEMINI_MODEL = "gemini-3.5-flash"
    try:
        assert bot1.get_gemini_model_chain() == [
            "gemini-3.5-flash",
            "gemini-3.1-pro",
            "gemini-2.5-flash",
        ]
    finally:
        bot1.GEMINI_MODEL = old_primary
        if old_models is not None:
            bot1.os.environ["GEMINI_MODELS"] = old_models


if __name__ == "__main__":
    for test_name in sorted(name for name in globals() if name.startswith("test_")):
        globals()[test_name]()
