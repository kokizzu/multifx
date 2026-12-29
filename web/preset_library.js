import { PRESET_STAGE_LIMIT } from "./preset_process_order.mjs";
import {
  insertBrowserPresetNamStage,
  validateBrowserPresetControllerAssignments,
} from "./preset_edit_snapshot.mjs";

const DATABASE_NAME = "multifx-browser-preset-library";
const DATABASE_VERSION = 4;
const STORE_NAME = "presets";
const INDEX_STORE_NAME = "preset_index";
const NAM_ASSET_STORE_NAME = "nam_assets";
const NAM_ASSET_INDEX_STORE_NAME = "nam_asset_index";
const NAM_PACK_STORE_NAME = "nam_packs";
const MAX_PRESETS = 16;
const MAX_PRESET_BYTES = 1024 * 1024;
const MAX_NAM_ASSETS = 9;
const MAX_NAM_ASSET_BYTES = 16 * 1024 * 1024;
const MAX_NAM_ASSET_TOTAL_BYTES = 64 * 1024 * 1024;
const MAX_NAM_PACKS = 32;
const MAX_NAM_PACK_FILES = 9;
const MAX_NAM_PACK_INSPECT_MS = 30000;
const PRESET_LOADED_EVENT = "multifx-browser-preset-loaded";
const PRESET_CAPTURE_REQUEST_EVENT = "multifx-browser-preset-capture-request";
const NAM_MODEL_LOADED_EVENT = "multifx-browser-nam-model-loaded";
const NAM_MODEL_LOAD_FAILED_EVENT = "multifx-browser-nam-model-load-failed";
const ADD_NAM_STAGE_VALUE = "__add_new_nam_stage__";

function objectRecord(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function utf8Bytes(value) {
  return new TextEncoder().encode(value).byteLength;
}

function validLocalName(value) {
  return typeof value === "string" && value.trim().length > 0 &&
    value.length <= 80 && !/[\u0000-\u001f\u007f]/u.test(value);
}

function validNamAssetReference(value) {
  return objectRecord(value) && /^[0-9a-f]{64}$/u.test(value.sha256) &&
    Number.isSafeInteger(value.byteLength) && value.byteLength > 0 &&
    value.byteLength <= MAX_NAM_ASSET_BYTES;
}

function validNamPackRecord(value) {
  if (!hasExactKeys(value, ["id", "importedAt", "assets"]) ||
      typeof value.id !== "string" ||
      !/^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/u.test(value.id) ||
      !Number.isSafeInteger(value.importedAt) ||
      !Array.isArray(value.assets) || value.assets.length < 1 ||
      value.assets.length > MAX_NAM_PACK_FILES ||
      !value.assets.every((asset) =>
        hasExactKeys(asset, ["sha256", "byteLength"]) &&
        validNamAssetReference(asset))) {
    return false;
  }
  return new Set(value.assets.map((asset) => asset.sha256)).size ===
    value.assets.length;
}

function hasExactKeys(value, keys) {
  return objectRecord(value) && Object.keys(value).length === keys.length &&
    keys.every((key) => Object.prototype.hasOwnProperty.call(value, key));
}

function validPresetAsset(asset, kind) {
  return hasExactKeys(asset, ["id", "kind", "path", "sha256", "provenance"]) &&
    typeof asset.id === "string" &&
    /^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$/u.test(asset.id) &&
    asset.kind === kind &&
    typeof asset.path === "string" && asset.path.length > 0 &&
    asset.path.length <= 240 && /^[A-Za-z0-9._/-]+$/u.test(asset.path) &&
    !asset.path.startsWith("/") && !asset.path.includes("//") &&
    !asset.path.split("/").some((part) =>
      !part || part === "." || part === ".." ||
      /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?$/iu.test(part)) &&
    typeof asset.sha256 === "string" && /^[0-9a-f]{64}$/u.test(asset.sha256) &&
    hasExactKeys(asset.provenance, ["origin", "license", "attribution"]) &&
    ["origin", "license", "attribution"].every((key) =>
      typeof asset.provenance[key] === "string" &&
      asset.provenance[key].trim().length > 0 &&
      asset.provenance[key].length <= 512);
}

function presetNamBindings(preset) {
  if (!Array.isArray(preset?.assets)) return false;
  const namStages = Array.isArray(preset.stages)
    ? preset.stages.filter((stage) => stage?.effect_id === "nam-amp")
    : [];
  const ir = preset.assets.filter(a => a?.kind === "impulse_response");
  if (ir.length && (ir.length !== 1 || ir[0].id !== "asset.convolution" ||
      !preset.stages?.some(stage => stage.effect_id === "convolution-reverb") ||
      !validPresetAsset(ir[0], "impulse_response"))) return false;
  const models = preset.assets.filter(a => a?.kind !== "impulse_response");
  if (namStages.length > 2 || models.length > 2) {
    return false;
  }
  if (namStages.length === 0) return models.length === 0 ? [] : false;
  if (models.length === 0) return false;

  const assetsById = new Map();
  for (const asset of models) {
    if (ir.length && asset?.id === ir[0].id) return false;
    if (!validPresetAsset(asset, "nam_model") || assetsById.has(asset.id)) return false;
    assetsById.set(asset.id, asset);
  }
  const bindings = [];
  const referencedAssetIds = new Set();
  for (let slotIndex = 0; slotIndex < namStages.length; slotIndex += 1) {
    const stage = namStages[slotIndex];
    if ((stage.effect_version !== 1 && stage.effect_version !== 2) ||
        (stage.effect_version === 2 && preset.schema_version < 10) ||
        typeof stage.id !== "string" || stage.id.length < 1 ||
        stage.id.length > 64 || !Array.isArray(stage.parameters)) {
      return false;
    }
    const modelReferences = stage.parameters.filter((parameter) =>
      parameter?.id === "model");
    if (modelReferences.length !== 1 ||
        modelReferences[0].type !== "asset" ||
        typeof modelReferences[0].value !== "string") {
      return false;
    }
    const asset = assetsById.get(modelReferences[0].value);
    if (!asset) return false;
    referencedAssetIds.add(asset.id);
    const qualityParameters = stage.parameters.filter((parameter) =>
      parameter?.id === "model_quality" ||
      parameter?.id === "model_quality_sha256");
    if (stage.effect_version === 1 && qualityParameters.length !== 0) {
      return false;
    }
    if (stage.effect_version === 2) {
      const quality = qualityParameters.find((parameter) =>
        parameter.id === "model_quality");
      const identity = qualityParameters.find((parameter) =>
        parameter.id === "model_quality_sha256");
      if (qualityParameters.length !== 2 || quality?.type !== "choice" ||
          !["full", "lite"].includes(quality.value) ||
          identity?.type !== "string" || identity.value !== asset.sha256) {
        return false;
      }
    }
    bindings.push({
      stageId: stage.id,
      slotIndex,
      assetId: asset.id,
      sha256: asset.sha256,
    });
  }
  return referencedAssetIds.size === assetsById.size ? bindings : false;
}

function presetNamBinding(preset) {
  const bindings = presetNamBindings(preset);
  if (bindings === false) return false;
  if (bindings.length === 0) return null;
  return bindings.length === 1 ? bindings[0] : false;
}

function storedNamAssets(record) {
  if (!objectRecord(record)) return false;
  const hasPlural = Object.prototype.hasOwnProperty.call(record, "namAssets");
  const hasLegacy = Object.prototype.hasOwnProperty.call(record, "namAsset");
  if (hasPlural && hasLegacy) return false;
  if (hasPlural) {
    if (!Array.isArray(record.namAssets) || record.namAssets.length > 2) return false;
    const seenStages = new Set();
    const references = [];
    for (const reference of record.namAssets) {
      if (!hasExactKeys(reference, ["stageId", "sha256", "byteLength"]) ||
          typeof reference.stageId !== "string" || reference.stageId.length < 1 ||
          reference.stageId.length > 64 || !validNamAssetReference(reference) ||
          seenStages.has(reference.stageId)) {
        return false;
      }
      seenStages.add(reference.stageId);
      references.push({
        stageId: reference.stageId,
        sha256: reference.sha256,
        byteLength: reference.byteLength,
      });
    }
    return references;
  }
  if (!hasLegacy || record.namAsset === null) return [];
  if (!validNamAssetReference(record.namAsset)) return false;
  const bindings = presetNamBindings(record.preset);
  if (bindings === false || bindings.length !== 1) return false;
  return [{
    stageId: bindings[0].stageId,
    sha256: record.namAsset.sha256,
    byteLength: record.namAsset.byteLength,
  }];
}

function mappedNamAssets(record) {
  const references = storedNamAssets(record);
  const bindings = presetNamBindings(record?.preset);
  if (references === false || bindings === false) return false;
  if (references.length === 0) return [];
  if (references.length !== bindings.length) return false;
  const result = [];
  for (let slotIndex = 0; slotIndex < bindings.length; slotIndex += 1) {
    const reference = references[slotIndex];
    const binding = bindings[slotIndex];
    if (reference.stageId !== binding.stageId ||
        reference.sha256 !== binding.sha256) return false;
    result.push({ ...reference, slotIndex });
  }
  return result;
}

function normalizeStoredNamRecord(record) {
  const normalized = { ...record };
  const references = storedNamAssets(record);
  if (references === false) return null;
  normalized.namAssets = references;
  delete normalized.namAsset;
  return normalized;
}

function indexNamAssets(record) {
  const normalized = normalizeStoredNamRecord(record);
  if (!normalized || mappedNamAssets(normalized) === false) return null;
  return normalized.namAssets;
}

function namAttachmentsReady(preset, loadedNamAssets) {
  const bindings = presetNamBindings(preset);
  return Array.isArray(bindings) && bindings.length > 0 &&
    bindings.every((binding) => {
      const asset = loadedNamAssets?.[binding.slotIndex];
      return asset && asset.sha256 === binding.sha256 &&
        Number.isSafeInteger(asset.byteLength) &&
        asset.byteLength === asset.file?.size;
    });
}

const NAM_MODEL_ASSIGNMENT_DEFAULTS = Object.freeze({
  input_compensation_db: 0,
  tone_tilt_gain_db: 0,
  normalization_enabled: false,
  normalization_trim_db: 0,
  amp_eq_enabled: false,
  amp_eq_bass_db: 0,
  amp_eq_mid_db: 0,
  amp_eq_treble_db: 0,
  amp_eq_low_cut_enabled: false,
  amp_eq_low_cut_hz: 80,
  amp_eq_high_cut_enabled: false,
  amp_eq_high_cut_hz: 8000,
  amp_eq_low_mid_hz: 250,
  amp_eq_low_mid_db: 0,
  amp_eq_low_mid_q: 1,
  amp_eq_presence_hz: 3000,
  amp_eq_presence_db: 0,
  amp_eq_presence_q: 1,
  amp_eq_depth_db: 0,
  amp_eq_depth_hz: 100,
});

function validNamProvenance(value) {
  return typeof value === "string" && value.trim().length > 0 &&
    value.length <= 512 && !Array.from(value).some((character) => {
      const codePoint = character.codePointAt(0);
      return codePoint < 32 || codePoint === 127;
    });
}

function assignedNamPresetCopy(preset, reference, provenance, id, name, targetStageId) {
  if (!validNamAssetReference(reference) || !objectRecord(provenance) ||
      ["origin", "license", "attribution"].some((key) =>
        !validNamProvenance(provenance[key])) || !validLocalName(name)) {
    throw new Error("NAM assignment needs a valid model, preset name, origin, license, and attribution.");
  }
  const copy = JSON.parse(JSON.stringify(preset));
  const bindings = presetNamBindings(copy);
  const binding = Array.isArray(bindings)
    ? bindings.find((candidate) => candidate.stageId === targetStageId)
    : null;
  if (!binding) {
    throw new Error("Choose one of the saved preset's supported NAM stages.");
  }
  const modelStage = copy.stages.find((stage) => stage?.id === binding.stageId);
  const asset = copy.assets.find((item) => item?.id === binding.assetId);
  if (!modelStage || !Array.isArray(modelStage.parameters) || !asset ||
      !Array.isArray(copy.scenes)) {
    throw new Error("The saved NAM preset is incomplete; no copy was created.");
  }

  const assetIsShared = bindings.some((candidate) =>
    candidate.stageId !== binding.stageId && candidate.assetId === binding.assetId);
  const assignedAssetId = assetIsShared ? `assigned-nam-${id}` : binding.assetId;
  const assignedAsset = {
    ...asset,
    id: assignedAssetId,
    path: `models/${reference.sha256}.nam`,
    sha256: reference.sha256,
    provenance: {
      origin: provenance.origin.trim(),
      license: provenance.license.trim(),
      attribution: provenance.attribution.trim(),
    },
  };
  if (assetIsShared) copy.assets.push(assignedAsset);
  else {
    const assetIndex = copy.assets.findIndex((item) => item?.id === binding.assetId);
    copy.assets[assetIndex] = assignedAsset;
  }
  const resetKeys = new Set(Object.keys(NAM_MODEL_ASSIGNMENT_DEFAULTS));
  resetKeys.add("model_quality");
  resetKeys.add("model_quality_sha256");
  let modelParameterFound = false;
  modelStage.parameters = modelStage.parameters.map((parameter) => {
    if (parameter?.id === "model") {
      if (parameter.type !== "asset" || parameter.value !== binding.assetId ||
          modelParameterFound) {
        throw new Error("The saved NAM stage has an invalid asset parameter; no copy was created.");
      }
      modelParameterFound = true;
      return { ...parameter, value: assignedAssetId };
    }
    if (parameter?.id === "model_quality" && modelStage.effect_version === 2) {
      return { ...parameter, value: "full" };
    }
    if (parameter?.id === "model_quality_sha256" && modelStage.effect_version === 2) {
      return { ...parameter, value: reference.sha256 };
    }
    if (Object.prototype.hasOwnProperty.call(NAM_MODEL_ASSIGNMENT_DEFAULTS, parameter?.id)) {
      return { ...parameter, value: NAM_MODEL_ASSIGNMENT_DEFAULTS[parameter.id] };
    }
    return parameter;
  });
  if (!modelParameterFound) {
    throw new Error("The saved NAM stage has no model reference; no copy was created.");
  }
  for (const scene of copy.scenes) {
    if (!Array.isArray(scene?.overrides)) {
      throw new Error("The saved NAM preset has an invalid scene; no copy was created.");
    }
    scene.overrides = scene.overrides.map((override) => {
      if (override?.stage_id !== modelStage.id) return override;
      if (!Array.isArray(override.parameters)) {
        throw new Error("The saved NAM scene has invalid parameters; no copy was created.");
      }
      const parameters = override.parameters.filter((parameter) =>
        !resetKeys.has(parameter?.id));
      return { ...override, parameters };
    }).filter((override) => override?.enabled !== undefined ||
      (Array.isArray(override?.parameters) && override.parameters.length > 0));
  }
  copy.id = id;
  copy.name = name;
  const assignedBindings = presetNamBindings(copy);
  if (!Array.isArray(assignedBindings) ||
      assignedBindings.find((candidate) => candidate.stageId === targetStageId)?.sha256 !== reference.sha256) {
    throw new Error("The new NAM preset copy failed exact-hash validation.");
  }
  return copy;
}

function namStagePresetCopy(preset, reference, provenance, id, name) {
  if (!validNamAssetReference(reference) || !objectRecord(provenance) ||
      ["origin", "license", "attribution"].some((key) =>
        !validNamProvenance(provenance[key])) || !validLocalName(name)) {
    throw new Error("NAM stage insertion needs a valid model, preset name, origin, license, and attribution.");
  }
  const assetId = `added-nam-${id}`;
  const stageId = `stage-nam-${id}`;
  const asset = {
    id: assetId,
    kind: "nam_model",
    path: `models/${reference.sha256}.nam`,
    sha256: reference.sha256,
    provenance: {
      origin: provenance.origin.trim(),
      license: provenance.license.trim(),
      attribution: provenance.attribution.trim(),
    },
  };
  const copy = insertBrowserPresetNamStage(preset, { stageId, asset });
  copy.id = id;
  copy.name = name;
  const bindings = presetNamBindings(copy);
  const addedBinding = Array.isArray(bindings)
    ? bindings.find((binding) => binding.stageId === stageId)
    : null;
  if (!addedBinding || addedBinding.sha256 !== reference.sha256) {
    throw new Error("The new NAM stage failed exact-hash validation.");
  }
  return { preset: copy, stageId };
}

async function digestSha256(bytes) {
  if (!globalThis.crypto?.subtle) {
    throw new Error("Exact SHA-256 is required to store a NAM model in this browser.");
  }
  const digest = await globalThis.crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest),
    (value) => value.toString(16).padStart(2, "0")).join("");
}

