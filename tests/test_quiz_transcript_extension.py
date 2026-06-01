import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXTENSION_DIR = ROOT / "quiz_transcript_extension"


def read(path):
    return (EXTENSION_DIR / path).read_text(encoding="utf-8")


def load_manifest():
    return json.loads(read("manifest.json"))


def test_clean_extension_manifest_loads_all_urls_and_local_transcript():
    manifest = load_manifest()

    assert manifest["manifest_version"] == 3
    assert manifest["name"] == "Marketing Transcript Quiz Assistant"
    assert manifest["background"]["service_worker"] == "background.js"
    assert manifest["options_page"] == "options.html"
    assert manifest["content_scripts"][0]["matches"] == ["<all_urls>"]
    assert "content.js" in manifest["content_scripts"][0]["js"]
    assert "data/transcript_chunks.json" in manifest["web_accessible_resources"][0]["resources"]


def test_clean_extension_contains_rag_pipeline_contract():
    background = read("background.js")

    assert "loadTranscriptChunks" in background
    assert "retrieveEvidence" in background
    assert "evidenceThreshold" in background
    assert "allowOutsideTranscript" in background
    assert "insufficient_evidence" in background
    assert "responseMimeType" in background
    assert "application/json" in background


def test_clean_extension_content_is_shift_and_cursor_only():
    content = read("content.js")

    assert 'event.key !== "Shift"' in content
    assert "style.cursor" in content
    assert "dataset.quizTranscriptAssistant" in content
    assert "innerHTML" not in content
    assert "appendChild" not in content


def test_clean_extension_has_transcript_chunks_and_demo_test():
    chunks = json.loads(read("data/transcript_chunks.json"))
    demo = read("demo/practice_test_transcript.html")

    assert len(chunks) >= 100
    assert any("PESO" in chunk["text"] or "paid" in chunk["text"].lower() for chunk in chunks)
    assert "Model PESO" in demo
    assert "checkbox" in demo


def test_clean_extension_transcript_includes_slide_7_chart_text():
    transcript = read("data/transcript.md")
    chunks = json.loads(read("data/transcript_chunks.json"))
    slide_7 = next(chunk for chunk in chunks if chunk["slide"] == 7)

    assert "INTERNET (TOTAL)" in transcript
    assert "6H 26M" in transcript
    assert "PRESS: PHYSICAL PRINT" in slide_7["text"]


def test_clean_extension_post_validates_gemini_against_options_and_evidence():
    background = read("background.js")
    gemini = read("gemini_client.js")

    assert "validateGeminiAnswers" in background
    assert "unsupported_answer" in background
    assert "evidenceSupportThreshold" in background
    assert "Every answer must be directly supported by TRANSCRIPT EVIDENCE" in gemini
    assert "Do not use outside knowledge when transcript evidence exists" in gemini


def test_clean_extension_readme_explains_loading_and_pipeline():
    readme = read("README.md")

    assert "Load unpacked" in readme
    assert "Shift" in readme
    assert "transcript first" in readme
    assert "Allow access to file URLs" in readme


if __name__ == "__main__":
    for test_name in sorted(name for name in globals() if name.startswith("test_")):
        globals()[test_name]()
