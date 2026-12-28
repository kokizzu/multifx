import { rigProcessOrder } from "./preset_process_order.mjs";
import { validDriveScene } from "./scene_drives.mjs";

const FORMAT = "multifx.session-tone-snapshot";
const VERSION = 1;
export const SESSION_TONE_EFFECT_CATALOG_ID = "multifx.browser-effect-slots";
export const SESSION_TONE_EFFECT_CATALOG_VERSION = 1;
const MAX_SNAPSHOT_BYTES = 128 * 1024;
const SAFE_KEYS = new Set([
  "enabled", "type", "modulation", "voices", "chorus", "tremolo", "phaser", "flanger",
  "rate_hz", "depth_percent", "level_percent", "time_ms", "feedback",
  "stereo_wet_width",
  "feedback_percent",
  "mix_percent", "reverb", "mode", "time_seconds", "predelay_ms",
  "color_percent", "spread", "offset_ms", "wobble_percent", "crossover_hz",
  "wobble_enabled", "crossover_enabled", "diffuse_enabled", "gain_db",
  "grunt-boost-project-authored", "dattorro-reverb", "envelope-wah",
  "multiband-compressor", "three-band-drive",
  "bass-attack-softener", "softening", "tone_hz", "pick-burst", "decay_ms", "power",
  "mono-guitar-synth", "waveform", "level", "gate_threshold_db", "portamento_ms",
  "arpeggiator_enabled", "arpeggiator_steps", "arpeggiator_division",
  "arpeggiator_tempo_bpm", "arpeggiator_gate_percent", "arpeggiator_release_ms",
  "arpeggiator_free_step_ms",
  ...Array.from({ length: 16 }, (_, i) => `arp_step_${i + 1}_semitones`),
  "sensitivity", "minimum_hz", "maximum_hz", "resonance_q", "level_db",
  "attack_ms", "release_ms", "smoothing_ms", "direction", "filter_mode",
  "voicing", "compressor", "threshold_db", "ratio", "knee_db", "makeup_db",
  "mix", "guitar-graphic-eq", "layout", "bandwidth_mode", "outer_band_mode",
  "master_q", "gains_db", "delay", "tempo_sync", "bpm", "division",
  "tone-tilt",
  "low_mid_crossover_hz", "mid_high_crossover_hz", "crossover_slope",
  "auto_attack_release", "low_threshold_db", "low_ratio", "low_knee_db",
  "low_attack_ms", "low_release_ms", "low_level_db", "low_detector",
  "low_muted", "mid_threshold_db", "mid_ratio", "mid_knee_db",
  "mid_attack_ms", "mid_release_ms", "mid_level_db", "mid_detector",
  "mid_muted", "high_threshold_db", "high_ratio", "high_knee_db",
  "high_attack_ms", "high_release_ms", "high_level_db", "high_detector",
  "high_muted", "output_level_db", "balance_percent", "bypass_mode",
  "cross_band_link", "low_band_audio_high_pass", "peak_maximize",
  "low_harmonic_mode", "mid_harmonic_mode", "high_harmonic_mode",
  "mid_drive", "high_drive", "low_mute", "mid_mute", "high_mute", "low_solo",
  "mid_solo", "high_solo", "mid_character", "high_character",
  "oversampling_4x", "post_eq_80_hz_db", "post_eq_180_hz_db",
  "post_eq_400_hz_db", "post_eq_800_hz_db", "post_eq_1600_hz_db",
  "post_eq_3000_hz_db", "post_eq_5000_hz_db",
]);

function record(value, label) {
  if (value === null || typeof value !== "object" || Array.isArray(value) ||
      Object.getPrototypeOf(value) !== Object.prototype) {
    throw new TypeError(`${label} must be a plain object.`);
  }
}

function exactFields(value, required, optional, label) {
  record(value, label);
  const allowed = new Set([...required, ...optional]);
  for (const key of Object.keys(value)) {
    if (!allowed.has(key)) throw new TypeError(`${label} contains an unsupported field.`);
  }
  for (const key of required) {
    if (!Object.hasOwn(value, key)) throw new TypeError(`${label} is missing '${key}'.`);
  }
}

