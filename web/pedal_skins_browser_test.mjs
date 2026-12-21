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
  if (row.dataset.pedalSkin !== "custom" ||
      !getComputedStyle(row).backgroundImage.includes("blob:") ||
      preview.hidden || !preview.src.startsWith("blob:")) {
    throw new Error("The imported local skin was not applied to the selected processor row and preview.");
  }
}

async function runPedalSkinBrowserTest() {
  try {
  const status = document.querySelector("#pedal-skin-status");
  const effectSelect = document.querySelector("#pedal-skin-effect");
  const fileInput = document.querySelector("#pedal-skin-file");
  const applyButton = document.querySelector("#pedal-skin-apply");
  const clearButton = document.querySelector("#pedal-skin-clear");
  const preview = document.querySelector("#pedal-skin-preview");
  const row = document.querySelector('#effects-list .effect-row input[data-effect="5"]')?.closest(".effect-row");
  if (!status || !effectSelect || !fileInput || !applyButton || !clearButton || !preview || !row) {
    throw new Error("The pedal skin test page is missing a production control.");
  }

  await waitFor(() => !status.textContent.includes("Loading local pedal skins"),
    "local skin storage startup");
  const phaseKey = "multifx-pedal-skin-browser-test-phase-v1";
  if (sessionStorage.getItem(phaseKey) !== "restored") {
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
    if (window.__pedalSkinAudioContextCalls !== 0) {
      throw new Error("Importing a visual skin created an AudioContext.");
    }
    sessionStorage.setItem(phaseKey, "restored");
    location.reload();
    return;
  }

  await waitFor(() => status.textContent.startsWith("Loaded 1 local pedal skin"),
    "skin restoration after page reload");
  effectSelect.value = "5";
  effectSelect.dispatchEvent(new Event("change", { bubbles: true }));
  assertSkinVisible(row, preview);
  await waitFor(() => preview.complete && preview.naturalWidth === 32,
    "restored local preview");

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
      !preview.hidden || fallbackStyle.backgroundImage !== "none" ||
      fallbackStyle.backgroundColor !== "rgb(17, 24, 33)") {
    throw new Error("Clearing the skin left its visual layer or preview active.");
  }
  if (window.__pedalSkinAudioContextCalls !== 0) {
    throw new Error("The pedal skin browser flow created an AudioContext.");
  }
  sessionStorage.removeItem(phaseKey);
  result.dataset.status = "passed";
  result.textContent = JSON.stringify({
    status: "passed",
    persistedAfterReload: true,
    oversizedRejectedBeforeDecode: true,
    invalidReplacementKeptLastGoodSkin: true,
    explicitClear: true,
    audioContextCreates: window.__pedalSkinAudioContextCalls,
  });
  document.title = "PASS · TabletFX pedal skins";
} catch (error) {
  result.dataset.status = "failed";
  result.textContent = error?.stack ?? String(error);
  document.title = "FAIL · TabletFX pedal skins";
}
}

void runPedalSkinBrowserTest();
