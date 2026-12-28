// Scene v25. Parameter order matches the WASM setters. Validate on both
// sides of the message port before changing any controls or audio state.
const mix = [0, 1, 0.01];
const level = [-24, 12, 0.5];
const drive = [0, 0.5, 0.01];
const ranges = {
  overdrive: [drive, level, mix],
  midOverdrive: [drive, [0, 12, 0.5], level, mix],
  highGainDistortion: [mix, [20, 1000, 1], [1000, 18000, 50], [500, 18000, 50], level, mix],
  roundFuzz: [mix, level, mix],
  drive: [[1, 20, 0.1]],
};

export function validDriveScene(settings) {
  if (!settings || typeof settings !== "object" || Array.isArray(settings) ||
      Object.keys(settings).length !== 5) return false;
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
  const [, low, high] = settings.highGainDistortion;
  return high >= 1.5 * low;
}
