// The native setter copies the payload synchronously. Keep one scratch area
// per chain and reacquire HEAPF32 on every edit in case WASM memory grew.
const counts = new Set([44, 45, 46, 50, 51, 52, 53, 55, 56]);

export class ChromaticTransfer {
  constructor(module) {
    this.module = module;
    this.pointer = module._malloc(56 * Float32Array.BYTES_PER_ELEMENT);
    if (!this.pointer) throw new Error("Could not allocate Chromatic settings.");
  }

  send(chain, values) {
    if (!this.pointer || !chain || !Array.isArray(values) || !counts.has(values.length)) return false;
    for (let i = 0; i < values.length; i++) {
      if (!Number.isFinite(values[i]) || !Number.isFinite(Math.fround(values[i]))) return false;
    }
    this.module.HEAPF32.set(values, this.pointer >>> 2);
    this.module._tf_chain_set_fractal_chromatic_pitch(chain, this.pointer, values.length);
    return true;
  }

  dispose() {
    if (!this.pointer) return;
    this.module._free(this.pointer);
    this.pointer = 0;
  }
}
