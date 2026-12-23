export const MIDI_BINDING_STORAGE_KEY = "multifx-midi-bindings.v1";
export const MIDI_EXPRESSION_BINDING_STORAGE_KEY = "multifx-midi-expression-bindings.v1";
export const MIDI_PROGRAM_BINDING_STORAGE_KEY = "multifx-midi-program-bindings.v1";
export const MAX_MIDI_PEDAL_BINDINGS = 64;
export const MAX_MIDI_BINDING_DOCUMENT_BYTES = 16 * 1024;
export const MAX_MIDI_EXPRESSION_BINDINGS = 64;
export const MAX_MIDI_EXPRESSION_DOCUMENT_BYTES = 16 * 1024;
export const MAX_MIDI_PROGRAM_BINDINGS = 16;
export const MAX_MIDI_PROGRAM_DOCUMENT_BYTES = 4 * 1024;

function exactKeys(value, keys) {
  if (value === null || typeof value !== "object" || Array.isArray(value)) return false;
  const actual = Object.keys(value);
  return actual.length === keys.length && keys.every((key) =>
    Object.prototype.hasOwnProperty.call(value, key));
}

function validInteger(value, minimum, maximum) {
  return Number.isInteger(value) && value >= minimum && value <= maximum;
}

function sourceKey(binding) {
  return `${binding.channel}:${binding.cc}`;
}

function normalizeBindings(bindings) {
  return [...bindings].sort((left, right) => left.effectId - right.effectId);
}

function normalizeExpressionBindings(bindings) {
  return [...bindings].sort((left, right) => left.targetId.localeCompare(right.targetId));
}

function validPresetId(value) {
  return typeof value === "string" &&
    /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/u.test(value);
}

function programSourceKey(binding) {
  return `${binding.channel}:${binding.program}`;
}

function normalizeProgramBindings(bindings) {
  return [...bindings].sort((left, right) => left.presetId.localeCompare(right.presetId));
}

export function decodeMidiBindings(raw, validEffectIds) {
  if (typeof raw !== "string" || raw.length > MAX_MIDI_BINDING_DOCUMENT_BYTES) {
    return { ok: false, reason: "The saved MIDI bindings are too large or unreadable." };
  }
  let document;
  try {
    document = JSON.parse(raw);
  } catch {
    return { ok: false, reason: "The saved MIDI bindings are not valid JSON." };
  }
  if (!exactKeys(document, ["version", "bindings"]) || document.version !== 1 ||
      !Array.isArray(document.bindings) || document.bindings.length > MAX_MIDI_PEDAL_BINDINGS) {
    return { ok: false, reason: "The saved MIDI bindings use an unsupported format." };
  }
  const targets = new Set();
  const sources = new Set();
  for (const binding of document.bindings) {
    if (!exactKeys(binding, ["effectId", "channel", "cc"]) ||
        !validInteger(binding.effectId, 0, 255) ||
        !validInteger(binding.channel, 1, 16) ||
        !validInteger(binding.cc, 0, 127) ||
        !validEffectIds.has(binding.effectId)) {
      return { ok: false, reason: "The saved MIDI bindings contain an invalid target or control." };
    }
    const source = sourceKey(binding);
    if (targets.has(binding.effectId) || sources.has(source)) {
      return { ok: false, reason: "The saved MIDI bindings contain a duplicate target or control." };
    }
    targets.add(binding.effectId);
    sources.add(source);
  }
  return { ok: true, bindings: normalizeBindings(document.bindings) };
}