function supportedLoadedPreset(value) {
  if (!objectRecord(value) || value.format !== "multifx.preset" ||
      ![2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13].includes(value.schema_version) ||
      typeof value.id !== "string" ||
      typeof value.name !== "string" || !Array.isArray(value.assets) ||
      presetNamBindings(value) === false || !Array.isArray(value.controllers)) {
    return false;
  }
  try {
    validateBrowserPresetControllerAssignments(value);
  } catch {
    return false;
  }
  const multibandStages = Array.isArray(value.stages)
    ? value.stages.filter((stage) => stage?.effect_id === "multiband-compressor")
    : [];
  if (multibandStages.length > 1 ||
      multibandStages.some((stage) =>
        stage.effect_version !== (value.schema_version >= 11 ? 2 : 1))) {
    return false;
  }
  try {
    return utf8Bytes(JSON.stringify(value)) <= MAX_PRESET_BYTES;
  } catch {
    return false;
  }
}

function randomId() {
  if (typeof globalThis.crypto?.randomUUID === "function") {
    return globalThis.crypto.randomUUID();
  }
  if (typeof globalThis.crypto?.getRandomValues !== "function") {
    throw new Error("Secure local preset IDs are unavailable in this browser.");
  }
  const bytes = globalThis.crypto.getRandomValues(new Uint8Array(16));
  return [...bytes].map((value) => value.toString(16).padStart(2, "0")).join("");
}

function openDatabase() {
  if (!globalThis.indexedDB) {
    return Promise.reject(new Error("This browser does not provide local IndexedDB storage."));
  }
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE_NAME, DATABASE_VERSION);
    request.onupgradeneeded = (event) => {
      const database = request.result;
      if (!database.objectStoreNames.contains(STORE_NAME)) {
        database.createObjectStore(STORE_NAME, { keyPath: "id" });
      }
      if (!database.objectStoreNames.contains(INDEX_STORE_NAME)) {
        database.createObjectStore(INDEX_STORE_NAME, { keyPath: "id" });
      }
      if (!database.objectStoreNames.contains(NAM_ASSET_STORE_NAME)) {
        database.createObjectStore(NAM_ASSET_STORE_NAME, { keyPath: "sha256" });
      }
      if (!database.objectStoreNames.contains(NAM_ASSET_INDEX_STORE_NAME)) {
        database.createObjectStore(NAM_ASSET_INDEX_STORE_NAME, { keyPath: "sha256" });
      }
      if (!database.objectStoreNames.contains(NAM_PACK_STORE_NAME)) {
        database.createObjectStore(NAM_PACK_STORE_NAME, { keyPath: "id" });
      }
      if (event.oldVersion < 4) {
        const presetStore = request.transaction.objectStore(STORE_NAME);
        const indexStore = request.transaction.objectStore(INDEX_STORE_NAME);
        const cursorRequest = presetStore.openCursor();
        cursorRequest.onsuccess = () => {
          const cursor = cursorRequest.result;
          if (!cursor) return;
          const record = cursor.value;
          const normalized = normalizeStoredNamRecord(record);
          if (normalized) {
            cursor.update(normalized);
            indexStore.put({
              id: record.id,
              name: record.name,
              updatedAt: record.updatedAt,
              namAssets: normalized.namAssets,
            });
          } else if (objectRecord(record) && typeof record.id === "string") {
            indexStore.put({
              id: record.id,
              name: record.name,
              updatedAt: record.updatedAt,
              namAssets: null,
            });
          }
          cursor.continue();
        };
      }
    };
    request.onerror = () => reject(request.error ?? new Error("Could not open local preset storage."));
    request.onblocked = () => reject(new Error("Local preset storage is blocked by another page."));
    request.onsuccess = () => resolve(request.result);
  });
}

function listRecords(database) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(INDEX_STORE_NAME, "readonly");
    const request = transaction.objectStore(INDEX_STORE_NAME).getAll();
    let records = [];
    request.onsuccess = () => {
      records = request.result.filter((record) =>
        objectRecord(record) && typeof record.id === "string" &&
        typeof record.name === "string" && record.name.length > 0 &&
        Number.isSafeInteger(record.updatedAt)).map((record) => ({
          id: record.id,
          name: record.name,
          updatedAt: record.updatedAt,
          namAssets: Array.isArray(record.namAssets)
            ? record.namAssets.map((reference) => ({ ...reference }))
            : validNamAssetReference(record.namAsset)
              ? [{ stageId: "", sha256: record.namAsset.sha256,
                byteLength: record.namAsset.byteLength }]
              : record.namAssets === null ? null : [],
        }));
    };
    request.onerror = () => reject(request.error ?? new Error("Could not read the local preset list."));
    transaction.oncomplete = () => resolve(records);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not read the local preset list."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Local preset reading was cancelled."));
  });
}

