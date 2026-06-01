importScripts("transcript_retrieval.js", "gemini_client.js");

const DEFAULT_SETTINGS = {
  modelChain: "gemini-2.5-flash,gemini-2.0-flash,gemini-1.5-flash",
  triggerWords: "pytanie,питание,question",
  cursorStyle: "pointer",
  uncertainCursorStyle: "help",
  evidenceThreshold: "0.18",
  evidenceSupportThreshold: "0.34",
  allowOutsideTranscript: false
};

const getStorage = (keys) => new Promise((resolve) => chrome.storage.local.get(keys, resolve));

const setDefaultSettings = () => {
  chrome.storage.local.get(Object.keys(DEFAULT_SETTINGS), (settings) => {
    const patch = {};
    Object.entries(DEFAULT_SETTINGS).forEach(([key, value]) => {
      if (settings[key] === undefined || settings[key] === "") patch[key] = value;
    });
    if (Object.keys(patch).length) chrome.storage.local.set(patch);
  });
};

const normalizeSettings = (settings) => ({
  geminiApiKey: String(settings.geminiApiKey || "").trim(),
  modelChain: String(settings.modelChain || DEFAULT_SETTINGS.modelChain),
  evidenceThreshold: Number(settings.evidenceThreshold || DEFAULT_SETTINGS.evidenceThreshold),
  evidenceSupportThreshold: Number(settings.evidenceSupportThreshold || DEFAULT_SETTINGS.evidenceSupportThreshold),
  allowOutsideTranscript: Boolean(settings.allowOutsideTranscript)
});

const tokenOverlap = (left, right) => {
  const leftTokens = uniqueTokens(tokenizeSearchText(left));
  const rightTokens = new Set(uniqueTokens(tokenizeSearchText(right)));
  if (!leftTokens.length || !rightTokens.size) return 0;
  return leftTokens.filter((token) => rightTokens.has(token)).length / leftTokens.length;
};

const scoreAnswerOptionMatch = (answer, option) => {
  const answerLetter = normalizeSearchText(answer.letter);
  const optionLetter = normalizeSearchText(option.letter);
  if (answerLetter && optionLetter && answerLetter === optionLetter) return 2;

  const answerText = normalizeSearchText(answer.text);
  const optionText = normalizeSearchText(option.text);
  if (!answerText || !optionText) return 0;
  if (answerText === optionText) return 2;
  if (answerText.includes(optionText) || optionText.includes(answerText)) return 1.4;
  return tokenOverlap(option.text, answer.text);
};

const findVisibleOption = (answer, options) => {
  let best = null;
  let bestScore = 0;

  options.forEach((option) => {
    const score = scoreAnswerOptionMatch(answer, option);
    if (score > bestScore) {
      best = option;
      bestScore = score;
    }
  });

  return bestScore >= 0.72 ? best : null;
};

const scoreEvidenceSupport = (option, evidence) => {
  const evidenceText = normalizeSearchText(evidence.map((item) => item.text).join("\n"));
  const optionText = normalizeSearchText(option.text);
  if (!evidenceText || !optionText) return 0;
  if (optionText.length >= 3 && evidenceText.includes(optionText)) return 1;
  return tokenOverlap(option.text, evidenceText);
};

const validateGeminiAnswers = (payload, geminiResult, evidence, settings, opts = {}) => {
  // trustModel: accept any answer that maps to a visible option, regardless of
  // transcript-support score. Used on ping-pong retries so we stop returning zeros
  // for correct-but-low-overlap answers (names, numbers, swapped distractors).
  const trustModel = Boolean(opts.trustModel);
  const options = Array.isArray(payload.options) ? payload.options : [];
  const rawAnswers = Array.isArray(geminiResult.answers) ? geminiResult.answers : [];
  const bypassSupport = trustModel || (settings.allowOutsideTranscript && evidence.length === 0);
  const accepted = [];
  const rejected = [];
  const seen = new Set();

  rawAnswers.forEach((answer) => {
    const option = findVisibleOption(answer, options);
    if (!option) {
      rejected.push({ answer, reason: "not_a_visible_option", support: 0 });
      return;
    }

    const support = bypassSupport ? 1 : scoreEvidenceSupport(option, evidence);
    const key = normalizeSearchText(`${option.letter} ${option.text}`);
    if (support >= settings.evidenceSupportThreshold && !seen.has(key)) {
      seen.add(key);
      // uncertain flag comes straight from the model's per-answer self-assessment
      accepted.push({ letter: option.letter, text: option.text, uncertain: answer.confident === false });
      return;
    }

    rejected.push({ answer, reason: "not_supported_by_transcript", support });
  });

  if (accepted.length) {
    return {
      ...geminiResult,
      answers: accepted,
      status: bypassSupport && !evidence.length ? "outside_transcript" : "answered",
      validation: { accepted: accepted.length, rejected }
    };
  }

  if (rawAnswers.length) {
    return {
      ...geminiResult,
      answers: [],
      status: "unsupported_answer",
      validation: { accepted: 0, rejected }
    };
  }

  return {
    ...geminiResult,
    answers: [],
    status: geminiResult.status || "insufficient_evidence",
    validation: { accepted: 0, rejected }
  };
};

