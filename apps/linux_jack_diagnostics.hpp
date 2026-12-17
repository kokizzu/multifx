#pragma once

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iomanip>
#include <locale>
#include <optional>
#include <sstream>
#include <string>

namespace tabletfx::audio {

// Numeric-only fields make this local report bounded and prevent JACK client,
// port, preset, scene, stage, path, or user-supplied text from being included.
struct LinuxJackDiagnosticSnapshot {
    std::uint32_t sample_rate_hz = 0U;
    std::uint32_t buffer_frames = 0U;
    std::uint16_t channel_count = 0U;
    std::size_t configured_stage_count = 0U;
    std::size_t reported_graph_memory_bytes = 0U;
    std::size_t audio_workspace_bytes = 0U;
    std::size_t callback_capacity_frames = 0U;
    std::uint32_t xrun_count = 0U;
    std::uint32_t oversized_callback_count = 0U;
    bool callback_failed = false;
    bool routing_connected = false;
    bool graph_switch_pending = false;
    std::optional<double> jack_server_cpu_load_percent;
};

[[nodiscard]] inline std::string format_linux_jack_diagnostics_json(
    const LinuxJackDiagnosticSnapshot& snapshot) {
    std::ostringstream output;
    output.imbue(std::locale::classic());
    output << "{\"schema_version\":1,\"host\":\"linux-jack\""
           << ",\"sample_rate_hz\":" << snapshot.sample_rate_hz
           << ",\"buffer_frames\":" << snapshot.buffer_frames
           << ",\"channel_count\":" << snapshot.channel_count
           << ",\"configured_stage_count\":"
           << snapshot.configured_stage_count
           << ",\"reported_graph_memory_bytes\":"
           << snapshot.reported_graph_memory_bytes
           << ",\"audio_workspace_bytes\":"
           << snapshot.audio_workspace_bytes
           << ",\"callback_capacity_frames\":"
           << snapshot.callback_capacity_frames
           << ",\"xrun_count\":" << snapshot.xrun_count
           << ",\"oversized_callback_count\":"
           << snapshot.oversized_callback_count
           << ",\"callback_failed\":"
           << (snapshot.callback_failed ? "true" : "false")
           << ",\"routing_connected\":"
           << (snapshot.routing_connected ? "true" : "false")
           << ",\"graph_switch_pending\":"
           << (snapshot.graph_switch_pending ? "true" : "false")
           << ",\"jack_server_cpu_load_percent\":";
    if (snapshot.jack_server_cpu_load_percent.has_value() &&
        std::isfinite(*snapshot.jack_server_cpu_load_percent) &&
        *snapshot.jack_server_cpu_load_percent >= 0.0) {
        output << std::fixed << std::setprecision(2)
               << *snapshot.jack_server_cpu_load_percent;
    } else {
        output << "null";
    }
    output << ",\"cpu_load_scope\":\"all JACK clients on this server\"}"
           << '\n';
    return output.str();
}

} // namespace tabletfx::audio
