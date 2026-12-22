import assert from "node:assert/strict";
import test from "node:test";
import { mergeBrowserPresetEditSnapshots } from "./preset_edit_snapshot.mjs";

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
