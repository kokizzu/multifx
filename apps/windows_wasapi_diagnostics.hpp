#pragma once

#include "tabletfx/audio/wasapi_backend.hpp"

#include <locale>
#include <sstream>
#include <string>

namespace tabletfx::audio {

// This snapshot intentionally carries only bounded runtime numbers and status
// flags. Device names, endpoint identifiers, presets, effects, and paths are
// not included in the local report.
struct WindowsWasapiDiagnosticSnapshot {
    WasapiRuntimeInfo runtime{};
    WasapiCounters counters{};
    bool backend_running = false;
    bool callback_failed = false;
};

[[nodiscard]] inline std::string format_windows_wasapi_diagnostics_json(
    const WindowsWasapiDiagnosticSnapshot& snapshot) {
    std::ostringstream output;
    output.imbue(std::locale::classic());
    output << "{\"schema_version\":1,\"host\":\"windows-wasapi\""
           << ",\"sample_rate_hz\":" << snapshot.runtime.sample_rate_hz
           << ",\"callback_capacity_frames\":"
           << snapshot.runtime.max_block_frames
           << ",\"input_channels\":" << snapshot.runtime.input_channels
           << ",\"output_channels\":" << snapshot.runtime.output_channels
           << ",\"capture_underrun_blocks\":"
           << snapshot.counters.capture_underrun_blocks
           << ",\"capture_overrun_frames\":"
           << snapshot.counters.capture_overrun_frames
           << ",\"backend_running\":"
           << (snapshot.backend_running ? "true" : "false")
           << ",\"callback_failed\":"
           << (snapshot.callback_failed ? "true" : "false") << "}\n";
    return output.str();
}

} // namespace tabletfx::audio
