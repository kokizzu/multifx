import test from "node:test";
import assert from "node:assert/strict";

import {
  assertPedalSkinCapacity,
  DEFAULT_PEDAL_SKIN_GEOMETRY,
  normalizePedalSkinGeometry,
  parsePedalSkinPngDimensions,
  PEDAL_SKIN_LIMITS,
  sanitizePedalSkinName,
  validatePedalSkinFile,
} from "./pedal_skins.mjs";

function pngHeader(width, height) {
  const bytes = new Uint8Array(24);
  bytes.set([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a], 0);
  bytes.set([0x00, 0x00, 0x00, 0x0d, 0x49, 0x48, 0x44, 0x52], 8);
  const writeU32 = (value, offset) => {
    bytes[offset] = value >>> 24;
    bytes[offset + 1] = value >>> 16;
    bytes[offset + 2] = value >>> 8;
    bytes[offset + 3] = value;
  };
  writeU32(width, 16);
  writeU32(height, 20);
  return bytes;
}

test("validates normalized faceplate, control, and LED geometry with a safe default", () => {
  assert.deepEqual(normalizePedalSkinGeometry(DEFAULT_PEDAL_SKIN_GEOMETRY), {
    version: 1,
    faceplate: { x: 0, y: 0, width: 100, height: 100 },
    controls: [
      { x: 24, y: 48, diameter: 14 },
      { x: 50, y: 48, diameter: 14 },
      { x: 76, y: 48, diameter: 14 },
    ],
    led: { x: 82, y: 17, diameter: 7 },
  });

  const custom = normalizePedalSkinGeometry({
    version: 1,
    faceplate: { x: 5, y: 10, width: 90, height: 80 },
    controls: [{ x: 25, y: 25, diameter: 12 }, { x: 50, y: 50, diameter: 10 }],
    led: { x: 80, y: 20, diameter: 6 },
  });
  assert.deepEqual(custom, {
    version: 1,
    faceplate: { x: 5, y: 10, width: 90, height: 80 },
    controls: [{ x: 25, y: 25, diameter: 12 }, { x: 50, y: 50, diameter: 10 }],
    led: { x: 80, y: 20, diameter: 6 },
  });
  assert.notEqual(custom, DEFAULT_PEDAL_SKIN_GEOMETRY);

  const invalid = [
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, version: 2 },
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, unexpected: true },
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, faceplate: { x: NaN, y: 0, width: 100, height: 100 } },
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, faceplate: { x: Infinity, y: 0, width: 10, height: 10 } },
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, faceplate: { x: 1, y: 0, width: 100, height: 100 } },
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, faceplate: { x: 0, y: 0, width: 0, height: 100 } },
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, controls: Array(13).fill({ x: 50, y: 50, diameter: 10 }) },
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, controls: [{ x: 2, y: 50, diameter: 10 }] },
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, controls: [{ x: 50, y: 50, diameter: 51 }] },
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, led: { x: 99, y: 50, diameter: 4 } },
    { ...DEFAULT_PEDAL_SKIN_GEOMETRY, led: { x: 50, y: 50, diameter: 0 } },
  ];
  for (const geometry of invalid) {
    assert.throws(() => normalizePedalSkinGeometry(geometry), /geometry|faceplate|control|LED/u);
  }
});

test("parses bounded PNG dimensions from the header before decoding", () => {
  assert.deepEqual(parsePedalSkinPngDimensions(pngHeader(512, 512)), {
    width: 512,
    height: 512,
  });
  assert.throws(() => parsePedalSkinPngDimensions(new Uint8Array(23)), /truncated/u);
  const nonPng = pngHeader(2, 3);
  nonPng[0] = 0;
  assert.throws(() => parsePedalSkinPngDimensions(nonPng), /PNG images/u);
  const badHeader = pngHeader(2, 3);
  badHeader[15] = 0;
  assert.throws(() => parsePedalSkinPngDimensions(badHeader), /IHDR/u);
  assert.throws(() => parsePedalSkinPngDimensions(pngHeader(513, 1)), /dimensions exceed/u);
  assert.throws(() => parsePedalSkinPngDimensions(pngHeader(0, 1)), /dimensions exceed/u);
});

