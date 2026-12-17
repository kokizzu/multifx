const DATABASE_NAME = "multifx-browser-preset-library";
const DATABASE_VERSION = 1;
const STORE_NAME = "presets";
const INDEX_STORE_NAME = "preset_index";
const MAX_PRESETS = 16;
const MAX_PRESET_BYTES = 1024 * 1024;
const PRESET_LOADED_EVENT = "multifx-browser-preset-loaded";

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

function supportedLoadedPreset(value) {
  if (!objectRecord(value) || value.format !== "multifx.preset" ||
      ![2, 3].includes(value.schema_version) || typeof value.id !== "string" ||
      typeof value.name !== "string" || !Array.isArray(value.assets) ||
      value.assets.length !== 0 || !Array.isArray(value.controllers) ||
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
        Number.isSafeInteger(record.updatedAt));
    };
    request.onerror = () => reject(request.error ?? new Error("Could not read the local preset list."));
    transaction.oncomplete = () => resolve(records);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not read the local preset list."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Local preset reading was cancelled."));
  });
}

function addRecord(database, record) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(
      [STORE_NAME, INDEX_STORE_NAME], "readwrite",
    );
    const store = transaction.objectStore(INDEX_STORE_NAME);
    let failure = null;
    const countRequest = store.count();
    countRequest.onsuccess = () => {
      if (countRequest.result >= MAX_PRESETS) {
        failure = new Error(`The local preset library limit is ${MAX_PRESETS} presets.`);
        transaction.abort();
        return;
      }
      const presetRequest = transaction.objectStore(STORE_NAME).add(record);
      presetRequest.onerror = () => {
        failure = presetRequest.error ?? new Error("Could not save this local preset.");
      };
      const indexRequest = store.add({
        id: record.id,
        name: record.name,
        updatedAt: record.updatedAt,
      });
      indexRequest.onerror = () => {
        failure = indexRequest.error ?? new Error("Could not index this local preset.");
      };
    };
    countRequest.onerror = () => {
      failure = countRequest.error ?? new Error("Could not check the local preset limit.");
      transaction.abort();
    };
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(failure ?? transaction.error ?? new Error("Could not save this local preset."));
    transaction.onabort = () => reject(failure ?? transaction.error ?? new Error("Local preset saving was cancelled."));
  });
}

function removeRecord(database, id) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(
      [STORE_NAME, INDEX_STORE_NAME], "readwrite",
    );
    transaction.objectStore(STORE_NAME).delete(id);
    transaction.objectStore(INDEX_STORE_NAME).delete(id);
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

function canonicalRecordSize(name, preset) {
  return utf8Bytes(JSON.stringify({ name, preset }));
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
  const status = document.querySelector("#preset-library-status");
  const fileInput = document.querySelector("#browser-preset-file");
  const importStatus = document.querySelector("#browser-preset-status");
  if (!nameInput || !saveButton || !presetSelect || !openButton ||
      !deleteButton || !status || !fileInput) return false;

  let database;
  let records = [];
  let loadedPreset = null;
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
      option.textContent = record.name;
      presetSelect.append(option);
    }
    presetSelect.disabled = records.length === 0;
    openButton.disabled = true;
    deleteButton.disabled = true;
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

  try {
    database = await openDatabase();
    await renderRecords();
    storageReady = true;
    saveButton.disabled = !loadedPreset;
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
    const selected = records.some((record) => record.id === presetSelect.value);
    openButton.disabled = !selected;
    deleteButton.disabled = !selected;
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
    };
    if (canonicalRecordSize(name, record.preset) > MAX_PRESET_BYTES) {
      status.textContent = "Preset data exceeds the 1 MiB local library limit.";
      return;
    }
    saveButton.disabled = true;
    try {
      await addRecord(database, record);
      await renderRecords();
      presetSelect.value = record.id;
      presetSelect.dispatchEvent(new Event("change"));
      status.textContent = "Preset saved in this browser only.";
    } catch (error) {
      status.textContent = error instanceof Error
        ? error.message
        : "Could not save this preset in the browser.";
    } finally {
      saveButton.disabled = !loadedPreset;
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
      if (!record || record.id !== item.id || !validLocalName(record.name) ||
          !objectRecord(record.preset) ||
          !supportedLoadedPreset(record.preset) ||
          canonicalRecordSize(record.name, record.preset) > MAX_PRESET_BYTES) {
        throw new Error("The selected library entry is incomplete.");
      }
      await awaitPresetImporter(record.preset, fileInput, importStatus);
      status.textContent = "Preset opened for review. Choose a scene and explicitly apply it to audio.";
    } catch (error) {
      status.textContent = error instanceof Error
        ? `Could not open the saved preset: ${error.message}`
        : "Could not open the saved preset.";
    } finally {
      openButton.disabled = !records.some((item) => item.id === presetSelect.value);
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
