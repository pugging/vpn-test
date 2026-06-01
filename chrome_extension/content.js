(() => {
  const DEFAULT_TRIGGER_WORDS = ["pytanie", "питание"];
  const DEFAULT_CURSOR_STYLE = "pointer";
  const OPTION_LETTERS = "abcdefghijklmnopqrstuvwxyz".split("");
  const MAX_OPTION_TEXT = 320;
  const MIN_OPTION_TEXT = 1;

  let busy = false;

  function getStorage(keys) {
    return new Promise((resolve) => chrome.storage.local.get(keys, resolve));
  }

  function normalizeText(value) {
    return String(value || "")
      .replace(/\s+/g, " ")
      .trim()
      .toLowerCase();
  }

  function visibleText(element) {
    if (!element) return "";
    const parts = [
      element.innerText,
      element.getAttribute?.("aria-label"),
      element.getAttribute?.("title"),
      element.getAttribute?.("placeholder"),
      element.getAttribute?.("alt"),
      element.value
    ];
    return parts.filter(Boolean).join(" ").replace(/\s+/g, " ").trim();
  }

  function isVisible(element) {
    if (!element || element.nodeType !== Node.ELEMENT_NODE) return false;
    const style = window.getComputedStyle(element);
    if (style.display === "none" || style.visibility === "hidden" || Number(style.opacity) === 0) {
      return false;
    }
    const rect = element.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function isNearViewport(element) {
    const rect = element.getBoundingClientRect();
    const viewportHeight = window.innerHeight || document.documentElement.clientHeight;
    return rect.bottom >= -200 && rect.top <= viewportHeight + 200;
  }

  function parseTriggerWords(rawValue) {
    const words = String(rawValue || "")
      .split(",")
      .map((word) => normalizeText(word))
      .filter(Boolean);
    return words.length ? words : DEFAULT_TRIGGER_WORDS;
  }

  function pageHasTrigger(triggerWords) {
    const pageText = normalizeText(document.body?.innerText || "");
    return triggerWords.some((word) => pageText.includes(word));
  }

  function hasTriggerText(element, triggerWords) {
    const text = normalizeText(visibleText(element));
    return triggerWords.some((word) => text.includes(word));
  }

  function looksLikeInteractiveOption(element) {
    if (!element || !isVisible(element)) return false;

    const tagName = element.tagName.toLowerCase();
    const role = normalizeText(element.getAttribute("role"));
    const cursor = window.getComputedStyle(element).cursor;
    const type = normalizeText(element.getAttribute("type"));
    const className = normalizeText(element.className);

    return (
      tagName === "label" ||
      tagName === "button" ||
      tagName === "option" ||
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
  }

  function optionElementForInput(input) {
    if (!input) return null;
    if (input.id) {
      const label = document.querySelector(`label[for="${CSS.escape(input.id)}"]`);
      if (label && isVisible(label)) return label;
    }
    return input.closest("label") || input.parentElement;
  }

  function addOption(candidateMap, element) {
    if (!element || !isVisible(element)) return;
    const text = visibleText(element);
    const normalized = normalizeText(text);
    if (normalized.length < MIN_OPTION_TEXT || normalized.length > MAX_OPTION_TEXT) return;
    if (!candidateMap.has(normalized)) {
      candidateMap.set(normalized, { element, text: text.trim() });
    }
  }

  function findOptionCandidates(root) {
    const candidateMap = new Map();
    const scope = root || document.body;

    scope
      .querySelectorAll('input[type="radio"], input[type="checkbox"]')
      .forEach((input) => addOption(candidateMap, optionElementForInput(input)));

    scope
      .querySelectorAll('label, button, [role="radio"], [role="checkbox"], [role="option"], li, [class*="answer"], [class*="option"], [class*="choice"]')
      .forEach((element) => {
        if (looksLikeInteractiveOption(element)) addOption(candidateMap, element);
      });

    scope.querySelectorAll("*").forEach((element) => {
      if (isNearViewport(element) && looksLikeInteractiveOption(element)) {
        addOption(candidateMap, element);
      }
    });

    return Array.from(candidateMap.values())
      .filter((option) => option.text)
      .slice(0, 12)
      .map((option, index) => ({
        ...option,
        letter: OPTION_LETTERS[index] || String(index + 1)
      }));
  }

  function ancestorWithOptions(element) {
    let current = element;
    while (current && current !== document.body) {
      const options = findOptionCandidates(current);
      if (options.length >= 2) {
        return { root: current, options };
      }
      current = current.parentElement;
    }
    return null;
  }

  function findQuestionRoot(triggerWords) {
    const selectors = [
      ".que",
      ".formulation",
      "[class*='question']",
      "[id*='question']",
      "fieldset",
      "form",
      "main",
      "article",
      "section"
    ];

    for (const selector of selectors) {
      const elements = Array.from(document.querySelectorAll(selector)).filter(isVisible);
      const matched = elements
        .filter((element) => hasTriggerText(element, triggerWords))
        .sort((a, b) => Math.abs(a.getBoundingClientRect().top) - Math.abs(b.getBoundingClientRect().top));

      for (const element of matched) {
        const withOptions = ancestorWithOptions(element) || { root: element, options: findOptionCandidates(element) };
        if (withOptions.options.length >= 2) return withOptions;
      }
    }

    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT);
    let node = walker.nextNode();
    while (node) {
      if (isVisible(node) && hasTriggerText(node, triggerWords)) {
        const withOptions = ancestorWithOptions(node);
        if (withOptions) return withOptions;
      }
      node = walker.nextNode();
    }

    const documentOptions = findOptionCandidates(document.body);
    return documentOptions.length >= 2 ? { root: document.body, options: documentOptions } : null;
  }

  function cleanQuestionText(root, options) {
    const optionTexts = new Set(options.map((option) => normalizeText(option.text)));
    const rawText = visibleText(root);
    const lines = rawText
      .split(/\n+/)
      .map((line) => line.trim())
      .filter(Boolean)
      .filter((line) => !optionTexts.has(normalizeText(line)));
    return (lines.join("\n") || rawText).slice(0, 3500);
  }

  function extractPayload(triggerWords) {
    const result = findQuestionRoot(triggerWords);
    if (!result) return null;

    const options = result.options.map(({ letter, text }) => ({ letter, text }));
    return {
      question: cleanQuestionText(result.root, result.options),
      options,
      url: location.href,
      title: document.title
    };
  }

  function clearHints() {
    document.querySelectorAll("[data-quiz-cursor-assistant='1']").forEach((element) => {
      element.style.cursor = element.dataset.quizCursorAssistantOldCursor || "";
      delete element.dataset.quizCursorAssistantOldCursor;
      delete element.dataset.quizCursorAssistant;
    });
  }

  function characterNgrams(text, size = 3) {
    const compact = normalizeText(text);
    if (!compact) return new Set();
    if (compact.length <= size) return new Set([compact]);
    const grams = new Set();
    for (let index = 0; index <= compact.length - size; index += 1) {
      grams.add(compact.slice(index, index + size));
    }
    return grams;
  }

  function gramCoverage(needle, haystack) {
    const needleGrams = characterNgrams(needle);
    const haystackGrams = characterNgrams(haystack);
    if (!needleGrams.size || !haystackGrams.size) return 0;
    let matched = 0;
    needleGrams.forEach((gram) => {
      if (haystackGrams.has(gram)) matched += 1;
    });
    return matched / needleGrams.size;
  }

  function matchAnswersToOptions(answers, options) {
    const matches = [];
    const usedIndexes = new Set();
    const normalizedAnswers = answers.map((answer) => ({
      letter: normalizeText(answer.letter),
      text: normalizeText(answer.text)
    }));

    normalizedAnswers.forEach((answer) => {
      if (!answer.letter) return;
      const index = options.findIndex(
        (option, optionIndex) => !usedIndexes.has(optionIndex) && normalizeText(option.letter) === answer.letter
      );
      if (index >= 0) {
        usedIndexes.add(index);
        matches.push(options[index]);
      }
    });

    normalizedAnswers.forEach((answer) => {
      if (!answer.text) return;
      let bestIndex = -1;
      let bestScore = 0;

      options.forEach((option, optionIndex) => {
        if (usedIndexes.has(optionIndex)) return;
        const optionText = normalizeText(option.text);
        let score = 0;
        if (optionText === answer.text || answer.text.includes(optionText)) {
          score = 1;
        } else {
          score = gramCoverage(optionText, answer.text);
        }
        if (score > bestScore) {
          bestScore = score;
          bestIndex = optionIndex;
        }
      });

      if (bestIndex >= 0 && bestScore >= 0.95) {
        usedIndexes.add(bestIndex);
        matches.push(options[bestIndex]);
      }
    });

    return matches;
  }

  function applyCursorHints(matches, cursorStyle) {
    matches.forEach((match) => {
      const element = match.element;
      if (!element.dataset.quizCursorAssistant) {
        element.dataset.quizCursorAssistantOldCursor = element.style.cursor || "";
      }
      element.dataset.quizCursorAssistant = "1";
      element.style.cursor = cursorStyle || DEFAULT_CURSOR_STYLE;
    });
  }

  async function handleShiftTrigger() {
    if (busy) return;
    busy = true;

    try {
      const settings = await getStorage(["triggerWords", "cursorStyle"]);
      const triggerWords = parseTriggerWords(settings.triggerWords);
      if (!pageHasTrigger(triggerWords)) return;

      const extracted = findQuestionRoot(triggerWords);
      if (!extracted) return;

      clearHints();
      const payload = {
        question: cleanQuestionText(extracted.root, extracted.options),
        options: extracted.options.map(({ letter, text }) => ({ letter, text })),
        url: location.href,
        title: document.title
      };

      const response = await chrome.runtime.sendMessage({
        type: "QUIZ_CURSOR_SOLVE",
        payload
      });

      if (!response?.ok) return;
      const matches = matchAnswersToOptions(response.answers || [], extracted.options);
      applyCursorHints(matches, settings.cursorStyle || DEFAULT_CURSOR_STYLE);
    } finally {
      busy = false;
    }
  }

  document.addEventListener(
    "keydown",
    (event) => {
      if (event.key !== "Shift" || event.repeat) return;
      handleShiftTrigger();
    },
    true
  );

  const observer = new MutationObserver(() => {
    // The observer intentionally only keeps the content script alive and ready.
    // API requests still require Shift, so dynamic pages do not spend tokens by themselves.
  });
  if (document.body) {
    observer.observe(document.body, { childList: true, subtree: true, characterData: true });
  }
})();
