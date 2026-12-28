const result = document.querySelector("#browser-test-result");
const TEST_STATE_KEY = "multifx-preset-library-test-state-v2";
const DATABASE_NAME = "multifx-browser-preset-library";
const NAM_MODEL_LOADED_EVENT = "multifx-browser-nam-model-loaded";

window.__presetLibraryCaptureProvider = null;
window.addEventListener("multifx-browser-preset-capture-request", (event) => {
  if (typeof window.__presetLibraryCaptureProvider !== "function") return;
  Object.assign(event.detail, window.__presetLibraryCaptureProvider(event.detail));
});

async function sha256(bytes) {
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest),
    (value) => value.toString(16).padStart(2, "0")).join("");
}

async function createModelFile(seed, name = `test-${seed}.nam`) {
  const bytes = new Uint8Array([seed, seed + 1, seed + 2, seed + 3, seed + 4, seed + 5, seed + 6, seed + 7]);
  const file = new File([bytes], name);
  return { file, sha256: await sha256(await file.arrayBuffer()) };
}

function createValidNamFile(seed, name) {
  const document = JSON.stringify({
    version: "0.7.0",
    architecture: "Linear",
    config: {},
    weights: [seed],
    sample_rate: 48000,
  });
  return new File([document], name, { type: "application/json" });
}

function chooseFiles(input, files) {
  const transfer = new DataTransfer();
  for (const file of files) transfer.items.add(file);
  input.files = transfer.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

async function publishLoadedModel(file, digest, slotIndex = 0) {
  window.dispatchEvent(new CustomEvent(NAM_MODEL_LOADED_EVENT, {
    detail: { file, sha256: digest, byteLength: file.size, slotIndex },
  }));
}

async function seedLegacyDatabase() {
  const legacyModel = await createModelFile(88, "legacy-private-model.nam");
  const legacyModelBytes = await legacyModel.file.arrayBuffer();
  const legacyPreset = namPresetFixture(88, legacyModel.sha256);
  legacyPreset.id = "legacy-v1-preset";
  legacyPreset.name = "Legacy v1 preset";
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE_NAME, 1);
    request.onupgradeneeded = () => {
      const presets = request.result.createObjectStore("presets", { keyPath: "id" });
      const presetIndex = request.result.createObjectStore("preset_index", { keyPath: "id" });
      const namAssets = request.result.createObjectStore("nam_assets", { keyPath: "sha256" });
      const namAssetIndex = request.result.createObjectStore("nam_asset_index", { keyPath: "sha256" });
      const reference = {
        sha256: legacyModel.sha256,
        byteLength: legacyModel.file.size,
      };
      presets.add({
        id: legacyPreset.id,
        name: legacyPreset.name,
        preset: legacyPreset,
        updatedAt: 1,
        namAsset: reference,
      });
      presetIndex.add({ id: legacyPreset.id, name: legacyPreset.name,
        updatedAt: 1, namAsset: reference });
      namAssets.add({ sha256: legacyModel.sha256,
        byteLength: legacyModel.file.size, bytes: legacyModelBytes, updatedAt: 1 });
      namAssetIndex.add(reference);
    };
    request.onsuccess = () => {
      request.result.close();
      resolve();
    };
    request.onerror = () => reject(request.error ?? new Error("Could not create the v1 migration fixture."));
  });
}

function openLibraryDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE_NAME, 4);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("Could not inspect the test library."));
  });
}

const secondNamModelInput = document.createElement("input");
secondNamModelInput.id = "nam-model-file-2";
secondNamModelInput.type = "file";
secondNamModelInput.hidden = true;
document.body.append(secondNamModelInput);
window.__presetLibraryNamSlotLoads = [0, 0];
window.addEventListener(NAM_MODEL_LOADED_EVENT, (event) => {
  const slotIndex = event.detail?.slotIndex ?? 0;
  if (slotIndex === 0 || slotIndex === 1) {
    window.__presetLibraryNamSlotLoads[slotIndex] += 1;
  }
});
secondNamModelInput.addEventListener("change", async () => {
  const file = secondNamModelInput.files?.[0];
  if (!file) return;
  const digest = await sha256(await file.arrayBuffer());
  window.__presetLibraryNamModelLoads += 1;
  window.dispatchEvent(new CustomEvent(NAM_MODEL_LOADED_EVENT, {
    detail: { file, sha256: digest, byteLength: file.size, slotIndex: 1 },
  }));
});

async function readLibraryEntry(storeName, key) {
  const database = await openLibraryDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(storeName, "readonly");
    const request = transaction.objectStore(storeName).get(key);
    let value = null;
    request.onsuccess = () => {
      value = request.result ?? null;
    };
    request.onerror = () => {
      database.close();
      reject(request.error ?? new Error(`Could not read ${storeName}.`));
    };
    transaction.oncomplete = () => {
      database.close();
      resolve(value);
    };
    transaction.onerror = () => {
      database.close();
      reject(transaction.error ?? new Error(`Could not read ${storeName}.`));
    };
    transaction.onabort = () => {
      database.close();
      reject(transaction.error ?? new Error(`Could not read ${storeName}.`));
    };
  });
}

async function countLibraryEntries(storeName) {
  const database = await openLibraryDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(storeName, "readonly");
    const request = transaction.objectStore(storeName).count();
    let count = 0;
    request.onsuccess = () => {
      count = request.result;
    };
    request.onerror = () => {
      database.close();
      reject(request.error ?? new Error(`Could not count ${storeName}.`));
    };
    transaction.oncomplete = () => {
      database.close();
      resolve(count);
    };
    transaction.onerror = () => {
      database.close();
      reject(transaction.error ?? new Error(`Could not count ${storeName}.`));
    };
    transaction.onabort = () => {
      database.close();
      reject(transaction.error ?? new Error(`Could not count ${storeName}.`));
    };
  });
}

async function seedNamAssetIndex(entries) {
  const database = await openLibraryDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction("nam_asset_index", "readwrite");
    const store = transaction.objectStore("nam_asset_index");
    for (const entry of entries) store.put(entry);
    transaction.oncomplete = () => {
      database.close();
      resolve();
    };
    transaction.onerror = () => {
      database.close();
      reject(transaction.error ?? new Error("Could not prepare the NAM quota test."));
    };
    transaction.onabort = () => {
      database.close();
      reject(transaction.error ?? new Error("Could not prepare the NAM quota test."));
    };
  });
}

async function removeNamAssetIndexes(hashes) {
  const database = await openLibraryDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction("nam_asset_index", "readwrite");
    const store = transaction.objectStore("nam_asset_index");
    for (const hash of hashes) store.delete(hash);
    transaction.oncomplete = () => {
      database.close();
      resolve();
    };
    transaction.onerror = () => {
      database.close();
      reject(transaction.error ?? new Error("Could not clean the NAM quota test."));
    };
    transaction.onabort = () => {
      database.close();
      reject(transaction.error ?? new Error("Could not clean the NAM quota test."));
    };
  });
}

async function replaceStoredNamBytes(reference, bytes) {
  const database = await openLibraryDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction("nam_assets", "readwrite");
    transaction.objectStore("nam_assets").put({
      sha256: reference.sha256,
      byteLength: reference.byteLength,
      bytes,
      updatedAt: Date.now(),
    });
    transaction.oncomplete = () => {
      database.close();
      resolve();
    };
    transaction.onerror = () => {
      database.close();
      reject(transaction.error ?? new Error("Could not prepare the integrity test."));
    };
    transaction.onabort = () => {
      database.close();
      reject(transaction.error ?? new Error("Could not prepare the integrity test."));
    };
  });
}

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

function namPresetFixture(index, modelHash, modelQuality = null) {
  const preset = fixturePreset(index);
  preset.schema_version = modelQuality === null ? 9 : 10;
  preset.output_dsp.reverb = {
    enabled: false, mode: "room", time_seconds: 1.5,
    predelay_ms: 12, color_percent: 40, mix_percent: 15,
  };
  preset.output_dsp.spread = {
    enabled: false, offset_ms: 15, wobble_percent: 25,
    crossover_hz: 130, mix_percent: 100, wobble_enabled: true,
    crossover_enabled: true, diffuse_enabled: true,
  };
  preset.stages = [{
    id: `stage-mbc-${index}`,
    effect_id: "multiband-compressor",
    effect_version: 1,
    enabled: true,
    parameters: [
      { id: "peak_maximize", type: "boolean", value: true },
      { id: "mix", type: "number", value: 0.4 },
    ],
  }, {
    id: `stage-nam-${index}`,
    effect_id: "nam-amp",
    effect_version: modelQuality === null ? 1 : 2,
    enabled: true,
    parameters: [
      { id: "model", type: "asset", value: `asset-nam-${index}` },
      { id: "input_compensation_db", type: "number", value: 6 },
      { id: "tone_tilt_gain_db", type: "number", value: -3.5 },
      { id: "normalization_enabled", type: "boolean", value: true },
      { id: "normalization_trim_db", type: "number", value: 2.5 },
      { id: "amp_eq_enabled", type: "boolean", value: true },
      { id: "amp_eq_bass_db", type: "number", value: 3 },
      ...(modelQuality === null ? [] : [
        { id: "model_quality", type: "choice", value: modelQuality },
        { id: "model_quality_sha256", type: "string", value: modelHash },
      ]),
    ],
  }];
  preset.assets = [{
    id: `asset-nam-${index}`,
    kind: "nam_model",
    path: "models/user-model.nam",
    sha256: modelHash,
    provenance: {
      origin: "user-supplied local model",
      license: "user supplied",
      attribution: "user supplied",
    },
  }];
  preset.scenes = [{
    id: `scene-nam-${index}`,
    name: "Lower input level",
    overrides: [{
      stage_id: `stage-nam-${index}`,
      parameters: [
        { id: "input_compensation_db", type: "number", value: -6 },
        { id: "tone_tilt_gain_db", type: "number", value: 2.25 },
        { id: "normalization_enabled", type: "boolean", value: true },
        { id: "amp_eq_enabled", type: "boolean", value: true },
        { id: "amp_eq_bass_db", type: "number", value: -3 },
      ],
    }, {
      stage_id: `stage-mbc-${index}`,
      parameters: [
        { id: "peak_maximize", type: "boolean", value: false },
        { id: "mix", type: "number", value: 0.25 },
      ],
    }],
  }];
  return preset;
}

function twoNamPresetFixture(index, modelHash) {
  const preset = namPresetFixture(index, modelHash);
  const firstStage = preset.stages.find((stage) => stage.effect_id === "nam-amp");
  const firstAsset = preset.assets[0];
  const secondStageId = `stage-nam-${index}-second`;
  const secondAssetId = `asset-nam-${index}-second`;
  const secondStage = structuredClone(firstStage);
  secondStage.id = secondStageId;
  secondStage.parameters = secondStage.parameters.map((parameter) =>
    parameter.id === "model" ? { ...parameter, value: secondAssetId } : parameter);
  preset.stages.push(secondStage);
  preset.assets.push({ ...structuredClone(firstAsset), id: secondAssetId });
  return preset;
}

