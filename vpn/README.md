# Marketing Transcript Quiz Assistant

This is the clean unpacked Chrome extension folder.

## Load unpacked

1. Open `chrome://extensions`.
2. Enable `Developer mode`.
3. Click `Load unpacked`.
4. Select this `quiz_transcript_extension` folder.
5. Open `Extension options`, paste your Gemini API key, and save.
6. If you test with the local demo HTML, enable `Allow access to file URLs` in the extension details.

## Use

1. Open a quiz page that contains `Pytanie`, `question`, or another configured trigger word.
2. Press `Shift`.
3. The extension reads the visible question and answer options.
4. Matching answers get only a cursor hint; the page text, colors, borders, and selections are not changed.

## Pipeline

The pipeline is transcript first:

1. The visible question and options are searched against `data/transcript_chunks.json`.
2. If no transcript evidence is found, the extension returns `insufficient_evidence` by default and does not ask Gemini to guess.
3. If evidence is found, Gemini receives only the question, options, and the matched transcript fragments.
4. Gemini must answer with exact option letters/text in strict JSON.
5. The service worker post-validates the response against the visible options and checks that each selected option is supported by the transcript evidence.
6. Internet/general-knowledge fallback is available only when `Allow Gemini to answer without transcript evidence` is enabled in options. Keep it off for strict study/test use.

The transcript source is `data/transcript.md`. It includes slide text plus manual OCR-style transcriptions for slide content that was present only as an image.

## Demo

Open `demo/practice_test_transcript.html` in Chrome, make sure file URL access is allowed, and press `Shift` on the page. With a valid Gemini API key, the cursor should change over the PESO answers supported by the transcript.
