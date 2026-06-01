(() => {
  const OPTION_LETTERS = "abcdefghijklmnopqrstuvwxyz".split("");
  const DEFAULT_TRIGGER_WORDS = ["pytanie", "питание", "question"];
  const MAX_OPTION_TEXT = 360;
  let busy = false;

  const getStorage = (keys) => new Promise((resolve) => chrome.storage.local.get(keys, resolve));

  const normalizeText = (value) => String(value || "")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();

  const visibleText = (element) => {
    if (!element) return "";
    return [
      element.innerText,
      element.getAttribute?.("aria-label"),
      element.getAttribute?.("title"),
      element.getAttribute?.("placeholder"),
      element.getAttribute?.("alt"),
      element.value
    ].filter(Boolean).join(" ").replace(/\s+/g, " ").trim();
  };

  const isVisible = (element) => {
    if (!element || element.nodeType !== Node.ELEMENT_NODE) return false;
    const style = window.getComputedStyle(element);
    if (style.display === "none" || style.visibility === "hidden" || Number(style.opacity) === 0) return false;
    const rect = element.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  };

  const parseTriggerWords = (rawValue) => {
    const words = String(rawValue || "")
      .split(",")
      .map((word) => normalizeText(word))
      .filter(Boolean);
    return words.length ? words : DEFAULT_TRIGGER_WORDS;
  };

  const pageHasTrigger = (triggerWords) => {
    const text = normalizeText([
      document.body?.innerText,
      document.title,
      ...Array.from(document.querySelectorAll("[placeholder]")).map((element) => element.getAttribute("placeholder"))
    ].filter(Boolean).join(" "));
    return triggerWords.some((word) => text.includes(word));
  };

  const looksLikeOption = (element) => {
    if (!isVisible(element)) return false;
    if (element.querySelectorAll?.('input[type="radio"], input[type="checkbox"]').length > 1) return false;
    const tag = element.tagName.toLowerCase();
    const role = normalizeText(element.getAttribute("role"));
    const type = normalizeText(element.getAttribute("type"));
    const className = normalizeText(element.className);
    const cursor = window.getComputedStyle(element).cursor;
    return (
      tag === "label" ||
      tag === "button" ||
      role === "radio" ||
      role === "checkbox" ||
      role === "option" ||
      type === "radio" ||
      type === "checkbox" ||
      cursor === "pointer" ||
      className.includes("answer") ||
      className.includes("option") ||
      className.includes("choice")
    );
  };

  const optionElementForInput = (input) => {
    if (input.id) {
      const label = document.querySelector(`label[for="${CSS.escape(input.id)}"]`);
      if (label && isVisible(label)) return label;
    }
    return input.closest("label") || input.parentElement;
  };

  const addOption = (map, element) => {
    if (!element || !isVisible(element)) return;
    const text = visibleText(element);
    const key = normalizeText(text);
    if (!key || key.length > MAX_OPTION_TEXT) return;
    if (!map.has(key)) map.set(key, { element, text });
  };

  const findOptions = (root) => {
    const scope = root || document.body;
    const map = new Map();

    scope.querySelectorAll('input[type="radio"], input[type="checkbox"]')
      .forEach((input) => addOption(map, optionElementForInput(input)));

    scope.querySelectorAll('label, button, li, [role="radio"], [role="checkbox"], [role="option"], [class*="answer"], [class*="option"], [class*="choice"]')
      .forEach((element) => {
        if (looksLikeOption(element)) addOption(map, element);
      });

    return Array.from(map.values()).slice(0, 14).map((option, index) => ({
      ...option,
      letter: OPTION_LETTERS[index] || String(index + 1)
    }));
  };

  // How much of the element is inside the viewport, plus its distance to the top.
  // Used to pick the question the user is actually looking at, not just the first
  // one in DOM order (critical on single-page quizzes with many questions).
  const viewportScore = (element) => {
    const rect = element.getBoundingClientRect();
    const viewportHeight = window.innerHeight || document.documentElement.clientHeight;
    const visibleHeight = Math.max(0, Math.min(rect.bottom, viewportHeight) - Math.max(rect.top, 0));
    return { visibleHeight, distanceFromTop: Math.abs(rect.top) };
  };

  const nearestQuestionRoot = (triggerWords) => {
    const selectors = [".que", ".formulation", "[class*='question']", "[id*='question']", "fieldset", "form", "main", "article", "section"];
    for (const selector of selectors) {
      const candidates = [];
      for (const element of Array.from(document.querySelectorAll(selector)).filter(isVisible)) {
        const text = normalizeText(visibleText(element));
        if (!triggerWords.some((word) => text.includes(word))) continue;
        const options = findOptions(element);
        if (options.length >= 2) candidates.push({ root: element, options });
      }
      if (!candidates.length) continue;
      // Most visible question wins; ties go to the one closest to the viewport top.
      candidates.sort((a, b) => {
        const sa = viewportScore(a.root);
        const sb = viewportScore(b.root);
        if (sb.visibleHeight !== sa.visibleHeight) return sb.visibleHeight - sa.visibleHeight;
        return sa.distanceFromTop - sb.distanceFromTop;
      });
      return candidates[0];
    }
    const options = findOptions(document.body);
    return options.length >= 2 ? { root: document.body, options } : null;
  };

  const questionText = (root, options) => {
    const optionTexts = new Set(options.map((option) => normalizeText(option.text)));
    const lines = visibleText(root)
      .split(/\n+/)
      .map((line) => line.trim())
      .filter(Boolean)
      .filter((line) => !optionTexts.has(normalizeText(line)));
    return (lines.join("\n") || visibleText(root)).slice(0, 4000);
  };

  const clearCursorHints = () => {
    document.querySelectorAll("[data-quiz-transcript-assistant='1']").forEach((element) => {
      element.style.cursor = element.dataset.quizTranscriptAssistantOldCursor || "";
      delete element.dataset.quizTranscriptAssistantOldCursor;
      delete element.dataset.quizTranscriptAssistant;
    });
  };

  const ngrams = (text, size = 3) => {
    const compact = normalizeText(text);
    if (!compact) return new Set();
    if (compact.length <= size) return new Set([compact]);
    const grams = new Set();
    for (let index = 0; index <= compact.length - size; index += 1) grams.add(compact.slice(index, index + size));
    return grams;
  };

  const coverage = (needle, haystack) => {
    const source = ngrams(needle);
    const target = ngrams(haystack);
    if (!source.size || !target.size) return 0;
    let matched = 0;
    source.forEach((gram) => {
      if (target.has(gram)) matched += 1;
    });
    return matched / source.size;
  };

  const matchAnswers = (answers, options) => {
    const matches = [];
    const used = new Set();
    answers.forEach((answer) => {
      const letter = normalizeText(answer.letter);
      if (!letter) return;
      const index = options.findIndex((option, optionIndex) => !used.has(optionIndex) && normalizeText(option.letter) === letter);
      if (index >= 0) {
        used.add(index);
        matches.push({ ...options[index], uncertain: Boolean(answer.uncertain) });
      }
    });

    answers.forEach((answer) => {
      const text = normalizeText(answer.text);
      if (!text) return;
      let bestIndex = -1;
      let bestScore = 0;
      options.forEach((option, optionIndex) => {
        if (used.has(optionIndex)) return;
        const optionText = normalizeText(option.text);
        const score = optionText === text || text.includes(optionText) ? 1 : coverage(optionText, text);
        if (score > bestScore) {
          bestScore = score;
          bestIndex = optionIndex;
        }
      });
      if (bestIndex >= 0 && bestScore >= 0.95) {
        used.add(bestIndex);
        matches.push({ ...options[bestIndex], uncertain: Boolean(answer.uncertain) });
      }
    });
    return matches;
  };

  const applyCursorHints = (matches, cursorStyle, uncertainStyle) => {
    matches.forEach((match) => {
      const element = match.element;
      if (!element.dataset.quizTranscriptAssistant) {
        element.dataset.quizTranscriptAssistantOldCursor = element.style.cursor || "";
      }
      element.dataset.quizTranscriptAssistant = "1";
      // borderline answers (model self-flagged) get a distinct "?" cursor so the
      // user decides; confident answers get the normal pointer.
      element.style.cursor = match.uncertain ? (uncertainStyle || "help") : (cursorStyle || "pointer");
    });
  };

  const solveVisibleQuestion = async () => {
    if (busy) return;
    busy = true;
    try {
      const settings = await getStorage(["triggerWords", "cursorStyle", "uncertainCursorStyle"]);
      const triggerWords = parseTriggerWords(settings.triggerWords);
      if (!pageHasTrigger(triggerWords)) return;

      const extracted = nearestQuestionRoot(triggerWords);
      if (!extracted) return;
      clearCursorHints();

      let response;
      try {
        response = await chrome.runtime.sendMessage({
          type: "QUIZ_TRANSCRIPT_SOLVE",
          payload: {
            question: questionText(extracted.root, extracted.options),
            options: extracted.options.map(({ letter, text }) => ({ letter, text })),
            url: location.href,
            title: document.title
          }
        });
      } catch (error) {
        console.warn("[MTQA] нет связи с service worker (перезагрузи расширение на chrome://extensions):", String(error?.message || error));
        return;
      }

      if (!response?.ok) {
        console.warn("[MTQA] фон вернул ошибку:", response?.error || response);
        return;
      }
      if (response.status === "insufficient_evidence") {
        console.warn("[MTQA] insufficient_evidence — Gemini не вызывался (нет совпадения с транскриптом). Включи allowOutsideTranscript в опциях.");
        return;
      }
      const matches = matchAnswers(response.answers || [], extracted.options);
      const uncertainCount = matches.filter((match) => match.uncertain).length;
      console.log(`[MTQA] статус=${response.status} ответов=${(response.answers || []).length} → подсветка вариантов=${matches.length} (спорных=${uncertainCount})`);
      applyCursorHints(matches, settings.cursorStyle || "pointer", settings.uncertainCursorStyle || "help");
    } finally {
      busy = false;
    }
  };

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Shift" || event.repeat) return;
    solveVisibleQuestion();
  }, true);
})();
