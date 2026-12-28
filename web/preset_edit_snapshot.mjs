import { presetPass, PRESET_STAGE_LIMIT } from "./preset_process_order.mjs";
function clone(value) {
  return structuredClone(value);
}

export function applyBrowserPresetThreeBandDriveFirEdits(documentValue, edits) {
  if (!documentValue || documentValue.format !== "multifx.preset" ||
      !Number.isInteger(documentValue.schema_version) ||
      documentValue.schema_version < 11 || !Array.isArray(documentValue.stages) ||
      !(edits instanceof Map) || edits.size < 1) {
    throw new Error("Browser Three-Band Drive FIR edit inputs are invalid.");
  }
  const result = clone(documentValue);
  for (const [stageId, fir] of edits) {
    const matches = result.stages.filter((candidate) => candidate?.id === stageId);
    if (matches.length !== 1 || matches[0].effect_id !== "three-band-drive" ||
        matches[0].effect_version !== 2) {
      throw new Error("Three-Band Drive cabinet FIR edits require an existing v2 stage.");
    }
    const coefficients = fir?.coefficients;
    const supportedCoefficients = Array.isArray(coefficients) ||
      coefficients instanceof Float32Array;
    if (!supportedCoefficients || coefficients.length < 1 ||
        coefficients.length > 512 ||
        Array.from(coefficients).some((value) =>
          typeof value !== "number" || !Number.isFinite(value) ||
          value < -16 || value > 16) ||
        !Number.isSafeInteger(fir.sampleRateHz) ||
        fir.sampleRateHz < 8000 || fir.sampleRateHz > 192000) {
      throw new Error("Three-Band Drive FIR edits must contain 1–512 finite taps and an exact supported sample rate.");
    }
    matches[0].cabinet_fir_coefficients = Array.from(coefficients);
    matches[0].cabinet_fir_sample_rate_hz = fir.sampleRateHz;
  }
  return result;
}

const CONTROLLER_SOURCE_PATTERN = /^expression\.(?:[1-9]|[1-5][0-9]|6[0-4])$/u;
const CONTROLLER_ID_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$/u;

function controllerTarget(stage) {
  if (stage?.effect_id === "clean-boost") {
    return { maximum: 24, step: 0.5 };
  }
  if (stage?.effect_id === "grunt-boost-project-authored") {
    return { maximum: 20, step: 0.1 };
  }
  return null;
}

function validateControllerAssignment(documentValue, assignment) {
  const keys = [
    "id", "source_id", "target_stage_id", "target_parameter_id",
    "minimum", "maximum", "curve", "inverted",
  ];
  if (!assignment || typeof assignment !== "object" || Array.isArray(assignment) ||
      Object.keys(assignment).length !== keys.length ||
      keys.some((key) => !Object.hasOwn(assignment, key)) ||
      typeof assignment.id !== "string" || !CONTROLLER_ID_PATTERN.test(assignment.id) ||
      typeof assignment.source_id !== "string" ||
      !CONTROLLER_SOURCE_PATTERN.test(assignment.source_id) ||
      typeof assignment.target_stage_id !== "string" ||
      !CONTROLLER_ID_PATTERN.test(assignment.target_stage_id) ||
      assignment.target_parameter_id !== "gain_db" ||
      !Number.isFinite(assignment.minimum) || !Number.isFinite(assignment.maximum) ||
      assignment.minimum > assignment.maximum || assignment.curve !== "linear" ||
      typeof assignment.inverted !== "boolean") {
    throw new Error("Browser preset controller assignment is invalid.");
  }
  const stage = documentValue.stages.find((candidate) =>
    candidate?.id === assignment.target_stage_id);
  const target = controllerTarget(stage);
  const parameter = stage?.parameters?.find((candidate) =>
    candidate?.id === "gain_db");
  const onStep = (value) => Math.abs(value / target.step - Math.round(value / target.step)) < 1e-7;
  if (!target || parameter?.type !== "number" ||
      !Number.isFinite(parameter.value) || parameter.value < 0 ||
      parameter.value > target.maximum ||
      assignment.minimum < 0 || assignment.maximum > target.maximum ||
      !onStep(assignment.minimum) || !onStep(assignment.maximum)) {
    throw new Error("Browser preset controllers support only in-range Clean Boost or Grunt Boost gain parameters.");
  }
  return assignment;
}

