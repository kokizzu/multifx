// Scene v25 through v33. Parameter order matches the WASM setters. Validate on
// both sides of the message port before changing controls or audio state.
const mix = [0, 1, 0.01];
const level = [-24, 12, 0.5];
const drive = [0, 0.5, 0.01];
const legacyRanges = {
  overdrive: [drive, level, mix],
  midOverdrive: [drive, [0, 12, 0.5], level, mix],
  highGainDistortion: [mix, [20, 1000, 1], [1000, 18000, 50], [500, 18000, 50], level, mix],
  roundFuzz: [mix, level, mix],
  drive: [[1, 20, 0.1]],
};
const mercatorRanges = [
  [0, 1, 0.01], [0, 1, 0.01],
  [-12, 12, 0.1], [-12, 12, 0.1], [-12, 12, 0.1],
  [0, 1, 1], [0, 1, 1], [-24, 12, 0.1],
];
const manualThruZeroFlangerRanges = [
  [0.34, 19.99, 0.01], [0.35, 20, 0.01], [0, 10, 0.01], [0, 1, 0.01],
  [-100, 100, 1], [0, 3, 1], [0, 1, 0.01], [0, 1000, 1], [0, 2, 1],
  [0.05, 8, 0.01], [0, 10, 0.1], [0, 2, 1], [0, 360, 1], [0, 2, 1],
  [0.25, 4, 0.01], [1, 50, 0.1], [0, 1, 1], [0, 3, 1], [0, 1, 0.01],
  [0, 16, 1], [0, 1, 1], [20, 300, 1], [0, 13, 1], [0, 1, 1],
];
const octobotRanges = [[0, 1, 0.01], [0, 1, 0.01], [0, 1, 0.01]];

export function validDriveScene(settings, sourceSchemaVersion = null) {
  if (!settings || typeof settings !== "object" || Array.isArray(settings) ||
      (sourceSchemaVersion !== null &&
       (!Number.isInteger(sourceSchemaVersion) || sourceSchemaVersion < 25 ||
        sourceSchemaVersion > 33))) return false;
  const hasMercator = Object.hasOwn(settings, "mercatorDistortion");
  const hasManualThruZeroFlanger = Object.hasOwn(settings, "manualThruZeroFlanger");
  const hasOctobot = Object.hasOwn(settings, "octobot");
  if ((sourceSchemaVersion !== null &&
       (sourceSchemaVersion >= 27) !== hasMercator) ||
      (sourceSchemaVersion !== null &&
       (sourceSchemaVersion >= 28) !== hasManualThruZeroFlanger) ||
      (sourceSchemaVersion !== null &&
       (sourceSchemaVersion >= 29) !== hasOctobot) ||
      (hasManualThruZeroFlanger && !hasMercator) ||
      (hasOctobot && !hasManualThruZeroFlanger) ||
      Object.keys(settings).length !==
        (5 + Number(hasMercator) + Number(hasManualThruZeroFlanger) + Number(hasOctobot))) return false;
  const ranges = hasMercator
    ? { ...legacyRanges, mercatorDistortion: mercatorRanges }
    : legacyRanges;
  if (hasManualThruZeroFlanger) {
    ranges.manualThruZeroFlanger = manualThruZeroFlangerRanges;
  }
  if (hasOctobot) ranges.octobot = octobotRanges;
  for (const key of Object.keys(ranges)) {
    const values = settings[key];
    const schema = ranges[key];
    if (!Object.hasOwn(settings, key) || !Array.isArray(values) ||
        values.length !== schema.length) return false;
    for (let i = 0; i < schema.length; i++) {
      const [min, max, step] = schema[i];
      const value = values[i];
      if (!Number.isFinite(value)) return false;
      const steps = (value - min) / step;
      if (value < min || value > max ||
          Math.abs(steps - Math.round(steps)) > 1e-7) return false;
    }
  }
  if (hasManualThruZeroFlanger) {
    const values = settings.manualThruZeroFlanger;
    if (values[1] < values[0] + 0.01 - 1e-9 || values[19] === 1 ||
        (values[20] === 1 && values[23] === 1)) return false;
  }
  const [, low, high] = settings.highGainDistortion;
  return high >= 1.5 * low;
}
