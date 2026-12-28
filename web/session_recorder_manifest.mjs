import { inspectPcm16WavBlob } from "./session_recorder_wav.mjs";
import { validateToneRig } from "./session_tone_snapshot.mjs";

const FORMAT = "multifx.session-take";
const VERSION_WITH_TONE = 1;
const VERSION_WITHOUT_TONE = 2;
const MAX_MANIFEST_BYTES = 16 * 1024;
const MAX_TONE_SNAPSHOT_BYTES = 128 * 1024;
const MAX_RECORD_SECONDS = 300;
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const TIMESTAMP_PATTERN = /^\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}\.\d{3}Z$/;
const FILE_PREFIX = "multifx";
const TONE_FORMAT = "multifx.session-tone-snapshot";
const TONE_CATALOG_ID = "multifx.browser-effect-slots";

function assertRecord(value, label) {
  if (value === null || typeof value !== "object" || Array.isArray(value) ||
      Object.getPrototypeOf(value) !== Object.prototype) {
    throw new TypeError(`${label} must be a JSON object.`);
  }
}

function assertExactFields(value, required, optional, label) {
  assertRecord(value, label);
  const allowed = new Set([...required, ...optional]);
  for (const key of Object.keys(value)) {
    if (!allowed.has(key)) throw new TypeError(`${label} contains an unsupported field.`);
  }
  for (const key of required) {
    if (!Object.hasOwn(value, key)) throw new TypeError(`${label} is missing a required field.`);
  }
}

function assertInteger(value, label, minimum, maximum) {
  if (!Number.isSafeInteger(value) || value < minimum || value > maximum) {
    throw new RangeError(`${label} is outside its supported range.`);
  }
}

function assertUuid(value, label = "take ID") {
  if (typeof value !== "string" || !UUID_PATTERN.test(value)) {
    throw new TypeError(`${label} must be a UUID.`);
  }
}

function assertTimestamp(value) {
  if (typeof value !== "string" || !TIMESTAMP_PATTERN.test(value)) {
    throw new TypeError("Take filenames must use the UTC timestamp format.");
  }
  const normalized = value.replace(
    /T(\d{2})-(\d{2})-(\d{2})\./,
    "T$1:$2:$3.",
  );
  if (!Number.isFinite(Date.parse(normalized)) ||
      new Date(normalized).toISOString().replaceAll(":", "-") !== value) {
    throw new TypeError("Take filenames contain an invalid UTC timestamp.");
  }
}

function assertLocalFilename(value, label) {
  if (typeof value !== "string" || value.length < 1 || value.length > 192 ||
      !/^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(value) || value.includes("..") ||
      value.includes("/") || value.includes("\\")) {
    throw new TypeError(`${label} must be a safe local filename without a path.`);
  }
}

export function createSessionTakeFileNames(timestamp, takeId) {
  assertTimestamp(timestamp);
  assertUuid(takeId);
  return Object.freeze({
    manifest: `${FILE_PREFIX}-session-${timestamp}-${takeId}.json`,
    dryWav: `${FILE_PREFIX}-dry-${timestamp}-${takeId}.wav`,
    processedWav: `${FILE_PREFIX}-processed-${timestamp}-${takeId}.wav`,
    toneSnapshot: `${FILE_PREFIX}-tone-${timestamp}-${takeId}.json`,
  });
}

function assertRecording(recording) {
  assertRecord(recording, "Recording metadata");
  assertInteger(recording.sampleRate, "Sample rate", 8000, 192000);
  assertInteger(recording.frames, "Frame count", 1, Math.floor(recording.sampleRate * MAX_RECORD_SECONDS));
  assertInteger(recording.dryChannels, "Dry channel count", 1, 2);
  assertInteger(recording.channels, "Processed channel count", 1, 2);
  assertInteger(recording.droppedFrames, "Dropped-frame count", 0, 0x7fffffff);
}

