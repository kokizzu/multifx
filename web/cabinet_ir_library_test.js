const DATABASE_NAME = "multifx-browser-cabinet-ir-library";
const TEST_RELOAD_KEY = "multifx-cabinet-ir-library-reload-test-v1";
const result = document.querySelector("#browser-test-result");
const MODEL_HASH_TWO = "2".repeat(64);
const MODEL_HASH_THREE = "3".repeat(64);

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function waitFor(predicate, timeoutMs = 5000) {
  const startedAt = performance.now();
  const callSite = new Error().stack?.split("\n").slice(2, 4).join("\n") ?? "unknown caller";
  return new Promise((resolve, reject) => {
    const poll = () => {
      if (predicate()) {
        resolve();
        return;
      }
      if (performance.now() - startedAt > timeoutMs) {
        reject(new Error(`Timed out waiting for Cabinet IR library UI.\n${callSite}`));
        return;
      }
      setTimeout(poll, 5);
    };
    poll();
  });
}

function createWav(frames = 256, seed = 0) {
  const channels = 1;
  const sampleRate = 8000;
  const bitsPerSample = 16;
  const dataBytes = frames * channels * (bitsPerSample / 8);
  const bytes = new Uint8Array(44 + dataBytes);
  const view = new DataView(bytes.buffer);
  const ascii = (offset, value) => {
    for (let index = 0; index < value.length; index += 1) {
      bytes[offset + index] = value.charCodeAt(index);
    }
  };
  ascii(0, "RIFF");
  view.setUint32(4, 36 + dataBytes, true);
  ascii(8, "WAVE");
  ascii(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, channels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * channels * 2, true);
  view.setUint16(32, channels * 2, true);
  view.setUint16(34, bitsPerSample, true);
  ascii(36, "data");
  view.setUint32(40, dataBytes, true);
  for (let frame = 0; frame < frames; frame += 1) {
    view.setInt16(44 + frame * 2, Math.round(
      Math.sin((frame + seed) * 0.12) * 10000,
    ), true);
  }
  return bytes;
}

function openDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE_NAME, 1);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("Could not inspect the Cabinet IR test library."));
  });
}

async function readRecord(storeName, key) {
  const database = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(storeName, "readonly");
    const request = transaction.objectStore(storeName).get(key);
    request.onsuccess = () => resolve(request.result ?? null);
    request.onerror = () => reject(request.error ?? new Error(`Could not read ${storeName}.`));
    transaction.oncomplete = () => database.close();
    transaction.onabort = () => database.close();
  });
}

async function corruptAsset(sha256) {
  const database = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction("assets", "readwrite");
    const store = transaction.objectStore("assets");
    const request = store.get(sha256);
    request.onsuccess = () => {
      const record = request.result;
      if (!record || !(record.bytes instanceof ArrayBuffer)) {
        transaction.abort();
        return;
      }
      const bytes = new Uint8Array(record.bytes.slice(0));
      bytes[44] ^= 1;
      record.bytes = bytes.buffer;
      store.put(record);
    };
    request.onerror = () => transaction.abort();
    transaction.oncomplete = () => { database.close(); resolve(); };
    transaction.onerror = () => { database.close(); reject(transaction.error); };
    transaction.onabort = () => { database.close(); reject(transaction.error ?? new Error("Could not alter the integrity fixture.")); };
  });
}

async function corruptIndexMetadata(sha256) {
  const database = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction("asset_index", "readwrite");
    const store = transaction.objectStore("asset_index");
    const request = store.get(sha256);
    request.onsuccess = () => {
      const record = request.result;
      if (!record) {
        transaction.abort();
        return;
      }
      record.channels = 2;
      store.put(record);
    };
    request.onerror = () => transaction.abort();
    transaction.oncomplete = () => { database.close(); resolve(); };
    transaction.onerror = () => { database.close(); reject(transaction.error); };
    transaction.onabort = () => { database.close(); reject(transaction.error ?? new Error("Could not alter the index metadata fixture.")); };
  });
}

