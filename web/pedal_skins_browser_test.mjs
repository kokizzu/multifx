const result = document.querySelector("#browser-test-result");
const waitFor = async (predicate, description) => {
  const deadline = performance.now() + 5000;
  while (performance.now() < deadline) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 20));
  }
  throw new Error(`Timed out waiting for ${description}.`);
};

async function makePng(width, height, name) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d");
  context.fillStyle = "#18a37b";
  context.fillRect(0, 0, width, height);
  const blob = await new Promise((resolve, reject) => {
    canvas.toBlob((value) => value ? resolve(value) : reject(new Error("Could not create PNG fixture.")), "image/png");
  });
  return new File([blob], name, { type: "image/png" });
}

function selectLocalFile(input, file) {
  const transfer = new DataTransfer();
  transfer.items.add(file);
  input.files = transfer.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

function assertSkinVisible(row, preview) {
  const rowStage = row.querySelector(".pedal-skin-row-stage");
  if (row.dataset.pedalSkin !== "custom" ||
      !getComputedStyle(row).backgroundImage.includes("blob:") ||
      !rowStage || rowStage.querySelectorAll('[data-skin-control-index]').length === 0 ||
      preview.parentElement?.hidden || !preview.src.startsWith("blob:")) {
    throw new Error("The imported local skin was not applied to the selected processor row and preview.");
  }
}

async function removeStoredGeometry(effectId) {
  const database = await new Promise((resolve, reject) => {
    const request = indexedDB.open("multifx.user-pedal-skins.v1", 1);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("Could not open skin test storage."));
  });
  try {
    await new Promise((resolve, reject) => {
      const transaction = database.transaction("skins", "readwrite");
      const store = transaction.objectStore("skins");
      transaction.oncomplete = resolve;
      transaction.onerror = () => reject(transaction.error ?? new Error("Could not update the legacy skin fixture."));
      transaction.onabort = () => reject(transaction.error ?? new Error("Legacy skin fixture update was aborted."));
      const request = store.get(effectId);
      request.onerror = () => transaction.abort();
      request.onsuccess = () => {
        const record = request.result;
        if (!record) {
          transaction.abort();
          return;
        }
        delete record.geometry;
        store.put(record);
      };
    });
  } finally {
    database.close();
  }
}

