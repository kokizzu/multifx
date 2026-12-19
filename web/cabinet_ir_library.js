import { decodeCabinetIrWave } from "./wav_decoder.js";

const DATABASE_NAME = "multifx-browser-cabinet-ir-library";
const DATABASE_VERSION = 1;
const ASSET_STORE = "assets";
const INDEX_STORE = "asset_index";
const SETTINGS_STORE = "settings";
const MAX_ASSET_BYTES = 16 * 1024 * 1024;
const MAX_ASSETS = 16;
const MAX_TOTAL_BYTES = 64 * 1024 * 1024;
const LOAD_EVENT = "multifx-cabinet-ir-library-load";
const LOAD_RESULT_EVENT = "multifx-cabinet-ir-library-load-result";
const ACTIVE_SETTING_KEY = "active-cabinet-ir";

let database = null;
let storageError = "";

function objectRecord(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function safeFileName(value) {
  const basename = String(value ?? "").split(/[\\/]/u).pop() ?? "";
  const sanitized = basename
    .replace(/[\u0000-\u001f\u007f<>:"|?*]/gu, "_")
    .trim()
    .slice(0, 120);
  if (!sanitized || sanitized === "." || sanitized === "..") {
    return "cabinet-ir.wav";
  }
  return sanitized;
}

function validProvenance(value) {
  return typeof value === "string" && value.length <= 512 &&
    !/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/u.test(value);
}

function validIndexRecord(value) {
  return objectRecord(value) && /^[0-9a-f]{64}$/u.test(value.sha256) &&
    Number.isSafeInteger(value.byteLength) && value.byteLength > 0 &&
    value.byteLength <= MAX_ASSET_BYTES &&
    typeof value.fileName === "string" && value.fileName.length > 0 &&
    value.fileName.length <= 120 && !/[\\/]/u.test(value.fileName) &&
    (value.channels === 1 || value.channels === 2) &&
    Number.isInteger(value.sampleRate) && value.sampleRate >= 8000 &&
    value.sampleRate <= 192000 && Number.isSafeInteger(value.frames) &&
    value.frames > 0 && value.frames <= value.sampleRate * 2 &&
    [16, 24, 32].includes(value.bitsPerSample) &&
    Number.isSafeInteger(value.importedAt) && validProvenance(value.provenance);
}

function openDatabase() {
  if (!globalThis.indexedDB) {
    return Promise.reject(new Error("This browser does not provide local IndexedDB storage."));
  }
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE_NAME, DATABASE_VERSION);
    request.onupgradeneeded = () => {
      const result = request.result;
      if (!result.objectStoreNames.contains(ASSET_STORE)) {
        result.createObjectStore(ASSET_STORE, { keyPath: "sha256" });
      }
      if (!result.objectStoreNames.contains(INDEX_STORE)) {
        result.createObjectStore(INDEX_STORE, { keyPath: "sha256" });
      }
      if (!result.objectStoreNames.contains(SETTINGS_STORE)) {
        result.createObjectStore(SETTINGS_STORE, { keyPath: "key" });
      }
    };
    request.onerror = () => reject(
      request.error ?? new Error("Could not open the local Cabinet IR library."),
    );
    request.onblocked = () => reject(
      new Error("The local Cabinet IR library is blocked by another page."),
    );
    request.onsuccess = () => resolve(request.result);
  });
}

function digestSha256(bytes) {
  if (!globalThis.crypto?.subtle) {
    return Promise.reject(new Error("Exact SHA-256 is required for the local Cabinet IR library."));
  }
  return globalThis.crypto.subtle.digest("SHA-256", bytes).then((digest) =>
    Array.from(new Uint8Array(digest),
      (value) => value.toString(16).padStart(2, "0")).join(""));
}

function transactionResult(storeNames, mode, issueRequests) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(storeNames, mode);
    let result;
    let failure = null;
    try {
      issueRequests(transaction, (value) => { result = value; }, (error) => {
        failure = error instanceof Error ? error : new Error(String(error));
        transaction.abort();
      });
    } catch (error) {
      failure = error instanceof Error ? error : new Error(String(error));
      transaction.abort();
    }
    transaction.oncomplete = () => resolve(result);
    transaction.onerror = () => reject(
      failure ?? transaction.error ?? new Error("The local Cabinet IR operation failed."),
    );
    transaction.onabort = () => reject(
      failure ?? transaction.error ?? new Error("The local Cabinet IR operation was cancelled."),
    );
  });
}

