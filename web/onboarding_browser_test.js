import { applyLocaleBindings, createLocaleCatalog } from "./localization.mjs";
import {
  applyLiveLocale,
  LIVE_LOCALE_CHANGE_EVENT,
  listenForLiveLocaleChanges,
  setLocalizedStatus,
} from "./live_localization.mjs";

const result = document.querySelector("#browser-test-result");
const storageKey = "multifx.firstRunAudioSetup.dismissed.v1";
const localeKey = "multifx.locale.selected.v1";
const packsKey = "multifx.locale.userPacks.v1";

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function waitForFocus(element) {
  if (document.activeElement === element) return Promise.resolve();
  return new Promise((resolve) => element.addEventListener("focus", resolve, { once: true }));
}

function waitForClose(dialog) {
  if (!dialog.open) return Promise.resolve();
  return new Promise((resolve) => dialog.addEventListener("close", resolve, { once: true }));
}

async function waitForCondition(predicate, message) {
  const deadline = performance.now() + 2000;
  while (performance.now() < deadline) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 10));
  }
  throw new Error(message);
}

function selectFile(input, contents, filename) {
  const transfer = new DataTransfer();
  transfer.items.add(new File([contents], filename, { type: "application/json" }));
  input.files = transfer.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

async function run() {
  try {
    const dialog = document.querySelector("#first-run-audio-setup");
    const notNow = document.querySelector("#first-run-audio-setup-not-now");
    const dismiss = document.querySelector("#first-run-audio-setup-dismiss");
    const localeSelect = document.querySelector("#first-run-audio-setup-locale");
    const opener = document.querySelector("#audio-setup-open");
    const languageLabel = document.querySelector("#first-run-audio-setup-locale-label");
    const packInput = document.querySelector("#first-run-audio-setup-import");
    const localeStatus = document.querySelector("#first-run-audio-setup-locale-status");
    const phase = new URLSearchParams(location.search).get("phase");

    if (phase === "selftest") {
      assert(dialog instanceof HTMLDialogElement && !dialog.open,
        "A browser self-test query should suppress first-run onboarding.");
      assert(localStorage.getItem(storageKey) === null && localStorage.getItem(localeKey) === null,
        "Test-only suppression should not save onboarding or locale preferences.");
      assert(document.documentElement.lang === "en", "Unsupported or absent locale should fall back to English.");
      assert(window.__onboardingAudioContextCreates === 0,
        "The onboarding must not construct an AudioContext.");
      result.dataset.status = "passed";
      result.textContent = JSON.stringify({
        passed: true,
        checks: ["English fallback", "saved locale", "bounded local pack import", "safe text rendering", "focus and dismissal", "no AudioContext"],
        dspLoadPercent: 0,
      });
      return;
    }

    if (phase === "saved") {
      assert(localStorage.getItem(storageKey) === "1", "The explicit dismissal preference should survive reload.");
      assert(localStorage.getItem(localeKey) === "id" && document.documentElement.lang === "id",
        "The selected locale and document language should survive reload.");
      assert(opener.textContent === "Pengaturan audio & bahasa",
        "The persistent app entry point should use the saved locale.");
      assert(dialog instanceof HTMLDialogElement && !dialog.open,
        "A saved dismissal should keep first-run onboarding closed after reload.");
      const packs = JSON.parse(localStorage.getItem(packsKey) || "[]");
      assert(packs.length === 1 && packs[0].locale === "zz-Test",
        "The valid user pack should persist locally without replacing built-in packs.");
      assert(window.__onboardingAudioContextCreates === 0,
        "Locale selection and loading must not construct an AudioContext.");
      localStorage.removeItem(storageKey);
      localStorage.removeItem(localeKey);
      localStorage.removeItem(packsKey);
      const next = new URL(location.href);
      next.searchParams.set("phase", "selftest");
      next.searchParams.set("selftest", "isolated-onboarding-check");
      location.replace(next);
      return;
    }

    localStorage.removeItem(storageKey);
    localStorage.removeItem(localeKey);
    localStorage.removeItem(packsKey);
    assert(dialog instanceof HTMLDialogElement && dialog.open,
      "A first visit should open a native modal dialog.");
    assert(dialog.getAttribute("aria-labelledby") === "first-run-audio-setup-title"
      && document.getElementById("first-run-audio-setup-title"),
    "The dialog should expose its heading to assistive technology.");
    assert(dialog.getAttribute("aria-describedby") === "first-run-audio-setup-description"
      && document.getElementById("first-run-audio-setup-description"),
    "The dialog should expose its setup instructions to assistive technology.");
    assert(languageLabel.htmlFor === localeSelect.id && localeSelect.options.length === 2,
      "The language selector should have a visible associated label and built-in locales.");
    assert(packInput.accept.includes("application/json"), "Only JSON language packs should be offered for import.");
    assert(document.activeElement === notNow, "Initial focus should land on the non-persistent dismiss button.");
    assert(notNow.type === "button" && dismiss.type === "button",
      "Both dialog controls should be explicit buttons.");
    assert(document.documentElement.lang === "en"
      && dialog.querySelector("#first-run-audio-setup-title").textContent === "Try an effect on a guitar recording"
      && opener.textContent === "Audio setup & language",
    "The English locale should render the default onboarding text.");

    localeSelect.value = "id";
    localeSelect.dispatchEvent(new Event("change", { bubbles: true }));
    assert(document.documentElement.lang === "id"
      && dialog.querySelector("#first-run-audio-setup-title").textContent === "Coba efek pada rekaman gitar"
      && dialog.querySelector("#first-run-audio-setup-description").textContent.includes("tidak diunggah")
      && opener.textContent === "Pengaturan audio & bahasa"
      && localeSelect.getAttribute("aria-label") === "Bahasa"
      && localeSelect.title === "Bahasa",
    "Selecting Indonesian should translate the dialog and update the document language.");

    const bindingProbe = document.createElement("section");
    bindingProbe.innerHTML = '<button data-locale-key="onboarding.notNow"></button>'
      + '<button data-locale-key="audio.openFile">Open an audio file</button>'
      + '<button data-locale-key="audio.playProcessed">Play processed chain</button>'
      + '<label data-locale-key="processor.category">Category</label>'
      + '<option data-locale-key="processor.category.all">All categories</option>'
      + '<button data-locale-key="preset.save">Save loaded preset locally</button>'
      + '<button data-locale-key="recording.applyTone">Apply supported start tone</button>'
      + '<p data-locale-key="recording.applyToneHint"></p>'
      + '<input data-locale-aria-label="locale.label" data-locale-title="locale.importLabel"'
      + ' data-locale-placeholder="processor.searchPlaceholder">';
    const probeCatalog = createLocaleCatalog({ storage: localStorage, systemLanguages: ["en-US"] });
    assert(probeCatalog.select("id"), "The locale binding probe should select Indonesian.");
    applyLocaleBindings(bindingProbe, probeCatalog);
    const boundButton = bindingProbe.querySelector("button");
    const boundButtons = bindingProbe.querySelectorAll("button");
    const toneApplyButton = bindingProbe.querySelectorAll("button")[4];
    const toneApplyHint = bindingProbe.querySelector("p");
    const boundInput = bindingProbe.querySelector("input");
    assert(boundButton.textContent === "Nanti saja" && boundInput.getAttribute("aria-label") === "Bahasa"
      && boundButtons[1].textContent === "Buka file audio" && boundButtons[2].textContent === "Putar rantai efek"
      && bindingProbe.querySelector("label").textContent === "Kategori"
      && bindingProbe.querySelector("option").textContent === "Semua kategori"
      && boundButtons[3].textContent === "Simpan preset yang dimuat secara lokal"
      && toneApplyButton.textContent === "Terapkan tone awal yang didukung"
      && toneApplyHint.textContent.includes("kalibrasi perangkat")
      && boundInput.title === "Impor paket bahasa (JSON)"
      && boundInput.placeholder === "mis. chorus, kompresor",
    "Locale bindings should update text, accessible names, tooltips, and placeholders on the UI thread.");

    const dynamicProbe = document.createElement("section");
    const descriptorResponse = await fetch("/web/effect-descriptors.json");
    assert(descriptorResponse.ok, "The browser test should load the checked-in effect descriptor manifest.");
    const descriptorManifest = await descriptorResponse.json();
    const appResponse = await fetch("/web/index.html");
    assert(appResponse.ok, "The browser test should inspect the production app markup.");
    const appDocument = new DOMParser().parseFromString(await appResponse.text(), "text/html");
    const productionControls = [...appDocument.querySelectorAll(
      "input[data-effect-descriptor][data-effect-parameter], select[data-effect-descriptor][data-effect-parameter]",
    )];
    const visibleParameters = descriptorManifest.effects.flatMap((descriptor) =>
      descriptor.parameters.filter((parameter) => parameter.editorVisible)
        .map((parameter) => ({ descriptor, parameter })));
    const missingProductionLabels = visibleParameters.filter(({ descriptor, parameter }) => {
        const control = productionControls.find((candidate) =>
          candidate.dataset.effectDescriptor === descriptor.id &&
          candidate.dataset.effectParameter === parameter.key);
        return !control?.closest("label")?.querySelector("span");
    }).map(({ descriptor, parameter }) => `${descriptor.id}.${parameter.key}`);
    assert(productionControls.length >= visibleParameters.length &&
      missingProductionLabels.length === 0,
    `Every production descriptor parameter should have a localizable visible label: ` +
      `${productionControls.length}/${visibleParameters.length}, missing ${missingProductionLabels.join(", ")}.`);
    const effectPanel = appDocument.querySelector("#output-dsp-title")?.closest(".effect-parameter-group");
    assert(effectPanel, "The production post-chain output controls should be present for localization coverage.");
    const unresolvedPanelText = [];
    for (const label of effectPanel.querySelectorAll("label:not(.effect-row)")) {
      if (label.querySelector("[data-effect-descriptor][data-effect-parameter]")) continue;
      const walker = appDocument.createTreeWalker(label, NodeFilter.SHOW_TEXT);
      let textNode = walker.nextNode();
      while (textNode) {
        const text = textNode.textContent.trim();
        const parent = textNode.parentElement;
        if (text && !parent.closest("[data-locale-key]") &&
            !parent.closest("output, small, option, button, script, style")) {
          unresolvedPanelText.push(`${label.htmlFor || label.className || "label"}: ${text}`);
        }
        textNode = walker.nextNode();
      }
    }
    const unresolvedPanelOptions = [...effectPanel.querySelectorAll("select:not(#effect-scene-slot):not([data-effect-descriptor]) option")]
      .filter((option) => !option.hasAttribute("data-locale-key"))
      .map((option) => `${option.parentElement.id || "select"}: ${option.textContent.trim()}`);
    const unresolvedPanelAria = [...effectPanel.querySelectorAll("[aria-label]")]
      .filter((element) => !element.hasAttribute("data-locale-aria-label"))
      .map((element) => `${element.id || element.className || element.tagName}: ${element.getAttribute("aria-label")}`);
    assert(unresolvedPanelText.length === 0 && unresolvedPanelOptions.length === 0 &&
      unresolvedPanelAria.length === 0,
    `Unlocalized post-chain output labels/options/ARIA remain: labels=${unresolvedPanelText.length} ` +
      `${unresolvedPanelText.slice(0, 80).join(" | ")}; options=${unresolvedPanelOptions.length} ` +
      `${unresolvedPanelOptions.slice(0, 80).join(" | ")}; aria=${unresolvedPanelAria.length} ` +
      `${unresolvedPanelAria.slice(0, 80).join(" | ")}.`);
    const panelCatalog = createLocaleCatalog({
      storage: { getItem: () => null, setItem: () => {} },
      systemLanguages: ["en-US"],
    });
    const panelControls = [...effectPanel.querySelectorAll("input, select, textarea")];
    const panelValuesBeforeLocale = panelControls.map((control) => ({
      value: control.value,
      checked: control.checked,
      selectedIndex: control.selectedIndex,
    }));
    applyLocaleBindings(effectPanel, panelCatalog);
    assert(panelCatalog.select("id"), "The effect-panel locale test should select Indonesian.");
    applyLocaleBindings(effectPanel, panelCatalog);
    const panelLocalePacks = panelCatalog.available.filter((pack) =>
      pack.locale === "en" || pack.locale === "id");
    const unresolvedLocaleKeys = [...effectPanel.querySelectorAll("[data-locale-key], [data-locale-aria-label]")]
      .map((element) => element.getAttribute("data-locale-key") ||
        element.getAttribute("data-locale-aria-label"))
      .filter((key) => panelLocalePacks.some((pack) => typeof pack.messages[key] !== "string"));
    const localizedEnableModulation = effectPanel.querySelector(
      '[data-locale-key="effect.output.enableModulation"]');
    assert(unresolvedLocaleKeys.length === 0 && panelControls.every((control, index) =>
      control.value === panelValuesBeforeLocale[index].value &&
      control.checked === panelValuesBeforeLocale[index].checked &&
      control.selectedIndex === panelValuesBeforeLocale[index].selectedIndex) &&
      localizedEnableModulation?.textContent === panelCatalog.get("effect.output.enableModulation"),
    `Post-chain output locale switching should have EN/ID keys and preserve control state: ${unresolvedLocaleKeys.join(", ")}.`);
    const rigWidthPanel = appDocument.querySelector("#prime-rig-width-title")?.closest(".effect-parameter-group");
    const rigWidthKeys = [
      "prime.rigWidth.title",
      "prime.rigWidth.description",
      "prime.rigWidth.control",
      "prime.rigWidth.reset",
    ];
    const rigWidthLocalePacks = panelCatalog.available.filter((pack) =>
      pack.locale === "en" || pack.locale === "id");
    const rigWidthControls = [...(rigWidthPanel?.querySelectorAll("input, select, textarea") ?? [])];
    const rigWidthValuesBeforeLocale = rigWidthControls.map((control) => ({
      value: control.value,
      checked: control.checked,
      selectedIndex: control.selectedIndex,
    }));
    assert(rigWidthPanel && rigWidthLocalePacks.length === 2 && rigWidthKeys.every((key) =>
      rigWidthLocalePacks.every((pack) => typeof pack.messages[key] === "string")) &&
      [...rigWidthPanel.querySelectorAll("[data-locale-key]")].every((element) =>
        rigWidthKeys.includes(element.getAttribute("data-locale-key"))) &&
      rigWidthPanel.querySelectorAll("[data-locale-key]").length === rigWidthKeys.length,
    "Prime Rig Width headings, help, control, and reset labels should be localized in both built-in packs.");
    applyLocaleBindings(rigWidthPanel, panelCatalog);
    assert(rigWidthPanel.querySelector("#prime-rig-width-title").textContent ===
      panelCatalog.get("prime.rigWidth.title") &&
      rigWidthPanel.querySelector("label span").textContent ===
        panelCatalog.get("prime.rigWidth.control") &&
      rigWidthPanel.querySelector("#prime-rig-width-reset").textContent ===
        panelCatalog.get("prime.rigWidth.reset"),
    "Prime Rig Width should render its Indonesian strings.");
    assert(panelCatalog.select("en"), "The Prime Rig Width locale test should select English.");
    applyLocaleBindings(rigWidthPanel, panelCatalog);
    assert(rigWidthPanel.querySelector("#prime-rig-width-title").textContent ===
      panelCatalog.get("prime.rigWidth.title") && rigWidthControls.every((control, index) =>
        control.value === rigWidthValuesBeforeLocale[index].value &&
        control.checked === rigWidthValuesBeforeLocale[index].checked &&
        control.selectedIndex === rigWidthValuesBeforeLocale[index].selectedIndex),
    "Switching Prime Rig Width locale should update its title and preserve control state.");
    assert(panelCatalog.select("id"), "The Prime Rig Width locale test should restore Indonesian.");
    applyLocaleBindings(rigWidthPanel, panelCatalog);
    const primeBlockEditPanel = appDocument.querySelector("#phase-invert-target")?.closest(".effect-parameter-group");
    const primeBlockEditKeys = [
      "prime.blockEdit.ariaLabel",
      "prime.blockEdit.title",
      "prime.blockEdit.target",
      "prime.blockEdit.mix",
      "prime.blockEdit.invertEnabled",
      "prime.blockEdit.mixHint",
      "prime.blockEdit.phaseInvertHint",
    ];
    const primeBlockEditLocalePacks = panelCatalog.available.filter((pack) =>
      pack.locale === "en" || pack.locale === "id");
    const primeBlockEditTarget = primeBlockEditPanel?.querySelector("#phase-invert-target");
    if (primeBlockEditTarget && primeBlockEditTarget.options.length === 0) {
      const sampleTarget = appDocument.createElement("option");
      sampleTarget.value = "test-drive-stage";
      sampleTarget.textContent = "Project test drive stage";
      primeBlockEditTarget.append(sampleTarget);
    }
    if (primeBlockEditTarget?.options.length) primeBlockEditTarget.selectedIndex = 0;
    const primeBlockMix = primeBlockEditPanel?.querySelector("#block-mix-percent");
    const primePhaseInvert = primeBlockEditPanel?.querySelector("#phase-invert-enabled");
    if (primeBlockMix) primeBlockMix.value = "73";
    if (primePhaseInvert) primePhaseInvert.checked = true;
    const primeBlockEditControls = [primeBlockEditTarget, primeBlockMix, primePhaseInvert].filter(Boolean);
    const primeBlockEditStateBeforeLocale = primeBlockEditControls.map((control) => ({
      value: control.value,
      checked: control.checked,
      selectedIndex: control.selectedIndex,
    }));
    assert(primeBlockEditPanel && primeBlockEditLocalePacks.length === 2 &&
      primeBlockEditKeys.every((key) => primeBlockEditLocalePacks.every((pack) =>
        typeof pack.messages[key] === "string")) &&
      primeBlockEditPanel.querySelectorAll("[data-locale-key]").length === 6 &&
      primeBlockEditPanel.getAttribute("data-locale-aria-label") ===
        "prime.blockEdit.ariaLabel" && primeBlockEditControls.length === 3,
    "Prime Advanced Block Edit labels, hints, ARIA, and both built-in locale packs should be covered.");
    applyLocaleBindings(primeBlockEditPanel.parentElement, panelCatalog);
    assert(primeBlockEditPanel.getAttribute("aria-label") ===
      panelCatalog.get("prime.blockEdit.ariaLabel") &&
      primeBlockEditPanel.querySelector("h3").textContent ===
        panelCatalog.get("prime.blockEdit.title") &&
      primeBlockEditPanel.querySelector("#block-mix-note").textContent.includes(
        "Campuran linear per tahap buatan proyek") &&
      primeBlockEditPanel.querySelector("#phase-invert-note").textContent.startsWith(
        "Default-nya mati"),
    "Prime Advanced Block Edit should render Indonesian labels, accessible name, and help text.");
    assert(panelCatalog.select("en"), "The Prime Advanced Block Edit locale test should select English.");
    applyLocaleBindings(primeBlockEditPanel.parentElement, panelCatalog);
    assert(primeBlockEditPanel.getAttribute("aria-label") ===
      panelCatalog.get("prime.blockEdit.ariaLabel") && primeBlockEditControls.every((control, index) =>
        control.value === primeBlockEditStateBeforeLocale[index].value &&
        control.checked === primeBlockEditStateBeforeLocale[index].checked &&
        control.selectedIndex === primeBlockEditStateBeforeLocale[index].selectedIndex),
    "Switching Advanced Block Edit locale should preserve target, Mix, and polarity state.");
    assert(panelCatalog.select("id"), "The Prime Advanced Block Edit locale test should restore Indonesian.");
    applyLocaleBindings(primeBlockEditPanel.parentElement, panelCatalog);
    const primeGlobalEqPanel = appDocument.querySelector("#prime-global-eq-title")?.closest(".global-output-setting");
    const primeGlobalEqLocalePacks = panelCatalog.available.filter((pack) =>
      pack.locale === "en" || pack.locale === "id");
    const primeGlobalEqKeys = [
      "prime.globalEq.title",
      "prime.globalEq.description",
      "prime.globalEq.browserProfile",
      "prime.globalEq.profile.quarterInch",
      "prime.globalEq.profile.xlr",
      "prime.globalEq.reset",
      "prime.globalEq.state.on",
      "prime.globalEq.state.off",
      "prime.globalEq.profileLabel.quarterInch",
      "prime.globalEq.profileLabel.xlr",
      "prime.globalEq.eqOn",
      "prime.globalEq.outputLevel",
      "prime.globalEq.lowBandMode",
      "prime.globalEq.highBandMode",
      "prime.globalEq.mode.shelf",
      "prime.globalEq.mode.cut",
      ...Array.from({ length: 4 }, (_, index) => {
        const band = `prime.globalEq.band${index + 1}`;
        return [band, `${band}.frequency`, `${band}.gain`, `${band}.quality`];
      }).flat(),
    ];
    const primeGlobalEqProfileControl = primeGlobalEqPanel?.querySelector(
      "#prime-global-eq-browser-profile",
    );
    const primeGlobalEqProfileBeforeLocale = {
      value: primeGlobalEqProfileControl?.value,
      selectedIndex: primeGlobalEqProfileControl?.selectedIndex,
    };
    const missingPrimeGlobalEqKeys = primeGlobalEqKeys.filter((key) =>
      !primeGlobalEqLocalePacks.every((pack) => typeof pack.messages[key] === "string"));
    assert(primeGlobalEqPanel && primeGlobalEqLocalePacks.length === 2 &&
      missingPrimeGlobalEqKeys.length === 0 &&
      primeGlobalEqPanel.querySelectorAll("[data-locale-key]").length === 6 &&
      primeGlobalEqProfileControl &&
      primeGlobalEqProfileControl.closest("label")?.querySelector("span[data-locale-key]"),
    `Prime Global EQ static controls and locale keys should be covered by both built-in packs: ${JSON.stringify({
      missingPrimeGlobalEqKeys,
      localeBindingCount: primeGlobalEqPanel?.querySelectorAll("[data-locale-key]").length,
      profileControl: Boolean(primeGlobalEqProfileControl),
      localePackCount: primeGlobalEqLocalePacks.length,
    })}`);
    applyLocaleBindings(primeGlobalEqPanel, panelCatalog);
    assert(primeGlobalEqPanel.querySelector("#prime-global-eq-title").textContent ===
      panelCatalog.get("prime.globalEq.title") &&
      primeGlobalEqPanel.querySelector("#prime-global-eq-reset").textContent ===
        panelCatalog.get("prime.globalEq.reset") &&
      primeGlobalEqProfileControl.closest("label").querySelector("span").textContent ===
        panelCatalog.get("prime.globalEq.browserProfile") &&
      primeGlobalEqProfileControl.options[0].textContent ===
        panelCatalog.get("prime.globalEq.profile.quarterInch") &&
      primeGlobalEqProfileControl.options[1].textContent ===
        panelCatalog.get("prime.globalEq.profile.xlr"),
    "Prime Global EQ static settings should render Indonesian labels and profile choices.");
    assert(panelCatalog.select("en"), "The Prime Global EQ locale test should select English.");
    applyLocaleBindings(primeGlobalEqPanel, panelCatalog);
    assert(primeGlobalEqProfileControl.value === primeGlobalEqProfileBeforeLocale.value &&
      primeGlobalEqProfileControl.selectedIndex === primeGlobalEqProfileBeforeLocale.selectedIndex &&
      primeGlobalEqPanel.querySelector("#prime-global-eq-title").textContent ===
        panelCatalog.get("prime.globalEq.title"),
    "Switching Prime Global EQ locale should preserve its selected browser profile.");
    assert(panelCatalog.select("id"), "The Prime Global EQ locale test should restore Indonesian.");
    applyLocaleBindings(primeGlobalEqPanel, panelCatalog);
    const namPanel = appDocument.querySelector("#nam-model-panel");
    const namLocalePacks = panelCatalog.available.filter((pack) =>
      pack.locale === "en" || pack.locale === "id");
    const namKeys = [
      "nam.eyebrow", "nam.title", "nam.slot.one", "nam.slot.two",
      "nam.status.empty", "nam.load", "nam.fileHint",
      "nam.quality.label", "nam.quality.full", "nam.quality.lite", "nam.quality.help",
      "nam.controls.ariaLabel", "nam.controls.enable", "nam.compensation.label",
      "nam.toneTilt.label", "nam.transitionHelp", "nam.status.loaded",
      "nam.status.quality.choose", "nam.status.quality.stopPlayback",
      "nam.status.qualityReloadRejected", "nam.status.loadRejected",
      "nam.status.replacementRejected", "nam.status.quality.full",
      "nam.status.quality.lite", "nam.status.quality.liteUnsupported",
      "nam.status.enabled", "nam.status.bypassed", "nam.status.hashUnavailable",
      "nam.status.normalization.on", "nam.status.normalization.off",
      "nam.status.ampEq.on", "nam.status.ampEq.off",
    ];
    const namControls = [...(namPanel?.querySelectorAll("input, select") ?? [])];
    const namSlotPanels = [...(namPanel?.querySelectorAll("[data-nam-slot]") ?? [])];
    const namSlotControlCounts = namSlotPanels.map((slot) =>
      slot.querySelectorAll("input, select").length);
    const namControlState = namControls.map((control) => ({
      value: control.value,
      checked: control.checked,
      selectedIndex: control.selectedIndex,
      disabled: control.disabled,
    }));
    const missingNamKeys = namKeys.filter((key) =>
      !namLocalePacks.every((pack) => typeof pack.messages[key] === "string"));
    assert(namPanel && namLocalePacks.length === 2 && missingNamKeys.length === 0 &&
      namPanel.querySelectorAll("[data-locale-key]").length === 24 &&
      namPanel.getAttribute("data-locale-aria-label") === "nam.controls.ariaLabel" &&
      namControls.length === 10 && namSlotPanels.length === 2 &&
      namSlotPanels.map((slot) => slot.dataset.namSlot).join(",") === "0,1" &&
      namSlotControlCounts.every((count) => count === 5),
    `Browser NAM panel labels, controls, and both locale packs should be covered: ${JSON.stringify({
      missingNamKeys,
      localeBindingCount: namPanel?.querySelectorAll("[data-locale-key]").length,
      controlCount: namControls.length,
      slotCount: namSlotPanels.length,
      slotControlCounts: namSlotControlCounts,
      localePackCount: namLocalePacks.length,
    })}`);
    applyLocaleBindings(namPanel.parentElement, panelCatalog);
    assert(namPanel.querySelector("h3").textContent === panelCatalog.get("nam.title") &&
      namPanel.querySelector("#nam-model-quality").options[0].textContent ===
        panelCatalog.get("nam.quality.full") &&
      namPanel.querySelector("#nam-model-quality").options[1].textContent ===
        panelCatalog.get("nam.quality.lite") &&
      namPanel.getAttribute("aria-label") === panelCatalog.get("nam.controls.ariaLabel"),
    "Browser NAM controls should render Indonesian labels, quality options, and accessible name.");
    assert(panelCatalog.select("en"), "The browser NAM locale test should select English.");
    applyLocaleBindings(namPanel.parentElement, panelCatalog);
    assert(namControls.every((control, index) =>
      control.value === namControlState[index].value &&
      control.checked === namControlState[index].checked &&
      control.selectedIndex === namControlState[index].selectedIndex &&
      control.disabled === namControlState[index].disabled) &&
      namPanel.querySelector("h3").textContent === panelCatalog.get("nam.title"),
    "Switching browser NAM locale should preserve quality, enable, and range control state.");
    assert(panelCatalog.select("id"), "The browser NAM locale test should restore Indonesian.");
    applyLocaleBindings(namPanel.parentElement, panelCatalog);
    let liveInput = null;
    let liveSelect = null;
    for (const descriptor of descriptorManifest.effects) {
      for (const parameter of descriptor.parameters) {
        if (!parameter.editorVisible) continue;
        const label = document.createElement("label");
        const labelText = document.createElement("span");
        labelText.textContent = parameter.label;
        const output = document.createElement("output");
        output.textContent = String(parameter.default);
        const control = parameter.kind === "choice"
          ? document.createElement("select") : document.createElement("input");
        control.dataset.effectDescriptor = descriptor.id;
        control.dataset.effectParameter = parameter.key;
        if (parameter.kind === "choice") {
          for (let value = parameter.minimum; value <= parameter.maximum; value += 1) {
            const option = document.createElement("option");
            option.value = String(value);
            option.textContent = descriptor.id === "gate-expander" && parameter.key === "mode"
              ? ["Classic Expander", "Classic Gate", "Modern Expander", "Modern Gate"][value]
              : String(value);
            control.append(option);
          }
        } else {
          control.type = "range";
          control.min = String(parameter.minimum);
          control.max = String(parameter.maximum);
          control.step = String(parameter.step);
        }
        control.value = descriptor.id === "fast-hard-gate" && parameter.key === "threshold_db"
          ? "-55" : String(parameter.default);
        if (descriptor.id === "fast-hard-gate" && parameter.key === "threshold_db") {
          liveInput = control;
        }
        if (descriptor.id === "gate-expander" && parameter.key === "mode") {
          liveSelect = control;
        }
        label.append(labelText, output, control);
        dynamicProbe.append(label);
      }
    }
    const liveStatus = document.createElement("p");
    liveStatus.id = "dynamic-status";
    liveStatus.setAttribute("role", "status");
    dynamicProbe.append(liveStatus);
    assert(liveInput && liveSelect && visibleParameters.length === 77 &&
      applyLiveLocale(dynamicProbe, probeCatalog, descriptorManifest) === visibleParameters.length,
    "The live locale binder should cover all current descriptor-backed parameters.");
    liveSelect.value = "2";
    const audioUiState = { playing: true, enabled: [true, false, true] };
    setLocalizedStatus(liveStatus, probeCatalog, "recording.status.applySuccess");
    listenForLiveLocaleChanges({
      eventTarget: window,
      root: dynamicProbe,
      catalog: probeCatalog,
      getManifest: () => descriptorManifest,
    });
    window.dispatchEvent(new CustomEvent(LIVE_LOCALE_CHANGE_EVENT, {
      detail: { locale: "id" },
    }));
    assert(dynamicProbe.querySelector("label span").textContent === "Ambang"
      && liveSelect.options[0].textContent === "Expander klasik"
      && liveSelect.options[2].textContent === "Expander modern"
      && liveStatus.textContent.includes("diterapkan melalui jalur scene yang ada")
      && liveInput.value === "-55" && liveSelect.value === "2"
      && audioUiState.playing && JSON.stringify(audioUiState.enabled) === "[true,false,true]"
      && window.__onboardingAudioContextCreates === 0,
    "Locale changes should translate dynamic effect parameters and status without changing live UI/audio state.");
    window.dispatchEvent(new CustomEvent(LIVE_LOCALE_CHANGE_EVENT, {
      detail: { locale: "en" },
    }));
    assert(dynamicProbe.querySelector("label span").textContent === "Threshold"
      && liveSelect.options[2].textContent === "Modern Expander"
      && liveStatus.textContent.includes("Applied the supported browser start-tone subset")
      && liveInput.value === "-55" && liveSelect.value === "2",
    "Returning to English should restore parameter and status labels while preserving current control values.");

    const unsafeTitle = "<img src=x onerror=window.__localeXss=1>";
    const validPack = JSON.stringify({
      version: 1,
      locale: "zz-Test",
      name: "Test pack",
      messages: {
        "onboarding.title": unsafeTitle,
        "locale.imported": "Test pack loaded",
      },
    });
    selectFile(packInput, validPack, "test-language.json");
    await waitForCondition(() => document.documentElement.lang === "zz-Test"
      && localeStatus.textContent === "Test pack loaded", "A valid local language pack should load.");
    assert(liveStatus.textContent.includes("Applied the supported browser start-tone subset")
      && dynamicProbe.querySelector("label span").textContent === "Threshold",
    "A custom pack without app strings should apply the English fallback to dynamic status and effect parameters.");
    const title = dialog.querySelector("#first-run-audio-setup-title");
    assert(title.textContent === unsafeTitle && !title.querySelector("img") && !window.__localeXss,
      "Imported strings must be rendered as text, never interpreted as HTML.");
    assert(dialog.querySelector("#first-run-audio-setup-not-now").textContent === "Not now",
      "Missing custom messages should fall back to English.");

    selectFile(packInput, "{" + " ".repeat(16384), "oversized.json");
    await waitForCondition(() => localeStatus.textContent.includes("invalid or exceeds"),
      "An oversized pack should show an error without replacing the current locale.");
    assert(document.documentElement.lang === "zz-Test", "An invalid import must retain the last valid pack.");
    localeStatus.textContent = "";
    selectFile(packInput, "{", "malformed.json");
    await waitForCondition(() => localeStatus.textContent.includes("invalid or exceeds"),
      "Malformed JSON should report an accessible status message.");
    assert(JSON.parse(localStorage.getItem(packsKey)).length === 1,
      "Malformed JSON must not overwrite a previously imported valid pack.");

    localeSelect.value = "id";
    localeSelect.dispatchEvent(new Event("change", { bubbles: true }));
    localeSelect.focus();
    assert(document.activeElement === localeSelect,
      "The visible language selector should accept keyboard focus.");
    notNow.focus();
    const focusDismiss = waitForFocus(dismiss);
    result.dataset.status = "waiting-for-tab";
    await focusDismiss;
    assert(document.activeElement === dismiss,
      "Tab from the non-persistent button should reach the explicit dismissal control.");
    dismiss.focus();
    const escaped = waitForClose(dialog);
    result.dataset.status = "waiting-for-escape";
    await escaped;
    assert(localStorage.getItem(storageKey) === null,
      "Escape should dismiss only for this visit and must not save the dismissal preference.");

    opener.click();
    assert(dialog.open, "The persistent app control should reopen the setup and language guide.");
    notNow.click();
    assert(!dialog.open && localStorage.getItem(storageKey) === null,
      "Not now should close the dialog without saving a preference.");

    opener.click();
    assert(dialog.open, "The setup guide should reopen after a non-persistent dismissal.");
    localeSelect.value = "id";
    localeSelect.dispatchEvent(new Event("change", { bubbles: true }));
    dismiss.click();
    assert(!dialog.open && localStorage.getItem(storageKey) === "1"
      && localStorage.getItem(localeKey) === "id",
    "Only explicit dismissal should persist; the selected locale should remain saved.");

    const next = new URL(location.href);
    next.searchParams.set("phase", "saved");
    location.replace(next);
  } catch (error) {
    localStorage.removeItem(storageKey);
    localStorage.removeItem(localeKey);
    localStorage.removeItem(packsKey);
    result.dataset.status = "failed";
    result.textContent = error?.stack || String(error);
  }
}

run();
