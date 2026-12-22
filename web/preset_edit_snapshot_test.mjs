import assert from "node:assert/strict";
import test from "node:test";
import {
  insertBrowserPresetStage,
  mergeBrowserPresetEditSnapshots,
  removeBrowserPresetStage,
  swapBrowserPresetNamStages,
} from "./preset_edit_snapshot.mjs";

function fixture() {
  return {
    format: "multifx.preset",
    schema_version: 11,
    id: "source-preset",
    name: "Source preset",
    revision: 1,
    routing: { mode: "serial", input_layout: "stereo", output_layout: "stereo" },
    tempo: { bpm: 120, sync: false },
    quality: { profile: "balanced", oversampling: 1 },
    output_dsp: { modulation: {}, delay: {}, reverb: {}, spread: {} },
    stages: [
      {
        id: "stage-mbc-1",
        effect_id: "multiband-compressor",
        effect_version: 2,
        enabled: true,
        parameters: [{ id: "mix", type: "number", value: 0.4 }],
      },
      {
        id: "stage-nam-1",
        effect_id: "nam-amp",
        effect_version: 2,
        enabled: true,
        parameters: [{ id: "asset_id", type: "asset-ref", value: "asset-1" }],
      },
    ],
    assets: [{
      id: "asset-1",
      kind: "nam-model",
      sha256: "a".repeat(64),
      provenance: { source: "local", attribution: "Test creator" },
    }],
    controllers: [],
    scenes: [{
      id: "scene-one",
      name: "Scene One",
      overrides: [
        { stage_id: "stage-mbc-1", parameters: [{ id: "mix", type: "number", value: 0.25 }] },
        { stage_id: "stage-nam-1", parameters: [{ id: "tone_tilt_gain_db", type: "number", value: 2 }] },
      ],
    }],
  };
}

function parameterDefaults(stage) {
  return Object.fromEntries(stage.parameters.map(({ id, value }) => [id, value]));
}

test("merges a base edit and active-scene override without changing the source or NAM reference", () => {
  const source = fixture();
  const original = structuredClone(source);
  const snapshots = new Map([
    ["", { enabledByEffect: {}, parametersByEffect: {
      "multiband-compressor": { mix: 0.65 },
    }, outputDsp: {} }],
    ["scene-one", { enabledByEffect: {}, parametersByEffect: {
      "multiband-compressor": { mix: 0.7 },
    }, outputDsp: {} }],
  ]);
  const result = mergeBrowserPresetEditSnapshots(source, snapshots, {
    effectIndex: { "multiband-compressor": 45 },
    parameterDefaults,
  });
  assert.equal(result.stages[0].parameters[0].value, 0.65);
  assert.equal(result.scenes[0].overrides[0].parameters[0].value, 0.7);
  assert.deepEqual(result.assets, source.assets);
  assert.deepEqual(result.scenes[0].overrides[1], original.scenes[0].overrides[1]);
  assert.deepEqual(source, original);
});

test("removes a scene override when an edit returns to the edited base value", () => {
  const source = fixture();
  const result = mergeBrowserPresetEditSnapshots(source, new Map([
    ["", { enabledByEffect: {}, parametersByEffect: {
      "multiband-compressor": { mix: 0.65 },
    }, outputDsp: {} }],
    ["scene-one", { enabledByEffect: {}, parametersByEffect: {
      "multiband-compressor": { mix: 0.65 },
    }, outputDsp: {} }],
  ]), {
    effectIndex: { "multiband-compressor": 45 },
    parameterDefaults,
  });
  assert.equal(result.scenes[0].overrides.some((override) =>
    override.stage_id === "stage-mbc-1"), false);
  assert.equal(result.scenes[0].overrides.some((override) =>
    override.stage_id === "stage-nam-1"), true);
});

test("rejects a changed parameter that the source schema cannot store", () => {
  const source = fixture();
  assert.throws(() => mergeBrowserPresetEditSnapshots(source, new Map([
    ["", { enabledByEffect: {}, parametersByEffect: {
      "multiband-compressor": { future_control: 0.5 },
    }, outputDsp: {} }],
  ]), {
    effectIndex: { "multiband-compressor": 45 },
    parameterDefaults,
  }), /cannot store 'multiband-compressor.future_control'/u);
  assert.equal(source.stages[0].parameters[0].value, 0.4);
});

test("removes a selected stable-ID stage and only its scene and asset references", () => {
  const source = fixture();
  const original = structuredClone(source);
  const result = removeBrowserPresetStage(source, "stage-nam-1");
  assert.deepEqual(result.stages, [source.stages[0]]);
  assert.deepEqual(result.assets, []);
  assert.deepEqual(result.scenes[0].overrides, [source.scenes[0].overrides[0]]);
  assert.equal(result.id, source.id);
  assert.equal(result.revision, source.revision);
  assert.deepEqual(source, original);
});

