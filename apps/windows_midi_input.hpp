#pragma once

#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <mmsystem.h>

#include "tabletfx/audio/midi_controller.hpp"

#include <cstdint>
#include <string>

namespace tabletfx::audio::midi::windows_host {

// A single explicitly selected WinMM input. The callback only unpacks short
// PC/CC messages and enqueues them; all binding, file, and graph work stays on
// the serialized preset-host control thread.
class InputDevice final {
public:
    InputDevice() noexcept = default;
    InputDevice(const InputDevice&) = delete;
    InputDevice& operator=(const InputDevice&) = delete;
    ~InputDevice();

    [[nodiscard]] bool open(std::uint32_t device_index,
                            MidiControllerCore& controller,
                            std::string& error);
    [[nodiscard]] MMRESULT close() noexcept;
    [[nodiscard]] bool is_open() const noexcept { return handle_ != nullptr; }

    [[nodiscard]] static UINT device_count() noexcept;
    [[nodiscard]] static MMRESULT device_name(UINT device_index,
                                              MIDIINCAPSW& capabilities) noexcept;

private:
    static void CALLBACK callback(HMIDIIN input, UINT message,
                                  DWORD_PTR instance, DWORD_PTR parameter1,
                                  DWORD_PTR parameter2) noexcept;
    void on_short_message(DWORD_PTR packed_message) noexcept;

    HMIDIIN handle_ = nullptr;
    MidiControllerCore* controller_ = nullptr;
};

}  // namespace tabletfx::audio::midi::windows_host
