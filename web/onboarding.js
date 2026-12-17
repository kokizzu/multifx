const preferenceKey = "multifx.firstRunAudioSetup.dismissed.v1";

const dialog = document.createElement("dialog");
dialog.id = "first-run-audio-setup";
dialog.className = "setup-dialog";
dialog.setAttribute("aria-labelledby", "first-run-audio-setup-title");
dialog.setAttribute("aria-describedby", "first-run-audio-setup-description");
dialog.innerHTML = `
  <p class="eyebrow">FIRST RUN · LOCAL AUDIO</p>
  <h2 id="first-run-audio-setup-title">Try an effect on a guitar recording</h2>
  <p id="first-run-audio-setup-description">
    This browser page plays a file you choose through the enabled effects. It does not ask for microphone access,
    and your audio stays in this browser; it is not uploaded.
  </p>
  <ol>
    <li>Choose a short guitar recording with <strong>Open an audio file</strong>.</li>
    <li>Enable an effect in the processor list, then press <strong>Play processed chain</strong>.</li>
    <li>Listen through your selected speakers or headphones. Check the browser tab and device output if it is quiet.</li>
  </ol>
  <p class="hint">Audio setup is only for listening. This guide does not change your file, effects, or audio device.</p>
  <div class="setup-dialog-actions">
    <button id="first-run-audio-setup-not-now" class="button" type="button">Not now</button>
    <button id="first-run-audio-setup-dismiss" class="button button-primary" type="button">Don’t show this again</button>
  </div>
`;

document.body.append(dialog);

let lastFocusedElement = null;
const notNowButton = dialog.querySelector("#first-run-audio-setup-not-now");
const dismissButton = dialog.querySelector("#first-run-audio-setup-dismiss");

function hasDismissed() {
  try {
    return window.localStorage.getItem(preferenceKey) === "1";
  } catch {
    return false;
  }
}

function openSetup() {
  if (dialog.open) return;
  lastFocusedElement = document.activeElement;
  dialog.showModal();
  notNowButton.focus();
}

function closeSetup() {
  if (dialog.open) dialog.close("later");
}

notNowButton.addEventListener("click", closeSetup);
dismissButton.addEventListener("click", () => {
  try {
    window.localStorage.setItem(preferenceKey, "1");
  } catch {
    // Private-browsing or storage restrictions should not block dismissing the guide.
  }
  closeSetup();
});

dialog.addEventListener("close", () => {
  if (lastFocusedElement instanceof HTMLElement && lastFocusedElement.isConnected) {
    lastFocusedElement.focus({ preventScroll: true });
  }
});

const isBrowserSelfTest = new URLSearchParams(window.location.search).has("selftest");
if (!isBrowserSelfTest && !hasDismissed()) openSetup();
