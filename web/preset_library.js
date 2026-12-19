const DATABASE_NAME = "multifx-browser-preset-library";
const DATABASE_VERSION = 2;
const STORE_NAME = "presets";
const INDEX_STORE_NAME = "preset_index";
const NAM_ASSET_STORE_NAME = "nam_assets";
const NAM_ASSET_INDEX_STORE_NAME = "nam_asset_index";
const MAX_PRESETS = 16;
const MAX_PRESET_BYTES = 1024 * 1024;
const MAX_NAM_ASSETS = 9;
const MAX_NAM_ASSET_BYTES = 16 * 1024 * 1024;
const MAX_NAM_ASSET_TOTAL_BYTES = 64 * 1024 * 1024;
const PRESET_LOADED_EVENT = "multifx-browser-preset-loaded";
const NAM_MODEL_LOADED_EVENT = "multifx-browser-nam-model-loaded";
const NAM_MODEL_LOAD_FAILED_EVENT = "multifx-browser-nam-model-load-failed";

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

function hasExactKeys(value, keys) {
  return objectRecord(value) && Object.keys(value).length === keys.length &&
    keys.every((key) => Object.prototype.hasOwnProperty.call(value, key));
}

function presetNamBinding(preset) {
  if (!Array.isArray(preset?.assets)) return false;
  const namStages = Array.isArray(preset.stages)
    ? preset.stages.filter((stage) => stage?.effect_id === "nam-amp")
    : [];
  if (preset.assets.length === 0) return namStages.length === 0 ? null : false;
  if (preset.assets.length !== 1 || namStages.length !== 1) return false;

  const asset = preset.assets[0];
  if (!hasExactKeys(asset, ["id", "kind", "path", "sha256", "provenance"]) ||
      typeof asset.id !== "string" ||
      !/^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$/u.test(asset.id) ||
      asset.kind !== "nam_model" ||
      typeof asset.path !== "string" || asset.path.length < 1 ||
      asset.path.length > 240 || !/^[A-Za-z0-9._/-]+$/u.test(asset.path) ||
      asset.path.startsWith("/") || asset.path.includes("//") ||
      asset.path.split("/").some((part) =>
        !part || part === "." || part === ".." ||
        /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?$/iu.test(part)) ||
      typeof asset.sha256 !== "string" || !/^[0-9a-f]{64}$/u.test(asset.sha256) ||
      !hasExactKeys(asset.provenance, ["origin", "license", "attribution"]) ||
      ["origin", "license", "attribution"].some((key) =>
        typeof asset.provenance[key] !== "string" ||
        asset.provenance[key].trim().length === 0 ||
        asset.provenance[key].length > 512)) {
    return false;
  }

  const modelReferences = Array.isArray(namStages[0]?.parameters)
    ? namStages[0].parameters.filter((parameter) => parameter?.id === "model")
    : [];
  const stage = namStages[0];
  if ((stage.effect_version !== 1 && stage.effect_version !== 2) ||
      (stage.effect_version === 2 && preset.schema_version < 10)) {
    return false;
  }
  if (modelReferences.length !== 1 || modelReferences[0].type !== "asset" ||
      modelReferences[0].value !== asset.id) {
    return false;
  }
  const qualityParameters = Array.isArray(stage.parameters)
    ? stage.parameters.filter((parameter) =>
      parameter?.id === "model_quality" ||
      parameter?.id === "model_quality_sha256")
    : [];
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
  return { assetId: asset.id, sha256: asset.sha256 };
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
      ![2, 3, 4, 5, 6, 7, 8, 9, 10].includes(value.schema_version) ||
      typeof value.id !== "string" ||
      typeof value.name !== "string" || !Array.isArray(value.assets) ||
      presetNamBinding(value) === false || !Array.isArray(value.controllers) ||
      value.controllers.length !== 0) {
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
    request.onupgradeneeded = () => {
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
          namAsset: validNamAssetReference(record.namAsset)
            ? { sha256: record.namAsset.sha256, byteLength: record.namAsset.byteLength }
            : null,
        }));
    };
    request.onerror = () => reject(request.error ?? new Error("Could not read the local preset list."));
    transaction.oncomplete = () => resolve(records);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not read the local preset list."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Local preset reading was cancelled."));
  });
}

