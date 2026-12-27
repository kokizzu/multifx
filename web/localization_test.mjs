import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  applyLocaleBindings,
  createLocaleCatalog,
  LOCALE_STORAGE_KEYS,
  MAX_LOCALE_PACK_BYTES,
  parseLocalePack,
} from "./localization.mjs";

const customPack = {
  version: 1,
  locale: "zz-Test",
  name: "Test language",
  messages: {
    "onboarding.title": "A custom title",
    "locale.imported": "Test pack loaded",
  },
};

function memoryStorage(initial = {}) {
  const values = new Map(Object.entries(initial));
  return {
    getItem(key) { return values.get(key) ?? null; },
    setItem(key, value) { values.set(key, String(value)); },
    inspect(key) { return values.get(key) ?? null; },
  };
}

test("built-in locales and system language negotiation select a supported pack", () => {
  const catalog = createLocaleCatalog({
    storage: memoryStorage(),
    systemLanguages: ["id-ID", "en-US"],
  });
  assert.equal(catalog.current.locale, "id");
  assert.equal(catalog.get("onboarding.title"), "Coba efek pada rekaman gitar");
  assert.deepEqual(catalog.available.map((pack) => pack.locale), ["en", "id"]);
  assert.deepEqual(catalog.available.map((pack) => pack.name), ["English", "Bahasa Indonesia"]);
});

test("processor menus and preset-library labels have Indonesian built-in translations", () => {
  const catalog = createLocaleCatalog({ storage: memoryStorage(), systemLanguages: ["id-ID"] });
  assert.equal(catalog.get("processor.title"), "Rig & efek");
  assert.equal(catalog.get("processor.search"), "Cari efek");
  assert.equal(catalog.get("processor.category"), "Kategori");
  assert.equal(catalog.get("processor.category.all"), "Semua kategori");
  assert.equal(catalog.get("processor.searchPlaceholder"), "mis. chorus, kompresor");
  assert.equal(catalog.get("rig.active.title"), "Rig saat ini");
  assert.equal(catalog.get("rig.active.enabled.many"), "blok aktif");
  assert.equal(catalog.get("rig.catalog.title"), "Katalog efek");
  assert.equal(catalog.get("rig.change.title"), "Tambah atau ganti efek");
  assert.equal(catalog.get("rig.change.resourcesLink"), "Beban audio");
  assert.equal(catalog.get("rig.change.preview"), "Pratinjau perubahan");
  assert.equal(catalog.get("preset.libraryTitle"), "Pustaka preset lokal");
  assert.equal(catalog.get("preset.name"), "Nama preset lokal baru");
  assert.equal(catalog.get("preset.save"), "Simpan sebagai salinan lokal baru");
  assert.equal(catalog.get("preset.library.saveBoundary"),
    "Menyimpan akan membuat entri lokal baru dan tidak pernah menimpa preset tersimpan. Buka preset tersimpan untuk ditinjau, lalu pilih Terapkan untuk mengubah audio.");
});

test("the single global output control is reachable before Play in the source panel", () => {
  const html = readFileSync(new URL("./index.html", import.meta.url), "utf8");
  const source = html.slice(html.indexOf('id="source-panel"'), html.indexOf('id="play-button"'));
  assert.equal(html.split('id="output-gain-db"').length, 2);
  assert.ok(source.includes('id="output-gain-db"'));
  assert.ok(source.includes('aria-describedby="output-route-help"'));
  assert.ok(source.includes('id="output-route-help"'));
  assert.ok(html.indexOf('href="/web/nam_inspector.html"') > html.indexOf('id="nam-model-panel"'));
});

test("the production preset library separates save-copy from applying audio", () => {
  const html = readFileSync(new URL("./index.html", import.meta.url), "utf8");
  assert.match(html,
    /<label for="preset-library-name"><span data-locale-key="preset\.name">New local preset name<\/span>/);
  assert.match(html,
    /<button id="preset-library-save"[^>]*data-locale-key="preset\.save"[^>]*>Save as new local copy<\/button>/);
  assert.match(html,
    /<p id="preset-library-save-boundary"[^>]*data-locale-key="preset\.library\.saveBoundary">Saving creates a new local entry and never overwrites a saved preset\. Open a saved preset for review, then choose Apply to change audio\.<\/p>/);
  assert.ok(html.indexOf('id="preset-library-save"') <
    html.indexOf('id="preset-library-save-boundary"'));
});