async function runPedalSkinBrowserTest() {
  try {
  const status = document.querySelector("#pedal-skin-status");
  const effectSelect = document.querySelector("#pedal-skin-effect");
  const fileInput = document.querySelector("#pedal-skin-file");
  const applyButton = document.querySelector("#pedal-skin-apply");
  const clearButton = document.querySelector("#pedal-skin-clear");
  const geometryInput = document.querySelector("#pedal-skin-geometry");
  const geometryResetButton = document.querySelector("#pedal-skin-geometry-reset");
  const preview = document.querySelector("#pedal-skin-preview");
  const previewStage = document.querySelector("#pedal-skin-preview-stage");
  const previewOverlays = document.querySelector("#pedal-skin-preview-overlays");
  const row = document.querySelector('#effects-list .effect-row input[data-effect="5"]')?.closest(".effect-row");
  if (!status || !effectSelect || !fileInput || !applyButton || !clearButton ||
      !geometryInput || !geometryResetButton || !preview || !previewStage ||
      !previewOverlays || !row) {
    throw new Error("The pedal skin test page is missing a production control.");
  }

  await waitFor(() => !status.textContent.includes("Loading local pedal skins"),
    "local skin storage startup");
  const phaseKey = "multifx-pedal-skin-browser-test-phase-v1";
  const phase = sessionStorage.getItem(phaseKey);
  if (!phase) {
    if (!effectSelect.querySelector('optgroup[label="Drive & fuzz"]')) {
      throw new Error("The skin picker did not group processors by their category.");
    }
    effectSelect.value = "5";
    effectSelect.dispatchEvent(new Event("change", { bubbles: true }));
    selectLocalFile(fileInput, await makePng(32, 24, "local-face.png"));
    if (applyButton.disabled) throw new Error("A valid local file did not enable Apply.");
    applyButton.click();
    await waitFor(() => status.textContent.startsWith("Saved local-face.png"),
      "local skin validation and IndexedDB save");
    assertSkinVisible(row, preview);
    await waitFor(() => preview.complete && preview.naturalWidth === 32,
      "safe image decode and visible preview");
    if (previewStage.hidden || Math.abs(previewStage.clientWidth / previewStage.clientHeight - 32 / 24) > 0.02 ||
        previewOverlays.querySelectorAll('[data-skin-control-index]').length !== 3 ||
        !previewOverlays.querySelector('[data-skin-marker="led"]') ||
        previewOverlays.querySelector('[data-skin-faceplate="true"]')?.style.width !== "100%" ||
        row.querySelector(".pedal-skin-row-stage")?.querySelectorAll('[data-skin-control-index]').length !== 3) {
      throw new Error("The default faceplate, three normalized controls, or LED geometry is missing.");
    }
    const originalPreviewUrl = preview.src;
    const originalRowUrl = row.style.getPropertyValue("--pedal-skin-image");
    const customGeometry = {
      version: 1,
      faceplate: { x: 10, y: 5, width: 80, height: 90 },
      controls: [
        { x: 20, y: 30, diameter: 10 },
        { x: 50, y: 50, diameter: 12 },
      ],
      led: { x: 80, y: 20, diameter: 6 },
    };
    geometryInput.value = JSON.stringify({
      ...customGeometry,
      faceplate: { ...customGeometry.faceplate, x: -1 },
    });
    geometryInput.dispatchEvent(new Event("input", { bubbles: true }));
    selectLocalFile(fileInput, await makePng(40, 30, "replacement-face.png"));
    applyButton.click();
    await waitFor(() => status.dataset.state === "error" && status.textContent.includes("Faceplate"),
      "out-of-range normalized-geometry rejection");
    if (preview.src !== originalPreviewUrl ||
        row.style.getPropertyValue("--pedal-skin-image") !== originalRowUrl) {
      throw new Error("Invalid geometry displaced the last-good local skin.");
    }

    geometryInput.value = JSON.stringify(customGeometry);
    geometryInput.dispatchEvent(new Event("input", { bubbles: true }));
    applyButton.click();
    await waitFor(() => status.textContent.startsWith("Saved replacement-face.png"),
      "valid normalized geometry replacement");
    await waitFor(() => preview.complete && preview.naturalWidth === 40,
      "replacement faceplate decode");
    const firstControl = previewOverlays.querySelector('[data-skin-control-index="0"]');
    const led = previewOverlays.querySelector('[data-skin-marker="led"]');
    if (firstControl?.style.left !== "26%" || firstControl.style.top !== "32%" ||
        firstControl.style.width !== "8%" || led?.style.left !== "74%" ||
        led.style.top !== "23%" || led.style.width !== "4.8%" ||
        row.querySelector('.pedal-skin-row-stage [data-skin-control-index="0"]')?.style.left !== "26%" ||
        row.querySelector('.pedal-skin-row-stage [data-skin-marker="led"]')?.style.top !== "23%" ||
        row.dataset.pedalSkinGeometryVersion !== "1") {
      throw new Error("Custom normalized controls or LED were not placed on the faceplate.");
    }
    if (window.__pedalSkinAudioGraphCalls !== 0) {
      throw new Error("Importing or positioning a visual skin touched the audio graph.");
    }
    sessionStorage.setItem(phaseKey, "custom-restored");
    location.reload();
    return;
  }

  if (phase === "custom-restored") {
  await waitFor(() => status.textContent.startsWith("Loaded 1 local pedal skin"),
    "skin restoration after page reload");
  effectSelect.value = "5";
  effectSelect.dispatchEvent(new Event("change", { bubbles: true }));
  assertSkinVisible(row, preview);
  await waitFor(() => preview.complete && preview.naturalWidth === 40,
    "restored local preview");
  const restoredGeometry = JSON.parse(geometryInput.value);
  if (restoredGeometry.faceplate.x !== 10 || restoredGeometry.faceplate.width !== 80 ||
      restoredGeometry.controls.length !== 2 ||
      previewOverlays.querySelector('[data-skin-control-index="0"]')?.style.left !== "26%" ||
      previewOverlays.querySelector('[data-skin-marker="led"]')?.style.top !== "23%" ||
      row.querySelector('.pedal-skin-row-stage [data-skin-control-index="0"]')?.style.left !== "26%") {
    throw new Error("Custom faceplate/control/LED layout did not persist across reload.");
  }

  geometryResetButton.click();
  if (JSON.parse(geometryInput.value).faceplate.width !== 100 ||
      previewOverlays.querySelectorAll('[data-skin-control-index]').length !== 3) {
    throw new Error("Reset did not restore the safe default faceplate geometry.");
  }
  applyButton.click();
  await waitFor(() => status.textContent.startsWith("Saved the faceplate layout"),
    "saving geometry without re-uploading the PNG");
  if (preview.naturalWidth !== 40 || row.dataset.pedalSkin !== "custom") {
    throw new Error("Saving layout alone replaced or removed the stored faceplate image.");
  }

  await removeStoredGeometry(5);
  sessionStorage.setItem(phaseKey, "legacy-default");
  location.reload();
  return;
  }

  if (phase !== "legacy-default") throw new Error(`Unknown pedal-skin test phase: ${phase}`);
  await waitFor(() => status.textContent.startsWith("Loaded 1 local pedal skin"),
    "legacy skin loading with the safe geometry default");
  effectSelect.value = "5";
  effectSelect.dispatchEvent(new Event("change", { bubbles: true }));
  assertSkinVisible(row, preview);
  const legacyGeometry = JSON.parse(geometryInput.value);
  if (legacyGeometry.faceplate.width !== 100 || legacyGeometry.controls.length !== 3 ||
      legacyGeometry.led.diameter !== 7 ||
      row.querySelectorAll('.pedal-skin-row-stage [data-skin-control-index]').length !== 3) {
    throw new Error("A stored skin without geometry did not load with the safe default layout.");
  }

  const decodeCallsBeforeOversizedDimensions = window.__pedalSkinDecodeCalls;
  selectLocalFile(fileInput, await makePng(513, 1, "too-wide.png"));
  applyButton.click();
  await waitFor(() => status.dataset.state === "error" && status.textContent.includes("dimensions exceed"),
    "oversized-dimension rejection");
  if (window.__pedalSkinDecodeCalls !== decodeCallsBeforeOversizedDimensions) {
    throw new Error("An over-dimension PNG reached the image decoder.");
  }
  assertSkinVisible(row, preview);

  selectLocalFile(fileInput, new File(["not a PNG"], "bad.png", { type: "image/png" }));
  applyButton.click();
  await waitFor(() => status.dataset.state === "error" && status.textContent.includes("truncated"),
    "malformed-image rejection");
  assertSkinVisible(row, preview);

  clearButton.click();
  await waitFor(() => status.textContent.startsWith("Cleared the local skin"),
    "explicit local-skin removal");
  const fallbackStyle = getComputedStyle(row);
  if (row.dataset.pedalSkin || row.style.getPropertyValue("--pedal-skin-image") ||
      !previewStage.hidden || fallbackStyle.backgroundImage !== "none" ||
      fallbackStyle.backgroundColor !== "rgb(17, 24, 33)" ||
      row.querySelector(".pedal-skin-row-stage")) {
    throw new Error("Clearing the skin left its visual layer or preview active.");
  }
  if (window.__pedalSkinAudioGraphCalls !== 0) {
    throw new Error("The pedal skin browser flow touched an audio graph or callback node.");
  }
  sessionStorage.removeItem(phaseKey);
  result.dataset.status = "passed";
  result.textContent = JSON.stringify({
    status: "passed",
    persistedAfterReload: true,
    legacyGeometryDefaulted: true,
    oversizedRejectedBeforeDecode: true,
    invalidReplacementKeptLastGoodSkin: true,
    normalizedGeometryPersistedAfterReload: true,
    layoutSaveDoesNotReuploadArtwork: true,
    explicitClear: true,
    audioGraphCreates: window.__pedalSkinAudioGraphCalls,
  });
  document.title = "PASS · TabletFX pedal skins";
} catch (error) {
  result.dataset.status = "failed";
  result.textContent = error?.stack ?? String(error);
  document.title = "FAIL · TabletFX pedal skins";
}
}

void runPedalSkinBrowserTest();
