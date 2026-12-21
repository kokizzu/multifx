import { mountJamFretboard } from "./jam_fretboard.js";
import { mountJamTracks } from "./jam_tracks.mjs";
import { readJamCatalogue, writeJamCatalogue } from "./jam_catalogue.mjs";

const result = document.querySelector("#browser-test-result");

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function makeWaveFile(name, durationSeconds = 2) {
  const sampleRate = 44100;
  const sampleCount = Math.round(sampleRate * durationSeconds);
  const buffer = new ArrayBuffer(44 + sampleCount * 2);
  const view = new DataView(buffer);
  const text = (offset, value) => {
    for (let index = 0; index < value.length; index += 1) {
      view.setUint8(offset + index, value.charCodeAt(index));
    }
  };
  text(0, "RIFF");
  view.setUint32(4, buffer.byteLength - 8, true);
  text(8, "WAVE");
  text(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  text(36, "data");
  view.setUint32(40, sampleCount * 2, true);
  for (let index = 0; index < sampleCount; index += 1) {
    const sample = Math.sin(2 * Math.PI * 110 * index / sampleRate) * 0.1;
    view.setInt16(44 + index * 2, Math.round(sample * 32767), true);
  }
  return new File([buffer], name, { type: "audio/wav" });
}

function selectFiles(input, files) {
  const transfer = new DataTransfer();
  for (const file of files) transfer.items.add(file);
  input.files = transfer.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

function setField(row, field, value) {
  const control = row.querySelector(`[data-field="${field}"]`);
  assert(control, `Missing ${field} metadata control.`);
  control.value = value;
  control.dispatchEvent(new Event("change", { bubbles: true }));
}

async function waitFor(predicate, label, timeoutMs = 2500) {
  const start = performance.now();
  while (performance.now() - start < timeoutMs) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 20));
  }
  throw new Error(`Timed out waiting for ${label}.`);
}