test("audio, preset/share help, and target categories exist in both bounded locale packs", () => {
  const catalog = createLocaleCatalog({ storage: memoryStorage() });
  const requiredKeys = [
    "rig.active.title", "rig.active.description", "rig.active.enabled.one",
    "rig.active.enabled.many", "rig.active.empty", "rig.active.list",
    "rig.active.focus", "rig.active.edit", "rig.active.bypass", "rig.active.bypassLabel",
    "rig.catalog.title", "rig.catalog.description",
    "preset.edit.stageOrderLabel", "preset.edit.stageOrderList",
    "preset.edit.stageOrderEmpty", "preset.edit.stageOrderHelp", "preset.edit.dropBoundary",
    "rig.change.title", "rig.change.help", "rig.change.source",
    "rig.change.resourcesBeforeLink", "rig.change.resourcesLink", "rig.change.resourcesAfterLink",
    "rig.change.sourceAdd", "rig.change.target", "rig.change.chooseEffect",
    "rig.change.preview", "rig.change.keep", "rig.change.cancel",
    "rig.change.status.ready", "rig.change.status.previewAdd",
    "rig.change.status.previewReplace", "rig.change.status.stagedAdd",
    "rig.change.status.stagedReplace", "rig.change.status.kept",
    "rig.change.status.cancelled", "rig.change.status.activeSourceRequired",
    "rig.change.status.targetActive", "rig.change.status.channelLayout",
    "rig.change.status.finishFirst",
    "rig.change.status.failed",
    "rig.advanced.tools",
    "scenes.manage", "scenes.scope", "scenes.last", "scenes.wait", "scenes.empty",
    "scenes.jump", "scenes.overwrite",
    "mapping.title", "mapping.help", "mapping.switch", "mapping.saved", "mapping.failed", "mapping.reset",
    "rig.comp.title", "rig.comp.sens", "rig.comp.sustain", "rig.comp.attack",
    "rig.comp.level", "rig.comp.detector", "rig.comp.input", "rig.comp.help",
    "rig.gate.title", "rig.gate.help",
    "rig.volume.title",
    "perform.open", "perform.title", "perform.exit", "perform.release",
    "audio.source.title", "audio.source.fileHelp", "audio.source.stop",
    "audio.source.outputLevel", "audio.source.playHelp",
    "audio.status.ready", "preset.import.title", "preset.import.help.4",
    "preset.import.help.5", "preset.share.title", "preset.share.help.3",
    "preset.library.help.4", "preset.library.help.5", "preset.library.saveBoundary",
    "prime.blockEdit.category.utility", "prime.blockEdit.category.instrumentSimulation",
  ];
  for (const pack of catalog.available) {
    for (const key of requiredKeys) {
      assert.equal(Object.hasOwn(pack.messages, key), true, `${pack.locale} is missing ${key}`);
      assert.ok(pack.messages[key].length <= 320, `${pack.locale} ${key} exceeds the message bound`);
    }
  }
});

test("live locale bindings translate optgroup labels without touching option selection", () => {
  const catalog = createLocaleCatalog({ storage: memoryStorage(), systemLanguages: ["id-ID"] });
  const attributes = new Map([["data-locale-label-key", "prime.blockEdit.category.utility"]]);
  const group = {
    label: "Utility",
    getAttribute(name) { return attributes.get(name) ?? null; },
    setAttribute(name, value) {
      if (name === "label") this.label = value;
      else attributes.set(name, value);
    },
  };
  const root = {
    querySelectorAll(selector) {
      return selector === "[data-locale-key]" ? []
        : selector === "[data-locale-label-key]" ? [group] : [];
    },
  };
  const option = { value: "1", selected: true };
  applyLocaleBindings(root, catalog);
  assert.equal(group.label, "Utilitas");
  assert.equal(option.value, "1");
  assert.equal(option.selected, true);
});

test("stored locale wins over the system language and persists a later selection", () => {
  const storage = memoryStorage({ [LOCALE_STORAGE_KEYS.selected]: "en" });
  const catalog = createLocaleCatalog({ storage, systemLanguages: ["id-ID"] });
  assert.equal(catalog.current.locale, "en");
  assert.equal(catalog.select("id"), true);
  assert.equal(storage.inspect(LOCALE_STORAGE_KEYS.selected), "id");
  assert.equal(catalog.get("onboarding.title"), "Coba efek pada rekaman gitar");
});

test("bounded project-authored packs accept partial messages and canonicalize locale IDs", () => {
  const parsed = parseLocalePack(JSON.stringify(customPack));
  assert.equal(parsed.locale, "zz-Test");
  assert.equal(parsed.name, "Test language");
  assert.equal(parsed.messages["onboarding.title"], "A custom title");
  assert.equal(Object.isFrozen(parsed.messages), true);
});

test("custom packs persist, safely override a locale, and fall back to English keys", () => {
  const storage = memoryStorage();
  const first = createLocaleCatalog({ storage, systemLanguages: ["fr-FR"] });
  const imported = first.import(JSON.stringify(customPack));
  assert.equal(imported.locale, "zz-Test");
  assert.equal(first.current.locale, "zz-Test");
  assert.equal(first.get("onboarding.title"), "A custom title");
  assert.equal(first.get("onboarding.description").includes("not uploaded"), true);
  assert.equal(first.get("locale.imported"), "Test pack loaded");
  assert.equal(storage.inspect(LOCALE_STORAGE_KEYS.selected), "zz-Test");

  const second = createLocaleCatalog({ storage, systemLanguages: ["id-ID"] });
  assert.equal(second.current.locale, "zz-Test");
  assert.equal(second.get("onboarding.title"), "A custom title");
  assert.equal(second.get("onboarding.notNow"), "Not now");
});

