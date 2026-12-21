import test from "node:test";
import assert from "node:assert/strict";

import {
  addSessionProjectWaveformPcm16,
  createSessionProjectViewport,
  createSessionProjectWaveformEnvelope,
  panSessionProjectViewport,
  sessionProjectFrameAtClientX,
  sessionProjectRangeFromClientX,
  zoomSessionProjectViewport,
} from "../web/session_project_waveform.mjs";

test("waveform zoom keeps its selected anchor and stays within the project", () => {
  const full = createSessionProjectViewport(400);
  const zoomed = zoomSessionProjectViewport(full, 400, {
    factor: 2,
    anchorFrame: 200,
  });
  assert.deepEqual(zoomed, { startFrame: 100, endFrame: 300 });
  assert.deepEqual(zoomSessionProjectViewport(zoomed, 400, {
    factor: 0.5,
    anchorFrame: 200,
  }), full);
  assert.deepEqual(zoomSessionProjectViewport(full, 400, {
    factor: 2,
    anchorFrame: 0,
  }), { startFrame: 0, endFrame: 200 });
  assert.throws(() => zoomSessionProjectViewport(full, 400, { factor: 0 }), /factor/);
});

test("waveform pan preserves span and clamps at both project boundaries", () => {
  const viewport = { startFrame: 100, endFrame: 300 };
  assert.deepEqual(panSessionProjectViewport(viewport, 400, 50), {
    startFrame: 150,
    endFrame: 350,
  });
  assert.deepEqual(panSessionProjectViewport(viewport, 400, -1000), {
    startFrame: 0,
    endFrame: 200,
  });
  assert.deepEqual(panSessionProjectViewport(viewport, 400, 1000), {
    startFrame: 200,
    endFrame: 400,
  });
});

test("waveform pointer mapping creates ordered half-open sample-frame ranges", () => {
  const rect = { left: 100, width: 200 };
  const viewport = { startFrame: 100, endFrame: 300 };
  assert.equal(sessionProjectFrameAtClientX(50, rect, viewport, 400), 100);
  assert.equal(sessionProjectFrameAtClientX(200, rect, viewport, 400), 200);
  assert.equal(sessionProjectFrameAtClientX(350, rect, viewport, 400), 300);
  assert.deepEqual(sessionProjectRangeFromClientX(250, 150, rect, viewport, 400), {
    startFrame: 150,
    endFrame: 250,
  });
  assert.deepEqual(sessionProjectRangeFromClientX(150, 150, rect, viewport, 400), {
    startFrame: 150,
    endFrame: 151,
  });
  assert.throws(() => sessionProjectFrameAtClientX(1, { left: 0, width: 0 },
    viewport, 400), /bounds/);
});

test("PCM16 waveform envelopes stream bounded stereo chunks into pixel peaks", () => {
  const envelope = createSessionProjectWaveformEnvelope(2);
  const samples = [-32768, 0, 16384, 32767, -16384, -8192, 0, 0];
  const bytes = new Uint8Array(samples.length * 2);
  const view = new DataView(bytes.buffer);
  samples.forEach((sample, index) => view.setInt16(index * 2, sample, true));
  addSessionProjectWaveformPcm16(envelope, bytes, {
    channels: 2,
    timelineStartFrame: 0,
    viewStartFrame: 0,
    viewEndFrame: 4,
  });
  assert.deepEqual([...envelope.sampleFrames], [2, 2]);
  assert.equal(envelope.minimum[0], -1);
  assert.ok(Math.abs(envelope.maximum[0] - (32767 / 32768)) < 1e-6);
  assert.equal(envelope.minimum[1], -0.5);
  assert.equal(envelope.maximum[1], 0);
});

test("waveform envelope ignores samples outside the visible viewport", () => {
  const envelope = createSessionProjectWaveformEnvelope(2);
  const bytes = new Uint8Array(4);
  new DataView(bytes.buffer).setInt16(0, 16384, true);
  new DataView(bytes.buffer).setInt16(2, -16384, true);
  addSessionProjectWaveformPcm16(envelope, bytes, {
    channels: 1,
    timelineStartFrame: 8,
    viewStartFrame: 0,
    viewEndFrame: 4,
  });
  assert.deepEqual([...envelope.sampleFrames], [0, 0]);
});