function addRecord(database, record, namAssetPayloads = [], reuseNamAssetReferences = []) {
  return new Promise((resolve, reject) => {
    const payloads = namAssetPayloads === null ? []
      : Array.isArray(namAssetPayloads) ? namAssetPayloads : [namAssetPayloads];
    const reused = reuseNamAssetReferences === null ? []
      : Array.isArray(reuseNamAssetReferences)
        ? reuseNamAssetReferences : [reuseNamAssetReferences];
    const references = mappedNamAssets(record);
    if (references === false || Object.hasOwn(record, "namAsset")) {
      reject(new Error("The local preset has an unsupported NAM asset reference."));
      return;
    }
    const expectedByHash = new Map();
    for (const reference of references) {
      const prior = expectedByHash.get(reference.sha256);
      if (prior && prior.byteLength !== reference.byteLength) {
        reject(new Error("The local NAM attachment metadata is inconsistent."));
        return;
      }
      expectedByHash.set(reference.sha256, reference);
    }
    const payloadByHash = new Map();
    for (const payload of payloads) {
      if (!validNamAssetReference(payload) || !(payload.bytes instanceof ArrayBuffer) ||
          payload.bytes.byteLength !== payload.byteLength ||
          expectedByHash.get(payload.sha256)?.byteLength !== payload.byteLength) {
        reject(new Error("The local NAM attachment metadata is invalid."));
        return;
      }
      payloadByHash.set(payload.sha256, payload);
    }
    const reusedByHash = new Map();
    for (const reference of reused) {
      if (!validNamAssetReference(reference) ||
          expectedByHash.get(reference.sha256)?.byteLength !== reference.byteLength) {
        reject(new Error("The local NAM attachment metadata is invalid."));
        return;
      }
      reusedByHash.set(reference.sha256, reference);
    }
    if (payloadByHash.size + reusedByHash.size !== expectedByHash.size ||
        [...payloadByHash.keys()].some((hash) => reusedByHash.has(hash)) ||
        [...expectedByHash.keys()].some((hash) =>
          !payloadByHash.has(hash) && !reusedByHash.has(hash))) {
      reject(new Error("Every NAM stage must have one exact-hash saved attachment."));
      return;
    }
    const hasNamAssets = expectedByHash.size > 0;
    const savedRecord = { ...record, namAssets: references.map((reference) => ({
      stageId: reference.stageId,
      sha256: reference.sha256,
      byteLength: reference.byteLength,
    })) };
    delete savedRecord.namAsset;
    const stores = hasNamAssets
      ? [STORE_NAME, INDEX_STORE_NAME, NAM_ASSET_STORE_NAME, NAM_ASSET_INDEX_STORE_NAME]
      : [STORE_NAME, INDEX_STORE_NAME];
    const transaction = database.transaction(stores, "readwrite");
    const indexStore = transaction.objectStore(INDEX_STORE_NAME);
    const countRequest = indexStore.count();
    const assetIndexRequest = hasNamAssets
      ? transaction.objectStore(NAM_ASSET_INDEX_STORE_NAME).getAll() : null;
    const assetStore = hasNamAssets ? transaction.objectStore(NAM_ASSET_STORE_NAME) : null;
    const assetRequests = hasNamAssets
      ? [...expectedByHash.keys()].map((hash) => assetStore.get(hash)) : [];
    let countReady = false;
    let indexReady = !hasNamAssets;
    let assetsRemaining = assetRequests.length;
    let assetIndexes = [];
    const existingAssets = new Map();
    let failure = null;
    let started = false;
    const abort = (error) => {
      failure = error;
      try { transaction.abort(); } catch { /* The transaction has already closed. */ }
    };
    const maybeWrite = () => {
      if (started || !countReady || !indexReady || assetsRemaining > 0) return;
      started = true;
      if (countRequest.result >= MAX_PRESETS) {
        abort(new Error(`The local preset library limit is ${MAX_PRESETS} presets.`));
        return;
      }
      const indexedByHash = new Map();
      for (const indexed of assetIndexes) {
        if (!validNamAssetReference(indexed)) {
          abort(new Error("The local NAM asset index is invalid; no data was changed."));
          return;
        }
        indexedByHash.set(indexed.sha256, indexed);
      }
      let storedBytes = assetIndexes.reduce((total, asset) => total + asset.byteLength, 0);
      for (const [hash, reference] of expectedByHash) {
        const indexed = indexedByHash.get(hash);
        const stored = existingAssets.get(hash);
        const storedByteLength = stored?.bytes instanceof ArrayBuffer
          ? stored.bytes.byteLength : stored?.bytes instanceof Blob ? stored.bytes.size : 0;
        if (indexed && (indexed.byteLength !== reference.byteLength ||
            !objectRecord(stored) || stored.sha256 !== hash ||
            stored.byteLength !== reference.byteLength ||
            storedByteLength !== reference.byteLength)) {
          abort(new Error("The saved NAM hash has conflicting or invalid stored data."));
          return;
        }
        if (!indexed && stored) {
          abort(new Error("The local NAM store has an unindexed asset; no data was changed."));
          return;
        }
        if (reusedByHash.has(hash) && !indexed) {
          abort(new Error("The selected local NAM model is missing or has invalid size metadata."));
          return;
        }
        if (!indexed) {
          if (assetIndexes.length >= MAX_NAM_ASSETS ||
              storedBytes + reference.byteLength > MAX_NAM_ASSET_TOTAL_BYTES) {
            abort(new Error(
              `The browser library limit is ${MAX_NAM_ASSETS} unique NAM models or ` +
              `${MAX_NAM_ASSET_TOTAL_BYTES / (1024 * 1024)} MiB total.`,
            ));
            return;
          }
          const payload = payloadByHash.get(hash);
          assetStore.put({ sha256: hash, byteLength: reference.byteLength,
            bytes: payload.bytes, updatedAt: Date.now() });
          transaction.objectStore(NAM_ASSET_INDEX_STORE_NAME).put({
            sha256: hash, byteLength: reference.byteLength,
          });
          storedBytes += reference.byteLength;
          assetIndexes.push({ sha256: hash, byteLength: reference.byteLength });
        }
      }
      transaction.objectStore(STORE_NAME).add(savedRecord);
      indexStore.add({
        id: savedRecord.id,
        name: savedRecord.name,
        updatedAt: savedRecord.updatedAt,
        namAssets: savedRecord.namAssets,
      });
    };
    countRequest.onsuccess = () => { countReady = true; maybeWrite(); };
    countRequest.onerror = () => abort(countRequest.error ?? new Error("Could not check the local preset limit."));
    if (assetIndexRequest) {
      assetIndexRequest.onsuccess = () => { assetIndexes = assetIndexRequest.result; indexReady = true; maybeWrite(); };
      assetIndexRequest.onerror = () => abort(assetIndexRequest.error ?? new Error("Could not check the local NAM asset limit."));
    }
    for (let index = 0; index < assetRequests.length; index += 1) {
      const request = assetRequests[index];
      const hash = [...expectedByHash.keys()][index];
      request.onsuccess = () => { existingAssets.set(hash, request.result); assetsRemaining -= 1; maybeWrite(); };
      request.onerror = () => abort(request.error ?? new Error("Could not verify the local NAM model."));
    }
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(failure ?? transaction.error ?? new Error("Could not save this local preset."));
    transaction.onabort = () => reject(failure ?? transaction.error ?? new Error("Local preset saving was cancelled."));
  });
}

function removeRecord(database, id) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(
      [STORE_NAME, INDEX_STORE_NAME, NAM_ASSET_STORE_NAME,
        NAM_ASSET_INDEX_STORE_NAME, NAM_PACK_STORE_NAME],
      "readwrite",
    );
    const presetStore = transaction.objectStore(STORE_NAME);
    const indexStore = transaction.objectStore(INDEX_STORE_NAME);
    const namPackStore = transaction.objectStore(NAM_PACK_STORE_NAME);
    const removedRequest = presetStore.get(id);
    removedRequest.onsuccess = () => {
      const removed = removedRequest.result;
      const removedReferences = removed ? mappedNamAssets(removed) : [];
      if (removedReferences === false) {
        transaction.abort();
        return;
      }
      presetStore.delete(id);
      indexStore.delete(id);
      if (removedReferences.length === 0) return;
      const remainingRequest = presetStore.getAll();
      const packsRequest = namPackStore.getAll();
      let remainingRecords = null;
      let packs = null;
      let cleanupStarted = false;
      const cleanUnreferencedAsset = () => {
        if (cleanupStarted || remainingRecords === null || packs === null) return;
        cleanupStarted = true;
        if (!packs.every(validNamPackRecord) || remainingRecords.some((record) =>
          mappedNamAssets(record) === false)) {
          transaction.abort();
          return;
        }
        const referencedHashes = new Set(packs.flatMap((pack) =>
          pack.assets.map((asset) => asset.sha256)));
        for (const record of remainingRecords) {
          for (const reference of mappedNamAssets(record)) {
            referencedHashes.add(reference.sha256);
          }
        }
        for (const reference of removedReferences) {
          if (referencedHashes.has(reference.sha256)) continue;
          transaction.objectStore(NAM_ASSET_STORE_NAME).delete(reference.sha256);
          transaction.objectStore(NAM_ASSET_INDEX_STORE_NAME).delete(reference.sha256);
        }
      };
      remainingRequest.onsuccess = () => {
        remainingRecords = remainingRequest.result;
        cleanUnreferencedAsset();
      };
      remainingRequest.onerror = () => transaction.abort();
      packsRequest.onsuccess = () => {
        packs = packsRequest.result;
        cleanUnreferencedAsset();
      };
      packsRequest.onerror = () => transaction.abort();
    };
    removedRequest.onerror = () => transaction.abort();
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not delete this local preset."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Local preset deletion was cancelled."));
  });
}

function loadRecord(database, id) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(STORE_NAME, "readonly");
    const request = transaction.objectStore(STORE_NAME).get(id);
    let record = null;
    request.onsuccess = () => {
      if (objectRecord(request.result)) record = request.result;
    };
    request.onerror = () => reject(request.error ?? new Error("Could not read the saved preset."));
    transaction.oncomplete = () => resolve(record);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not read the saved preset."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Preset loading was cancelled."));
  });
}

function loadNamAssetRecord(database, sha256) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(NAM_ASSET_STORE_NAME, "readonly");
    const request = transaction.objectStore(NAM_ASSET_STORE_NAME).get(sha256);
    let record = null;
    request.onsuccess = () => {
      if (objectRecord(request.result)) record = request.result;
    };
    request.onerror = () => reject(request.error ?? new Error("Could not read the saved NAM model."));
    transaction.oncomplete = () => resolve(record);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not read the saved NAM model."));
    transaction.onabort = () => reject(transaction.error ?? new Error("NAM model reading was cancelled."));
  });
}

