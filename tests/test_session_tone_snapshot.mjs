import test from "node:test";
import { activeRigSignalOrder } from "../web/preset_process_order.mjs";
import assert from "node:assert/strict";

import {
  completeSessionToneSnapshot,
  createSessionToneSnapshot,
  parseSessionToneSnapshotForApply,
  SESSION_TONE_EFFECT_CATALOG_ID,
  SESSION_TONE_EFFECT_CATALOG_VERSION,
} from "../web/session_tone_snapshot.mjs";

const takeId = "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e";

function scene() {
  return {
    name: "/private/home/user/session-name",
    enabled: [true, false, true],
    outputDsp: {
      modulation: {
        enabled: false,
        type: "chorus",
        voices: {
          chorus: { rate_hz: 0.5, depth_percent: 25, level_percent: 100 },
          tremolo: { rate_hz: 4, depth_percent: 50, level_percent: 100 },
          phaser: { rate_hz: 0.8, depth_percent: 20, level_percent: 100 },
          flanger: { rate_hz: 0.2, depth_percent: 40, level_percent: 100 },
        },
      },
      delay: { enabled: false, time_ms: 350, feedback_percent: 25, mix_percent: 25 },
      reverb: {
        enabled: false, mode: "room", time_seconds: 1.5,
        predelay_ms: 12, color_percent: 40, mix_percent: 15,
      },
      spread: {
        enabled: false, offset_ms: 15, wobble_percent: 25,
        crossover_hz: 130, mix_percent: 100, wobble_enabled: true,
        crossover_enabled: true, diffuse_enabled: true,
      },
    },
    cleanBoostDb: 3.5,
    parameters: {
      delay: {
        time_ms: 420, feedback: 0.3, mix: 0.2, tempo_sync: false,
        bpm: 120, division: 4, stereo_wet_width: 0.75,
      },
      "dattorro-reverb": {
        mode: "plate", time_seconds: 2.4, predelay_ms: 18,
        color_percent: 50, mix_percent: 24,
      },
      "tone-tilt": { gain_db: -1.25 },
    },
  };
}

function snapshotText(value = scene()) {
  return createSessionToneSnapshot({
    takeId,
    capturedAt: "2026-12-19T03:00:00.000Z",
    sampleRate: 48000,
    dryChannels: 2,
    processedChannels: 2,
    scene: value,
  });
}

test("preserves a reordered drive rig and recent voices without private fields", () => {
  const input = scene();
  input.rigOrder = activeRigSignalOrder([9, 6]);
  input.enabled = input.rigOrder.map(id => id === 9 || id === 6);
  input.drives = {
    overdrive: [0.15, -3, 0.35], midOverdrive: [0.18, 6, -4, 0.4],
    highGainDistortion: [0.75, 100, 9000, 5200, -9, 1], roundFuzz: [0.55, -6, 0.85], drive: [3],
  };
  input.parameters["mono-guitar-synth"] = { waveform: "fm-bell", arp_step_16_semitones: -12 };
  input.parameters["pick-burst"] = { power: 0.5, decay_ms: 150 };
  input.parameters["bass-attack-softener"] = { tone_hz: 800, softening: 0.2 };
  const expected = structuredClone(input);
  input.parameters["mono-guitar-synth"].model_path = "/private/model";
  const start = snapshotText(input);
  input.drives.drive[0] = 17;
  input.rigOrder.reverse();
  const text = completeSessionToneSnapshot(start, {
    frames: 100, sampleRate: 48000, dryChannels: 2, channels: 2, droppedFrames: 0,
  });
  const parse = value => parseSessionToneSnapshotForApply(value, {
    id: SESSION_TONE_EFFECT_CATALOG_ID, version: SESSION_TONE_EFFECT_CATALOG_VERSION,
    slotCount: input.enabled.length, sceneSchemaVersion: 25,
  });
  const restored = parse(text);
  assert.deepEqual(restored.parameters, expected.parameters);
  assert.deepEqual(restored.drives, expected.drives);
  assert.deepEqual(restored.rigOrder, expected.rigOrder);
  for (const change of [tone => tone.rig_order.reverse(), tone => tone.drives.drive.push(2),
    tone => { tone.drives.drive[0] = 999; }]) {
    const bad = JSON.parse(text);
    change(bad.tone);
    assert.throws(() => parse(JSON.stringify(bad)));
  }
});

