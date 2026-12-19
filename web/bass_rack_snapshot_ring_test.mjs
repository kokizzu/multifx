import assert from "node:assert/strict";
import test from "node:test";
import { Worker } from "node:worker_threads";

import {
  BASS_RACK_SNAPSHOT_FRAME_STRIDE as STRIDE,
  BASS_RACK_SNAPSHOT_HEADER_BYTES,
  BASS_RACK_SNAPSHOT_HEADER as H,
  BassRackSnapshotConsumer,
  BassRackSnapshotProducer,
  bassRackSnapshotBufferByteLength,
  createBassRackSnapshotBuffer,
} from "./bass_rack_snapshot_ring.mjs";

function wasmHeap(frameCount, channels) {
  const blockSamples = frameCount * channels;
  return {
    heap: new Float32Array(blockSamples * 2),
    preOffset: 0,
    postOffset: blockSamples * Float32Array.BYTES_PER_ELEMENT,
  };
}

function fillBlock(heap, preOffset, postOffset, frameCount, channels, firstValue) {
  const pre = preOffset / Float32Array.BYTES_PER_ELEMENT;
  const post = postOffset / Float32Array.BYTES_PER_ELEMENT;
  for (let frame = 0; frame < frameCount; frame += 1) {
    const value = firstValue + frame;
    const base = frame * channels;
    heap[pre + base] = value;
    heap[post + base] = -value;
    if (channels === 2) {
      heap[pre + base + 1] = value + 0.125;
      heap[post + base + 1] = -value - 0.125;
    }
  }
}

function publishBlock(producer, heap, preOffset, postOffset, frameCount,
  channels, firstValue, grLow = 1, grMid = 2, grHigh = 3) {
  fillBlock(heap, preOffset, postOffset, frameCount, channels, firstValue);
  assert.equal(producer.capturePreBlock(heap, preOffset, frameCount, channels), true);
  return producer.commitPostBlock(
    heap, postOffset, frameCount, channels, grLow, grMid, grHigh,
  );
}

function readRecords(consumer, frames) {
  const output = new Float32Array(frames * STRIDE);
  const copied = consumer.readNewest(output, frames);
  return output.subarray(0, copied * STRIDE);
}

test("validates fixed capacity, buffer header, wasm spans, and destinations", () => {
  assert.equal(BASS_RACK_SNAPSHOT_HEADER_BYTES, 32);
  assert.equal(bassRackSnapshotBufferByteLength(8), 32 + 8 * STRIDE * 4);
  assert.throws(() => createBassRackSnapshotBuffer(3), RangeError);
  assert.throws(() => createBassRackSnapshotBuffer(1 << 19), RangeError);
  assert.throws(() => new BassRackSnapshotProducer(new SharedArrayBuffer(64)), RangeError);

  const buffer = createBassRackSnapshotBuffer(8);
  const producer = new BassRackSnapshotProducer(buffer, { maxBlockFrames: 8 });
  const consumer = new BassRackSnapshotConsumer(buffer);
  const { heap, preOffset, postOffset } = wasmHeap(2, 2);
  const oversized = new SharedArrayBuffer(buffer.byteLength + 4);
  new Uint8Array(oversized).set(new Uint8Array(buffer));
  assert.throws(() => new BassRackSnapshotProducer(oversized), RangeError);

  assert.equal(producer.capturePreBlock(heap, 2, 2, 2), false);
  assert.equal(producer.capturePreBlock(heap, preOffset, 2, 3), false);
  assert.equal(producer.capturePreBlock(heap, 1000, 2, 2), false);
  assert.equal(producer.invalidBlocks, 3);
  assert.equal(producer.commitPostBlock(heap, postOffset, 2, 2, 0, 0, 0), false);
  assert.throws(() => consumer.readNewest(new Float32Array(STRIDE + 1)), RangeError);
  assert.throws(() => consumer.readNewest(new Float32Array(STRIDE * 2), 3), RangeError);
  assert.equal(consumer.availableFrames, 0);
});

test("maps stereo records and duplicates mono channels", () => {
  const buffer = createBassRackSnapshotBuffer(8);
  const producer = new BassRackSnapshotProducer(buffer, { maxBlockFrames: 8 });
  const consumer = new BassRackSnapshotConsumer(buffer);

  const stereo = wasmHeap(2, 2);
  assert.equal(publishBlock(
    producer, stereo.heap, stereo.preOffset, stereo.postOffset, 2, 2, 10,
    0.5, 1.5, 2.5,
  ), true);
  assert.deepEqual([...readRecords(consumer, 2)], [
    10, 10.125, -10, -10.125, 0.5, 1.5, 2.5,
    11, 11.125, -11, -11.125, 0.5, 1.5, 2.5,
  ]);

  const mono = wasmHeap(2, 1);
  assert.equal(publishBlock(
    producer, mono.heap, mono.preOffset, mono.postOffset, 2, 1, 20,
    3, 4, 5,
  ), true);
  assert.deepEqual([...readRecords(consumer, 2)], [
    20, 20, -20, -20, 3, 4, 5,
    21, 21, -21, -21, 3, 4, 5,
  ]);
});

