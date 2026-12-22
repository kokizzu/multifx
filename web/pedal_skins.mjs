export const PEDAL_SKIN_LIMITS = Object.freeze({
  maxCount: 16,
  maxFileBytes: 1_048_576,
  maxTotalBytes: 8_388_608,
  maxWidth: 512,
  maxHeight: 512,
  maxPixels: 262_144,
  maxDecodedBytes: 16_777_216,
  maxNameLength: 80,
  maxControls: 12,
  maxControlDiameterPercent: 50,
  maxLedDiameterPercent: 25,
});

export const DEFAULT_PEDAL_SKIN_GEOMETRY = Object.freeze({
  version: 1,
  faceplate: Object.freeze({ x: 0, y: 0, width: 100, height: 100 }),
  controls: Object.freeze([
    Object.freeze({ x: 24, y: 48, diameter: 14 }),
    Object.freeze({ x: 50, y: 48, diameter: 14 }),
    Object.freeze({ x: 76, y: 48, diameter: 14 }),
  ]),
  led: Object.freeze({ x: 82, y: 17, diameter: 7 }),
});

function assertObjectKeys(value, expected, label) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new TypeError(`${label} geometry must be an object.`);
  }
  const actual = Object.keys(value).sort();
  const wanted = [...expected].sort();
  if (actual.length !== wanted.length || actual.some((key, index) => key !== wanted[index])) {
    throw new Error(`${label} geometry has missing or unsupported fields.`);
  }
}

function finitePercent(value, label, { minimum = 0, maximum = 100 } = {}) {
  if (typeof value !== "number" || !Number.isFinite(value) ||
      value < minimum || value > maximum) {
    throw new Error(`${label} geometry must be a finite value from ${minimum} to ${maximum}%.`);
  }
  return value;
}

function normalizeCircle(value, label, maximumDiameter) {
  assertObjectKeys(value, ["x", "y", "diameter"], label);
  const x = finitePercent(value.x, `${label} horizontal position`);
  const y = finitePercent(value.y, `${label} vertical position`);
  const diameter = finitePercent(value.diameter, `${label} diameter`, {
    minimum: 1,
    maximum: maximumDiameter,
  });
  if (x - diameter / 2 < 0 || x + diameter / 2 > 100 ||
      y - diameter / 2 < 0 || y + diameter / 2 > 100) {
    throw new Error(`${label} geometry must fit inside the faceplate.`);
  }
  return { x, y, diameter };
}

export function normalizePedalSkinGeometry(value) {
  assertObjectKeys(value, ["version", "faceplate", "controls", "led"], "Pedal skin");
  if (value.version !== 1) throw new Error("Pedal skin geometry version must be 1.");
  assertObjectKeys(value.faceplate, ["x", "y", "width", "height"], "Faceplate");
  const faceplate = {
    x: finitePercent(value.faceplate.x, "Faceplate horizontal position"),
    y: finitePercent(value.faceplate.y, "Faceplate vertical position"),
    width: finitePercent(value.faceplate.width, "Faceplate width", { minimum: 1 }),
    height: finitePercent(value.faceplate.height, "Faceplate height", { minimum: 1 }),
  };
  if (faceplate.x + faceplate.width > 100 || faceplate.y + faceplate.height > 100) {
    throw new Error("Faceplate geometry must fit inside the preview area.");
  }
  if (!Array.isArray(value.controls) || value.controls.length > PEDAL_SKIN_LIMITS.maxControls) {
    throw new Error(`Pedal skin geometry supports up to ${PEDAL_SKIN_LIMITS.maxControls} controls.`);
  }
  const controls = value.controls.map((control, index) =>
    normalizeCircle(control, `Control ${index + 1}`, PEDAL_SKIN_LIMITS.maxControlDiameterPercent));
  const led = normalizeCircle(value.led, "LED", PEDAL_SKIN_LIMITS.maxLedDiameterPercent);
  return { version: 1, faceplate, controls, led };
}

const PNG_SIGNATURE = new Uint8Array([
  0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a,
]);

function asBytes(value) {
  if (value instanceof Uint8Array) return value;
  if (value instanceof ArrayBuffer) return new Uint8Array(value);
  if (ArrayBuffer.isView(value)) {
    return new Uint8Array(value.buffer, value.byteOffset, value.byteLength);
  }
  throw new TypeError("PNG bytes must be an ArrayBuffer or byte view.");
}

function readU32BE(bytes, offset) {
  return ((bytes[offset] * 0x1000000) + (bytes[offset + 1] << 16) +
    (bytes[offset + 2] << 8) + bytes[offset + 3]) >>> 0;
}

