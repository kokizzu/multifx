import test from "node:test";
import assert from "node:assert/strict";

import effectDescriptorManifest from "./effect-descriptors.json" with { type: "json" };
import { createLocaleCatalog } from "./localization.mjs";
import {
  refreshLocalizedStatuses,
  setLocalizedStatus,
  setUnlocalizedStatus,
} from "./live_localization.mjs";

function memoryStorage() {
  const values = new Map();
  return {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, String(value)),
  };
}

function parameterLocaleKey(label) {
  const words = String(label).trim().split(/[^A-Za-z0-9]+/u).filter(Boolean);
  const camel = words[0].toLowerCase() + words.slice(1)
    .map((word) => word[0].toUpperCase() + word.slice(1).toLowerCase()).join("");
  return `effect.parameter.${camel}`;
}

test("every visible descriptor parameter has project-authored English and Indonesian labels", () => {
  const catalog = createLocaleCatalog({ storage: memoryStorage() });
  const english = catalog.available.find((pack) => pack.locale === "en").messages;
  const indonesian = catalog.available.find((pack) => pack.locale === "id").messages;
  const parameters = effectDescriptorManifest.effects.flatMap((effect) =>
    effect.parameters.filter((parameter) => parameter.editorVisible));
  const labels = new Set(parameters.map((parameter) => parameterLocaleKey(parameter.label)));

  assert.equal(parameters.length, 83);
  assert.equal(labels.size, 57);
  const missing = [];
  for (const key of labels) {
    if (typeof english[key] !== "string") missing.push(`en:${key}`);
    if (typeof indonesian[key] !== "string") missing.push(`id:${key}`);
  }
  assert.deepEqual(missing, []);
});

test("dynamic statuses re-render in the selected locale without losing message values", () => {
  const catalog = createLocaleCatalog({ storage: memoryStorage(), systemLanguages: ["id-ID"] });
  const status = { dataset: {}, textContent: "" };
  const root = {
    querySelectorAll: (selector) => selector === "[data-locale-message-key]" &&
      Object.hasOwn(status.dataset, "localeMessageKey") ? [status] : [],
  };

  setLocalizedStatus(status, catalog, "scene.status.empty", { slot: 3 });
  assert.equal(status.textContent, "Scene 3 kosong.");
  assert.equal(status.dataset.localeMessageKey, "scene.status.empty");
  assert.deepEqual(JSON.parse(status.dataset.localeMessageValues), { slot: 3 });

  assert.equal(catalog.select("en"), true);
  refreshLocalizedStatuses(root, catalog);
  assert.equal(status.textContent, "Scene 3 is empty.");
  setLocalizedStatus(status, catalog, "recording.status.takeRestored", {
    frames: 480,
    rate: 48000,
    dryChannels: 1,
    processedChannels: 2,
    toneStatus: { localeKey: "recording.status.toneSnapshotAvailable" },
  });
  assert.match(status.textContent, /Restored local take/u);
  assert.match(status.textContent, /Supported browser tone subset is available/u);
});

test("unlocalized errors remain visible and stop being replaced by stale locale messages", () => {
  const catalog = createLocaleCatalog({ storage: memoryStorage(), systemLanguages: ["id"] });
  const status = {
    dataset: { localeKey: "recording.status.ready" },
    textContent: "old status",
  };
  const root = {
    querySelectorAll: (selector) => selector === "[data-locale-message-key]" &&
      Object.hasOwn(status.dataset, "localeMessageKey") ? [status] : [],
  };

  setLocalizedStatus(status, catalog, "scene.status.saved", { name: "Clean" });
  setUnlocalizedStatus(status, "Browser storage denied this write.");
  assert.equal(status.textContent, "Browser storage denied this write.");
  assert.equal(Object.hasOwn(status.dataset, "localeMessageKey"), false);
  assert.equal(Object.hasOwn(status.dataset, "localeKey"), false);
  assert.doesNotThrow(() => refreshLocalizedStatuses(root, catalog));
  assert.equal(status.textContent, "Browser storage denied this write.");
});