function twoNamStagesOneAssetFixture(index, modelHash) {
  const preset = twoNamPresetFixture(index, modelHash);
  const sharedAssetId = preset.assets[0].id;
  const secondStage = preset.stages.find((stage) =>
    stage.id === `stage-nam-${index}-second`);
  secondStage.parameters = secondStage.parameters.map((parameter) =>
    parameter.id === "model" ? { ...parameter, value: sharedAssetId } : parameter);
  preset.assets = [preset.assets[0]];
  return preset;
}

function nativeV11MbcProfilePreset(index) {
  const preset = fixturePreset(index);
  preset.schema_version = 11;
  preset.name = `Local MBC profile ${index}`;
  preset.output_dsp.reverb = {
    enabled: false, mode: "room", time_seconds: 1.5,
    predelay_ms: 12, color_percent: 40, mix_percent: 15,
  };
  preset.output_dsp.spread = {
    enabled: false, offset_ms: 15, wobble_percent: 25,
    crossover_hz: 130, mix_percent: 100, wobble_enabled: true,
    crossover_enabled: true, diffuse_enabled: true,
  };
  const values = {
    low_mid_crossover_hz: 160,
    mid_high_crossover_hz: 2400,
    crossover_slope: "24db-per-octave",
    auto_attack_release: false,
    low_threshold_db: -36,
    low_ratio: 4,
    low_knee_db: 4,
    low_attack_ms: 8,
    low_release_ms: 95,
    low_level_db: 1.5,
    low_detector: "rms",
    low_muted: false,
    mid_threshold_db: -34,
    mid_ratio: 4.2,
    mid_knee_db: 4,
    mid_attack_ms: 6,
    mid_release_ms: 80,
    mid_level_db: 1,
    mid_detector: "rms",
    mid_muted: false,
    high_threshold_db: -31,
    high_ratio: 3.2,
    high_knee_db: 3,
    high_attack_ms: 3,
    high_release_ms: 70,
    high_level_db: 0.5,
    high_detector: "rms",
    high_muted: false,
    output_level_db: -0.5,
    balance_percent: 0,
    bypass_mode: "thru",
    cross_band_link: 0.45,
    low_band_audio_high_pass: false,
    peak_maximize: false,
    mix: 0.68,
    low_harmonic_mode: "clean",
    mid_harmonic_mode: "clean",
    high_harmonic_mode: "clean",
  };
  const booleanIds = new Set([
    "auto_attack_release", "low_muted", "mid_muted", "high_muted",
    "low_band_audio_high_pass", "peak_maximize",
  ]);
  const choiceIds = new Set([
    "crossover_slope", "low_detector", "mid_detector", "high_detector",
    "bypass_mode", "low_harmonic_mode", "mid_harmonic_mode",
    "high_harmonic_mode",
  ]);
  preset.stages = [{
    id: `stage-mbc-v11-${index}`,
    effect_id: "multiband-compressor",
    effect_version: 2,
    enabled: false,
    parameters: Object.entries(values).map(([id, value]) => ({
      id,
      type: booleanIds.has(id) ? "boolean"
        : choiceIds.has(id) ? "choice" : "number",
      value,
    })),
  }];
  preset.scenes = [{
    id: `scene-mbc-v11-${index}`,
    name: "Profile with sparse override",
    overrides: [{
      stage_id: `stage-mbc-v11-${index}`,
      enabled: true,
      parameters: [{ id: "mid_ratio", type: "number", value: 3.5 }],
    }],
  }];
  return preset;
}

