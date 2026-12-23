import assert from "node:assert/strict";
import test from "node:test";

import {
  BrowserMidiController,
  decodeMidiBindings,
  decodeMidiExpressionBindings,
  decodeMidiProgramBindings,
  MIDI_BINDING_STORAGE_KEY,
  MIDI_EXPRESSION_BINDING_STORAGE_KEY,
  MIDI_PROGRAM_BINDING_STORAGE_KEY,
  MAX_MIDI_BINDING_DOCUMENT_BYTES,
  MAX_MIDI_EXPRESSION_DOCUMENT_BYTES,
  MAX_MIDI_PROGRAM_DOCUMENT_BYTES,
} from "../web/midi_controller.mjs";

class MemoryStorage {
  value = null;
  failWrite = false;
  values = new Map();

  getItem(key) {
    if (key === MIDI_BINDING_STORAGE_KEY) return this.values.get(key) ?? this.value;
    return this.values.get(key) ?? null;
  }

  setItem(key, value) {
    if (this.failWrite) throw new Error("quota");
    this.values.set(key, value);
    if (key === MIDI_BINDING_STORAGE_KEY) this.value = value;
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
    send(status, ...bytes) {
      this.onmidimessage?.({ data: new Uint8Array([status, ...bytes]) });
    },
  };
}