export function decodeMidiExpressionBindings(raw, validTargetIds) {
  if (typeof raw !== "string" || raw.length > MAX_MIDI_EXPRESSION_DOCUMENT_BYTES) {
    return { ok: false, reason: "The saved continuous MIDI bindings are too large or unreadable." };
  }
  let document;
  try {
    document = JSON.parse(raw);
  } catch {
    return { ok: false, reason: "The saved continuous MIDI bindings are not valid JSON." };
  }
  if (!exactKeys(document, ["version", "bindings"]) || document.version !== 1 ||
      !Array.isArray(document.bindings) ||
      document.bindings.length > MAX_MIDI_EXPRESSION_BINDINGS) {
    return { ok: false, reason: "The saved continuous MIDI bindings use an unsupported format." };
  }
  const targets = new Set();
  const sources = new Set();
  for (const binding of document.bindings) {
    if (!exactKeys(binding, ["targetId", "channel", "cc"]) ||
        typeof binding.targetId !== "string" || !validTargetIds.has(binding.targetId) ||
        !validInteger(binding.channel, 1, 16) ||
        !validInteger(binding.cc, 0, 127)) {
      return { ok: false, reason: "The saved continuous MIDI bindings contain an invalid target or control." };
    }
    const source = sourceKey(binding);
    if (targets.has(binding.targetId) || sources.has(source)) {
      return { ok: false, reason: "The saved continuous MIDI bindings contain a duplicate target or control." };
    }
    targets.add(binding.targetId);
    sources.add(source);
  }
  return { ok: true, bindings: normalizeExpressionBindings(document.bindings) };
}

export function decodeMidiProgramBindings(raw) {
  if (typeof raw !== "string" || raw.length > MAX_MIDI_PROGRAM_DOCUMENT_BYTES) {
    return { ok: false, reason: "The saved MIDI preset bindings are too large or unreadable." };
  }
  let document;
  try {
    document = JSON.parse(raw);
  } catch {
    return { ok: false, reason: "The saved MIDI preset bindings are not valid JSON." };
  }
  if (!exactKeys(document, ["version", "bindings"]) || document.version !== 1 ||
      !Array.isArray(document.bindings) ||
      document.bindings.length > MAX_MIDI_PROGRAM_BINDINGS) {
    return { ok: false, reason: "The saved MIDI preset bindings use an unsupported format." };
  }
  const targets = new Set();
  const sources = new Set();
  for (const binding of document.bindings) {
    if (!exactKeys(binding, ["presetId", "channel", "program"]) ||
        !validPresetId(binding.presetId) ||
        !validInteger(binding.channel, 1, 16) ||
        !validInteger(binding.program, 0, 127)) {
      return { ok: false, reason: "The saved MIDI preset bindings contain an invalid target or control." };
    }
    const source = programSourceKey(binding);
    if (targets.has(binding.presetId) || sources.has(source)) {
      return { ok: false, reason: "The saved MIDI preset bindings contain a duplicate preset or control." };
    }
    targets.add(binding.presetId);
    sources.add(source);
  }
  return { ok: true, bindings: normalizeProgramBindings(document.bindings) };
}