function nativeV12PickBurstPreset(index) {
  const preset = fixturePreset(index);
  preset.schema_version = 12;
  preset.name = `Local Pick Burst profile ${index}`;
  preset.output_dsp.reverb = {
    enabled: false, mode: "room", time_seconds: 1.5,
    predelay_ms: 12, color_percent: 40, mix_percent: 15,
  };
  preset.output_dsp.spread = {
    enabled: false, offset_ms: 15, wobble_percent: 25,
    crossover_hz: 130, mix_percent: 100, wobble_enabled: true,
    crossover_enabled: true, diffuse_enabled: true,
  };
  preset.stages = [{
    id: `stage-pick-burst-v12-${index}`,
    effect_id: "pick-burst",
    effect_version: 1,
    enabled: false,
    parameters: [
      { id: "threshold_db", type: "number", value: -30 },
      { id: "decay_ms", type: "number", value: 400 },
      { id: "power", type: "number", value: 0.5 },
      { id: "tone_hz", type: "number", value: 3600 },
      { id: "mix", type: "number", value: 0.75 },
      { id: "level_db", type: "number", value: -2 },
    ],
  }];
  preset.scenes = [{
    id: `scene-pick-burst-v12-${index}`,
    name: "Pick Burst scene",
    overrides: [{
      stage_id: `stage-pick-burst-v12-${index}`,
      enabled: true,
      parameters: [
        { id: "threshold_db", type: "number", value: -24 },
        { id: "decay_ms", type: "number", value: 520 },
      ],
    }],
  }];
  return preset;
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
  result.textContent = "phase: first load starting";
  await presetLibraryReady;
  result.textContent = "phase: library ready";
  const save = document.querySelector("#preset-library-save");
  const name = document.querySelector("#preset-library-name");
  const status = document.querySelector("#preset-library-status");
  const select = document.querySelector("#preset-library-select");
  assert(save && name && status && select && save.disabled,
    "Saving must stay disabled before the app validates a preset.");
  assert(select.options.length === 2 && select.options[1].textContent.includes("Legacy v1 preset"),
    "The v2 schema upgrade should retain the existing v1 preset and metadata index.");
  const migratedLegacyRecord = await readLibraryEntry("presets", "legacy-v1-preset");
  assert(Array.isArray(migratedLegacyRecord?.namAssets) &&
    migratedLegacyRecord.namAssets.length === 1 &&
    migratedLegacyRecord.namAssets[0].stageId === "stage-nam-88" &&
    !Object.hasOwn(migratedLegacyRecord, "namAsset"),
  "The version-4 upgrade should migrate one legacy NAM reference to its stable stage ID.");
  const migratedLegacyAsset = await readLibraryEntry("nam_assets",
    migratedLegacyRecord.namAssets[0].sha256);
  assert(migratedLegacyAsset?.bytes instanceof ArrayBuffer &&
    await sha256(migratedLegacyAsset.bytes) === migratedLegacyRecord.namAssets[0].sha256,
  "The legacy migration should retain the exact stored model bytes.");

  const v4Preset = fixturePreset(40);
  v4Preset.schema_version = 4;
  v4Preset.output_dsp.reverb = {
    enabled: true, mode: "plate", time_seconds: 2.4,
    predelay_ms: 18, color_percent: 52, mix_percent: 28,
  };
  dispatchLoadedPreset(v4Preset);
  assert(!save.disabled && name.value === "Local guitar preset 40",
    "The local preset library should accept native v4 reverb settings.");

  const { file: modelFile, sha256: modelHash } = await createModelFile(9, "private-original-model-name.nam");
  assert(migratedLegacyRecord.namAssets[0].sha256 !== modelHash &&
    migratedLegacyRecord.namAssets[0].byteLength > 0,
  "The migrated legacy reference should preserve its exact hash and byte length.");
  await publishLoadedModel(modelFile, modelHash);
  const qualityPreset = namPresetFixture(1, modelHash, "lite");
  const mismatchedQualityHashPreset = structuredClone(qualityPreset);
  mismatchedQualityHashPreset.stages[1].parameters.find((parameter) =>
    parameter.id === "model_quality_sha256").value = "a".repeat(64);
  dispatchLoadedPreset(mismatchedQualityHashPreset);
  assert(save.disabled,
    "The local library must reject a v2 NAM quality identity that differs from its exact-hash model asset.");
  dispatchLoadedPreset(qualityPreset);
  assert(!save.disabled && name.value === "Local guitar preset 1",
    "A validated v2 Lite NAM preset with exact-hash quality binding should enable a local save.");
  const includeNam = document.querySelector("#preset-library-include-nam");
  assert(!includeNam.disabled && !includeNam.checked,
    "A model with an exact hash should make its attachment opt-in and leave it unchecked by default.");

  const wrongModel = await createModelFile(71, "different-local-model.nam");
  await publishLoadedModel(wrongModel.file, wrongModel.sha256);
  window.dispatchEvent(new CustomEvent(NAM_MODEL_LOADED_EVENT, {
    detail: {
      file: modelFile,
      sha256: modelHash,
      byteLength: modelFile.size,
      slotIndex: 1,
    },
  }));
  dispatchLoadedPreset(namPresetFixture(2, modelHash));
  includeNam.checked = true;
  save.click();
  await waitFor(() => status.textContent.includes("Every NAM model must match its loaded slot"),
    `The library should reject attaching a different model from the one the preset names (status: ${status.textContent}).`);
  assert(select.options.length === 2 && await countLibraryEntries("presets") === 1,
    "Rejecting a mismatched attachment must not write preset or asset data.");

  await publishLoadedModel(modelFile, modelHash);
  dispatchLoadedPreset(qualityPreset);
  includeNam.checked = true;
  const saveStartedAt = performance.now();
  save.click();
  await waitFor(() => select.options.length === 3,
    "The saved preset should appear in the bounded local library.");
  await waitFor(() => status.textContent.includes("separate local NAM attachment"),
    "The completed save should report the separately stored NAM attachment.");
  const saveMs = performance.now() - saveStartedAt;
  const recordId = select.value;
  assert(status.textContent.includes("separate local NAM attachment") && recordId &&
    !includeNam.checked,
    "Saving should report local-only storage and return a selectable record.");
  const presetRecord = await readLibraryEntry("presets", recordId);
  const namReference = presetRecord?.namAssets?.[0];
  const namAsset = await readLibraryEntry("nam_assets", modelHash);
  const namIndex = await readLibraryEntry("nam_asset_index", modelHash);
  assert(presetRecord?.namAssets?.length === 1 &&
    namReference?.stageId === "stage-nam-1" &&
    namReference.sha256 === modelHash && namReference.byteLength === modelFile.size &&
    presetRecord.preset.assets[0].sha256 === modelHash &&
    presetRecord.preset.stages[0].parameters[0].id === "peak_maximize" &&
    presetRecord.preset.stages[0].parameters[0].value === true &&
    presetRecord.preset.stages[0].parameters[1].id === "mix" &&
    presetRecord.preset.stages[0].parameters[1].value === 0.4 &&
    presetRecord.preset.stages[1].parameters.find((parameter) =>
      parameter.id === "input_compensation_db")?.value === 6 &&
    presetRecord.preset.scenes[0].overrides[0].parameters[0].value === -6 &&
    presetRecord.preset.scenes[0].overrides[1].parameters[0].value === false &&
    presetRecord.preset.scenes[0].overrides[1].parameters[1].value === 0.25 &&
    !JSON.stringify(presetRecord.preset).includes(modelFile.name) &&
    namAsset?.bytes instanceof ArrayBuffer && namAsset.bytes.byteLength === modelFile.size &&
    !Object.hasOwn(namAsset, "name") &&
    namIndex?.sha256 === modelHash && !Object.hasOwn(namIndex, "bytes"),
    "The library should persist exact model bytes separately and store only a hash/size reference with the preset.");

  const wrongSecondSlot = await createModelFile(71, "different-second-slot.nam");
  await publishLoadedModel(wrongSecondSlot.file, wrongSecondSlot.sha256, 1);
  const twoStagePreset = twoNamPresetFixture(31, modelHash);
  dispatchLoadedPreset(twoStagePreset);
  includeNam.checked = true;
  save.click();
  await waitFor(() => status.textContent.includes("Every NAM model must match its loaded slot"),
    "A two-stage preset must reject a model that does not match slot two.");
  assert(select.options.length === 3 && await countLibraryEntries("presets") === 2 &&
    await countLibraryEntries("nam_assets") === 2,
  "A mismatch in either slot must reject the complete save without writing a preset or asset.");

  await publishLoadedModel(modelFile, modelHash, 1);
  dispatchLoadedPreset(twoStagePreset);
  includeNam.checked = true;
  save.click();
  await waitFor(() => select.options.length === 4,
    "A two-stage preset with both exact-hash slots should save as one library record.");
  await waitFor(() => select.value !== "" &&
    select.options.length === 4 &&
    !document.querySelector("#preset-library-restore-nam").disabled,
  "The saved two-stage preset should become selected and restorable.");
  const twoStageRecordId = select.value;
  const twoStageRecord = await readLibraryEntry("presets", twoStageRecordId);
  assert(twoStageRecord?.namAssets?.length === 2 &&
    twoStageRecord.namAssets[0].stageId === "stage-nam-31" &&
    twoStageRecord.namAssets[1].stageId === "stage-nam-31-second" &&
    twoStageRecord.namAssets.every((reference) => reference.sha256 === modelHash) &&
    await countLibraryEntries("nam_assets") === 2,
  "Two stable stage references to one hash should share a single stored asset record.");

  const restoreNamForTwoSlots = document.querySelector("#preset-library-restore-nam");
  const slotLoadsBeforeRestore = [...window.__presetLibraryNamSlotLoads];
  restoreNamForTwoSlots.click();
  await waitFor(() => (window.__presetLibraryNamSlotLoads[0] === slotLoadsBeforeRestore[0] + 1 &&
    window.__presetLibraryNamSlotLoads[1] === slotLoadsBeforeRestore[1] + 1) ||
    status.textContent.startsWith("Could not restore"),
  "A saved two-stage preset should finish or report a restore error.");
  assert(window.__presetLibraryNamSlotLoads[0] === slotLoadsBeforeRestore[0] + 1 &&
    window.__presetLibraryNamSlotLoads[1] === slotLoadsBeforeRestore[1] + 1,
  `A saved two-stage preset should restore each verified asset into its matching slot (status: ${status.textContent}).`);
  const twoSlotLoadCount = window.__presetLibraryNamModelLoads;
  const corruptedSharedBytes = new Uint8Array(modelFile.size);
  corruptedSharedBytes.fill(255);
  await replaceStoredNamBytes({ sha256: modelHash, byteLength: modelFile.size },
    corruptedSharedBytes.buffer);
  restoreNamForTwoSlots.click();
  await waitFor(() => status.textContent.includes("SHA-256 integrity check"),
    "A corrupt hash shared by both slots must fail before either slot is changed.");
  assert(window.__presetLibraryNamModelLoads === twoSlotLoadCount &&
    window.__presetLibraryNamSlotLoads[0] === slotLoadsBeforeRestore[0] + 1 &&
    window.__presetLibraryNamSlotLoads[1] === slotLoadsBeforeRestore[1] + 1,
  "A preflight hash failure must not partially restore either NAM slot.");
  await replaceStoredNamBytes({ sha256: modelHash, byteLength: modelFile.size },
    await modelFile.arrayBuffer());
  const sharedAssetIdPreset = twoNamStagesOneAssetFixture(32, modelHash);
  dispatchLoadedPreset(sharedAssetIdPreset);
  includeNam.checked = true;
  save.click();
  await waitFor(() => select.options.length === 5 &&
    !document.querySelector("#preset-library-restore-nam").disabled,
  "Two NAM stages that reference one shared preset asset should be accepted.");
  const sharedAssetIdRecord = await readLibraryEntry("presets", select.value);
  assert(sharedAssetIdRecord?.namAssets?.length === 2 &&
    sharedAssetIdRecord.preset.assets.length === 1 &&
    sharedAssetIdRecord.preset.stages.filter((stage) => stage.effect_id === "nam-amp")
      .every((stage) => stage.parameters.find((parameter) => parameter.id === "model")
        ?.value === sharedAssetIdRecord.preset.assets[0].id),
  "Both stageId references should remain valid when two NAM stages share one preset asset ID.");
  select.value = sharedAssetIdRecord.id;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  const deleteSaved = document.querySelector("#preset-library-delete");
  deleteSaved.click();
  assert(!document.getElementById("preset-delete-model").hidden &&
    document.getElementById("preset-delete-dialog").getAttribute("aria-describedby").includes("preset-delete-model"),
  "The confirmation must disclose attached model removal.");
  document.getElementById("preset-delete-cancel").click();
  assert(select.value === sharedAssetIdRecord.id &&
    await readLibraryEntry("presets", sharedAssetIdRecord.id) && await countLibraryEntries("nam_assets") === 2,
  "Cancel must keep the selected preset and all models.");
  deleteSaved.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.options.length === 4,
    "The shared-asset preset should delete as one record without disturbing its deduplicated bytes.");
  assert(await countLibraryEntries("nam_assets") === 2,
    "The shared asset should remain because other presets reference its hash.");

  const packFileA = createValidNamFile(3, "private-pack-model-a.nam");
  const packFileADuplicate = createValidNamFile(3, "another-private-copy.nam");
  const packFileB = createValidNamFile(4, "private-pack-model-b.nam");
  const packHashA = await sha256(await packFileA.arrayBuffer());
  const packHashB = await sha256(await packFileB.arrayBuffer());
  const packFileInput = document.querySelector("#preset-library-nam-pack-files");
  const importPack = document.querySelector("#preset-library-import-nam-pack");
  chooseFiles(packFileInput, [packFileA, packFileADuplicate, packFileB]);
  const packImportStartedAt = performance.now();
  result.textContent = "phase: importing local NAM pack";
  importPack.click();
  await waitFor(() => status.textContent.includes("2 unique NAM models saved together"),
    `A local pack should inspect and store distinct valid models as one transaction (status: ${status.textContent}).`);
  const packImportMs = performance.now() - packImportStartedAt;
  const packSelect = document.querySelector("#preset-library-nam-pack-select");
  const packId = packSelect.value;
  const packRecord = await readLibraryEntry("nam_packs", packId);
  const packAssetA = await readLibraryEntry("nam_assets", packHashA);
  const packIndexA = await readLibraryEntry("nam_asset_index", packHashA);
  assert(packId && packRecord?.assets?.length === 2 &&
    packRecord.assets.some((asset) => asset.sha256 === packHashA) &&
    packRecord.assets.some((asset) => asset.sha256 === packHashB) &&
    packAssetA?.bytes instanceof Blob &&
    await sha256(await packAssetA.bytes.arrayBuffer()) === packHashA &&
    packIndexA?.sha256 === packHashA &&
    !JSON.stringify(packRecord).includes(packFileA.name) &&
    !JSON.stringify(packRecord).includes(packFileB.name) &&
    !Object.hasOwn(packAssetA, "name"),
  "A pack should deduplicate identical files, preserve exact hashes, and omit source filenames.");

  const beforeInvalidPack = await countLibraryEntries("nam_assets");
  const validBeforeFailure = createValidNamFile(5, "valid-before-invalid.nam");
  const invalidPackFile = new File(["{"], "malformed-pack-item.nam", {
    type: "application/json",
  });
  chooseFiles(packFileInput, [validBeforeFailure, invalidPackFile]);
  importPack.click();
  await waitFor(() => status.textContent.includes("NAM pack import rejected; no pack data was changed"),
    "One malformed file should reject the whole pack before any model is stored.");
  assert(await countLibraryEntries("nam_assets") === beforeInvalidPack &&
    await countLibraryEntries("nam_packs") === 1,
  "A rejected pack must not leave a partial model or pack record.");

  const quotaIndexes = Array.from({ length: 4 }, (_, index) => ({
    sha256: String(index + 1).repeat(64),
    byteLength: index < 3 ? 16 * 1024 * 1024 : 16 * 1024 * 1024 - 8,
  }));
  await seedNamAssetIndex(quotaIndexes);
  const overQuotaPackFile = createValidNamFile(6, "over-quota-pack.nam");
  chooseFiles(packFileInput, [overQuotaPackFile]);
  result.textContent = "phase: checking bounded 64 MiB rejection";
  importPack.click();
  await waitFor(() => status.textContent.includes("64 MiB total; no pack data was changed"),
    "A pack that exceeds the existing asset budget should fail atomically.");
  assert(await countLibraryEntries("nam_assets") === 4 &&
    await countLibraryEntries("nam_packs") === 1,
  "Rejecting a pack over the storage bound must preserve every prior model and manifest.");
  const quotaCandidate = await createModelFile(77);
  await publishLoadedModel(quotaCandidate.file, quotaCandidate.sha256);
  dispatchLoadedPreset(namPresetFixture(2, quotaCandidate.sha256));
  includeNam.checked = true;
  save.click();
  await waitFor(() => status.textContent.includes("64 MiB total"),
    "The 64 MiB total storage bound should reject another unique model.");
  assert(select.options.length === 4 &&
    await countLibraryEntries("nam_assets") === 4 &&
    await countLibraryEntries("nam_asset_index") === 8 &&
    await countLibraryEntries("nam_packs") === 1,
  "Rejecting a model over the total-byte bound must leave preset and model bytes unchanged.");
  await removeNamAssetIndexes(quotaIndexes.map((entry) => entry.sha256));
  assert(await countLibraryEntries("nam_asset_index") === 4,
    "Cleaning the quota fixture should retain the real local NAM attachment index.");
  includeNam.checked = true;
  name.value = "   ";
  save.click();
  assert(status.textContent.includes("1 to 80 characters") &&
    select.options.length === 4,
    "An empty local display name must be rejected before storage.");
  sessionStorage.setItem(TEST_STATE_KEY, JSON.stringify({
    recordId,
    saveMs,
    namSha256: modelHash,
    namByteLength: modelFile.size,
    namHashes: [modelHash],
    namPackId: packId,
    namPackHashes: [packHashA, packHashB],
    twoStageRecordId,
    packImportMs,
    packSelectedBytes: 2 * packFileA.size + packFileB.size,
    packStoredBytes: packFileA.size + packFileB.size,
  }));
  location.reload();
}