export function validateBrowserPresetControllerAssignments(documentValue) {
  if (!documentValue || documentValue.format !== "multifx.preset" ||
      !Number.isInteger(documentValue.schema_version) ||
      documentValue.schema_version < 2 || documentValue.schema_version > 12 ||
      !Array.isArray(documentValue.stages) ||
      !Array.isArray(documentValue.controllers) || documentValue.controllers.length > 64) {
    throw new Error("Browser preset controller document is invalid.");
  }
  const ids = new Set();
  const targets = new Set();
  for (const assignment of documentValue.controllers) {
    validateControllerAssignment(documentValue, assignment);
    const targetKey = `${assignment.target_stage_id}:${assignment.target_parameter_id}`;
    if (ids.has(assignment.id) || targets.has(targetKey)) {
      throw new Error("Browser preset controller IDs must be unique and a parameter may have only one controller assignment.");
    }
    ids.add(assignment.id);
    targets.add(targetKey);
  }
  return clone(documentValue.controllers);
}

export function upsertBrowserPresetControllerAssignment(documentValue, assignment) {
  validateBrowserPresetControllerAssignments(documentValue);
  validateControllerAssignment(documentValue, assignment);
  const targetKey = `${assignment.target_stage_id}:${assignment.target_parameter_id}`;
  const controllers = documentValue.controllers.filter((candidate) =>
    `${candidate.target_stage_id}:${candidate.target_parameter_id}` !== targetKey);
  const result = clone(documentValue);
  result.controllers = [...controllers, clone(assignment)];
  validateBrowserPresetControllerAssignments(result);
  return result;
}

export function removeBrowserPresetControllerAssignment(documentValue, controllerId) {
  validateBrowserPresetControllerAssignments(documentValue);
  if (typeof controllerId !== "string" ||
      !documentValue.controllers.some((assignment) => assignment.id === controllerId)) {
    throw new Error(`Preset controller '${controllerId}' does not exist in the loaded copy.`);
  }
  const result = clone(documentValue);
  result.controllers = result.controllers.filter((assignment) =>
    assignment.id !== controllerId);
  return result;
}

export function insertBrowserPresetNamStage(documentValue, { stageId, asset }) {
  if (!documentValue || documentValue.format !== "multifx.preset" ||
      !Number.isInteger(documentValue.schema_version) ||
      documentValue.schema_version < 7 || documentValue.schema_version > 12 ||
      !Array.isArray(documentValue.stages) ||
      !Array.isArray(documentValue.assets) ||
      !Array.isArray(documentValue.scenes) ||
      !Array.isArray(documentValue.controllers) ||
      typeof stageId !== "string" || stageId.length < 1 || stageId.length > 64 ||
      !/^[A-Za-z0-9][A-Za-z0-9._:-]*$/.test(stageId)) {
    throw new Error("Browser NAM stage-insertion inputs or schema are invalid.");
  }
  if (documentValue.stages.length >= PRESET_STAGE_LIMIT) {
    throw new Error(`Browser presets cannot contain more than ${PRESET_STAGE_LIMIT} stages.`);
  }
  const namIndices = [];
  for (let index = 0; index < documentValue.stages.length; index += 1) {
    if (documentValue.stages[index]?.effect_id === "nam-amp") namIndices.push(index);
  }
  if (namIndices.length >= 2 || documentValue.assets.filter(a => a.kind === "nam_model").length >= 2) {
    throw new Error("Browser presets cannot contain more than two NAM stages.");
  }
  if (namIndices.length > 0 && namIndices[0] < documentValue.stages.length - namIndices.length) {
    throw new Error("NAM stages must remain at the end of the supported browser graph.");
  }
  if (documentValue.stages.some((stage) => stage?.id === stageId)) {
    throw new Error(`Stage ID '${stageId}' already exists.`);
  }
  if (!asset || typeof asset !== "object" || Array.isArray(asset) ||
      typeof asset.id !== "string" ||
      !/^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$/.test(asset.id) ||
      asset.kind !== "nam_model" || typeof asset.sha256 !== "string" ||
      !/^[0-9a-f]{64}$/.test(asset.sha256) ||
      asset.path !== `models/${asset.sha256}.nam` ||
      !asset.provenance || typeof asset.provenance !== "object" ||
      Array.isArray(asset.provenance) ||
      ["origin", "license", "attribution"].some((key) =>
        typeof asset.provenance[key] !== "string" ||
        asset.provenance[key].trim().length === 0 ||
        asset.provenance[key].length > 512)) {
    throw new Error("NAM stage insertion requires a valid exact-hash model asset and provenance.");
  }
  if (documentValue.assets.some((candidate) => candidate?.id === asset.id)) {
    throw new Error(`NAM asset ID '${asset.id}' already exists.`);
  }

  const stageVersion = documentValue.schema_version >= 10 ? 2 : 1;
  const parameters = [
    { id: "model", type: "asset", value: asset.id },
    { id: "input_compensation_db", type: "number", value: 0 },
    { id: "tone_tilt_gain_db", type: "number", value: 0 },
  ];
  if (stageVersion === 2) {
    parameters.push(
      { id: "model_quality", type: "choice", value: "full" },
      { id: "model_quality_sha256", type: "string", value: asset.sha256 },
    );
  }
  const result = clone(documentValue);
  result.stages.push({
    id: stageId,
    effect_id: "nam-amp",
    effect_version: stageVersion,
    enabled: false,
    parameters,
  });
  result.assets.push(clone(asset));
  return result;
}