export function parsePedalSkinPngDimensions(value) {
  const bytes = asBytes(value);
  if (bytes.byteLength < 24) throw new Error("PNG file is truncated before its image dimensions.");
  for (let index = 0; index < PNG_SIGNATURE.length; index += 1) {
    if (bytes[index] !== PNG_SIGNATURE[index]) throw new Error("Pedal skins must be PNG images.");
  }
  if (readU32BE(bytes, 8) !== 13 ||
      bytes[12] !== 0x49 || bytes[13] !== 0x48 || bytes[14] !== 0x44 || bytes[15] !== 0x52) {
    throw new Error("PNG file does not have a valid IHDR header.");
  }
  const width = readU32BE(bytes, 16);
  const height = readU32BE(bytes, 20);
  if (width < 1 || height < 1 || width > PEDAL_SKIN_LIMITS.maxWidth ||
      height > PEDAL_SKIN_LIMITS.maxHeight || width * height > PEDAL_SKIN_LIMITS.maxPixels) {
    throw new Error("Pedal skin dimensions exceed the 512×512 / 262,144-pixel limit.");
  }
  return { width, height };
}

export function sanitizePedalSkinName(value) {
  const leaf = String(value ?? "")
    .split(/[\\/]/u)
    .at(-1)
    .replace(/[\u0000-\u001f\u007f]/gu, " ")
    .replace(/\s+/gu, " ")
    .trim()
    .slice(0, PEDAL_SKIN_LIMITS.maxNameLength);
  return leaf || "pedal-skin.png";
}

export function assertPedalSkinCapacity(records, effectId, candidateBytes) {
  if (!Number.isInteger(effectId) || effectId < 0) {
    throw new Error("Choose a valid processor before applying a skin.");
  }
  if (!Number.isInteger(candidateBytes) || candidateBytes < 1 ||
      candidateBytes > PEDAL_SKIN_LIMITS.maxFileBytes) {
    throw new Error("Each pedal skin must be between 1 byte and 1 MiB.");
  }
  if (!Array.isArray(records)) throw new TypeError("Pedal skin records must be an array.");

  const seen = new Set();
  let count = 1;
  let totalBytes = candidateBytes;
  for (const record of records) {
    if (!record || !Number.isInteger(record.effectId) || record.effectId < 0 ||
        seen.has(record.effectId)) {
      throw new Error("Stored pedal skin records are invalid or duplicated.");
    }
    seen.add(record.effectId);
    if (record.effectId === effectId) continue;
    count += 1;
    const recordBytes = Number.isInteger(record.byteLength)
      ? record.byteLength
      : Number(record.blob?.size);
    if (!Number.isInteger(recordBytes) || recordBytes < 1 ||
        recordBytes > PEDAL_SKIN_LIMITS.maxFileBytes) {
      throw new Error("A stored pedal skin has an invalid size.");
    }
    totalBytes += recordBytes;
  }
  if (count > PEDAL_SKIN_LIMITS.maxCount) {
    throw new Error(`The local library is limited to ${PEDAL_SKIN_LIMITS.maxCount} pedal skins.`);
  }
  if (totalBytes > PEDAL_SKIN_LIMITS.maxTotalBytes) {
    throw new Error("The local pedal skin library is limited to 8 MiB in total.");
  }
  return { count, totalBytes };
}

export async function validatePedalSkinFile(file, {
  createImageBitmapImpl = globalThis.createImageBitmap,
} = {}) {
  if (!file || typeof file.arrayBuffer !== "function") {
    throw new TypeError("Choose a local PNG file.");
  }
  if (!Number.isInteger(file.size) || file.size < 1 ||
      file.size > PEDAL_SKIN_LIMITS.maxFileBytes) {
    throw new Error("Each pedal skin must be between 1 byte and 1 MiB.");
  }
  if (typeof createImageBitmapImpl !== "function") {
    throw new Error("This browser cannot safely decode a local PNG skin.");
  }
  const buffer = await file.arrayBuffer();
  if (buffer.byteLength !== file.size || buffer.byteLength > PEDAL_SKIN_LIMITS.maxFileBytes) {
    throw new Error("The selected skin changed or exceeded the 1 MiB limit while reading.");
  }
  const bytes = new Uint8Array(buffer);
  const dimensions = parsePedalSkinPngDimensions(bytes);
  const blob = new Blob([bytes], { type: "image/png" });
  const bitmap = await createImageBitmapImpl(blob);
  try {
    if (bitmap.width !== dimensions.width || bitmap.height !== dimensions.height) {
      throw new Error("Decoded PNG dimensions do not match the file header.");
    }
  } finally {
    bitmap.close?.();
  }
  return {
    blob,
    byteLength: bytes.byteLength,
    height: dimensions.height,
    name: sanitizePedalSkinName(file.name),
    width: dimensions.width,
  };
}
