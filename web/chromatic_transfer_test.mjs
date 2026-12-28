import test from "node:test";
import assert from "node:assert/strict";
import { ChromaticTransfer } from "./chromatic_transfer.mjs";

test("Chromatic reuses one area for all current and legacy edits, even after heap growth", () => {
  let allocations = 0, releases = 0, writes = 0;
  let expected;
  const wasm = {
    HEAPF32: new Float32Array(128),
    _malloc(bytes) { allocations++; assert.equal(bytes, 224); return 16; },
    _free(ptr) { releases++; assert.equal(ptr, 16); },
    _tf_chain_set_fractal_chromatic_pitch(chain, ptr, length) {
      assert.equal(chain, 7);
      assert.equal(ptr, 16);
      assert.equal(length, expected.length);
      assert.deepEqual(Array.from(this.HEAPF32.slice(4, 4 + length)), expected);
      writes++;
    },
  };
  const transfer = new ChromaticTransfer(wasm);
  for (const n of [56, 44, 45, 46, 50, 51, 52, 53, 55, 56]) {
    wasm.HEAPF32 = new Float32Array(256);
    expected = Array.from({ length: n }, (_, i) => i - n);
    assert.equal(transfer.send(7, expected), true);
  }
  for (const invalid of [null, [], Array(54).fill(0), Array(57).fill(0),
                          Array(56).fill(NaN), Array(56).fill(Infinity), Array(56).fill(1e90)]) {
    assert.equal(transfer.send(7, invalid), false);
  }
  assert.equal(allocations, 1);
  assert.equal(releases, 0);
  transfer.dispose();
  transfer.dispose();
  assert.equal(transfer.send(7, expected), false);
  assert.equal(releases, 1);
  assert.equal(writes, 10);
});

test("Chromatic fails during setup if no transfer memory is available", () => {
  assert.throws(() => new ChromaticTransfer({ _malloc: () => 0 }), /Chromatic/);
});