function integer(value, label, minimum, maximum) {
  if (!Number.isSafeInteger(value) || value < minimum || value > maximum) {
    throw new RangeError(`${label} is outside its supported integer range.`);
  }
}

function copySetting(value, label = "setting", strict = false, depth = 0) {
  if (depth > 16) throw new RangeError(`${label} is nested too deeply.`);
  if (value === null || typeof value === "boolean") return value;
  if (typeof value === "number") {
    if (!Number.isFinite(value)) throw new TypeError(`${label} must be finite.`);
    return value;
  }
  if (typeof value === "string") {
    if (value.length > 64 || !/^[A-Za-z0-9_-]*$/.test(value)) {
      throw new TypeError(`${label} contains unsupported text.`);
    }
    return value;
  }
  if (Array.isArray(value)) {
    if (value.length > 256) throw new RangeError(`${label} is too large.`);
    return value.map((item, index) => copySetting(
      item, `${label}[${index}]`, strict, depth + 1,
    ));
  }
  record(value, label);
  const copy = {};
  for (const key of Object.keys(value).sort()) {
    if (!SAFE_KEYS.has(key)) {
      if (strict) throw new TypeError(`${label} contains an unsupported field.`);
      continue;
    }
    copy[key] = copySetting(value[key], `${label}.${key}`, strict, depth + 1);
  }
  return copy;
}

export function validateToneRig(tone) {
  if (Object.hasOwn(tone, "rig_order") &&
      (!rigProcessOrder(tone.rig_order) || tone.rig_order.length !== tone.enabled_effect_slots.length))
    throw new TypeError("Invalid recording-start block order.");
  if (Object.hasOwn(tone, "drives") && !validDriveScene(tone.drives))
    throw new TypeError("Invalid recording-start drive settings.");
}

