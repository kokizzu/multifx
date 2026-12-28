import assert from "node:assert/strict";
import test from "node:test";
import {
  applyBrowserPresetThreeBandDriveFirEdits,
  insertBrowserPresetNamStage,
  insertBrowserPresetStage,
  mergeBrowserPresetEditSnapshots,
  moveBrowserPresetStage,
  removeBrowserPresetStage,
  removeBrowserPresetControllerAssignment,
  swapBrowserPresetNamStages,
  upsertBrowserPresetControllerAssignment,
  validateBrowserPresetControllerAssignments,
} from "./preset_edit_snapshot.mjs";

function firPresetFixture() {
  return {
    format: "multifx.preset",
    schema_version: 11,
    id: "fir-source-preset",
    name: "FIR source preset",
    revision: 1,
    routing: { mode: "serial", input_layout: "stereo", output_layout: "stereo" },
    tempo: { bpm: 120, sync: false },
    quality: { profile: "balanced", oversampling: 1 },
    output_dsp: { modulation: {}, delay: {}, reverb: {}, spread: {} },
    stages: [{
      id: "stage-three-band-drive",
      effect_id: "three-band-drive",
      effect_version: 2,
      enabled: true,
      parameters: [
        { id: "low_mid_crossover_hz", type: "number", value: 180 },
        { id: "custom_cabinet_ir_enabled", type: "boolean", value: false },
      ],
      cabinet_fir_coefficients: [],
      cabinet_fir_sample_rate_hz: 0,
    }],
    assets: [],
    controllers: [],
    scenes: [{ id: "scene-one", name: "Scene One", overrides: [] }],
  };
}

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
  const values = Object.fromEntries(stage.parameters.map(({ id, value }) => [id, value]));
  return stage.effect_id === "nam-amp"
    ? {
      input_compensation_db: 0,
      tone_tilt_gain_db: 0,
      normalization_enabled: false,
      normalization_trim_db: 0,
      model_quality: "full",
      ...values,
    }
    : values;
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

test("merges per-stage NAM controls by stable ID without moving exact asset bindings", () => {
  const source = fixture();
  source.stages[1].parameters.push(
    { id: "tone_tilt_gain_db", type: "number", value: 0 },
    { id: "normalization_enabled", type: "boolean", value: false },
    { id: "normalization_trim_db", type: "number", value: 0 },
    { id: "model_quality", type: "choice", value: "full" },
    { id: "model_quality_sha256", type: "string", value: "a".repeat(64) },
  );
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
    enabled: true,
    parameters: [
      { id: "asset_id", type: "asset-ref", value: "asset-2" },
      { id: "input_compensation_db", type: "number", value: -1 },
      { id: "tone_tilt_gain_db", type: "number", value: 0 },
      { id: "normalization_enabled", type: "boolean", value: true },
      { id: "normalization_trim_db", type: "number", value: -3.5 },
      { id: "model_quality", type: "choice", value: "lite" },
      { id: "model_quality_sha256", type: "string", value: "b".repeat(64) },
    ],
  });
  const original = structuredClone(source);
  const stageOneUpdates = {
    input_compensation_db: 6,
    tone_tilt_gain_db: 0,
    normalization_enabled: true,
    normalization_trim_db: 2.5,
    model_quality: "lite",
  };
  const result = mergeBrowserPresetEditSnapshots(source, new Map([
    ["", {
      enabledByEffect: {},
      enabledByStageId: { "stage-nam-1": false },
      parametersByEffect: {},
      parametersByStageId: {
        "stage-nam-1": stageOneUpdates,
        "stage-nam-2": { input_compensation_db: -4 },
      },
      outputDsp: {},
    }],
    ["scene-one", {
      enabledByEffect: {},
      enabledByStageId: { "stage-nam-1": true },
      parametersByEffect: {},
      parametersByStageId: { "stage-nam-1": { tone_tilt_gain_db: -2 } },
      outputDsp: {},
    }],
  ]), {
    effectIndex: { "nam-amp": 164 },
    parameterDefaults,
  });
  const stage = (documentValue, id) => documentValue.stages.find((item) => item.id === id);
  const parameter = (documentValue, stageId, id) =>
    stage(documentValue, stageId).parameters.find((item) => item.id === id)?.value;
  const override = (documentValue, stageId) =>
    documentValue.scenes[0].overrides.find((item) => item.stage_id === stageId);
  assert.equal(stage(result, "stage-nam-1").enabled, false);
  assert.equal(parameter(result, "stage-nam-1", "input_compensation_db"), 6);
  assert.equal(parameter(result, "stage-nam-1", "normalization_enabled"), true);
  assert.equal(parameter(result, "stage-nam-1", "normalization_trim_db"), 2.5);
  assert.equal(parameter(result, "stage-nam-1", "model_quality"), "lite");
  assert.equal(parameter(result, "stage-nam-2", "input_compensation_db"), -4);
  assert.equal(parameter(result, "stage-nam-2", "normalization_trim_db"), -3.5);
  assert.equal(stage(result, "stage-nam-2").enabled, true);
  assert.equal(override(result, "stage-nam-1").enabled, true);
  assert.equal(override(result, "stage-nam-1").parameters.find((item) =>
    item.id === "tone_tilt_gain_db")?.value, -2);
  assert.equal(parameter(result, "stage-nam-1", "asset_id"), "asset-1");
  assert.equal(parameter(result, "stage-nam-2", "asset_id"), "asset-2");
  assert.deepEqual(result.assets, source.assets);
  assert.deepEqual(source, original);
});