test("snapshot capture and commit never mutate the live in-place audio heap", () => {
  const buffer = createBassRackSnapshotBuffer(8);
  const producer = new BassRackSnapshotProducer(buffer, { maxBlockFrames: 8 });
  const consumer = new BassRackSnapshotConsumer(buffer);
  const heap = new Float32Array([0.25, -0.5, 0.75, -1]);
  const preEffect = heap.slice();

  assert.equal(producer.capturePreBlock(heap, 0, 2, 2), true);
  assert.deepEqual(heap, preEffect, "pre-effect snapshot is read-only");

  // Model the real in-place effect between the pre and post taps.
  for (let index = 0; index < heap.length; index += 1) heap[index] *= 0.5;
  const postEffect = heap.slice();
  assert.equal(producer.commitPostBlock(heap, 0, 2, 2, 0.5, 1, 1.5), true);
  assert.deepEqual(heap, postEffect, "post-effect commit is read-only");
  assert.deepEqual([...readRecords(consumer, 2)], [
    0.25, -0.5, 0.125, -0.25, 0.5, 1, 1.5,
    0.75, -1, 0.375, -0.5, 0.5, 1, 1.5,
  ]);
});

test("reuses caller-supplied pre-capture scratch and validates its capacity", () => {
  const buffer = createBassRackSnapshotBuffer(8);
  const scratch = new Float32Array(16);
  const producer = new BassRackSnapshotProducer(buffer, {
    maxBlockFrames: 8,
    preScratch: scratch,
  });
  assert.equal(producer.preScratch, scratch);
  assert.throws(() => new BassRackSnapshotProducer(buffer, {
    maxBlockFrames: 8,
    preScratch: new Float32Array(15),
  }), RangeError);
  producer.dispose();
});

test("wraps unsigned cursors without confusing empty and occupied slots", () => {
  const buffer = createBassRackSnapshotBuffer(4);
  const producer = new BassRackSnapshotProducer(buffer, { maxBlockFrames: 4 });
  const consumer = new BassRackSnapshotConsumer(buffer);
  const control = new Int32Array(buffer, 0, H.WORDS);
  const start = 0xffff_fffe;
  Atomics.store(control, H.WRITE_FRAME, start | 0);
  Atomics.store(control, H.READ_FRAME, start | 0);

  const block = wasmHeap(3, 1);
  assert.equal(publishBlock(
    producer, block.heap, block.preOffset, block.postOffset, 3, 1, 30,
  ), true);
  assert.equal(Atomics.load(control, H.WRITE_FRAME) >>> 0, 1);
  assert.equal(consumer.availableFrames, 3);
  assert.deepEqual([...readRecords(consumer, 3)], [
    30, 30, -30, -30, 1, 2, 3,
    31, 31, -31, -31, 1, 2, 3,
    32, 32, -32, -32, 1, 2, 3,
  ]);
  assert.equal(consumer.availableFrames, 0);
});

test("drops a whole block when the ring lacks room and publishes no partial records", () => {
  const buffer = createBassRackSnapshotBuffer(4);
  const producer = new BassRackSnapshotProducer(buffer, { maxBlockFrames: 4 });
  const consumer = new BassRackSnapshotConsumer(buffer);
  const first = wasmHeap(3, 1);
  const second = wasmHeap(2, 1);

  assert.equal(publishBlock(
    producer, first.heap, first.preOffset, first.postOffset, 3, 1, 1,
  ), true);
  assert.equal(publishBlock(
    producer, second.heap, second.preOffset, second.postOffset, 2, 1, 100,
  ), false);
  assert.equal(producer.droppedBlocks, 1);
  assert.equal(consumer.availableFrames, 3);
  assert.deepEqual([...readRecords(consumer, 4)], [
    1, 1, -1, -1, 1, 2, 3,
    2, 2, -2, -2, 1, 2, 3,
    3, 3, -3, -3, 1, 2, 3,
  ]);
});

test("keeps only the newest requested window and advances past stale frames", () => {
  const buffer = createBassRackSnapshotBuffer(8);
  const producer = new BassRackSnapshotProducer(buffer, { maxBlockFrames: 8 });
  const consumer = new BassRackSnapshotConsumer(buffer);
  const block = wasmHeap(6, 1);

  assert.equal(publishBlock(
    producer, block.heap, block.preOffset, block.postOffset, 6, 1, 10,
  ), true);
  assert.deepEqual([...readRecords(consumer, 3)], [
    13, 13, -13, -13, 1, 2, 3,
    14, 14, -14, -14, 1, 2, 3,
    15, 15, -15, -15, 1, 2, 3,
  ]);
  assert.equal(consumer.lastDiscardedFrames, 3);
  assert.equal(consumer.availableFrames, 0);
});

