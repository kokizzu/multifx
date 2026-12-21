import { applyLocaleBindings } from "./localization.mjs";

export const LIVE_LOCALE_CHANGE_EVENT = "multifx-locale-change";

function interpolate(message, values, catalog) {
  return message.replace(/\{([A-Za-z0-9_]+)\}/gu, (placeholder, key) =>
    Object.hasOwn(values, key)
      ? (values[key] && typeof values[key] === "object" &&
        typeof values[key].localeKey === "string"
        ? catalog.get(values[key].localeKey) : String(values[key]))
      : placeholder);
}

function camelKey(value) {
  const words = String(value).trim().split(/[^A-Za-z0-9]+/u).filter(Boolean);
  if (words.length === 0) return "";
  return words[0].toLowerCase() + words.slice(1)
    .map((word) => word[0].toUpperCase() + word.slice(1).toLowerCase()).join("");
}

function setTextMessage(element, catalog, key, values = {}) {
  if (!element) return;
  delete element.dataset.localeKey;
  element.dataset.localeMessageKey = key;
  element.dataset.localeMessageValues = JSON.stringify(values);
  element.textContent = interpolate(catalog.get(key), values, catalog);
}

export function setLocalizedStatus(element, catalog, key, values = {}) {
  setTextMessage(element, catalog, key, values);
}

export function setUnlocalizedStatus(element, message) {
  if (!element) return;
  delete element.dataset.localeKey;
  delete element.dataset.localeMessageKey;
  delete element.dataset.localeMessageValues;
  element.textContent = String(message ?? "");
}

export function refreshLocalizedStatuses(root, catalog) {
  if (!root?.querySelectorAll || !catalog) return;
  for (const element of root.querySelectorAll("[data-locale-message-key]")) {
    let values = {};
    try {
      values = JSON.parse(element.dataset.localeMessageValues || "{}");
    } catch {
      values = {};
    }
    setTextMessage(element, catalog, element.dataset.localeMessageKey, values);
  }
}

export function bindEffectDescriptorParameterLocales(root, manifest, catalog) {
  if (!root?.querySelectorAll || !Array.isArray(manifest?.effects) || !catalog) return 0;
  const englishMessages = catalog.available?.find((pack) => pack.locale === "en")?.messages;
  const controlsByKey = new Map([...root.querySelectorAll(
    "input[data-effect-descriptor][data-effect-parameter], select[data-effect-descriptor][data-effect-parameter]",
  )].map((control) => [
    `${control.dataset.effectDescriptor}:${control.dataset.effectParameter}`,
    control,
  ]));
  let bound = 0;
  for (const descriptor of manifest.effects) {
    for (const parameter of descriptor.parameters ?? []) {
      if (!parameter.editorVisible) continue;
      const control = controlsByKey.get(`${descriptor.id}:${parameter.key}`);
      const label = control?.closest("label")?.querySelector("span");
      const localeKey = `effect.parameter.${camelKey(parameter.label)}`;
      if (!label || !englishMessages || !Object.hasOwn(englishMessages, localeKey)) continue;
      label.dataset.localeKey = localeKey;
      label.textContent = parameter.label;
      bound += 1;
      if (control.tagName !== "SELECT") continue;
      for (const option of control.options) {
        const optionKey = `effect.option.${camelKey(option.textContent)}`;
        if (Object.hasOwn(englishMessages, optionKey)) {
          option.dataset.localeKey = optionKey;
          option.textContent = englishMessages[optionKey];
        }
      }
    }
  }
  return bound;
}

export function applyLiveLocale(root, catalog, manifest = null) {
  if (!root || !catalog) return 0;
  const document = root.ownerDocument ?? root;
  if (document.documentElement) document.documentElement.lang = catalog.current.locale;
  const bound = bindEffectDescriptorParameterLocales(root, manifest, catalog);
  applyLocaleBindings(root, catalog);
  refreshLocalizedStatuses(root, catalog);
  return bound;
}

export function listenForLiveLocaleChanges({ eventTarget, root, catalog, getManifest }) {
  if (!eventTarget?.addEventListener || !root || !catalog) return () => {};
  const onLocaleChange = (event) => {
    const locale = event?.detail?.locale;
    if (typeof locale !== "string") return;
    if (!catalog.select(locale)) {
      const sourcePack = event?.detail?.catalog?.current;
      if (sourcePack?.locale !== locale || !sourcePack?.messages) return;
      try {
        catalog.import(JSON.stringify({
          version: 1,
          locale: sourcePack.locale,
          name: sourcePack.name,
          messages: sourcePack.messages,
        }));
      } catch {
        return;
      }
    }
    applyLiveLocale(root, catalog, getManifest?.() ?? null);
  };
  eventTarget.addEventListener(LIVE_LOCALE_CHANGE_EVENT, onLocaleChange);
  return () => eventTarget.removeEventListener(LIVE_LOCALE_CHANGE_EVENT, onLocaleChange);
}