export class BrowserMidiController {
  constructor({
    requestMIDIAccess = (options) => globalThis.navigator?.requestMIDIAccess?.(options),
    storage = null,
    getEffectIds = () => [],
    getExpressionTargetIds = () => [],
    onToggle = () => {},
    onExpression = () => {},
    onRecall = () => {},
    onStatus = () => {},
    onPortsChanged = () => {},
    onBindingsChanged = () => {},
    onExpressionBindingsChanged = () => {},
    onProgramBindingsChanged = () => {},
  } = {}) {
    this.requestMIDIAccess = requestMIDIAccess;
    this.storage = storage;
    this.getEffectIds = getEffectIds;
    this.getExpressionTargetIds = getExpressionTargetIds;
    this.onToggle = onToggle;
    this.onExpression = onExpression;
    this.onRecall = onRecall;
    this.onStatus = onStatus;
    this.onPortsChanged = onPortsChanged;
    this.onBindingsChanged = onBindingsChanged;
    this.onExpressionBindingsChanged = onExpressionBindingsChanged;
    this.onProgramBindingsChanged = onProgramBindingsChanged;
    this.access = null;
    this.activeInput = null;
    this.learningEffectId = null;
    this.learningExpressionTargetId = null;
    this.learningProgramPresetId = null;
    this.bindings = [];
    this.expressionBindings = [];
    this.programBindings = [];
    this.ccEdges = new Uint8Array(16 * 128);
    this.inputGeneration = 0;
    this.connecting = false;
    this.storageReady = Boolean(storage && typeof storage.getItem === "function" &&
      typeof storage.setItem === "function");
    this.expressionStorageReady = this.storageReady;
    this.programStorageReady = this.storageReady;
    this.storageError = "";
    this.expressionStorageError = "";
    this.programStorageError = "";

    if (this.storageReady) {
      try {
        const raw = storage.getItem(MIDI_BINDING_STORAGE_KEY);
        if (raw !== null) {
          const decoded = decodeMidiBindings(raw, new Set(getEffectIds()));
          if (decoded.ok) {
            this.bindings = decoded.bindings;
          } else {
            this.storageReady = false;
            this.storageError = decoded.reason;
          }
        }
      } catch {
        this.storageReady = false;
        this.storageError = "Browser storage is unavailable; MIDI bindings were not loaded.";
      }
    } else {
      this.storageError = "Browser storage is unavailable; MIDI bindings cannot be saved.";
    }

    if (this.expressionStorageReady) {
      try {
        const raw = storage.getItem(MIDI_EXPRESSION_BINDING_STORAGE_KEY);
        if (raw !== null) {
          const decoded = decodeMidiExpressionBindings(
            raw, new Set(getExpressionTargetIds()),
          );
          if (decoded.ok && !decoded.bindings.some((expression) =>
            this.bindings.some((toggle) => sourceKey(toggle) === sourceKey(expression)))) {
            this.expressionBindings = decoded.bindings;
          } else {
            this.expressionStorageReady = false;
            this.expressionStorageError = decoded.ok
              ? "Saved MIDI toggle and continuous bindings share a channel and CC."
              : decoded.reason;
          }
        }
      } catch {
        this.expressionStorageReady = false;
        this.expressionStorageError = "Browser storage is unavailable; continuous MIDI bindings were not loaded.";
      }
    } else {
      this.expressionStorageError = "Browser storage is unavailable; continuous MIDI bindings cannot be saved.";
    }

    if (this.programStorageReady) {
      try {
        const raw = storage.getItem(MIDI_PROGRAM_BINDING_STORAGE_KEY);
        if (raw !== null) {
          const decoded = decodeMidiProgramBindings(raw);
          if (decoded.ok) {
            this.programBindings = decoded.bindings;
          } else {
            this.programStorageReady = false;
            this.programStorageError = decoded.reason;
          }
        }
      } catch {
        this.programStorageReady = false;
        this.programStorageError = "Browser storage is unavailable; MIDI preset bindings were not loaded.";
      }
    } else {
      this.programStorageError = "Browser storage is unavailable; MIDI preset bindings cannot be saved.";
    }
  }

  get inputs() {
    if (!this.access?.inputs) return [];
    const values = typeof this.access.inputs.values === "function"
      ? this.access.inputs.values()
      : this.access.inputs;
    return [...values].filter((port) => port && typeof port.id === "string" &&
      port.type === "input" && port.state !== "disconnected");
  }

  inputOptions() {
    return this.inputs.map((port) => ({
      id: port.id,
      label: [port.name, port.manufacturer].filter((value) =>
        typeof value === "string" && value.trim().length > 0).join(" · ") || "MIDI input",
    }));
  }

  async connect() {
    if (this.access) {
      this.publishPorts();
      this.onStatus("MIDI is already connected. Select an input or disconnect first.", "info");
      return true;
    }
    if (this.connecting) return false;
    if (typeof this.requestMIDIAccess !== "function") {
      this.onStatus("Web MIDI is unavailable in this browser or page context.", "error");
      return false;
    }
    this.connecting = true;
    this.onStatus("Requesting MIDI input permission…", "info");
    try {
      const access = await this.requestMIDIAccess({ sysex: false });
      if (!access || !access.inputs) throw new Error("No MIDI input list was returned.");
      this.access = access;
      access.onstatechange = (event) => this.handleStateChange(event);
      this.ccEdges.fill(0);
      this.publishPorts();
      if (this.storageError) {
        this.onStatus(this.storageError, "error");
      } else if (this.expressionStorageError) {
        this.onStatus(this.expressionStorageError, "error");
      } else if (this.programStorageError) {
        this.onStatus(this.programStorageError, "error");
      } else if (this.inputs.length === 0) {
        this.onStatus("MIDI permission granted. Connect an input device, then select it here.", "info");
      } else {
        this.onStatus("MIDI permission granted. Select an input to continue.", "info");
      }
      return true;
    } catch (error) {
      const message = error?.name === "NotAllowedError"
        ? "MIDI permission was denied. You can retry with Connect MIDI."
        : "MIDI access could not be opened in this browser or page context.";
      this.onStatus(message, "error");
      return false;
    } finally {
      this.connecting = false;
    }
  }

