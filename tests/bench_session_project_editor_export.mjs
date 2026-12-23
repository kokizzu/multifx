import { performance } from "node:perf_hooks";
import os from "node:os";

import { createSessionProjectDocumentV2 } from "../web/session_project_document.mjs";
import { makeWavHeader } from "../web/session_recorder_wav.mjs";
import { createSessionTakeFileNames } from "../web/session_recorder_manifest.mjs";
import { renderSessionProjectWav } from "../web/session_project_editor.mjs";

const sampleRate = 48_000;
const durationSeconds = 300;
const frames = sampleRate * durationSeconds;
const takeId = "b7000000-0000-4000-8000-000000000001";
const backingId = "b7000000-0000-4000-8000-000000000002";
const manifestFilename = createSessionTakeFileNames(
  "2026-12-21T12-34-56.789Z", takeId,
).manifest;

function makePcm16Wav(channels, phase) {
  const data = new Uint8Array(frames * channels * 2);
  const samples = new DataView(data.buffer);
  for (let frame = 0; frame < frames; frame += 1) {
    const time = frame / sampleRate;
    const left = 0.38 * Math.sin(2 * Math.PI * (110 + phase) * time);
    const right = 0.31 * Math.sin(2 * Math.PI * (220 + phase) * time);
    const offset = frame * channels * 2;
    samples.setInt16(offset, left < 0 ? Math.round(left * 32768) : Math.round(left * 32767), true);
    if (channels === 2) {
      samples.setInt16(offset + 2,
        right < 0 ? Math.round(right * 32768) : Math.round(right * 32767), true);
    }
  }
  return new Blob([
    makeWavHeader(channels, sampleRate, frames),
    data,
  ], { type: "audio/wav" });
}

async function main() {
  const processedBlob = makePcm16Wav(2, 0);
  const backingBlob = makePcm16Wav(1, 37);
  const knownTakes = new Map([[takeId, {
    takeId,
    manifestFilename,
    sampleRate,
    frames,
  }]]);
  const knownBackings = new Map([[backingId, {
    sourceId: backingId,
    fileName: "session-export-benchmark-backing.wav",
    byteLength: backingBlob.size,
    sampleRate,
    channels: 1,
    frames,
  }]]);
  const document = createSessionProjectDocumentV2({
    sessionId: "b7000000-0000-4000-8000-000000000003",
    sampleRate,
    takeIds: [takeId],
    segments: [
      { takeId, trackId: "guitar-1", timelineStartFrame: 0,
        sourceStartFrame: 0, frames },
      { takeId, trackId: "guitar-2", timelineStartFrame: 0,
        sourceStartFrame: 0, frames },
    ],
    backingTrack: {
      sourceIds: [backingId],
      gain: 0.8,
      muted: false,
      segments: [{ sourceId: backingId, timelineStartFrame: 0,
        sourceStartFrame: 0, frames }],
    },
  }, knownTakes, knownBackings);
  const loaded = {
    document,
    takeFiles: new Map([[takeId, { manifestFilename, processedBlob }]]),
    backingFiles: new Map([[backingId, {
      fileName: "session-export-benchmark-backing.wav",
      blob: backingBlob,
    }]]),
  };

  global.gc?.();
  const beforeMemory = process.memoryUsage();
  const cpuStart = process.cpuUsage();
  const wallStart = performance.now();
  const result = await renderSessionProjectWav(loaded, { startFrame: 0, endFrame: frames });
  const wallMs = performance.now() - wallStart;
  const cpu = process.cpuUsage(cpuStart);
  const cpuMs = (cpu.user + cpu.system) / 1000;
  const afterMemory = process.memoryUsage();

  if (result.wavBytes !== 44 + frames * 2 * 2 || result.frames !== frames ||
      result.trackIds.length !== 3) {
    throw new Error("The 60-second session export did not produce the expected mix.");
  }
  console.log(JSON.stringify({
    runtime: `${process.version} ${process.platform} ${os.arch()}`,
    workload: `${durationSeconds} seconds of 48 kHz stereo guitar lanes plus mono backing`,
    inputPcm16Bytes: processedBlob.size + backingBlob.size,
    outputPcm16Bytes: result.wavBytes,
    frames: result.frames,
    tracks: result.trackIds,
    storedBackingGain: document.backing_track.gain,
    wallMs: Number(wallMs.toFixed(3)),
    cpuMs: Number(cpuMs.toFixed(3)),
    cpuToWallPercent: Number((100 * cpuMs / wallMs).toFixed(2)),
    processRssBeforeRenderBytes: beforeMemory.rss,
    processRssAfterRenderBytes: afterMemory.rss,
    processExternalBeforeBytes: beforeMemory.external,
    processExternalAfterBytes: afterMemory.external,
    processArrayBuffersBeforeBytes: beforeMemory.arrayBuffers,
    processArrayBuffersAfterBytes: afterMemory.arrayBuffers,
    maximumPerBlockAudioWorkspaceBytes: result.maximumPerBlockAudioWorkspaceBytes,
    callbackDspPercent: result.callbackDspPercent,
    callbackAudioBufferBytes: result.callbackAudioBufferBytes,
    callbackEndpointConversions: result.callbackEndpointConversions,
    note: "One Linux Node run on synthetic PCM16. Make invokes /usr/bin/time -v for process-wide peak RSS, including fixture setup; it is not a browser Blob-heap measurement. CPU time sums process threads and may exceed wall time.",
  }, null, 2));
}

await main();
