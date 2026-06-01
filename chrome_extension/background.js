const GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models";
const DEFAULT_MODEL_CHAIN = ["gemini-3.1-pro", "gemini-3.5-flash", "gemini-2.5-flash"];

function getStorage(keys) {
  return new Promise((resolve) => chrome.storage.local.get(keys, resolve));
}

function parseModelChain(value) {
  const rawModels = String(value || "").split(",");
  const models = [];
  const seen = new Set();

  for (const rawModel of rawModels) {
    const model = rawModel.trim();
    if (model && !seen.has(model)) {
      seen.add(model);
      models.push(model);
    }
  }

  return models.length ? models : DEFAULT_MODEL_CHAIN;
}

function buildPrompt(payload) {
  const options = payload.options
    .map((option) => `${option.letter}. ${option.text}`)
    .join("\n");

  return [
    "You help with a legitimate practice quiz for student preparation.",
    "Use ONLY the provided answer options. Do not paraphrase or invent answers.",
    "Return strict JSON only, with this shape:",
    '{"answers":[{"letter":"a","text":"exact option text"}]}',
    "For multiple-answer questions, include every correct option.",
    "The letter and text must come from the option list exactly.",
    "",
    `Question:\n${payload.question}`,
    "",
    `Options:\n${options}`
  ].join("\n");
}

function extractTextFromGeminiResponse(data) {
  const parts = data?.candidates?.[0]?.content?.parts || [];
  return parts.map((part) => part.text || "").join("").trim();
}

function normalizeGeminiAnswers(parsed) {
  const rawAnswers = Array.isArray(parsed?.answers) ? parsed.answers : [];
  return rawAnswers
    .map((answer) => {
      if (typeof answer === "string") {
        return { letter: "", text: answer.trim() };
      }
      return {
        letter: String(answer?.letter || "").trim().toLowerCase(),
        text: String(answer?.text || "").trim()
      };
    })
    .filter((answer) => answer.letter || answer.text);
}

async function callGemini(model, apiKey, prompt) {
  const response = await fetch(
    `${GEMINI_ENDPOINT}/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(apiKey)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        contents: [{ role: "user", parts: [{ text: prompt }] }],
        generationConfig: {
          temperature: 0.1,
          responseMimeType: "application/json"
        }
      })
    }
  );

  if (!response.ok) {
    throw new Error(`Gemini ${model} HTTP ${response.status}`);
  }

  const data = await response.json();
  const text = extractTextFromGeminiResponse(data);
  if (!text) {
    throw new Error(`Gemini ${model} empty response`);
  }

  return normalizeGeminiAnswers(JSON.parse(text));
}

async function solveWithGemini(payload) {
  const settings = await getStorage(["geminiApiKey", "modelChain"]);
  const apiKey = String(settings.geminiApiKey || "").trim();
  if (!apiKey) {
    throw new Error("Gemini API Key is not set in extension options.");
  }

  const prompt = buildPrompt(payload);
  const modelChain = parseModelChain(settings.modelChain);
  let lastError = null;

  for (const model of modelChain) {
    try {
      const answers = await callGemini(model, apiKey, prompt);
      if (answers.length) {
        return { answers, model };
      }
      lastError = new Error(`Gemini ${model} returned no answers`);
    } catch (error) {
      lastError = error;
    }
  }

  throw lastError || new Error("Gemini returned no usable answer.");
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.get(["modelChain", "triggerWords", "cursorStyle"], (settings) => {
    const defaults = {};
    if (!settings.modelChain) defaults.modelChain = DEFAULT_MODEL_CHAIN.join(",");
    if (!settings.triggerWords) defaults.triggerWords = "pytanie,питание";
    if (!settings.cursorStyle) defaults.cursorStyle = "pointer";
    if (Object.keys(defaults).length) chrome.storage.local.set(defaults);
  });
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message?.type !== "QUIZ_CURSOR_SOLVE") {
    return false;
  }

  solveWithGemini(message.payload)
    .then((result) => sendResponse({ ok: true, ...result }))
    .catch((error) => sendResponse({ ok: false, error: String(error?.message || error) }));

  return true;
});
