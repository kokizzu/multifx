#include "windows_wasapi_diagnostics.hpp"

#include <cstdint>
#include <iostream>
#include <limits>
#include <string>

namespace {

bool expect(const bool condition, const char* message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        return false;
    }
    return true;
}

bool test_numeric_snapshot_is_exact_and_private() {
    tabletfx::audio::WindowsWasapiDiagnosticSnapshot snapshot;
    snapshot.runtime = {48000U, 128U, 2U, 2U};
    snapshot.counters = {3U, 17U};
    snapshot.backend_running = true;
    snapshot.callback_failed = false;

    const std::string report =
        tabletfx::audio::format_windows_wasapi_diagnostics_json(snapshot);
    const std::string expected =
        "{\"schema_version\":1,\"host\":\"windows-wasapi\","
        "\"sample_rate_hz\":48000,\"callback_capacity_frames\":128,"
        "\"input_channels\":2,\"output_channels\":2,"
        "\"capture_underrun_blocks\":3,\"capture_overrun_frames\":17,"
        "\"backend_running\":true,\"callback_failed\":false}\n";
    bool ok = expect(report == expected,
                     "snapshot emits the exact versioned JSON schema");
    ok = expect(report.size() <= 512U,
                 "snapshot remains within the 512-byte report cap") && ok;
    for (const std::string forbidden : {"device_name", "endpoint_id",
                                        "preset", "stage", "path"}) {
        ok = expect(report.find(forbidden) == std::string::npos,
                    "snapshot contains no identifiers or paths") && ok;
    }
    return ok;
}

bool test_snapshot_size_is_bounded_at_integer_limits() {
    tabletfx::audio::WindowsWasapiDiagnosticSnapshot snapshot;
    snapshot.runtime = {
        std::numeric_limits<std::uint32_t>::max(),
        std::numeric_limits<std::uint32_t>::max(),
        std::numeric_limits<std::uint16_t>::max(),
        std::numeric_limits<std::uint16_t>::max(),
    };
    snapshot.counters = {
        std::numeric_limits<std::uint64_t>::max(),
        std::numeric_limits<std::uint64_t>::max(),
    };
    const std::string report =
        tabletfx::audio::format_windows_wasapi_diagnostics_json(snapshot);
    bool ok = expect(report.size() <= 512U,
                     "max-width counter values stay within the report cap");
    ok = expect(report.ends_with("}\n"),
                "max-width values still produce a closed JSON object") && ok;
    return ok;
}

} // namespace

int main() {
    if (!test_numeric_snapshot_is_exact_and_private() ||
        !test_snapshot_size_is_bounded_at_integer_limits()) {
        return 1;
    }
    std::cout << "Windows WASAPI diagnostics tests passed (2/2)\n";
    return 0;
}
