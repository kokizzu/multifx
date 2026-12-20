#include "windows_midi_input.hpp"

#include "windows_midi_input_support.hpp"

#include <cstdint>

namespace tabletfx::audio::midi::windows_host {

InputDevice::~InputDevice() {
    (void)close();
}

UINT InputDevice::device_count() noexcept {
    return midiInGetNumDevs();
}

MMRESULT InputDevice::device_name(const UINT device_index,
                                  MIDIINCAPSW& capabilities) noexcept {
    capabilities = MIDIINCAPSW{};
    return midiInGetDevCapsW(static_cast<UINT_PTR>(device_index), &capabilities,
                             sizeof(capabilities));
}

bool InputDevice::open(const std::uint32_t device_index,
                       MidiControllerCore& controller,
                       std::string& error) {
    error.clear();
    if (handle_ != nullptr) {
        error = "a WinMM MIDI input is already open";
        return false;
    }
    if (device_index >= device_count()) {
        error = "selected WinMM MIDI input index is not available";
        return false;
    }

    controller_ = &controller;
    const MMRESULT opened = midiInOpen(
        &handle_, static_cast<UINT>(device_index),
        reinterpret_cast<DWORD_PTR>(&InputDevice::callback),
        reinterpret_cast<DWORD_PTR>(this), CALLBACK_FUNCTION);
    if (opened != MMSYSERR_NOERROR) {
        handle_ = nullptr;
        controller_ = nullptr;
        error = "midiInOpen failed with WinMM status " +
                std::to_string(static_cast<unsigned int>(opened));
        return false;
    }

    const MMRESULT started = midiInStart(handle_);
    if (started == MMSYSERR_NOERROR) return true;

    (void)midiInReset(handle_);
    const MMRESULT closed = midiInClose(handle_);
    if (closed == MMSYSERR_NOERROR) {
        handle_ = nullptr;
        controller_ = nullptr;
    }
    error = "midiInStart failed with WinMM status " +
            std::to_string(static_cast<unsigned int>(started));
    if (closed != MMSYSERR_NOERROR) {
        error += "; midiInClose failed with WinMM status " +
                 std::to_string(static_cast<unsigned int>(closed));
    }
    return false;
}

MMRESULT InputDevice::close() noexcept {
    if (handle_ == nullptr) return MMSYSERR_NOERROR;

    const MMRESULT stopped = midiInStop(handle_);
    const MMRESULT reset = midiInReset(handle_);
    const MMRESULT closed = midiInClose(handle_);
    if (closed == MMSYSERR_NOERROR) {
        handle_ = nullptr;
        controller_ = nullptr;
    }
    if (stopped != MMSYSERR_NOERROR) return stopped;
    if (reset != MMSYSERR_NOERROR) return reset;
    return closed;
}

void CALLBACK InputDevice::callback(const HMIDIIN, const UINT message,
                                    const DWORD_PTR instance,
                                    const DWORD_PTR parameter1,
                                    const DWORD_PTR) noexcept {
    if (message != MIM_DATA || instance == 0U) return;
    auto* const device = reinterpret_cast<InputDevice*>(instance);
    device->on_short_message(parameter1);
}

void InputDevice::on_short_message(const DWORD_PTR packed_message) noexcept {
    if (controller_ == nullptr) return;
    (void)enqueue_winmm_packed_short_message(
        static_cast<std::uintptr_t>(packed_message), *controller_);
}

}  // namespace tabletfx::audio::midi::windows_host