test("rejects mismatched pre/post transactions and non-finite GR", () => {
  const buffer = createBassRackSnapshotBuffer(8);
  const producer = new BassRackSnapshotProducer(buffer, { maxBlockFrames: 8 });
  const consumer = new BassRackSnapshotConsumer(buffer);
  const block = wasmHeap(2, 2);
  fillBlock(block.heap, block.preOffset, block.postOffset, 2, 2, 5);

  assert.equal(producer.capturePreBlock(block.heap, block.preOffset, 2, 2), true);
  assert.equal(producer.commitPostBlock(
    block.heap, block.postOffset, 1, 2, 0, 0, 0,
  ), false);
  assert.equal(producer.capturePreBlock(block.heap, block.preOffset, 2, 2), true);
  assert.equal(producer.commitPostBlock(
    block.heap, block.postOffset, 2, 2, 0, Number.NaN, 0,
  ), false);
  assert.equal(producer.invalidBlocks, 2);
  assert.equal(consumer.availableFrames, 0);
});

test("dispose releases endpoint references and makes later calls inert", () => {
  const buffer = createBassRackSnapshotBuffer(8);
  const producer = new BassRackSnapshotProducer(buffer, { maxBlockFrames: 8 });
  const consumer = new BassRackSnapshotConsumer(buffer);
  const block = wasmHeap(1, 1);

  producer.dispose();
  consumer.dispose();
  assert.equal(producer.capturePreBlock(block.heap, block.preOffset, 1, 1), false);
  assert.equal(producer.commitPostBlock(block.heap, block.postOffset, 1, 1, 0, 0, 0), false);
  assert.equal(consumer.readNewest(new Float32Array(STRIDE)), 0);
  assert.equal(producer.droppedBlocks, 0);
  assert.equal(producer.invalidBlocks, 0);
  assert.equal(consumer.availableFrames, 0);
});

test("concurrent producer/consumer stress keeps records coherent and ordered", {
  timeout: 15000,
}, async () => {
  const buffer = createBassRackSnapshotBuffer(256);
  const consumer = new BassRackSnapshotConsumer(buffer);
  const output = new Float32Array(64 * STRIDE);
  const moduleUrl = new URL("./bass_rack_snapshot_ring.mjs", import.meta.url).href;
  const source = `
    const { parentPort, workerData } = require("node:worker_threads");
    (async () => {
      const { BassRackSnapshotProducer } = await import(workerData.moduleUrl);
      const producer = new BassRackSnapshotProducer(workerData.buffer, { maxBlockFrames: 8 });
      const heap = new Float32Array(32);
      const preOffset = 0;
      const postOffset = 16 * Float32Array.BYTES_PER_ELEMENT;
      const blocks = 20000;
      for (let block = 0; block < blocks; block += 1) {
        const first = block * 8;
        for (let frame = 0; frame < 8; frame += 1) {
          const value = first + frame;
          const source = frame * 2;
          heap[source] = value;
          heap[source + 1] = value + 0.125;
          heap[16 + source] = -value;
          heap[16 + source + 1] = -value - 0.125;
        }
        if (producer.capturePreBlock(heap, preOffset, 8, 2)) {
          producer.commitPostBlock(
            heap, postOffset, 8, 2, block, block + 0.25, block + 0.5,
          );
        }
        if ((block & 7) === 7) {
          await new Promise((resolve) => setImmediate(resolve));
        }
      }
      parentPort.postMessage({ done: true, droppedBlocks: producer.droppedBlocks });
    })().catch((error) => parentPort.postMessage({ error: String(error) }));
  `;
  const worker = new Worker(source, {
    eval: true,
    workerData: { buffer, moduleUrl },
  });

  let workerResult = null;
  let workerError = null;
  worker.on("message", (message) => {
    if (message?.error) workerError = message.error;
    else if (message?.done) workerResult = message;
  });
  worker.on("error", (error) => { workerError = error; });

  let previousSequence = -1;
  let observed = 0;
  const inspectRecords = (copiedFrames) => {
    for (let frame = 0; frame < copiedFrames; frame += 1) {
      const offset = frame * STRIDE;
      const sequence = output[offset];
      const block = Math.floor(sequence / 8);
      assert.ok(sequence > previousSequence, "snapshot records must stay ordered");
      assert.equal(output[offset + 1], sequence + 0.125, "pre R must match pre L");
      assert.equal(output[offset + 2], -sequence, "post L must match the source record");
      assert.equal(output[offset + 3], -sequence - 0.125, "post R must match post L");
      assert.equal(output[offset + 4], block, "GR low must match the record's block");
      assert.equal(output[offset + 5], block + 0.25, "GR mid must be coherent");
      assert.equal(output[offset + 6], block + 0.5, "GR high must be coherent");
      previousSequence = sequence;
      observed += 1;
    }
  };
  while (workerResult === null && workerError === null) {
    const copiedFrames = consumer.readNewest(output, 64);
    inspectRecords(copiedFrames);
    await new Promise((resolve) => setImmediate(resolve));
  }

  inspectRecords(consumer.readNewest(output, 64));

  await worker.terminate();
  if (workerError !== null) throw new Error(`producer worker failed: ${workerError}`);
  assert.ok(workerResult !== null, "producer worker must finish");
  assert.ok(observed > 0, "consumer must observe concurrent records");
  assert.equal(consumer.availableFrames, 0);
});
