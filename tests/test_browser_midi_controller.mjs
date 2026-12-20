import assert from "node:assert/strict";
import test from "node:test";

import {
  BrowserMidiController,
  decodeMidiBindings,
  MIDI_BINDING_STORAGE_KEY,
  MAX_MIDI_BINDING_DOCUMENT_BYTES,
} from "../web/midi_controller.mjs";

class MemoryStorage {
  value = null;
  failWrite = false;

  getItem(key) {
    assert.equal(key, MIDI_BINDING_STORAGE_KEY);
    return this.value;
  }

  setItem(key, value) {
    assert.equal(key, MIDI_BINDING_STORAGE_KEY);
    if (this.failWrite) throw new Error("quota");
    this.value = value;
  }
}

function fakeInput(id = "private-device-id") {
  return {
    id,
    type: "input",
    state: "connected",
    name: "Local test input",
    onmidimessage: null,
    async open() { return this; },
    async close() { return this; },
    send(status, cc, value) {
      this.onmidimessage?.({ data: new Uint8Array([status, cc, value]) });
    },
  };
}

function makeController({ storage = new MemoryStorage(), ids = [5, 6], access = null,
  onToggle = () => {}, onStatus = () => {} } = {}) {
  const input = fakeInput();
  const ports = access ?? { inputs: new Map([[input.id, input]]), onstatechange: null };
  const requests = [];
  const controller = new BrowserMidiController({
    storage,
    getEffectIds: () => ids,
    requestMIDIAccess: async (options) => { requests.push(options); return ports; },
    onToggle,
    onStatus,
  });
  return { controller, input, requests, ports, storage };
}

test("Web MIDI access is explicit, excludes SysEx, and learns bounded rising-edge toggles", async () => {
  const toggles = [];
  const context = makeController({ onToggle: (id) => toggles.push(id) });
  assert.equal(context.requests.length, 0);
  assert.equal(context.controller.ccEdges.byteLength, 2048);
  assert.equal(await context.controller.connect(), true);
  assert.deepEqual(context.requests, [{ sysex: false }]);
  assert.equal(await context.controller.selectInput(context.input.id), true);
  assert.equal(context.controller.beginLearn(5), true);
  context.input.send(0xb2, 12, 0);
  assert.deepEqual(context.controller.bindings, [{ effectId: 5, channel: 3, cc: 12 }]);
  context.input.send(0xb2, 12, 63);
  context.input.send(0xb2, 12, 64);
  context.input.send(0xb2, 12, 127);
  context.input.send(0xb2, 12, 1);
  context.input.send(0xb2, 12, 64);
  context.input.send(0xb1, 12, 127);
  context.controller.handleMessage(new Uint8Array([0xb2, 128, 127]));
  context.controller.handleMessage(new Uint8Array([0xb2, 12, 128]));
  assert.deepEqual(toggles, [5, 5]);
  assert.ok(!context.storage.value.includes(context.input.id));
  assert.ok(!context.storage.value.includes(context.input.name));
});

test("conflicting source and failed persistence leave the active mapping unchanged", async () => {
  const statuses = [];
  const context = makeController({ onStatus: (message) => statuses.push(message) });
  await context.controller.connect();
  await context.controller.selectInput(context.input.id);
  assert.equal(context.controller.beginLearn(5), true);
  context.input.send(0xb0, 2, 0);
  const original = context.storage.value;
  assert.equal(context.controller.beginLearn(6), true);
  context.input.send(0xb0, 2, 100);
  assert.equal(context.storage.value, original);
  assert.deepEqual(context.controller.bindings, [{ effectId: 5, channel: 1, cc: 2 }]);
  assert.ok(statuses.at(-1).includes("already assigned"));
  context.controller.cancelLearn();
  context.storage.failWrite = true;
  assert.equal(context.controller.beginLearn(6), true);
  context.input.send(0xb1, 3, 127);
  assert.deepEqual(context.controller.bindings, [{ effectId: 5, channel: 1, cc: 2 }]);
  assert.equal(context.controller.learningEffectId, 6);
  assert.ok(statuses.at(-1).includes("could not be saved"));
});

test("strict binding decode rejects duplicate, unknown, malformed, and oversized documents", () => {
  const validIds = new Set([5, 6]);
  assert.deepEqual(decodeMidiBindings(
    '{"version":1,"bindings":[{"effectId":6,"channel":2,"cc":9}]}', validIds),
    { ok: true, bindings: [{ effectId: 6, channel: 2, cc: 9 }] },
  );
  assert.equal(decodeMidiBindings("{", validIds).ok, false);
  assert.equal(decodeMidiBindings(" ".repeat(MAX_MIDI_BINDING_DOCUMENT_BYTES + 1), validIds).ok, false);
  assert.equal(decodeMidiBindings(
    '{"version":1,"bindings":[{"effectId":5,"channel":1,"cc":2},{"effectId":6,"channel":1,"cc":2}]}',
    validIds,
  ).ok, false);
  assert.equal(decodeMidiBindings(
    '{"version":1,"bindings":[{"effectId":99,"channel":1,"cc":2}]}', validIds,
  ).ok, false);
  assert.equal(decodeMidiBindings(
    '{"version":1,"bindings":[{"effectId":5,"channel":0,"cc":2}]}', validIds,
  ).ok, false);
  assert.equal(decodeMidiBindings(
    '{"version":1,"bindings":[{"effectId":5,"channel":1,"cc":2},{"effectId":5,"channel":2,"cc":3}]}',
    validIds,
  ).ok, false);
});

test("permission denial leaves the controller disconnected and preserves stored bindings", async () => {
  const storage = new MemoryStorage();
  storage.value = '{"version":1,"bindings":[]}';
  const controller = new BrowserMidiController({
    storage,
    getEffectIds: () => [5],
    requestMIDIAccess: async () => {
      throw Object.assign(new Error("denied"), { name: "NotAllowedError" });
    },
  });
  assert.equal(controller.access, null);
  assert.equal(await controller.connect(), false);
  assert.equal(controller.access, null);
  assert.equal(storage.value, '{"version":1,"bindings":[]}');
});

test("disconnect detaches input and resets edge state before reconnect", async () => {
  const toggles = [];
  const context = makeController({ onToggle: (id) => toggles.push(id) });
  await context.controller.connect();
  await context.controller.selectInput(context.input.id);
  context.controller.beginLearn(5);
  context.input.send(0xb0, 1, 0);
  context.input.send(0xb0, 1, 127);
  assert.deepEqual(toggles, [5]);
  context.controller.disconnect();
  assert.equal(context.input.onmidimessage, null);
  await context.controller.connect();
  await context.controller.selectInput(context.input.id);
  context.input.send(0xb0, 1, 127);
  assert.deepEqual(toggles, [5, 5]);
});