function readAll(storeName) {
  return transactionResult([storeName], "readonly", (transaction, setResult, fail) => {
    const request = transaction.objectStore(storeName).getAll();
    request.onsuccess = () => setResult(request.result);
    request.onerror = () => fail(request.error ?? new Error("Could not read the Cabinet IR library."));
  });
}

function readOne(storeName, key) {
  return transactionResult([storeName], "readonly", (transaction, setResult, fail) => {
    const request = transaction.objectStore(storeName).get(key);
    request.onsuccess = () => setResult(request.result ?? null);
    request.onerror = () => fail(request.error ?? new Error("Could not read a Cabinet IR library record."));
  });
}

function indexSummary(record) {
  return {
    sha256: record.sha256,
    byteLength: record.byteLength,
    fileName: record.fileName,
    channels: record.channels,
    sampleRate: record.sampleRate,
    frames: record.frames,
    bitsPerSample: record.bitsPerSample,
    importedAt: record.importedAt,
    provenance: record.provenance,
  };
}

async function decodeAndVerifyRecord(record) {
  if (!validIndexRecord(record) || !(record.bytes instanceof ArrayBuffer) ||
      record.bytes.byteLength !== record.byteLength ||
      await digestSha256(record.bytes) !== record.sha256) {
    throw new Error("The saved Cabinet IR is missing or failed its SHA-256 integrity check.");
  }
  const decoded = decodeCabinetIrWave(record.bytes);
  if (decoded.channels !== record.channels || decoded.sampleRate !== record.sampleRate ||
      decoded.frames !== record.frames || decoded.bitsPerSample !== record.bitsPerSample) {
    throw new Error("The saved Cabinet IR metadata no longer matches its WAV file.");
  }
  return decoded;
}

async function importFile(file, provenance = "") {
  if (!(file instanceof Blob) || file.size < 1 || file.size > MAX_ASSET_BYTES) {
    throw new Error("Cabinet IR WAV must be non-empty and no larger than 16 MiB.");
  }
  if (!validProvenance(provenance)) {
    throw new Error("Cabinet IR source/license notes must be at most 512 characters without control characters.");
  }
  const bytes = await file.arrayBuffer();
  const decoded = decodeCabinetIrWave(bytes);
  const sha256 = await digestSha256(bytes);
  const record = {
    ...indexSummary({
      sha256,
      byteLength: bytes.byteLength,
      fileName: safeFileName(file.name),
      channels: decoded.channels,
      sampleRate: decoded.sampleRate,
      frames: decoded.frames,
      bitsPerSample: decoded.bitsPerSample,
      importedAt: Date.now(),
      provenance: provenance.trim(),
    }),
    bytes,
  };
  const saved = await transactionResult([ASSET_STORE, INDEX_STORE], "readwrite",
    (transaction, setResult, fail) => {
      const assetStore = transaction.objectStore(ASSET_STORE);
      const indexStore = transaction.objectStore(INDEX_STORE);
      const request = indexStore.getAll();
      request.onsuccess = () => {
        const records = request.result;
        if (!Array.isArray(records) || records.some((item) => !validIndexRecord(item))) {
          fail(new Error("The Cabinet IR index is invalid; no data was changed."));
          return;
        }
        const previous = records.find((item) => item.sha256 === sha256);
        const storedBytes = records.reduce((total, item) => total + item.byteLength, 0);
        if (!previous && (records.length >= MAX_ASSETS ||
            storedBytes + bytes.byteLength > MAX_TOTAL_BYTES)) {
          fail(new Error(`The local library limit is ${MAX_ASSETS} Cabinet IRs or ${MAX_TOTAL_BYTES / (1024 * 1024)} MiB total.`));
          return;
        }
        const savedRecord = previous
          ? {
            ...record,
            fileName: previous.fileName,
            importedAt: previous.importedAt,
            provenance: previous.provenance,
          }
          : record;
        assetStore.put(savedRecord);
        indexStore.put(indexSummary(savedRecord));
        setResult(indexSummary(savedRecord));
      };
      request.onerror = () => fail(
        request.error ?? new Error("Could not inspect the Cabinet IR index."),
      );
    });
  return saved;
}