function addRecord(database, record, namAssetPayload = null) {
  return new Promise((resolve, reject) => {
    const hasNamAsset = namAssetPayload !== null;
    const namBinding = presetNamBinding(record.preset);
    if (namBinding === false) {
      reject(new Error("The local preset has an unsupported NAM asset reference."));
      return;
    }
    if (hasNamAsset && namBinding && record.namAsset.sha256 !== namBinding.sha256) {
      reject(new Error("The attached NAM model does not match the preset's NAM model hash."));
      return;
    }
    if ((hasNamAsset && (!validNamAssetReference(record.namAsset) ||
        record.namAsset.sha256 !== namAssetPayload.sha256 ||
        record.namAsset.byteLength !== namAssetPayload.byteLength ||
        !(namAssetPayload.bytes instanceof ArrayBuffer) ||
        namAssetPayload.bytes.byteLength !== namAssetPayload.byteLength)) ||
        (!hasNamAsset && record.namAsset != null)) {
      reject(new Error("The local NAM attachment metadata is invalid."));
      return;
    }
    const stores = hasNamAsset
      ? [STORE_NAME, INDEX_STORE_NAME, NAM_ASSET_STORE_NAME, NAM_ASSET_INDEX_STORE_NAME]
      : [STORE_NAME, INDEX_STORE_NAME];
    const transaction = database.transaction(stores, "readwrite");
    const store = transaction.objectStore(INDEX_STORE_NAME);
    let failure = null;
    const countRequest = store.count();
    const assetIndexRequest = hasNamAsset
      ? transaction.objectStore(NAM_ASSET_INDEX_STORE_NAME).getAll()
      : null;
    let countReady = false;
    let assetsReady = !hasNamAsset;
    let assetIndexes = [];
    let writeStarted = false;
    const writeRecord = () => {
      if (writeStarted || !countReady || !assetsReady) return;
      writeStarted = true;
      if (countRequest.result >= MAX_PRESETS) {
        failure = new Error(`The local preset library limit is ${MAX_PRESETS} presets.`);
        transaction.abort();
        return;
      }
      if (hasNamAsset) {
        if (assetIndexes.some((asset) =>
          !validNamAssetReference({
            sha256: asset?.sha256,
            byteLength: asset?.byteLength,
          }))) {
          failure = new Error("The local NAM asset index is invalid; no data was changed.");
          transaction.abort();
          return;
        }
        const existingAsset = assetIndexes.find(
          (asset) => asset.sha256 === namAssetPayload.sha256,
        );
        if (existingAsset && existingAsset.byteLength !== namAssetPayload.byteLength) {
          failure = new Error("The saved NAM hash has conflicting size metadata.");
          transaction.abort();
          return;
        }
        const storedBytes = assetIndexes.reduce((total, asset) => total +
          asset.byteLength, 0);
        if (!existingAsset && (
          assetIndexes.length >= MAX_NAM_ASSETS ||
          storedBytes + namAssetPayload.byteLength > MAX_NAM_ASSET_TOTAL_BYTES
        )) {
          failure = new Error(
            `The browser library limit is ${MAX_NAM_ASSETS} unique NAM models or ` +
            `${MAX_NAM_ASSET_TOTAL_BYTES / (1024 * 1024)} MiB total.`,
          );
          transaction.abort();
          return;
        }
        transaction.objectStore(NAM_ASSET_STORE_NAME).put({
          sha256: namAssetPayload.sha256,
          byteLength: namAssetPayload.byteLength,
          bytes: namAssetPayload.bytes,
          updatedAt: Date.now(),
        });
        transaction.objectStore(NAM_ASSET_INDEX_STORE_NAME).put({
          sha256: namAssetPayload.sha256,
          byteLength: namAssetPayload.byteLength,
        });
      }
      const presetRequest = transaction.objectStore(STORE_NAME).add(record);
      presetRequest.onerror = () => {
        failure = presetRequest.error ?? new Error("Could not save this local preset.");
      };
      const indexRequest = store.add({
        id: record.id,
        name: record.name,
        updatedAt: record.updatedAt,
        namAsset: record.namAsset ?? null,
      });
      indexRequest.onerror = () => {
        failure = indexRequest.error ?? new Error("Could not index this local preset.");
      };
    };
    countRequest.onsuccess = () => {
      countReady = true;
      writeRecord();
    };
    countRequest.onerror = () => {
      failure = countRequest.error ?? new Error("Could not check the local preset limit.");
      transaction.abort();
    };
    if (assetIndexRequest) {
      assetIndexRequest.onsuccess = () => {
        assetIndexes = assetIndexRequest.result;
        assetsReady = true;
        writeRecord();
      };
      assetIndexRequest.onerror = () => {
        failure = assetIndexRequest.error ?? new Error("Could not check the local NAM asset limit.");
        transaction.abort();
      };
    }
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(failure ?? transaction.error ?? new Error("Could not save this local preset."));
    transaction.onabort = () => reject(failure ?? transaction.error ?? new Error("Local preset saving was cancelled."));
  });
}

