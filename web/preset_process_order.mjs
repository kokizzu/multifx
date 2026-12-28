export const BROWSER_PRESET_EFFECT_INDEX = Object.freeze({
  "mono-guitar-synth": 52,
  compressor: 6,
  "envelope-wah": 8,
  "clean-boost": 9,
  "transparent-overdrive": 10,
  delay: 21,
  "guitar-graphic-eq": 25,
  "tone-tilt": 27,
  "multiband-compressor": 45,
  "grunt-boost-project-authored": 160,
  "dattorro-reverb": 162,
  "three-band-drive": 163,
  "bass-attack-softener": 166,
  "pick-burst": 167,
});

export const PRESET_STAGE_LIMIT = Object.keys(BROWSER_PRESET_EFFECT_INDEX).length;
export const OVERDRIVE_SCHEMA = Object.freeze({
  drive: { type: "number", minimum: 0, maximum: 0.5, defaultValue: 0.15 },
  level_db: { type: "number", minimum: -24, maximum: 12, defaultValue: -3 },
  mix: { type: "number", minimum: 0, maximum: 1, defaultValue: 0.35 },
});

export function validOverdrive(values, partial = false) {
  return values !== null && typeof values === "object" && !Array.isArray(values) &&
    (partial || Object.keys(values).length === 3) &&
    Object.entries(values).every(([key, value]) => Object.hasOwn(OVERDRIVE_SCHEMA, key) &&
      Number.isFinite(value) && value >= OVERDRIVE_SCHEMA[key].minimum &&
      value <= OVERDRIVE_SCHEMA[key].maximum);
}

const PRESET_STAGE_INDEX_SET = new Set(
  Object.values(BROWSER_PRESET_EFFECT_INDEX),
);

export function buildPresetProcessOrder(
  stageOrder,
  effectCount = 168,
  pipelineCount = 96,
  generatorIndex = 108,
) {
  if (!Array.isArray(stageOrder) || stageOrder.length > PRESET_STAGE_LIMIT ||
      !Number.isSafeInteger(effectCount) || effectCount < pipelineCount ||
      !Number.isSafeInteger(pipelineCount) || pipelineCount < 1 ||
      !Number.isSafeInteger(generatorIndex) || generatorIndex < 0) {
    return null;
  }

  const seen = new Set();
  const pipelineStages = [];
  const extraStages = [];
  let extraStageSeen = false;
  for (const index of stageOrder) {
    if (!Number.isSafeInteger(index) || index < 0 || index >= effectCount ||
        index === generatorIndex || !PRESET_STAGE_INDEX_SET.has(index) ||
        seen.has(index)) {
      return null;
    }
    seen.add(index);
    if (index < pipelineCount) {
      if (extraStageSeen) return null;
      pipelineStages.push(index);
    } else {
      extraStageSeen = true;
      extraStages.push(index);
    }
  }

  const pipelineOrder = new Uint16Array(pipelineCount);
  for (let index = 0; index < pipelineCount; index += 1) {
    pipelineOrder[index] = index;
  }
  const extraCount = effectCount - pipelineCount -
    (generatorIndex >= pipelineCount && generatorIndex < effectCount ? 1 : 0);
  const extraOrder = new Uint16Array(extraCount);
  let extraPosition = 0;
  for (let index = pipelineCount; index < effectCount; index += 1) {
    if (index !== generatorIndex) extraOrder[extraPosition++] = index;
  }
  const reorderSlots = (baseOrder, requestedOrder) => {
    const requestedSet = new Set(requestedOrder);
    const slots = [];
    for (let index = 0; index < baseOrder.length; index += 1) {
      if (requestedSet.has(baseOrder[index])) slots.push(index);
    }
    if (slots.length !== requestedOrder.length) return null;
    const result = baseOrder.slice();
    for (let index = 0; index < slots.length; index += 1) {
      result[slots[index]] = requestedOrder[index];
    }
    return result;
  };
  const orderedPipeline = reorderSlots(pipelineOrder, pipelineStages);
  const orderedExtras = reorderSlots(extraOrder, extraStages);
  if (orderedPipeline === null || orderedExtras === null) return null;
  return {
    pipelineOrder: orderedPipeline,
    extraOrder: orderedExtras,
    stageOrder: Uint16Array.from(stageOrder),
  };
}

// Match the Worklet's generator pre-pass and dedicated output calls.
// 94 and 95 are placeholders during the regular pipeline pass.
export function activeRigSignalOrder(stageOrder) {
  const { pipelineOrder, extraOrder } = buildPresetProcessOrder(stageOrder);
  return [108, ...pipelineOrder.filter(index => index !== 94 && index !== 95),
    ...extraOrder, 94, 95];
}

// Input trim feeds the dry path. The gate at 4 feeds the pre-pedal pitch
// engine. Never cross these anchors or the Worklet's two processing passes.
function moveGroup(id) {
  if (id >= 1 && id <= 3) return 1;
  if (id >= 5 && id < 94) return 2;
  if (id >= 96 && id < 168 && id !== 108) return 3;
  return 0;
}

export function canMoveRigBlock(from, to) {
  return from !== to && moveGroup(from) !== 0 && moveGroup(from) === moveGroup(to);
}

export function moveRigBlock(order, from, to, enabled) {
  if (!canMoveRigBlock(from, to) || !enabled[from] || !enabled[to]) return null;
  const a = order.indexOf(from);
  const b = order.indexOf(to);
  if (a < 0 || b < 0) return null;
  // Rotate only active slots. Bypassed blocks keep their original positions.
  const next = order.slice();
  const step = Math.sign(b - a);
  let slot = a;
  for (let i = a + step; i !== b + step; i += step) {
    if (!enabled[order[i]]) continue;
    next[slot] = order[i];
    slot = i;
  }
  next[b] = from;
  return next;
}

export function rigProcessOrder(order) {
  const base = activeRigSignalOrder([]);
  if (!Array.isArray(order) || order.length !== base.length ||
      new Set(order).size !== base.length ||
      !base.every((id, i) => id === order[i] || (Number.isInteger(order[i]) &&
        moveGroup(id) && moveGroup(id) === moveGroup(order[i])))) return null;
  return {
    pipelineOrder: Uint16Array.from([...order.slice(1, 95), 94, 95]),
    extraOrder: Uint16Array.from(order.slice(95, -2)),
  };
}

export function canApplyPresetProcessOrder(current, requested, active) {
  if (!current || !requested ||
      !ArrayBuffer.isView(current.pipelineOrder) ||
      !ArrayBuffer.isView(current.extraOrder) ||
      !ArrayBuffer.isView(requested.pipelineOrder) ||
      !ArrayBuffer.isView(requested.extraOrder)) {
    return false;
  }
  if (!active) return true;
  return current.pipelineOrder.length === requested.pipelineOrder.length &&
    current.extraOrder.length === requested.extraOrder.length &&
    current.pipelineOrder.every((index, position) =>
      index === requested.pipelineOrder[position]) &&
    current.extraOrder.every((index, position) =>
      index === requested.extraOrder[position]);
}