export function insertBrowserPresetStage(documentValue, stageValue, effectOrder) {
  if (!documentValue || documentValue.format !== "multifx.preset" ||
      !Array.isArray(documentValue.stages) || !Array.isArray(documentValue.assets) ||
      !Array.isArray(documentValue.scenes) || !Array.isArray(documentValue.controllers) ||
      !stageValue || typeof stageValue !== "object" ||
      typeof stageValue.id !== "string" || stageValue.id.length < 1 ||
      stageValue.id.length > 64 ||
      !/^[A-Za-z0-9][A-Za-z0-9._:-]*$/.test(stageValue.id) ||
      typeof stageValue.effect_id !== "string" ||
      typeof stageValue.enabled !== "boolean" ||
      !Array.isArray(stageValue.parameters) ||
      !effectOrder || typeof effectOrder !== "object") {
    throw new Error("Browser preset stage-insertion inputs are invalid.");
  }
  if (documentValue.stages.length >= PRESET_STAGE_LIMIT) {
    throw new Error(`Browser presets cannot contain more than ${PRESET_STAGE_LIMIT} stages.`);
  }
  if (!Object.hasOwn(effectOrder, stageValue.effect_id) ||
      !Number.isInteger(effectOrder[stageValue.effect_id])) {
    throw new Error(`Stage effect '${stageValue.effect_id}' is unsupported.`);
  }
  if (documentValue.stages.some((stage) =>
    stage?.id === stageValue.id)) {
    throw new Error(`Stage ID '${stageValue.id}' already exists.`);
  }
  if (documentValue.stages.some((stage) =>
    stage?.effect_id === stageValue.effect_id)) {
    throw new Error(`Stage effect '${stageValue.effect_id}' already exists.`);
  }
  for (const stage of documentValue.stages) {
    if (!stage || !Object.hasOwn(effectOrder, stage.effect_id) ||
        !Number.isInteger(effectOrder[stage.effect_id])) {
      throw new Error("Loaded preset contains an unsupported stage effect.");
    }
  }
  const result = clone(documentValue);
  const targetOrder = effectOrder[stageValue.effect_id];
  const insertionIndex = result.stages.findIndex((stage) =>
    effectOrder[stage.effect_id] > targetOrder);
  result.stages.splice(
    insertionIndex < 0 ? result.stages.length : insertionIndex,
    0,
    clone(stageValue),
  );
  return result;
}

