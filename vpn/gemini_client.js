const GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models";

const parseModelChain = (value) => {
  const seen = new Set();
  return String(value || "")
    .split(",")
    .map((model) => model.trim())
    .filter((model) => {
      if (!model || seen.has(model)) return false;
      seen.add(model);
      return true;
    });
};

const buildEvidenceBlock = (evidence) => {
  if (!evidence.length) return "NO TRANSCRIPT EVIDENCE FOUND.";
  return evidence
    .map((item, index) => [
      `[Evidence ${index + 1}] slide ${item.slide}: ${item.title}`,
      item.text
    ].join("\n"))
    .join("\n\n---\n\n")
    .slice(0, 22000);
};

const buildGeminiPrompt = (payload, evidence, allowOutsideTranscript, mode = "strict") => {
  const options = payload.options.map((option) => `${option.letter}. ${option.text}`).join("\n");
  const relaxed = mode === "relaxed";

  const rules = relaxed
    ? [
      "You answer a legitimate marketing practice quiz. Reason carefully, then pick the best option(s).",
      "Prefer TRANSCRIPT EVIDENCE below, but if it is weak, partial or missing, USE YOUR GENERAL KNOWLEDGE of internet/digital marketing.",
      "Use ONLY the provided answer options; copy option text EXACTLY (letter + text).",
      "This may be a multiple-answer question — include EVERY correct option.",
      "You MUST select at least one option. NEVER return an empty answers array.",
      "These are tricky questions: beware near-identical numbers, swapped names/sources, and plausible-but-wrong wording."
    ]
    : [
      "You answer a legitimate practice quiz using a strict transcript-first pipeline.",
      "Primary source of truth: TRANSCRIPT EVIDENCE below.",
      "Use ONLY the provided answer options. Do not paraphrase option text.",
      "Every answer must be directly supported by TRANSCRIPT EVIDENCE.",
      "Do not use outside knowledge when transcript evidence exists.",
      "Do not choose an option just because it sounds plausible.",
      allowOutsideTranscript
        ? "If transcript evidence is empty, you may answer from general knowledge, but mark status as outside_transcript."
        : "If transcript evidence is empty or does not support an answer, return an empty answers array and status insufficient_evidence."
    ];

  return [
    ...rules,
    "",
    'For EACH answer set "confident": set it false when the option sits on a boundary between categories, is defensible both ways, or is not the single clearly-intended answer for THIS question (e.g. an item placed in the MIDDLE of a spectrum, such as SEM between awareness and sales). Set true only when the option is unambiguously correct.',
    'Reason internally first, then output. Put "answers" FIRST. Keep "thinking" to max 2 short sentences (no line breaks) so the JSON is never truncated.',
    "Return strict JSON only (no markdown, no code fences):",
    '{"answers":[{"letter":"a","text":"exact option text","confident":true}],"status":"answered|insufficient_evidence|outside_transcript","evidence_slides":[1,2],"thinking":"max 2 short sentences","reason":"short reason"}',
    "",
    "QUESTION:",
    payload.question,
    "",
    "OPTIONS:",
    options,
    "",
    "TRANSCRIPT EVIDENCE:",
    buildEvidenceBlock(evidence)
  ].join("\n");
};

const extractGeminiText = (data) => {
  const parts = data?.candidates?.[0]?.content?.parts || [];
  return parts.map((part) => part.text || "").join("").trim();
};

// Robust parser: reasoning models can truncate the JSON mid-string (Unterminated
// string). Try a clean parse, then salvage the answers array, then regex the
// letter/text pairs. Because "answers" is emitted first, it survives truncation.
const safeParseGemini = (raw) => {
  let text = String(raw || "").trim()
    .replace(/^```(?:json)?\s*/i, "")
    .replace(/\s*```$/i, "")
    .trim();

  try {
    return JSON.parse(text);
  } catch (_) { /* fall through to salvage */ }

  const arrayMatch = text.match(/"answers"\s*:\s*\[[\s\S]*?\]/);
  if (arrayMatch) {
    try {
      return JSON.parse(`{${arrayMatch[0]}}`);
    } catch (_) { /* fall through */ }
  }

  const answers = [];
  const pairRe = /\{\s*"letter"\s*:\s*"([^"]*)"\s*,\s*"text"\s*:\s*"((?:[^"\\]|\\.)*)"/g;
  let match;
  while ((match = pairRe.exec(text))) {
    answers.push({ letter: match[1], text: match[2].replace(/\\"/g, '"') });
  }
  if (answers.length) return { answers, status: "answered", _salvaged: true };

  throw new Error("Cannot parse Gemini JSON (truncated/invalid)");
};

const normalizeGeminiResult = (parsed) => ({
  status: String(parsed?.status || "answered"),
  answers: Array.isArray(parsed?.answers)
    ? parsed.answers.map((answer) => ({
      letter: String(answer?.letter || "").trim().toLowerCase(),
      text: String(answer?.text || "").trim(),
      confident: answer?.confident !== false
    })).filter((answer) => answer.letter || answer.text)
    : [],
  evidence_slides: Array.isArray(parsed?.evidence_slides) ? parsed.evidence_slides : [],
  thinking: String(parsed?.thinking || "").trim(),
  reason: String(parsed?.reason || "").trim()
});

const callGeminiModel = async (model, apiKey, prompt) => {
  const response = await fetch(
    `${GEMINI_ENDPOINT}/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(apiKey)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        contents: [{ role: "user", parts: [{ text: prompt }] }],
        generationConfig: {
          temperature: 0.1,
          maxOutputTokens: 8192,
          responseMimeType: "application/json"
        }
      })
    }
  );

  if (!response.ok) throw new Error(`Gemini ${model} HTTP ${response.status}`);
  const text = extractGeminiText(await response.json());
  if (!text) throw new Error(`Gemini ${model} empty response`);
  return normalizeGeminiResult(safeParseGemini(text));
};

const askGeminiWithEvidence = async (payload, evidence, settings, mode = "strict") => {
  const models = parseModelChain(settings.modelChain);
  const prompt = buildGeminiPrompt(payload, evidence, settings.allowOutsideTranscript, mode);
  let lastError = null;

  if (!models.length) throw new Error("Model chain is empty — set at least one model in options.");

  for (const model of models) {
    try {
      console.log("[MTQA] fetch →", model);
      const result = await callGeminiModel(model, settings.geminiApiKey, prompt);
      console.log("[MTQA] fetch OK ←", model);
      return { ...result, model };
    } catch (error) {
      console.warn("[MTQA] модель не сработала:", model, "—", String(error?.message || error));
      lastError = error;
    }
  }

  throw lastError || new Error("Gemini returned no usable response.");
};
