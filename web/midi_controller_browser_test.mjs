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
  const expressionTargetSelect = document.querySelector("#midi-controller-expression-target");
  const presetSelect = document.querySelector("#midi-controller-preset");
  const learn = document.querySelector("#midi-controller-learn");
  const learnExpression = document.querySelector("#midi-controller-learn-expression");
  const learnProgram = document.querySelector("#midi-controller-learn-program");
  const status = document.querySelector("#midi-controller-status");
  const bindings = document.querySelector("#midi-controller-bindings");
  const expressionBindings = document.querySelector("#midi-controller-expression-bindings");
  const programBindings = document.querySelector("#midi-controller-program-bindings");
  const fixture = window.__midiBrowserTest;
  const presetExpressionRoutes = [];
  window.addEventListener("multifx-midi-expression-source", (event) => {
    presetExpressionRoutes.push(event.detail);
  });
  if (!fixture || !connect || !inputSelect || !effectSelect || !expressionTargetSelect ||
      !presetSelect || !learn || !learnExpression || !learnProgram || !status ||
      !bindings || !expressionBindings || !programBindings) {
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
      effectSelect.querySelectorAll("optgroup").length !== 2 ||
      expressionTargetSelect.querySelectorAll("optgroup").length !== 2 ||
      expressionTargetSelect.options.length !== 67) {
    throw new Error("MIDI access requested SysEx or a categorized MIDI target picker was missing.");
  }
  window.dispatchEvent(new CustomEvent("multifx-locale-change", {
    detail: { locale: "id" },
  }));
  const cleanTargetOptionId = [...expressionTargetSelect.options]
    .find((option) => option.value === "clean-boost.gain_db");
  if (cleanTargetOptionId?.textContent !== "Gain Clean Boost · 0–24 dB") {
    throw new Error("The continuous target picker did not update its Indonesian label.");
  }
  window.dispatchEvent(new CustomEvent("multifx-locale-change", {
    detail: { locale: "en" },
  }));
  const cleanTargetOptionEn = [...expressionTargetSelect.options]
    .find((option) => option.value === "clean-boost.gain_db");
  if (cleanTargetOptionEn?.textContent !== "Clean Boost gain · 0–24 dB") {
    throw new Error("The continuous target picker did not restore its English label.");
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

  const cleanBoost = document.querySelector("#clean-boost-db");
  expressionTargetSelect.value = "clean-boost.gain_db";
  expressionTargetSelect.dispatchEvent(new Event("change", { bubbles: true }));
  cleanBoost.value = "3";
  learnExpression.click();
  fixture.input.send(0xb2, 11, 0);
  if (cleanBoost.value !== "3" || fixture.expressions.length !== 0 ||
      expressionBindings.children.length !== 1 ||
      !status.textContent.includes("Saved continuous MIDI Ch 3 CC 11")) {
    throw new Error(`Continuous Learn changed the parameter before its binding was saved: ${JSON.stringify({
      value: cleanBoost.value,
      expressions: fixture.expressions,
      bindings: expressionBindings.children.length,
      selectedTarget: expressionTargetSelect.value,
      status: status.textContent,
    })}.`);
  }
  for (const value of [0, 63, 64, 127, 65, 0]) fixture.input.send(0xb2, 11, value);
  fixture.input.send(0xb1, 11, 127);
  const cleanValues = fixture.expressions.map((item) => item.value);
  if (JSON.stringify(cleanValues) !== JSON.stringify([0, 12, 12, 24, 12.5, 0])) {
    throw new Error(`Continuous Clean Boost mapping was not range-scaled and stepped: ${cleanValues}.`);
  }

  const gruntBoost = document.querySelector("#grunt-boost-db");
  expressionTargetSelect.value = "grunt-boost-project-authored.gain_db";
  expressionTargetSelect.dispatchEvent(new Event("change", { bubbles: true }));
  learnExpression.click();
  fixture.input.send(0xb1, 10, 44);
  fixture.input.send(0xb1, 10, 0);
  fixture.input.send(0xb1, 10, 127);
  const gruntValues = fixture.expressions.slice(-2).map((item) => item.value);
  if (JSON.stringify(gruntValues) !== JSON.stringify([0, 20]) || gruntBoost.value !== "20") {
    throw new Error(`Continuous Grunt Boost mapping did not use its 0–20 dB range: ${gruntValues}.`);
  }
  expressionTargetSelect.value = "expression.1";
  expressionTargetSelect.dispatchEvent(new Event("change", { bubbles: true }));
  learnExpression.click();
  fixture.input.send(0xb0, 5, 64);
  fixture.input.send(0xb0, 5, 0);
  fixture.input.send(0xb0, 5, 127);
  if (presetExpressionRoutes.length !== 2 ||
      presetExpressionRoutes[0].sourceId !== "expression.1" ||
      presetExpressionRoutes[0].normalizedValue !== 0 ||
      presetExpressionRoutes[1].normalizedValue !== 1 ||
      expressionBindings.children.length !== 3) {
    throw new Error(`Learned preset expression sources did not dispatch normalized control values: ${JSON.stringify({
      routes: presetExpressionRoutes,
      bindings: expressionBindings.children.length,
    })}.`);
  }
  const expressionStored = localStorage.getItem("multifx-midi-expression-bindings.v1");
  if (!expressionStored || expressionStored.includes(fixture.input.id) ||
      expressionStored.includes("Test controller")) {
    throw new Error("Continuous bindings persisted a MIDI device identifier or display name.");
  }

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
    getExpressionTargetIds: () => [
      "clean-boost.gain_db", "grunt-boost-project-authored.gain_db", "expression.1",
    ],
  });
  if (!reloaded.storageReady || reloaded.bindings.length !== 2) {
    throw new Error("The global bindings did not survive browser-controller reload.");
  }
  if (!reloaded.expressionStorageReady || reloaded.expressionBindings.length !== 3) {
    throw new Error("The continuous MIDI assignments did not survive browser-controller reload.");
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

  const removeExpression = [...expressionBindings.querySelectorAll("button")]
    .find((button) => button.getAttribute("aria-label")?.includes("Clean Boost gain"));
  if (!removeExpression) throw new Error("The continuous MIDI assignment has no remove control.");
  removeExpression.click();
  const remainingExpressionIds = JSON.parse(
    localStorage.getItem("multifx-midi-expression-bindings.v1"),
  ).bindings.map((binding) => binding.targetId);
  if (expressionBindings.children.length !== 2 ||
      !remainingExpressionIds.includes("grunt-boost-project-authored.gain_db") ||
      !remainingExpressionIds.includes("expression.1")) {
    throw new Error("Removing a continuous assignment did not persist the remaining mapping.");
  }

  document.querySelector("#midi-controller-disconnect").click();
  await waitFor(() => fixture.input.closeCalls === 1, "input disconnect");
  result.dataset.status = "passed";
  result.textContent = JSON.stringify({
    checks: 24,
    sysex: false,
    categorizedEffectTargets: 2,
    toggles: fixture.toggles,
    expressionValues: fixture.expressions,
    savedBindings: JSON.parse(localStorage.getItem("multifx-midi-bindings.v1")).bindings,
    noAudioContextOrDeviceIdentityPersistence: true,
  });
} catch (error) {
  result.dataset.status = "failed";
  result.textContent = error?.stack || String(error);
}
