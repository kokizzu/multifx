import {
  applyLocaleBindings,
  createLocaleCatalog,
  MAX_LOCALE_PACK_BYTES,
} from "./localization.mjs";
import { LIVE_LOCALE_CHANGE_EVENT } from "./live_localization.mjs";

const preferenceKey = "multifx.firstRunAudioSetup.dismissed.v1";
const localeStorage = {
  getItem(key) { return window.localStorage.getItem(key); },
  setItem(key, value) { window.localStorage.setItem(key, value); },
};
const localization = createLocaleCatalog({
  storage: localeStorage,
  systemLanguages: navigator.languages ?? [navigator.language],
});

const dialog = document.createElement("dialog");
dialog.id = "first-run-audio-setup";
dialog.className = "setup-dialog";
dialog.setAttribute("aria-labelledby", "first-run-audio-setup-title");
dialog.setAttribute("aria-describedby", "first-run-audio-setup-description");
dialog.innerHTML = `
  <p id="first-run-audio-setup-eyebrow" class="eyebrow" data-locale-key="onboarding.eyebrow"></p>
  <h2 id="first-run-audio-setup-title" data-locale-key="onboarding.title"></h2>
  <p id="first-run-audio-setup-description" data-locale-key="onboarding.description"></p>
  <ol>
    <li id="first-run-audio-setup-step-open" data-locale-key="onboarding.step.open"></li>
    <li id="first-run-audio-setup-step-enable" data-locale-key="onboarding.step.enable"></li>
    <li id="first-run-audio-setup-step-listen" data-locale-key="onboarding.step.listen"></li>
  </ol>
  <p id="first-run-audio-setup-hint" class="hint" data-locale-key="onboarding.hint"></p>
  <div class="setup-locale" aria-describedby="first-run-audio-setup-locale-status">
    <label id="first-run-audio-setup-locale-label" for="first-run-audio-setup-locale" data-locale-key="locale.label"></label>
    <select id="first-run-audio-setup-locale" data-locale-aria-label="locale.label" data-locale-title="locale.label"></select>
    <label id="first-run-audio-setup-import-label" class="file-picker" for="first-run-audio-setup-import" data-locale-key="locale.importLabel"></label>
    <input id="first-run-audio-setup-import" type="file" accept=".json,application/json" data-locale-aria-label="locale.importLabel" hidden>
    <p id="first-run-audio-setup-locale-status" class="hint" role="status" aria-live="polite"></p>
  </div>
  <div class="setup-dialog-actions">
    <button id="first-run-audio-setup-not-now" class="button" type="button" data-locale-key="onboarding.notNow"></button>
    <button id="first-run-audio-setup-dismiss" class="button button-primary" type="button" data-locale-key="onboarding.dismiss"></button>
  </div>
`;

document.body.append(dialog);

let lastFocusedElement = null;
let importRevision = 0;
const notNowButton = dialog.querySelector("#first-run-audio-setup-not-now");
const dismissButton = dialog.querySelector("#first-run-audio-setup-dismiss");
const localeSelect = dialog.querySelector("#first-run-audio-setup-locale");
const importInput = dialog.querySelector("#first-run-audio-setup-import");
const localeStatus = dialog.querySelector("#first-run-audio-setup-locale-status");

function renderLocale() {
  document.documentElement.lang = localization.current.locale;
  applyLocaleBindings(document, localization);
}

function renderLocaleOptions() {
  const selected = localization.current.locale;
  const options = localization.available.map((pack) => {
    const option = document.createElement("option");
    option.value = pack.locale;
    option.textContent = `${pack.locale} — ${pack.name}`;
    return option;
  });
  localeSelect.replaceChildren(...options);
  localeSelect.value = selected;
}

renderLocaleOptions();
renderLocale();

function hasDismissed() {
  try {
    return window.localStorage.getItem(preferenceKey) === "1";
  } catch {
    return false;
  }
}

function openSetup() {
  if (dialog.open) return;
  lastFocusedElement = document.activeElement;
  dialog.showModal();
  notNowButton.focus();
}

function closeSetup() {
  if (dialog.open) dialog.close("later");
}

document.querySelector("#audio-setup-open")?.addEventListener("click", openSetup);

localeSelect.addEventListener("change", () => {
  if (localization.select(localeSelect.value)) {
    renderLocale();
    window.dispatchEvent(new CustomEvent(LIVE_LOCALE_CHANGE_EVENT, {
      detail: { locale: localization.current.locale, catalog: localization },
    }));
  }
  localeStatus.textContent = localization.persistenceSucceeded
    ? ""
    : localization.get("locale.notSaved");
});

importInput.addEventListener("change", async () => {
  const revision = ++importRevision;
  const file = importInput.files?.[0];
  if (!file) return;
  try {
    if (file.size > MAX_LOCALE_PACK_BYTES) throw new RangeError("Locale pack is too large.");
    const text = await file.text();
    if (revision !== importRevision) return;
    localization.import(text);
    renderLocaleOptions();
    renderLocale();
    window.dispatchEvent(new CustomEvent(LIVE_LOCALE_CHANGE_EVENT, {
      detail: { locale: localization.current.locale, catalog: localization },
    }));
    localeStatus.textContent = localization.get(
      localization.persistenceSucceeded ? "locale.imported" : "locale.notSaved",
    );
  } catch {
    if (revision === importRevision) {
      localeStatus.textContent = localization.get("locale.invalid");
    }
  } finally {
    if (revision === importRevision) importInput.value = "";
  }
});

notNowButton.addEventListener("click", closeSetup);
dismissButton.addEventListener("click", () => {
  try {
    window.localStorage.setItem(preferenceKey, "1");
  } catch {
    // Private-browsing or storage restrictions should not block dismissing the guide.
  }
  closeSetup();
});

dialog.addEventListener("close", () => {
  if (lastFocusedElement instanceof HTMLElement && lastFocusedElement.isConnected) {
    lastFocusedElement.focus({ preventScroll: true });
  }
});

const isBrowserSelfTest = new URLSearchParams(window.location.search).has("selftest");
if (!isBrowserSelfTest && !hasDismissed()) openSetup();
