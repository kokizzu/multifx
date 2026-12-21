import {
  addSessionProjectWaveformPcm16,
  createSessionProjectWaveformEnvelope,
  SESSION_PROJECT_WAVEFORM_LIMITS,
} from "../web/session_project_waveform.mjs";

const sampleRate = 48_000;
const seconds = 300;
const totalFrames = sampleRate * seconds;
const columns = SESSION_PROJECT_WAVEFORM_LIMITS.maximumColumns;
const chunkFrames = SESSION_PROJECT_WAVEFORM_LIMITS.chunkFrames;
const chunkBytes = new Uint8Array(chunkFrames * 2 * 2);
const chunkView = new DataView(chunkBytes.buffer);
for (let frame = 0; frame < chunkFrames; frame += 1) {
  const phase = (frame % 96) / 96;
  const sample = Math.round(Math.sin(phase * Math.PI * 2) * 24_000);
  chunkView.setInt16(frame * 4, sample, true);
  chunkView.setInt16(frame * 4 + 2, -sample, true);
}

function run() {
  const envelope = createSessionProjectWaveformEnvelope(columns);
  const cpuStart = process.cpuUsage();
  const wallStart = process.hrtime.bigint();
  for (let timelineStartFrame = 0;
       timelineStartFrame < totalFrames;
       timelineStartFrame += chunkFrames) {
    const frames = Math.min(chunkFrames, totalFrames - timelineStartFrame);
    const bytes = frames === chunkFrames
      ? chunkBytes : chunkBytes.subarray(0, frames * 4);
    addSessionProjectWaveformPcm16(envelope, bytes, {
      channels: 2,
      timelineStartFrame,
      viewStartFrame: 0,
      viewEndFrame: totalFrames,
    });
  }
  const wallMs = Number(process.hrtime.bigint() - wallStart) / 1_000_000;
  const cpu = process.cpuUsage(cpuStart);
  const cpuMs = (cpu.user + cpu.system) / 1_000;
  return {
    wallMs,
    cpuMs,
    processedFrames: totalFrames,
    checksum: envelope.minimum[0] + envelope.maximum.at(-1),
  };
}

const beforeRssBytes = process.memoryUsage().rss;
const runs = [run(), run(), run()];
const afterRssBytes = process.memoryUsage().rss;
const sortedWall = runs.map((runResult) => runResult.wallMs).sort((a, b) => a - b);
const sortedCpu = runs.map((runResult) => runResult.cpuMs).sort((a, b) => a - b);
console.log(JSON.stringify({
  workload: "5-minute 48 kHz stereo PCM16, 2048-column full-session envelope",
  runs,
  medianWallMs: sortedWall[1],
  medianCpuMs: sortedCpu[1],
  medianCpuPercentOfFiveMinuteDuration: sortedCpu[1] / (seconds * 1_000) * 100,
  beforeRssBytes,
  afterRssBytes,
  maximumReadChunkBytes: chunkBytes.byteLength,
  envelopeBytes: columns * (Float32Array.BYTES_PER_ELEMENT * 2 + Uint32Array.BYTES_PER_ELEMENT),
  audioCallbackDspPercent: 0,
  audioCallbackMemoryBytes: 0,
  endpointConversions: 0,
  qualification: "Synthetic PCM16 scan in Node; browser Blob I/O, canvas allocation, and device performance are not measured.",
}));