  publishPorts() {
    const ports = this.inputOptions();
    const selectedId = this.activeInput?.id ?? "";
    this.onPortsChanged(ports, selectedId);
    return ports;
  }

  handleStateChange(event) {
    const port = event?.port;
    if (port && this.activeInput?.id === port.id && port.state === "disconnected") {
      this.detachInput();
      this.onStatus("The selected MIDI input disconnected. Audio playback is unchanged.", "info");
    }
    this.publishPorts();
  }

  async selectInput(id) {
    const selected = this.inputs.find((port) => port.id === id);
    if (!selected) {
      this.detachInput();
      this.onStatus("Choose an available MIDI input.", "error");
      return false;
    }
    this.detachInput();
    const generation = ++this.inputGeneration;
    try {
      if (typeof selected.open === "function") await selected.open();
      if (generation !== this.inputGeneration || selected.state === "disconnected") {
        if (typeof selected.close === "function") await selected.close();
        return false;
      }
      selected.onmidimessage = (event) => this.handleMessage(event?.data);
      this.activeInput = selected;
      this.ccEdges.fill(0);
      this.publishPorts();
      this.onStatus(`Listening to ${this.inputOptions().find((port) => port.id === id)?.label ?? "MIDI input"}.`, "info");
      return true;
    } catch {
      selected.onmidimessage = null;
      this.onStatus("The selected MIDI input could not be opened.", "error");
      return false;
    }
  }

  detachInput() {
    this.inputGeneration += 1;
    const previous = this.activeInput;
    this.activeInput = null;
    if (previous) {
      previous.onmidimessage = null;
      if (typeof previous.close === "function") Promise.resolve(previous.close()).catch(() => {});
    }
    this.learningEffectId = null;
    this.learningExpressionTargetId = null;
    this.learningProgramPresetId = null;
    this.ccEdges.fill(0);
  }

  disconnect() {
    this.detachInput();
    if (this.access) this.access.onstatechange = null;
    this.access = null;
    this.publishPorts();
    this.onStatus("MIDI disconnected. Audio playback is unchanged.", "info");
  }

  beginLearn(effectId) {
    if (!this.storageReady) {
      this.onStatus(this.storageError || "MIDI bindings cannot be saved.", "error");
      return false;
    }
    if (!this.activeInput || !new Set(this.getEffectIds()).has(effectId)) {
      this.onStatus("Select an available MIDI input and effect before learning.", "error");
      return false;
    }
    this.learningEffectId = effectId;
    this.learningExpressionTargetId = null;
    this.learningProgramPresetId = null;
    this.onStatus("Waiting for one Control Change message. Preset and audio playback stay unchanged.", "info");
    return true;
  }

  beginLearnExpression(targetId) {
    if (!this.expressionStorageReady) {
      this.onStatus(this.expressionStorageError || "Continuous MIDI bindings cannot be saved.", "error");
      return false;
    }
    if (!this.activeInput || !new Set(this.getExpressionTargetIds()).has(targetId)) {
      this.onStatus("Select an available MIDI input and continuous parameter before learning.", "error");
      return false;
    }
    this.learningEffectId = null;
    this.learningExpressionTargetId = targetId;
    this.learningProgramPresetId = null;
    this.onStatus("Waiting for one Control Change message for the selected continuous parameter.", "info");
    return true;
  }

  beginLearnProgram(presetId) {
    if (!this.programStorageReady) {
      this.onStatus(this.programStorageError || "MIDI preset bindings cannot be saved.", "error");
      return false;
    }
    if (!this.activeInput || !validPresetId(presetId)) {
      this.onStatus("Select an available MIDI input and saved preset before learning.", "error");
      return false;
    }
    this.learningEffectId = null;
    this.learningExpressionTargetId = null;
    this.learningProgramPresetId = presetId;
    this.onStatus("Waiting for one Program Change message. Audio playback stays unchanged until recall.", "info");
    return true;
  }

  cancelLearn() {
    this.learningEffectId = null;
    this.learningExpressionTargetId = null;
    this.learningProgramPresetId = null;
    this.onStatus(this.activeInput ? "MIDI Learn cancelled." : "MIDI Learn cancelled; no input is selected.", "info");
  }

