# Quiz Cursor Assistant

Manifest V3 Chrome extension version of the quiz helper. It does not need Python,
Selenium, a terminal, or a Chrome debugging port on the target computer.

## Install Without Terminal

1. Open `chrome://extensions`.
2. Enable `Developer mode`.
3. Click `Load unpacked`.
4. Select this `chrome_extension` folder.
5. Open the extension details and then `Extension options`.
6. Paste your Gemini API key and save.

## Use

1. Open the quiz page in Chrome, Edge, Brave, or another Chromium browser that can load unpacked Chrome extensions.
2. Make sure the page contains `Pytanie` or another configured trigger word.
3. Press `Shift`.
4. The extension reads the visible question/options, asks Gemini, verifies the returned answer against visible options, and changes only the cursor on matched answers.

## Notes

- The extension runs on `<all_urls>` because the target site may vary.
- It cannot run on browser-internal pages like `chrome://`.
- It reads DOM text and common accessible fields such as `aria-label`, `title`, `placeholder`, `alt`, and `value`.
- It works best on normal HTML/Moodle-like tests. Canvas-only screenshots, closed shadow DOM, and heavily locked iframes can require a site-specific adapter.
- The API key is stored in `chrome.storage.local` on the local browser profile. Do not publish a packaged copy with your key inside it.