test("sanitizes a user file name without retaining local path or control characters", () => {
  assert.equal(sanitizePedalSkinName("C:\\private\\My pedal.png"), "My pedal.png");
  assert.equal(sanitizePedalSkinName("../../bad\nname.png"), "bad name.png");
  assert.equal(sanitizePedalSkinName(""), "pedal-skin.png");
  assert.equal(sanitizePedalSkinName("x".repeat(200)).length,
    PEDAL_SKIN_LIMITS.maxNameLength);
});

test("replaces an effect skin within the count and aggregate byte caps", () => {
  assert.equal(PEDAL_SKIN_LIMITS.maxDecodedBytes,
    PEDAL_SKIN_LIMITS.maxCount * PEDAL_SKIN_LIMITS.maxPixels * 4);
  const records = Array.from({ length: 16 }, (_, effectId) => ({
    effectId,
    byteLength: effectId === 15 ? 489_328 : 489_336,
  }));
  assert.deepEqual(assertPedalSkinCapacity(records, 0, 1_048_576), {
    count: 16,
    totalBytes: 8_388_608,
  });
  assert.throws(() => assertPedalSkinCapacity(records, 16, 1), /limited to 16/u);
  assert.throws(() => assertPedalSkinCapacity(records, 0, 1_048_577), /1 MiB/u);
  assert.throws(() => assertPedalSkinCapacity(records, 0, 1_048_576 + 1), /1 MiB/u);
  const overAggregate = records.slice(0, 15).map((record) => ({
    ...record,
    byteLength: 600_000,
  }));
  assert.throws(() => assertPedalSkinCapacity(overAggregate, 0, 1_048_576), /8 MiB/u);
});

test("validates and decodes a local PNG only after size and dimension checks", async () => {
  let decodeCalls = 0;
  let closeCalls = 0;
  const file = {
    name: "../user-face.png",
    size: 24,
    arrayBuffer: async () => pngHeader(20, 30).buffer,
  };
  const result = await validatePedalSkinFile(file, {
    createImageBitmapImpl: async (blob) => {
      decodeCalls += 1;
      assert.equal(blob.type, "image/png");
      return { width: 20, height: 30, close: () => { closeCalls += 1; } };
    },
  });
  assert.deepEqual({ width: result.width, height: result.height, name: result.name }, {
    width: 20,
    height: 30,
    name: "user-face.png",
  });
  assert.equal(result.byteLength, 24);
  assert.equal(decodeCalls, 1);
  assert.equal(closeCalls, 1);

  let oversizedDecodeCalls = 0;
  await assert.rejects(validatePedalSkinFile({
    name: "too-large.png",
    size: PEDAL_SKIN_LIMITS.maxFileBytes + 1,
    arrayBuffer: async () => pngHeader(1, 1).buffer,
  }, { createImageBitmapImpl: async () => { oversizedDecodeCalls += 1; } }), /1 MiB/u);
  assert.equal(oversizedDecodeCalls, 0);

  let dimensionDecodeCalls = 0;
  await assert.rejects(validatePedalSkinFile({
    name: "too-tall.png",
    size: 24,
    arrayBuffer: async () => pngHeader(1, 513).buffer,
  }, { createImageBitmapImpl: async () => { dimensionDecodeCalls += 1; } }), /dimensions exceed/u);
  assert.equal(dimensionDecodeCalls, 0);
});

test("rejects malformed decoder output and closes a decoded bitmap", async () => {
  let closeCalls = 0;
  await assert.rejects(validatePedalSkinFile({
    name: "mismatch.png",
    size: 24,
    arrayBuffer: async () => pngHeader(4, 4).buffer,
  }, {
    createImageBitmapImpl: async () => ({
      width: 3,
      height: 4,
      close: () => { closeCalls += 1; },
    }),
  }), /do not match/u);
  assert.equal(closeCalls, 1);
});
