import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import bot1


def option_pairs(texts):
    return [(text, object()) for text in texts]


def matched_texts(matches):
    return [text for text, _, _ in matches]


def test_space_separated_ai_answer_matches_all_unique_options():
    options = option_pairs(["a.\npaid", "b.\nearned", "c.\nshared", "d.\nowned", "e.\noffline"])

    matches = bot1.find_multiple_matches("paid earned shared owned", options)

    assert matched_texts(matches) == ["a.\npaid", "b.\nearned", "c.\nshared", "d.\nowned"]


def test_similar_short_words_do_not_collapse_to_earned():
    options = option_pairs(["a.\npaid", "b.\nearned", "c.\nshared", "d.\nowned"])

    matches = bot1.find_multiple_matches("shared\nowned", options)

    assert matched_texts(matches) == ["c.\nshared", "d.\nowned"]


def test_letter_answer_matches_by_option_letter_once():
    options = option_pairs(["a.\npaid", "b.\nearned", "c.\nshared", "d.\nowned", "e.\noffline"])

    matches = bot1.find_multiple_matches("a, b, c, d", options)

    assert matched_texts(matches) == ["a.\npaid", "b.\nearned", "c.\nshared", "d.\nowned"]


def test_low_confidence_partial_answer_is_rejected():
    options = option_pairs(["a.\npaid", "b.\nearned", "c.\nshared", "d.\nowned"])

    matches = bot1.find_multiple_matches("ear", options)

    assert matches == []


if __name__ == "__main__":
    for test_name in sorted(name for name in globals() if name.startswith("test_")):
        globals()[test_name]()