async function runAfterReload(api, expectedHash) {
  await api.ready;
  await waitFor(() => document.querySelector("#cabinet-ir-library-status")
    .textContent.includes("restored from the browser-local"));
  const active = await api.active();
  assert(active === expectedHash, "the exact active Cabinet IR hash must survive a page reload");
  assert(window.__cabinetIrLibraryLoadRequests.length === 1 &&
      window.__cabinetIrLibraryLoadRequests[0].sha256 === expectedHash,
    "startup must restore the saved content-addressed IR exactly once");
  assert(await api.isLocked() === true && await api.isBypassed() === true &&
      document.querySelector("#cabinet-ir-library-lock").checked &&
      document.querySelector("#cabinet-ir-library-bypassed").checked &&
      !document.querySelector('[data-effect="100"]').checked,
    "the locked selection and bypassed Cabinet IR state must survive reload");
  window.dispatchEvent(new CustomEvent("multifx-browser-nam-model-loaded", {
    detail: { sha256: MODEL_HASH_THREE },
  }));
  await new Promise((resolve) => setTimeout(resolve, 25));
  assert(window.__cabinetIrLibraryLoadRequests.length === 1 &&
      await api.active() === expectedHash,
    "a persisted lock must suppress an otherwise valid NAM recommendation");
  assert(window.__cabinetIrLibraryNetworkCalls === 0,
    "Cabinet IR library restore must not make network requests");
  const persisted = await readRecord("assets", expectedHash);
  assert(persisted?.sha256 === expectedHash &&
      persisted.bytes instanceof ArrayBuffer &&
      persisted.bytes.byteLength === persisted.byteLength,
    "the exact IR file bytes must remain in IndexedDB after a page reload");
  await api.forget(expectedHash);
  assert(await api.active() === null,
    "forgetting the active library file must clear only its saved selection");
  assert(await api.recommendationForModel(MODEL_HASH_THREE) === null,
    "forgetting an IR must remove recommendations that point to that IR");
  const remainingRecommendation = await api.recommendationForModel(MODEL_HASH_TWO);
  assert(typeof remainingRecommendation === "string" &&
      /^[0-9a-f]{64}$/u.test(remainingRecommendation),
    "forgetting one IR must preserve recommendations to other saved IRs");
  await api.forget(remainingRecommendation);
  assert(await api.recommendationForModel(MODEL_HASH_TWO) === null,
    "forgetting the second IR must remove its exact-model recommendation");
  sessionStorage.removeItem(TEST_RELOAD_KEY);
  result.dataset.status = "passed";
  result.textContent = JSON.stringify({
    status: "passed",
    checks: [
      "exact-hash local import and metadata",
      "duplicate content deduplicates",
      "refresh verifies exact bytes and WAV metadata",
      "metadata corruption fails closed and valid re-import repairs it",
      "corrupt or missing content fails closed",
      "active hash restores after real page reload",
      "exact NAM-hash recommendations, lock, and bypass survive reload",
      "forget cleans only recommendations for the forgotten IR",
      "forget clears the persistent selection",
      "no network or audio device access",
    ],
    restored_sha256: active,
    indexeddb_payload_bytes: persisted.byteLength,
    network_requests: window.__cabinetIrLibraryNetworkCalls,
  });
  document.title = "PASS · Cabinet IR library";
}