async function readAndVerifyNamAsset(database, reference) {
  if (!validNamAssetReference(reference)) {
    throw new Error("The saved NAM attachment reference is invalid.");
  }
  const record = await loadNamAssetRecord(database, reference.sha256);
  const storedByteLength = record?.bytes instanceof ArrayBuffer
    ? record.bytes.byteLength
    : record?.bytes instanceof Blob ? record.bytes.size : 0;
  if (!record || record.sha256 !== reference.sha256 ||
      record.byteLength !== reference.byteLength ||
      (!(record.bytes instanceof ArrayBuffer) && !(record.bytes instanceof Blob)) ||
      storedByteLength !== reference.byteLength) {
    throw new Error("The saved NAM attachment is missing or has an invalid size.");
  }
  const bytes = record.bytes instanceof ArrayBuffer
    ? record.bytes : await record.bytes.arrayBuffer();
  if (bytes.byteLength !== reference.byteLength ||
      await digestSha256(bytes) !== reference.sha256) {
    throw new Error("The saved NAM attachment failed its SHA-256 integrity check.");
  }
  return bytes;
}

async function captureNamAsset(file, reference) {
  if (!(file instanceof File) || file.size !== reference.byteLength ||
      file.size > MAX_NAM_ASSET_BYTES) {
    throw new Error("The current NAM model no longer matches its saved size.");
  }
  const bytes = await file.arrayBuffer();
  if (bytes.byteLength !== reference.byteLength ||
      await digestSha256(bytes) !== reference.sha256) {
    throw new Error("The current NAM model no longer matches its loaded SHA-256.");
  }
  return { sha256: reference.sha256, byteLength: reference.byteLength, bytes };
}

function inspectNamFileInWorker(worker, requestId, file, setStatus) {
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => finish(
      new Error("NAM pack inspection exceeded its 30 second per-file limit.")),
    MAX_NAM_PACK_INSPECT_MS);
    const cleanup = () => {
      clearTimeout(timeout);
      worker.removeEventListener("message", onMessage);
      worker.removeEventListener("error", onError);
      worker.removeEventListener("messageerror", onMessageError);
    };
    const finish = (error, result = null) => {
      cleanup();
      if (error) reject(error);
      else resolve(result);
    };
    const onMessage = (event) => {
      if (event.data?.requestId !== requestId) return;
      if (event.data.phase) {
        setStatus(event.data.phase);
        return;
      }
      if (objectRecord(event.data.result)) finish(null, event.data.result);
      else finish(new Error("The NAM inspector returned no model result."));
    };
    const onError = () => finish(new Error("The isolated NAM inspector worker failed."));
    const onMessageError = () => finish(new Error("The NAM inspector worker returned unreadable data."));
    worker.addEventListener("message", onMessage);
    worker.addEventListener("error", onError);
    worker.addEventListener("messageerror", onMessageError);
    try {
      worker.postMessage({ requestId, file });
    } catch (error) {
      finish(error instanceof Error ? error : new Error("Could not inspect this NAM file."));
    }
  });
}

function commitNamPack(database, pack, assets) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(
      [NAM_ASSET_STORE_NAME, NAM_ASSET_INDEX_STORE_NAME, NAM_PACK_STORE_NAME],
      "readwrite",
    );
    const assetStore = transaction.objectStore(NAM_ASSET_STORE_NAME);
    const indexStore = transaction.objectStore(NAM_ASSET_INDEX_STORE_NAME);
    const packStore = transaction.objectStore(NAM_PACK_STORE_NAME);
    let failure = null;
    let indexes = null;
    let packs = null;
    let writeStarted = false;
    const indexRequest = indexStore.getAll();
    const packRequest = packStore.getAll();
    const fail = (error) => {
      failure = error;
      try { transaction.abort(); } catch { /* The transaction has already closed. */ }
    };
    const maybeCommit = () => {
      if (writeStarted || indexes === null || packs === null) return;
      writeStarted = true;
      if (!Array.isArray(indexes) || !indexes.every((record) =>
        validNamAssetReference({ sha256: record?.sha256, byteLength: record?.byteLength }))) {
        fail(new Error("The local NAM asset index is invalid; no pack data was changed."));
        return;
      }
      if (!Array.isArray(packs) || packs.length >= MAX_NAM_PACKS ||
          !packs.every(validNamPackRecord)) {
        fail(new Error(`The local NAM pack list is invalid or has reached its ${MAX_NAM_PACKS} pack limit; no data was changed.`));
        return;
      }
      const existingByHash = new Map(indexes.map((record) => [record.sha256, record]));
      let storedBytes = 0;
      for (const record of indexes) {
        storedBytes += record.byteLength;
        if (!Number.isSafeInteger(storedBytes)) {
          fail(new Error("The local NAM asset byte total is invalid; no data was changed."));
          return;
        }
      }
      let newAssetCount = 0;
      let newAssetBytes = 0;
      for (const asset of assets) {
        const existing = existingByHash.get(asset.sha256);
        if (existing && existing.byteLength !== asset.byteLength) {
          fail(new Error("A local NAM hash has conflicting size metadata; no data was changed."));
          return;
        }
        if (!existing) {
          newAssetCount += 1;
          newAssetBytes += asset.byteLength;
        }
      }
      if (indexes.length + newAssetCount > MAX_NAM_ASSETS ||
          storedBytes + newAssetBytes > MAX_NAM_ASSET_TOTAL_BYTES) {
        fail(new Error(
          `The browser library limit is ${MAX_NAM_ASSETS} unique NAM models or ` +
          `${MAX_NAM_ASSET_TOTAL_BYTES / (1024 * 1024)} MiB total; no pack data was changed.`,
        ));
        return;
      }
      for (const asset of assets) {
        const modelRequest = assetStore.put({
          sha256: asset.sha256,
          byteLength: asset.byteLength,
          bytes: asset.blob,
          updatedAt: Date.now(),
        });
        modelRequest.onerror = () => fail(
          modelRequest.error ?? new Error("Could not store a NAM model from this pack."),
        );
        const indexWrite = indexStore.put({
          sha256: asset.sha256,
          byteLength: asset.byteLength,
        });
        indexWrite.onerror = () => fail(
          indexWrite.error ?? new Error("Could not index a NAM model from this pack."),
        );
      }
      const packWrite = packStore.add(pack);
      packWrite.onerror = () => fail(
        packWrite.error ?? new Error("Could not save the local NAM pack record."),
      );
    };
    indexRequest.onsuccess = () => {
      indexes = indexRequest.result;
      maybeCommit();
    };
    indexRequest.onerror = () => fail(
      indexRequest.error ?? new Error("Could not check the local NAM model limit."),
    );
    packRequest.onsuccess = () => {
      packs = packRequest.result;
      maybeCommit();
    };
    packRequest.onerror = () => fail(
      packRequest.error ?? new Error("Could not check the local NAM pack limit."),
    );
    transaction.oncomplete = () => resolve(pack);
    transaction.onerror = () => reject(
      failure ?? transaction.error ?? new Error("Could not import the NAM pack."),
    );
    transaction.onabort = () => reject(
      failure ?? transaction.error ?? new Error("NAM pack import was rolled back."),
    );
  });
}

async function importNamPack(database, selectedFiles, setStatus) {
  const files = Array.from(selectedFiles ?? []);
  if (files.length < 1 || files.length > MAX_NAM_PACK_FILES) {
    throw new Error(`Choose 1 to ${MAX_NAM_PACK_FILES} NAM files for one local pack.`);
  }
  let selectedBytes = 0;
  for (const file of files) {
    if (!(file instanceof File) || file.size < 1 ||
        file.size > MAX_NAM_ASSET_BYTES ||
        (!file.name.toLowerCase().endsWith(".nam") &&
         file.type !== "application/json")) {
      throw new Error("Each pack item must be a non-empty .nam file no larger than 16 MiB.");
    }
    selectedBytes += file.size;
    if (!Number.isSafeInteger(selectedBytes) ||
        selectedBytes > MAX_NAM_ASSET_TOTAL_BYTES) {
      throw new Error("A local NAM pack may contain no more than 64 MiB of selected model files.");
    }
  }

  const worker = new Worker(
    "/web/nam_inspector_worker.mjs",
    { type: "module", name: "nam-pack-import-inspector" },
  );
  const uniqueAssets = new Map();
  try {
    for (let index = 0; index < files.length; index += 1) {
      const file = files[index];
      setStatus(`Inspecting local NAM file ${index + 1} of ${files.length} in a separate bounded worker…`);
      const inspected = await inspectNamFileInWorker(worker, index + 1, file, (phase) => {
        setStatus(`NAM pack file ${index + 1} of ${files.length}: ${phase}.`);
      });
      if (inspected.ok !== true) {
        throw new Error(inspected.error || `NAM pack file ${index + 1} was rejected by the inspector.`);
      }
      if (inspected.recognizedArchitectureLabel === "Unknown" ||
          inspected.sampleRateAssumed === true || inspected.sampleRateHz !== 48000) {
        throw new Error(
          `NAM pack file ${index + 1} needs a recognized architecture and an explicit 48000 Hz sample rate.`,
        );
      }
      const sha256 = inspected.fileSha256;
      if (!validNamAssetReference({ sha256, byteLength: file.size })) {
        throw new Error(`NAM pack file ${index + 1} returned an invalid exact-file identity.`);
      }
      const previous = uniqueAssets.get(sha256);
      if (previous && previous.byteLength !== file.size) {
        throw new Error("Two pack files share one hash but report different byte lengths.");
      }
      if (!previous) uniqueAssets.set(sha256, {
        sha256,
        byteLength: file.size,
        blob: file.slice(0, file.size, "application/octet-stream"),
      });
    }
  } finally {
    worker.terminate();
  }

  const assets = [...uniqueAssets.values()];
  const pack = {
    id: randomId(),
    importedAt: Date.now(),
    assets: assets.map(({ sha256, byteLength }) => ({ sha256, byteLength })),
  };
  if (!validNamPackRecord(pack)) {
    throw new Error("The inspected NAM pack manifest is invalid.");
  }
  setStatus(`Saving ${assets.length} unique NAM model${assets.length === 1 ? "" : "s"} in one local transaction…`);
  return commitNamPack(database, pack, assets);
}

function listNamPackRecords(database) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(NAM_PACK_STORE_NAME, "readonly");
    const request = transaction.objectStore(NAM_PACK_STORE_NAME).getAll();
    let records = [];
    request.onsuccess = () => {
      records = request.result.filter(validNamPackRecord).map((pack) => ({
        id: pack.id,
        importedAt: pack.importedAt,
        assets: pack.assets.map((asset) => ({
          sha256: asset.sha256,
          byteLength: asset.byteLength,
        })),
      }));
    };
    request.onerror = () => reject(request.error ?? new Error("Could not read the local NAM pack list."));
    transaction.oncomplete = () => resolve(records);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not read the local NAM pack list."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Local NAM pack reading was cancelled."));
  });
}

