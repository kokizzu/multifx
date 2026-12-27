// Recheck after the asynchronous read. Edits may arrive while the file loads.
export async function importPresetCopy({
  file, parse, isDirty, source, confirmDiscard, cancel, stage,
}) {
  const preset = parse(await file.text());
  if (isDirty()) {
    if (source === "midi") return cancel("preset.replace.midiSkipped");
    if (confirmDiscard() !== true) return cancel("preset.replace.cancelled");
  }
  stage(preset);
}