function makeController({ storage = new MemoryStorage(), ids = [5, 6], access = null,
  expressionTargetIds = [
    "clean-boost.gain_db", "grunt-boost-project-authored.gain_db",
  ],
  onToggle = () => {}, onExpression = () => {}, onRecall = () => {},
  onStatus = () => {} } = {}) {
  const input = fakeInput();
  const ports = access ?? { inputs: new Map([[input.id, input]]), onstatechange: null };
  const requests = [];
  const controller = new BrowserMidiController({
    storage,
    getEffectIds: () => ids,
    getExpressionTargetIds: () => expressionTargetIds,
    requestMIDIAccess: async (options) => { requests.push(options); return ports; },
    onToggle,
    onExpression,
    onRecall,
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

test("continuous CC Learn maps every value to one expression target without edge filtering", async () => {
  const changes = [];
  const toggles = [];
  const context = makeController({
    onExpression: (targetId, normalizedValue) => changes.push([targetId, normalizedValue]),
    onToggle: (effectId) => toggles.push(effectId),
  });
  await context.controller.connect();
  await context.controller.selectInput(context.input.id);
  assert.equal(context.controller.beginLearnExpression("clean-boost.gain_db"), true);
  context.input.send(0xb2, 11, 0);
  assert.deepEqual(context.controller.expressionBindings, [
    { targetId: "clean-boost.gain_db", channel: 3, cc: 11 },
  ]);
  assert.equal(context.storage.values.has(MIDI_EXPRESSION_BINDING_STORAGE_KEY), true);

  for (const value of [0, 63, 64, 127, 65, 0]) context.input.send(0xb2, 11, value);
  context.input.send(0xb1, 11, 127);
  assert.deepEqual(changes, [
    ["clean-boost.gain_db", 0],
    ["clean-boost.gain_db", 63 / 127],
    ["clean-boost.gain_db", 64 / 127],
    ["clean-boost.gain_db", 1],
    ["clean-boost.gain_db", 65 / 127],
    ["clean-boost.gain_db", 0],
  ]);
  assert.deepEqual(toggles, []);
});

test("expression and toggle bindings reject a shared channel/CC source", async () => {
  const statuses = [];
  const context = makeController({ onStatus: (message) => statuses.push(message) });
  await context.controller.connect();
  await context.controller.selectInput(context.input.id);
  assert.equal(context.controller.beginLearn(5), true);
  context.input.send(0xb0, 8, 127);
  assert.equal(context.controller.beginLearnExpression(
    "grunt-boost-project-authored.gain_db"), true);
  context.input.send(0xb0, 8, 0);
  assert.equal(context.controller.expressionBindings.length, 0);
  assert.match(statuses.at(-1), /already assigned/u);
  context.controller.cancelLearn();
  assert.equal(context.controller.beginLearnExpression(
    "grunt-boost-project-authored.gain_db"), true);
  context.input.send(0xb1, 9, 0);
  assert.equal(context.controller.beginLearn(6), true);
  context.input.send(0xb1, 9, 127);
  assert.deepEqual(context.controller.bindings, [{ effectId: 5, channel: 1, cc: 8 }]);
  assert.equal(context.controller.expressionBindings.length, 1);
  assert.match(statuses.at(-1), /continuous/u);
});

test("expression binding documents validate bounds, conflicts, and failed persistence", async () => {
  const targetId = "clean-boost.gain_db";
  const valid = { version: 1, bindings: [{ targetId, channel: 2, cc: 99 }] };
  assert.deepEqual(decodeMidiExpressionBindings(JSON.stringify(valid), new Set([targetId])), {
    ok: true,
    bindings: [{ targetId, channel: 2, cc: 99 }],
  });
  assert.equal(decodeMidiExpressionBindings("{", new Set([targetId])).ok, false);
  assert.equal(decodeMidiExpressionBindings(
    " ".repeat(MAX_MIDI_EXPRESSION_DOCUMENT_BYTES + 1), new Set([targetId]),
  ).ok, false);
  assert.equal(decodeMidiExpressionBindings(JSON.stringify({ version: 1, bindings: [
    { targetId: "missing.gain_db", channel: 2, cc: 99 },
  ] }), new Set([targetId])).ok, false);
  assert.equal(decodeMidiExpressionBindings(JSON.stringify({ version: 1, bindings: [
    { targetId, channel: 2, cc: 99 }, { targetId, channel: 3, cc: 98 },
  ] }), new Set([targetId])).ok, false);

  const statuses = [];
  const context = makeController({ onStatus: (message) => statuses.push(message) });
  await context.controller.connect();
  await context.controller.selectInput(context.input.id);
  assert.equal(context.controller.beginLearnExpression(targetId), true);
  context.input.send(0xb1, 2, 0);
  const original = context.storage.values.get(MIDI_EXPRESSION_BINDING_STORAGE_KEY);
  assert.equal(context.controller.beginLearnExpression(
    "grunt-boost-project-authored.gain_db"), true);
  context.storage.failWrite = true;
  context.input.send(0xb2, 3, 127);
  assert.equal(context.controller.learningExpressionTargetId,
    "grunt-boost-project-authored.gain_db");
  assert.deepEqual(context.controller.expressionBindings, [{ targetId, channel: 2, cc: 2 }]);
  assert.equal(context.storage.values.get(MIDI_EXPRESSION_BINDING_STORAGE_KEY), original);
  assert.match(statuses.at(-1), /could not be saved/u);
});

test("Program Change Learn stores stable preset IDs and recalls only matching channel/message pairs", async () => {
  const recalls = [];
  const context = makeController({ onRecall: (presetId) => recalls.push(presetId) });
  await context.controller.connect();
  await context.controller.selectInput(context.input.id);
  const presetId = "f8c5c2aa-5f21-4721-b8f8-9627ef872013";
  assert.equal(context.controller.beginLearnProgram(presetId), true);
  context.input.send(0xc2, 17);
  assert.deepEqual(context.controller.programBindings, [
    { presetId, channel: 3, program: 17 },
  ]);
  assert.equal(context.storage.values.has(MIDI_PROGRAM_BINDING_STORAGE_KEY), true);
  context.input.send(0xc2, 17);
  context.input.send(0xc1, 17);
  context.input.send(0xc2, 18);
  assert.deepEqual(recalls, [presetId]);
  assert.ok(!context.storage.values.get(MIDI_PROGRAM_BINDING_STORAGE_KEY).includes(context.input.id));
  const reloaded = new BrowserMidiController({
    storage: context.storage,
    getEffectIds: () => [5, 6],
    onRecall: (id) => recalls.push(id),
  });
  assert.deepEqual(reloaded.programBindings, context.controller.programBindings);
});

test("duplicate Program Change sources and failed storage preserve active preset mappings", async () => {
  const statuses = [];
  const context = makeController({ onStatus: (message) => statuses.push(message) });
  await context.controller.connect();
  await context.controller.selectInput(context.input.id);
  const first = "f8c5c2aa-5f21-4721-b8f8-9627ef872013";
  const second = "b352a2e0-f407-43dc-80b7-6ab8cbe80c9e";
  assert.equal(context.controller.beginLearnProgram(first), true);
  context.input.send(0xc0, 0);
  const original = context.storage.values.get(MIDI_PROGRAM_BINDING_STORAGE_KEY);
  assert.equal(context.controller.beginLearnProgram(second), true);
  context.input.send(0xc0, 0);
  assert.equal(context.storage.values.get(MIDI_PROGRAM_BINDING_STORAGE_KEY), original);
  assert.deepEqual(context.controller.programBindings, [
    { presetId: first, channel: 1, program: 0 },
  ]);
  assert.match(statuses.at(-1), /already assigned/u);
  context.controller.cancelLearn();
  context.storage.failWrite = true;
  assert.equal(context.controller.beginLearnProgram(second), true);
  context.input.send(0xc3, 8);
  assert.equal(context.controller.learningProgramPresetId, second);
  assert.deepEqual(context.controller.programBindings, [
    { presetId: first, channel: 1, program: 0 },
  ]);
  assert.match(statuses.at(-1), /could not be saved/u);
});

test("Program Change document validation rejects malformed IDs and duplicate bindings", () => {
  const valid = { version: 1, bindings: [
    { presetId: "f8c5c2aa-5f21-4721-b8f8-9627ef872013", channel: 3, program: 127 },
  ] };
  assert.deepEqual(decodeMidiProgramBindings(JSON.stringify(valid)), {
    ok: true,
    bindings: [{ presetId: valid.bindings[0].presetId, channel: 3, program: 127 }],
  });
  assert.equal(decodeMidiProgramBindings("{").ok, false);
  assert.equal(decodeMidiProgramBindings(" ".repeat(MAX_MIDI_PROGRAM_DOCUMENT_BYTES + 1)).ok, false);
  assert.equal(decodeMidiProgramBindings(JSON.stringify({ ...valid, extra: true })).ok, false);
  assert.equal(decodeMidiProgramBindings(JSON.stringify({ version: 1, bindings: [
    { presetId: "not-a-preset-id", channel: 3, program: 0 },
  ] })).ok, false);
  assert.equal(decodeMidiProgramBindings(JSON.stringify({ version: 1, bindings: [
    { presetId: valid.bindings[0].presetId, channel: 17, program: 0 },
  ] })).ok, false);
  assert.equal(decodeMidiProgramBindings(JSON.stringify({ version: 1, bindings: [
    { presetId: valid.bindings[0].presetId, channel: 1, program: 128 },
  ] })).ok, false);
  assert.equal(decodeMidiProgramBindings(JSON.stringify({ version: 1, bindings: [
    { presetId: valid.bindings[0].presetId, channel: 3, program: 127 },
    { presetId: valid.bindings[0].presetId, channel: 2, program: 126 },
  ] })).ok, false);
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
  assert.equal(context.controller.beginLearnProgram("f8c5c2aa-5f21-4721-b8f8-9627ef872013"), true);
  context.controller.disconnect();
  assert.equal(context.controller.learningProgramPresetId, null);
  assert.equal(context.input.onmidimessage, null);
  await context.controller.connect();
  await context.controller.selectInput(context.input.id);
  context.input.send(0xb0, 1, 127);
  assert.deepEqual(toggles, [5, 5]);
});