test("invalid, oversized, or unsupported locale data falls back without replacing a valid pack", () => {
  const storage = memoryStorage();
  const catalog = createLocaleCatalog({ storage });
  catalog.import(JSON.stringify(customPack));
  const validStoredPack = storage.inspect(LOCALE_STORAGE_KEYS.userPack);

  assert.throws(() => parseLocalePack("{"), /JSON/);
  assert.throws(() => parseLocalePack("x".repeat(MAX_LOCALE_PACK_BYTES + 1)), /size/);
  assert.throws(() => parseLocalePack(JSON.stringify({ ...customPack, locale: "en" })), /built-in/i);
  assert.throws(() => parseLocalePack(JSON.stringify({
    ...customPack,
    messages: { "onboarding.title": "ok", "unexpected.key": "reject" },
  })), /key/);
  assert.throws(() => parseLocalePack(JSON.stringify({
    ...customPack,
    messages: { "onboarding.title": "x".repeat(321) },
  })), /length/);
  assert.throws(() => catalog.import("{"));
  assert.equal(storage.inspect(LOCALE_STORAGE_KEYS.userPack), validStoredPack);
});

test("corrupt stored data selects a safe built-in fallback", () => {
  const storage = memoryStorage({
    [LOCALE_STORAGE_KEYS.selected]: "missing-locale",
    [LOCALE_STORAGE_KEYS.userPack]: "{",
  });
  const catalog = createLocaleCatalog({ storage, systemLanguages: ["unsupported-ZZ"] });
  assert.equal(catalog.current.locale, "en");
  assert.equal(catalog.get("onboarding.title"), "Try an effect on a guitar recording");
  assert.equal(catalog.select("missing-locale"), false);
});

test("a malformed saved user pack does not hide a different valid saved pack", () => {
  const storage = memoryStorage({
    [LOCALE_STORAGE_KEYS.selected]: "zz-Test",
    [LOCALE_STORAGE_KEYS.userPack]: JSON.stringify(["{", customPack]),
  });
  const catalog = createLocaleCatalog({ storage });
  assert.equal(catalog.current.locale, "zz-Test");
  assert.equal(catalog.get("onboarding.title"), "A custom title");
});

test("disabled storage keeps locale and pack changes usable for the current page", () => {
  const storage = {
    getItem() { throw new Error("blocked"); },
    setItem() { throw new Error("blocked"); },
  };
  const catalog = createLocaleCatalog({ storage, systemLanguages: ["en-US"] });
  assert.equal(catalog.select("id"), true);
  assert.equal(catalog.current.locale, "id");
  assert.equal(catalog.persistenceSucceeded, false);
  catalog.import(JSON.stringify(customPack));
  assert.equal(catalog.current.locale, "zz-Test");
  assert.equal(catalog.get("onboarding.title"), "A custom title");
  assert.equal(catalog.persistenceSucceeded, false);
});

test("custom pack count is bounded and an existing locale can be refreshed", () => {
  const catalog = createLocaleCatalog({ storage: memoryStorage() });
  for (let index = 0; index < 8; index += 1) {
    catalog.import(JSON.stringify({
      ...customPack,
      locale: `xy-${String.fromCharCode(65 + index)}A`,
      name: `Pack ${index}`,
    }));
  }
  assert.equal(catalog.available.length, 10);
  assert.throws(() => catalog.import(JSON.stringify({ ...customPack, locale: "xq-ZZ" })), /At most 8/);

  const replacement = { ...customPack, locale: "xy-AA", name: "Updated pack" };
  catalog.import(JSON.stringify(replacement));
  assert.equal(catalog.available.length, 10);
  assert.equal(catalog.current.name, "Updated pack");
});

test("aggregate storage limit rejects an import without changing the last valid pack", () => {
  const catalog = createLocaleCatalog({ storage: memoryStorage() });
  const allMessages = Object.fromEntries(
    Object.keys(catalog.available[0].messages).map((key) => [key, "x"]),
  );
  const packSize = () => new TextEncoder().encode(JSON.stringify({
    version: 1,
    locale: "xy-AA",
    name: "Pack 0",
    messages: allMessages,
  })).byteLength;
  while (packSize() > MAX_LOCALE_PACK_BYTES) {
    delete allMessages[Object.keys(allMessages).at(-1)];
  }
  let rejectedForAggregateSize = false;
  for (let index = 0; index < 8; index += 1) {
    const priorLocale = catalog.current.locale;
    const priorPackCount = catalog.available.length;
    try {
      catalog.import(JSON.stringify({
        version: 1,
        locale: `xy-${String.fromCharCode(65 + index)}A`,
        name: `Pack ${index}`,
        messages: allMessages,
      }));
    } catch (error) {
      assert.match(error.message, /total size limit/);
      assert.equal(catalog.current.locale, priorLocale);
      assert.equal(catalog.available.length, priorPackCount);
      rejectedForAggregateSize = true;
      break;
    }
  }
  assert.equal(rejectedForAggregateSize, true,
    "The total storage limit should reject a valid pack before the per-pack count limit.");
  assert.ok(catalog.available.length > 2, "Several individually valid packs should fit first.");
});