export function moveBrowserPresetStage(documentValue, stageId, targetIndex, effectOrder) {
  if (!documentValue || documentValue.format !== "multifx.preset" ||
      !Array.isArray(documentValue.stages) ||
      typeof stageId !== "string" || stageId.length === 0 ||
      !Number.isSafeInteger(targetIndex) ||
      !effectOrder || typeof effectOrder !== "object") {
    throw new Error("Browser preset stage-move inputs are invalid.");
  }
  const matches = documentValue.stages.filter((stage) => stage?.id === stageId);
  if (matches.length !== 1) {
    throw new Error(`Preset stage '${stageId}' does not exist in the loaded copy.`);
  }
  const stage = matches[0];
  if (stage.effect_id === "nam-amp") {
    throw new Error("NAM stages can only be reordered with the dedicated swap control.");
  }
  if (targetIndex < 0 || targetIndex >= documentValue.stages.length) {
    throw new Error("Browser preset stage-move target is outside the loaded copy.");
  }
  const processingPass = (candidate) => {
    if (candidate?.effect_id === "nam-amp") return "nam";
    if (!Number.isInteger(effectOrder[candidate?.effect_id])) return null;
    // Keep the gate isolated even when moving across an empty pass.
    return presetPass(effectOrder[candidate.effect_id]);
  };
  const sourceIndex = documentValue.stages.indexOf(stage);
  const sourcePass = processingPass(stage);
  if (sourcePass === null || documentValue.stages.some((candidate) =>
    processingPass(candidate) === null)) {
    throw new Error("Loaded preset contains an unsupported stage effect.");
  }
  let passStart = sourceIndex;
  let passEnd = sourceIndex;
  while (passStart > 0 &&
      processingPass(documentValue.stages[passStart - 1]) === sourcePass) {
    passStart -= 1;
  }
  while (passEnd + 1 < documentValue.stages.length &&
      processingPass(documentValue.stages[passEnd + 1]) === sourcePass) {
    passEnd += 1;
  }
  if (targetIndex < passStart || targetIndex > passEnd) {
    throw new Error("A preset stage cannot cross the browser processing-pass boundary.");
  }
  if (targetIndex === sourceIndex) return clone(documentValue);
  const result = clone(documentValue);
  const [moved] = result.stages.splice(sourceIndex, 1);
  result.stages.splice(targetIndex, 0, moved);
  return result;
}

export function removeBrowserPresetStage(documentValue, stageId) {
  if (!documentValue || documentValue.format !== "multifx.preset" ||
      !Array.isArray(documentValue.stages) || !Array.isArray(documentValue.assets) ||
      !Array.isArray(documentValue.scenes) || !Array.isArray(documentValue.controllers) ||
      typeof stageId !== "string" ||
      stageId.length === 0) {
    throw new Error("Browser preset stage-removal inputs are invalid.");
  }
  const result = clone(documentValue);
  const stageIndex = result.stages.findIndex((stage) => stage?.id === stageId);
  if (stageIndex < 0) {
    throw new Error(`Preset stage '${stageId}' does not exist in the loaded copy.`);
  }
  result.stages.splice(stageIndex, 1);
  result.controllers = result.controllers.filter((assignment) =>
    assignment?.target_stage_id !== stageId);
  for (const scene of result.scenes) {
    if (!scene || !Array.isArray(scene.overrides)) {
      throw new Error("Browser preset scene overrides are invalid.");
    }
    scene.overrides = scene.overrides.filter((override) =>
      override?.stage_id !== stageId);
  }
  const referencedAssetIds = new Set();
  for (const stage of result.stages) {
    for (const parameter of stage?.parameters ?? []) {
      if (["asset", "asset-ref"].includes(parameter?.type) &&
          typeof parameter.value === "string") {
        referencedAssetIds.add(parameter.value);
      }
    }
  }
  if (result.stages.some(stage => stage.effect_id === "convolution-reverb") &&
      result.assets.some(a => a.kind === "impulse_response")) referencedAssetIds.add("asset.convolution");
  result.assets = result.assets.filter((asset) => referencedAssetIds.has(asset?.id));
  return result;
}