function listNamAssetIndex(database) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(NAM_ASSET_INDEX_STORE_NAME, "readonly");
    const request = transaction.objectStore(NAM_ASSET_INDEX_STORE_NAME).getAll();
    let records = [];
    request.onsuccess = () => {
      records = request.result.filter((record) =>
        validNamAssetReference({ sha256: record?.sha256, byteLength: record?.byteLength }))
        .map((record) => ({ sha256: record.sha256, byteLength: record.byteLength }))
        .sort((left, right) => left.sha256.localeCompare(right.sha256));
    };
    request.onerror = () => reject(request.error ?? new Error("Could not read the local NAM model list."));
    transaction.oncomplete = () => resolve(records);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not read the local NAM model list."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Local NAM model reading was cancelled."));
  });
}

// Preview and commit use the same reference rules. Recheck within the write
// transaction so another tab cannot turn a retained model into a deletion.
function reviewNamPackRemoval(database, id, approved = null) {
  return new Promise((resolve, reject) => {
    let plan;
    const transaction = database.transaction(
      [STORE_NAME, NAM_ASSET_STORE_NAME, NAM_ASSET_INDEX_STORE_NAME, NAM_PACK_STORE_NAME],
      approved ? "readwrite" : "readonly",
    );
    const presetStore = transaction.objectStore(STORE_NAME);
    const assetStore = transaction.objectStore(NAM_ASSET_STORE_NAME);
    const indexStore = transaction.objectStore(NAM_ASSET_INDEX_STORE_NAME);
    const packStore = transaction.objectStore(NAM_PACK_STORE_NAME);
    let failure = null;
    let selectedPack = null;
    let allPacks = null;
    let presets = null;
    let started = false;
    const fail = (error) => {
      failure = error;
      try { transaction.abort(); } catch { /* The transaction has already closed. */ }
    };
    const maybeDelete = () => {
      if (started || selectedPack === null || allPacks === null || presets === null) return;
      started = true;
      if (!validNamPackRecord(selectedPack)) {
        fail(new Error("The selected NAM pack record is invalid; no data was changed."));
        return;
      }
      if (!Array.isArray(allPacks) || !allPacks.every(validNamPackRecord) ||
          !Array.isArray(presets) || presets.some((record) =>
            mappedNamAssets(record) === false)) {
        fail(new Error("The local NAM reference index is invalid; no data was changed."));
        return;
      }
      const remainingPacks = allPacks.filter((pack) =>
        pack.id !== id);
      const otherPackHashes = new Set(remainingPacks.flatMap((pack) =>
        pack.assets.map((asset) => asset.sha256)));
      const bindings = presets.map(record => ({ name: record.name, assets: mappedNamAssets(record) }));
      plan = {
        id, importedAt: selectedPack.importedAt,
        models: selectedPack.assets.map(({ sha256 }) => ({
          sha256,
          otherPack: otherPackHashes.has(sha256),
          presets: bindings.filter(binding => binding.assets.some(ref => ref.sha256 === sha256))
            .map(binding => binding.name),
        })),
      };
      if (!approved) return;
      if (JSON.stringify(approved) !== JSON.stringify(plan)) {
        fail(new Error("Model references changed. Review the pack again before removing it."));
        return;
      }
      for (const model of plan.models) {
        if (model.otherPack || model.presets.length) continue;
        assetStore.delete(model.sha256);
        indexStore.delete(model.sha256);
      }
      packStore.delete(id);
    };
    const packRequest = packStore.get(id);
    const allPacksRequest = packStore.getAll();
    const presetsRequest = presetStore.getAll();
    packRequest.onsuccess = () => {
      selectedPack = packRequest.result ?? false;
      maybeDelete();
    };
    allPacksRequest.onsuccess = () => {
      allPacks = allPacksRequest.result;
      maybeDelete();
    };
    presetsRequest.onsuccess = () => {
      presets = presetsRequest.result;
      maybeDelete();
    };
    for (const request of [packRequest, allPacksRequest, presetsRequest]) {
      request.onerror = () => fail(request.error ?? new Error("Could not inspect NAM pack references."));
    }
    transaction.oncomplete = () => resolve(plan);
    transaction.onerror = () => reject(
      failure ?? transaction.error ?? new Error("Could not delete the local NAM pack."),
    );
    transaction.onabort = () => reject(
      failure ?? transaction.error ?? new Error("Local NAM pack deletion was cancelled."),
    );
  });
}

function awaitNamModelLoad(file, reference, fileInput, slotIndex = 0) {
  if (typeof DataTransfer !== "function" || typeof File !== "function") {
    return Promise.reject(new Error("This browser cannot restore a local NAM attachment."));
  }
  if (fileInput.disabled) {
    return Promise.reject(new Error("Choose guitar audio and stop playback before restoring a NAM model."));
  }
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => finish(
      new Error("The app did not confirm the stored NAM model load.")), 30000);
    const cleanup = () => {
      clearTimeout(timeout);
      window.removeEventListener(NAM_MODEL_LOADED_EVENT, onLoaded);
      window.removeEventListener(NAM_MODEL_LOAD_FAILED_EVENT, onFailed);
    };
    const finish = (error) => {
      cleanup();
      if (error) reject(error);
      else resolve();
    };
    const onLoaded = (event) => {
      const loadedSlot = event.detail?.slotIndex ?? 0;
      if (loadedSlot === slotIndex && event.detail?.file === file &&
          event.detail?.sha256 === reference.sha256) finish(null);
    };
    const onFailed = (event) => {
      const failedSlot = event.detail?.slotIndex ?? 0;
      if (failedSlot === slotIndex && event.detail?.file === file) {
        finish(new Error(event.detail.message || "The app rejected the stored NAM model."));
      }
    };
    window.addEventListener(NAM_MODEL_LOADED_EVENT, onLoaded);
    window.addEventListener(NAM_MODEL_LOAD_FAILED_EVENT, onFailed);
    try {
      const transfer = new DataTransfer();
      transfer.items.add(file);
      fileInput.files = transfer.files;
      fileInput.dispatchEvent(new Event("change", { bubbles: true }));
    } catch (error) {
      finish(error instanceof Error ? error : new Error("Could not select the stored NAM model."));
    }
  });
}

function canonicalRecordSize(name, preset, namAssets = []) {
  const value = { name, preset };
  if (Array.isArray(namAssets) && namAssets.length > 0) value.namAssets = namAssets;
  return utf8Bytes(JSON.stringify(value));
}

function awaitPresetImporter(preset, fileInput, statusOutput, source = "library") {
  if (typeof DataTransfer !== "function" || typeof File !== "function") {
    return Promise.reject(new Error("This browser cannot reopen a local preset through the app importer."));
  }
  return new Promise((resolve, reject) => {
    const previousStatus = statusOutput?.value ?? "";
    const timeout = setTimeout(() => finish(
      new Error("The app did not confirm the saved preset import.")), 5000);
    const poll = setInterval(() => {
      const current = statusOutput?.value ?? "";
      if (current !== previousStatus && current.startsWith("Preset rejected;")) {
        finish(new Error(current));
      }
    }, 50);
    const cleanup = () => {
      clearTimeout(timeout);
      clearInterval(poll);
      window.removeEventListener(PRESET_LOADED_EVENT, onLoaded);
    };
    const finish = (error, value) => {
      cleanup();
      if (error) reject(error);
      else resolve(value);
    };
    const onLoaded = (event) => {
      if (event.detail?.preset?.id === preset.id) finish(null, event.detail.preset);
    };
    window.addEventListener(PRESET_LOADED_EVENT, onLoaded);
    try {
      const transfer = new DataTransfer();
      transfer.items.add(new File(
        [JSON.stringify(preset)],
        "multifx-local-preset.json",
        { type: "application/json" },
      ));
      fileInput.files = transfer.files;
      fileInput.dispatchEvent(new CustomEvent("change", {
        bubbles: true,
        detail: { source, cancel: message => finish(new DOMException(message, "AbortError")) },
      }));
    } catch (error) {
      finish(error instanceof Error ? error : new Error("Could not open the local preset."));
    }
  });
}

function awaitMidiPresetApply(presetId) {
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => finish(
      new Error("The app did not confirm the MIDI preset recall.")), 15000);
    const cleanup = () => {
      clearTimeout(timeout);
      window.removeEventListener("multifx-browser-midi-preset-recall-result", onResult);
    };
    const finish = (error, value) => {
      cleanup();
      if (error) reject(error);
      else resolve(value);
    };
    const onResult = (event) => {
      if (event.detail?.presetId !== presetId) return;
      if (event.detail.accepted !== true) {
        finish(new Error(event.detail.message || "The saved preset was not applied."));
      } else {
        finish(null, event.detail);
      }
    };
    window.addEventListener("multifx-browser-midi-preset-recall-result", onResult);
    window.dispatchEvent(new CustomEvent("multifx-browser-midi-preset-recall-ready", {
      detail: { presetId },
    }));
  });
}

let storeRig;
export async function saveRigPreset(preset) {
  if (!await presetLibraryReady || !storeRig) throw new Error("Local library unavailable.");
  return storeRig(preset);
}