  handleMessage(data) {
    if (!data || data.length < 2) return;
    const status = data[0];
    const number = data[1];
    if (!validInteger(status, 0, 255) || !validInteger(number, 0, 127)) return;
    const messageType = status & 0xf0;
    const channel = (status & 0x0f) + 1;

    if (messageType === 0xc0) {
      if (this.learningProgramPresetId !== null) {
        this.assignLearnedProgram(this.learningProgramPresetId, channel, number);
        return;
      }
      const binding = this.programBindings.find((item) =>
        item.channel === channel && item.program === number);
      if (binding) this.onRecall(binding.presetId);
      return;
    }
    if (messageType !== 0xb0 || data.length < 3) return;
    const value = data[2];
    if (!validInteger(value, 0, 127)) return;

    if (this.learningExpressionTargetId !== null) {
      this.assignLearnedExpression(this.learningExpressionTargetId, channel, number);
      return;
    }
    if (this.learningEffectId !== null) {
      this.assignLearnedControl(this.learningEffectId, channel, number);
      return;
    }

    const expression = this.expressionBindings.find((item) =>
      item.channel === channel && item.cc === number);
    if (expression) {
      this.onExpression(expression.targetId, value / 127);
      return;
    }

    const edgeIndex = (channel - 1) * 128 + number;
    const high = value >= 64;
    const rising = high && this.ccEdges[edgeIndex] === 0;
    this.ccEdges[edgeIndex] = high ? 1 : 0;
    if (!rising) return;
    const binding = this.bindings.find((item) =>
      item.channel === channel && item.cc === number);
    if (binding) this.onToggle(binding.effectId);
  }

  assignLearnedControl(effectId, channel, cc) {
    const next = this.bindings.filter((binding) => binding.effectId !== effectId);
    if (next.some((binding) => binding.channel === channel && binding.cc === cc)) {
      this.onStatus("That channel and CC are already assigned. The current mapping was kept.", "error");
      return false;
    }
    if (this.expressionBindings.some((binding) =>
      binding.channel === channel && binding.cc === cc)) {
      this.onStatus("That channel and CC are already assigned as a continuous control.", "error");
      return false;
    }
    next.push({ effectId, channel, cc });
    if (next.length > MAX_MIDI_PEDAL_BINDINGS) {
      this.onStatus("The browser MIDI binding limit has been reached.", "error");
      return false;
    }
    const bindings = normalizeBindings(next);
    const document = JSON.stringify({ version: 1, bindings });
    if (document.length > MAX_MIDI_BINDING_DOCUMENT_BYTES) {
      this.onStatus("The MIDI binding document exceeds its storage limit.", "error");
      return false;
    }
    try {
      this.storage.setItem(MIDI_BINDING_STORAGE_KEY, document);
    } catch {
      this.onStatus("MIDI bindings could not be saved; the active mapping was kept.", "error");
      return false;
    }
    this.bindings = bindings;
    this.learningEffectId = null;
    this.learningExpressionTargetId = null;
    this.ccEdges.fill(0);
    this.onBindingsChanged(this.bindings);
    this.onStatus(`Saved MIDI Ch ${channel} CC ${cc} for the selected effect.`, "success");
    return true;
  }

  assignLearnedExpression(targetId, channel, cc) {
    const next = this.expressionBindings.filter((binding) => binding.targetId !== targetId);
    if (next.some((binding) => binding.channel === channel && binding.cc === cc)) {
      this.onStatus("That channel and CC are already assigned. The current continuous mapping was kept.", "error");
      return false;
    }
    if (this.bindings.some((binding) => binding.channel === channel && binding.cc === cc)) {
      this.onStatus("That channel and CC are already assigned to an effect toggle.", "error");
      return false;
    }
    next.push({ targetId, channel, cc });
    if (next.length > MAX_MIDI_EXPRESSION_BINDINGS) {
      this.onStatus("The browser continuous MIDI binding limit has been reached.", "error");
      return false;
    }
    const bindings = normalizeExpressionBindings(next);
    const document = JSON.stringify({ version: 1, bindings });
    if (document.length > MAX_MIDI_EXPRESSION_DOCUMENT_BYTES) {
      this.onStatus("The continuous MIDI binding document exceeds its storage limit.", "error");
      return false;
    }
    try {
      this.storage.setItem(MIDI_EXPRESSION_BINDING_STORAGE_KEY, document);
    } catch {
      this.onStatus("Continuous MIDI bindings could not be saved; the active mapping was kept.", "error");
      return false;
    }
    this.expressionBindings = bindings;
    this.learningExpressionTargetId = null;
    this.ccEdges.fill(0);
    this.onExpressionBindingsChanged(this.expressionBindings);
    this.onStatus(`Saved continuous MIDI Ch ${channel} CC ${cc} for the selected parameter.`, "success");
    return true;
  }

