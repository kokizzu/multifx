import englishPack from "./locales/en.json" with { type: "json" };
import indonesianPack from "./locales/id.json" with { type: "json" };

export const LOCALE_STORAGE_KEYS = Object.freeze({
  selected: "multifx.locale.selected.v1",
  userPack: "multifx.locale.userPacks.v1",
});

export const MAX_LOCALE_PACK_BYTES = 16 * 1024;
export const MAX_LOCALE_PACKS = 8;
const MAX_STORED_PACKS_BYTES = 64 * 1024;
const MAX_MESSAGE_LENGTH = 320;
const ATTRIBUTE_BINDINGS = Object.freeze([
  ["data-locale-aria-label", "aria-label"],
  ["data-locale-title", "title"],
  ["data-locale-placeholder", "placeholder"],
  ["data-locale-label-key", "label"],
]);

const ENGLISH_MESSAGES = Object.freeze(englishPack.messages);
const INDONESIAN_MESSAGES = Object.freeze(indonesianPack.messages);

const BUILTIN_PACKS = Object.freeze([
  Object.freeze({ locale: englishPack.locale, name: englishPack.name, messages: ENGLISH_MESSAGES }),
  Object.freeze({ locale: indonesianPack.locale, name: indonesianPack.name, messages: INDONESIAN_MESSAGES }),
]);
const ALLOWED_MESSAGE_KEYS = new Set(Object.keys(ENGLISH_MESSAGES));
const BUILTIN_LOCALES = new Set(BUILTIN_PACKS.map((pack) => pack.locale));

function packBytes(text) {
  if (text.length > MAX_STORED_PACKS_BYTES) return MAX_STORED_PACKS_BYTES + 1;
  return new TextEncoder().encode(text).byteLength;
}

function canonicalLocale(value) {
  if (typeof value !== "string" || value.length > 35 ||
      !/^[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8}){0,4}$/.test(value)) {
    throw new TypeError("Locale ID is invalid.");
  }
  try {
    return Intl.getCanonicalLocales(value)[0];
  } catch {
    throw new TypeError("Locale ID is invalid.");
  }
}

function plainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value) &&
    Object.getPrototypeOf(value) === Object.prototype;
}

export function parseLocalePack(text) {
  if (typeof text !== "string") throw new TypeError("Locale pack must be JSON text.");
  if (packBytes(text) > MAX_LOCALE_PACK_BYTES) {
    throw new RangeError(`Locale pack exceeds the ${MAX_LOCALE_PACK_BYTES}-byte size limit.`);
  }

  let parsed;
  try {
    parsed = JSON.parse(text);
  } catch {
    throw new TypeError("Locale pack contains invalid JSON.");
  }
  if (!plainObject(parsed) || parsed.version !== 1 ||
      Object.keys(parsed).length !== 4 ||
      !Object.hasOwn(parsed, "locale") || !Object.hasOwn(parsed, "name") ||
      !Object.hasOwn(parsed, "messages")) {
    throw new TypeError("Locale pack schema is unsupported.");
  }

  const locale = canonicalLocale(parsed.locale);
  if (BUILTIN_LOCALES.has(locale)) {
    throw new TypeError("Built-in locale packs cannot be overridden.");
  }
  if (typeof parsed.name !== "string" || parsed.name.trim().length < 1 ||
      parsed.name.trim().length > 48 || /[\u0000-\u001f\u007f]/.test(parsed.name)) {
    throw new TypeError("Locale pack name length is invalid.");
  }
  if (!plainObject(parsed.messages)) throw new TypeError("Locale pack messages must be an object.");

  const messageEntries = Object.entries(parsed.messages);
  if (messageEntries.length < 1 || messageEntries.length > ALLOWED_MESSAGE_KEYS.size) {
    throw new RangeError("Locale pack message count is invalid.");
  }
  const messages = {};
  for (const [key, value] of messageEntries) {
    if (!ALLOWED_MESSAGE_KEYS.has(key)) throw new TypeError(`Locale pack contains an unsupported message key: ${key}`);
    if (typeof value !== "string" || value.trim().length < 1 ||
        value.length > MAX_MESSAGE_LENGTH || /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(value)) {
      throw new RangeError(`Locale pack message length is invalid for ${key}.`);
    }
    messages[key] = value;
  }

  return Object.freeze({
    version: 1,
    locale,
    name: parsed.name.trim(),
    messages: Object.freeze(messages),
  });
}

function safeRead(storage, key) {
  try {
    return storage?.getItem(key) ?? null;
  } catch {
    return null;
  }
}