/** Validate an imported start-tone snapshot against this exact browser catalog. */
export function parseSessionToneSnapshotForApply(snapshotText, expectedCatalog) {
  if (typeof snapshotText !== "string" || snapshotText.length < 2 ||
      new TextEncoder().encode(snapshotText).byteLength > MAX_SNAPSHOT_BYTES) {
    throw new RangeError("Tone snapshot is missing or exceeds the size limit.");
  }
  let snapshot;
  try {
    snapshot = JSON.parse(snapshotText);
  } catch {
    throw new TypeError("Tone snapshot is not valid JSON.");
  }
  exactFields(snapshot, [
    "format", "schema_version", "snapshot_kind", "take_id", "captured_at",
    "audio", "effect_catalog", "tone", "omitted", "capture",
  ], [], "Tone snapshot");
  if (snapshot.format !== FORMAT || snapshot.schema_version !== VERSION ||
      snapshot.snapshot_kind !== "recording-start" ||
      typeof snapshot.take_id !== "string" ||
      !/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(snapshot.take_id) ||
      typeof snapshot.captured_at !== "string" ||
      !Number.isFinite(Date.parse(snapshot.captured_at))) {
    throw new TypeError("Tone snapshot identity or version is unsupported.");
  }
  exactFields(snapshot.audio, [
    "sample_rate_hz", "dry_channels", "processed_channels", "encoding",
  ], [], "Tone snapshot audio metadata");
  integer(snapshot.audio.sample_rate_hz, "sample rate", 8000, 192000);
  integer(snapshot.audio.dry_channels, "dry channel count", 1, 2);
  integer(snapshot.audio.processed_channels, "processed channel count", 1, 2);
  if (snapshot.audio.encoding !== "pcm_s16le") {
    throw new TypeError("Tone snapshot audio encoding is unsupported.");
  }
  exactFields(expectedCatalog, ["id", "version", "slotCount", "sceneSchemaVersion"], [],
    "Expected browser effect catalog");
  integer(expectedCatalog.version, "browser effect catalog version", 1, 1000);
  integer(expectedCatalog.slotCount, "browser effect slot count", 1, 256);
  integer(expectedCatalog.sceneSchemaVersion, "browser scene schema version", 1, 1000);
  exactFields(snapshot.effect_catalog, ["id", "version", "slot_count"], [],
    "Tone snapshot effect catalog");
  if (snapshot.effect_catalog.id !== expectedCatalog.id ||
      snapshot.effect_catalog.id !== SESSION_TONE_EFFECT_CATALOG_ID ||
      snapshot.effect_catalog.version !== expectedCatalog.version ||
      snapshot.effect_catalog.slot_count !== expectedCatalog.slotCount) {
    throw new TypeError("Tone snapshot effect catalog is unsupported by this browser.");
  }
  exactFields(snapshot.tone, ["enabled_effect_slots", "output_dsp", "scope"], [
    "clean_boost_db", "parameters", "rig_order", "drives",
  ], "Tone settings");
  if (snapshot.tone.scope !== "browser-supported-scene-fields" ||
      !Array.isArray(snapshot.tone.enabled_effect_slots) ||
      snapshot.tone.enabled_effect_slots.length !== expectedCatalog.slotCount ||
      snapshot.tone.enabled_effect_slots.some((enabled) => typeof enabled !== "boolean")) {
    throw new TypeError("Tone snapshot effect mask is malformed or unsupported.");
  }
  const outputDsp = copySetting(snapshot.tone.output_dsp, "output DSP", true);
  let cleanBoostDb;
  if (Object.hasOwn(snapshot.tone, "clean_boost_db")) {
    cleanBoostDb = snapshot.tone.clean_boost_db;
    if (typeof cleanBoostDb !== "number" || !Number.isFinite(cleanBoostDb)) {
      throw new TypeError("Tone snapshot Clean Boost setting is malformed.");
    }
  }
  let parameters;
  if (Object.hasOwn(snapshot.tone, "parameters")) {
    parameters = copySetting(snapshot.tone.parameters, "effect parameters", true);
  }
  if (!Array.isArray(snapshot.omitted) || snapshot.omitted.length > 128 ||
      snapshot.omitted.some((item) => typeof item !== "string" || item.length > 128)) {
    throw new TypeError("Tone snapshot omission metadata is malformed.");
  }
  exactFields(snapshot.capture, ["frames", "dropped_frames", "truncated"], [],
    "Tone snapshot capture metadata");
  integer(snapshot.capture.frames, "captured frames", 1, 0x7fffffff);
  integer(snapshot.capture.dropped_frames, "dropped frames", 0, 0x7fffffff);
  if (typeof snapshot.capture.truncated !== "boolean" ||
      snapshot.capture.truncated !== (snapshot.capture.dropped_frames > 0)) {
    throw new TypeError("Tone snapshot capture metadata is inconsistent.");
  }
  const scene = {
    source_schema_version: expectedCatalog.sceneSchemaVersion,
    name: "Recording start",
    enabled: snapshot.tone.enabled_effect_slots.slice(),
    outputDsp,
  };
  if (cleanBoostDb !== undefined) scene.cleanBoostDb = cleanBoostDb;
  if (parameters !== undefined) scene.parameters = parameters;
  validateToneRig(snapshot.tone);
  if (snapshot.tone.rig_order) scene.rigOrder = snapshot.tone.rig_order;
  if (snapshot.tone.drives) scene.drives = snapshot.tone.drives;
  return scene;
}