export function swapBrowserPresetNamStages(documentValue) {
  if (!documentValue || documentValue.format !== "multifx.preset" ||
      !Array.isArray(documentValue.stages) || !Array.isArray(documentValue.assets) ||
      !Array.isArray(documentValue.scenes)) {
    throw new Error("Browser preset NAM stage-swap inputs are invalid.");
  }
  const namIndices = [];
  for (let index = 0; index < documentValue.stages.length; index += 1) {
    if (documentValue.stages[index]?.effect_id === "nam-amp") namIndices.push(index);
  }
  if (namIndices.length !== 2 ||
      namIndices[0] !== documentValue.stages.length - 2 ||
      namIndices[1] !== documentValue.stages.length - 1) {
    throw new Error("Browser preset stage swapping requires exactly two final NAM stages.");
  }
  const result = clone(documentValue);
  [result.stages[namIndices[0]], result.stages[namIndices[1]]] =
    [result.stages[namIndices[1]], result.stages[namIndices[0]]];
  return result;
}

function sameValue(left, right) {
  return JSON.stringify(left) === JSON.stringify(right);
}

function parameterType(value) {
  if (typeof value === "boolean") return "boolean";
  if (typeof value === "number") return "number";
  if (typeof value === "string") return "choice";
  throw new Error("Preset edit parameters must be finite JSON scalars.");
}

function ensureDeltaRecord(value, label) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`${label} must be an object.`);
  }
}

function stageParameterValues(stage, documentValue, parameterDefaults) {
  const values = parameterDefaults(stage, documentValue);
  ensureDeltaRecord(values, `Preset stage '${stage.id}' parameter defaults`);
  return values;
}

function setStageParameters(stage, updates, documentValue, parameterDefaults) {
  ensureDeltaRecord(updates, `Preset stage '${stage.id}' edit parameters`);
  const known = stageParameterValues(stage, documentValue, parameterDefaults);
  const parameters = new Map(stage.parameters.map((parameter) => [parameter.id, parameter]));
  for (const [id, value] of Object.entries(updates)) {
    if (!Object.prototype.hasOwnProperty.call(known, id)) {
      throw new Error(`Preset schema ${documentValue.schema_version} cannot store '${stage.effect_id}.${id}'.`);
    }
    const type = parameterType(value);
    if (typeof known[id] !== typeof value) {
      throw new Error(`Preset edit '${stage.effect_id}.${id}' has an incompatible value type.`);
    }
    const current = parameters.get(id);
    if (current) {
      current.value = value;
    } else {
      parameters.set(id, { id, type, value });
    }
  }
  stage.parameters = [...parameters.values()];
}

function sceneOverrideFor(scene, stageId) {
  return scene.overrides.find((override) => override.stage_id === stageId) ?? null;
}

function setSceneStageParameters(
  scene, stage, updates, baseValues, documentValue,
) {
  ensureDeltaRecord(updates, `Scene '${scene.id}' stage edit parameters`);
  let override = sceneOverrideFor(scene, stage.id);
  const parameters = new Map((override?.parameters ?? []).map((parameter) => [
    parameter.id, parameter,
  ]));
  for (const [id, value] of Object.entries(updates)) {
    if (!Object.prototype.hasOwnProperty.call(baseValues, id)) {
      throw new Error(`Preset schema ${documentValue.schema_version} cannot store '${stage.effect_id}.${id}'.`);
    }
    if (typeof baseValues[id] !== typeof value) {
      throw new Error(`Scene edit '${stage.effect_id}.${id}' has an incompatible value type.`);
    }
    if (sameValue(value, baseValues[id])) {
      parameters.delete(id);
    } else {
      const existing = parameters.get(id);
      if (existing) existing.value = value;
      else parameters.set(id, { id, type: parameterType(value), value });
    }
  }
  if (parameters.size === 0) {
    if (override) {
      override.parameters = [];
      if (override.enabled === undefined) {
        scene.overrides = scene.overrides.filter((candidate) => candidate !== override);
      }
    }
  } else {
    if (!override) {
      override = { stage_id: stage.id, parameters: [] };
      scene.overrides.push(override);
    }
    override.parameters = [...parameters.values()];
  }
}

