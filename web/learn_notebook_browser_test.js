const result = document.querySelector("#browser-test-result");

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function waitFor(predicate, message) {
  for (let attempt = 0; attempt < 80; attempt += 1) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 25));
  }
  throw new Error(message);
}

async function run() {
  try {
    const { MAX_NOTEBOOK_ENTRIES, parseNotebookJson, parseTimestamp,
      serializeNotebook, validateLessonUrl } = await import("./learn_notebook.js");
    const root = document.querySelector("#learn-notebook");
    const stored = () => {
      const value = localStorage.getItem("multifx.learn-notebook.v1");
      return value === null ? null : JSON.parse(value);
    };
    const setValue = (selector, value) => {
      const control = root.querySelector(selector);
      assert(control, `Missing control ${selector}.`);
      control.value = value;
      control.dispatchEvent(new Event("input", { bubbles: true }));
    };
    const click = (selector) => {
      const button = root.querySelector(selector);
      assert(button, `Missing button ${selector}.`);
      button.click();
    };

    assert(root.querySelector("h2")?.textContent === "Lesson notebook",
      "The production notebook should mount its accessible heading.");
    assert(stored() === null, "Mounting an empty notebook must not write storage.");
    assert(window.__learnNotebookAudioContextCreates === 0,
      "The notebook must not create an audio context.");
    assert(window.__learnNotebookFetchCalls === 0 &&
      window.__learnNotebookOpenCalls.length === 0,
      "The notebook must not make network requests or open lesson pages automatically.");

    const controls = [...root.querySelectorAll("input, select, textarea")];
    assert(controls.length >= 10 && controls.every((control) => control.labels?.length),
      "Every form control must have an associated accessible label.");
    assert(root.querySelector("#learn-status")?.getAttribute("role") === "status",
      "Notebook changes must be announced through a status region.");

    click("#learn-new-entry");
    setValue("#learn-song-title", "Bad <img src=x onerror=alert(1)>");
    setValue("#learn-artist", "Example Artist");
    setValue("#learn-lesson-url", "https://lessons.example.invalid/guitar");
    setValue("#learn-progress", "in-progress");
    setValue("#learn-preset-label", "Clean boost rhythm");
    setValue("#learn-notes", "Personal note <svg onload=alert(1)>");
    setValue("#learn-part-title", "Chorus");
    setValue("#learn-part-time", "1:23");
    setValue("#learn-part-note", "Watch the bend <script>alert(1)</script>");
    click("#learn-add-part");
    assert(root.querySelectorAll("#learn-edit-parts li").length === 1,
      "A user-entered part and timestamp should be added to the draft.");
    click("#learn-save-entry");

    let notebook = stored();
    assert(notebook?.entries?.length === 1,
      "Saving a user-entered entry should persist locally.");
    assert(notebook.entries[0].parts[0].timestampSeconds === 83 &&
      notebook.entries[0].parts[0].label === "Chorus",
      "Part timestamps should be parsed into bounded seconds.");
    assert(root.querySelectorAll("img, svg, script").length === 0,
      "User content must render as text rather than executable markup.");
    assert(root.querySelector("#learn-entry-list")?.textContent.includes("<img src=x"),
      "The notebook should preserve and display user-entered text literally.");
    assert(window.__learnNotebookAudioContextCreates === 0 &&
      window.__learnNotebookFetchCalls === 0 && window.__learnNotebookOpenCalls.length === 0,
      "Creating a notebook entry must not start DSP or contact/open a lesson URL.");

    setValue("#learn-search", "Clean boost rhythm");
    assert(root.querySelectorAll("#learn-entry-list li[data-entry-id]").length === 1,
      "Search should include the optional preset label.");
    setValue("#learn-search", "not found");
    assert(root.querySelectorAll("#learn-entry-list li[data-entry-id]").length === 0,
      "Search should filter entries that do not match.");
    setValue("#learn-search", "");
    root.querySelector("[data-action='favorite']").click();
    const favorites = root.querySelector("#learn-favorites-only");
    favorites.checked = true;
    favorites.dispatchEvent(new Event("change", { bubbles: true }));
    assert(root.querySelectorAll("#learn-entry-list li[data-entry-id]").length === 1,
      "Favorite filtering should include the saved favorite.");
    notebook = stored();

    const openButton = root.querySelector("[data-action='open-lesson']");
    assert(openButton, "An external lesson URL should have a user-operated open button.");
    openButton.click();
    assert(window.__learnNotebookOpenCalls.length === 1 &&
      window.__learnNotebookOpenCalls[0][0] === "https://lessons.example.invalid/guitar" &&
      window.__learnNotebookOpenCalls[0][1] === "_blank" &&
      window.__learnNotebookOpenCalls[0][2].includes("noopener"),
      "Only an explicit click should open a safe lesson URL in an isolated tab.");
    assert(window.__learnNotebookFetchCalls === 0,
      "Opening a link by explicit user action must not be replaced by a background fetch.");

    assert(parseTimestamp("") === null && parseTimestamp("1:23") === 83 &&
      parseTimestamp("1:02:03") === 3723,
      "Optional, minute, and hour timestamp formats should parse correctly.");
    for (const timestamp of ["1:60", "10:00:01", "-1:00", "1:2:3"]) {
      let rejected = false;
      try { parseTimestamp(timestamp); } catch { rejected = true; }
      assert(rejected, `Timestamp ${JSON.stringify(timestamp)} should be rejected.`);
    }
    for (const url of ["javascript:alert(1)", "data:text/html,hi",
      "https://user:pass@example.com/lesson", "file:///etc/passwd"]) {
      let rejected = false;
      try { validateLessonUrl(url); } catch { rejected = true; }
      assert(rejected, `Unsafe lesson URL ${JSON.stringify(url)} should be rejected.`);
    }
    assert(validateLessonUrl("") === "", "An empty external lesson URL should be allowed.");
    let oversizedRejected = false;
    try { parseNotebookJson(" ".repeat(512 * 1024 + 1)); } catch { oversizedRejected = true; }
    assert(oversizedRejected, "Imports above 512 KiB should be rejected before JSON parsing.");

    let exportedBlob = null;
    let exportDownload = "";
    const originalCreateObjectUrl = URL.createObjectURL.bind(URL);
    const originalAnchorClick = HTMLAnchorElement.prototype.click;
    URL.createObjectURL = (blob) => {
      exportedBlob = blob;
      return "blob:learn-notebook-test";
    };
    HTMLAnchorElement.prototype.click = function () {
      exportDownload = this.download;
    };
    click("#learn-export");
    assert(exportedBlob?.type === "application/json" &&
      exportDownload === "multifx-learn-notebook.json",
      "Export should create a local JSON download with a fixed safe filename.");
    assert(JSON.stringify(parseNotebookJson(await exportedBlob.text()).entries) ===
      JSON.stringify(notebook.entries), "Exported JSON should round-trip the validated notebook.");
    URL.createObjectURL = originalCreateObjectUrl;
    HTMLAnchorElement.prototype.click = originalAnchorClick;

    const fileInput = root.querySelector("#learn-import-file");
    const chooseFile = (file) => {
      const transfer = new DataTransfer();
      transfer.items.add(file);
      fileInput.files = transfer.files;
      fileInput.dispatchEvent(new Event("change", { bubbles: true }));
      click("#learn-validate-import");
    };
    chooseFile(new File([JSON.stringify({ format: "multifx.learn-notebook",
      schemaVersion: 99, entries: [] })], "bad.json", { type: "application/json" }));
    await waitFor(() => root.querySelector("#learn-import-preview").dataset.state === "error",
      "An invalid import should finish validation.");
    assert(JSON.stringify(stored()) === JSON.stringify(notebook),
      "An unsupported import must be rejected without changing local storage.");

    const imported = {
      format: "multifx.learn-notebook",
      schemaVersion: 1,
      entries: [{
        id: "imported-lesson-1",
        song: "Imported Song",
        artist: "Imported Artist",
        lessonUrl: "https://lessons.example.invalid/imported",
        parts: [{ label: "Verse", timestampSeconds: 30, note: "Start softly" }],
        notes: "Imported only after review",
        favorite: false,
        progress: "planned",
        presetLabel: "Clean default",
      }],
    };
    for (const invalid of [
      { ...imported, unsupported: true },
      { ...imported, entries: [{ ...imported.entries[0], unsupported: true }] },
      { ...imported, entries: Array.from({ length: MAX_NOTEBOOK_ENTRIES + 1 }, (_, index) =>
        ({ ...imported.entries[0], id: `bounded-${index}` })) },
    ]) {
      let rejected = false;
      try { parseNotebookJson(JSON.stringify(invalid)); } catch { rejected = true; }
      assert(rejected, "Imports with extra fields or more than 200 entries should be rejected.");
    }
    chooseFile(new File([JSON.stringify(imported)], "notebook.json", { type: "application/json" }));
    await waitFor(() => root.querySelector("#learn-import-preview").dataset.state === "valid",
      "A valid import should finish validation.");
    assert(JSON.stringify(stored()) === JSON.stringify(notebook) &&
      !root.querySelector("#learn-apply-import").disabled,
      "A valid import should be previewed without changing storage.");
    let confirmation = false;
    window.confirm = () => confirmation;
    click("#learn-apply-import");
    assert(JSON.stringify(stored()) === JSON.stringify(notebook),
      "Canceling notebook replacement should leave saved entries unchanged.");
    confirmation = true;
    click("#learn-apply-import");
    notebook = stored();
    assert(notebook.entries.length === 1 && notebook.entries[0].id === "imported-lesson-1",
      "A confirmed import should replace the local notebook with validated records.");
    assert(window.__learnNotebookOpenCalls.length === 1,
      "Importing a lesson URL must not open it without another explicit click.");
    assert(serializeNotebook(notebook).length > 0 &&
      MAX_NOTEBOOK_ENTRIES > notebook.entries.length,
      "Export should serialize bounded data and the notebook has an explicit entry limit.");

    confirmation = false;
    click("[data-action='delete']");
    assert(stored().entries[0].id === "imported-lesson-1",
      "Canceling a delete should preserve the selected record.");
    confirmation = true;
    click("[data-action='delete']");
    assert(stored().entries.length === 0,
      "Confirming a delete should remove the selected local record.");
    const finalNotebook = stored();
    assert(finalNotebook.entries.length === 0,
      "The final stored notebook should remain empty after confirmed deletion.");

    const heading = document.querySelector("h2");
    assert(heading.id === "learn-title" &&
      root.querySelector("#learn-entry-list").getAttribute("aria-labelledby") === "learn-list-title",
      "The notebook list and panel should expose named headings to assistive technology.");
    root.querySelector("#learn-search").focus();
    const tabKey = new Promise((resolve) => {
      document.addEventListener("keyup", (event) => {
        if (event.key === "Tab") setTimeout(resolve, 0);
      }, { once: true });
    });
    result.dataset.status = "waiting-for-tab";
    await tabKey;
    assert(document.activeElement.id === "learn-favorites-only",
      "Keyboard Tab should move from search to the labeled favorites filter.");

    result.dataset.status = "passed";
    result.textContent = JSON.stringify({
      passed: true,
      entryCount: finalNotebook.entries.length,
      maxEntries: MAX_NOTEBOOK_ENTRIES,
      storedBytes: new TextEncoder().encode(JSON.stringify(finalNotebook)).length,
      maxImportBytes: 512 * 1024,
      partsAndTimestampVerified: true,
      searchAndFavoritesVerified: true,
      safeExplicitLinkVerified: true,
      importExportDeleteVerified: true,
      xssRenderedAsText: true,
      keyboardLabelFlowVerified: true,
      audioContextCreates: window.__learnNotebookAudioContextCreates,
      fetchCalls: window.__learnNotebookFetchCalls,
      openedPages: window.__learnNotebookOpenCalls.length,
      dspLoadPercent: 0,
    });
  } catch (error) {
    result.dataset.status = "failed";
    result.textContent = error?.stack || String(error);
  }
}

run();