async function runInitial() {
  await waitFor(() => globalThis.multifxCabinetIrLibrary);
  const api = globalThis.multifxCabinetIrLibrary;
  const ready = await api.ready;
  assert(ready.available, `local Cabinet IR library must open: ${ready.error}`);
  assert((await api.list()).length === 0,
    "the isolated browser profile must start with an empty library");

  const fileBytes = createWav();
  const maliciousNameFile = new File([fileBytes], "../private\\cabinet-source.wav", {
    type: "audio/wav",
  });
  const input = document.querySelector("#cabinet-ir-library-file");
  const transfer = new DataTransfer();
  transfer.items.add(maliciousNameFile);
  input.files = transfer.files;
  document.querySelector("#cabinet-ir-library-provenance").value =
    "User-selected test file; provenance entered locally.";
  document.querySelector("#cabinet-ir-library-import").click();
  await waitFor(() => document.querySelector("#cabinet-ir-library-status")
    .textContent.includes("saved locally by SHA-256"));

  let records = await api.list();
  assert(records.length === 1 && /^[0-9a-f]{64}$/u.test(records[0].sha256),
    "an imported WAV must receive an exact SHA-256 identity");
  const first = records[0];
  assert(first.fileName === "cabinet-source.wav" && !/[\\/]/u.test(first.fileName),
    "library filenames must be safe basenames without stored paths");
  assert(first.provenance === "User-selected test file; provenance entered locally.",
    "the optional local source/license note must be retained");
  assert(window.__cabinetIrLibraryLoadRequests.length === 0 &&
      await api.active() === null,
    "saving an IR must not change the active sound or effect bypass state");

  const stored = await readRecord("assets", first.sha256);
  assert(stored?.bytes instanceof ArrayBuffer && stored.bytes.byteLength === first.byteLength,
    "the exact WAV bytes must be persisted separately from the small index");
  const repeated = await api.importFile(new File([fileBytes], "duplicate.wav"), "duplicate note");
  records = await api.list();
  assert(repeated.sha256 === first.sha256 && records.length === 1 &&
      repeated.fileName === first.fileName && repeated.provenance === first.provenance,
    "re-importing identical content must deduplicate by hash without replacing its original metadata");
  const refresh = await api.refresh();
  assert(refresh.total === 1 && refresh.verified === 1 && refresh.unavailable === 0,
    "refresh must verify the saved hash without changing the file");

  await corruptIndexMetadata(first.sha256);
  const badMetadataRefresh = await api.refresh();
  assert(badMetadataRefresh.verified === 0 && badMetadataRefresh.unavailable === 1,
    "refresh must compare saved metadata with the actual WAV header");
  let badMetadataRejected = false;
  try { await api.load(first.sha256); } catch (error) {
    badMetadataRejected = error instanceof Error && error.message.includes("metadata");
  }
  assert(badMetadataRejected && window.__cabinetIrLibraryLoadRequests.length === 0,
    "metadata mismatch must reject before the app receives a load request");
  const repairedMetadata = await api.importFile(
    new File([fileBytes], "replacement-name.wav"), "replacement note",
  );
  assert(repairedMetadata.fileName === first.fileName &&
      repairedMetadata.provenance === first.provenance &&
      (await api.refresh()).verified === 1,
    "re-importing valid duplicate bytes must repair technical metadata and retain original notes");

  const oversized = new Blob(["x"]);
  Object.defineProperty(oversized, "size", { value: 16 * 1024 * 1024 + 1 });
  let oversizedRejected = false;
  try { await api.importFile(oversized); } catch (error) {
    oversizedRejected = error instanceof Error && error.message.includes("16 MiB");
  }
  assert(oversizedRejected && (await api.list()).length === 1,
    "an oversized asset must reject before reading or mutating library data");

  const second = await api.importFile(
    new File([createWav(256, 1)], "second-cabinet.wav"),
    "Second locally selected test IR.",
  );
  document.querySelector("#cabinet-ir-library-refresh").click();
  await waitFor(() => document.querySelector("#cabinet-ir-library-select")
    .options.length === 3);
  const invalidModelRejected = await api.assignRecommendation(
    "not-a-model-hash", second.sha256,
  ).then(() => false, () => true);
  const invalidAssetRejected = await api.assignRecommendation(
    MODEL_HASH_TWO, "f".repeat(64),
  ).then(() => false, () => true);
  assert(invalidModelRejected && invalidAssetRejected &&
      await api.recommendationForModel(MODEL_HASH_TWO) === null,
    "invalid model or missing IR hashes must not create a recommendation");

  window.dispatchEvent(new CustomEvent("multifx-browser-nam-model-loaded", {
    detail: { sha256: MODEL_HASH_TWO },
  }));
  const currentModel = document.querySelector("#cabinet-ir-library-model");
  await waitFor(() => currentModel.textContent === MODEL_HASH_TWO);
  const select = document.querySelector("#cabinet-ir-library-select");
  select.value = second.sha256;
  select.dispatchEvent(new Event("change", { bubbles: true }));
  const saveRecommendation = document.querySelector(
    "#cabinet-ir-library-recommendation-save",
  );
  assert(!saveRecommendation.disabled,
    "the recommendation action must enable only after a valid NAM hash and IR exist");
  saveRecommendation.click();
  await waitFor(() => document.querySelector("#cabinet-ir-library-status")
    .textContent.includes("recommendation saved"));
  assert(await api.recommendationForModel(MODEL_HASH_TWO) === second.sha256,
    "the UI must bind the selected IR to the current exact NAM hash");
  window.dispatchEvent(new CustomEvent("multifx-browser-nam-model-loaded", {
    detail: { sha256: MODEL_HASH_TWO },
  }));
  await waitFor(() => document.querySelector("#cabinet-ir-library-status")
    .textContent.includes("loaded from its NAM recommendation"));
  assert(await api.active() === second.sha256 &&
      window.__cabinetIrLibraryLoadRequests.length === 1 &&
      window.__cabinetIrLibraryLoadRequests[0].sha256 === second.sha256,
    "an unlocked exact-hash NAM recommendation must load the saved IR");

  await api.assignRecommendation(MODEL_HASH_THREE, first.sha256);
  document.querySelector("#cabinet-ir-library-lock").click();
  await waitFor(() => document.querySelector("#cabinet-ir-library-status")
    .textContent.includes("Cabinet IR selection locked"));
  assert(await api.isLocked(), "the Cabinet IR lock must persist after the control changes");
  window.dispatchEvent(new CustomEvent("multifx-browser-nam-model-loaded", {
    detail: { sha256: MODEL_HASH_THREE },
  }));
  await new Promise((resolve) => setTimeout(resolve, 25));
  assert(window.__cabinetIrLibraryLoadRequests.length === 1 &&
      await api.active() === second.sha256,
    "locking Cabinet IR must preserve the active selection across NAM changes");

  document.querySelector("#cabinet-ir-library-bypassed").click();
  await waitFor(() => document.querySelector("#cabinet-ir-library-status")
    .textContent.includes("bypass preference saved"));
  assert(!(await api.isBypassed()) &&
      document.querySelector('[data-effect="100"]').checked &&
      window.__cabinetIrEffectTransitions.at(-1) === true,
    "unbypassing Cabinet IR must enable the existing effect control");
  document.querySelector("#cabinet-ir-library-bypassed").click();
  await waitFor(() => document.querySelector("#cabinet-ir-library-status")
    .textContent.includes("bypass preference saved"));
  assert(await api.isBypassed() &&
      !document.querySelector('[data-effect="100"]').checked &&
      window.__cabinetIrEffectTransitions.at(-1) === false,
    "bypassing Cabinet IR must disable the existing effect control");

  await api.load(first.sha256);
  assert(await api.active() === first.sha256 &&
      window.__cabinetIrLibraryLoadRequests.length === 2,
    "manual IR load must still work while locked and persist the active selection");
  const activeRequest = window.__cabinetIrLibraryLoadRequests[1];
  assert(activeRequest.file instanceof File && activeRequest.file.name === first.fileName,
    `the load handoff must use the sanitized local basename: ${JSON.stringify({
      isFile: activeRequest.file instanceof File,
      handedOffName: activeRequest.file?.name,
      savedName: first.fileName,
    })}`);

  await corruptAsset(first.sha256);
  const corruptRefresh = await api.refresh();
  assert(corruptRefresh.total === 2 && corruptRefresh.verified === 1 &&
      corruptRefresh.unavailable === 1,
    "refresh must identify content whose bytes no longer match the stored hash");
  let corruptRejected = false;
  try { await api.load(first.sha256); } catch (error) {
    corruptRejected = error instanceof Error && error.message.includes("SHA-256");
  }
  assert(corruptRejected && window.__cabinetIrLibraryLoadRequests.length === 2 &&
      await api.active() === first.sha256,
    "corrupt content must fail closed before app mutation and preserve its exact active reference");

  const repaired = await api.importFile(new File([fileBytes], first.fileName), first.provenance);
  assert(repaired.sha256 === first.sha256 &&
      (await api.refresh()).verified === 2,
    "re-importing the original bytes must repair the same content-addressed entry");
  document.querySelector("#cabinet-ir-library-select").value = first.sha256;
  sessionStorage.setItem(TEST_RELOAD_KEY, first.sha256);
  location.reload();
}

async function run() {
  result.dataset.status = "running";
  try {
    await waitFor(() => globalThis.multifxCabinetIrLibrary);
    const expectedHash = sessionStorage.getItem(TEST_RELOAD_KEY);
    const api = globalThis.multifxCabinetIrLibrary;
    if (expectedHash) await runAfterReload(api, expectedHash);
    else await runInitial();
  } catch (error) {
    result.dataset.status = "failed";
    const detail = error instanceof Error ? error.stack || error.message : String(error);
    const moduleErrors = window.__cabinetIrLibraryErrors ?? [];
    result.textContent = moduleErrors.length
      ? `${detail}\nBrowser module errors: ${JSON.stringify(moduleErrors)}`
      : detail;
    document.title = "FAIL · Cabinet IR library";
  }
}

void run();
