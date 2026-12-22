export const NAM_INSPECTOR_MAX_BYTES = 16 * 1024 * 1024;

export function validateNamFile(file) {
  if (!file || !Number.isSafeInteger(file.size) || file.size <= 0) {
    return "Choose a non-empty NAM JSON file.";
  }
  if (file.size > NAM_INSPECTOR_MAX_BYTES) {
    return "This local file exceeds the 16 MiB browser inspection limit.";
  }
  return "";
}

const fileInput = document.querySelector("#nam-file");
const inspectButton = document.querySelector("#nam-inspect-button");
const status = document.querySelector("#nam-status");
const results = document.querySelector("#nam-results");
const resultList = document.querySelector("#nam-result-list");
const error = document.querySelector("#nam-error");
const localName = document.querySelector("#nam-local-file-name");
const testResult = document.querySelector("#browser-test-result");
let worker = null;
let nextRequestId = 1;
let pendingRequestId = 0;

function addTextField(label, value) {
  if (value === null || value === undefined || value === "") return;
  const term = document.createElement("dt");
  const description = document.createElement("dd");
  term.textContent = label;
  description.textContent = String(value);
  resultList.append(term, description);
}

function calibrationMetadataStatus(metadata = {}) {
  const input = metadata?.inputLevelDbU;
  const output = metadata?.outputLevelDbU;
  const hasInput = input !== null && input !== undefined;
  const hasOutput = output !== null && output !== undefined;
  const validLevel = (value) => !Number.isFinite(value) || value < -60 || value > 60;
  if ((hasInput && validLevel(input)) || (hasOutput && validLevel(output))) {
    return "Invalid — one or more embedded dBu levels are non-finite or outside the project's inclusive −60 to +60 dBu policy";
  }
  if (hasInput && hasOutput) {
    return "Complete — input and output levels are present within the project's inclusive −60 to +60 dBu policy";
  }
  if (hasInput || hasOutput) {
    return `Partial — ${hasInput ? "output" : "input"} dBu level is missing`;
  }
  return "Missing — no embedded input or output dBu levels are present";
}

function showInspection(result, details) {
  resultList.replaceChildren();
  error.hidden = true;
  results.hidden = false;
  if (!result.ok) {
    results.hidden = true;
    error.textContent = result.error || "The selected file could not be inspected.";
    error.hidden = false;
    status.textContent = "Inspection rejected";
    return;
  }

  addTextField("Format version", result.formatVersion);
  addTextField("Architecture label", `${result.architecture} (${result.recognizedArchitectureLabel})`);
  addTextField("Sample rate", `${Number(result.sampleRateHz).toLocaleString()} Hz${
    result.sampleRateAssumed ? " (assumed; not stated in file)" : ""
  }`);
  addTextField("Numeric weights counted", result.weightCount.toLocaleString());
  addTextField("Exact file SHA-256", result.fileSha256);
  addTextField("NAM weight hash claim", result.claimedWeightsHash ?? "Not present");
  let claimFormat = "No claim";
  if (result.claimedWeightsHash !== null) {
    claimFormat = result.claimedWeightsHashWellFormed
      ? "Recognized NAM encoding; content not recomputed"
      : "Unrecognized encoding; content not recomputed";
  }
  addTextField("Claim format", claimFormat);
  for (const [key, label] of [
    ["name", "Name"], ["modeledBy", "Modeled by"], ["gearMake", "Gear make"],
    ["gearModel", "Gear model"], ["gearType", "Gear type"], ["toneType", "Tone type"],
    ["inputLevelDbU", "Input level (dBu)"], ["outputLevelDbU", "Output level (dBu)"],
    ["loudnessDb", "Loudness (dB)"], ["gain", "Gain"],
  ]) addTextField(label, result.metadata?.[key]);
  const tonegridTrim = result.metadata?.tonegridNormalizationTrimDb;
  addTextField("ToneGrid normalization trim metadata (v1)",
    Number.isFinite(tonegridTrim)
      ? `${tonegridTrim} dB`
      : "Not present or supported");
  addTextField("NAM calibration metadata status", calibrationMetadataStatus(result.metadata));
  addTextField("Inspector memory", `${(details.wasmMemoryBytes / (1024 * 1024)).toFixed(1)} MiB currently allocated (32 MiB maximum)`);
  addTextField("Parse time", `${details.inspectMilliseconds.toFixed(2)} ms on the inspector worker`);
  status.textContent = "Metadata inspected locally";
}

function getWorker() {
  if (worker) return worker;
  worker = new Worker("/web/nam_inspector_worker.mjs", { type: "module", name: "nam-metadata-inspector" });
  worker.addEventListener("message", (event) => {
    if (event.data?.requestId !== pendingRequestId) return;
    if (event.data.result) {
      pendingRequestId = 0;
      fileInput.disabled = false;
      inspectButton.disabled = false;
      showInspection(event.data.result, event.data);
    } else if (event.data.phase) {
      status.textContent = event.data.phase;
    } else {
      showInspection({ ok: false, error: "The inspector worker returned no result." }, {});
    }
  });
  worker.addEventListener("error", () => {
    pendingRequestId = 0;
    fileInput.disabled = false;
    inspectButton.disabled = false;
    showInspection({ ok: false, error: "The isolated inspector worker could not start." }, {});
  });
  return worker;
}

function inspectSelectedFile(file) {
  const validationError = validateNamFile(file);
  resultList.replaceChildren();
  results.hidden = true;
  error.hidden = true;
  if (validationError) {
    showInspection({ ok: false, error: validationError }, {});
    localName.textContent = "No file details shown";
    return;
  }

  localName.textContent = `${(file.size / (1024 * 1024)).toFixed(2)} MiB selected; bytes stay in this browser.`;
  fileInput.disabled = true;
  inspectButton.disabled = true;
  const requestId = nextRequestId++;
  pendingRequestId = requestId;
  status.textContent = "Reading and inspecting the local file in a separate worker…";
  getWorker().postMessage({ requestId, file });
}

fileInput.addEventListener("change", () => {
  const [file] = fileInput.files ?? [];
  resultList.replaceChildren();
  results.hidden = true;
  error.hidden = true;
  if (!file) {
    localName.textContent = "No file selected. File bytes are not saved or uploaded.";
    inspectButton.disabled = true;
    status.textContent = "Choose a model file to inspect its bounded JSON metadata.";
    return;
  }
  const validationError = validateNamFile(file);
  if (validationError) {
    inspectButton.disabled = true;
    showInspection({ ok: false, error: validationError }, {});
    localName.textContent = "No file details shown";
    return;
  }
  localName.textContent = `${(file.size / (1024 * 1024)).toFixed(2)} MiB selected; bytes stay in this browser.`;
  inspectButton.disabled = false;
  status.textContent = "File selected locally; select Inspect selected file to read it.";
});

inspectButton.addEventListener("click", () => {
  const [file] = fileInput.files ?? [];
  if (file) void inspectSelectedFile(file);
});

if (new URLSearchParams(location.search).has("selftest")) {
  testResult.dataset.status = "waiting";
  testResult.textContent = "Running local NAM inspector browser checks…";
  window.namInspectorTestHooks = {
    inspectSelectedFile,
    validateNamFile,
    calibrationMetadataStatus,
  };
}
