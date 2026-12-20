import { BrowserMidiController } from "/web/midi_controller.mjs";

const root = document.querySelector("[data-multifx-midi-controller]");
if (root) {
  const connectButton = root.querySelector("#midi-controller-connect");
  const disconnectButton = root.querySelector("#midi-controller-disconnect");
  const inputSelect = root.querySelector("#midi-controller-input");
  const effectSelect = root.querySelector("#midi-controller-effect");
  const learnButton = root.querySelector("#midi-controller-learn");
  const cancelButton = root.querySelector("#midi-controller-cancel-learn");
  const status = root.querySelector("#midi-controller-status");
  const bindingList = root.querySelector("#midi-controller-bindings");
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

  const updateButtons = () => {
    const connected = Boolean(controller?.activeInput);
    disconnectButton.disabled = !controller?.access;
    inputSelect.disabled = !controller?.access;
    learnButton.disabled = !connected;
    cancelButton.disabled = controller?.learningEffectId === null;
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
    onToggle: (effectId) => {
      const checkbox = document.querySelector(
        `#effects-list input[type="checkbox"][data-effect="${effectId}"]`,
      );
      if (checkbox && !checkbox.disabled) checkbox.click();
    },
    onStatus: (message, kind) => {
      status.textContent = message;
      status.dataset.state = kind;
      updateButtons();
    },
    onPortsChanged: renderPorts,
    onBindingsChanged: renderBindings,
  });
  renderBindings(controller.bindings);
  if (controller.storageError) {
    status.textContent = controller.storageError;
    status.dataset.state = "error";
  }
  updateButtons();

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
  cancelButton.addEventListener("click", () => {
    controller.cancelLearn();
    updateButtons();
  });
  window.addEventListener("pagehide", () => controller.disconnect(), { once: true });
}
