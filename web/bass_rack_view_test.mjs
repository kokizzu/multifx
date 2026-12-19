import assert from "node:assert/strict";
import test from "node:test";

class FakeTarget {
  constructor() {
    this.listeners = new Map();
    this.dataset = {};
    this.textContent = "";
    this.value = "";
    this.open = false;
  }

  addEventListener(type, listener) {
    const listeners = this.listeners.get(type) || new Set();
    listeners.add(listener);
    this.listeners.set(type, listeners);
  }

  removeEventListener(type, listener) {
    this.listeners.get(type)?.delete(listener);
  }

  emit(type, event = {}) {
    for (const listener of this.listeners.get(type) || []) {
      listener({ type, ...event });
    }
  }
}

class FakePort extends FakeTarget {
  constructor() {
    super();
    this.messages = [];
  }

  start() {}

  postMessage(message, transfer = []) {
    this.messages.push({ message, transfer });
    if (message.type === "bass-rack-snapshot-start") {
      queueMicrotask(() => this.emit("message", {
        data: { type: "bass-rack-snapshot-started" },
      }));
    }
  }
}

class FakeWorker extends FakeTarget {
  static instances = [];

  constructor(url, options) {
    super();
    this.url = url;
    this.options = options;
    this.messages = [];
    FakeWorker.instances.push(this);
  }

  postMessage(message, transfer = []) {
    this.messages.push({ message, transfer });
    if (message.type === "initialize") {
      queueMicrotask(() => this.emit("message", {
        data: { type: "bass-rack-worker-ready", memoryBytes: 168000 },
      }));
    } else if (message.type === "start") {
      queueMicrotask(() => this.emit("message", {
        data: { type: "bass-rack-capture-started", memoryBytes: 168000 },
      }));
    }
  }
}

const panel = new FakeTarget();
const canvas = new FakeTarget();
canvas.transferCount = 0;
canvas.transferControlToOffscreen = () => {
  canvas.transferCount += 1;
  return { kind: "offscreen-canvas" };
};
const status = new FakeTarget();
const low = new FakeTarget();
const mid = new FakeTarget();
const high = new FakeTarget();
const elements = new Map([
  ["#bass-rack-analysis", panel],
  ["#bass-rack-spectrum", canvas],
  ["#bass-rack-status", status],
  ["#bass-rack-low-gr", low],
  ["#bass-rack-mid-gr", mid],
  ["#bass-rack-high-gr", high],
]);

globalThis.document = { querySelector: (selector) => elements.get(selector) || null };
globalThis.Worker = FakeWorker;
globalThis.window = new FakeTarget();
window.crossOriginIsolated = true;

await import(`./bass_rack_view.mjs?test=${Date.now()}`);

test("Bass Rack view gates capture, sends bounded buffers, and follows worker lifecycle", async () => {
  panel.open = true;
  panel.emit("toggle");
  assert.match(status.textContent, /Waiting for the audio Worklet/);

  const port = new FakePort();
  const node = { port };
  window.emit("tabletfx-worklet-ready", {
    detail: { node, sampleRate: 48000, channels: 2 },
  });
  await new Promise((resolve) => setImmediate(resolve));

  const worker = FakeWorker.instances[0];
  assert.ok(worker);
  assert.equal(worker.options.type, "module");
  assert.equal(canvas.transferCount, 1);
  const workletStart = port.messages.find(
    ({ message }) => message.type === "bass-rack-snapshot-start",
  );
  const workerStart = worker.messages.find(
    ({ message }) => message.type === "start",
  );
  assert.ok(workletStart);
  assert.ok(workerStart);
  assert.equal(workletStart.message.buffer, workerStart.message.buffer);
  assert.equal(workletStart.message.buffer.byteLength, 32 + 8192 * 28);
  assert.equal(workletStart.message.preScratch.length, 8192 * 2);
  assert.deepEqual(workletStart.transfer, [workletStart.message.preScratch.buffer]);
  assert.equal(workletStart.message.sampleRateHz, 48000);
  assert.equal(workletStart.message.channels, 2);

  worker.emit("message", { data: {
    type: "bass-rack-spectrum-ready",
    sampleRateHz: 48000,
    memoryBytes: 168000,
    droppedBlocks: 0,
    grLowDb: 1.25,
    grMidDb: 2.5,
    grHighDb: 0,
  } });
  assert.equal(low.value, "1.3 dB");
  assert.equal(mid.value, "2.5 dB");
  assert.equal(high.value, "0.0 dB");
  assert.match(status.textContent, /ring 224\.0 KiB/);

  panel.open = false;
  panel.emit("toggle");
  assert.ok(port.messages.some(({ message }) =>
    message.type === "bass-rack-snapshot-stop"));
  assert.ok(worker.messages.some(({ message }) => message.type === "stop"));
  assert.equal(low.value, "— dB");

  window.emit("tabletfx-worklet-disposed", { detail: { node } });
  assert.match(status.textContent, /Worklet changed/);
});

test("Bass Rack view declines capture without cross-origin isolation", () => {
  window.crossOriginIsolated = false;
  panel.open = true;
  panel.emit("toggle");
  assert.match(status.textContent, /needs cross-origin isolation/);
  panel.open = false;
  panel.emit("toggle");
  window.crossOriginIsolated = true;
});