test("pairs an immutable recording-start tone snapshot with exact take dimensions", () => {
  const captured = scene();
  const startText = snapshotText(captured);
  const start = JSON.parse(startText);
  captured.name = "later private scene title";
  captured.enabled[0] = false;
  captured.outputDsp.delay.time_ms = 777;
  captured.parameters["tone-tilt"].gain_db = 4;

  const completed = JSON.parse(completeSessionToneSnapshot(startText, {
    frames: 12345,
    sampleRate: 48000,
    dryChannels: 2,
    channels: 2,
    droppedFrames: 7,
  }));

  assert.equal(completed.format, "multifx.session-tone-snapshot");
  assert.equal(completed.schema_version, 1);
  assert.equal(completed.snapshot_kind, "recording-start");
  assert.equal(completed.take_id, takeId);
  assert.equal(completed.effect_catalog.id, "multifx.browser-effect-slots");
  assert.equal(completed.effect_catalog.slot_count, 3);
  assert.deepEqual(completed.tone.enabled_effect_slots, [true, false, true]);
  assert.equal(completed.tone.output_dsp.modulation.enabled, false);
  assert.equal(completed.tone.output_dsp.modulation.type, "chorus");
  assert.equal(completed.tone.output_dsp.modulation.voices.chorus.rate_hz, 0.5);
  assert.equal(completed.tone.output_dsp.delay.time_ms, 350);
  assert.equal(completed.tone.output_dsp.reverb.mode, "room");
  assert.equal(completed.tone.output_dsp.spread.offset_ms, 15);
  assert.equal(completed.tone.parameters["tone-tilt"].gain_db, -1.25);
  assert.equal(completed.tone.parameters.delay.stereo_wet_width, 0.75);
  assert.deepEqual(completed.capture, {
    frames: 12345,
    dropped_frames: 7,
    truncated: true,
  });
  assert.deepEqual(completed.audio, {
    sample_rate_hz: 48000,
    dry_channels: 2,
    processed_channels: 2,
    encoding: "pcm_s16le",
  });
  assert.equal(Object.hasOwn(completed, "name"), false);
  assert.equal(Object.hasOwn(completed.tone, "name"), false);
  assert.ok(!JSON.stringify(completed).includes("/private/home/user"));
  assert.ok(!JSON.stringify(completed).includes("later private scene title"));
  assert.ok(start.capture === undefined);
});

test("omits unlisted fields without leaking private paths or source names", () => {
  const withPrivateFields = scene();
  withPrivateFields.source_filename = "private-guitar.wav";
  withPrivateFields.parameters["tone-tilt"].model_path = "/home/user/model.nam";
  const serialized = snapshotText(withPrivateFields);
  assert.ok(!serialized.includes("private-guitar.wav"));
  assert.ok(!serialized.includes("/home/user/model.nam"));
  assert.ok(!serialized.includes("source_filename"));
  assert.ok(!serialized.includes("model_path"));
});

test("rejects malformed identifiers, masks, and take dimension mismatches", () => {
  assert.throws(() => createSessionToneSnapshot({
    takeId: "private/session-id", capturedAt: "2026-12-19T03:00:00.000Z",
    sampleRate: 48000, dryChannels: 2, processedChannels: 2, scene: scene(),
  }), /UUID/);

  const invalidMask = scene();
  invalidMask.enabled[1] = 1;
  assert.throws(() => snapshotText(invalidMask), /effect mask/);

  const startText = snapshotText();
  assert.throws(() => completeSessionToneSnapshot(startText, {
    frames: 100, sampleRate: 44100, dryChannels: 2, channels: 2, droppedFrames: 0,
  }), /does not match/);
  assert.throws(() => completeSessionToneSnapshot(startText, {
    frames: 0, sampleRate: 48000, dryChannels: 2, channels: 2, droppedFrames: 0,
  }), /frames/);
});