test("rejects NAM edit snapshots that reference a missing or non-NAM stage ID", () => {
  const source = fixture();
  const original = structuredClone(source);
  for (const stageId of ["missing-stage", "stage-mbc-1"]) {
    assert.throws(() => mergeBrowserPresetEditSnapshots(source, new Map([
      ["", {
        enabledByEffect: {},
        enabledByStageId: { [stageId]: false },
        parametersByEffect: {},
        parametersByStageId: {},
        outputDsp: {},
      }],
    ]), {
      effectIndex: { "nam-amp": 164 },
      parameterDefaults,
    }), /missing or unsupported NAM stage/u);
  }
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

test("removing a NAM stage preserves the convolution response until its block is removed", () => {
  const source = fixture();
  source.stages.unshift({ id: "stage.ir", effect_id: "convolution-reverb", parameters: [] });
  const ir = { id: "asset.convolution", kind: "impulse_response" };
  source.assets.push(ir);
  const kept = removeBrowserPresetStage(source, "stage-nam-1");
  assert.deepEqual(kept.assets, [ir]);
  assert.deepEqual(removeBrowserPresetStage(kept, "stage.ir").assets, []);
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

test("cutoffs can trade places without crossing the gate or downstream blocks", () => {
  const rig = fixture();
  const order = { "high-pass": 2, "low-pass": 3, "noise-gate": 4, compressor: 6 };
  rig.stages = Object.keys(order).map(id => ({ id, effect_id: id }));
  const moved = moveBrowserPresetStage(rig, "high-pass", 1, order);
  assert.equal(moved.stages[0].id, "low-pass");
  assert.throws(() => moveBrowserPresetStage(moved, "high-pass", 2, order), /cannot cross/);
  rig.stages.splice(2, 1);
  assert.throws(() => moveBrowserPresetStage(rig, "compressor", 1, order), /cannot cross/);
});

test("gate stays ahead of downstream stages in both move directions", () => {
  const rig = fixture();
  const order = { "noise-gate": 4, compressor: 6 };
  rig.stages = [{ id: "comp", effect_id: "compressor" }];
  const inserted = insertBrowserPresetStage(rig, {
    id: "gate", effect_id: "noise-gate", enabled: true, parameters: [],
  }, order);
  assert.equal(inserted.stages[0].id, "gate");
  for (const [id, index] of [["gate", 1], ["comp", 0]])
    assert.throws(() => moveBrowserPresetStage(inserted, id, index, order), /cannot cross/);
});

test("reorders a stable-ID stage within its processing pass and preserves references", () => {
  const source = fixture();
  source.stages.splice(1, 0, {
    id: "stage-compressor-1",
    effect_id: "compressor",
    effect_version: 1,
    enabled: false,
    parameters: [{ id: "mix", type: "number", value: 1 }],
  });
  source.controllers.push({
    id: "controller-clean-boost",
    source_id: "expression.1",
    target_stage_id: "stage-compressor-1",
    target_parameter_id: "gain_db",
    minimum: 0,
    maximum: 24,
    curve: "linear",
    inverted: false,
  });
  const original = structuredClone(source);
  const result = moveBrowserPresetStage(source, "stage-compressor-1", 0, {
    compressor: 6,
    "multiband-compressor": 45,
    "nam-amp": 168,
  });
  assert.deepEqual(result.stages.map(({ id }) => id), [
    "stage-compressor-1", "stage-mbc-1", "stage-nam-1",
  ]);
  assert.deepEqual(result.controllers, source.controllers);
  assert.deepEqual(result.scenes, source.scenes);
  assert.deepEqual(result.assets, source.assets);
  assert.deepEqual(source, original);
});

test("rejects stage moves across processing passes and keeps the loaded copy unchanged", () => {
  const source = fixture();
  source.stages.splice(1, 0, {
    id: "stage-dattorro-1",
    effect_id: "dattorro-reverb",
    effect_version: 1,
    enabled: false,
    parameters: [{ id: "mix", type: "number", value: 15 }],
  });
  const original = structuredClone(source);
  assert.throws(() => moveBrowserPresetStage(source, "stage-mbc-1", 1, {
    "multiband-compressor": 45,
    "dattorro-reverb": 162,
    "nam-amp": 168,
  }), /cannot cross the browser processing-pass boundary/u);
  assert.deepEqual(source, original);
});

test("keeps NAM stages in their dedicated final-slot swap operation", () => {
  const source = fixture();
  assert.throws(() => moveBrowserPresetStage(source, "stage-nam-1", 0, {
    "multiband-compressor": 45,
    "nam-amp": 168,
  }), /NAM stages can only be reordered with the dedicated swap control/u);
  assert.throws(() => moveBrowserPresetStage(source, "stage-mbc-1", 1, {
    "multiband-compressor": 45,
    "nam-amp": 168,
  }), /cannot cross the browser processing-pass boundary/u);
  assert.throws(() => moveBrowserPresetStage(source, "missing-stage", 0, {
    "multiband-compressor": 45,
    "nam-amp": 168,
  }), /does not exist in the loaded copy/u);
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

test("adds a bypassed exact-hash NAM stage after the supported graph without changing existing bindings", () => {
  const source = fixture();
  source.schema_version = 11;
  const original = structuredClone(source);
  const addedAsset = {
    id: "asset-2",
    kind: "nam_model",
    path: `models/${"b".repeat(64)}.nam`,
    sha256: "b".repeat(64),
    provenance: {
      origin: "user-confirmed model origin",
      license: "user-confirmed license",
      attribution: "user-confirmed attribution",
    },
  };
  const result = insertBrowserPresetNamStage(source, {
    stageId: "stage-nam-2",
    asset: addedAsset,
  });
  const addedStage = result.stages.at(-1);
  const parameter = (id) => addedStage.parameters.find((entry) => entry.id === id);
  assert.equal(result.stages.length, 3);
  assert.equal(addedStage.effect_id, "nam-amp");
  assert.equal(addedStage.enabled, false);
  assert.equal(parameter("model").type, "asset");
  assert.equal(parameter("model").value, addedAsset.id);
  assert.equal(parameter("model_quality").value, "full");
  assert.equal(parameter("model_quality_sha256").value, addedAsset.sha256);
  assert.equal(parameter("input_compensation_db").value, 0);
  assert.equal(result.assets.length, 2);
  assert.deepEqual(result.assets[0], original.assets[0]);
  assert.deepEqual(result.assets[1], addedAsset);
  assert.deepEqual(result.scenes, original.scenes);
  assert.deepEqual(source, original);
});

test("rejects NAM insertion when schema, stage count, hash, provenance, or identity is invalid", () => {
  const asset = {
    id: "asset-new",
    kind: "nam_model",
    path: `models/${"b".repeat(64)}.nam`,
    sha256: "b".repeat(64),
    provenance: { origin: "origin", license: "license", attribution: "attribution" },
  };
  const source = fixture();
  source.schema_version = 11;
  const full = structuredClone(source);
  for (let index = full.stages.length; index < 18; index += 1) {
    full.stages.push({
      id: `stage-extra-${index}`,
      effect_id: "multiband-compressor",
      effect_version: 1,
      enabled: false,
      parameters: [],
    });
  }
  const overfull = structuredClone(source);
  const second = structuredClone(source.stages[1]);
  second.id = "stage-nam-2";
  second.parameters[0].value = "asset-1";
  overfull.stages.push(second);
  for (const [documentValue, addition, pattern] of [
    [{ ...source, schema_version: 6 }, { stageId: "stage-nam-2", asset }, /schema/u],
    [full, { stageId: "stage-nam-2", asset }, /18 stages/u],
    [overfull, { stageId: "stage-nam-3", asset }, /two NAM stages/u],
    [source, { stageId: "stage-nam-2", asset: { ...asset, sha256: "bad" } }, /asset/u],
    [source, { stageId: "stage-nam-2", asset: { ...asset, provenance: { ...asset.provenance, license: " " } } }, /provenance/u],
    [source, { stageId: "stage-mbc-1", asset }, /already exists/u],
  ]) {
    assert.throws(() => insertBrowserPresetNamStage(documentValue, addition), pattern);
  }
  assert.equal(source.stages.length, 2);
  assert.equal(source.assets.length, 1);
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

function controllerFixture() {
  const documentValue = fixture();
  documentValue.stages.unshift({
    id: "stage-clean-boost",
    effect_id: "clean-boost",
    effect_version: 1,
    enabled: true,
    parameters: [{ id: "gain_db", type: "number", value: 0 }],
  });
  documentValue.stages.splice(1, 0, {
    id: "stage-grunt-boost",
    effect_id: "grunt-boost-project-authored",
    effect_version: 1,
    enabled: true,
    parameters: [{ id: "gain_db", type: "number", value: 0 }],
  });
  return documentValue;
}

test("stores bounded expression assignments by stable stage and parameter IDs", () => {
  const source = controllerFixture();
  const original = structuredClone(source);
  const assignment = {
    id: "controller-clean-gain",
    source_id: "expression.1",
    target_stage_id: "stage-clean-boost",
    target_parameter_id: "gain_db",
    minimum: 1,
    maximum: 18,
    curve: "linear",
    inverted: false,
  };
  const result = upsertBrowserPresetControllerAssignment(source, assignment);
  assert.deepEqual(result.controllers, [assignment]);
  assert.deepEqual(validateBrowserPresetControllerAssignments(result), [assignment]);
  assert.deepEqual(source, original);

  const updated = upsertBrowserPresetControllerAssignment(result, {
    ...assignment,
    id: "controller-clean-gain-v2",
    source_id: "expression.2",
    minimum: 0,
    maximum: 24,
    inverted: true,
  });
  assert.deepEqual(updated.controllers, [{
    ...assignment,
    id: "controller-clean-gain-v2",
    source_id: "expression.2",
    minimum: 0,
    maximum: 24,
    inverted: true,
  }]);
});

test("accepts schema-v12 preset controller validation and NAM-copy editing", () => {
  const source = controllerFixture();
  source.schema_version = 12;
  assert.deepEqual(validateBrowserPresetControllerAssignments(source), []);
  const assignment = {
    id: "controller-clean-gain-v12",
    source_id: "expression.12",
    target_stage_id: "stage-clean-boost",
    target_parameter_id: "gain_db",
    minimum: 0,
    maximum: 24,
    curve: "linear",
    inverted: false,
  };
  const assigned = upsertBrowserPresetControllerAssignment(source, assignment);
  assert.deepEqual(validateBrowserPresetControllerAssignments(assigned), [assignment]);

  const namSource = fixture();
  namSource.schema_version = 12;
  const asset = {
    id: "asset-v12",
    kind: "nam_model",
    path: `models/${"c".repeat(64)}.nam`,
    sha256: "c".repeat(64),
    provenance: {
      origin: "user-confirmed model origin",
      license: "user-confirmed license",
      attribution: "user-confirmed attribution",
    },
  };
  const inserted = insertBrowserPresetNamStage(namSource, {
    stageId: "stage-nam-v12",
    asset,
  });
  assert.equal(inserted.stages.at(-1).effect_version, 2);
  assert.equal(inserted.stages.at(-1).enabled, false);
  assert.equal(inserted.assets.at(-1).sha256, asset.sha256);
});

test("rejects unsupported source, target, range, curve, duplicate target, and extra keys", () => {
  const source = controllerFixture();
  const valid = {
    id: "controller-clean-gain",
    source_id: "expression.1",
    target_stage_id: "stage-clean-boost",
    target_parameter_id: "gain_db",
    minimum: 0,
    maximum: 24,
    curve: "linear",
    inverted: false,
  };
  for (const invalid of [
    { ...valid, source_id: "expression.65" },
    { ...valid, target_stage_id: "stage-nam-1" },
    { ...valid, target_parameter_id: "mix" },
    { ...valid, maximum: 24.5 },
    { ...valid, maximum: 23.75 },
    { ...valid, curve: "logarithmic" },
    { ...valid, inverted: 1 },
    { ...valid, extra: true },
  ]) {
    assert.throws(() => upsertBrowserPresetControllerAssignment(source, invalid));
  }
  const duplicate = structuredClone(source);
  duplicate.controllers = [valid, { ...valid, id: "controller-clean-gain-2" }];
  assert.throws(() => validateBrowserPresetControllerAssignments(duplicate),
    /only one controller/u);
});

test("removes an assignment explicitly and when its target stage is removed", () => {
  const source = controllerFixture();
  const assignment = {
    id: "controller-grunt-gain",
    source_id: "expression.3",
    target_stage_id: "stage-grunt-boost",
    target_parameter_id: "gain_db",
    minimum: 0,
    maximum: 20,
    curve: "linear",
    inverted: false,
  };
  source.controllers = [assignment];
  const removed = removeBrowserPresetControllerAssignment(source, assignment.id);
  assert.deepEqual(removed.controllers, []);
  const removedStage = removeBrowserPresetStage(source, "stage-grunt-boost");
  assert.deepEqual(removedStage.controllers, []);
  assert.deepEqual(source.controllers, [assignment]);
});

test("attaches exact-rate bounded Three-Band Drive FIR data to a copied v2 preset", () => {
  const source = firPresetFixture();
  const original = structuredClone(source);
  const coefficients = new Float32Array([0.75, -0.25, 0.0625]);
  const result = applyBrowserPresetThreeBandDriveFirEdits(source, new Map([
    ["stage-three-band-drive", { coefficients, sampleRateHz: 48000 }],
  ]));
  const stage = result.stages[0];
  assert.deepEqual(stage.cabinet_fir_coefficients, [0.75, -0.25, 0.0625]);
  assert.equal(stage.cabinet_fir_sample_rate_hz, 48000);
  assert.equal(stage.parameters.find((parameter) =>
    parameter.id === "custom_cabinet_ir_enabled").value, false);
  assert.deepEqual(source, original);
  assert.deepEqual(source.stages[0].cabinet_fir_coefficients, []);
});

test("rejects FIR attachment to unsupported stages and invalid imported payloads", () => {
  const source = firPresetFixture();
  const cases = [
    ["missing", { coefficients: new Float32Array([1]), sampleRateHz: 48000 }],
    ["stage-three-band-drive", { coefficients: new Float32Array(), sampleRateHz: 0 }],
    ["stage-three-band-drive", { coefficients: new Float32Array(513), sampleRateHz: 48000 }],
    ["stage-three-band-drive", { coefficients: [NaN], sampleRateHz: 48000 }],
    ["stage-three-band-drive", { coefficients: new Float32Array([1]), sampleRateHz: 48000.5 }],
    ["stage-three-band-drive", { coefficients: new Float32Array([1]), sampleRateHz: 7999 }],
  ];
  for (const [stageId, fir] of cases) {
    assert.throws(() => applyBrowserPresetThreeBandDriveFirEdits(source, new Map([
      [stageId, fir],
    ])));
  }
  const unsupported = structuredClone(source);
  unsupported.stages[0].effect_version = 1;
  assert.throws(() => applyBrowserPresetThreeBandDriveFirEdits(unsupported, new Map([
    ["stage-three-band-drive", {
      coefficients: new Float32Array([1]), sampleRateHz: 48000,
    }],
  ])), /v2/u);
});