async function runAfterReload() {
  result.textContent = "phase: post-reload assignment test starting";
  await presetLibraryReady;
  result.textContent = "phase: post-reload library ready";
  const savedState = JSON.parse(sessionStorage.getItem(TEST_STATE_KEY) ?? "null");
  assert(savedState?.recordId, "The reload test should have a saved local preset ID.");
  const select = document.querySelector("#preset-library-select");
  const open = document.querySelector("#preset-library-open");
  const restoreNam = document.querySelector("#preset-library-restore-nam");
  const remove = document.querySelector("#preset-library-delete");
  const packSelect = document.querySelector("#preset-library-nam-pack-select");
  const deletePack = document.querySelector("#preset-library-delete-nam-pack");
  const modelSelect = document.querySelector("#preset-library-nam-model-select");
  const loadModel = document.querySelector("#preset-library-load-nam-model");
  const status = document.querySelector("#preset-library-status");
  if (await verifyEditedPresetCopyLifecycle(savedState, select, open, remove, status)) {
    return;
  }
  assert(Array.from(select.options).some((option) => option.value === savedState.recordId) &&
    Array.from(select.options).some((option) => option.textContent.includes("Legacy v1 preset")),
    "IndexedDB should retain both v1 and new preset records after a full page reload.");
  assert(Array.from(select.options).some((option) => option.value === savedState.recordId &&
    option.textContent.includes("NAM attached")),
    "The library index should identify a saved local NAM attachment.");
  assert(Array.from(packSelect.options).some((option) =>
    option.value === savedState.namPackId) &&
    savedState.namPackHashes.every((hash) =>
      Array.from(modelSelect.options).some((option) => option.value === hash)),
  "The verified NAM pack and its exact-hash model list should persist across a reload.");

  const assignStage = document.querySelector("#preset-library-assign-nam-stage");
  const assignName = document.querySelector("#preset-library-assign-nam-name");
  const assignOrigin = document.querySelector("#preset-library-assign-nam-origin");
  const assignLicense = document.querySelector("#preset-library-assign-nam-license");
  const assignAttribution = document.querySelector("#preset-library-assign-nam-attribution");
  const assignButton = document.querySelector("#preset-library-assign-nam");
  assert(savedState.twoStageRecordId && assignStage && assignName && assignOrigin &&
    assignLicense && assignAttribution && assignButton,
  "The reloaded two-stage preset should have explicit stage-assignment controls.");
  select.value = savedState.twoStageRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  await waitFor(() => assignStage.options.length === 3 && !assignStage.disabled,
    "The two-stage preset should expose both stable NAM stage targets.");
  assert(assignStage.options[1].value === "stage-nam-31" &&
    assignStage.options[2].value === "stage-nam-31-second",
  "Assignment choices should identify the two stable NAM stages in slot order.");
  const twoStageSourceBefore = await readLibraryEntry("presets", savedState.twoStageRecordId);
  const twoStageSourceSnapshot = JSON.stringify(twoStageSourceBefore);
  const twoSlotAssignmentHash = savedState.namPackHashes[1];
  modelSelect.value = twoSlotAssignmentHash;
  modelSelect.dispatchEvent(new Event("change", { bubbles: true }));
  assignStage.value = "stage-nam-31-second";
  assignStage.dispatchEvent(new Event("change", { bubbles: true }));
  assignName.value = "Assigned second NAM slot";
  assignOrigin.value = "user-supplied local NAM pack";
  assignLicense.value = "user-confirmed model license";
  assignAttribution.value = "user-entered model attribution";
  for (const input of [assignName, assignOrigin, assignLicense, assignAttribution]) {
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }
  await waitFor(() => !assignButton.disabled,
    `The second stage, selected pack model, and provenance should enable assignment (status: ${status.textContent}).`);
  const sourceAsset = await readLibraryEntry("nam_assets", savedState.namSha256);
  const sourceBytesBeforeCorruption = sourceAsset.bytes.slice(0);
  const corruptedSourceBytes = new Uint8Array(sourceAsset.byteLength);
  corruptedSourceBytes.fill(255);
  await replaceStoredNamBytes({
    sha256: savedState.namSha256,
    byteLength: savedState.namByteLength,
  }, corruptedSourceBytes.buffer);
  assignButton.click();
  await waitFor(() => status.textContent.includes("NAM assignment rejected") &&
    status.textContent.includes("SHA-256 integrity check"),
  "Assignment should reject corrupted source-slot bytes before creating a copy.");
  assert(select.options.length === 4 &&
    JSON.stringify(await readLibraryEntry("presets", savedState.twoStageRecordId)) ===
      twoStageSourceSnapshot,
  "A stale source hash must not mutate the original preset or add a partial copy.");
  await replaceStoredNamBytes({
    sha256: savedState.namSha256,
    byteLength: savedState.namByteLength,
  }, sourceBytesBeforeCorruption);
  assignButton.click();
  await waitFor(() => status.textContent.includes("new local preset copy") &&
    select.options.length === 5,
  `Assigning the selected second stage should create a new copy (status: ${status.textContent}; options: ${select.options.length}).`);
  const assignedTwoStageId = select.value;
  const assignedTwoStage = await readLibraryEntry("presets", assignedTwoStageId);
  const assignedStageOne = assignedTwoStage?.preset?.stages?.find((stage) =>
    stage.id === "stage-nam-31");
  const assignedStageTwo = assignedTwoStage?.preset?.stages?.find((stage) =>
    stage.id === "stage-nam-31-second");
  const assetForStage = (preset, stage) => {
    const assetId = stage?.parameters?.find((parameter) => parameter.id === "model")?.value;
    return preset?.assets?.find((asset) => asset.id === assetId);
  };
  const firstStageAsset = assetForStage(assignedTwoStage?.preset, assignedStageOne);
  const secondStageAsset = assetForStage(assignedTwoStage?.preset, assignedStageTwo);
  assert(assignedTwoStage?.namAssets?.length === 2 &&
    assignedTwoStage.namAssets[0].stageId === "stage-nam-31" &&
    assignedTwoStage.namAssets[0].sha256 === savedState.namSha256 &&
    assignedTwoStage.namAssets[1].stageId === "stage-nam-31-second" &&
    assignedTwoStage.namAssets[1].sha256 === twoSlotAssignmentHash &&
    firstStageAsset?.sha256 === savedState.namSha256 &&
    firstStageAsset?.provenance?.origin === twoStageSourceBefore.preset.assets[0].provenance.origin &&
    secondStageAsset?.sha256 === twoSlotAssignmentHash &&
    secondStageAsset?.provenance?.origin === assignOrigin.value &&
    assignedStageOne?.parameters.find((parameter) => parameter.id === "input_compensation_db")?.value === 6 &&
    assignedStageTwo?.parameters.find((parameter) => parameter.id === "input_compensation_db")?.value === 0 &&
    JSON.stringify(await readLibraryEntry("presets", savedState.twoStageRecordId)) ===
      twoStageSourceSnapshot,
  "Targeting slot two should preserve slot one's hash/provenance and the source preset while resetting only the assigned stage.");
  select.value = assignedTwoStageId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  remove.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.options.length === 4 && !Array.from(select.options).some((option) =>
    option.value === assignedTwoStageId),
  "The assigned copy should be independently removable without changing its source.");
  select.value = savedState.twoStageRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  remove.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.options.length === 3 && !Array.from(select.options).some((option) =>
    option.value === savedState.twoStageRecordId),
  "Removing the two-stage source should restore the prior preset count.");

  select.value = savedState.recordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  assert(!open.disabled && !remove.disabled && !restoreNam.disabled,
    "Selecting a stored preset should enable review, delete, and explicit NAM restore.");
  const importsBeforeOpen = window.__presetLibraryImportedPresetIds.length;
  const openStartedAt = performance.now();
  open.click();
  await waitFor(() => window.__presetLibraryImportedPresetIds.length > importsBeforeOpen &&
    window.__presetLibraryImportedPresetIds.at(-1) === savedState.recordId,
    "Opening a local preset should send it to the existing versioned-preset importer.");
  const openMs = performance.now() - openStartedAt;
  const reopenedPreset = JSON.parse(await document.querySelector("#browser-preset-file").files[0].text());
  assert(reopenedPreset.assets[0].sha256 === savedState.namSha256 &&
    reopenedPreset.schema_version === 10 &&
    reopenedPreset.stages[0].parameters[0].id === "peak_maximize" &&
    reopenedPreset.stages[0].parameters[0].value === true &&
    reopenedPreset.stages[0].parameters[1].id === "mix" &&
    reopenedPreset.stages[0].parameters[1].value === 0.4 &&
    reopenedPreset.stages[1].parameters.find((parameter) =>
      parameter.id === "input_compensation_db")?.value === 6 &&
    reopenedPreset.stages[1].parameters.find((parameter) =>
      parameter.id === "tone_tilt_gain_db")?.value === -3.5 &&
    reopenedPreset.stages[1].effect_version === 2 &&
    reopenedPreset.stages[1].parameters.find((parameter) =>
      parameter.id === "model_quality")?.value === "lite" &&
    reopenedPreset.stages[1].parameters.find((parameter) =>
      parameter.id === "model_quality_sha256")?.value === savedState.namSha256 &&
    reopenedPreset.scenes[0].overrides[0].parameters.find((parameter) =>
      parameter.id === "input_compensation_db")?.value === -6 &&
    reopenedPreset.scenes[0].overrides[0].parameters.find((parameter) =>
      parameter.id === "tone_tilt_gain_db")?.value === 2.25 &&
    reopenedPreset.scenes[0].overrides[1].parameters[0].id === "peak_maximize" &&
    reopenedPreset.scenes[0].overrides[1].parameters[0].value === false &&
    reopenedPreset.scenes[0].overrides[1].parameters[1].id === "mix" &&
    reopenedPreset.scenes[0].overrides[1].parameters[1].value === 0.25,
  "Opening should round-trip the exact NAM hash, native-v9 MBC, and v7 NAM base/scene settings.");
  assert(window.__presetLibraryApplyCalls === 0 &&
    status.textContent.includes("opened for review"),
    "Opening should stage the preset for review without applying audio.");
  assert(window.__presetLibraryNamModelLoads === 0,
    "Opening a saved preset must not automatically restore or load its NAM file.");
  document.querySelector("#browser-preset-apply").click();
  assert(window.__presetLibraryApplyCalls === 1,
    "Applying should remain a separate explicit user action.");

  window.dispatchEvent(new CustomEvent("multifx-midi-preset-recall", {
    detail: { presetId: savedState.recordId },
  }));
  window.dispatchEvent(new CustomEvent("multifx-midi-preset-recall", {
    detail: { presetId: savedState.recordId },
  }));
  await waitFor(() => window.__presetLibraryApplyCalls === 2 &&
    status.textContent.includes("MIDI Program Change applied Local guitar preset 1"),
  "A learned MIDI Program Change should reopen its stable local preset ID, use the apply route, and ignore a concurrent recall.");
  assert(window.__presetLibraryApplyCalls === 2,
    "Concurrent Program Changes must not queue a second preset application.");
  assert(JSON.parse(await document.querySelector("#browser-preset-file").files[0].text()).id ===
    reopenedPreset.id,
  "MIDI Program Change recall should pass the stored, validated preset through the existing importer.");

  const restoreStartedAt = performance.now();
  restoreNam.click();
  await waitFor(() => window.__presetLibraryNamModelLoads === 1 &&
    status.textContent.includes("loaded bypassed"),
  "Explicit restore should pass a hash-verified synthetic File through the NAM file input.");
  const restoreMs = performance.now() - restoreStartedAt;
  assert(document.querySelector("#nam-model-file").files[0].name ===
    `local-nam-${savedState.namSha256.slice(0, 12)}.nam` &&
    document.querySelector("#nam-model-file").files[0].size === savedState.namByteLength,
    "Restore should use a sanitized hash-derived filename without the original filename.");

  const corruptedBytes = new Uint8Array(savedState.namByteLength);
  corruptedBytes.fill(255);
  await replaceStoredNamBytes(
    { sha256: savedState.namSha256, byteLength: savedState.namByteLength },
    corruptedBytes.buffer,
  );
  restoreNam.click();
  await waitFor(() => status.textContent.includes("SHA-256 integrity check"),
    "Modified model bytes should fail verification before reaching the NAM input.");
  assert(window.__presetLibraryNamModelLoads === 1,
    "A hash-mismatched attachment must not reach the model loader.");

  const packModelHash = savedState.namPackHashes[0];
  modelSelect.value = packModelHash;
  modelSelect.dispatchEvent(new Event("change", { bubbles: true }));
  loadModel.click();
  await waitFor(() => window.__presetLibraryNamModelLoads === 2 &&
    status.textContent.includes("loaded bypassed"),
  "A local model should load only after selection and explicit hash verification.");
  const packModelFile = document.querySelector("#nam-model-file").files[0];
  assert(packModelFile.name === `local-nam-${packModelHash.slice(0, 12)}.nam` &&
    await sha256(await packModelFile.arrayBuffer()) === packModelHash,
  "The browser should load exact verified bytes under a sanitized hash-derived filename.");

  const namHashes = savedState.namHashes;
  let sharedNamRecordId = "";
  let packSharedRecordId = "";
  let assignmentModelRecordId = "";
  let assignmentModelHash = "";
  const includeNam = document.querySelector("#preset-library-include-nam");
  for (let index = 2; index < 10; index += 1) {
    const model = index === 3
      ? { file: packModelFile, sha256: packModelHash }
      : await createModelFile(index === 2 ? 9 : index === 9 ? 25 : 20 + index);
    dispatchLoadedPreset(namPresetFixture(index, model.sha256,
      index === 4 ? "lite" : null));
    await publishLoadedModel(model.file, model.sha256);
    includeNam.checked = true;
    saveButton().click();
    await waitFor(() => select.options.length === index + 2,
      `Saved preset ${index} should appear in the library (status: ${status.textContent}; options: ${select.options.length}).`);
    await waitFor(() => !saveButton().disabled &&
      status.textContent.includes("separate local NAM attachment saved"),
    `Saved preset ${index} should finish storing its attachment before the next operation (status: ${status.textContent}).`);
    if (index === 2) sharedNamRecordId = select.value;
    if (index === 3) packSharedRecordId = select.value;
    if (index === 4) {
      assignmentModelRecordId = select.value;
      assignmentModelHash = model.sha256;
    }
    if (!namHashes.includes(model.sha256)) namHashes.push(model.sha256);
  }
  assert(await countLibraryEntries("nam_assets") === 9,
    "The library should deduplicate a shared model and store nine unique NAM files.");
  const tenthModel = await createModelFile(50);
  dispatchLoadedPreset(namPresetFixture(100, tenthModel.sha256));
  await publishLoadedModel(tenthModel.file, tenthModel.sha256);
  includeNam.checked = true;
  saveButton().click();
  await waitFor(() => status.textContent.includes("9 unique NAM models"),
    "A tenth distinct model should be rejected by the asset-count bound.");
  await waitFor(() => !saveButton().disabled,
    "The rejected tenth-model save should finish before the next preset is saved.");
  includeNam.checked = false;
  assert(select.options.length === 11 && await countLibraryEntries("nam_assets") === 9,
    "Rejecting a tenth unique model must leave preset and asset records unchanged.");

  let v11RecordId = "";
  for (let index = 10; index < 16; index += 1) {
    dispatchLoadedPreset(index === 15
      ? nativeV11MbcProfilePreset(index)
      : index === 14 ? nativeV12PickBurstPreset(index) : fixturePreset(index));
    saveButton().click();
    await waitFor(() => select.options.length === index + 2,
      `Saved preset ${index} should appear in the library.`);
    await waitFor(() => !saveButton().disabled &&
      status.textContent === "Preset saved in this browser only.",
    `Saved preset ${index} should finish before the next operation (status: ${status.textContent}).`);
    if (index === 15) {
      v11RecordId = select.value;
      const savedV11Record = await readLibraryEntry("presets", v11RecordId);
      const savedV11Mbc = savedV11Record?.preset?.stages?.[0];
      assert(v11RecordId && savedV11Record?.preset?.schema_version === 11 &&
        savedV11Mbc?.effect_version === 2 && savedV11Mbc.parameters.length === 38 &&
        savedV11Record.preset.scenes[0].overrides[0].parameters[0].value === 3.5,
      "The local library should save all 38 native-v11 MBC values and sparse scene overrides.");
      select.value = v11RecordId;
      select.dispatchEvent(new Event("change", { bubbles: true }));
      open.click();
      await waitFor(() => document.querySelector("#browser-preset-status").value.startsWith(
        "Loaded Local MBC profile 15",
      ), "Opening a saved native-v11 MBC profile should reach the preset importer.");
      const reopenedV11Profile = JSON.parse(
        await document.querySelector("#browser-preset-file").files[0].text(),
      );
      const reopenedV11Mbc = reopenedV11Profile.stages[0];
      assert(reopenedV11Profile.schema_version === 11 &&
        reopenedV11Mbc.effect_version === 2 && reopenedV11Mbc.parameters.length === 38 &&
        reopenedV11Mbc.parameters.find((parameter) =>
          parameter.id === "mid_ratio")?.value === 4.2 &&
        reopenedV11Profile.scenes[0].overrides[0].parameters[0].value === 3.5,
      "Opening should retain all native-v11 MBC profile values and its scene override.");
    }
    if (index === 14) {
      const v12RecordId = select.value;
      const savedV12Record = await readLibraryEntry("presets", v12RecordId);
      const savedV12PickBurst = savedV12Record?.preset?.stages?.[0];
      assert(v12RecordId && savedV12Record?.preset?.schema_version === 12 &&
        savedV12PickBurst?.effect_id === "pick-burst" &&
        savedV12PickBurst.effect_version === 1 &&
        savedV12PickBurst.parameters.length === 6 &&
        savedV12Record.preset.scenes[0].overrides[0].enabled === true,
      "The local library should save native-v12 Pick Burst stage and scene values.");
      select.value = v12RecordId;
      select.dispatchEvent(new Event("change", { bubbles: true }));
      open.click();
      await waitFor(() => document.querySelector("#browser-preset-status").value.startsWith(
        "Loaded Local Pick Burst profile 14",
      ), "Opening a saved native-v12 Pick Burst preset should reach the preset importer.");
      const reopenedV12Profile = JSON.parse(
        await document.querySelector("#browser-preset-file").files[0].text(),
      );
      const reopenedV12PickBurst = reopenedV12Profile.stages[0];
      assert(reopenedV12Profile.schema_version === 12 &&
        reopenedV12PickBurst.effect_id === "pick-burst" &&
        reopenedV12PickBurst.parameters.find((parameter) =>
          parameter.id === "threshold_db")?.value === -30 &&
        reopenedV12Profile.scenes[0].overrides[0].parameters.find((parameter) =>
          parameter.id === "decay_ms")?.value === 520,
      "Opening should retain native-v12 Pick Burst controls and its scene override.");
    }
  }
  assert(select.options.length === 17,
    "The library should hold at most 16 records plus its placeholder option.");
  dispatchLoadedPreset(fixturePreset(16));
  saveButton().click();
  await waitFor(() => status.textContent.includes("limit is 16"),
    "The seventeenth preset should be rejected without replacing stored records.");
  await waitFor(() => !saveButton().disabled,
    "The rejected seventeenth save should finish before the size-bound check.");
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
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.options.length === 16,
    "Deleting one selected local entry should remove only that record.");
  assert(await readLibraryEntry("nam_assets", savedState.namSha256) !== null &&
    await countLibraryEntries("nam_assets") === 9,
    "Deleting one of two references should retain their shared model bytes.");
  select.value = sharedNamRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  remove.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.options.length === 15,
    "Deleting the second shared reference should remove just that additional preset.");
  assert(await readLibraryEntry("nam_assets", savedState.namSha256) === null &&
    await readLibraryEntry("nam_asset_index", savedState.namSha256) === null &&
    await countLibraryEntries("nam_assets") === 8,
    "Deleting the final reference to one model should prune that model and its index while retaining the other eight.");
  const assignNamCopyName = document.querySelector("#preset-library-assign-nam-name");
  const assignNamOrigin = document.querySelector("#preset-library-assign-nam-origin");
  const assignNamLicense = document.querySelector("#preset-library-assign-nam-license");
  const assignNamAttribution = document.querySelector("#preset-library-assign-nam-attribution");
  const assignNamButton = document.querySelector("#preset-library-assign-nam");
  assert(assignNamCopyName && assignNamOrigin && assignNamLicense &&
    assignNamAttribution && assignNamButton,
  "The browser library should expose explicit NAM stage assignment and provenance controls.");
  select.value = assignmentModelRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  const secondPackHash = savedState.namPackHashes[1];
  const secondPackAsset = await readLibraryEntry("nam_assets", secondPackHash);
  assert(secondPackAsset?.bytes instanceof Blob &&
    secondPackAsset.byteLength === secondPackAsset.bytes.size && assignmentModelHash &&
    assignmentModelRecordId,
  "The local pack model and a separately attached model should remain available in the library.");
  const assignmentModelRecord = await readLibraryEntry("nam_assets", assignmentModelHash);
  assert(assignmentModelRecord?.bytes instanceof ArrayBuffer &&
    assignmentModelRecord.byteLength === assignmentModelRecord.bytes.byteLength,
  "The assignment target should be an intact, separately attached NAM model.");
  const applyCallsBeforeAssignment = window.__presetLibraryApplyCalls;
  modelSelect.value = secondPackHash;
  modelSelect.dispatchEvent(new Event("change", { bubbles: true }));
  assignNamCopyName.value = "Assigned local NAM preset";
  assignNamOrigin.value = "user-supplied local NAM file";
  assignNamLicense.value = "user-confirmed local license";
  assignNamAttribution.value = "user-entered attribution";
  for (const input of [assignNamCopyName, assignNamOrigin,
    assignNamLicense, assignNamAttribution]) {
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }
  await waitFor(() => !assignNamButton.disabled,
    `The selected saved NAM stage, local model, and provenance should enable copy assignment (preset: ${select.value}; model: ${modelSelect.value}; status: ${status.textContent}).`);
  assignNamButton.click();
  await waitFor(() => select.options.length === 16 &&
    status.textContent.includes("new local preset copy"),
  `Assigning a saved local model should create a new preset copy without replacing the original (status: ${status.textContent}; options: ${select.options.length}).`);
  assert(window.__presetLibraryNamModelLoads === 2,
    "Creating a NAM assignment copy must not load or switch the active model.");
  const assignedModelAsset = await readLibraryEntry("nam_assets", secondPackHash);
  const assignmentAssetHash = assignedModelAsset?.bytes instanceof Blob
    ? await sha256(await assignedModelAsset.bytes.arrayBuffer())
    : assignedModelAsset?.bytes instanceof ArrayBuffer
      ? await sha256(assignedModelAsset.bytes) : "";
  const assignmentAssetChecks = {
    retainedUpdatedAt: assignedModelAsset?.updatedAt === secondPackAsset.updatedAt,
    exactStoredHash: assignmentAssetHash === secondPackHash,
    uniqueAssetCount: await countLibraryEntries("nam_assets"),
    applyCallsUnchanged: window.__presetLibraryApplyCalls === applyCallsBeforeAssignment,
  };
  assert(assignmentAssetChecks.retainedUpdatedAt && assignmentAssetChecks.exactStoredHash &&
    assignmentAssetChecks.uniqueAssetCount === 8 && assignmentAssetChecks.applyCallsUnchanged,
  `Assignment should reuse the existing hash-verified model bytes without rewriting or applying audio (${JSON.stringify(assignmentAssetChecks)}).`);
  const assignedRecordId = select.value;
  const assignedRecord = await readLibraryEntry("presets", assignedRecordId);
  const originalAssignedRecord = await readLibraryEntry("presets", assignmentModelRecordId);
  const assignedModelParameter = assignedRecord?.preset?.stages?.find((stage) =>
    stage.effect_id === "nam-amp")?.parameters?.find((parameter) => parameter.id === "model");
  const assignedQuality = assignedRecord?.preset?.stages?.find((stage) =>
    stage.effect_id === "nam-amp")?.parameters;
  const assignedNamStageId = assignedRecord?.preset?.stages?.find((stage) =>
    stage.effect_id === "nam-amp")?.id;
  const originalNamStage = originalAssignedRecord?.preset?.stages?.find((stage) =>
    stage.effect_id === "nam-amp");
  assert(assignedRecordId && assignedRecord.name === "Assigned local NAM preset" &&
    assignedRecord.namAssets?.length === 1 &&
    assignedRecord.namAssets[0].sha256 === secondPackHash &&
    assignedRecord.preset.assets[0].sha256 === secondPackHash &&
    assignedRecord.preset.assets[0].path === `models/${secondPackHash}.nam` &&
    assignedRecord.preset.assets[0].provenance.origin === assignNamOrigin.value &&
    assignedRecord.preset.assets[0].provenance.license === assignNamLicense.value &&
    assignedRecord.preset.assets[0].provenance.attribution === assignNamAttribution.value &&
    assignedModelParameter.value === assignedRecord.preset.assets[0].id &&
    assignedQuality.find((parameter) => parameter.id === "model_quality")?.value === "full" &&
    assignedQuality.find((parameter) => parameter.id === "model_quality_sha256")?.value === secondPackHash &&
    assignedQuality.find((parameter) => parameter.id === "input_compensation_db")?.value === 0 &&
    assignedQuality.find((parameter) => parameter.id === "tone_tilt_gain_db")?.value === 0 &&
    assignedQuality.find((parameter) => parameter.id === "normalization_enabled")?.value === false &&
    assignedQuality.find((parameter) => parameter.id === "normalization_trim_db")?.value === 0 &&
    assignedQuality.find((parameter) => parameter.id === "amp_eq_enabled")?.value === false &&
    assignedQuality.find((parameter) => parameter.id === "amp_eq_bass_db")?.value === 0 &&
    assignedRecord.preset.scenes.every((scene) => scene.overrides.every((override) =>
      override.stage_id !== assignedNamStageId || override.parameters.every((parameter) =>
        !["input_compensation_db", "tone_tilt_gain_db", "normalization_enabled",
          "amp_eq_enabled", "amp_eq_bass_db"].includes(parameter.id)))) &&
    originalAssignedRecord.preset.assets[0].sha256 === assignmentModelHash &&
    originalAssignedRecord.namAssets?.[0]?.sha256 === assignmentModelHash &&
    originalNamStage.parameters.find((parameter) =>
      parameter.id === "model_quality")?.value === "lite" &&
    originalNamStage.parameters.find((parameter) =>
      parameter.id === "input_compensation_db")?.value === 6 &&
    originalAssignedRecord.preset.scenes[0].overrides[0].parameters.some((parameter) =>
      parameter.id === "input_compensation_db" && parameter.value === -6),
  "Assignment should copy the preset, bind the exact second model hash, reset model-specific calibration to safe defaults, and preserve the original.");
  select.value = assignedRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  open.click();
  await waitFor(() => document.querySelector("#browser-preset-status").value.startsWith(
    "Loaded Assigned local NAM preset",
  ), "The assigned copy should open through the existing strict preset importer.");
  const assignedPresetFile = document.querySelector("#browser-preset-file").files[0];
  const reopenedAssignedPreset = JSON.parse(await assignedPresetFile.text());
  assert(reopenedAssignedPreset.assets[0].sha256 === secondPackHash &&
    reopenedAssignedPreset.stages.find((stage) => stage.effect_id === "nam-amp")
      .parameters.find((parameter) => parameter.id === "model_quality_sha256")?.value === secondPackHash,
  "The reopened assigned copy should retain its exact-hash NAM stage and quality binding.");
  restoreNam.click();
  await waitFor(() => window.__presetLibraryNamModelLoads === 3 &&
    status.textContent.includes("loaded bypassed"),
  "Restoring the assigned copy should load only its exact, hash-verified local model and keep it bypassed.");

  packSelect.value = savedState.namPackId;
  packSelect.dispatchEvent(new Event("change", { bubbles: true }));
  const dialog = document.getElementById("pack-delete-dialog");
  const previewPack = async () => {
    deletePack.focus();
    deletePack.click();
    await waitFor(() => dialog?.open || !packSelect.value, "Missing pack review");
    assert(dialog?.open && document.activeElement.id === "pack-delete-cancel",
      "Pack removal must review the selected models with Cancel focused.");
  };
  await previewPack();
  assert(savedState.namPackHashes.every(hash =>
    dialog.querySelector("#pack-kept").textContent.includes(hash.slice(0, 12))) &&
    dialog.textContent.includes("Assigned local NAM preset") && !dialog.querySelector("#pack-removed").childElementCount,
  "The preview should identify both retained models and the referring preset.");
  document.getElementById("pack-delete-cancel").click();
  assert(document.activeElement === deletePack && await countLibraryEntries("nam_packs") === 1,
    "Cancel lost pack focus or removed a pack.");
  await previewPack();
  const originalPack = await readLibraryEntry("nam_packs", savedState.namPackId);
  const replacePack = async pack => {
    const db = await openLibraryDatabase();
    try {
      await new Promise((resolve, reject) => {
        const tx = db.transaction("nam_packs", "readwrite");
        tx.objectStore("nam_packs").put(pack);
        tx.oncomplete = resolve;
        tx.onabort = () => reject(tx.error);
      });
    } finally { db.close(); }
  };
  await replacePack({ ...originalPack, assets: originalPack.assets.slice(0, 1) });
  document.getElementById("pack-delete-confirm").click();
  await waitFor(() => status.textContent.includes("Model references changed"),
    "A stale confirmation should not remove a changed pack.");
  assert(await countLibraryEntries("nam_packs") === 1, "Stale confirmation removed a pack.");
  await replacePack(originalPack);
  await previewPack();
  document.getElementById("pack-delete-confirm").click();
  await waitFor(() => status.textContent.includes("NAM pack removed from this browser"),
    "A selected pack should be removed as one library operation.");
  assert(await countLibraryEntries("nam_packs") === 0 &&
    await readLibraryEntry("nam_assets", savedState.namPackHashes[0]) !== null &&
    await readLibraryEntry("nam_assets", savedState.namPackHashes[1]) !== null,
  "Removing a pack should retain both models while their saved preset copies reference them.");
  select.value = packSharedRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  remove.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.value === "" && select.options.length === 15,
    "Deleting the final preset reference should remove the now-unreferenced packed model.");
  assert(await readLibraryEntry("nam_assets", savedState.namPackHashes[0]) === null &&
    await readLibraryEntry("nam_asset_index", savedState.namPackHashes[0]) === null,
  "A packed model should be pruned after its pack and final preset reference are removed.");
  select.value = assignmentModelRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  remove.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.value === "" && select.options.length === 14,
    "Deleting the model's original preset should leave the assigned copy intact.");
  assert(await readLibraryEntry("nam_assets", assignmentModelHash) === null &&
    await readLibraryEntry("nam_assets", secondPackHash) !== null,
  "Deleting the source preset should prune its old model while keeping the assigned model.");
  select.value = assignedRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  remove.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.value === "" && select.options.length === 13,
    "Deleting the assignment copy should remove its preset and leave the original entries alone.");
  assert(await readLibraryEntry("nam_assets", secondPackHash) === null &&
    await readLibraryEntry("nam_asset_index", secondPackHash) === null,
  "The assigned model bytes should be pruned after the copy and pack are both removed.");

  const existingNamFile = createValidNamFile(210, "private-existing-stage-model.nam");
  const existingNamHash = await sha256(await existingNamFile.arrayBuffer());
  const addStageFile = createValidNamFile(211, "private-add-stage-model.nam");
  const addStageHash = await sha256(await addStageFile.arrayBuffer());
  const addStagePackInput = document.querySelector("#preset-library-nam-pack-files");
  const addStagePackButton = document.querySelector("#preset-library-import-nam-pack");
  chooseFiles(addStagePackInput, [existingNamFile, addStageFile]);
  addStagePackButton.click();
  await waitFor(() => status.textContent.includes("2 unique NAM models saved together"),
    `Both insertion fixture models should enter the local library by exact hash (status: ${status.textContent}).`);
  const addStagePackId = packSelect.value;
  assert(addStagePackId && [existingNamHash, addStageHash].every((hash) =>
    Array.from(modelSelect.options).some((option) => option.value === hash)),
  "The local model selector should expose both newly verified insertion models.");
  const disposable = createValidNamFile(212, "private-pack-only.nam");
  const disposableHash = await sha256(await disposable.arrayBuffer());
  chooseFiles(addStagePackInput, [existingNamFile, disposable]);
  addStagePackButton.click();
  await waitFor(() => packSelect.value && packSelect.value !== addStagePackId,
    "Missing overlapping pack.");
  await previewPack();
  assert(dialog.querySelector("#pack-removed").textContent.includes(disposableHash.slice(0, 12)) &&
    dialog.querySelector("#pack-kept").textContent.includes(existingNamHash.slice(0, 12)),
  "The shared hash should be kept while the unique hash is removed.");
  document.getElementById("pack-delete-confirm").click();
  await waitFor(() => status.textContent.includes("NAM pack removed from this browser"),
    "Mixed pack was not removed.");
  assert(document.activeElement === packSelect &&
    await readLibraryEntry("nam_assets", disposableHash) === null &&
    await readLibraryEntry("nam_asset_index", disposableHash) === null &&
    await readLibraryEntry("nam_assets", existingNamHash) !== null,
  "Pack removal should focus the selector and prune only the unshared model and index.");

  const namStageSource = nativeV11MbcProfilePreset(71);
  namStageSource.name = "NAM stage insertion source";
  dispatchLoadedPreset(namStageSource);
  const libraryName = document.querySelector("#preset-library-name");
  const librarySave = document.querySelector("#preset-library-save");
  libraryName.value = "NAM stage insertion source";
  librarySave.click();
  await waitFor(() => status.textContent === "Preset saved in this browser only.",
    `The asset-free source preset should save before a NAM stage is added (status: ${status.textContent}).`);
  const namStageSourceId = select.value;
  const namStageSourceRecord = await readLibraryEntry("presets", namStageSourceId);
  const namStageSourceSnapshot = JSON.stringify(namStageSourceRecord);
  assert(namStageSourceId && namStageSourceRecord?.preset?.schema_version === 11 &&
    namStageSourceRecord.namAssets?.length === 0,
  "The insertion source should be a saved native-v11 preset without NAM assets.");

  select.value = namStageSourceId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  open.click();
  await waitFor(() => document.querySelector("#browser-preset-status").value.startsWith(
    "Loaded NAM stage insertion source",
  ), "The saved source should open through the strict browser preset importer.");
  const targetStage = document.querySelector("#preset-library-assign-nam-stage");
  await waitFor(() => Array.from(targetStage.options).some((option) =>
    option.value === "__add_new_nam_stage__"),
  "An asset-free preset with room should offer exact-hash NAM stage insertion.");
  const addStageCopyName = document.querySelector("#preset-library-assign-nam-name");
  const addStageOrigin = document.querySelector("#preset-library-assign-nam-origin");
  const addStageLicense = document.querySelector("#preset-library-assign-nam-license");
  const addStageAttribution = document.querySelector("#preset-library-assign-nam-attribution");
  const addStageButton = document.querySelector("#preset-library-assign-nam");
  const applyCallsBeforeNamInsertion = window.__presetLibraryApplyCalls;

  modelSelect.value = existingNamHash;
  modelSelect.dispatchEvent(new Event("change", { bubbles: true }));
  targetStage.value = "__add_new_nam_stage__";
  targetStage.dispatchEvent(new Event("change", { bubbles: true }));
  addStageCopyName.value = "Preset with existing NAM";
  addStageOrigin.value = "user-confirmed existing model origin";
  addStageLicense.value = "user-confirmed existing model license";
  addStageAttribution.value = "user-confirmed existing model attribution";
  for (const input of [addStageCopyName, addStageOrigin,
    addStageLicense, addStageAttribution]) {
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }
  await waitFor(() => !addStageButton.disabled,
    `A verified local model and explicit provenance should enable the first NAM assignment (status: ${status.textContent}).`);
  addStageButton.click();
  await waitFor(() => status.textContent.includes(
    "Created a new local preset copy with a bypassed NAM stage",
  ), `A first NAM stage should be added as a separate preset copy (status: ${status.textContent}).`);
  const existingNamRecordId = select.value;
  const existingNamRecord = await readLibraryEntry("presets", existingNamRecordId);
  const existingNamRecordSnapshot = JSON.stringify(existingNamRecord);
  const existingNamStage = existingNamRecord?.preset?.stages?.find((stage) =>
    stage.effect_id === "nam-amp");
  assert(existingNamRecordId && existingNamRecordId !== namStageSourceId &&
    existingNamRecord?.namAssets?.length === 1 &&
    existingNamRecord.namAssets[0].stageId === existingNamStage?.id &&
    existingNamRecord.namAssets[0].sha256 === existingNamHash,
  "The first saved NAM stage should keep its exact local model reference.");

  select.value = existingNamRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  open.click();
  await waitFor(() => document.querySelector("#browser-preset-status").value.startsWith(
    "Loaded Preset with existing NAM",
  ), "The one-stage NAM copy should reopen before adding another stage.");
  await waitFor(() => Array.from(targetStage.options).some((option) =>
    option.value === "__add_new_nam_stage__"),
  "A one-stage NAM preset should still offer insertion of a second stage.");

  modelSelect.value = addStageHash;
  modelSelect.dispatchEvent(new Event("change", { bubbles: true }));
  targetStage.value = "__add_new_nam_stage__";
  targetStage.dispatchEvent(new Event("change", { bubbles: true }));
  addStageCopyName.value = "Preset with added NAM";
  addStageOrigin.value = "user-confirmed local model origin";
  addStageLicense.value = "user-confirmed local model license";
  addStageAttribution.value = "user-confirmed local model attribution";
  for (const input of [addStageCopyName, addStageOrigin,
    addStageLicense, addStageAttribution]) {
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }
  await waitFor(() => !addStageButton.disabled,
    `A second verified local model and explicit provenance should enable NAM insertion (status: ${status.textContent}).`);
  addStageButton.click();
  await waitFor(() => status.textContent.includes(
    "Created a new local preset copy with a bypassed NAM stage",
  ), `NAM insertion should create a separate local copy (status: ${status.textContent}).`);
  const addedNamRecordId = select.value;
  const addedNamRecord = await readLibraryEntry("presets", addedNamRecordId);
  const addedNamStage = addedNamRecord?.preset?.stages?.at(-1);
  const addedNamModelParameter = addedNamStage?.parameters?.find((parameter) =>
    parameter.id === "model");
  const addedNamQualityParameter = addedNamStage?.parameters?.find((parameter) =>
    parameter.id === "model_quality_sha256");
  assert(addedNamRecordId && addedNamRecordId !== namStageSourceId &&
    addedNamRecord?.name === "Preset with added NAM" &&
    addedNamRecord.namAssets?.length === 2 &&
    addedNamRecord.namAssets.some((reference) =>
      reference.stageId === existingNamStage.id &&
      reference.sha256 === existingNamHash &&
      reference.byteLength === existingNamFile.size) &&
    addedNamRecord.namAssets.some((reference) =>
      reference.stageId === addedNamStage.id &&
      reference.sha256 === addStageHash &&
      reference.byteLength === addStageFile.size) &&
    addedNamStage.effect_version === 2 && addedNamStage.enabled === false &&
    typeof addedNamModelParameter?.value === "string" &&
    addedNamRecord.preset.assets.some((asset) =>
      asset.id === addedNamModelParameter?.value && asset.sha256 === addStageHash) &&
    addedNamQualityParameter?.value === addStageHash &&
    addedNamStage.parameters.find((parameter) =>
      parameter.id === "model_quality")?.value === "full" &&
    JSON.stringify(addedNamRecord.preset.stages.slice(0,
      existingNamRecord.preset.stages.length)) ===
      JSON.stringify(existingNamRecord.preset.stages) &&
    JSON.stringify(addedNamRecord.preset.assets.slice(0,
      existingNamRecord.preset.assets.length)) ===
      JSON.stringify(existingNamRecord.preset.assets) &&
    JSON.stringify(addedNamRecord.preset.scenes) ===
      JSON.stringify(existingNamRecord.preset.scenes) &&
    addedNamRecord.preset.scenes[0].overrides[0].stage_id ===
      existingNamRecord.preset.scenes[0].overrides[0].stage_id &&
    JSON.stringify(await readLibraryEntry("presets", existingNamRecordId)) ===
      existingNamRecordSnapshot &&
    JSON.stringify(await readLibraryEntry("presets", namStageSourceId)) ===
      namStageSourceSnapshot &&
    window.__presetLibraryApplyCalls === applyCallsBeforeNamInsertion,
  "NAM insertion should bind the exact stored hash, start bypassed with native defaults, preserve source scenes, and leave audio unchanged.");

  packSelect.value = addStagePackId;
  packSelect.dispatchEvent(new Event("change", { bubbles: true }));
  await previewPack();
  document.getElementById("pack-delete-confirm").click();
  await waitFor(() => status.textContent.includes("NAM pack removed from this browser"),
    "Deleting the source pack should keep model bytes while the preset copy references them.");
  assert(await readLibraryEntry("nam_assets", existingNamHash) !== null &&
    await readLibraryEntry("nam_assets", addStageHash) !== null,
  "Both saved preset references should retain exact-hash model bytes after their source pack is removed.");
  select.value = addedNamRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  open.click();
  await waitFor(() => document.querySelector("#browser-preset-status").value.startsWith(
    "Loaded Preset with added NAM",
  ), "The new NAM stage should reopen through the strict browser preset importer.");
  const reopenedAddedNam = JSON.parse(
    await document.querySelector("#browser-preset-file").files[0].text(),
  );
  const reopenedAddedNamStage = reopenedAddedNam.stages.at(-1);
  assert(reopenedAddedNam.assets.some((asset) => asset.sha256 === addStageHash) &&
    reopenedAddedNamStage.enabled === false &&
    reopenedAddedNamStage.parameters.find((parameter) =>
      parameter.id === "model_quality_sha256")?.value === addStageHash &&
    reopenedAddedNam.scenes[0].overrides[0].stage_id ===
      existingNamRecord.preset.scenes[0].overrides[0].stage_id &&
    reopenedAddedNam.assets.some((asset) => asset.sha256 === existingNamHash),
  "Reopening should retain both exact model hashes, bypassed stage, and existing scene binding.");
  assert(document.querySelector("#browser-preset-status").value.startsWith(
    "Loaded Preset with added NAM;") &&
    window.__presetLibraryApplyCalls === applyCallsBeforeNamInsertion,
  "Reopening the added-stage copy should stage the exact-hash graph for review without applying audio.");

  select.value = addedNamRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  remove.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.value === "" &&
    !Array.from(select.options).some((option) => option.value === addedNamRecordId),
  "Deleting the inserted-stage copy should remove only that copy.");
  assert(await readLibraryEntry("nam_assets", addStageHash) === null &&
    await readLibraryEntry("nam_assets", existingNamHash) !== null &&
    JSON.stringify(await readLibraryEntry("presets", existingNamRecordId)) ===
      existingNamRecordSnapshot,
  "Removing the added-stage copy should prune only its model bytes and leave the prior NAM copy unchanged.");
  select.value = existingNamRecordId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  remove.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.value === "" &&
    !Array.from(select.options).some((option) => option.value === existingNamRecordId),
  "The one-stage NAM copy should remove after the two-stage copy is deleted.");
  assert(await readLibraryEntry("nam_assets", existingNamHash) === null &&
    await readLibraryEntry("nam_asset_index", existingNamHash) === null,
  "Deleting the final NAM reference should prune its exact-hash model bytes.");
  select.value = namStageSourceId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  remove.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => select.value === "" &&
    !Array.from(select.options).some((option) => option.value === namStageSourceId),
  "The temporary source preset should clean up after its copy test.");
  assert(await readLibraryEntry("nam_assets", existingNamHash) === null &&
    await readLibraryEntry("nam_asset_index", existingNamHash) === null,
  "Removing the last source reference should prune its exact-hash model bytes.");

  assert(status.textContent.includes("removed from this browser") &&
    window.__presetLibraryNetworkCalls === 0 &&
    window.__presetLibraryDeviceRequests === 0 &&
    window.__presetLibraryAudioContexts === 0 &&
    window.__presetLibraryNamModelLoads === 3,
    "Local library actions must avoid network/device/audio startup and only restore NAM after explicit user action.");
  sessionStorage.removeItem(TEST_STATE_KEY);
  result.dataset.status = "passed";
  result.textContent = JSON.stringify({
    status: "passed",
    persistence: "IndexedDB survives reload",
    maximumRecords: 16,
    maximumNamAssets: 9,
    remainingRecords: select.options.length - 1,
    openAppliesAudio: false,
    midiProgramRecallUsesApplyRoute: window.__presetLibraryApplyCalls === 2,
    saveMs: Number(savedState.saveMs.toFixed(3)),
    openMs: Number(openMs.toFixed(3)),
    restoreMs: Number(restoreMs.toFixed(3)),
    packImportMs: Number(savedState.packImportMs.toFixed(3)),
    packSelectedBytes: savedState.packSelectedBytes,
    packStoredBytes: savedState.packStoredBytes,
    namModelLoads: window.__presetLibraryNamModelLoads,
    namAssetBytes: savedState.namByteLength,
    namUniqueAssets: await countLibraryEntries("nam_assets"),
    maximumRecordBytes: maxBytes,
    applyCalls: window.__presetLibraryApplyCalls,
    networkCalls: window.__presetLibraryNetworkCalls,
    deviceRequests: window.__presetLibraryDeviceRequests,
    audioContexts: window.__presetLibraryAudioContexts,
  });
}

