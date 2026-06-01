const DEFAULTS = {
  geminiApiKey: "",
  modelChain: "gemini-3.1-pro,gemini-3.5-flash,gemini-2.5-flash",
  triggerWords: "pytanie,питание",
  cursorStyle: "pointer"
};

function getStorage(keys) {
  return new Promise((resolve) => chrome.storage.local.get(keys, resolve));
}

function setStorage(values) {
  return new Promise((resolve) => chrome.storage.local.set(values, resolve));
}

function field(id) {
  return document.getElementById(id);
}

async function loadOptions() {
  const settings = { ...DEFAULTS, ...(await getStorage(Object.keys(DEFAULTS))) };
  field("geminiApiKey").value = settings.geminiApiKey || "";
  field("modelChain").value = settings.modelChain || DEFAULTS.modelChain;
  field("triggerWords").value = settings.triggerWords || DEFAULTS.triggerWords;
  field("cursorStyle").value = settings.cursorStyle || DEFAULTS.cursorStyle;
}

async function saveOptions() {
  await setStorage({
    geminiApiKey: field("geminiApiKey").value.trim(),
    modelChain: field("modelChain").value.trim() || DEFAULTS.modelChain,
    triggerWords: field("triggerWords").value.trim() || DEFAULTS.triggerWords,
    cursorStyle: field("cursorStyle").value.trim() || DEFAULTS.cursorStyle
  });

  const status = field("status");
  status.textContent = "Saved";
  setTimeout(() => {
    status.textContent = "";
  }, 1800);
}

document.addEventListener("DOMContentLoaded", loadOptions);
field("save").addEventListener("click", saveOptions);