function validateToneSnapshotText(toneSnapshotText, expected) {
  if (typeof toneSnapshotText !== "string" || toneSnapshotText.length < 2 ||
      new TextEncoder().encode(toneSnapshotText).byteLength > MAX_TONE_SNAPSHOT_BYTES) {
    throw new RangeError("Tone snapshot is missing or exceeds the size limit.");
  }
  let snapshot;
  try {
    snapshot = JSON.parse(toneSnapshotText);
  } catch {
    throw new TypeError("Tone snapshot is not valid JSON.");
  }
  assertExactFields(snapshot, [
    "format", "schema_version", "snapshot_kind", "take_id", "captured_at",
    "audio", "effect_catalog", "tone", "omitted", "capture",
  ], [], "Tone snapshot");
  assertUuid(snapshot.take_id, "Tone snapshot take ID");
  if (snapshot.format !== TONE_FORMAT || snapshot.schema_version !== 1 ||
      snapshot.snapshot_kind !== "recording-start" ||
      snapshot.take_id !== expected.takeId ||
      typeof snapshot.captured_at !== "string" ||
      !Number.isFinite(Date.parse(snapshot.captured_at))) {
    throw new TypeError("Tone snapshot does not match the selected take.");
  }
  assertExactFields(snapshot.audio, [
    "sample_rate_hz", "dry_channels", "processed_channels", "encoding",
  ], [], "Tone snapshot audio metadata");
  if (snapshot.audio.sample_rate_hz !== expected.sampleRate ||
      snapshot.audio.dry_channels !== expected.dryChannels ||
      snapshot.audio.processed_channels !== expected.channels ||
      snapshot.audio.encoding !== "pcm_s16le") {
    throw new TypeError("Tone snapshot audio metadata does not match the WAV pair.");
  }
  assertExactFields(snapshot.effect_catalog, ["id", "version", "slot_count"], [], "Tone snapshot catalog");
  if (snapshot.effect_catalog.id !== TONE_CATALOG_ID) {
    throw new TypeError("Tone snapshot effect catalog is unsupported.");
  }
  assertInteger(snapshot.effect_catalog.version, "Effect catalog version", 1, 1000);
  assertInteger(snapshot.effect_catalog.slot_count, "Effect slot count", 1, 256);
  assertExactFields(snapshot.tone, ["enabled_effect_slots", "output_dsp", "scope"], [
    "clean_boost_db", "parameters", "rig_order", "drives",
  ], "Tone settings");
  if (snapshot.tone.scope !== "browser-supported-scene-fields" ||
      !Array.isArray(snapshot.tone.enabled_effect_slots) ||
      snapshot.tone.enabled_effect_slots.length !== snapshot.effect_catalog.slot_count ||
      snapshot.tone.enabled_effect_slots.some((enabled) => typeof enabled !== "boolean")) {
    throw new TypeError("Tone snapshot settings are malformed.");
  }
  validateToneRig(snapshot.tone);
  assertRecord(snapshot.tone.output_dsp, "Tone snapshot output DSP");
  if (Object.hasOwn(snapshot.tone, "clean_boost_db") &&
      (typeof snapshot.tone.clean_boost_db !== "number" ||
       !Number.isFinite(snapshot.tone.clean_boost_db))) {
    throw new TypeError("Tone snapshot boost setting is malformed.");
  }
  if (Object.hasOwn(snapshot.tone, "parameters")) {
    assertRecord(snapshot.tone.parameters, "Tone snapshot effect parameters");
  }
  if (!Array.isArray(snapshot.omitted) || snapshot.omitted.length > 128 ||
      snapshot.omitted.some((item) => typeof item !== "string" || item.length > 128)) {
    throw new TypeError("Tone snapshot omission metadata is malformed.");
  }
  assertExactFields(snapshot.capture, ["frames", "dropped_frames", "truncated"], [], "Tone snapshot capture");
  if (snapshot.capture.frames !== expected.frames ||
      snapshot.capture.dropped_frames !== expected.droppedFrames ||
      snapshot.capture.truncated !== (expected.droppedFrames > 0)) {
    throw new TypeError("Tone snapshot capture metadata does not match the WAV pair.");
  }
  return snapshot;
}

function timestampFromManifestFilename(filename, takeId) {
  assertLocalFilename(filename, "Manifest filename");
  const match = filename.match(
    /^multifx-session-(\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}\.\d{3}Z)-([0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})\.json$/i,
  );
  if (!match || match[2].toLowerCase() !== takeId.toLowerCase()) {
    throw new TypeError("Manifest filename does not match its take ID.");
  }
  assertTimestamp(match[1]);
  return match[1];
}

