export const CHROMATIC_KEYS = Object.freeze([
  { value: 0, name: "C" },
  { value: 1, name: "C♯ / D♭" },
  { value: 2, name: "D" },
  { value: 3, name: "D♯ / E♭" },
  { value: 4, name: "E" },
  { value: 5, name: "F" },
  { value: 6, name: "F♯ / G♭" },
  { value: 7, name: "G" },
  { value: 8, name: "G♯ / A♭" },
  { value: 9, name: "A" },
  { value: 10, name: "A♯ / B♭" },
  { value: 11, name: "B" },
]);

export const JAM_SCALES = Object.freeze([
  { id: "major", name: "Major", intervals: [0, 2, 4, 5, 7, 9, 11] },
  { id: "natural-minor", name: "Natural minor", intervals: [0, 2, 3, 5, 7, 8, 10] },
  { id: "major-pentatonic", name: "Major pentatonic", intervals: [0, 2, 4, 7, 9] },
  { id: "minor-pentatonic", name: "Minor pentatonic", intervals: [0, 3, 5, 7, 10] },
  { id: "dorian", name: "Dorian", intervals: [0, 2, 3, 5, 7, 9, 10] },
  { id: "mixolydian", name: "Mixolydian", intervals: [0, 2, 4, 5, 7, 9, 10] },
  { id: "minor-blues", name: "Minor blues", intervals: [0, 3, 5, 6, 7, 10] },
]);

const NOTE_NAMES = Object.freeze([
  "C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B",
]);

const STANDARD_TUNING_6 = Object.freeze([
  { name: "E2", label: "Low E", midi: 40 },
  { name: "A2", label: "A", midi: 45 },
  { name: "D3", label: "D", midi: 50 },
  { name: "G3", label: "G", midi: 55 },
  { name: "B3", label: "B", midi: 59 },
  { name: "E4", label: "High E", midi: 64 },
]);

const STANDARD_TUNING_7 = Object.freeze([
  { name: "B1", label: "Low B", midi: 35 },
  ...STANDARD_TUNING_6,
]);

export function pitchClassForMidi(midiNote) {
  if (!Number.isInteger(midiNote)) {
    throw new TypeError("MIDI note must be an integer.");
  }
  return ((midiNote % 12) + 12) % 12;
}

export function scalePitchClasses(key, scaleId) {
  if (!Number.isInteger(key) || key < 0 || key > 11) {
    throw new RangeError("Key must be an integer from 0 (C) through 11 (B).");
  }
  const scale = JAM_SCALES.find((candidate) => candidate.id === scaleId);
  if (!scale) throw new RangeError(`Unknown scale: ${scaleId}`);
  return scale.intervals.map((interval) => (key + interval) % 12);
}

function addOptions(select, values, selectedValue) {
  const fragment = document.createDocumentFragment();
  for (const item of values) {
    const option = document.createElement("option");
    option.value = String(item.value ?? item.id);
    option.textContent = item.name;
    fragment.append(option);
  }
  select.replaceChildren(fragment);
  select.value = String(selectedValue);
}

function appendFretCell(row, string, fret, keyName, scaleName, pitchClasses, key) {
  const midiNote = string.midi + fret;
  const pitchClass = pitchClassForMidi(midiNote);
  const isRoot = pitchClass === key;
  const isScaleTone = pitchClasses.has(pitchClass);
  const cell = document.createElement("td");
  cell.className = "jam-fret-cell";
  cell.dataset.string = string.name;
  cell.dataset.fret = String(fret);
  cell.dataset.pitchClass = String(pitchClass);
  if (isRoot) cell.classList.add("is-root");
  else if (isScaleTone) cell.classList.add("is-scale-tone");
  const noteName = NOTE_NAMES[pitchClass];
  cell.setAttribute(
    "aria-label",
    `Fret ${fret}, ${string.label} ${string.name}, ${noteName}, `
      + `${isRoot ? "root" : isScaleTone ? "scale tone" : "not in scale"} `
      + `for ${keyName} ${scaleName}.`,
  );
  if (isScaleTone) {
    const marker = document.createElement("span");
    marker.className = "jam-note-marker";
    marker.setAttribute("aria-hidden", "true");
    marker.textContent = isRoot ? "●" : noteName;
    cell.append(marker);
  }
  row.append(cell);
}

function replaceFretboard(container, { key, keyName, scale, stringCount }) {
  const pitchClasses = new Set(scalePitchClasses(key, scale.id));
  const tuning = stringCount === 7 ? STANDARD_TUNING_7 : STANDARD_TUNING_6;
  const table = document.createElement("table");
  table.className = "jam-fretboard";
  const caption = document.createElement("caption");
  caption.className = "visually-hidden";
  caption.textContent = `${keyName} ${scale.name}, standard tuning, ${stringCount} strings, frets 0 through 24. Root notes are marked with a filled circle.`;
  table.append(caption);

  const head = document.createElement("thead");
  const headingRow = document.createElement("tr");
  const stringHeading = document.createElement("th");
  stringHeading.scope = "col";
  stringHeading.textContent = "String";
  headingRow.append(stringHeading);
  for (let fret = 0; fret <= 24; fret += 1) {
    const heading = document.createElement("th");
    heading.scope = "col";
    heading.textContent = String(fret);
    heading.dataset.fret = String(fret);
    headingRow.append(heading);
  }
  head.append(headingRow);
  table.append(head);

  const body = document.createElement("tbody");
  for (const string of tuning) {
    const row = document.createElement("tr");
    const label = document.createElement("th");
    label.scope = "row";
    label.textContent = `${string.label} · ${string.name}`;
    row.append(label);
    for (let fret = 0; fret <= 24; fret += 1) {
      appendFretCell(row, string, fret, keyName, scale.name, pitchClasses, key);
    }
    body.append(row);
  }
  table.append(body);
  container.replaceChildren(table);
}

export function mountJamFretboard(root) {
  const keySelect = root.querySelector("#jam-key");
  const scaleSelect = root.querySelector("#jam-scale");
  const stringSelect = root.querySelector("#jam-strings");
  const tableContainer = root.querySelector("#jam-fretboard-wrap");
  const summary = root.querySelector("#jam-fretboard-summary");
  if (!keySelect || !scaleSelect || !stringSelect || !tableContainer || !summary) {
    throw new Error("JAM fretboard UI requires key, scale, string, summary, and table controls.");
  }

  addOptions(keySelect, CHROMATIC_KEYS, 0);
  addOptions(scaleSelect, JAM_SCALES.map(({ id, name }) => ({ id, name })), "major");
  stringSelect.value = "6";

  const render = () => {
    const key = Number(keySelect.value);
    const keyName = CHROMATIC_KEYS[key]?.name;
    const scale = JAM_SCALES.find((candidate) => candidate.id === scaleSelect.value);
    const stringCount = Number(stringSelect.value);
    if (!keyName || !scale || ![6, 7].includes(stringCount)) {
      throw new Error("Invalid key, scale, or string count in JAM fretboard controls.");
    }
    replaceFretboard(tableContainer, { key, keyName, scale, stringCount });
    summary.textContent = `${keyName} ${scale.name} · standard tuning · ${stringCount} strings · frets 0–24`;
    tableContainer.setAttribute("aria-label", summary.textContent);
  };

  for (const select of [keySelect, scaleSelect, stringSelect]) {
    select.addEventListener("change", render);
  }
  tableContainer.setAttribute("role", "region");
  tableContainer.setAttribute("tabindex", "0");
  render();
  return Object.freeze({ render });
}