export async function initializePresetLibrary() {
  const nameInput = document.querySelector("#preset-library-name");
  const saveButton = document.querySelector("#preset-library-save");
  const presetSelect = document.querySelector("#preset-library-select");
  const openButton = document.querySelector("#preset-library-open");
  const deleteButton = document.querySelector("#preset-library-delete");
  const includeNamAsset = document.querySelector("#preset-library-include-nam");
  const restoreNamAsset = document.querySelector("#preset-library-restore-nam");
  const status = document.querySelector("#preset-library-status");
  const fileInput = document.querySelector("#browser-preset-file");
  const namFileInputs = [
    document.querySelector("#nam-model-file"),
    document.querySelector("#nam-model-file-2"),
  ];
  const importStatus = document.querySelector("#browser-preset-status");
  const namPackFileInput = document.querySelector("#preset-library-nam-pack-files");
  const importNamPackButton = document.querySelector("#preset-library-import-nam-pack");
  const namPackSelect = document.querySelector("#preset-library-nam-pack-select");
  const deleteNamPackButton = document.querySelector("#preset-library-delete-nam-pack");
  const namModelSelect = document.querySelector("#preset-library-nam-model-select");
  const loadNamModelButton = document.querySelector("#preset-library-load-nam-model");
  const assignNamStage = document.querySelector("#preset-library-assign-nam-stage");
  const assignNamName = document.querySelector("#preset-library-assign-nam-name");
  const assignNamOrigin = document.querySelector("#preset-library-assign-nam-origin");
  const assignNamLicense = document.querySelector("#preset-library-assign-nam-license");
  const assignNamAttribution = document.querySelector("#preset-library-assign-nam-attribution");
  const assignNamButton = document.querySelector("#preset-library-assign-nam");
  if (!nameInput || !saveButton || !presetSelect || !openButton ||
      !deleteButton || !includeNamAsset || !restoreNamAsset || !status ||
      !fileInput || !namFileInputs[0] || !namFileInputs[1] ||
      !namPackFileInput || !importNamPackButton ||
      !namPackSelect || !deleteNamPackButton || !namModelSelect ||
      !loadNamModelButton || !assignNamStage || !assignNamName || !assignNamOrigin ||
      !assignNamLicense || !assignNamAttribution || !assignNamButton) return false;

  let database;
  let records = [];
  let loadedPreset = null;
  const currentNamAssets = [null, null];
  let selectedRecord = null;
  let namPacks = [];
  let namModels = [];
  let selectedRecordCanAddNamStage = false;
  let selectedRecordBindings = [];
  let storageReady = false;
  let storageFailure = "";
  let midiRecallInProgress = false;
  const updateNamAssignmentControls = () => {
    const provenanceReady = [assignNamOrigin, assignNamLicense,
      assignNamAttribution].every((input) => validNamProvenance(input.value));
    const addingStage = assignNamStage.value === ADD_NAM_STAGE_VALUE;
    const targetStageReady = addingStage
      ? selectedRecordCanAddNamStage
      : selectedRecordBindings.some((binding) =>
        binding.stageId === assignNamStage.value);
    assignNamButton.disabled = !storageReady || !selectedRecord ||
      !targetStageReady ||
      !namModels.some((model) => model.sha256 === namModelSelect.value) ||
      !validLocalName(assignNamName.value) || !provenanceReady;
  };
  const renderNamAssignmentStages = (bindings, canAddStage = false) => {
    const previousStageId = assignNamStage.value;
    assignNamStage.replaceChildren();
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.dataset.localeKey = "preset.chooseTargetNamStage";
    const isIndonesian = document.documentElement.lang.toLowerCase().startsWith("id");
    placeholder.textContent = isIndonesian
      ? "Pilih slot NAM tujuan" : "Choose a target NAM stage";
    assignNamStage.append(placeholder);
    for (const binding of bindings) {
      const option = document.createElement("option");
      option.value = binding.stageId;
      option.dataset.localeKey = binding.slotIndex === 0
        ? "preset.namSlot1" : "preset.namSlot2";
      option.textContent = isIndonesian
        ? `Slot NAM ${binding.slotIndex + 1}` : `NAM slot ${binding.slotIndex + 1}`;
      assignNamStage.append(option);
    }
    if (canAddStage) {
      const option = document.createElement("option");
      option.value = ADD_NAM_STAGE_VALUE;
      option.dataset.localeKey = "preset.addNamStage";
      option.textContent = document.documentElement.lang.toLowerCase().startsWith("id")
        ? "Tambahkan slot NAM baru" : "Add a new NAM stage";
      assignNamStage.append(option);
    }
    const previousStillExists = bindings.some((binding) =>
      binding.stageId === previousStageId);
    assignNamStage.value = previousStillExists
      ? previousStageId
      : canAddStage && bindings.length === 0
        ? ADD_NAM_STAGE_VALUE : bindings[0]?.stageId ?? "";
    assignNamStage.disabled = !storageReady || assignNamStage.options.length <= 1;
  };
  const clearNamAssignmentStages = () => {
    selectedRecordCanAddNamStage = false;
    selectedRecordBindings = [];
    renderNamAssignmentStages([]);
  };
  const renderRecords = async () => {
    records = (await listRecords(database)).sort(
      (left, right) => right.updatedAt - left.updatedAt || left.id.localeCompare(right.id),
    );
    presetSelect.replaceChildren();
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = records.length === 0 ? "No saved presets" : "Choose a saved preset";
    presetSelect.append(placeholder);
    for (const record of records) {
      const option = document.createElement("option");
      option.value = record.id;
      option.textContent = record.namAssets?.length > 0
        ? `${record.name} · NAM attached`
        : record.name;
      presetSelect.append(option);
    }
    window.dispatchEvent(new CustomEvent("multifx-preset-library-changed", {
      detail: {
        presets: records.map((record) => ({
          id: record.id,
          name: record.name,
          hasNamAsset: record.namAssets?.length > 0,
        })),
      },
    }));
    presetSelect.disabled = records.length === 0;
    openButton.disabled = true;
    deleteButton.disabled = true;
    restoreNamAsset.disabled = true;
    selectedRecord = null;
    selectedRecordCanAddNamStage = false;
    clearNamAssignmentStages();
    updateNamAssignmentControls();
  };

  const renderNamLibrary = async () => {
    namPacks = await listNamPackRecords(database);
    namPackSelect.replaceChildren();
    const packPlaceholder = document.createElement("option");
    packPlaceholder.value = "";
    packPlaceholder.textContent = namPacks.length === 0
      ? "No imported NAM packs" : "Choose an imported NAM pack";
    namPackSelect.append(packPlaceholder);
    for (const pack of namPacks.sort((left, right) =>
      right.importedAt - left.importedAt || left.id.localeCompare(right.id))) {
      const option = document.createElement("option");
      option.value = pack.id;
      option.textContent = `Local pack · ${pack.assets.length} model${pack.assets.length === 1 ? "" : "s"} · ${new Date(pack.importedAt).toLocaleString()}`;
      namPackSelect.append(option);
    }
    namPackSelect.disabled = namPacks.length === 0;
    deleteNamPackButton.disabled = true;

    namModels = await listNamAssetIndex(database);
    namModelSelect.replaceChildren();
    const modelPlaceholder = document.createElement("option");
    modelPlaceholder.value = "";
    modelPlaceholder.textContent = namModels.length === 0
      ? "No local NAM models" : "Choose a local NAM model";
    namModelSelect.append(modelPlaceholder);
    for (const model of namModels) {
      const option = document.createElement("option");
      option.value = model.sha256;
      option.textContent = `NAM ${model.sha256.slice(0, 12)} · ${(model.byteLength / (1024 * 1024)).toFixed(2)} MiB`;
      namModelSelect.append(option);
    }
    namModelSelect.disabled = namModels.length === 0;
    loadNamModelButton.disabled = true;
    updateNamAssignmentControls();
  };

  const updateNamAssetControls = () => {
    includeNamAsset.disabled = !storageReady ||
      !namAttachmentsReady(loadedPreset, currentNamAssets);
    if (includeNamAsset.disabled) includeNamAsset.checked = false;
    restoreNamAsset.disabled = !(selectedRecord?.namAssets?.length > 0);
  };

  window.addEventListener(PRESET_LOADED_EVENT, (event) => {
    const preset = event.detail?.preset;
    if (!supportedLoadedPreset(preset)) {
      loadedPreset = null;
      nameInput.value = "";
      saveButton.disabled = true;
      updateNamAssetControls();
      status.textContent = "The app did not provide a supported, asset-free preset.";
      return;
    }
    loadedPreset = JSON.parse(JSON.stringify(preset));
    nameInput.value = preset.name.slice(0, 80);
    saveButton.disabled = !storageReady;
    updateNamAssetControls();
    status.textContent = storageReady
      ? "Validated preset ready to save locally; audio has not changed."
      : storageFailure || "Preset validated; waiting for local storage to open.";
  });

  window.addEventListener(NAM_MODEL_LOADED_EVENT, (event) => {
    const slotIndex = event.detail?.slotIndex ?? 0;
    if (!Number.isInteger(slotIndex) || slotIndex < 0 || slotIndex >= 2) return;
    const { file, sha256, byteLength } = event.detail ?? {};
    currentNamAssets[slotIndex] = file instanceof File && /^[0-9a-f]{64}$/u.test(sha256) &&
      Number.isSafeInteger(byteLength) && byteLength === file.size &&
      byteLength > 0 && byteLength <= MAX_NAM_ASSET_BYTES
      ? { file, sha256, byteLength }
      : null;
    updateNamAssetControls();
    if (!currentNamAssets[slotIndex] && includeNamAsset.checked) {
      status.textContent = `NAM slot ${slotIndex + 1} has no exact SHA-256; it cannot be attached.`;
    }
  });

  try {
    database = await openDatabase();
    await renderRecords();
    await renderNamLibrary();
    storageReady = true;
    importNamPackButton.disabled = false;
    namPackFileInput.disabled = false;
    saveButton.disabled = !loadedPreset;
    updateNamAssetControls();
    updateNamAssignmentControls();
    status.textContent = loadedPreset
      ? "Validated preset ready to save locally; audio has not changed."
      : "Local library ready; saved data stays in this browser.";
  } catch (error) {
    storageReady = false;
    storageFailure = error instanceof Error
      ? `Local preset storage unavailable: ${error.message}`
      : "Local preset storage unavailable.";
    saveButton.disabled = true;
    presetSelect.disabled = true;
    openButton.disabled = true;
    deleteButton.disabled = true;
    importNamPackButton.disabled = true;
    namPackFileInput.disabled = true;
    namPackSelect.disabled = true;
    deleteNamPackButton.disabled = true;
    namModelSelect.disabled = true;
    loadNamModelButton.disabled = true;
    assignNamButton.disabled = true;
    status.textContent = storageFailure;
    return false;
  }

  presetSelect.addEventListener("change", () => {
    selectedRecord = records.find((record) => record.id === presetSelect.value) ?? null;
    const selectedId = selectedRecord?.id ?? "";
    selectedRecordCanAddNamStage = false;
    clearNamAssignmentStages();
    openButton.disabled = !selectedRecord;
    deleteButton.disabled = !selectedRecord;
    restoreNamAsset.disabled = !(selectedRecord?.namAssets?.length > 0);
    assignNamName.value = selectedRecord
      ? `${selectedRecord.name} · NAM copy`.slice(0, 80) : "";
    updateNamAssignmentControls();
    if (selectedId) {
      void loadRecord(database, selectedId).then((record) => {
        if (presetSelect.value !== selectedId) return;
        const bindings = record && supportedLoadedPreset(record.preset)
          ? presetNamBindings(record.preset) : false;
        const attachments = record ? mappedNamAssets(record) : false;
        selectedRecordBindings = Array.isArray(bindings) &&
          Array.isArray(attachments) && attachments.length === bindings.length
          ? bindings : [];
        selectedRecordCanAddNamStage = Array.isArray(bindings) &&
          Array.isArray(attachments) && attachments.length === bindings.length &&
          record.preset.schema_version >= 7 &&
          record.preset.stages.length < PRESET_STAGE_LIMIT && bindings.length < 2;
        renderNamAssignmentStages(
          selectedRecordBindings,
          selectedRecordCanAddNamStage,
        );
        updateNamAssignmentControls();
      }).catch(() => {
        if (presetSelect.value !== selectedId) return;
        selectedRecordCanAddNamStage = false;
        clearNamAssignmentStages();
        updateNamAssignmentControls();
      });
    }
  });

  for (const input of [assignNamName, assignNamOrigin,
    assignNamLicense, assignNamAttribution]) {
    input.addEventListener("input", updateNamAssignmentControls);
  }
  assignNamStage.addEventListener("change", updateNamAssignmentControls);

  includeNamAsset.addEventListener("change", () => {
    if (includeNamAsset.checked && !namAttachmentsReady(loadedPreset, currentNamAssets)) {
      includeNamAsset.checked = false;
      status.textContent = "Load each preset NAM model into its matching slot before attaching the models.";
    }
  });

  namPackFileInput.addEventListener("change", () => {
    importNamPackButton.disabled = !storageReady ||
      (namPackFileInput.files?.length ?? 0) < 1;
  });

  importNamPackButton.addEventListener("click", async () => {
    const selectedFiles = Array.from(namPackFileInput.files ?? []);
    if (selectedFiles.length === 0) {
      status.textContent = "Choose one or more local .nam files for a pack.";
      return;
    }
    importNamPackButton.disabled = true;
    namPackFileInput.disabled = true;
    try {
      const pack = await importNamPack(database, selectedFiles,
        (message) => { status.textContent = message; });
      await renderNamLibrary();
      namPackSelect.value = pack.id;
      namPackSelect.dispatchEvent(new Event("change"));
      namPackFileInput.value = "";
      status.textContent = `${pack.assets.length} unique NAM model${pack.assets.length === 1 ? "" : "s"} saved together in one browser-local pack. Original filenames and paths were not stored.`;
    } catch (error) {
      status.textContent = error instanceof Error
        ? `NAM pack import rejected; no pack data was changed: ${error.message}`
        : "NAM pack import rejected; no pack data was changed.";
    } finally {
      namPackFileInput.disabled = false;
      importNamPackButton.disabled = (namPackFileInput.files?.length ?? 0) < 1;
    }
  });

  namPackSelect.addEventListener("change", () => {
    deleteNamPackButton.disabled = !namPacks.some((pack) =>
      pack.id === namPackSelect.value);
  });

  const packDialog = document.getElementById("pack-delete-dialog");
  let packPlan = null;
  document.getElementById("pack-delete-cancel").addEventListener("click", () => packDialog.close());
  deleteNamPackButton.addEventListener("click", async () => {
    if (!namPacks.some((pack) => pack.id === namPackSelect.value)) {
      status.textContent = "Choose an imported NAM pack first.";
      return;
    }
    const id = namPackSelect.value;
    if (packDialog.open) return;
    try {
      const plan = await reviewNamPackRemoval(database, id);
      if (id !== namPackSelect.value || packDialog.open) return;
      const kept = document.getElementById("pack-kept");
      const removed = document.getElementById("pack-removed");
      kept.replaceChildren();
      removed.replaceChildren();
      document.getElementById("pack-delete-name").textContent = namPackSelect.selectedOptions[0].textContent;
      for (const model of plan.models) {
        const item = document.createElement("li");
        item.textContent = "NAM " + model.sha256.slice(0, 12);
        for (const name of model.presets) {
          const label = document.createElement("bdi");
          label.textContent = name;
          item.append(label);
        }
        (model.otherPack || model.presets.length ? kept : removed).append(item);
      }
      kept.parentElement.hidden = !kept.childElementCount;
      removed.parentElement.hidden = !removed.childElementCount;
      packPlan = plan;
      packDialog.showModal();
    } catch (error) {
      status.textContent = error.message;
    }
  });

  document.getElementById("pack-delete-confirm").addEventListener("click", async () => {
    if (!packDialog.open) return;
    packDialog.close();
    const plan = packPlan;
    packPlan = null;
    if (!plan || namPackSelect.value !== plan.id) return;
    deleteNamPackButton.disabled = true;
    try {
      await reviewNamPackRemoval(database, plan.id, plan);
      await renderNamLibrary();
      if (document.activeElement === document.body)
        (namPackSelect.disabled ? namPackFileInput : namPackSelect).focus();
      status.textContent = "NAM pack removed from this browser; models still referenced by another pack or saved preset were kept.";
    } catch (error) {
      status.textContent = error instanceof Error
        ? error.message : "Could not remove the local NAM pack.";
      deleteNamPackButton.disabled = !namPacks.some((pack) =>
        pack.id === namPackSelect.value);
    }
  });

  namModelSelect.addEventListener("change", () => {
    loadNamModelButton.disabled = !namModels.some((model) =>
      model.sha256 === namModelSelect.value);
    updateNamAssignmentControls();
  });

  loadNamModelButton.addEventListener("click", async () => {
    const model = namModels.find((item) => item.sha256 === namModelSelect.value);
    if (!model) {
      status.textContent = "Choose a local NAM model first.";
      return;
    }
    loadNamModelButton.disabled = true;
    status.textContent = "Verifying the selected local NAM model before explicit load.";
    try {
      const bytes = await readAndVerifyNamAsset(database, model);
      const file = new File(
        [bytes], `local-nam-${model.sha256.slice(0, 12)}.nam`,
        { type: "application/octet-stream" },
      );
      await awaitNamModelLoad(file, model, namFileInputs[0], 0);
      status.textContent = "NAM model verified and loaded bypassed. Stop playback before model loading or replacement; enable NAM separately.";
    } catch (error) {
      status.textContent = error instanceof Error
        ? `Could not load the local NAM model: ${error.message}`
        : "Could not load the local NAM model.";
    } finally {
      loadNamModelButton.disabled = !namModels.some((item) =>
        item.sha256 === namModelSelect.value);
    }
  });

  assignNamButton.addEventListener("click", async () => {
    const item = records.find((record) => record.id === presetSelect.value);
    const model = namModels.find((candidate) =>
      candidate.sha256 === namModelSelect.value);
    const name = assignNamName.value.trim();
    const addingStage = assignNamStage.value === ADD_NAM_STAGE_VALUE;
    const provenance = {
      origin: assignNamOrigin.value.trim(),
      license: assignNamLicense.value.trim(),
      attribution: assignNamAttribution.value.trim(),
    };
    if (!item || !model ||
        (addingStage
          ? !selectedRecordCanAddNamStage
          : !selectedRecordBindings.some((binding) =>
            binding.stageId === assignNamStage.value)) ||
        !validLocalName(name) ||
        ![provenance.origin, provenance.license, provenance.attribution]
          .every(validNamProvenance)) {
      status.textContent = "Choose a supported saved preset, a local model, a target NAM stage or Add a new NAM stage, and verified origin, license, and attribution.";
      updateNamAssignmentControls();
      return;
    }
    assignNamButton.disabled = true;
    status.textContent = addingStage
      ? "Verifying the local model and preparing a separate preset copy with a new NAM stage."
      : "Verifying the local model and preparing a separate assigned preset copy.";
    try {
      const targetStageId = assignNamStage.value;
      const source = await loadRecord(database, item.id);
      const sourceBindings = source && supportedLoadedPreset(source.preset)
        ? presetNamBindings(source.preset) : false;
      const sourceReferences = source ? mappedNamAssets(source) : false;
      const targetBinding = Array.isArray(sourceBindings)
        ? sourceBindings.find((binding) => binding.stageId === targetStageId)
        : null;
      const sourceCanAddStage = source && Array.isArray(sourceBindings) &&
        source.preset.schema_version >= 7 && source.preset.stages.length < PRESET_STAGE_LIMIT &&
        sourceBindings.length < 2;
      if (!source || source.id !== item.id ||
          !supportedLoadedPreset(source.preset) ||
          !Array.isArray(sourceReferences) ||
          !Array.isArray(sourceBindings) ||
          sourceReferences.length !== sourceBindings.length ||
          (addingStage ? !sourceCanAddStage : !targetBinding)) {
        throw new Error("The selected preset, model references, or NAM stage capacity changed; no copy was created.");
      }
      const verifyByHash = new Map();
      for (const reference of [...sourceReferences, model]) {
        if (!verifyByHash.has(reference.sha256)) {
          verifyByHash.set(reference.sha256, reference);
        }
      }
      status.textContent = "Checking every saved NAM attachment and the selected local model by exact hash.";
      for (const reference of verifyByHash.values()) {
        await readAndVerifyNamAsset(database, reference);
      }
      const reference = {
        stageId: targetStageId,
        sha256: model.sha256,
        byteLength: model.byteLength,
      };
      const id = randomId();
      let preset;
      let changedStageId;
      if (addingStage) {
        status.textContent = "Validating the new NAM stage and its exact model hash.";
        changedStageId = `stage-nam-${id}`;
        const added = namStagePresetCopy(source.preset, reference,
          provenance, id, name);
        preset = added.preset;
        changedStageId = added.stageId;
      } else {
        status.textContent = "Validating the assigned preset copy and existing model reference.";
        preset = assignedNamPresetCopy(source.preset, reference,
          provenance, id, name, targetStageId);
        changedStageId = targetStageId;
      }
      const bindings = presetNamBindings(preset);
      if (!Array.isArray(bindings)) {
        throw new Error("The edited preset copy has invalid NAM stages; no copy was created.");
      }
      const namAssets = bindings.map((binding) => {
        if (binding.stageId === changedStageId) {
          return { ...reference, stageId: changedStageId };
        }
        const prior = sourceReferences.find((candidate) =>
          candidate.stageId === binding.stageId);
        if (!prior || prior.sha256 !== binding.sha256) {
          throw new Error("An untouched NAM stage changed during assignment; no copy was created.");
        }
        return {
          stageId: prior.stageId,
          sha256: prior.sha256,
          byteLength: prior.byteLength,
        };
      });
      const record = {
        id,
        name,
        preset,
        updatedAt: Date.now(),
        namAssets,
      };
      if (canonicalRecordSize(name, preset, namAssets) > MAX_PRESET_BYTES) {
        throw new Error("The edited preset copy exceeds the 1 MiB local library limit.");
      }
      await addRecord(database, record, null, namAssets);
      await renderRecords();
      presetSelect.value = record.id;
      presetSelect.dispatchEvent(new Event("change"));
      const slotIndex = addingStage ? sourceBindings.length : targetBinding.slotIndex;
      status.textContent = addingStage
        ? `Created a new local preset copy with a bypassed NAM stage bound to the exact model hash for slot ${slotIndex + 1} and user-entered provenance. The original and active audio are unchanged; restore each model explicitly before applying the copy.`
        : `Created a new local preset copy with the exact NAM hash for slot ${slotIndex + 1} and user-entered provenance. The original and active audio are unchanged; restore the models explicitly before applying the copy.`;
    } catch (error) {
      status.textContent = error instanceof Error
        ? `NAM assignment rejected; no preset copy was created: ${error.message}`
        : "NAM assignment rejected; no preset copy was created.";
    } finally {
      updateNamAssignmentControls();
    }
  });

  storeRig = async preset => {
    if (!validLocalName(preset.name) || !supportedLoadedPreset(preset) ||
        canonicalRecordSize(preset.name, preset, []) > MAX_PRESET_BYTES)
      throw new Error("Invalid local rig preset.");
    const id = randomId();
    await addRecord(database, {
      id, name: preset.name, preset: { ...preset, id }, updatedAt: Date.now(), namAssets: [],
    });
    await renderRecords();
    presetSelect.value = id;
    presetSelect.dispatchEvent(new Event("change"));
    return id;
  };

  const saveFeedback = document.getElementById("preset-save-feedback");
  const saveError = message => {
    status.textContent = message;
    if (!saveFeedback) return;
    saveFeedback.hidden = false;
    saveFeedback.dataset.warning = "true";
    delete saveFeedback.dataset.localeMessageKey;
    delete saveFeedback.dataset.localeMessageValues;
    saveFeedback.textContent = message;
  };
  saveButton.addEventListener("click", async () => {
    if (!loadedPreset) {
      saveError("Load and validate a supported preset before saving.");
      return;
    }
    const name = nameInput.value.trim();
    if (!validLocalName(name)) {
      saveError("Use a local preset name of 1 to 80 characters without control characters.");
      return;
    }
    const restoreKeyboardFocus = document.activeElement === saveButton;
    saveButton.disabled = true;
    try {
      const capture = {
        presetId: loadedPreset.id,
        preset: JSON.parse(JSON.stringify(loadedPreset)),
        captured: false,
        error: "",
      };
      window.dispatchEvent(new CustomEvent(PRESET_CAPTURE_REQUEST_EVENT, {
        detail: capture,
      }));
      if (capture.error) throw new Error(capture.error);
      if (capture.captured && (!objectRecord(capture.preset) ||
          capture.preset.format !== "multifx.preset")) {
        throw new Error("Preset edit snapshot is invalid; no copy was saved.");
      }
      const record = {
        id: randomId(),
        name,
        preset: JSON.parse(JSON.stringify(
          capture.captured ? capture.preset : loadedPreset,
        )),
        updatedAt: Date.now(),
        namAssets: [],
      };
      record.preset.id = record.id;
      const namAssetPayloads = [];
      if (includeNamAsset.checked) {
        if (!namAttachmentsReady(record.preset, currentNamAssets)) {
          throw new Error("Every NAM model must match its loaded slot before the preset can be saved with attachments.");
        }
        const bindings = presetNamBindings(record.preset);
        record.namAssets = [];
        for (const binding of bindings) {
          const loaded = currentNamAssets[binding.slotIndex];
          const reference = {
            stageId: binding.stageId,
            sha256: loaded.sha256,
            byteLength: loaded.byteLength,
          };
          record.namAssets.push(reference);
          namAssetPayloads.push(await captureNamAsset(loaded.file, reference));
        }
      }
      if (canonicalRecordSize(name, record.preset, record.namAssets) > MAX_PRESET_BYTES) {
        throw new Error("Preset data exceeds the 1 MiB local library limit.");
      }
      await addRecord(database, record, namAssetPayloads);
      capture.onSaved?.(record.id, name);
      await renderRecords();
      await renderNamLibrary();
      presetSelect.value = record.id;
      presetSelect.dispatchEvent(new Event("change"));
      includeNamAsset.checked = false;
      status.textContent = record.namAssets.length > 0
        ? "Preset and separate local NAM attachment saved in this browser only."
        : "Preset saved in this browser only.";
    } catch (error) {
      saveError(error instanceof Error
        ? error.message
        : "Could not save this preset in the browser.");
    } finally {
      saveButton.disabled = !loadedPreset || !storageReady;
      if (restoreKeyboardFocus && document.activeElement !== saveButton) {
        saveButton.focus({ preventScroll: true });
      }
    }
  });

  openButton.addEventListener("click", async () => {
    const item = records.find((record) => record.id === presetSelect.value);
    if (!item) {
      status.textContent = "Choose a saved preset first.";
      return;
    }
    const restoreKeyboardFocus = document.activeElement === openButton;
    let openedForReview = false;
    openButton.disabled = true;
    status.textContent = "Sending the local preset to the app for validation and review.";
    try {
      const record = await loadRecord(database, item.id);
      const namAssets = record ? mappedNamAssets(record) : false;
      if (!record || record.id !== item.id || !validLocalName(record.name) ||
          !objectRecord(record.preset) ||
          !supportedLoadedPreset(record.preset) ||
          namAssets === false ||
          canonicalRecordSize(record.name, record.preset, record.namAssets ?? []) > MAX_PRESET_BYTES) {
        throw new Error("The selected library entry is incomplete.");
      }
      await awaitPresetImporter(record.preset, fileInput, importStatus);
      openedForReview = true;
      document.querySelector("#browser-preset-apply")?.focus();
      status.textContent = namAssets.length > 0
        ? "Preset opened for review. Its NAM file is separate; verify and restore it explicitly, with playback stopped."
        : "Preset opened for review. Choose a scene and explicitly apply it to audio.";
    } catch (error) {
      status.textContent = error instanceof Error
        ? error.name === "AbortError" ? error.message : `Could not open the saved preset: ${error.message}`
        : "Could not open the saved preset.";
    } finally {
      openButton.disabled = !records.some((item) => item.id === presetSelect.value);
      if (restoreKeyboardFocus && !openedForReview && document.activeElement !== openButton) {
        openButton.focus();
      }
    }
  });

  window.addEventListener("multifx-midi-preset-recall", async (event) => {
    const presetId = event.detail?.presetId;
    if (!storageReady || typeof presetId !== "string") {
      status.textContent = "Local MIDI preset recall is unavailable until the browser library is ready.";
      return;
    }
    if (midiRecallInProgress) {
      status.textContent = "A MIDI preset recall is already preparing; the new Program Change was ignored.";
      return;
    }
    const item = records.find((record) => record.id === presetId);
    if (!item) {
      status.textContent = "The MIDI Program Change points to a preset that is no longer in this browser library.";
      return;
    }
    midiRecallInProgress = true;
    status.textContent = "Checking the saved local preset before MIDI recall.";
    try {
      const record = await loadRecord(database, item.id);
      const namAssets = record ? mappedNamAssets(record) : false;
      if (!record || record.id !== item.id || !validLocalName(record.name) ||
          !objectRecord(record.preset) || !supportedLoadedPreset(record.preset) ||
          namAssets === false ||
          canonicalRecordSize(record.name, record.preset, record.namAssets ?? []) > MAX_PRESET_BYTES) {
        throw new Error("The selected library entry is incomplete.");
      }
      await awaitPresetImporter(record.preset, fileInput, importStatus, "midi");
      const sceneSelect = document.querySelector("#browser-preset-scene");
      if (sceneSelect) sceneSelect.value = "";
      const result = await awaitMidiPresetApply(record.id);
      status.textContent = result.applied
        ? `MIDI Program Change applied ${record.name} through the prepared preset route.`
        : `MIDI Program Change loaded ${record.name}; it will be active when playback starts.`;
    } catch (error) {
      status.textContent = error instanceof Error
        ? error.name === "AbortError" ? error.message : `MIDI preset recall failed: ${error.message}`
        : "MIDI preset recall failed; audio state remains unchanged.";
    } finally {
      midiRecallInProgress = false;
    }
  });

  restoreNamAsset.addEventListener("click", async () => {
    const item = records.find((record) => record.id === presetSelect.value);
    if (!item || !Array.isArray(item.namAssets) || item.namAssets.length === 0) {
      status.textContent = "Choose a saved preset with a NAM attachment first.";
      return;
    }
    restoreNamAsset.disabled = true;
    status.textContent = "Verifying the saved NAM attachment before explicit restore.";
    try {
      const record = await loadRecord(database, item.id);
      const namAssets = record ? mappedNamAssets(record) : false;
      if (!record || !supportedLoadedPreset(record.preset) ||
          !Array.isArray(namAssets) || namAssets.length === 0 ||
          JSON.stringify(namAssets.map(({ stageId, sha256, byteLength }) =>
            ({ stageId, sha256, byteLength }))) !==
            JSON.stringify(item.namAssets)) {
        throw new Error("The saved NAM attachment does not match its preset reference.");
      }
      if (namAssets.some((asset) => namFileInputs[asset.slotIndex]?.disabled)) {
        throw new Error("Choose guitar audio and stop playback before restoring NAM models.");
      }
      const verifiedBytes = new Map();
      const verified = [];
      for (const asset of namAssets) {
        let bytes = verifiedBytes.get(asset.sha256);
        if (!bytes) {
          bytes = await readAndVerifyNamAsset(database, asset);
          verifiedBytes.set(asset.sha256, bytes);
        }
        verified.push({
          ...asset,
          file: null,
        });
      }
      const filesByHash = new Map();
      for (const asset of verified) {
        if (!filesByHash.has(asset.sha256)) {
          filesByHash.set(asset.sha256, new File([verifiedBytes.get(asset.sha256)],
            `local-nam-${asset.sha256.slice(0, 12)}.nam`, {
              type: "application/octet-stream",
            }));
        }
        asset.file = filesByHash.get(asset.sha256);
      }
      for (const asset of verified) {
        await awaitNamModelLoad(asset.file, asset, namFileInputs[asset.slotIndex],
          asset.slotIndex);
      }
      status.textContent = `${verified.length} NAM model${verified.length === 1 ? "" : "s"} verified and loaded bypassed. Stop playback before model loading or replacement; enable NAM separately.`;
    } catch (error) {
      status.textContent = error instanceof Error
        ? `Could not restore the saved NAM attachment: ${error.message}`
        : "Could not restore the saved NAM attachment.";
    } finally {
      restoreNamAsset.disabled = !records.some((record) =>
        record.id === presetSelect.value && record.namAssets?.length > 0);
    }
  });

  const deleteDialog = document.getElementById("preset-delete-dialog");
  const modelWarning = document.getElementById("preset-delete-model");
  let pendingDelete = null;
  document.getElementById("preset-delete-cancel").addEventListener("click", () => deleteDialog.close());
  deleteButton.addEventListener("click", () => {
    const record = records.find((item) => item.id === presetSelect.value);
    if (!record) {
      status.textContent = "Choose a saved preset first.";
      return;
    }
    pendingDelete = record;
    document.getElementById("preset-delete-name").textContent = record.name;
    modelWarning.hidden = !record.namAssets?.length;
    deleteDialog.setAttribute("aria-describedby", "preset-delete-name preset-delete-body" +
      (modelWarning.hidden ? "" : " preset-delete-model"));
    deleteDialog.showModal();
  });

  document.getElementById("preset-delete-confirm").addEventListener("click", async () => {
    if (!deleteDialog.open) return;
    deleteDialog.close();
    const record = pendingDelete;
    pendingDelete = null;
    if (!record || !records.includes(record) || presetSelect.value !== record.id) {
      presetSelect.focus();
      return;
    }
    deleteButton.disabled = true;
    try {
      await removeRecord(database, record.id);
      window.dispatchEvent(new CustomEvent("multifx-browser-preset-deleted", { detail: record.id }));
      await renderRecords();
      status.textContent = "Preset removed from this browser; active audio is unchanged.";
      if (document.activeElement === document.body)
        (presetSelect.disabled ? nameInput : presetSelect).focus();
    } catch (error) {
      status.textContent = error instanceof Error
        ? error.message
        : "Could not delete this browser-local preset.";
      deleteButton.disabled = !records.some(item => item.id === presetSelect.value);
    }
  });

  return true;
}

export const presetLibraryReady = initializePresetLibrary();
