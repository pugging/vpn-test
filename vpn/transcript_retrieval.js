let transcriptChunksCache = null;

const normalizeSearchText = (value) => String(value || "")
  .toLowerCase()
  .normalize("NFKD")
  .replace(/[\u0300-\u036f]/g, "")
  .replace(/[^\p{L}\p{N}%]+/gu, " ")
  .replace(/\s+/g, " ")
  .trim();

const tokenizeSearchText = (value) => normalizeSearchText(value)
  .split(" ")
  .filter((token) => token.length >= 3 || /%|\d/.test(token));

const uniqueTokens = (tokens) => Array.from(new Set(tokens));

const loadTranscriptChunks = async () => {
  if (transcriptChunksCache) return transcriptChunksCache;
  const response = await fetch(chrome.runtime.getURL("data/transcript_chunks.json"));
  if (!response.ok) throw new Error(`Cannot load transcript chunks: HTTP ${response.status}`);
  const chunks = await response.json();
  transcriptChunksCache = chunks.map((chunk) => ({
    ...chunk,
    searchText: normalizeSearchText(`${chunk.title}\n${chunk.text}`),
    tokens: uniqueTokens(tokenizeSearchText(`${chunk.title}\n${chunk.text}`))
  }));
  return transcriptChunksCache;
};

const scoreChunk = (queryTokens, optionTokens, chunk) => {
  if (!queryTokens.length) return 0;
  let score = 0;
  const tokenSet = new Set(chunk.tokens);

  queryTokens.forEach((token) => {
    if (tokenSet.has(token)) score += 2.5;
    else if (chunk.searchText.includes(token)) score += 1;
  });

  optionTokens.forEach((token) => {
    if (tokenSet.has(token)) score += 1.2;
    else if (chunk.searchText.includes(token)) score += 0.4;
  });

  return score / Math.max(queryTokens.length * 2.5, 1);
};

const retrieveEvidence = (question, options, chunks, config = {}) => {
  const minScore = Number(config.minScore ?? 0.18);
  const limit = Number(config.limit ?? 6);
  const queryTokens = uniqueTokens(tokenizeSearchText(question));
  const optionTokens = uniqueTokens(tokenizeSearchText(options.map((option) => option.text).join(" ")));

  return chunks
    .map((chunk) => ({
      id: chunk.id,
      slide: chunk.slide,
      title: chunk.title,
      score: scoreChunk(queryTokens, optionTokens, chunk),
      text: chunk.text
    }))
    .filter((item) => item.score >= minScore)
    .sort((a, b) => b.score - a.score || a.slide - b.slide)
    .slice(0, limit);
};

// Multi-query RAG: query with the whole question AND with each option separately,
// then merge by chunk id keeping the best score. Raises recall for short/tricky
// questions whose answer is a name or a number that only appears next to one option.
const retrieveEvidenceMulti = (question, options, chunks, config = {}) => {
  const limit = Number(config.limit ?? 8);
  const minScore = Number(config.minScore ?? 0.1);
  const merged = new Map();
  const absorb = (items) => items.forEach((item) => {
    const prev = merged.get(item.id);
    if (!prev || item.score > prev.score) merged.set(item.id, item);
  });

  absorb(retrieveEvidence(question, options, chunks, { minScore, limit }));
  (options || []).forEach((option) => {
    absorb(retrieveEvidence(`${question} ${option.text}`, [option], chunks, {
      minScore: minScore * 0.6,
      limit: 3
    }));
  });

  return Array.from(merged.values())
    .sort((a, b) => b.score - a.score || a.slide - b.slide)
    .slice(0, limit);
};