function validateManifest(manifest, manifestFilename) {
  assertExactFields(manifest, [
    "format", "schema_version", "take_id", "files", "audio", "capture",
  ], [], "Take manifest");
  assertUuid(manifest.take_id);
  const timestamp = timestampFromManifestFilename(manifestFilename, manifest.take_id);
  if (manifest.format !== FORMAT ||
      (manifest.schema_version !== VERSION_WITH_TONE &&
       manifest.schema_version !== VERSION_WITHOUT_TONE)) {
    throw new TypeError("Take manifest format or version is unsupported.");
  }
  assertExactFields(manifest.files, ["dry_wav", "processed_wav", "tone_snapshot"], [], "Manifest files");
  const expectedFiles = createSessionTakeFileNames(timestamp, manifest.take_id);
  if (manifest.files.dry_wav !== expectedFiles.dryWav ||
      manifest.files.processed_wav !== expectedFiles.processedWav ||
      (manifest.schema_version === VERSION_WITH_TONE &&
       manifest.files.tone_snapshot !== expectedFiles.toneSnapshot) ||
      (manifest.schema_version === VERSION_WITHOUT_TONE &&
       manifest.files.tone_snapshot !== null)) {
    throw new TypeError("Manifest file names are unsafe or do not match the take.");
  }
  assertExactFields(manifest.audio, [
    "sample_rate_hz", "frames", "dry_channels", "processed_channels", "encoding",
  ], [], "Manifest audio metadata");
  assertInteger(manifest.audio.sample_rate_hz, "Sample rate", 8000, 192000);
  assertInteger(
    manifest.audio.frames,
    "Frame count",
    1,
    Math.floor(manifest.audio.sample_rate_hz * MAX_RECORD_SECONDS),
  );
  assertInteger(manifest.audio.dry_channels, "Dry channel count", 1, 2);
  assertInteger(manifest.audio.processed_channels, "Processed channel count", 1, 2);
  if (manifest.audio.encoding !== "pcm_s16le") {
    throw new TypeError("Take manifest encoding is unsupported.");
  }
  assertExactFields(manifest.capture, ["dropped_frames", "truncated"], [], "Manifest capture metadata");
  assertInteger(manifest.capture.dropped_frames, "Dropped-frame count", 0, 0x7fffffff);
  if (typeof manifest.capture.truncated !== "boolean" ||
      manifest.capture.truncated !== (manifest.capture.dropped_frames > 0)) {
    throw new TypeError("Manifest truncation metadata is inconsistent.");
  }
  return {
    timestamp,
    takeId: manifest.take_id,
    hasToneSnapshot: manifest.schema_version === VERSION_WITH_TONE,
  };
}

export function createSessionTakeManifest({ takeId, files, recording, toneSnapshotText }) {
  assertUuid(takeId);
  assertRecording(recording);
  assertExactFields(files, ["dryWav", "processedWav", "toneSnapshot"], [], "Take filenames");
  for (const filename of [files.dryWav, files.processedWav]) {
    assertLocalFilename(filename, "Take filename");
  }
  const hasToneSnapshot = files.toneSnapshot !== null;
  if (hasToneSnapshot) assertLocalFilename(files.toneSnapshot, "Take filename");
  const manifestName = files.dryWav
    .replace(/^multifx-dry-/, "multifx-session-")
    .replace(/\.wav$/i, ".json");
  const timestamp = timestampFromManifestFilename(manifestName, takeId);
  const expectedFiles = createSessionTakeFileNames(timestamp, takeId);
  if (files.dryWav !== expectedFiles.dryWav ||
      files.processedWav !== expectedFiles.processedWav ||
      (hasToneSnapshot && files.toneSnapshot !== expectedFiles.toneSnapshot)) {
    throw new TypeError("Take filenames must be canonical and share the same take ID.");
  }
  const expected = {
    takeId,
    sampleRate: recording.sampleRate,
    frames: recording.frames,
    dryChannels: recording.dryChannels,
    channels: recording.channels,
    droppedFrames: recording.droppedFrames,
  };
  if (hasToneSnapshot) {
    validateToneSnapshotText(toneSnapshotText, expected);
  } else if (toneSnapshotText !== null) {
    throw new TypeError("A take without a tone filename cannot contain a tone snapshot.");
  }
  const manifest = {
    format: FORMAT,
    schema_version: hasToneSnapshot ? VERSION_WITH_TONE : VERSION_WITHOUT_TONE,
    take_id: takeId,
    files: {
      dry_wav: files.dryWav,
      processed_wav: files.processedWav,
      tone_snapshot: hasToneSnapshot ? files.toneSnapshot : null,
    },
    audio: {
      sample_rate_hz: recording.sampleRate,
      frames: recording.frames,
      dry_channels: recording.dryChannels,
      processed_channels: recording.channels,
      encoding: "pcm_s16le",
    },
    capture: {
      dropped_frames: recording.droppedFrames,
      truncated: recording.droppedFrames > 0,
    },
  };
  const manifestText = JSON.stringify(manifest, null, 2);
  if (new TextEncoder().encode(manifestText).byteLength > MAX_MANIFEST_BYTES) {
    throw new RangeError("Take manifest exceeds the size limit.");
  }
  return Object.freeze({ manifestText, manifestFilename: expectedFiles.manifest });
}

function parseJson(text, label) {
  try {
    return JSON.parse(text);
  } catch {
    throw new TypeError(`${label} is not valid JSON.`);
  }
}