  assignLearnedProgram(presetId, channel, program) {
    const next = this.programBindings.filter((binding) => binding.presetId !== presetId);
    if (next.some((binding) => binding.channel === channel && binding.program === program)) {
      this.onStatus("That channel and Program Change are already assigned to another preset. The current mapping was kept.", "error");
      return false;
    }
    next.push({ presetId, channel, program });
    if (next.length > MAX_MIDI_PROGRAM_BINDINGS) {
      this.onStatus("The browser MIDI preset-binding limit has been reached.", "error");
      return false;
    }
    const bindings = normalizeProgramBindings(next);
    const document = JSON.stringify({ version: 1, bindings });
    if (document.length > MAX_MIDI_PROGRAM_DOCUMENT_BYTES) {
      this.onStatus("The MIDI preset-binding document exceeds its storage limit.", "error");
      return false;
    }
    try {
      this.storage.setItem(MIDI_PROGRAM_BINDING_STORAGE_KEY, document);
    } catch {
      this.onStatus("MIDI preset bindings could not be saved; the active mapping was kept.", "error");
      return false;
    }
    this.programBindings = bindings;
    this.learningProgramPresetId = null;
    this.onProgramBindingsChanged(this.programBindings);
    this.onStatus(`Saved MIDI Ch ${channel} Program ${program} for the selected preset.`, "success");
    return true;
  }

  removeBinding(effectId) {
    if (!this.storageReady) {
      this.onStatus(this.storageError || "MIDI bindings cannot be saved.", "error");
      return false;
    }
    const bindings = this.bindings.filter((binding) => binding.effectId !== effectId);
    if (bindings.length === this.bindings.length) return true;
    try {
      this.storage.setItem(MIDI_BINDING_STORAGE_KEY, JSON.stringify({ version: 1, bindings }));
    } catch {
      this.onStatus("MIDI bindings could not be saved; the active mapping was kept.", "error");
      return false;
    }
    this.bindings = bindings;
    this.ccEdges.fill(0);
    this.onBindingsChanged(this.bindings);
    this.onStatus("MIDI assignment removed.", "success");
    return true;
  }

  removeExpressionBinding(targetId) {
    if (!this.expressionStorageReady) {
      this.onStatus(this.expressionStorageError || "Continuous MIDI bindings cannot be saved.", "error");
      return false;
    }
    const bindings = this.expressionBindings.filter((binding) => binding.targetId !== targetId);
    if (bindings.length === this.expressionBindings.length) return true;
    try {
      this.storage.setItem(MIDI_EXPRESSION_BINDING_STORAGE_KEY,
        JSON.stringify({ version: 1, bindings }));
    } catch {
      this.onStatus("Continuous MIDI bindings could not be saved; the active mapping was kept.", "error");
      return false;
    }
    this.expressionBindings = bindings;
    this.ccEdges.fill(0);
    this.onExpressionBindingsChanged(this.expressionBindings);
    this.onStatus("Continuous MIDI assignment removed.", "success");
    return true;
  }

  removeProgramBinding(presetId) {
    if (!this.programStorageReady) {
      this.onStatus(this.programStorageError || "MIDI preset bindings cannot be saved.", "error");
      return false;
    }
    const bindings = this.programBindings.filter((binding) => binding.presetId !== presetId);
    if (bindings.length === this.programBindings.length) return true;
    try {
      this.storage.setItem(MIDI_PROGRAM_BINDING_STORAGE_KEY, JSON.stringify({ version: 1, bindings }));
    } catch {
      this.onStatus("MIDI preset bindings could not be saved; the active mapping was kept.", "error");
      return false;
    }
    this.programBindings = bindings;
    this.onProgramBindingsChanged(this.programBindings);
    this.onStatus("MIDI preset assignment removed.", "success");
    return true;
  }
}