async function listAssets() {
  const records = await readAll(INDEX_STORE);
  if (!Array.isArray(records)) throw new Error("The Cabinet IR index is invalid.");
  return records.filter(validIndexRecord).sort((left, right) =>
    right.importedAt - left.importedAt || left.sha256.localeCompare(right.sha256));
}

async function refresh() {
  const records = await readAll(INDEX_STORE);
  if (!Array.isArray(records)) throw new Error("The Cabinet IR index is invalid.");
  let verified = 0;
  let unavailable = 0;
  for (const summary of records) {
    if (!validIndexRecord(summary)) {
      unavailable += 1;
      continue;
    }
    try {
      const record = await readOne(ASSET_STORE, summary.sha256);
      if (!record || !validIndexRecord(record) ||
          record.byteLength !== summary.byteLength ||
          !(record.bytes instanceof ArrayBuffer) ||
          record.bytes.byteLength !== summary.byteLength ||
          await digestSha256(record.bytes) !== summary.sha256) {
        unavailable += 1;
        continue;
      }
      const decodedRecord = await decodeAndVerifyRecord(record);
      const actualSummary = indexSummary(record);
      if (decodedRecord.channels !== summary.channels ||
          decodedRecord.sampleRate !== summary.sampleRate ||
          decodedRecord.frames !== summary.frames ||
          decodedRecord.bitsPerSample !== summary.bitsPerSample ||
          Object.keys(actualSummary).some((key) => actualSummary[key] !== summary[key])) {
        unavailable += 1;
        continue;
      }
      verified += 1;
    } catch {
      unavailable += 1;
    }
  }
  return { total: records.length, verified, unavailable };
}

function saveActive(sha256) {
  return transactionResult([SETTINGS_STORE], "readwrite",
    (transaction, setResult, fail) => {
      const request = transaction.objectStore(SETTINGS_STORE).put({
        key: ACTIVE_SETTING_KEY,
        sha256,
        updatedAt: Date.now(),
      });
      request.onsuccess = () => setResult(sha256);
      request.onerror = () => fail(
        request.error ?? new Error("Could not persist the active Cabinet IR selection."),
      );
    });
}

