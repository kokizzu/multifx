import test from "node:test";
import assert from "node:assert/strict";
import { importPresetCopy } from "./preset_replacement.mjs";

for (const source of ["file", "library", "share", "midi"]) {
  for (const dirty of [false, true]) {
    for (const accept of dirty && source !== "midi" ? [false, true] : [false]) {
      test(`${source} dirty=${dirty} confirm=${accept}`, async () => {
        const calls = [];
        let edited = false;
        await importPresetCopy({
          file: { async text() { edited = dirty; return '{"id":42}'; } },
          parse: JSON.parse,
          isDirty: () => edited,
          confirmDiscard: () => { calls.push("ask"); return accept; },
          stage: doc => calls.push(doc.id),
          source,
          cancel: reason => calls.push(reason),
        });
        assert.deepEqual(calls, !dirty ? [42] : source === "midi" ?
          ["preset.replace.midiSkipped"] : ["ask", accept ? 42 : "preset.replace.cancelled"]);
      });
    }
  }
}

test("invalid input cannot prompt or stage", async () => {
  await assert.rejects(importPresetCopy({
    file: { text: async () => "{" }, parse: JSON.parse,
    isDirty: assert.fail, confirmDiscard: assert.fail, stage: assert.fail,
  }), SyntaxError);
});
