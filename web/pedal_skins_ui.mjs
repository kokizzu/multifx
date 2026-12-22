import {
  assertPedalSkinCapacity,
  DEFAULT_PEDAL_SKIN_GEOMETRY,
  normalizePedalSkinGeometry,
  validatePedalSkinFile,
} from "/web/pedal_skins.mjs";

const DATABASE_NAME = "multifx.user-pedal-skins.v1";
const STORE_NAME = "skins";

function requestResult(request) {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("IndexedDB request failed."));
  });
}

function openDatabase(indexedDBFactory) {
  if (!indexedDBFactory || typeof indexedDBFactory.open !== "function") {
    return Promise.reject(new Error("Browser-local storage is unavailable for pedal skins."));
  }
  return new Promise((resolve, reject) => {
    const request = indexedDBFactory.open(DATABASE_NAME, 1);
    request.onupgradeneeded = () => {
      const database = request.result;
      if (!database.objectStoreNames.contains(STORE_NAME)) {
        database.createObjectStore(STORE_NAME, { keyPath: "effectId" });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("Could not open local pedal skin storage."));
    request.onblocked = () => reject(new Error("Another tab is blocking local pedal skin storage."));
  });
}

function listSkins(database) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(STORE_NAME, "readonly");
    let records = [];
    transaction.oncomplete = () => resolve(records);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not read local pedal skins."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Local pedal skin read was cancelled."));
    const request = transaction.objectStore(STORE_NAME).getAll();
    request.onsuccess = () => { records = Array.isArray(request.result) ? request.result : []; };
    request.onerror = () => reject(request.error ?? new Error("Could not list local pedal skins."));
  });
}

function putSkin(database, record) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(STORE_NAME, "readwrite");
    const store = transaction.objectStore(STORE_NAME);
    let capacityError = null;
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(capacityError ?? transaction.error ?? new Error("Could not save this pedal skin."));
    transaction.onabort = () => reject(capacityError ?? transaction.error ?? new Error("Pedal skin save was cancelled."));
    const request = store.getAll();
    request.onerror = () => reject(request.error ?? new Error("Could not check local pedal skin capacity."));
    request.onsuccess = () => {
      try {
        assertPedalSkinCapacity(request.result, record.effectId, record.byteLength);
        store.put(record);
      } catch (error) {
        capacityError = error;
        transaction.abort();
      }
    };
  });
}

function removeSkin(database, effectId) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(STORE_NAME, "readwrite");
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not clear this pedal skin."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Pedal skin removal was cancelled."));
    transaction.objectStore(STORE_NAME).delete(effectId);
  });
}

async function validateStoredRecord(record, createImageBitmapImpl) {
  if (!record || !Number.isInteger(record.effectId) ||
      typeof record.blob?.arrayBuffer !== "function" ||
      !Number.isInteger(record.byteLength) || record.blob.size !== record.byteLength) {
    throw new Error("Stored pedal skin metadata is invalid.");
  }
  const validated = await validatePedalSkinFile({
    name: record.name,
    size: record.blob.size,
    arrayBuffer: () => record.blob.arrayBuffer(),
  }, { createImageBitmapImpl });
  if (validated.width !== record.width || validated.height !== record.height) {
    throw new Error("Stored pedal skin dimensions do not match its image.");
  }
  const geometry = record.geometry === undefined
    ? normalizePedalSkinGeometry(DEFAULT_PEDAL_SKIN_GEOMETRY)
    : normalizePedalSkinGeometry(record.geometry);
  return { ...record, geometry, name: validated.name };
}