function loadIntoApp(file, sha256) {
  const requestId = `cabinet-ir-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => finish(
      new Error("The app did not confirm loading the Cabinet IR from its local library.")), 15000);
    const finish = (error, value = null) => {
      clearTimeout(timeout);
      window.removeEventListener(LOAD_RESULT_EVENT, onResult);
      if (error) reject(error);
      else resolve(value);
    };
    const onResult = (event) => {
      if (event.detail?.requestId !== requestId) return;
      if (event.detail.ok) finish(null, event.detail);
      else finish(new Error(event.detail.message || "The app rejected this Cabinet IR."));
    };
    window.addEventListener(LOAD_RESULT_EVENT, onResult);
    window.dispatchEvent(new CustomEvent(LOAD_EVENT, {
      detail: { requestId, file, sha256 },
    }));
  });
}

async function loadAsset(sha256) {
  if (!/^[0-9a-f]{64}$/u.test(sha256)) {
    throw new Error("Choose a valid Cabinet IR library entry.");
  }
  const [summary, record] = await Promise.all([
    readOne(INDEX_STORE, sha256), readOne(ASSET_STORE, sha256),
  ]);
  if (!summary || !validIndexRecord(summary) || !record ||
      !validIndexRecord(record) || record.sha256 !== summary.sha256 ||
      record.byteLength !== summary.byteLength) {
    throw new Error("The selected Cabinet IR library file is missing or incomplete.");
  }
  await decodeAndVerifyRecord(record);
  const actualSummary = indexSummary(record);
  if (Object.keys(actualSummary).some((key) => actualSummary[key] !== summary[key])) {
    throw new Error("The Cabinet IR index metadata does not match its saved WAV file.");
  }
  const file = new File([record.bytes], record.fileName, { type: "audio/wav" });
  await loadIntoApp(file, record.sha256);
  await saveActive(record.sha256);
  return summary;
}

async function getActive() {
  const record = await readOne(SETTINGS_STORE, ACTIVE_SETTING_KEY);
  return objectRecord(record) && /^[0-9a-f]{64}$/u.test(record.sha256)
    ? record.sha256
    : null;
}

async function restoreActive() {
  const sha256 = await getActive();
  if (!sha256) return null;
  return loadAsset(sha256);
}

async function forgetAsset(sha256) {
  if (!/^[0-9a-f]{64}$/u.test(sha256)) {
    throw new Error("Choose a valid Cabinet IR library entry to forget.");
  }
  return transactionResult([ASSET_STORE, INDEX_STORE, SETTINGS_STORE], "readwrite",
    (transaction, setResult, fail) => {
      const assetStore = transaction.objectStore(ASSET_STORE);
      const indexStore = transaction.objectStore(INDEX_STORE);
      const settingsStore = transaction.objectStore(SETTINGS_STORE);
      assetStore.delete(sha256);
      indexStore.delete(sha256);
      const activeRequest = settingsStore.get(ACTIVE_SETTING_KEY);
      activeRequest.onsuccess = () => {
        if (activeRequest.result?.sha256 === sha256) {
          settingsStore.delete(ACTIVE_SETTING_KEY);
        }
        setResult(sha256);
      };
      activeRequest.onerror = () => fail(
        activeRequest.error ?? new Error("Could not update the active Cabinet IR setting."),
      );
    });
}

function setStatus(message) {
  const status = document.querySelector("#cabinet-ir-library-status");
  if (status) status.textContent = message;
}

function fileSizeLabel(bytes) {
  return `${(bytes / (1024 * 1024)).toFixed(2)} MiB`;
}

async function refreshControls(selectedSha256 = null) {
  const select = document.querySelector("#cabinet-ir-library-select");
  const loadButton = document.querySelector("#cabinet-ir-library-load");
  const forgetButton = document.querySelector("#cabinet-ir-library-forget");
  if (!select) return;
  const records = await listAssets();
  select.replaceChildren();
  const placeholder = document.createElement("option");
  placeholder.value = "";
  placeholder.textContent = records.length ? "Choose a saved Cabinet IR" : "No saved Cabinet IRs";
  select.append(placeholder);
  for (const record of records) {
    const option = document.createElement("option");
    option.value = record.sha256;
    option.textContent = `${record.fileName} · ${record.channels === 1 ? "mono" : "stereo"} · ${record.sampleRate} Hz · ${fileSizeLabel(record.byteLength)}`;
    select.append(option);
  }
  if (selectedSha256 && records.some((record) => record.sha256 === selectedSha256)) {
    select.value = selectedSha256;
  }
  select.disabled = records.length === 0;
  if (loadButton) loadButton.disabled = !select.value;
  if (forgetButton) forgetButton.disabled = !select.value;
}

function bindControls() {
  const fileInput = document.querySelector("#cabinet-ir-library-file");
  const provenanceInput = document.querySelector("#cabinet-ir-library-provenance");
  const importButton = document.querySelector("#cabinet-ir-library-import");
  const refreshButton = document.querySelector("#cabinet-ir-library-refresh");
  const select = document.querySelector("#cabinet-ir-library-select");
  const loadButton = document.querySelector("#cabinet-ir-library-load");
  const forgetButton = document.querySelector("#cabinet-ir-library-forget");
  if (!fileInput || !provenanceInput || !importButton || !refreshButton ||
      !select || !loadButton || !forgetButton) return;

  fileInput.disabled = false;
  importButton.disabled = false;
  refreshButton.disabled = false;
  importButton.addEventListener("click", async () => {
    const file = fileInput.files?.[0];
    if (!file) {
      setStatus("Choose a local Cabinet IR WAV to save in this browser.");
      return;
    }
    importButton.disabled = true;
    setStatus("Validating, hashing, and saving the Cabinet IR locally…");
    try {
      const record = await importFile(file, provenanceInput.value.trim());
      await refreshControls(record.sha256);
      setStatus(`${record.fileName} saved locally by SHA-256 ${record.sha256}. The active sound is unchanged.`);
      fileInput.value = "";
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Could not save this Cabinet IR.");
    } finally {
      importButton.disabled = false;
    }
  });
  refreshButton.addEventListener("click", async () => {
    refreshButton.disabled = true;
    setStatus("Checking each saved Cabinet IR hash and WAV header…");
    try {
      const report = await refresh();
      await refreshControls(select.value);
      setStatus(`${report.verified}/${report.total} saved Cabinet IRs verified by SHA-256; ${report.unavailable} unavailable or invalid. No files were changed.`);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Could not refresh the Cabinet IR library.");
    } finally {
      refreshButton.disabled = false;
    }
  });
  select.addEventListener("change", () => {
    loadButton.disabled = !select.value;
    forgetButton.disabled = !select.value;
  });
  loadButton.addEventListener("click", async () => {
    if (!select.value) return;
    loadButton.disabled = true;
    setStatus("Verifying and preparing the selected Cabinet IR; playback must be stopped…");
    try {
      const record = await loadAsset(select.value);
      setStatus(`${record.fileName} loaded and saved as the active local Cabinet IR. Preset/effect bypass state is unchanged.`);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Could not load this Cabinet IR.");
    } finally {
      loadButton.disabled = !select.value;
    }
  });
  forgetButton.addEventListener("click", async () => {
    if (!select.value) return;
    const sha256 = select.value;
    forgetButton.disabled = true;
    setStatus("Removing the selected Cabinet IR from this browser library…");
    try {
      await forgetAsset(sha256);
      await refreshControls();
      setStatus("Cabinet IR forgotten from this browser library. The sound already loaded in memory is unchanged.");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Could not forget this Cabinet IR.");
    } finally {
      forgetButton.disabled = !select.value;
    }
  });
}

async function initialize() {
  try {
    database = await openDatabase();
    bindControls();
    await refreshControls();
    const active = await getActive();
    if (active) {
      const select = document.querySelector("#cabinet-ir-library-select");
      if (select) select.value = active;
      if (document.querySelector("#cabinet-ir-file") &&
          !new URLSearchParams(location.search).has("selftest")) {
        await new Promise((resolve) => setTimeout(resolve, 0));
        try {
          const record = await restoreActive();
          setStatus(`${record.fileName} restored from the browser-local Cabinet IR library by exact SHA-256.`);
        } catch (error) {
          setStatus(error instanceof Error
            ? `Saved active Cabinet IR could not be restored: ${error.message}`
            : "Saved active Cabinet IR could not be restored.");
        }
      } else {
        setStatus("Local Cabinet IR library ready; a saved active selection is available to restore.");
      }
    } else {
      setStatus("Local Cabinet IR library ready; files and notes stay in this browser.");
    }
    return { available: true, error: "" };
  } catch (error) {
    storageError = error instanceof Error ? error.message : String(error);
    setStatus(`Local Cabinet IR library unavailable: ${storageError}`);
    return { available: false, error: storageError };
  }
}

const ready = initialize();
globalThis.multifxCabinetIrLibraryReady = ready;
globalThis.multifxCabinetIrLibrary = {
  ready,
  importFile: async (...args) => {
    const state = await ready;
    if (!state.available) throw new Error(state.error || storageError || "Cabinet IR storage is unavailable.");
    return importFile(...args);
  },
  list: async () => {
    const state = await ready;
    if (!state.available) throw new Error(state.error || storageError || "Cabinet IR storage is unavailable.");
    return listAssets();
  },
  refresh: async () => {
    const state = await ready;
    if (!state.available) throw new Error(state.error || storageError || "Cabinet IR storage is unavailable.");
    return refresh();
  },
  load: async (sha256) => {
    const state = await ready;
    if (!state.available) throw new Error(state.error || storageError || "Cabinet IR storage is unavailable.");
    return loadAsset(sha256);
  },
  active: async () => {
    const state = await ready;
    if (!state.available) throw new Error(state.error || storageError || "Cabinet IR storage is unavailable.");
    return getActive();
  },
  restoreActive: async () => {
    const state = await ready;
    if (!state.available) throw new Error(state.error || storageError || "Cabinet IR storage is unavailable.");
    return restoreActive();
  },
  forget: async (sha256) => {
    const state = await ready;
    if (!state.available) throw new Error(state.error || storageError || "Cabinet IR storage is unavailable.");
    return forgetAsset(sha256);
  },
};