test("retains a shared asset when another stage still references it", () => {
  const source = fixture();
  source.stages[0].parameters.push({
    id: "shared_asset", type: "asset", value: "asset-1",
  });
  const result = removeBrowserPresetStage(source, "stage-nam-1");
  assert.deepEqual(result.assets, source.assets);
  assert.deepEqual(result.stages[0].parameters.at(-1), {
    id: "shared_asset", type: "asset", value: "asset-1",
  });
});

test("rejects an unknown stage ID without mutating the loaded preset", () => {
  const source = fixture();
  const original = structuredClone(source);
  assert.throws(() => removeBrowserPresetStage(source, "missing-stage"),
    /does not exist in the loaded copy/u);
  assert.deepEqual(source, original);
});

test("inserts a default-off stage at its canonical position without changing the source", () => {
  const source = fixture();
  const original = structuredClone(source);
  const stage = {
    id: "stage-compressor-new",
    effect_id: "compressor",
    effect_version: 1,
    enabled: false,
    parameters: [
      { id: "threshold_db", type: "number", value: -18 },
      { id: "ratio", type: "number", value: 3 },
    ],
  };
  const result = insertBrowserPresetStage(source, stage, {
    compressor: 6,
    "multiband-compressor": 45,
    "nam-amp": 164,
  });
  assert.deepEqual(result.stages.map(({ effect_id }) => effect_id), [
    "compressor", "multiband-compressor", "nam-amp",
  ]);
  assert.equal(result.stages[0].enabled, false);
  assert.deepEqual(result.stages[0].parameters, stage.parameters);
  assert.deepEqual(result.scenes, source.scenes);
  assert.deepEqual(result.assets, source.assets);
  assert.deepEqual(source, original);
});

test("rejects unsupported or duplicate stage insertions without mutation", () => {
  const source = fixture();
  const original = structuredClone(source);
  const stage = {
    id: "stage-mbc-2",
    effect_id: "multiband-compressor",
    effect_version: 2,
    enabled: false,
    parameters: [],
  };
  const effectOrder = {
    compressor: 6,
    "multiband-compressor": 45,
    "nam-amp": 164,
  };
  assert.throws(() => insertBrowserPresetStage(source, stage, effectOrder),
    /already exists/u);
  assert.throws(() => insertBrowserPresetStage(source, {
    ...stage, id: "stage-unsupported", effect_id: "unsupported",
  }, effectOrder), /unsupported/u);
  assert.deepEqual(source, original);
});

test("swaps only the two final NAM stages and preserves stable-ID bindings", () => {
  const source = fixture();
  source.assets.push({
    id: "asset-2",
    kind: "nam-model",
    sha256: "b".repeat(64),
    provenance: { source: "local two", attribution: "Test creator two" },
  });
  source.stages.push({
    id: "stage-nam-2",
    effect_id: "nam-amp",
    effect_version: 2,
    enabled: false,
    parameters: [
      { id: "asset_id", type: "asset-ref", value: "asset-2" },
      { id: "model_quality", type: "choice", value: "lite" },
    ],
  });
  source.scenes[0].overrides.push({
    stage_id: "stage-nam-2",
    enabled: true,
    parameters: [{ id: "tone_tilt_gain_db", type: "number", value: -2 }],
  });
  const original = structuredClone(source);
  const result = swapBrowserPresetNamStages(source);
  assert.deepEqual(result.stages.map(({ id }) => id), [
    "stage-mbc-1", "stage-nam-2", "stage-nam-1",
  ]);
  assert.deepEqual(result.stages.slice(1).map((stage) =>
    stage.parameters.find((parameter) => parameter.id === "asset_id").value),
  ["asset-2", "asset-1"]);
  assert.deepEqual(result.scenes, source.scenes);
  assert.deepEqual(result.assets, source.assets);
  assert.deepEqual(source, original);
});

test("rejects a browser preset without exactly two final NAM stages", () => {
  const oneNam = fixture();
  assert.throws(() => swapBrowserPresetNamStages(oneNam),
    /exactly two final NAM stages/u);

  const misplacedNam = fixture();
  misplacedNam.stages.push({
    id: "stage-compressor-after-nam",
    effect_id: "compressor",
    effect_version: 1,
    enabled: false,
    parameters: [],
  });
  misplacedNam.stages.push({
    id: "stage-nam-2",
    effect_id: "nam-amp",
    effect_version: 2,
    enabled: false,
    parameters: [],
  });
  assert.throws(() => swapBrowserPresetNamStages(misplacedNam),
    /exactly two final NAM stages/u);
});
