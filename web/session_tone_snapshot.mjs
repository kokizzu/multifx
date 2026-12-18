const FORMAT = "multifx.session-tone-snapshot";
const VERSION = 1;
const SAFE_KEYS = new Set([
  "enabled", "type", "modulation", "voices", "chorus", "tremolo", "phaser", "flanger",
  "rate_hz", "depth_percent", "level_percent", "time_ms", "feedback_percent",
  "mix_percent", "reverb", "mode", "time_seconds", "predelay_ms",
  "color_percent", "spread", "offset_ms", "wobble_percent", "crossover_hz",
  "wobble_enabled", "crossover_enabled", "diffuse_enabled", "gain_db",
  "grunt-boost-project-authored", "dattorro-reverb", "envelope-wah",
  "sensitivity", "minimum_hz", "maximum_hz", "resonance_q", "level_db",
  "attack_ms", "release_ms", "smoothing_ms", "direction", "filter_mode",
  "voicing", "compressor", "threshold_db", "ratio", "knee_db", "makeup_db",
  "mix", "guitar-graphic-eq", "layout", "bandwidth_mode", "outer_band_mode",
  "master_q", "gains_db", "delay", "tempo_sync", "bpm", "division",
  "tone-tilt",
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

function copySetting(value, label = "setting") {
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
    return value.map((item, index) => copySetting(item, `${label}[${index}]`));
  }
  record(value, label);
  const copy = {};
  for (const key of Object.keys(value).sort()) {
    if (!SAFE_KEYS.has(key)) continue;
    copy[key] = copySetting(value[key], `${label}.${key}`);
  }
  return copy;
}

/** Freeze a privacy-safe snapshot of the browser's serializable scene state. */
export function createSessionToneSnapshot({
  takeId, capturedAt, sampleRate, dryChannels, processedChannels,
  effectCatalogVersion = 1, scene,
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
      id: "multifx.browser-effect-slots",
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
