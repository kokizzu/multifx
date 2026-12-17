const moduleUrl = new URL("/build/web-nam-inspector/nam_inspector.mjs", self.location.origin);
const wasmDirectory = new URL("/build/web-nam-inspector/", self.location.origin);

const modulePromise = import(moduleUrl.href).then(({ default: createNamInspectorModule }) =>
  createNamInspectorModule({ locateFile: (path) => new URL(path, wasmDirectory).href }));

self.addEventListener("message", async (event) => {
  const { requestId, file } = event.data ?? {};
  if (!Number.isSafeInteger(requestId)) return;
  if (!file || !Number.isSafeInteger(file.size) || typeof file.arrayBuffer !== "function") {
    self.postMessage({ requestId, result: { ok: false, error: "The worker did not receive a readable local file." } });
    return;
  }
  if (!Number.isSafeInteger(file.size) || file.size <= 0 || file.size > 16 * 1024 * 1024) {
    self.postMessage({ requestId, result: { ok: false, error: "Local model file is empty or exceeds 16 MiB." } });
    return;
  }

  let module;
  let inputPointer = 0;
  let resultPointer = 0;
  try {
    const bytes = await file.arrayBuffer();
    if (bytes.byteLength !== file.size) {
      throw new Error("The selected file changed or could not be read completely.");
    }
    self.postMessage({ requestId, phase: "Local file read in worker" });
    self.postMessage({ requestId, phase: "Initializing bounded WebAssembly module" });
    module = await Promise.race([
      modulePromise,
      new Promise((_, reject) => setTimeout(
        () => reject(new Error("WebAssembly inspector initialization exceeded 8 seconds.")), 8000,
      )),
    ]);
    self.postMessage({ requestId, phase: "Inspector module ready" });
    const input = new Uint8Array(bytes);
    inputPointer = module._malloc(input.byteLength);
    if (!inputPointer) throw new Error("The bounded inspector ran out of memory.");
    module.HEAPU8.set(input, inputPointer);

    const started = performance.now();
    resultPointer = module._tf_nam_inspect(inputPointer, input.byteLength);
    const inspectMilliseconds = performance.now() - started;
    module._free(inputPointer);
    inputPointer = 0;
    if (!resultPointer) throw new Error("The inspector could not allocate its bounded result.");

    let result;
    try {
      result = JSON.parse(module.UTF8ToString(resultPointer));
    } finally {
      module._tf_nam_free_result(resultPointer);
      resultPointer = 0;
    }
    self.postMessage({
      requestId,
      result,
      inspectMilliseconds,
      wasmMemoryBytes: module.HEAPU8.buffer.byteLength,
    });
  } catch (error) {
    if (module && inputPointer) {
      module._free(inputPointer);
    }
    if (module && resultPointer) {
      module._tf_nam_free_result(resultPointer);
    }
    self.postMessage({
      requestId,
      result: { ok: false, error: error instanceof Error ? error.message : "Inspection failed." },
    });
  }
});