function mergeSceneOutputDsp(scene, delta, baseOutputDsp) {
  ensureDeltaRecord(delta, `Scene '${scene.id}' output DSP edit`);
  if (Object.keys(delta).length === 0) return;
  const effective = { ...(scene.output_dsp ?? baseOutputDsp), ...clone(delta) };
  if (sameValue(effective, baseOutputDsp)) delete scene.output_dsp;
  else scene.output_dsp = effective;
}

export function mergeBrowserPresetEditSnapshots(
  documentValue, snapshots, { effectIndex, parameterDefaults },
) {
  if (!documentValue || documentValue.format !== "multifx.preset" ||
      !Array.isArray(documentValue.stages) || !Array.isArray(documentValue.scenes) ||
      !(snapshots instanceof Map) || typeof parameterDefaults !== "function" ||
      !effectIndex || typeof effectIndex !== "object") {
    throw new Error("Browser preset edit snapshot inputs are invalid.");
  }
  const result = clone(documentValue);
  const baseSnapshot = snapshots.get("") ?? null;
  const stagesByEffect = new Map(result.stages.map((stage) => [stage.effect_id, stage]));
  const stagesById = new Map(result.stages.map((stage) => [stage.id, stage]));
  const requireNamStage = (stageId, label) => {
    const stage = stagesById.get(stageId);
    if (!stage || stage.effect_id !== "nam-amp") {
      throw new Error(`${label} references missing or unsupported NAM stage '${stageId}'.`);
    }
    return stage;
  };
  const applyBaseSnapshot = (snapshot) => {
    ensureDeltaRecord(snapshot, "Base preset edit snapshot");
    ensureDeltaRecord(snapshot.enabledByEffect ?? {}, "Base enabled edits");
    ensureDeltaRecord(snapshot.enabledByStageId ?? {}, "Base stage-enabled edits");
    ensureDeltaRecord(snapshot.parametersByEffect ?? {}, "Base parameter edits");
    ensureDeltaRecord(snapshot.parametersByStageId ?? {}, "Base stage-parameter edits");
    for (const [effectId, enabled] of Object.entries(snapshot.enabledByEffect ?? {})) {
      const stage = stagesByEffect.get(effectId);
      if (stage && Object.hasOwn(effectIndex, effectId) && effectId !== "nam-amp") {
        if (typeof enabled !== "boolean") throw new Error("Preset enabled edits must be boolean.");
        stage.enabled = enabled;
      }
    }
    for (const [effectId, updates] of Object.entries(snapshot.parametersByEffect ?? {})) {
      const stage = stagesByEffect.get(effectId);
      if (stage && Object.hasOwn(effectIndex, effectId) && effectId !== "nam-amp") {
        setStageParameters(stage, updates, result, parameterDefaults);
      }
    }
    for (const [stageId, enabled] of Object.entries(snapshot.enabledByStageId ?? {})) {
      const stage = requireNamStage(stageId, "Base NAM enabled edit");
      if (typeof enabled !== "boolean") {
        throw new Error("Preset NAM stage enabled edits must be boolean.");
      }
      stage.enabled = enabled;
    }
    for (const [stageId, updates] of Object.entries(snapshot.parametersByStageId ?? {})) {
      setStageParameters(
        requireNamStage(stageId, "Base NAM parameter edit"),
        updates, result, parameterDefaults,
      );
    }
    const outputDspUpdates = snapshot.outputDsp ?? {};
    ensureDeltaRecord(outputDspUpdates, "Base output DSP edits");
    if (Object.keys(outputDspUpdates).length > 0) {
      if (result.schema_version < 3 || !result.output_dsp) {
        throw new Error("This preset schema cannot store edited output DSP settings.");
      }
      result.output_dsp = { ...result.output_dsp, ...clone(outputDspUpdates) };
    }
  };
  if (baseSnapshot) applyBaseSnapshot(baseSnapshot);

  const baseValuesByEffect = new Map(result.stages.map((stage) => [
    stage.effect_id,
    stage.effect_id === "nam-amp"
      ? null : stageParameterValues(stage, result, parameterDefaults),
  ]));
  const baseValuesByStageId = new Map(result.stages.map((stage) => [
    stage.id, stageParameterValues(stage, result, parameterDefaults),
  ]));
  const baseEnabledByEffect = new Map(result.stages.map((stage) => [
    stage.effect_id, stage.enabled,
  ]));
  const baseEnabledByStageId = new Map(result.stages.map((stage) => [
    stage.id, stage.enabled,
  ]));
  const baseOutputDsp = result.schema_version >= 3
    ? clone(result.output_dsp) : null;

  for (const [sceneId, snapshot] of snapshots) {
    if (sceneId === "") continue;
    const scene = result.scenes.find((candidate) => candidate.id === sceneId);
    if (!scene) throw new Error(`Preset edit snapshot references unknown scene '${sceneId}'.`);
    ensureDeltaRecord(snapshot, `Scene '${sceneId}' edit snapshot`);
    ensureDeltaRecord(snapshot.enabledByEffect ?? {}, `Scene '${sceneId}' enabled edits`);
    ensureDeltaRecord(snapshot.enabledByStageId ?? {}, `Scene '${sceneId}' stage-enabled edits`);
    ensureDeltaRecord(snapshot.parametersByEffect ?? {}, `Scene '${sceneId}' parameter edits`);
    ensureDeltaRecord(snapshot.parametersByStageId ?? {}, `Scene '${sceneId}' stage-parameter edits`);
    for (const [effectId, enabled] of Object.entries(snapshot.enabledByEffect ?? {})) {
      const stage = stagesByEffect.get(effectId);
      if (!stage || !Object.hasOwn(effectIndex, effectId) || effectId === "nam-amp") continue;
      if (typeof enabled !== "boolean") throw new Error("Preset scene enabled edits must be boolean.");
      let override = sceneOverrideFor(scene, stage.id);
      if (enabled === baseEnabledByEffect.get(effectId)) {
        if (override) delete override.enabled;
      } else if (!override) {
        override = { stage_id: stage.id, parameters: [], enabled };
        scene.overrides.push(override);
      } else {
        override.enabled = enabled;
      }
      if (override?.parameters?.length === 0 && override.enabled === undefined) {
        scene.overrides = scene.overrides.filter((candidate) => candidate !== override);
      }
    }
    for (const [stageId, enabled] of Object.entries(snapshot.enabledByStageId ?? {})) {
      const stage = requireNamStage(stageId, `Scene '${sceneId}' NAM enabled edit`);
      if (typeof enabled !== "boolean") {
        throw new Error("Preset scene NAM stage enabled edits must be boolean.");
      }
      let override = sceneOverrideFor(scene, stageId);
      if (enabled === baseEnabledByStageId.get(stageId)) {
        if (override && override.parameters.length > 0) {
          override.enabled = enabled;
        } else if (override) {
          delete override.enabled;
        }
      } else if (!override) {
        override = { stage_id: stageId, parameters: [], enabled };
        scene.overrides.push(override);
      } else {
        override.enabled = enabled;
      }
      if (override?.parameters?.length === 0 && override.enabled === undefined) {
        scene.overrides = scene.overrides.filter((candidate) => candidate !== override);
      }
    }
    for (const [effectId, updates] of Object.entries(snapshot.parametersByEffect ?? {})) {
      const stage = stagesByEffect.get(effectId);
      if (!stage || !Object.hasOwn(effectIndex, effectId) || effectId === "nam-amp") continue;
      setSceneStageParameters(
        scene, stage, updates, baseValuesByEffect.get(effectId) ?? {}, result,
      );
    }
    for (const [stageId, updates] of Object.entries(snapshot.parametersByStageId ?? {})) {
      const stage = requireNamStage(stageId, `Scene '${sceneId}' NAM parameter edit`);
      setSceneStageParameters(
        scene, stage, updates, baseValuesByStageId.get(stageId) ?? {}, result,
      );
    }
    if (snapshot.outputDsp && Object.keys(snapshot.outputDsp).length > 0) {
      if (!baseOutputDsp) {
        throw new Error("This preset schema cannot store scene output DSP settings.");
      }
      mergeSceneOutputDsp(scene, snapshot.outputDsp, baseOutputDsp);
    }
  }
  return result;
}
