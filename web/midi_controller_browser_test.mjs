const result = document.querySelector("#browser-test-result");
const waitFor = async (predicate, description) => {
  const deadline = performance.now() + 3000;
  while (performance.now() < deadline) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 0));
  }
  throw new Error(`Timed out waiting for ${description}.`);
};

try {
  const connect = document.querySelector("#midi-controller-connect");
  const inputSelect = document.querySelector("#midi-controller-input");
  const effectSelect = document.querySelector("#midi-controller-effect");
  const presetSelect = document.querySelector("#midi-controller-preset");
  const learn = document.querySelector("#midi-controller-learn");
  const learnProgram = document.querySelector("#midi-controller-learn-program");
  const status = document.querySelector("#midi-controller-status");
  const bindings = document.querySelector("#midi-controller-bindings");
  const programBindings = document.querySelector("#midi-controller-program-bindings");
  const fixture = window.__midiBrowserTest;
  if (!fixture || !connect || !inputSelect || !effectSelect || !presetSelect || !learn ||
      !learnProgram || !status || !bindings || !programBindings) {
    throw new Error("The MIDI test page is missing controller controls.");
  }

  const presetId = "f8c5c2aa-5f21-4721-b8f8-9627ef872013";
  const recalls = [];
  window.addEventListener("multifx-midi-preset-recall", (event) => {
    recalls.push(event.detail?.presetId);
  });
  window.dispatchEvent(new CustomEvent("multifx-preset-library-changed", {
    detail: { presets: [{ id: presetId, name: "Test local preset", hasNamAsset: false }] },
  }));
  await waitFor(() => presetSelect.options.length === 2,
    "local preset slots from the browser library");

  connect.click();
  await waitFor(() => fixture.requests.length === 1 && inputSelect.options.length === 2,
    "explicit MIDI permission and input enumeration");
  if (fixture.requests[0].sysex !== false ||
      effectSelect.querySelectorAll("optgroup").length !== 2) {
    throw new Error("MIDI access requested SysEx or the effect picker was not categorized.");
  }
  inputSelect.value = fixture.input.id;
  inputSelect.dispatchEvent(new Event("change", { bubbles: true }));
  await waitFor(() => fixture.input.openCalls === 1 && learn.disabled === false,
    "selected input opening");

  effectSelect.value = "5";
  learn.click();
  fixture.input.send(0xb2, 12, 20);
  await waitFor(() => bindings.children.length === 1, "first global binding save");
  if (!status.textContent.includes("Saved MIDI Ch 3 CC 12")) {
    throw new Error(`Unexpected Learn completion status: ${status.textContent}`);
  }
  fixture.input.send(0xb2, 12, 63);
  fixture.input.send(0xb2, 12, 127);
  fixture.input.send(0xb2, 12, 120);
  fixture.input.send(0xb2, 12, 63);
  fixture.input.send(0xb2, 12, 64);
  fixture.input.send(0xb1, 12, 127);
  if (fixture.toggles.join(",") !== "5,5") {
    throw new Error(`Expected two rising-edge toggles on channel 3, got ${fixture.toggles}.`);
  }

  effectSelect.value = "6";
  learn.click();
  fixture.input.send(0xb2, 12, 127);
  if (bindings.children.length !== 1 ||
      !status.textContent.includes("already assigned")) {
    throw new Error("A conflicting CC source replaced an existing effect binding.");
  }
  document.querySelector("#midi-controller-cancel-learn").click();
  effectSelect.value = "6";
  learn.click();
  fixture.input.send(0xb1, 7, 0);
  await waitFor(() => bindings.children.length === 2, "second global binding save");
  fixture.input.send(0xb1, 7, 64);
  if (fixture.toggles.at(-1) !== 6) throw new Error("The second binding did not toggle its effect.");

  const stored = localStorage.getItem("multifx-midi-bindings.v1");
  if (!stored || stored.includes(fixture.input.id) || stored.includes("Test controller")) {
    throw new Error("Global bindings persisted a MIDI device identifier or display name.");
  }
  presetSelect.value = presetId;
  presetSelect.dispatchEvent(new Event("change", { bubbles: true }));
  if (learnProgram.disabled) throw new Error("A connected input and local preset should enable Program Change Learn.");
  learnProgram.click();
  fixture.input.send(0xc2, 17);
  await waitFor(() => programBindings.children.length === 1,
    "stable local preset Program Change binding");
  if (!status.textContent.includes("Saved MIDI Ch 3 Program 17")) {
    throw new Error(`Unexpected Program Change Learn status: ${status.textContent}`);
  }
  fixture.input.send(0xc2, 17);
  fixture.input.send(0xc1, 17);
  fixture.input.send(0xc2, 18);
  if (recalls.join(",") !== presetId) {
    throw new Error(`Program Change recall was not channel-specific: ${recalls}.`);
  }
  const programStored = localStorage.getItem("multifx-midi-program-bindings.v1");
  if (!programStored || programStored.includes(fixture.input.id) ||
      programStored.includes("Test controller")) {
    throw new Error("Program Change bindings persisted a MIDI device identifier or name.");
  }
  const { BrowserMidiController } = await import("/web/midi_controller.mjs");
  const reloaded = new BrowserMidiController({
    storage: localStorage,
    getEffectIds: () => [5, 6],
  });
  if (!reloaded.storageReady || reloaded.bindings.length !== 2) {
    throw new Error("The global bindings did not survive browser-controller reload.");
  }
  if (!reloaded.programStorageReady || reloaded.programBindings.length !== 1 ||
      reloaded.programBindings[0].presetId !== presetId) {
    throw new Error("The global Program Change assignment did not survive browser-controller reload.");
  }

  const removePedal = [...bindings.querySelectorAll("button")]
    .find((button) => button.getAttribute("aria-label")?.includes("Pedal compressor"));
  if (!removePedal) throw new Error("The saved effect binding has no remove control.");
  removePedal.click();
  if (bindings.children.length !== 1 ||
      JSON.parse(localStorage.getItem("multifx-midi-bindings.v1")).bindings[0].effectId !== 6) {
    throw new Error("Removing an assignment did not persist the remaining global binding.");
  }

  programBindings.querySelector("button")?.click();
  if (programBindings.children.length !== 0 ||
      JSON.parse(localStorage.getItem("multifx-midi-program-bindings.v1")).bindings.length !== 0) {
    throw new Error("Removing a Program Change assignment did not persist the change.");
  }

  document.querySelector("#midi-controller-disconnect").click();
  await waitFor(() => fixture.input.closeCalls === 1, "input disconnect");
  result.dataset.status = "passed";
  result.textContent = JSON.stringify({
    checks: 15,
    sysex: false,
    categorizedEffectTargets: 2,
    toggles: fixture.toggles,
    savedBindings: JSON.parse(localStorage.getItem("multifx-midi-bindings.v1")).bindings,
    noAudioContextOrDeviceIdentityPersistence: true,
  });
} catch (error) {
  result.dataset.status = "failed";
  result.textContent = error?.stack || String(error);
}
