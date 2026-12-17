window.__namAudioContextCreated = false;
window.__namDeviceRequestMade = false;
window.__namPersistentWriteMade = false;
window.__namChainChanged = false;

Object.defineProperty(window, "AudioContext", {
  configurable: true,
  get() {
    window.__namAudioContextCreated = true;
    throw new Error("The NAM metadata inspector must not create audio contexts.");
  },
});

const mediaDevices = navigator.mediaDevices;
if (mediaDevices) {
  mediaDevices.getUserMedia = () => {
    window.__namDeviceRequestMade = true;
    return Promise.reject(new Error("Device access is outside this browser test."));
  };
}

Storage.prototype.setItem = function () {
  window.__namPersistentWriteMade = true;
  throw new Error("The NAM metadata inspector must not persist model data.");
};