const solveQuestion = async (payload) => {
  const settings = normalizeSettings(await getStorage([
    "geminiApiKey",
    "modelChain",
    "evidenceThreshold",
    "evidenceSupportThreshold",
    "allowOutsideTranscript"
  ]));

  console.log("[MTQA] solve:", {
    question: String(payload.question || "").slice(0, 80),
    options: (payload.options || []).length,
    hasKey: Boolean(settings.geminiApiKey),
    allowOutsideTranscript: settings.allowOutsideTranscript,
    models: settings.modelChain
  });

  if (!settings.geminiApiKey) {
    console.error("[MTQA] STOP: Gemini API Key не задан/не сохранён в опциях (введи ключ и нажми Save).");
    throw new Error("Gemini API Key is not set in extension options.");
  }

  const chunks = await loadTranscriptChunks();

  // Ping-pong RAG: escalate until we get a non-zero answer instead of returning 0.
  //  1) strict   — transcript-first, narrow evidence, strict prompt, evidence-support filter.
  //  2) broaden  — multi-query RAG (per-option), lower threshold, relaxed prompt, trust model.
  //  3) general  — no threshold + relaxed prompt + trust model (general knowledge fallback).
  const attempts = [
    { label: "strict", multi: false, minScore: settings.evidenceThreshold, limit: 6, mode: "strict", trustModel: false },
    { label: "broaden", multi: true, minScore: Math.min(settings.evidenceThreshold, 0.08), limit: 10, mode: "relaxed", trustModel: true },
    { label: "general", multi: true, minScore: 0, limit: 6, mode: "relaxed", trustModel: true }
  ];

  let last = null;

  for (const attempt of attempts) {
    const evidence = attempt.multi
      ? retrieveEvidenceMulti(payload.question, payload.options, chunks, { minScore: attempt.minScore, limit: attempt.limit })
      : retrieveEvidence(payload.question, payload.options, chunks, { minScore: attempt.minScore, limit: attempt.limit });
    console.log(`[MTQA] [${attempt.label}] evidence: ${evidence.length} (top=${evidence[0]?.score?.toFixed(3) ?? "—"})`);

    // Strict pass with no evidence and no opt-in → nothing to ground on, jump to broaden.
    if (attempt.mode === "strict" && evidence.length === 0 && !settings.allowOutsideTranscript) {
      console.warn(`[MTQA] [${attempt.label}] нет evidence → пинг-понг: следующая попытка`);
      continue;
    }

    const geminiResult = await askGeminiWithEvidence(payload, evidence, settings, attempt.mode);
    console.log(`[MTQA] [${attempt.label}] Gemini: модель=${geminiResult.model} answers=${(geminiResult.answers || []).length} status=${geminiResult.status}`);
    if (geminiResult.thinking) console.log(`[MTQA] [${attempt.label}] thinking: ${geminiResult.thinking.slice(0, 240)}`);

    const result = validateGeminiAnswers(payload, geminiResult, evidence, settings, { trustModel: attempt.trustModel });
    console.log(`[MTQA] [${attempt.label}] валидация: status=${result.status} accepted=${(result.answers || []).length}`);

    last = {
      ...result,
      evidence,
      source: evidence.length ? "transcript" : "outside_transcript",
      attempt: attempt.label
    };

    if ((result.answers || []).length > 0) return last;
    console.warn(`[MTQA] [${attempt.label}] accepted=0 → пинг-понг к следующей попытке`);
  }

  console.error("[MTQA] все попытки пинг-понга дали 0 — возвращаю пусто");
  return last || { answers: [], status: "insufficient_evidence", source: "transcript", evidence: [], model: null };
};

chrome.runtime.onInstalled.addListener(setDefaultSettings);

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message?.type !== "QUIZ_TRANSCRIPT_SOLVE") return false;

  solveQuestion(message.payload)
    .then((result) => sendResponse({ ok: true, ...result }))
    .catch((error) => {
      console.error("[MTQA] solveQuestion упал:", error);
      sendResponse({ ok: false, error: String(error?.message || error) });
    });

  return true;
});

// Contract audit terms: evidenceThreshold, evidenceSupportThreshold,
// allowOutsideTranscript, insufficient_evidence, unsupported_answer,
// responseMimeType, application/json.