async function run() {
  const originalFetch = window.fetch;
  let fetchCount = 0;
  const originalAudioContext = window.AudioContext;
  const originalWebkitAudioContext = window.webkitAudioContext;
  let audioContextCreations = 0;
  const createObjectURL = URL.createObjectURL.bind(URL);
  const revokeObjectURL = URL.revokeObjectURL.bind(URL);
  const createdUrls = [];
  const revokedUrls = [];
  const catalogueDownloadBlobs = [];
  const catalogueDownloadUrls = [];
  const revokedCatalogueDownloadUrls = [];
  let mounted = null;
  try {
    window.fetch = (...args) => {
      fetchCount += 1;
      return Promise.reject(new Error(`Unexpected network request: ${args[0]}`));
    };
    const blockedContext = class {
      constructor() {
        audioContextCreations += 1;
        throw new Error("JAM must not create an audio context.");
      }
    };
    window.AudioContext = blockedContext;
    window.webkitAudioContext = blockedContext;

    mountJamFretboard(document.querySelector("#jam-fretboard"));
    const autoRoot = document.querySelector("#jam-tracks");
    assert(autoRoot.querySelector("#jam-track-files")
      && autoRoot.querySelector("#jam-track-player"),
    "The production JAM root should auto-mount the local-track controls.");
    const trackRoot = document.querySelector("#jam-track-test-root");
    mounted = mountJamTracks(trackRoot, {
      keySelect: document.querySelector("#jam-key"),
      scaleSelect: document.querySelector("#jam-scale"),
      createObjectURL(file) {
        const url = createObjectURL(file);
        createdUrls.push(url);
        return url;
      },
      revokeObjectURL(url) {
        revokedUrls.push(url);
        revokeObjectURL(url);
      },
      catalogueStorage: window.localStorage,
      createDownloadURL(blob) {
        catalogueDownloadBlobs.push(blob);
        const url = createObjectURL(blob);
        catalogueDownloadUrls.push(url);
        return url;
      },
      revokeDownloadURL(url) {
        revokedCatalogueDownloadUrls.push(url);
        revokeObjectURL(url);
      },
    });

    const input = trackRoot.querySelector("#jam-track-files");
    const player = trackRoot.querySelector("#jam-track-player");
    const list = trackRoot.querySelector("#jam-track-list");
    const rows = () => [...list.querySelectorAll(".jam-track-row")];
    const catalogueRows = () => [...trackRoot.querySelectorAll(".jam-catalogue-row")];
    assert(catalogueRows().length === 0, "A new local catalogue should start empty.");
    const rockFile = makeWaveFile("clean-rock.wav");
    const bluesFile = makeWaveFile("slow-blues.wav");
    const unsafeFile = makeWaveFile("<img src=x onerror=window.__jamXss=1>.wav");
    selectFiles(input, [rockFile, bluesFile, unsafeFile]);
    assert(rows().length === 3, "Three user-selected local audio files should appear.");
    assert(createdUrls.length === 3, "An object URL should be created once per accepted local file.");
    assert(!trackRoot.querySelector("img"), "Track filenames must be rendered as text, not HTML.");
    assert(trackRoot.textContent.includes(unsafeFile.name), "The filename should remain visible as literal text.");
    assert(window.__jamXss === undefined, "A filename must not execute markup or event handlers.");
    assert(mounted.tracks.every((track) => track.tempo === ""), "Metadata should start blank and user-supplied.");

    const [rockRow, bluesRow] = rows();
    setField(rockRow, "style", "Rock");
    setField(rockRow, "key", "7");
    setField(rockRow, "scale", "major");
    setField(rockRow, "tempo", "120");
    setField(bluesRow, "style", "Blues");
    setField(bluesRow, "key", "9");
    setField(bluesRow, "scale", "natural-minor");
    setField(bluesRow, "tempo", "90");

    rockRow.querySelector("[data-action='save-catalogue']").click();
    bluesRow.querySelector("[data-action='save-catalogue']").click();
    const savedCatalogue = readJamCatalogue(window.localStorage);
    assert(savedCatalogue.length === 2
      && savedCatalogue.some((entry) => entry.title === "clean-rock"
        && entry.style === "Rock" && entry.fileNameHint === "clean-rock.wav")
      && savedCatalogue.some((entry) => entry.title === "slow-blues"
        && entry.style === "Blues" && entry.fileNameHint === "slow-blues.wav")
      && new Set(savedCatalogue.map((entry) => entry.id)).size === 2,
    "Saving two loaded tracks should persist distinct metadata IDs and basenames only.");
    assert(!window.localStorage.getItem("multifx.jam.catalogue.v1").includes("blob:"),
      "The persistent catalogue must not store a local audio object URL.");

    const importedEntry = {
      id: "imported-track",
      title: "<em>Untrusted title</em>",
      creator: "Example artist",
      style: "Jazz",
      key: "0",
      mode: "major",
      bpm: 100,
      suggestedScale: "major",
      referenceUrl: "https://example.com/track",
      fileNameHint: "local-jazz.wav",
    };
    const catalogueImport = new File([
      JSON.stringify({ version: 1, entries: [importedEntry] }),
    ], "user-catalogue.json", { type: "application/json" });
    selectFiles(trackRoot.querySelector("#jam-catalogue-import"), [catalogueImport]);
    await waitFor(() => catalogueRows().length === 3, "imported catalogue metadata");
    const untrustedRow = catalogueRows().find((row) => row.dataset.catalogueId === "imported-track");
    assert(untrustedRow && !untrustedRow.querySelector("em")
      && untrustedRow.textContent.includes("<em>Untrusted title</em>"),
    "Imported catalogue text must stay literal and must not create markup.");
    assert(untrustedRow.textContent.includes("Reference (not opened): https://example.com/track"),
      "HTTPS references should be displayed as inert text.");
    assert(mounted.tracks.length === 3,
      "Importing metadata must not attach audio automatically.");

    const attachedFile = makeWaveFile("local-jazz.wav");
    const attachInput = untrustedRow.querySelector("input[type='file']");
    selectFiles(attachInput, [attachedFile]);
    assert(mounted.tracks.length === 4 && mounted.tracks.at(-1).name === attachedFile.name && player.paused,
      "Audio should enter the session only after an explicit local attachment and should not auto-play.");
    assert(mounted.tracks.at(-1).style === "Jazz"
      && mounted.tracks.at(-1).key === "0"
      && mounted.tracks.at(-1).scale === "major"
      && mounted.tracks.at(-1).tempo === "100",
    "Attaching audio should apply the saved metadata without starting playback.");

    trackRoot.querySelector("#jam-catalogue-export").click();
    assert(catalogueDownloadBlobs.length === 1 && catalogueDownloadUrls.length === 1,
      "Export should produce one local JSON download.");
    const exportedJson = await catalogueDownloadBlobs[0].text();
    assert(JSON.parse(exportedJson).entries.length === 3,
      "The exported file should include the current metadata entries only.");
    assert(!exportedJson.includes("RIFF") && !exportedJson.includes("blob:"),
      "The catalogue export must not include audio bytes or temporary URLs.");
    await waitFor(() => revokedCatalogueDownloadUrls.length === 1,
      "catalogue export URL cleanup");
    assert(revokedCatalogueDownloadUrls[0] === catalogueDownloadUrls[0],
      "The temporary export URL should be revoked after download.");

    const badCatalogue = new File(["{not-json"], "broken.json", { type: "application/json" });
    selectFiles(trackRoot.querySelector("#jam-catalogue-import"), [badCatalogue]);
    await waitFor(() => trackRoot.querySelector("#jam-track-status").textContent.includes("malformed"),
      "invalid catalogue rejection");
    assert(readJamCatalogue(window.localStorage).length === 3,
      "Invalid imports must leave the saved catalogue unchanged.");

    const styleFilter = trackRoot.querySelector("#jam-track-filter-style");
    const keyFilter = trackRoot.querySelector("#jam-track-filter-key");
    const minBpm = trackRoot.querySelector("#jam-track-filter-min-bpm");
    const maxBpm = trackRoot.querySelector("#jam-track-filter-max-bpm");
    styleFilter.value = "Rock";
    keyFilter.value = "7";
    minBpm.value = "110";
    maxBpm.value = "130";
    for (const control of [styleFilter, keyFilter, minBpm, maxBpm]) {
      control.dispatchEvent(new Event("input", { bubbles: true }));
    }
    assert(rows().length === 1 && rows()[0].textContent.includes(rockFile.name),
      "Style, key, and BPM filters should select the matching track.");
    assert(player.playbackRate === 1, "Tempo metadata must not change audio playback rate.");

    styleFilter.value = "";
    keyFilter.value = "";
    minBpm.value = "";
    maxBpm.value = "";
    for (const control of [styleFilter, keyFilter, minBpm, maxBpm]) {
      control.dispatchEvent(new Event("input", { bubbles: true }));
    }
    const currentBlues = rows().find((row) => row.textContent.includes(bluesFile.name));
    currentBlues.querySelector("[data-action='suggest']").click();
    assert(document.querySelector("#jam-key").value === "9", "The explicit suggestion should select A.");
    assert(document.querySelector("#jam-scale").value === "natural-minor",
      "The explicit suggestion should select natural minor.");
    assert(document.querySelector("#jam-fretboard-summary").textContent.includes("A Natural minor"),
      "The existing fretboard should refresh from the selected track metadata.");

    const currentRock = rows().find((row) => row.textContent.includes(rockFile.name));
    currentRock.querySelector("[data-action='play']").click();
    const metadataLoaded = new Promise((resolve, reject) => {
      if (player.readyState >= HTMLMediaElement.HAVE_METADATA) {
        resolve();
        return;
      }
      const timeout = setTimeout(() => reject(new Error("The local WAV did not load metadata.")), 2500);
      player.addEventListener("loadedmetadata", () => {
        clearTimeout(timeout);
        resolve();
      }, { once: true });
      player.addEventListener("error", () => {
        clearTimeout(timeout);
        reject(new Error("The local WAV failed to decode in Chrome."));
      }, { once: true });
    });
    await metadataLoaded;
    await waitFor(() => !player.paused && player.currentSrc.startsWith("blob:"), "local backing playback");
    assert(document.querySelector("#jam-key").value === "9",
      "Playback alone must not apply the track's key suggestion.");

    const volume = trackRoot.querySelector("#jam-track-volume");
    const volumeOutput = trackRoot.querySelector("#jam-track-volume-value");
    volume.value = "0.35";
    volume.dispatchEvent(new Event("input", { bubbles: true }));
    assert(Math.abs(player.volume - 0.35) < 0.001 && volumeOutput.textContent === "35%",
      "The independent backing-volume control should update the media element.");

    const loopTrack = trackRoot.querySelector("#jam-track-loop");
    loopTrack.checked = true;
    loopTrack.dispatchEvent(new Event("change", { bubbles: true }));
    assert(player.loop, "Whole-track loop should apply to the backing player.");

    player.pause();
    const aInput = trackRoot.querySelector("#jam-track-ab-start");
    const bInput = trackRoot.querySelector("#jam-track-ab-end");
    const setA = trackRoot.querySelector("#jam-track-set-a");
    const setB = trackRoot.querySelector("#jam-track-set-b");
    const repeatAB = trackRoot.querySelector("#jam-track-loop-ab");
    player.currentTime = 0.5;
    setA.click();
    player.currentTime = 1.5;
    setB.click();
    assert(aInput.value === "0.5" && bInput.value === "1.5" && !repeatAB.disabled,
      "A/B points inside the track duration should enable section repeat.");
    repeatAB.checked = true;
    repeatAB.dispatchEvent(new Event("change", { bubbles: true }));
    assert(!loopTrack.checked && !player.loop, "A/B and whole-track loop must not overlap.");
    player.currentTime = 1.8;
    player.dispatchEvent(new Event("timeupdate"));
    assert(Math.abs(player.currentTime - 0.5) < 0.05, "Playback should wrap from B back to A.");
    bInput.value = "0.5";
    bInput.dispatchEvent(new Event("input", { bubbles: true }));
    assert(repeatAB.disabled && !repeatAB.checked, "Invalid or empty A/B ranges must be rejected.");

    const clearList = trackRoot.querySelector("#jam-track-clear");
    currentRock.querySelector("[data-action='remove']").click();
    assert(!player.getAttribute("src") && player.paused,
      "Removing the playing track should stop and release it.");
    assert(revokedUrls.length === 1 && revokedUrls.includes(createdUrls[0]),
      "Removing a track should revoke its object URL once.");
    clearList.click();
    assert(rows().length === 0 && mounted.tracks.length === 0, "Clear list should remove all remaining tracks.");
    assert(createdUrls.length === revokedUrls.length
      && createdUrls.every((url) => revokedUrls.includes(url)),
    "Every object URL should be revoked exactly once after removal/clear.");

    selectFiles(input, [new File(["bad"], "notes.txt", { type: "text/plain" })]);
    const oversized = new File(["x"], "large.wav", { type: "audio/wav" });
    Object.defineProperty(oversized, "size", { value: 512 * 1024 * 1024 + 1 });
    selectFiles(input, [new File(["bad"], "notes.txt", { type: "text/plain" }), oversized]);
    assert(rows().length === 0 && createdUrls.length === 4,
      "Unsupported and oversized files should be rejected before URL allocation.");
    assert(trackRoot.querySelector("#jam-track-status").textContent.includes("rejected"),
      "Rejected imports should explain the failure.");
    assert(fetchCount === 0, "JAM must not make network requests.");
    assert(audioContextCreations === 0, "JAM playback must not create an AudioContext or effect-chain route.");

    mounted.destroy();
    mounted = mountJamTracks(trackRoot, {
      keySelect: document.querySelector("#jam-key"),
      scaleSelect: document.querySelector("#jam-scale"),
      createObjectURL(file) {
        const url = createObjectURL(file);
        createdUrls.push(url);
        return url;
      },
      revokeObjectURL(url) {
        revokedUrls.push(url);
        revokeObjectURL(url);
      },
      catalogueStorage: window.localStorage,
    });
    assert(catalogueRows().length === 3 && mounted.tracks.length === 0,
      "Reloading the catalogue should restore metadata without reopening audio files.");

    mounted.destroy();
    const bulkEntries = Array.from({ length: 105 }, (_, index) => ({
      id: `bulk-${index}`,
      title: `Bulk backing track ${index}`,
      style: "Test",
    }));
    writeJamCatalogue(window.localStorage, bulkEntries);
    mounted = mountJamTracks(trackRoot, {
      keySelect: document.querySelector("#jam-key"),
      scaleSelect: document.querySelector("#jam-scale"),
      catalogueStorage: window.localStorage,
    });
    assert(catalogueRows().length === 100
      && !trackRoot.querySelector("#jam-catalogue-show-more").hidden,
    "Large saved catalogues should initially render no more than 100 rows.");
    trackRoot.querySelector("#jam-catalogue-show-more").click();
    assert(catalogueRows().length === 105
      && trackRoot.querySelector("#jam-catalogue-show-more").hidden,
    "The explicit show-more action should reveal the next bounded page.");
    const catalogueSearch = trackRoot.querySelector("#jam-catalogue-search");
    catalogueSearch.value = "bulk-104";
    catalogueSearch.dispatchEvent(new Event("input", { bubbles: true }));
    assert(catalogueRows().length === 1 && catalogueRows()[0].textContent.includes("Bulk backing track 104"),
      "Catalogue search should match saved metadata and render only matching rows.");
    mounted.destroy();
    mounted = null;
    result.dataset.status = "passed";
    result.textContent = JSON.stringify({
      passed: true,
      localTracksAdded: 4,
      catalogueEntriesPersisted: 3,
      catalogueImportExport: true,
      catalogueAudioExplicitlyAttached: true,
      catalogueInvalidImportPreserved: true,
      catalogueRowsInitiallyCapped: 100,
      cataloguePaginationAndSearch: true,
      localWavPlaybackStarted: true,
      styleKeyTempoFilters: true,
      manualKeyScaleSuggestion: true,
      backingVolume: player.volume,
      wholeTrackLoop: true,
      abLoopWrapped: true,
      objectUrlsCreated: createdUrls.length,
      objectUrlsRevoked: revokedUrls.length,
      unsupportedAndOversizedRejected: true,
      xssSafeFilenames: true,
      fetchCount,
      audioContextCreations,
      guitarDspLoadPercent: 0,
      effectBuffersAdded: 0,
      note: "Muted HeadlessChrome local WAV playback smoke; not physical device listening or latency.",
    });
  } catch (error) {
    mounted?.destroy();
    result.dataset.status = "failed";
    result.textContent = error?.stack || String(error);
  } finally {
    window.fetch = originalFetch;
    if (originalAudioContext) window.AudioContext = originalAudioContext;
    if (originalWebkitAudioContext) window.webkitAudioContext = originalWebkitAudioContext;
  }
}

run();
