const report = document.querySelector("#browser-test-result");
const status = document.querySelector("#nam-status");
const resultList = document.querySelector("#nam-result-list");
const error = document.querySelector("#nam-error");

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function waitFor(predicate, message, rejected = () => false) {
  const deadline = performance.now() + 15000;
  while (performance.now() < deadline) {
    if (predicate()) return;
    if (rejected()) throw new Error(typeof message === "function" ? message() : message);
    await new Promise((resolve) => setTimeout(resolve, 10));
  }
  throw new Error(typeof message === "function" ? message() : message);
}

async function run() {
  const hooks = window.namInspectorTestHooks;
  assert(hooks, "The production file-input inspector did not expose the selftest path.");
  assert(hooks.calibrationMetadataStatus({ inputLevelDbU: -60, outputLevelDbU: 60 })
    .startsWith("Complete"), "Inclusive project calibration metadata bounds were rejected.");
  assert(hooks.calibrationMetadataStatus({ inputLevelDbU: 60.01, outputLevelDbU: null })
    .startsWith("Invalid"), "An out-of-policy input level was accepted.");
  let attemptedArrayBuffer = false;
  assert(hooks.validateNamFile({
    size: 16 * 1024 * 1024 + 1,
    arrayBuffer() { attemptedArrayBuffer = true; throw new Error("must not read oversized file"); },
  }).includes("16 MiB"), "Oversized model was not rejected by the browser bound.");
  assert(!attemptedArrayBuffer, "The size check read the oversized file.");

  const maliciousText = '<img src=x onerror="window.__namXss=true">';
  const validDocument = JSON.stringify({
    version: "0.7.0",
    architecture: "WaveNet",
    config: { layers: 2 },
    weights: [0.25, -0.5],
    sample_rate: 44100,
    weights_hash: `nam-content-v1:${"0".repeat(64)}`,
    metadata: {
      name: maliciousText,
      modeled_by: "browser test",
      gear_make: "Example",
      input_level_dbu: 14.76,
      output_level_dbu: -12,
      Tonegrid_Normalization: { version: 1, trim_db: 6.25 },
    },
  });
  window.__namExpectedMetadataText = maliciousText;
  report.dataset.status = "waiting-valid";
  report.textContent = "Waiting for the valid local fixture…";
  status.textContent = "Waiting for the valid local file selection…";
  await waitFor(() => status.textContent === "Metadata inspected locally",
    () => `Valid local model metadata did not finish; status=${status.textContent}; error=${error.textContent}`,
    () => status.textContent === "Inspection rejected");
  const firstResult = resultList.textContent;
  const memoryReport = firstResult.match(/\d+\.\d+ MiB currently allocated/)?.[0] ?? "unavailable";
  const expectedHashBytes = new Uint8Array(await crypto.subtle.digest(
    "SHA-256", new TextEncoder().encode(validDocument),
  ));
  const expectedHash = [...expectedHashBytes].map((byte) => byte.toString(16).padStart(2, "0")).join("");
  assert(firstResult.includes("WaveNet (WaveNet)"), "Architecture metadata was not shown.");
  assert(firstResult.includes("44,100 Hz"), "Explicit sample rate was not shown.");
  assert(firstResult.includes("2"), "Weight count was not shown.");
  assert(firstResult.includes(window.__namExpectedMetadataText), "Untrusted text was not rendered literally.");
  assert(!document.querySelector("#nam-results img"), "Untrusted model metadata created an HTML element.");
  assert(!window.__namXss, "Untrusted model metadata executed script.");
  assert(firstResult.includes("Exact file SHA-256"), "Exact file hash was omitted.");
  assert(firstResult.includes(expectedHash), "The displayed file hash does not match the exact selected bytes.");
  assert(firstResult.includes("Recognized NAM encoding; content not recomputed"),
    "The optional NAM weight hash claim was described as verified.");
  assert(firstResult.includes("NAM calibration metadata status") && firstResult.includes("Complete"),
    "Valid embedded input and output levels did not produce Complete calibration status.");
  assert(firstResult.includes("ToneGrid normalization trim metadata (v1)") &&
    firstResult.includes("6.25 dB"),
  "Valid version-1 ToneGrid normalization metadata was not shown as a read-only value.");

  report.dataset.status = "waiting-duplicate";
  report.textContent = "Waiting for the duplicate-key local fixture…";
  status.textContent = "Waiting for the duplicate-key local file selection…";
  await waitFor(() => status.textContent === "Inspection rejected", "Duplicate JSON keys were not rejected.");
  assert(error.textContent.includes("duplicate key"), "The duplicate-key reason was not displayed.");

  report.dataset.status = "waiting-malformed";
  report.textContent = "Waiting for the malformed local fixture…";
  status.textContent = "Waiting for the malformed local file selection…";
  await waitFor(() => status.textContent === "Inspection rejected", "Malformed JSON was not rejected.");
  assert(error.textContent.length > 0, "Malformed JSON did not show a clear error.");

  report.dataset.status = "waiting-inferred-rate";
  report.textContent = "Waiting for the missing-rate local fixture…";
  status.textContent = "Waiting for the missing-rate local file selection…";
  await waitFor(() => status.textContent === "Metadata inspected locally",
    "The valid unknown-architecture fixture did not finish.",
    () => status.textContent === "Inspection rejected");
  const inferredResult = resultList.textContent;
  assert(inferredResult.includes("FutureNet (Unknown)"),
    "An unknown NAM architecture was guessed as a supported family.");
  assert(inferredResult.includes("48,000 Hz (assumed; not stated in file)"),
    "An absent sample rate was not explicitly labeled as an assumption.");
  assert(inferredResult.includes("NAM calibration metadata status") && inferredResult.includes("Missing"),
    "Absent input/output levels did not produce Missing calibration status.");
  assert(inferredResult.includes("ToneGrid normalization trim metadata (v1)") &&
    inferredResult.includes("Not present or supported"),
  "Absent ToneGrid normalization metadata did not stay explicitly non-applicable.");

  report.dataset.status = "waiting-partial";
  report.textContent = "Waiting for the partial calibration metadata fixture…";
  status.textContent = "Waiting for the partial calibration metadata file selection…";
  await waitFor(() => status.textContent === "Metadata inspected locally",
    "A valid partial calibration metadata fixture did not finish.",
    () => status.textContent === "Inspection rejected");
  const partialResult = resultList.textContent;
  assert(partialResult.includes("NAM calibration metadata status") && partialResult.includes("Partial"),
    "One valid dBu field did not produce Partial calibration status.");

  report.dataset.status = "waiting-invalid-calibration";
  report.textContent = "Waiting for the out-of-policy calibration metadata fixture…";
  status.textContent = "Waiting for the out-of-policy calibration metadata file selection…";
  await waitFor(() => status.textContent === "Metadata inspected locally",
    "A finite out-of-policy dBu value should be inspectable as metadata.",
    () => status.textContent === "Inspection rejected");
  const invalidCalibrationResult = resultList.textContent;
  assert(invalidCalibrationResult.includes("NAM calibration metadata status") &&
    invalidCalibrationResult.includes("Invalid") &&
    invalidCalibrationResult.includes("−60 to +60 dBu"),
  "An out-of-policy dBu value did not show Invalid with the project bound.");
  assert(invalidCalibrationResult.includes("ToneGrid normalization trim metadata (v1)") &&
    invalidCalibrationResult.includes("Not present or supported"),
  "Unsupported out-of-range ToneGrid normalization metadata was shown as applicable.");

  const externalResources = performance.getEntriesByType("resource")
    .filter((entry) => new URL(entry.name).origin !== location.origin);
  assert(externalResources.length === 0, "Inspector requested an external resource.");
  assert(!window.__namAudioContextCreated, "The page created an AudioContext.");
  assert(!window.__namDeviceRequestMade, "The page requested microphone/device access.");
  assert(!window.__namPersistentWriteMade, "The page attempted to persist model bytes.");
  assert(!window.__namChainChanged, "The metadata inspector changed the audio chain.");
  return {
    passed: true,
    checks: ["16 MiB pre-read rejection", "local file input", "metadata and file hash",
      "escaped metadata text", "duplicate-key rejection", "malformed JSON rejection",
      "unknown architecture and assumed sample-rate labels",
      "Missing/Partial/Complete/Invalid project calibration metadata status",
      "version-1 ToneGrid normalization metadata shown without automatic application",
      "no external requests", "no audio/device/storage/chain access"],
    inspectorMemory: memoryReport,
  };
}

run().then((result) => {
  report.dataset.status = "passed";
  report.textContent = JSON.stringify(result);
}).catch((caught) => {
  report.dataset.status = "failed";
  report.textContent = caught instanceof Error ? caught.stack : String(caught);
});
