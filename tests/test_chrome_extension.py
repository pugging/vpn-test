import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXTENSION_DIR = ROOT / "chrome_extension"


def load_manifest():
    return json.loads((EXTENSION_DIR / "manifest.json").read_text(encoding="utf-8"))


def test_extension_manifest_is_mv3_and_runs_on_all_urls():
    manifest = load_manifest()

    assert manifest["manifest_version"] == 3
    assert manifest["background"]["service_worker"] == "background.js"
    assert manifest["options_page"] == "options.html"
    assert manifest["content_scripts"][0]["matches"] == ["<all_urls>"]
    assert "content.js" in manifest["content_scripts"][0]["js"]


def test_extension_has_gemini_and_storage_permissions():
    manifest = load_manifest()

    assert "storage" in manifest["permissions"]
    assert "https://generativelanguage.googleapis.com/*" in manifest["host_permissions"]


def test_extension_contains_trigger_and_cursor_only_contract():
    content = (EXTENSION_DIR / "content.js").read_text(encoding="utf-8")
    background = (EXTENSION_DIR / "background.js").read_text(encoding="utf-8")

    assert "pytanie" in content.lower()
    assert "питание" in content.lower()
    assert "cursor" in content
    assert "generateContent" in background
    assert "application/json" in background


def test_extension_options_store_api_key_without_env_file():
    options_html = (EXTENSION_DIR / "options.html").read_text(encoding="utf-8")
    options_js = (EXTENSION_DIR / "options.js").read_text(encoding="utf-8")

    assert "Gemini API Key" in options_html
    assert "chrome.storage.local" in options_js
    assert ".env" not in options_html
    assert ".env" not in options_js


if __name__ == "__main__":
    for test_name in sorted(name for name in globals() if name.startswith("test_")):
        globals()[test_name]()