test("projects only a strictly validated snapshot for the exact current browser catalog", () => {
  const completedText = completeSessionToneSnapshot(snapshotText(), {
    frames: 12345,
    sampleRate: 48000,
    dryChannels: 2,
    channels: 2,
    droppedFrames: 0,
  });
  const scene = parseSessionToneSnapshotForApply(completedText, {
    id: SESSION_TONE_EFFECT_CATALOG_ID,
    version: SESSION_TONE_EFFECT_CATALOG_VERSION,
    slotCount: 3,
    sceneSchemaVersion: 19,
  });
  assert.equal(scene.name, "Recording start");
  assert.equal(scene.source_schema_version, 19);
  assert.deepEqual(scene.enabled, [true, false, true]);
  assert.equal(scene.cleanBoostDb, 3.5);
  assert.equal(scene.outputDsp.delay.time_ms, 350);
  assert.equal(scene.parameters["tone-tilt"].gain_db, -1.25);
  assert.equal(scene.parameters.delay.stereo_wet_width, 0.75);
  assert.throws(() => parseSessionToneSnapshotForApply(completedText, {
    id: SESSION_TONE_EFFECT_CATALOG_ID,
    version: SESSION_TONE_EFFECT_CATALOG_VERSION + 1,
    slotCount: 3,
    sceneSchemaVersion: 19,
  }), /catalog is unsupported/);
  assert.throws(() => parseSessionToneSnapshotForApply(completedText, {
    id: SESSION_TONE_EFFECT_CATALOG_ID,
    version: SESSION_TONE_EFFECT_CATALOG_VERSION,
    slotCount: 4,
    sceneSchemaVersion: 19,
  }), /catalog is unsupported/);
  assert.throws(() => parseSessionToneSnapshotForApply(completedText, {
    id: "other.browser-effect-slots",
    version: SESSION_TONE_EFFECT_CATALOG_VERSION,
    slotCount: 3,
    sceneSchemaVersion: 19,
  }), /catalog is unsupported/);
});

test("rejects unsupported snapshot fields instead of silently filtering them during apply", () => {
  const completed = JSON.parse(completeSessionToneSnapshot(snapshotText(), {
    frames: 12345,
    sampleRate: 48000,
    dryChannels: 2,
    channels: 2,
    droppedFrames: 0,
  }));
  const expectedCatalog = {
    id: SESSION_TONE_EFFECT_CATALOG_ID,
    version: SESSION_TONE_EFFECT_CATALOG_VERSION,
    slotCount: 3,
    sceneSchemaVersion: 19,
  };
  const unknownOutputSetting = structuredClone(completed);
  unknownOutputSetting.tone.output_dsp.delay.unknown_field = 1;
  assert.throws(() => parseSessionToneSnapshotForApply(
    JSON.stringify(unknownOutputSetting), expectedCatalog,
  ), /unsupported field/);
  const unknownSnapshotSetting = structuredClone(completed);
  unknownSnapshotSetting.tone.unknown_field = true;
  assert.throws(() => parseSessionToneSnapshotForApply(
    JSON.stringify(unknownSnapshotSetting), expectedCatalog,
  ), /unsupported field/);
  const inconsistentCapture = structuredClone(completed);
  inconsistentCapture.capture.truncated = true;
  assert.throws(() => parseSessionToneSnapshotForApply(
    JSON.stringify(inconsistentCapture), expectedCatalog,
  ), /inconsistent/);
});