async function verifyEditedPresetCopyLifecycle(savedState, select, open, remove, status) {
  const sourceRecord = await readLibraryEntry("presets", savedState.recordId);
  assert(sourceRecord?.preset, "The source local preset should exist before edited-copy testing.");
  if (!savedState.editedCopyId) {
    const sourceSnapshot = JSON.stringify(sourceRecord);
    const namAssetCount = await countLibraryEntries("nam_assets");
    select.value = savedState.recordId;
    select.dispatchEvent(new Event("change", { bubbles: true }));
    open.click();
    await waitFor(() => document.querySelector("#browser-preset-status").value.startsWith(
      "Loaded Local guitar preset 1",
    ), "The library should reopen the source preset before copying edits.");
    const opened = JSON.parse(await document.querySelector("#browser-preset-file").files[0].text());
    const edited = structuredClone(opened);
    const mbc = edited.stages.find((stage) => stage.effect_id === "multiband-compressor");
    const scene = edited.scenes.find((candidate) => candidate.id === `scene-nam-1`);
    const sceneMbc = scene?.overrides.find((override) => override.stage_id === mbc?.id);
    mbc.parameters.find((parameter) => parameter.id === "mix").value = 0.65;
    sceneMbc.parameters.find((parameter) => parameter.id === "mix").value = 0.7;
    window.__presetLibraryCaptureProvider = ({ presetId }) => {
      assert(presetId === opened.id, "Capture should target the preset that is currently open.");
      return { preset: edited, captured: true };
    };
    document.querySelector("#preset-library-name").value = "Edited browser copy";
    document.querySelector("#preset-library-include-nam").checked = false;
    const beforeCount = select.options.length;
    saveButton().click();
    await waitFor(() => select.options.length === beforeCount + 1,
      `The edited preset should be saved as a new local copy (status: ${status.textContent}).`);
    const copyId = select.value;
    const copy = await readLibraryEntry("presets", copyId);
    const copiedMbc = copy?.preset?.stages.find((stage) =>
      stage.effect_id === "multiband-compressor");
    const copiedScene = copy?.preset?.scenes.find((candidate) =>
      candidate.id === `scene-nam-1`);
    const copiedSceneMbc = copiedScene?.overrides.find((override) =>
      override.stage_id === copiedMbc?.id);
    assert(copyId && copyId !== savedState.recordId && copy?.name === "Edited browser copy" &&
      copy.preset.id === copyId && copy.preset.name === sourceRecord.preset.name &&
      copiedMbc?.parameters.find((parameter) => parameter.id === "mix")?.value === 0.65 &&
      copiedSceneMbc?.parameters.find((parameter) => parameter.id === "mix")?.value === 0.7,
    "Saving after open should persist the edited base value and active-scene override in a distinct copy.");
    assert(JSON.stringify(copy.preset.assets) === JSON.stringify(sourceRecord.preset.assets) &&
      copy.preset.assets[0].sha256 === savedState.namSha256 &&
      JSON.stringify(copy.preset.assets[0].provenance) ===
        JSON.stringify(sourceRecord.preset.assets[0].provenance) &&
      copy.namAssets.length === 0 && await countLibraryEntries("nam_assets") === namAssetCount &&
      JSON.stringify(await readLibraryEntry("presets", savedState.recordId)) === sourceSnapshot,
    "A new edited copy should preserve exact-hash/provenance data, keep NAM bytes opt-in, and not mutate its source.");

    window.__presetLibraryCaptureProvider = () => ({
      error: "Preset edit snapshot failed validation; no copy was saved.",
    });
    document.querySelector("#preset-library-name").value = "Rejected edit copy";
    saveButton().click();
    await waitFor(() => status.textContent.includes("snapshot failed validation"),
      "An invalid edited preset snapshot should be rejected before storage.");
    assert(select.options.length === beforeCount + 1 &&
      JSON.stringify(await readLibraryEntry("presets", savedState.recordId)) === sourceSnapshot,
    "Rejecting an invalid edited state must not create a partial copy or mutate its source.");
    savedState.editedCopyId = copyId;
    savedState.editedCopySourceSnapshot = sourceSnapshot;
    sessionStorage.setItem(TEST_STATE_KEY, JSON.stringify(savedState));
    location.reload();
    return true;
  }

  const copy = await readLibraryEntry("presets", savedState.editedCopyId);
  assert(copy?.id === savedState.editedCopyId &&
    JSON.stringify(sourceRecord) === savedState.editedCopySourceSnapshot,
  "The saved copy and unchanged source should both survive a page reload.");
  select.value = savedState.editedCopyId;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  const importsBeforeCopyOpen = window.__presetLibraryImportedPresetIds.length;
  open.click();
  await waitFor(() => window.__presetLibraryImportedPresetIds.length > importsBeforeCopyOpen &&
    window.__presetLibraryImportedPresetIds.at(-1) === savedState.editedCopyId,
  "The edited copy should reopen after reload through the validated preset importer.");
  const reopened = JSON.parse(await document.querySelector("#browser-preset-file").files[0].text());
  const reopenedMbc = reopened.stages.find((stage) =>
    stage.effect_id === "multiband-compressor");
  const reopenedScene = reopened.scenes.find((candidate) => candidate.id === "scene-nam-1");
  const reopenedSceneMbc = reopenedScene?.overrides.find((override) =>
    override.stage_id === reopenedMbc?.id);
  assert(reopenedMbc?.parameters.find((parameter) => parameter.id === "mix")?.value === 0.65 &&
    reopenedSceneMbc?.parameters.find((parameter) => parameter.id === "mix")?.value === 0.7 &&
    reopened.assets[0].sha256 === savedState.namSha256 &&
    JSON.stringify(reopened.assets[0].provenance) ===
      JSON.stringify(sourceRecord.preset.assets[0].provenance),
  "Reopening after reload should retain the base edit, active-scene override, and exact-hash provenance.");
  remove.click();
  document.getElementById("preset-delete-confirm").click();
  await waitFor(() => !Array.from(select.options).some((option) =>
    option.value === savedState.editedCopyId),
  "The isolated edited-copy test record should clean up after verifying reload.");
  assert(JSON.stringify(await readLibraryEntry("presets", savedState.recordId)) ===
    savedState.editedCopySourceSnapshot,
  "Removing the test copy should leave the original source record unchanged.");
  delete savedState.editedCopyId;
  delete savedState.editedCopySourceSnapshot;
  sessionStorage.setItem(TEST_STATE_KEY, JSON.stringify(savedState));
  return false;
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

if (sessionStorage.getItem(TEST_STATE_KEY) === null) await seedLegacyDatabase();
result.textContent = "phase: test module loaded";
const { presetLibraryReady } = await import("./preset_library.js");
void run();
