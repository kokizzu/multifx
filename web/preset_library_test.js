import { presetLibraryReady } from "./preset_library.js";

const result = document.querySelector("#browser-test-result");
const TEST_STATE_KEY = "multifx-preset-library-test-state-v1";

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function fixturePreset(index = 0) {
  return {
    format: "multifx.preset",
    schema_version: 3,
    id: `test-preset-${index}`,
    name: `Local guitar preset ${index}`,
    revision: 1,
    routing: { mode: "serial", input_layout: "stereo", output_layout: "stereo" },
    tempo: { bpm: 120, sync: false },
    quality: { profile: "balanced", oversampling: 1 },
    output_dsp: {
      modulation: {
        enabled: false,
        type: "chorus",
        voices: {
          chorus: { rate_hz: 1, depth_percent: 35, level_percent: 35 },
          tremolo: { rate_hz: 4, depth_percent: 55, level_percent: 100 },
          phaser: { rate_hz: 0.6, depth_percent: 55, level_percent: 65 },
          flanger: { rate_hz: 0.25, depth_percent: 35, level_percent: 35 },
        },
      },
      delay: { enabled: false, time_ms: 320, feedback_percent: 25, mix_percent: 18 },
    },
    stages: [{
      id: `stage-${index}`,
      effect_id: "clean-boost",
      effect_version: 1,
      enabled: true,
      parameters: [{ id: "gain_db", type: "number", value: 2 }],
    }],
    assets: [],
    controllers: [],
    scenes: [],
  };
}

function waitFor(predicate, message, timeoutMs = 3000) {
  return new Promise((resolve, reject) => {
    const deadline = performance.now() + timeoutMs;
    const poll = () => {
      if (predicate()) resolve();
      else if (performance.now() >= deadline) reject(new Error(message));
      else setTimeout(poll, 10);
    };
    poll();
  });
}

function dispatchLoadedPreset(preset) {
  window.dispatchEvent(new CustomEvent("multifx-browser-preset-loaded", {
    detail: { preset },
  }));
}

async function runFirstLoad() {
  await presetLibraryReady;
  const save = document.querySelector("#preset-library-save");
  const name = document.querySelector("#preset-library-name");
  const status = document.querySelector("#preset-library-status");
  const select = document.querySelector("#preset-library-select");
  assert(save && name && status && select && save.disabled,
    "Saving must stay disabled before the app validates a preset.");

  dispatchLoadedPreset(fixturePreset(1));
  assert(!save.disabled && name.value === "Local guitar preset 1",
    "A validated native preset should enable a local save with its current name.");
  const saveStartedAt = performance.now();
  save.click();
  await waitFor(() => select.options.length === 2,
    "The saved preset should appear in the bounded local library.");
  await waitFor(() => status.textContent.includes("saved in this browser"),
    "The completed save should be reported to the user.");
  const saveMs = performance.now() - saveStartedAt;
  const recordId = select.options[1].value;
  assert(status.textContent.includes("saved in this browser") && recordId,
    "Saving should report local-only storage and return a selectable record.");
  name.value = "   ";
  save.click();
  assert(status.textContent.includes("1 to 80 characters") &&
    select.options.length === 2,
    "An empty local display name must be rejected before storage.");
  sessionStorage.setItem(TEST_STATE_KEY, JSON.stringify({ recordId, saveMs }));
  location.reload();
}