/** Freeze a privacy-safe snapshot of the browser's serializable scene state. */
export function createSessionToneSnapshot({
  takeId, capturedAt, sampleRate, dryChannels, processedChannels,
  effectCatalogVersion = SESSION_TONE_EFFECT_CATALOG_VERSION, scene,
}) {
  if (typeof takeId !== "string" ||
      !/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(takeId)) {
    throw new TypeError("takeId must be a UUID.");
  }
  if (typeof capturedAt !== "string" || !Number.isFinite(Date.parse(capturedAt))) {
    throw new TypeError("capturedAt must be date-compatible text.");
  }
  integer(sampleRate, "sampleRate", 8000, 192000);
  integer(dryChannels, "dryChannels", 1, 2);
  integer(processedChannels, "processedChannels", 1, 2);
  integer(effectCatalogVersion, "effectCatalogVersion", 1, 1000);
  record(scene, "scene");
  for (const key of ["name", "enabled", "outputDsp"]) {
    if (!Object.hasOwn(scene, key)) throw new TypeError(`scene is missing '${key}'.`);
  }
  if (typeof scene.name !== "string" || !scene.name.trim() ||
      !Array.isArray(scene.enabled) || scene.enabled.length < 1 ||
      scene.enabled.length > 256 || scene.enabled.some((value) => typeof value !== "boolean")) {
    throw new TypeError("scene has an invalid name or effect mask.");
  }
  if (Object.hasOwn(scene, "cleanBoostDb") &&
      (typeof scene.cleanBoostDb !== "number" || !Number.isFinite(scene.cleanBoostDb))) {
    throw new TypeError("cleanBoostDb must be finite.");
  }
  if (Object.hasOwn(scene, "parameters")) record(scene.parameters, "scene parameters");
  const tone = {
    enabled_effect_slots: scene.enabled.slice(),
    output_dsp: copySetting(scene.outputDsp, "outputDsp"),
    scope: "browser-supported-scene-fields",
  };
  if (Object.hasOwn(scene, "rigOrder")) tone.rig_order = scene.rigOrder;
  if (Object.hasOwn(scene, "drives")) tone.drives = scene.drives;
  validateToneRig(tone);
  if (Object.hasOwn(scene, "cleanBoostDb")) tone.clean_boost_db = scene.cleanBoostDb;
  if (Object.hasOwn(scene, "parameters")) {
    tone.parameters = copySetting(scene.parameters, "parameters");
  }
  return JSON.stringify({
    format: FORMAT,
    schema_version: VERSION,
    snapshot_kind: "recording-start",
    take_id: takeId,
    captured_at: capturedAt,
    audio: {
      sample_rate_hz: sampleRate,
      dry_channels: dryChannels,
      processed_channels: processedChannels,
      encoding: "pcm_s16le",
    },
    effect_catalog: {
      id: SESSION_TONE_EFFECT_CATALOG_ID,
      version: effectCatalogVersion,
      slot_count: scene.enabled.length,
    },
    tone,
    omitted: [
      "model and impulse-response assets",
      "device identities and input calibration",
      "controller bindings",
      "effect parameters without a browser scene serializer",
    ],
  }, null, 2);
}

/** Add exact take dimensions while preserving the immutable start-time tone. */
export function completeSessionToneSnapshot(snapshotText, recording) {
  if (typeof snapshotText !== "string" || snapshotText.length > 128 * 1024) {
    throw new TypeError("A bounded session tone snapshot is required.");
  }
  exactFields(recording, ["frames", "sampleRate", "dryChannels", "channels", "droppedFrames"], [], "recording");
  const snapshot = JSON.parse(snapshotText);
  exactFields(snapshot, [
    "format", "schema_version", "snapshot_kind", "take_id", "captured_at",
    "audio", "effect_catalog", "tone", "omitted",
  ], [], "snapshot");
  if (snapshot.format !== FORMAT || snapshot.schema_version !== VERSION ||
      snapshot.snapshot_kind !== "recording-start" ||
      snapshot.audio.sample_rate_hz !== recording.sampleRate ||
      snapshot.audio.dry_channels !== recording.dryChannels ||
      snapshot.audio.processed_channels !== recording.channels) {
    throw new TypeError("recording metadata does not match the start snapshot.");
  }
  integer(recording.frames, "frames", 1, 0x7fffffff);
  integer(recording.sampleRate, "sampleRate", 8000, 192000);
  integer(recording.dryChannels, "dryChannels", 1, 2);
  integer(recording.channels, "channels", 1, 2);
  integer(recording.droppedFrames, "droppedFrames", 0, 0x7fffffff);
  snapshot.capture = {
    frames: recording.frames,
    dropped_frames: recording.droppedFrames,
    truncated: recording.droppedFrames > 0,
  };
  return JSON.stringify(snapshot, null, 2);
}