function removeRecord(database, id) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(
      [STORE_NAME, INDEX_STORE_NAME, NAM_ASSET_STORE_NAME, NAM_ASSET_INDEX_STORE_NAME],
      "readwrite",
    );
    const presetStore = transaction.objectStore(STORE_NAME);
    const removedRequest = presetStore.get(id);
    removedRequest.onsuccess = () => {
      const removed = removedRequest.result;
      presetStore.delete(id);
      transaction.objectStore(INDEX_STORE_NAME).delete(id);
      if (!validNamAssetReference(removed?.namAsset)) return;
      const remainingRequest = presetStore.getAll();
      remainingRequest.onsuccess = () => {
        const stillReferenced = remainingRequest.result.some((record) =>
          record?.namAsset?.sha256 === removed.namAsset.sha256);
        if (!stillReferenced) {
          transaction.objectStore(NAM_ASSET_STORE_NAME).delete(removed.namAsset.sha256);
          transaction.objectStore(NAM_ASSET_INDEX_STORE_NAME).delete(removed.namAsset.sha256);
        }
      };
      remainingRequest.onerror = () => transaction.abort();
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
  if (!record || record.sha256 !== reference.sha256 ||
      record.byteLength !== reference.byteLength ||
      !(record.bytes instanceof ArrayBuffer) ||
      record.bytes.byteLength !== reference.byteLength) {
    throw new Error("The saved NAM attachment is missing or has an invalid size.");
  }
  if (await digestSha256(record.bytes) !== reference.sha256) {
    throw new Error("The saved NAM attachment failed its SHA-256 integrity check.");
  }
  return record.bytes;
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

function awaitNamModelLoad(file, reference, fileInput) {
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
      if (event.detail?.file === file && event.detail?.sha256 === reference.sha256) finish(null);
    };
    const onFailed = (event) => {
      if (event.detail?.file === file) {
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

function canonicalRecordSize(name, preset, namAsset = null) {
  const value = { name, preset };
  if (namAsset) value.namAsset = namAsset;
  return utf8Bytes(JSON.stringify(value));
}

function awaitPresetImporter(preset, fileInput, statusOutput) {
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
      fileInput.dispatchEvent(new Event("change", { bubbles: true }));
    } catch (error) {
      finish(error instanceof Error ? error : new Error("Could not open the local preset."));
    }
  });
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
  const namFileInput = document.querySelector("#nam-model-file");
  const importStatus = document.querySelector("#browser-preset-status");
  if (!nameInput || !saveButton || !presetSelect || !openButton ||
      !deleteButton || !includeNamAsset || !restoreNamAsset || !status ||
      !fileInput || !namFileInput) return false;

  let database;
  let records = [];
  let loadedPreset = null;
  let currentNamAsset = null;
  let selectedRecord = null;
  let storageReady = false;
  let storageFailure = "";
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
      option.textContent = record.namAsset
        ? `${record.name} · NAM attached`
        : record.name;
      presetSelect.append(option);
    }
    presetSelect.disabled = records.length === 0;
    openButton.disabled = true;
    deleteButton.disabled = true;
    restoreNamAsset.disabled = true;
    selectedRecord = null;
  };

  const updateNamAssetControls = () => {
    includeNamAsset.disabled = !storageReady || !currentNamAsset;
    if (includeNamAsset.disabled) includeNamAsset.checked = false;
    restoreNamAsset.disabled = !selectedRecord?.namAsset;
  };

  window.addEventListener(PRESET_LOADED_EVENT, (event) => {
    const preset = event.detail?.preset;
    if (!supportedLoadedPreset(preset)) {
      loadedPreset = null;
      nameInput.value = "";
      saveButton.disabled = true;
      status.textContent = "The app did not provide a supported, asset-free preset.";
      return;
    }
    loadedPreset = JSON.parse(JSON.stringify(preset));
    nameInput.value = preset.name.slice(0, 80);
    saveButton.disabled = !storageReady;
    status.textContent = storageReady
      ? "Validated preset ready to save locally; audio has not changed."
      : storageFailure || "Preset validated; waiting for local storage to open.";
  });

  window.addEventListener(NAM_MODEL_LOADED_EVENT, (event) => {
    const { file, sha256, byteLength } = event.detail ?? {};
    currentNamAsset = file instanceof File && /^[0-9a-f]{64}$/u.test(sha256) &&
      Number.isSafeInteger(byteLength) && byteLength === file.size &&
      byteLength > 0 && byteLength <= MAX_NAM_ASSET_BYTES
      ? { file, sha256, byteLength }
      : null;
    updateNamAssetControls();
    if (!currentNamAsset && includeNamAsset.checked) {
      status.textContent = "The loaded NAM model has no exact SHA-256; it cannot be attached.";
    }
  });

  try {
    database = await openDatabase();
    await renderRecords();
    storageReady = true;
    saveButton.disabled = !loadedPreset;
    updateNamAssetControls();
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
    status.textContent = storageFailure;
    return false;
  }

  presetSelect.addEventListener("change", () => {
    selectedRecord = records.find((record) => record.id === presetSelect.value) ?? null;
    openButton.disabled = !selectedRecord;
    deleteButton.disabled = !selectedRecord;
    restoreNamAsset.disabled = !selectedRecord?.namAsset;
  });

  includeNamAsset.addEventListener("change", () => {
    if (includeNamAsset.checked && !currentNamAsset) {
      includeNamAsset.checked = false;
      status.textContent = "Load a supported NAM model with an exact SHA-256 before attaching it.";
    }
  });

  saveButton.addEventListener("click", async () => {
    if (!loadedPreset) {
      status.textContent = "Load and validate a supported preset before saving.";
      return;
    }
    const name = nameInput.value.trim();
    if (!validLocalName(name)) {
      status.textContent = "Use a local preset name of 1 to 80 characters without control characters.";
      return;
    }
    const record = {
      id: randomId(),
      name,
      preset: JSON.parse(JSON.stringify(loadedPreset)),
      updatedAt: Date.now(),
      namAsset: null,
    };
    saveButton.disabled = true;
    try {
      let namAssetPayload = null;
      if (includeNamAsset.checked) {
        if (!currentNamAsset) throw new Error("The current NAM model cannot be attached safely.");
        const namBinding = presetNamBinding(record.preset);
        if (namBinding && currentNamAsset.sha256 !== namBinding.sha256) {
          throw new Error("The attached NAM model does not match the preset's NAM model hash.");
        }
        record.namAsset = {
          sha256: currentNamAsset.sha256,
          byteLength: currentNamAsset.byteLength,
        };
        namAssetPayload = await captureNamAsset(currentNamAsset.file, record.namAsset);
      }
      if (canonicalRecordSize(name, record.preset, record.namAsset) > MAX_PRESET_BYTES) {
        throw new Error("Preset data exceeds the 1 MiB local library limit.");
      }
      await addRecord(database, record, namAssetPayload);
      await renderRecords();
      presetSelect.value = record.id;
      presetSelect.dispatchEvent(new Event("change"));
      includeNamAsset.checked = false;
      status.textContent = record.namAsset
        ? "Preset and separate local NAM attachment saved in this browser only."
        : "Preset saved in this browser only.";
    } catch (error) {
      status.textContent = error instanceof Error
        ? error.message
        : "Could not save this preset in the browser.";
    } finally {
      saveButton.disabled = !loadedPreset || !storageReady;
    }
  });

  openButton.addEventListener("click", async () => {
    const item = records.find((record) => record.id === presetSelect.value);
    if (!item) {
      status.textContent = "Choose a saved preset first.";
      return;
    }
    openButton.disabled = true;
    status.textContent = "Sending the local preset to the app for validation and review.";
    try {
      const record = await loadRecord(database, item.id);
      const namBinding = presetNamBinding(record?.preset);
      if (!record || record.id !== item.id || !validLocalName(record.name) ||
          !objectRecord(record.preset) ||
          !supportedLoadedPreset(record.preset) ||
          canonicalRecordSize(record.name, record.preset, record.namAsset ?? null) > MAX_PRESET_BYTES ||
          (record.namAsset != null && !validNamAssetReference(record.namAsset)) ||
          (namBinding && record.namAsset &&
           namBinding.sha256 !== record.namAsset.sha256)) {
        throw new Error("The selected library entry is incomplete.");
      }
      await awaitPresetImporter(record.preset, fileInput, importStatus);
      status.textContent = record.namAsset
        ? "Preset opened for review. Its NAM file is separate; verify and restore it explicitly, with playback stopped."
        : "Preset opened for review. Choose a scene and explicitly apply it to audio.";
    } catch (error) {
      status.textContent = error instanceof Error
        ? `Could not open the saved preset: ${error.message}`
        : "Could not open the saved preset.";
    } finally {
      openButton.disabled = !records.some((item) => item.id === presetSelect.value);
    }
  });

  restoreNamAsset.addEventListener("click", async () => {
    const item = records.find((record) => record.id === presetSelect.value);
    if (!item || !validNamAssetReference(item.namAsset)) {
      status.textContent = "Choose a saved preset with a NAM attachment first.";
      return;
    }
    restoreNamAsset.disabled = true;
    status.textContent = "Verifying the saved NAM attachment before explicit restore.";
    try {
      const record = await loadRecord(database, item.id);
      const namBinding = presetNamBinding(record?.preset);
      if (!record || !supportedLoadedPreset(record.preset) || namBinding === false ||
          !validNamAssetReference(record.namAsset) ||
          (namBinding && namBinding.sha256 !== record.namAsset.sha256) ||
          item.namAsset.sha256 !== record.namAsset.sha256 ||
          item.namAsset.byteLength !== record.namAsset.byteLength) {
        throw new Error("The saved NAM attachment does not match its preset reference.");
      }
      const bytes = await readAndVerifyNamAsset(database, record.namAsset);
      const file = new File(
        [bytes], `local-nam-${record.namAsset.sha256.slice(0, 12)}.nam`,
        { type: "application/octet-stream" },
      );
      await awaitNamModelLoad(file, record.namAsset, namFileInput);
      status.textContent = "NAM attachment verified and loaded bypassed. Stop playback before model loading or replacement; enable NAM separately.";
    } catch (error) {
      status.textContent = error instanceof Error
        ? `Could not restore the saved NAM attachment: ${error.message}`
        : "Could not restore the saved NAM attachment.";
    } finally {
      restoreNamAsset.disabled = !records.some((record) =>
        record.id === presetSelect.value && validNamAssetReference(record.namAsset));
    }
  });

  deleteButton.addEventListener("click", async () => {
    const record = records.find((item) => item.id === presetSelect.value);
    if (!record) {
      status.textContent = "Choose a saved preset first.";
      return;
    }
    deleteButton.disabled = true;
    try {
      await removeRecord(database, record.id);
      await renderRecords();
      status.textContent = "Preset removed from this browser; active audio is unchanged.";
    } catch (error) {
      status.textContent = error instanceof Error
        ? error.message
        : "Could not delete this browser-local preset.";
    }
  });

  return true;
}

export const presetLibraryReady = initializePresetLibrary();
