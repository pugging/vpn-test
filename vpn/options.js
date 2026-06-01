const DEFAULTS = {
  geminiApiKey: "",
  modelChain: "gemini-2.5-flash,gemini-2.0-flash,gemini-1.5-flash",
  triggerWords: "pytanie,питание,question",
  evidenceThreshold: "0.18",
  evidenceSupportThreshold: "0.34",
  cursorStyle: "pointer",
  uncertainCursorStyle: "help",
  allowOutsideTranscript: false
};

const getStorage = (keys) => new Promise((resolve) => chrome.storage.local.get(keys, resolve));
const setStorage = (values) => new Promise((resolve) => chrome.storage.local.set(values, resolve));
const field = (id) => document.getElementById(id);

const loadOptions = async () => {
  const settings = { ...DEFAULTS, ...(await getStorage(Object.keys(DEFAULTS))) };
  field("geminiApiKey").value = settings.geminiApiKey || "";
  field("modelChain").value = settings.modelChain || DEFAULTS.modelChain;
  field("triggerWords").value = settings.triggerWords || DEFAULTS.triggerWords;
  field("evidenceThreshold").value = settings.evidenceThreshold || DEFAULTS.evidenceThreshold;
  field("evidenceSupportThreshold").value = settings.evidenceSupportThreshold || DEFAULTS.evidenceSupportThreshold;
  field("cursorStyle").value = settings.cursorStyle || DEFAULTS.cursorStyle;
  field("uncertainCursorStyle").value = settings.uncertainCursorStyle || DEFAULTS.uncertainCursorStyle;
  field("allowOutsideTranscript").checked = Boolean(settings.allowOutsideTranscript);
};

const saveOptions = async () => {
  await setStorage({
    geminiApiKey: field("geminiApiKey").value.trim(),
    modelChain: field("modelChain").value.trim() || DEFAULTS.modelChain,
    triggerWords: field("triggerWords").value.trim() || DEFAULTS.triggerWords,
    evidenceThreshold: field("evidenceThreshold").value || DEFAULTS.evidenceThreshold,
    evidenceSupportThreshold: field("evidenceSupportThreshold").value || DEFAULTS.evidenceSupportThreshold,
    cursorStyle: field("cursorStyle").value.trim() || DEFAULTS.cursorStyle,
    uncertainCursorStyle: field("uncertainCursorStyle").value.trim() || DEFAULTS.uncertainCursorStyle,
    allowOutsideTranscript: field("allowOutsideTranscript").checked
  });

  const status = field("status");
  status.textContent = "Saved";
  setTimeout(() => {
    status.textContent = "";
  }, 1800);
};

document.addEventListener("DOMContentLoaded", loadOptions);
field("save").addEventListener("click", saveOptions);
