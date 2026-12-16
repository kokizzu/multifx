import { performance } from "node:perf_hooks";

import {
  createSessionRecorderBuffer,
  SESSION_RECORDER_HEADER as H,
  SESSION_RECORDER_STATE as S,
  writeSessionRecorderBlock,
} from "../web/session_recorder_ring.mjs";

const channels = 2;
const sampleRate = 48000;
const blockFrames = 128;
const warmupBlocks = 2000;
const measuredBlocks = 20000;
const ring = createSessionRecorderBuffer({
  channels,
  capacityFrames: 65536,
  maxFrames: 10_000_000,
});
Atomics.store(ring.control, H.STATE, S.RECORDING);
const outputChannels = [
  Float32Array.from({ length: blockFrames }, (_, frame) => Math.sin(frame * 0.1)),
  Float32Array.from({ length: blockFrames }, (_, frame) => Math.cos(frame * 0.1)),
];

function runBlocks(count) {
  for (let index = 0; index < count; index += 1) {
    // Model a consumer that has fully drained each previous block.
    Atomics.store(
      ring.control,
      H.READ_FRAME,
      Atomics.load(ring.control, H.WRITE_FRAME),
    );
    if (writeSessionRecorderBlock(
      ring.control, ring.samples, outputChannels, blockFrames,
    ) !== blockFrames) {
      throw new Error("The realtime ring copy unexpectedly dropped a benchmark frame.");
    }
  }
}

runBlocks(warmupBlocks);
const started = performance.now();
runBlocks(measuredBlocks);
const elapsedMs = performance.now() - started;
const callbackBudgetMs = blockFrames * 1000 / sampleRate;
const averageMsPerBlock = elapsedMs / measuredBlocks;
const budgetPercent = averageMsPerBlock / callbackBudgetMs * 100;
const measuredFrames = measuredBlocks * blockFrames;
const maxFiveMinuteWavBytes = 44 + sampleRate * 300 * channels * 2;

console.log(JSON.stringify({
  benchmark: "AudioWorklet final-output ring copy only",
  runtime: process.version,
  platform: process.platform,
  sampleRate,
  channels,
  blockFrames,
  measuredBlocks,
  measuredFrames,
  elapsedMs: Number(elapsedMs.toFixed(3)),
  averageUsPerBlock: Number((averageMsPerBlock * 1000).toFixed(3)),
  callbackBudgetMs: Number(callbackBudgetMs.toFixed(6)),
  callbackBudgetPercent: Number(budgetPercent.toFixed(6)),
  ringBytes: ring.bytes,
  maxFiveMinutePcm16WavBytes: maxFiveMinuteWavBytes,
  droppedFrames: Atomics.load(ring.control, H.DROPPED_FRAMES),
  note: "Node V8 microbenchmark of the shared JS helper, not a browser or hardware audio measurement.",
}, null, 2));
