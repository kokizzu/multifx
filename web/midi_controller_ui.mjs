import { BrowserMidiController } from "/web/midi_controller.mjs";
import { LIVE_LOCALE_CHANGE_EVENT } from "/web/live_localization.mjs";

const root = document.querySelector("[data-multifx-midi-controller]");
if (root) {
  const connectButton = root.querySelector("#midi-controller-connect");
  const disconnectButton = root.querySelector("#midi-controller-disconnect");
  const inputSelect = root.querySelector("#midi-controller-input");
  const effectSelect = root.querySelector("#midi-controller-effect");
  const expressionTargetSelect = root.querySelector("#midi-controller-expression-target");
  const presetSelect = root.querySelector("#midi-controller-preset");
  const learnButton = root.querySelector("#midi-controller-learn");
  const learnExpressionButton = root.querySelector("#midi-controller-learn-expression");
  const learnProgramButton = root.querySelector("#midi-controller-learn-program");
  const cancelButton = root.querySelector("#midi-controller-cancel-learn");
  const status = root.querySelector("#midi-controller-status");
  const bindingList = root.querySelector("#midi-controller-bindings");
  const expressionBindingList = root.querySelector("#midi-controller-expression-bindings");
  const programBindingList = root.querySelector("#midi-controller-program-bindings");
  const targets = Array.from(document.querySelectorAll("#effects-list .effect-row"))
    .map((row) => {
      const input = row.querySelector('input[type="checkbox"][data-effect]');
      const id = Number(input?.dataset.effect);
      const name = row.querySelector(".effect-name")?.textContent?.trim() ?? "";
      const category = row.querySelector(".effect-category-tag")?.textContent?.trim() ??
        row.dataset.category ?? "Effects";
      return input && Number.isInteger(id) && name ? { id, name, category } : null;
    })
    .filter(Boolean);
  const targetById = new Map(targets.map((target) => [target.id, target]));
  const directExpressionTargets = Array.from(document.querySelectorAll(
    "[data-multifx-midi-expression-target]",
  )).map((control) => ({
    id: control.dataset.multifxMidiExpressionTarget,
    labelEn: control.dataset.multifxMidiExpressionLabelEn ??
      control.dataset.multifxMidiExpressionLabel ?? control.id,
    labelId: control.dataset.multifxMidiExpressionLabelId ??
      control.dataset.multifxMidiExpressionLabelEn ??
      control.dataset.multifxMidiExpressionLabel ?? control.id,
    category: control.dataset.multifxMidiExpressionCategory ?? "Drive & fuzz",
    control,
    minimum: Number(control.min),
    maximum: Number(control.max),
    step: Number(control.step),
  })).filter((target) => typeof target.id === "string" && target.id.length > 0 &&
    target.control.type === "range" && Number.isFinite(target.minimum) &&
    Number.isFinite(target.maximum) && target.maximum > target.minimum &&
    Number.isFinite(target.step) && target.step > 0);
  const presetExpressionTargets = Array.from({ length: 64 }, (_, index) => {
    const number = index + 1;
    return {
      id: `expression.${number}`,
      labelEn: `Preset controller source ${number}`,
      labelId: `Sumber kontroler preset ${number}`,
      category: "Preset controller sources",
      control: null,
    };
  });
  const expressionTargets = [...directExpressionTargets, ...presetExpressionTargets];
  const expressionTargetById = new Map(
    expressionTargets.map((target) => [target.id, target]),
  );
  let presets = [];
  const groups = new Map();
  for (const target of targets) {
    let group = groups.get(target.category);
    if (!group) {
      group = document.createElement("optgroup");
      group.label = target.category;
      groups.set(target.category, group);
      effectSelect.append(group);
    }
    const option = document.createElement("option");
    option.value = String(target.id);
    option.textContent = target.name;
    group.append(option);
  }
  const renderExpressionTargets = (locale = document.documentElement.lang) => {
    const selectedId = expressionTargetSelect.value;
    const indonesian = String(locale).toLowerCase().startsWith("id");
    expressionTargetSelect.replaceChildren();
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = indonesian
      ? "Pilih parameter kontinu" : "Choose a continuous parameter";
    expressionTargetSelect.append(placeholder);
    const expressionGroups = new Map();
    for (const target of expressionTargets) {
      target.label = indonesian ? target.labelId : target.labelEn;
      let group = expressionGroups.get(target.category);
      if (!group) {
        group = document.createElement("optgroup");
        group.label = target.category === "Preset controller sources" && indonesian
          ? "Sumber kontroler preset" : target.category;
        expressionGroups.set(target.category, group);
        expressionTargetSelect.append(group);
      }
      const option = document.createElement("option");
      option.value = target.id;
      option.textContent = target.label;
      group.append(option);
    }
    expressionTargetSelect.value = expressionTargets.some((target) => target.id === selectedId)
      ? selectedId : "";
  };
  renderExpressionTargets();

  let storage = null;
  try {
    storage = globalThis.localStorage;
  } catch {
    storage = null;
  }

  const renderBindings = (bindings) => {
    bindingList.replaceChildren();
    for (const binding of bindings) {
      const target = targetById.get(binding.effectId);
      if (!target) continue;
      const item = document.createElement("li");
      const description = document.createElement("span");
      description.textContent = `Ch ${binding.channel} · CC ${binding.cc} → ${target.category}: ${target.name}`;
      const remove = document.createElement("button");
      remove.className = "button button-small";
      remove.type = "button";
      remove.textContent = "Remove";
      remove.setAttribute("aria-label", `Remove MIDI assignment for ${target.name}`);
      remove.addEventListener("click", () => controller.removeBinding(binding.effectId));
      item.append(description, remove);
      bindingList.append(item);
    }
  };

  const renderProgramBindings = (bindings) => {
    programBindingList.replaceChildren();
    for (const binding of bindings) {
      const preset = presets.find((item) => item.id === binding.presetId);
      const presetName = preset?.name ?? `Missing preset ${binding.presetId.slice(0, 8)}`;
      const item = document.createElement("li");
      const description = document.createElement("span");
      description.textContent = `Ch ${binding.channel} · Program ${binding.program} → ${presetName}`;
      const remove = document.createElement("button");
      remove.className = "button button-small";
      remove.type = "button";
      remove.textContent = "Remove";
      remove.setAttribute("aria-label", `Remove MIDI program assignment for ${presetName}`);
      remove.addEventListener("click", () => controller.removeProgramBinding(binding.presetId));
      item.append(description, remove);
      programBindingList.append(item);
    }
  };

  const renderExpressionBindings = (bindings) => {
    expressionBindingList.replaceChildren();
    for (const binding of bindings) {
      const target = expressionTargetById.get(binding.targetId);
      if (!target) continue;
      const item = document.createElement("li");
      const description = document.createElement("span");
      description.textContent = `Ch ${binding.channel} · CC ${binding.cc} → ${target.label}`;
      const remove = document.createElement("button");
      remove.className = "button button-small";
      remove.type = "button";
      remove.textContent = "Remove";
      remove.setAttribute("aria-label", `Remove continuous MIDI assignment for ${target.label}`);
      remove.addEventListener("click", () => controller.removeExpressionBinding(binding.targetId));
      item.append(description, remove);
      expressionBindingList.append(item);
    }
  };

  const renderPresets = (items) => {
    if (!Array.isArray(items)) return;
    const selectedId = presetSelect.value;
    presets = items.filter((item) => item && typeof item.id === "string" &&
      typeof item.name === "string" && item.name.length > 0);
    presetSelect.replaceChildren();
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = presets.length ? "Choose a saved local preset" : "No saved local presets";
    presetSelect.append(placeholder);
    for (const preset of presets) {
      const option = document.createElement("option");
      option.value = preset.id;
      option.textContent = preset.hasNamAsset ? `${preset.name} · NAM attached` : preset.name;
      presetSelect.append(option);
    }
    presetSelect.value = presets.some((item) => item.id === selectedId) ? selectedId : "";
    presetSelect.disabled = presets.length === 0;
    renderProgramBindings(controller.programBindings);
    updateButtons();
  };

  const updateButtons = () => {
    const connected = Boolean(controller?.activeInput);
    disconnectButton.disabled = !controller?.access;
    inputSelect.disabled = !controller?.access;
    learnButton.disabled = !connected;
    learnExpressionButton.disabled = !connected ||
      !controller?.expressionStorageReady || !expressionTargetSelect.value;
    learnProgramButton.disabled = !connected || !controller?.programStorageReady || !presetSelect.value;
    cancelButton.disabled = controller?.learningEffectId === null &&
      controller?.learningExpressionTargetId === null &&
      controller?.learningProgramPresetId === null;
  };

  const renderPorts = (ports, selectedId) => {
    inputSelect.replaceChildren();
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = ports.length ? "Choose a MIDI input" : "No MIDI inputs available";
    inputSelect.append(placeholder);
    for (const port of ports) {
      const option = document.createElement("option");
      option.value = port.id;
      option.textContent = port.label;
      inputSelect.append(option);
    }
    inputSelect.value = selectedId || "";
    updateButtons();
  };

  const controller = new BrowserMidiController({
    storage,
    getEffectIds: () => targets.map((target) => target.id),
    getExpressionTargetIds: () => expressionTargets.map((target) => target.id),
    onToggle: (effectId) => {
      const checkbox = document.querySelector(
        `#effects-list input[type="checkbox"][data-effect="${effectId}"]`,
      );
      if (checkbox && !checkbox.disabled) checkbox.click();
    },
    onExpression: (targetId, normalizedValue) => {
      const target = expressionTargetById.get(targetId);
      if (!target || !Number.isFinite(normalizedValue) ||
          normalizedValue < 0 || normalizedValue > 1) return;
      if (target.control === null) {
        window.dispatchEvent(new CustomEvent("multifx-midi-expression-source", {
          detail: { sourceId: targetId, normalizedValue },
        }));
        return;
      }
      const steps = Math.round(
        normalizedValue * (target.maximum - target.minimum) / target.step,
      );
      const value = target.minimum + steps * target.step;
      target.control.value = String(Number(value.toFixed(6)));
      target.control.dispatchEvent(new Event("input", { bubbles: true }));
    },
    onRecall: (presetId) => {
      window.dispatchEvent(new CustomEvent("multifx-midi-preset-recall", {
        detail: { presetId },
      }));
    },
    onStatus: (message, kind) => {
      status.textContent = message;
      status.dataset.state = kind;
      updateButtons();
    },
    onPortsChanged: renderPorts,
    onBindingsChanged: renderBindings,
    onExpressionBindingsChanged: renderExpressionBindings,
    onProgramBindingsChanged: renderProgramBindings,
  });
  renderBindings(controller.bindings);
  renderExpressionBindings(controller.expressionBindings);
  renderProgramBindings(controller.programBindings);
  if (controller.storageError) {
    status.textContent = controller.storageError;
    status.dataset.state = "error";
  } else if (controller.programStorageError) {
    status.textContent = controller.programStorageError;
    status.dataset.state = "error";
  }
  const localPresetSelect = document.querySelector("#preset-library-select");
  if (localPresetSelect) {
    renderPresets([...localPresetSelect.options]
      .filter((option) => option.value)
      .map((option) => ({ id: option.value, name: option.textContent.trim() })));
  }
  window.addEventListener("multifx-preset-library-changed", (event) => {
    renderPresets(event.detail?.presets);
  });
  updateButtons();
  window.addEventListener(LIVE_LOCALE_CHANGE_EVENT, (event) => {
    renderExpressionTargets(event.detail?.locale);
    renderExpressionBindings(controller.expressionBindings);
    updateButtons();
  });

  connectButton.addEventListener("click", () => { void controller.connect(); });
  disconnectButton.addEventListener("click", () => controller.disconnect());
  inputSelect.addEventListener("change", () => {
    if (inputSelect.value) void controller.selectInput(inputSelect.value);
    else controller.disconnect();
  });
  learnButton.addEventListener("click", () => {
    const effectId = Number(effectSelect.value);
    if (controller.beginLearn(effectId)) updateButtons();
  });
  learnExpressionButton.addEventListener("click", () => {
    if (controller.beginLearnExpression(expressionTargetSelect.value)) updateButtons();
  });
  learnProgramButton.addEventListener("click", () => {
    if (controller.beginLearnProgram(presetSelect.value)) updateButtons();
  });
  presetSelect.addEventListener("change", updateButtons);
  expressionTargetSelect.addEventListener("change", updateButtons);
  cancelButton.addEventListener("click", () => {
    controller.cancelLearn();
    updateButtons();
  });
  window.addEventListener("pagehide", () => controller.disconnect(), { once: true });
}