async function runAfterReload() {
  await presetLibraryReady;
  const savedState = JSON.parse(sessionStorage.getItem(TEST_STATE_KEY) ?? "null");
  assert(savedState?.recordId, "The reload test should have a saved local preset ID.");
  const select = document.querySelector("#preset-library-select");
  const open = document.querySelector("#preset-library-open");
  const remove = document.querySelector("#preset-library-delete");
  const status = document.querySelector("#preset-library-status");
  assert(select.options.length === 2 && select.options[1].value === savedState.recordId,
    "IndexedDB should retain the preset after a full page reload.");

  select.value = savedState.recordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  assert(!open.disabled && !remove.disabled,
    "Selecting a stored preset should enable open and delete actions.");
  const openStartedAt = performance.now();
  open.click();
  await waitFor(() => document.querySelector("#browser-preset-status").value.startsWith("Loaded Local guitar preset 1"),
    "Opening a local preset should send it to the existing versioned-preset importer.");
  const openMs = performance.now() - openStartedAt;
  assert(window.__presetLibraryApplyCalls === 0 &&
    status.textContent.includes("opened for review"),
    "Opening should stage the preset for review without applying audio.");
  document.querySelector("#browser-preset-apply").click();
  assert(window.__presetLibraryApplyCalls === 1,
    "Applying should remain a separate explicit user action.");

  for (let index = 2; index < 17; index += 1) {
    dispatchLoadedPreset(fixturePreset(index));
    saveButton().click();
    await waitFor(() => select.options.length === Math.min(index + 1, 17),
      `Saved preset ${index} should appear in the library.`);
  }
  assert(select.options.length === 17,
    "The library should hold at most 16 records plus its placeholder option.");
  dispatchLoadedPreset(fixturePreset(17));
  saveButton().click();
  await waitFor(() => status.textContent.includes("limit is 16"),
    "The seventeenth preset should be rejected without replacing stored records.");
  assert(select.options.length === 17,
    "The record count should stay within the 16-preset bound.");

  const tooLarge = fixturePreset(18);
  const maxBytes = 1024 * 1024;
  const originalNameLength = tooLarge.name.length;
  const initialDocumentBytes = new TextEncoder().encode(JSON.stringify(tooLarge)).byteLength;
  tooLarge.name = "x".repeat(maxBytes - 32 - initialDocumentBytes + originalNameLength);
  const documentBytes = new TextEncoder().encode(JSON.stringify(tooLarge)).byteLength;
  const wrappedBytes = new TextEncoder().encode(JSON.stringify({
    name: tooLarge.name.slice(0, 80),
    preset: tooLarge,
  })).byteLength;
  assert(documentBytes <= maxBytes && wrappedBytes > maxBytes,
    "The fixture should fit the importer cap but exceed the local record cap.");
  dispatchLoadedPreset(tooLarge);
  assert(!saveButton().disabled,
    "A bounded, asset-free preset should be eligible for the local size check.");
  saveButton().click();
  assert(status.textContent.includes("1 MiB local library limit") &&
    select.options.length === 17,
    "An oversized local record should be rejected without writing to IndexedDB.");

  const invalidPreset = fixturePreset(19);
  invalidPreset.assets = [{ kind: "nam_model", relative_path: "model.nam" }];
  dispatchLoadedPreset(invalidPreset);
  assert(saveButton().disabled &&
    status.textContent.includes("supported, asset-free preset"),
    "External model assets must remain excluded from the browser-local library.");

  select.value = savedState.recordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  remove.click();
  await waitFor(() => select.options.length === 16,
    "Deleting one selected local entry should remove only that record.");
  assert(status.textContent.includes("removed from this browser") &&
    window.__presetLibraryNetworkCalls === 0 &&
    window.__presetLibraryDeviceRequests === 0 &&
    window.__presetLibraryAudioContexts === 0,
    "Local library actions must not access network, audio devices, or an AudioContext.");
  sessionStorage.removeItem(TEST_STATE_KEY);
  result.dataset.status = "passed";
  result.textContent = JSON.stringify({
    status: "passed",
    persistence: "IndexedDB survives reload",
    records: 16,
    openAppliesAudio: false,
    saveMs: Number(savedState.saveMs.toFixed(3)),
    openMs: Number(openMs.toFixed(3)),
    maximumRecordBytes: maxBytes,
    applyCalls: window.__presetLibraryApplyCalls,
    networkCalls: window.__presetLibraryNetworkCalls,
    deviceRequests: window.__presetLibraryDeviceRequests,
    audioContexts: window.__presetLibraryAudioContexts,
  });
}

function saveButton() {
  return document.querySelector("#preset-library-save");
}

async function run() {
  try {
    if (sessionStorage.getItem(TEST_STATE_KEY) === null) await runFirstLoad();
    else await runAfterReload();
  } catch (error) {
    result.dataset.status = "failed";
    result.textContent = JSON.stringify({
      status: "failed",
      message: error instanceof Error ? error.message : String(error),
    });
  }
}

void run();
