import { createSessionRecorderBuffer } from "./session_recorder_ring.mjs";

const MAX_RECORD_SECONDS = 300;
const RING_CAPACITY_FRAMES = 65536;
const START_TIMEOUT_MS = 5000;

export class BrowserSessionRecorder {
  constructor({ node, channels, dryChannels = channels, sampleRate, onProgress = null }) {
    if (!node || !Number.isInteger(channels) || channels < 1 || channels > 2 ||
        !Number.isInteger(dryChannels) || dryChannels !== channels ||
        !Number.isInteger(sampleRate) || sampleRate < 8000 || sampleRate > 192000) {
      throw new Error("The paired recorder needs matching mono/stereo input and output channels.");
    }
    if (!globalThis.crossOriginIsolated ||
        typeof globalThis.SharedArrayBuffer === "undefined") {
      throw new Error("Paired recording needs a cross-origin-isolated local server.");
    }
    this.node = node;
    this.channels = channels;
    this.dryChannels = dryChannels;
    this.sampleRate = sampleRate;
    this.onProgress = onProgress;
    this.state = "new";
    this.ring = null;
    this.worker = null;
    this.startCaptureSampleCount = 0;
    this.stopRequested = false;
    this.startPromise = null;
    this.completionPromise = null;
    this.resolveStarted = null;
    this.rejectStarted = null;
    this.resolveCompleted = null;
    this.rejectCompleted = null;
    this.portListener = (event) => this.handlePortMessage(event.data);
  }

  async start() {
    if (this.state !== "new") {
      throw new Error("This paired recorder has already been started.");
    }
    const maxFrames = Math.floor(this.sampleRate * MAX_RECORD_SECONDS);
    this.ring = createSessionRecorderBuffer({
      channels: this.channels,
      dryChannels: this.dryChannels,
      capacityFrames: RING_CAPACITY_FRAMES,
      maxFrames,
    });
    this.state = "starting";
    this.startPromise = new Promise((resolve, reject) => {
      this.resolveStarted = resolve;
      this.rejectStarted = reject;
    });
    this.completionPromise = new Promise((resolve, reject) => {
      this.resolveCompleted = resolve;
      this.rejectCompleted = reject;
    });
    this.completionPromise.catch(() => {});
    this.worker = new Worker(
      new URL("./session_recorder_worker.js", import.meta.url),
      { type: "module", name: "tabletfx-session-recorder" },
    );
    this.worker.onmessage = (event) => this.handleWorkerMessage(event.data);
    this.worker.onerror = (event) => {
      this.fail(new Error(event.message || "The paired-take encoder stopped."));
    };
    this.node.port.addEventListener("message", this.portListener);
    this.node.port.start();
    this.worker.postMessage({
      type: "start",
      buffer: this.ring.buffer,
      channels: this.channels,
      dryChannels: this.dryChannels,
      sampleRate: this.sampleRate,
    });
    this.node.port.postMessage({
      type: "session-recorder-start",
      buffer: this.ring.buffer,
      dryChannels: this.dryChannels,
      sampleRate: this.sampleRate,
    });
    let timeoutId = 0;
    const timeout = new Promise((_, reject) => {
      timeoutId = setTimeout(
        () => reject(new Error("Timed out arming the paired recorder.")),
        START_TIMEOUT_MS,
      );
    });
    try {
      return await Promise.race([this.startPromise, timeout]);
    } catch (error) {
      this.fail(error instanceof Error ? error : new Error(String(error)));
      throw error;
    } finally {
      clearTimeout(timeoutId);
    }
  }

  stop() {
    if (this.state === "new" || this.state === "failed") {
      return Promise.reject(new Error("The processed-take recorder is not active."));
    }
    if (this.state === "complete") return Promise.resolve(this.result);
    if (!this.stopRequested) {
      this.stopRequested = true;
      this.state = "stopping";
      this.node.port.postMessage({ type: "session-recorder-stop" });
    }
    return this.completionPromise;
  }

  handlePortMessage(message) {
    if (message?.type === "session-recorder-started") {
      if (message.channels !== this.channels ||
          message.dryChannels !== this.dryChannels ||
          message.sampleRate !== this.sampleRate ||
          !Number.isInteger(message.captureSampleCount) ||
          message.captureSampleCount < 0) {
        this.fail(new Error("The audio worklet returned invalid recorder metadata."));
        return;
      }
      this.startCaptureSampleCount = message.captureSampleCount;
      this.state = this.stopRequested ? "stopping" : "recording";
      this.resolveStarted?.(message);
      this.resolveStarted = null;
      this.rejectStarted = null;
      this.onProgress?.({ ...message, type: "started", ringBytes: this.ring.bytes });
    } else if (message?.type === "session-recorder-sealed" ||
               message?.type === "session-recorder-limit" ||
               message?.type === "session-recorder-overflow") {
      this.state = "stopping";
      this.onProgress?.({ type: message.type, ...message });
    } else if (message?.type === "session-recorder-error") {
      this.fail(new Error(message.message || "The audio worklet rejected recording."));
    }
  }

  handleWorkerMessage(message) {
    if (message?.type === "complete") {
      this.state = "complete";
      this.result = message;
      this.cleanup();
      this.resolveCompleted?.(message);
      this.resolveCompleted = null;
      this.rejectCompleted = null;
      this.onProgress?.({ type: "complete", ...message });
    } else if (message?.type === "error") {
      this.fail(new Error(message.message || "The aligned WAV pair could not be created."));
    }
  }

  fail(error) {
    if (this.state === "failed" || this.state === "complete") return;
    this.state = "failed";
    this.node.port.postMessage({ type: "session-recorder-stop" });
    this.cleanup();
    this.rejectStarted?.(error);
    this.rejectCompleted?.(error);
    this.rejectStarted = null;
    this.rejectCompleted = null;
    this.onProgress?.({ type: "error", message: error.message });
  }

  cleanup() {
    this.node?.port.removeEventListener("message", this.portListener);
    if (this.worker) {
      this.worker.onmessage = null;
      this.worker.onerror = null;
      this.worker.terminate();
      this.worker = null;
    }
  }
}

export const SESSION_RECORDER_LIMITS = Object.freeze({
  maximumSeconds: MAX_RECORD_SECONDS,
  ringCapacityFrames: RING_CAPACITY_FRAMES,
});