export async function mountPedalSkinUi(root, {
  indexedDBFactory = globalThis.indexedDB,
  urlApi = globalThis.URL,
  createImageBitmapImpl = globalThis.createImageBitmap,
} = {}) {
  const effectSelect = root.querySelector("#pedal-skin-effect");
  const fileInput = root.querySelector("#pedal-skin-file");
  const applyButton = root.querySelector("#pedal-skin-apply");
  const clearButton = root.querySelector("#pedal-skin-clear");
  const geometryInput = root.querySelector("#pedal-skin-geometry");
  const geometryResetButton = root.querySelector("#pedal-skin-geometry-reset");
  const status = root.querySelector("#pedal-skin-status");
  const preview = root.querySelector("#pedal-skin-preview");
  const previewStage = root.querySelector("#pedal-skin-preview-stage");
  const previewOverlays = root.querySelector("#pedal-skin-preview-overlays");
  const previewNote = root.querySelector("#pedal-skin-preview-note");
  const targetRows = Array.from(document.querySelectorAll("#effects-list .effect-row"))
    .map((row) => {
      const input = row.querySelector('input[type="checkbox"][data-effect]');
      const id = Number(input?.dataset.effect);
      const name = row.querySelector(".effect-name")?.textContent?.trim() ?? "";
      const category = row.querySelector(".effect-category-tag")?.textContent?.trim() ??
        row.dataset.category ?? "Effects";
      return input && Number.isInteger(id) && id >= 0 && name
        ? { id, name, category, row }
        : null;
    })
    .filter(Boolean);
  const targetsById = new Map(targetRows.map((target) => [target.id, target]));
  const storedIds = new Set();
  const skinsById = new Map();
  const objectUrls = new Map();
  let database = null;
  let destroyed = false;

  if (!effectSelect || !fileInput || !applyButton || !clearButton || !geometryInput ||
      !geometryResetButton || !status || !preview || !previewStage || !previewOverlays ||
      !previewNote || targetsById.size === 0) {
    throw new Error("The pedal skin controls or categorized effect rows are incomplete.");
  }

  const formatGeometry = (geometry) => JSON.stringify(geometry, null, 2);
  const parseGeometry = () => normalizePedalSkinGeometry(JSON.parse(geometryInput.value));
  geometryInput.value = formatGeometry(DEFAULT_PEDAL_SKIN_GEOMETRY);

  const setStatus = (message, kind = "ready") => {
    status.textContent = message;
    status.dataset.state = kind;
  };

  const selectedId = () => {
    const value = effectSelect.value;
    if (value === "") return null;
    const id = Number(value);
    return targetsById.has(id) ? id : null;
  };

  const updateButtons = () => {
    const id = selectedId();
    applyButton.disabled = id === null || (!fileInput.files?.[0] && !skinsById.has(id)) || !database;
    clearButton.disabled = id === null || !storedIds.has(id) || !database;
  };

  const revokeUrl = (effectId) => {
    const previous = objectUrls.get(effectId);
    if (previous) urlApi.revokeObjectURL(previous);
    objectUrls.delete(effectId);
  };

  const positionFaceplate = (image, geometry) => {
    const face = geometry.faceplate;
    image.style.left = `${face.x}%`;
    image.style.top = `${face.y}%`;
    image.style.width = `${face.width}%`;
    image.style.height = `${face.height}%`;
  };

  const buildGeometryMarkers = (overlays, geometry, { includeOutline = true } = {}) => {
    overlays.replaceChildren();
    const face = geometry.faceplate;
    if (includeOutline) {
      const outline = document.createElement("span");
      outline.className = "pedal-skin-faceplate-outline";
      outline.dataset.skinFaceplate = "true";
      outline.style.left = `${face.x}%`;
      outline.style.top = `${face.y}%`;
      outline.style.width = `${face.width}%`;
      outline.style.height = `${face.height}%`;
      overlays.append(outline);
    }
    const appendMarker = (kind, item, index) => {
      const marker = document.createElement("span");
      marker.className = `pedal-skin-marker pedal-skin-marker--${kind}`;
      marker.dataset.skinMarker = kind;
      if (index !== null) marker.dataset.skinControlIndex = String(index);
      marker.style.left = `${face.x + item.x * face.width / 100}%`;
      marker.style.top = `${face.y + item.y * face.height / 100}%`;
      marker.style.width = `${item.diameter * face.width / 100}%`;
      overlays.append(marker);
    };
    geometry.controls.forEach((control, index) => appendMarker("control", control, index));
    appendMarker("led", geometry.led, null);
  };

  const renderRowGeometry = (target, record, objectUrl) => {
    let rowStage = target.row.querySelector(".pedal-skin-row-stage");
    if (!rowStage) {
      rowStage = document.createElement("span");
      rowStage.className = "pedal-skin-row-stage";
      rowStage.setAttribute("aria-hidden", "true");
      const image = document.createElement("img");
      image.alt = "";
      const overlays = document.createElement("span");
      overlays.className = "pedal-skin-preview-overlays";
      rowStage.append(image, overlays);
      target.row.append(rowStage);
    }
    const ratio = record.width / record.height;
    const width = Math.min(88, 42 * ratio);
    const height = Math.min(42, 88 / ratio);
    rowStage.style.width = `${width}px`;
    rowStage.style.height = `${height}px`;
    rowStage.style.aspectRatio = `${record.width} / ${record.height}`;
    const image = rowStage.querySelector("img");
    const overlays = rowStage.querySelector(".pedal-skin-preview-overlays");
    image.src = objectUrl;
    positionFaceplate(image, record.geometry);
    buildGeometryMarkers(overlays, record.geometry, { includeOutline: false });
  };

  const applyVisual = (record) => {
    const target = targetsById.get(record.effectId);
    if (!target) return;
    revokeUrl(record.effectId);
    const objectUrl = urlApi.createObjectURL(record.blob);
    objectUrls.set(record.effectId, objectUrl);
    target.row.dataset.pedalSkin = "custom";
    target.row.style.setProperty("--pedal-skin-image", `url("${objectUrl}")`);
    target.row.dataset.pedalSkinGeometryVersion = String(record.geometry.version);
    renderRowGeometry(target, record, objectUrl);
    skinsById.set(record.effectId, record);
  };

  const renderGeometry = (record, geometry) => {
    previewStage.style.aspectRatio = `${record.width} / ${record.height}`;
    preview.src = objectUrls.get(record.effectId);
    preview.alt = `User-supplied pedal faceplate for ${targetsById.get(record.effectId).name}`;
    previewStage.hidden = false;
    positionFaceplate(preview, geometry);
    buildGeometryMarkers(previewOverlays, geometry);
  };

  const renderPreview = () => {
    const id = selectedId();
    const record = id === null ? null : skinsById.get(id);
    if (!record) {
      preview.removeAttribute("src");
      previewStage.hidden = true;
      previewOverlays.replaceChildren();
      preview.alt = "";
      previewNote.textContent = id === null
        ? "Choose an effect to preview its local skin."
        : storedIds.has(id)
          ? "This stored skin failed validation. Clear it before adding a replacement."
          : "No custom skin for this effect. The standard project style is used.";
      updateButtons();
      return;
    }
    let geometry = record.geometry;
    let draftIsValid = true;
    try {
      geometry = parseGeometry();
    } catch {
      draftIsValid = false;
    }
    renderGeometry(record, geometry);
    previewNote.textContent = draftIsValid
      ? `${record.name} · ${record.width} × ${record.height} · local faceplate layout`
      : `${record.name} · showing last saved layout; fix the invalid draft before applying.`;
    updateButtons();
  };

  const buildEffectOptions = () => {
    effectSelect.replaceChildren();
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = "Choose an effect";
    effectSelect.append(placeholder);
    const groups = new Map();
    for (const target of targetRows) {
      let group = groups.get(target.category);
      if (!group) {
        group = document.createElement("optgroup");
        group.label = target.category;
        groups.set(target.category, group);
        effectSelect.append(group);
      }
      const option = document.createElement("option");
      option.value = String(target.id);
      option.textContent = target.name;
      group.append(option);
    }
  };

  const onSelectionChange = () => {
    const id = selectedId();
    geometryInput.value = formatGeometry(id === null
      ? DEFAULT_PEDAL_SKIN_GEOMETRY
      : skinsById.get(id)?.geometry ?? DEFAULT_PEDAL_SKIN_GEOMETRY);
    renderPreview();
  };
  const onGeometryInput = () => renderPreview();
  const onGeometryReset = () => {
    geometryInput.value = formatGeometry(DEFAULT_PEDAL_SKIN_GEOMETRY);
    renderPreview();
  };
  const onFileChange = () => {
    const file = fileInput.files?.[0];
    if (file) setStatus(`Selected ${file.name} (${file.size} bytes); apply to save locally.`);
    else setStatus("Choose a local PNG no larger than 1 MiB.");
    updateButtons();
  };

  const onApply = async () => {
    const effectId = selectedId();
    const file = fileInput.files?.[0];
    const previous = effectId === null ? null : skinsById.get(effectId);
    if (effectId === null || (!file && !previous) || !database) return;
    applyButton.disabled = true;
    try {
      const geometry = parseGeometry();
      const validated = file
        ? await validatePedalSkinFile(file, { createImageBitmapImpl })
        : previous;
      const record = {
        effectId,
        blob: validated.blob,
        byteLength: validated.byteLength,
        geometry,
        height: validated.height,
        name: validated.name,
        width: validated.width,
      };
      await putSkin(database, record);
      storedIds.add(effectId);
      applyVisual(record);
      fileInput.value = "";
      geometryInput.value = formatGeometry(record.geometry);
      setStatus(file
        ? `Saved ${record.name} for ${targetsById.get(effectId).name}.`
        : `Saved the faceplate layout for ${targetsById.get(effectId).name}.`);
    } catch (error) {
      setStatus(error?.message ?? "Could not apply this pedal skin.", "error");
    } finally {
      renderPreview();
      updateButtons();
    }
  };

  const onClear = async () => {
    const effectId = selectedId();
    if (effectId === null || !database || !storedIds.has(effectId)) return;
    clearButton.disabled = true;
    try {
      await removeSkin(database, effectId);
      storedIds.delete(effectId);
      skinsById.delete(effectId);
      revokeUrl(effectId);
      const row = targetsById.get(effectId).row;
      delete row.dataset.pedalSkin;
      delete row.dataset.pedalSkinGeometryVersion;
      row.style.removeProperty("--pedal-skin-image");
      row.querySelector(".pedal-skin-row-stage")?.remove();
      setStatus(`Cleared the local skin for ${targetsById.get(effectId).name}.`);
    } catch (error) {
      setStatus(error?.message ?? "Could not clear this pedal skin.", "error");
    } finally {
      renderPreview();
    }
  };

  buildEffectOptions();
  effectSelect.addEventListener("change", onSelectionChange);
  fileInput.addEventListener("change", onFileChange);
  geometryInput.addEventListener("input", onGeometryInput);
  geometryResetButton.addEventListener("click", onGeometryReset);
  applyButton.addEventListener("click", onApply);
  clearButton.addEventListener("click", onClear);
  setStatus("Loading local pedal skins…", "loading");

  const ready = (async () => {
    try {
      database = await openDatabase(indexedDBFactory);
      const records = await listSkins(database);
      let invalidCount = 0;
      for (const record of records) {
        if (Number.isInteger(record?.effectId)) storedIds.add(record.effectId);
        try {
          const valid = await validateStoredRecord(record, createImageBitmapImpl);
          if (!targetsById.has(valid.effectId)) {
            invalidCount += 1;
            continue;
          }
          applyVisual(valid);
        } catch {
          invalidCount += 1;
        }
      }
      setStatus(invalidCount
        ? `Loaded local skins; ${invalidCount} invalid or unmatched record(s) were ignored.`
        : records.length
          ? `Loaded ${records.length} local pedal skin(s).`
          : "No local pedal skins saved.");
      renderPreview();
    } catch (error) {
      setStatus(error?.message ?? "Local pedal skin storage is unavailable.", "error");
    }
    updateButtons();
    return { ok: Boolean(database), count: skinsById.size };
  })();

  const destroy = () => {
    if (destroyed) return;
    destroyed = true;
    effectSelect.removeEventListener("change", onSelectionChange);
    fileInput.removeEventListener("change", onFileChange);
    applyButton.removeEventListener("click", onApply);
    clearButton.removeEventListener("click", onClear);
    geometryInput.removeEventListener("input", onGeometryInput);
    geometryResetButton.removeEventListener("click", onGeometryReset);
    for (const effectId of objectUrls.keys()) revokeUrl(effectId);
    database?.close();
  };

  return { ready, destroy };
}

const root = document.querySelector("[data-pedal-skin-ui]");
if (root) void mountPedalSkinUi(root);
