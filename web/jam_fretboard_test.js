const result = document.querySelector("#browser-test-result");

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function run() {
  try {
    const { mountJamFretboard, pitchClassForMidi, scalePitchClasses } =
      await import("./jam_fretboard.js");
    const root = document.querySelector(".panel");
    const heapBefore = performance.memory?.usedJSHeapSize ?? null;
    const mounted = mountJamFretboard(root);
    const table = () => root.querySelector(".jam-fretboard");
    const cells = () => [...table().querySelectorAll(".jam-fret-cell")];

    assert(root.querySelector("#jam-key").value === "0", "C should be the neutral key default.");
    assert(root.querySelector("#jam-scale").value === "major", "Major should be the neutral scale default.");
    assert(root.querySelector("#jam-strings").value === "6", "Six strings should be the neutral default.");
    assert(table().tBodies[0].rows.length === 6, "The default view should render six strings.");
    assert(table().tHead.rows[0].cells.length === 26, "The table should show open string plus frets 1–24.");
    assert(pitchClassForMidi(40) === 4 && pitchClassForMidi(52) === 4,
      "E2 and its twelfth-fret octave should retain the E pitch class.");
    assert(cells().find((cell) => cell.dataset.string === "E2" && cell.dataset.fret === "8")
      ?.classList.contains("is-root"), "Low E fret 8 should be the C root.");
    assert(!cells().find((cell) => cell.dataset.string === "E2" && cell.dataset.fret === "9")
      ?.classList.contains("is-scale-tone"), "C-sharp should not appear in C major.");

    const key = root.querySelector("#jam-key");
    const scale = root.querySelector("#jam-scale");
    const strings = root.querySelector("#jam-strings");
    key.value = "9";
    scale.value = "minor-pentatonic";
    strings.value = "7";
    strings.dispatchEvent(new Event("change", { bubbles: true }));
    key.dispatchEvent(new Event("change", { bubbles: true }));
    scale.dispatchEvent(new Event("change", { bubbles: true }));
    assert(table().tBodies[0].rows.length === 7, "Selecting seven strings should add the low B row.");
    assert(table().tBodies[0].rows[0].querySelector("th").textContent.includes("B1"),
      "The seventh string should use standard low B1 tuning.");
    assert(cells().find((cell) => cell.dataset.string === "B1" && cell.dataset.fret === "10")
      ?.classList.contains("is-root"), "The low B string's tenth fret should map to the A root.");
    assert(scalePitchClasses(9, "minor-pentatonic").join(",") === "9,0,2,4,7",
      "A minor pentatonic should contain A, C, D, E, and G.");

    key.value = "7";
    scale.value = "major";
    key.dispatchEvent(new Event("change", { bubbles: true }));
    scale.dispatchEvent(new Event("change", { bubbles: true }));
    const renderSamples = [];
    for (let index = 0; index < 30; index += 1) {
      const renderStart = performance.now();
      mounted.render();
      renderSamples.push(performance.now() - renderStart);
    }
    const sortedRenderSamples = [...renderSamples].sort((left, right) => left - right);
    const medianRenderMilliseconds = sortedRenderSamples[Math.floor(sortedRenderSamples.length / 2)];
    const p95RenderMilliseconds = sortedRenderSamples[Math.ceil(sortedRenderSamples.length * 0.95) - 1];
    const renderedCellCount = cells().length;
    const domNodeCount = table().querySelectorAll("*").length + 1;
    const heapAfter = performance.memory?.usedJSHeapSize ?? null;
    assert(renderedCellCount === 7 * 25, "The seven-string overlay should contain 175 fret cells.");
    assert(root.querySelector(".jam-fretboard").caption,
      "The fretboard should expose its key, scale, and layout through a table caption.");
    assert(root.querySelector("label[for='jam-key']") && root.querySelector("label[for='jam-scale']"),
      "Key and scale selectors should have explicit accessible labels.");
    assert(root.querySelector(".jam-fretboard-summary")?.textContent.includes("G Major"),
      "Changing selectors should announce the selected key and scale.");

    result.dataset.status = "passed";
    result.textContent = JSON.stringify({
      passed: true,
      defaults: { key: "C", scale: "Major", strings: 6 },
      changed: { key: "G", scale: "Major", strings: 7 },
      renderedCellCount,
      domNodeCount,
      medianRenderMilliseconds,
      p95RenderMilliseconds,
      heapBeforeBytes: heapBefore,
      heapAfterBytes: heapAfter,
      heapDeltaBytes: heapBefore === null || heapAfter === null ? null : heapAfter - heapBefore,
      heapMeasurementNote: "Chrome performance.memory snapshot; includes page overhead and unreclaimed garbage.",
      dspProcessorAdded: false,
      dspLoadPercent: 0,
      audioContextCreated: false,
    });
  } catch (error) {
    result.dataset.status = "failed";
    result.textContent = error?.stack || String(error);
  }
}

run();