function assertNamedBlob(file, label, maximumBytes) {
  if (!(file instanceof Blob) || typeof file.name !== "string") {
    throw new TypeError(`${label} must be a local file or Blob with a filename.`);
  }
  assertLocalFilename(file.name, label);
  if (file.size < 1 || file.size > maximumBytes) {
    throw new RangeError(`${label} is empty or exceeds the size limit.`);
  }
}

export async function restoreSessionTakeFiles(selectedFiles) {
  if (!Array.isArray(selectedFiles) || selectedFiles.length < 3 ||
      selectedFiles.length > 4) {
    throw new RangeError("Select exactly one manifest, two WAVs, and its required sidecars.");
  }
  const filenames = new Set();
  for (const file of selectedFiles) {
    if (!(file instanceof Blob) || typeof file.name !== "string") {
      throw new TypeError("Every selected take item must be a local file.");
    }
    assertLocalFilename(file.name, "Selected filename");
    if (filenames.has(file.name)) throw new TypeError("Selected filenames must be unique.");
    filenames.add(file.name);
  }
  const manifests = selectedFiles.filter((file) => file.name.startsWith("multifx-session-"));
  if (manifests.length !== 1) throw new TypeError("Select exactly one take manifest.");
  const manifestBlob = manifests[0];
  assertNamedBlob(manifestBlob, "Manifest file", MAX_MANIFEST_BYTES);
  const manifestText = await manifestBlob.text();
  if (new TextEncoder().encode(manifestText).byteLength > MAX_MANIFEST_BYTES) {
    throw new RangeError("Take manifest exceeds the size limit.");
  }
  const manifest = parseJson(manifestText, "Take manifest");
  const identity = validateManifest(manifest, manifestBlob.name);
  const expectedFiles = createSessionTakeFileNames(identity.timestamp, identity.takeId);
  const byName = new Map(selectedFiles.map((file) => [file.name, file]));
  const expectedFileCount = identity.hasToneSnapshot ? 4 : 3;
  if (byName.size !== expectedFileCount || !byName.has(expectedFiles.dryWav) ||
      !byName.has(expectedFiles.processedWav) ||
      (identity.hasToneSnapshot && !byName.has(expectedFiles.toneSnapshot)) ||
      !byName.has(expectedFiles.manifest)) {
    throw new TypeError("Selected files do not match the manifest's take and filenames.");
  }
  const dryBlob = byName.get(expectedFiles.dryWav);
  const processedBlob = byName.get(expectedFiles.processedWav);
  const toneBlob = identity.hasToneSnapshot
    ? byName.get(expectedFiles.toneSnapshot) : null;
  let toneSnapshotText = null;
  const expected = {
    takeId: identity.takeId,
    sampleRate: manifest.audio.sample_rate_hz,
    frames: manifest.audio.frames,
    dryChannels: manifest.audio.dry_channels,
    channels: manifest.audio.processed_channels,
    droppedFrames: manifest.capture.dropped_frames,
  };
  if (identity.hasToneSnapshot) {
    assertNamedBlob(toneBlob, "Tone snapshot file", MAX_TONE_SNAPSHOT_BYTES);
    toneSnapshotText = await toneBlob.text();
    validateToneSnapshotText(toneSnapshotText, expected);
  }
  const [dryAudio, processedAudio] = await Promise.all([
    inspectPcm16WavBlob(dryBlob),
    inspectPcm16WavBlob(processedBlob),
  ]);
  for (const [actual, channels, label] of [
    [dryAudio, expected.dryChannels, "dry"],
    [processedAudio, expected.channels, "processed"],
  ]) {
    if (actual.sampleRate !== expected.sampleRate || actual.frames !== expected.frames ||
        actual.channels !== channels || actual.encoding !== "pcm_s16le") {
      throw new TypeError(`${label} WAV metadata does not match the manifest and tone snapshot.`);
    }
  }
  return Object.freeze({
    takeId: identity.takeId,
    manifest,
    manifestBlob,
    manifestText,
    dryBlob,
    processedBlob,
    toneBlob,
    toneSnapshotText,
    frames: expected.frames,
    sampleRate: expected.sampleRate,
    dryChannels: expected.dryChannels,
    channels: expected.channels,
    droppedFrames: expected.droppedFrames,
    truncated: expected.droppedFrames > 0,
    dryWavBytes: dryBlob.size,
    processedWavBytes: processedBlob.size,
    totalWavBytes: dryBlob.size + processedBlob.size,
    wavBytes: processedBlob.size,
  });
}

export const SESSION_TAKE_MANIFEST_LIMITS = Object.freeze({
  manifestBytes: MAX_MANIFEST_BYTES,
  toneSnapshotBytes: MAX_TONE_SNAPSHOT_BYTES,
  maximumSeconds: MAX_RECORD_SECONDS,
});
