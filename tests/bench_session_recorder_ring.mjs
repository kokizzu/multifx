import { performance } from "node:perf_hooks";

import {
  createSessionRecorderBuffer,
  SESSION_RECORDER_HEADER as H,
  SESSION_RECORDER_STATE as S,
  writeSessionRecorderBlock,
} from "../web/session_recorder_ring.mjs";

const sampleRate = 48000;
const channels = 2;
const blockFrames = 128;
const warmupBlocks = 2000;
const measuredBlocks = 20000;
const outputChannels = [
  Float32Array.from({ length: blockFrames }, (_, frame) => Math.sin(frame * 0.1)),
  Float32Array.from({ length: blockFrames }, (_, frame) => Math.cos(frame * 0.1)),
];
const inputChannels = [
  Float32Array.from({ length: blockFrames }, (_, frame) => Math.sin(frame * 0.071)),
  Float32Array.from({ length: blockFrames }, (_, frame) => Math.cos(frame * 0.083)),
];

function benchmark({ dryChannels }) {
  const ring = createSessionRecorderBuffer({
    channels,
    dryChannels,
    capacityFrames: 65536,
    maxFrames: 10_000_000,
  });
  Atomics.store(ring.control, H.STATE, S.RECORDING);
  const inputs = dryChannels ? inputChannels : null;

  function runBlocks(count) {
    for (let index = 0; index < count; index += 1) {
      Atomics.store(
        ring.control,
        H.READ_FRAME,
        Atomics.load(ring.control, H.WRITE_FRAME),
      );
      if (writeSessionRecorderBlock(
        ring.control, ring.samples, outputChannels, blockFrames, inputs,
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
  return {
    dryChannels,
    processedChannels: channels,
    totalChannels: ring.totalChannels,
    sampleRate,
    blockFrames,
    measuredBlocks,
    measuredFrames: measuredBlocks * blockFrames,
    elapsedMs: Number(elapsedMs.toFixed(3)),
    averageUsPerBlock: Number((averageMsPerBlock * 1000).toFixed(3)),
    callbackBudgetMs: Number(callbackBudgetMs.toFixed(6)),
    callbackBudgetPercent: Number((averageMsPerBlock / callbackBudgetMs * 100).toFixed(6)),
    ringBytes: ring.bytes,
    droppedFrames: Atomics.load(ring.control, H.DROPPED_FRAMES),
  };
}

const processedOnly = benchmark({ dryChannels: 0 });
const paired = benchmark({ dryChannels: channels });
console.log(JSON.stringify({
  benchmark: "Matched processed-only and paired dry/processed AudioWorklet ring copies",
  runtime: process.version,
  platform: process.platform,
  processedOnly,
  paired,
  incrementalCallbackBudgetPercent: Number((
    paired.callbackBudgetPercent - processedOnly.callbackBudgetPercent
  ).toFixed(6)),
  maxFiveMinutePcm16WavBytes: 2 * (44 + sampleRate * 300 * channels * 2),
  note: "Node V8 microbenchmark of the shared JavaScript ring helper, not a browser or hardware callback measurement.",
}, null, 2));