function safeWrite(storage, key, value) {
  try {
    if (typeof storage?.setItem !== "function") return false;
    storage.setItem(key, value);
    return true;
  } catch {
    return false;
  }
}

function readUserPacks(storage) {
  const stored = safeRead(storage, LOCALE_STORAGE_KEYS.userPack);
  if (!stored || typeof stored !== "string" || packBytes(stored) > MAX_STORED_PACKS_BYTES) return [];
  try {
    const parsed = JSON.parse(stored);
    if (!Array.isArray(parsed) || parsed.length > MAX_LOCALE_PACKS) return [];
    const result = [];
    for (const candidate of parsed) {
      try {
        const pack = parseLocalePack(JSON.stringify(candidate));
        const previous = result.findIndex((item) => item.locale === pack.locale);
        if (previous >= 0) result[previous] = pack;
        else result.push(pack);
      } catch {
        // Keep other valid packs available if a stored user pack was edited or damaged.
      }
    }
    return result;
  } catch {
    return [];
  }
}

function availablePacks(userPacks) {
  return [...BUILTIN_PACKS, ...userPacks];
}

function negotiateLocale(candidate, packs) {
  if (typeof candidate !== "string") return null;
  let normalized;
  try {
    normalized = canonicalLocale(candidate);
  } catch {
    return null;
  }
  const exact = packs.find((pack) => pack.locale.toLowerCase() === normalized.toLowerCase());
  if (exact) return exact.locale;
  const primary = normalized.split("-")[0].toLowerCase();
  return packs.find((pack) => pack.locale.toLowerCase() === primary)?.locale ?? null;
}

function initialLocale(storage, systemLanguages, packs) {
  const stored = safeRead(storage, LOCALE_STORAGE_KEYS.selected);
  if (typeof stored === "string") {
    const selected = negotiateLocale(stored, packs);
    if (selected) return selected;
  }
  for (const language of systemLanguages) {
    const negotiated = negotiateLocale(language, packs);
    if (negotiated) return negotiated;
  }
  return "en";
}

export function createLocaleCatalog({ storage, systemLanguages = [] } = {}) {
  const customPacks = readUserPacks(storage);
  let selectedLocale = initialLocale(storage, systemLanguages, availablePacks(customPacks));
  let persistenceSucceeded = false;

  function packFor(locale = selectedLocale) {
    return availablePacks(customPacks).find((pack) => pack.locale === locale) ?? BUILTIN_PACKS[0];
  }

  return Object.freeze({
    get current() { return packFor(); },
    get available() { return availablePacks(customPacks); },
    get persistenceSucceeded() { return persistenceSucceeded; },
    get(key) {
      return packFor().messages[key] ?? ENGLISH_MESSAGES[key] ?? "";
    },
    select(locale) {
      if (typeof locale !== "string" ||
          !availablePacks(customPacks).some((pack) => pack.locale === locale)) return false;
      selectedLocale = locale;
      persistenceSucceeded = safeWrite(storage, LOCALE_STORAGE_KEYS.selected, selectedLocale);
      return true;
    },
    import(text) {
      const pack = parseLocalePack(text);
      const existingIndex = customPacks.findIndex((candidate) => candidate.locale === pack.locale);
      if (existingIndex < 0 && customPacks.length >= MAX_LOCALE_PACKS) {
        throw new RangeError(`At most ${MAX_LOCALE_PACKS} custom locale packs can be stored.`);
      }
      const next = customPacks.slice();
      if (existingIndex < 0) next.push(pack);
      else next[existingIndex] = pack;
      const serialized = JSON.stringify(next);
      if (packBytes(serialized) > MAX_STORED_PACKS_BYTES) {
        throw new RangeError("Stored locale packs exceed the total size limit.");
      }
      customPacks.splice(0, customPacks.length, ...next);
      const packSaved = safeWrite(storage, LOCALE_STORAGE_KEYS.userPack, serialized);
      selectedLocale = pack.locale;
      persistenceSucceeded = safeWrite(storage, LOCALE_STORAGE_KEYS.selected, selectedLocale) && packSaved;
      return pack;
    },
  });
}

export function applyLocaleBindings(root, catalog) {
  if (!root || typeof root.querySelectorAll !== "function" || !catalog) return;
  for (const element of root.querySelectorAll("[data-locale-key]")) {
    element.textContent = catalog.get(element.getAttribute("data-locale-key"));
  }
  for (const [dataAttribute, targetAttribute] of ATTRIBUTE_BINDINGS) {
    for (const element of root.querySelectorAll(`[${dataAttribute}]`)) {
      element.setAttribute(targetAttribute, catalog.get(element.getAttribute(dataAttribute)));
    }
  }
}
