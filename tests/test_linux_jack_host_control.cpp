#include "linux_jack_host_control.hpp"
#include "linux_jack_diagnostics.hpp"

#include <cstdio>
#include <limits>
#include <string>

namespace {

bool expect(const bool condition, const char* description) {
    if (!condition) {
        std::fprintf(stderr, "LINUX_JACK_CONTROL_TEST_FAIL %s\n", description);
    }
    return condition;
}

bool test_live_command_mapping() {
    using tabletfx::audio::linux_jack_host::LiveCommand;
    using tabletfx::audio::linux_jack_host::LiveCommandKind;
    using tabletfx::audio::linux_jack_host::parse_live_command;

    LiveCommand command;
    std::string error;
    bool ok = parse_live_command("base", command, error);
    ok = expect(command.kind == LiveCommandKind::select_base,
                "base maps to selecting the base graph") && ok;

    const bool parsed_scene = parse_live_command(" scene scene.lift ", command, error);
    ok = expect(parsed_scene && command.kind == LiveCommandKind::select_scene &&
                    command.scene_id == "scene.lift",
                "scene ID maps to selecting the saved scene") && ok;

    const bool parsed_bypass_off = parse_live_command(
        "bypass delay-main off", command, error);
    ok = expect(parsed_bypass_off && command.kind == LiveCommandKind::set_bypass &&
                    command.stage_id == "delay-main" && !command.bypassed,
                "bypass-off maps to enabling a stage") && ok;

    const bool parsed_bypass_on = parse_live_command(
        "bypass delay-main on", command, error);
    ok = expect(parsed_bypass_on && command.kind == LiveCommandKind::set_bypass &&
                    command.stage_id == "delay-main" && command.bypassed,
                "bypass-on maps to disabling a stage") && ok;

    const bool parsed_diagnostics = parse_live_command(
        "diagnostics", command, error);
    ok = expect(parsed_diagnostics &&
                    command.kind == LiveCommandKind::diagnostics,
                "diagnostics maps to the privacy-safe local report") && ok;

    const bool parsed_cabinet = parse_live_command(
        "cabinet next", command, error);
    ok = expect(parsed_cabinet &&
                    command.kind == LiveCommandKind::next_cabinet_ir,
                "cabinet next maps to cycling the Cabinet IR") && ok;

    const auto previous_kind = command.kind;
    ok = expect(!parse_live_command("scene", command, error) &&
                    error == "scene command requires a scene ID" &&
                    command.kind == previous_kind,
                "malformed command leaves the previous parsed command intact") && ok;
    const auto previous_cabinet_kind = command.kind;
    const bool accepted_bad_cabinet = parse_live_command(
        "cabinet previous", command, error);
    ok = expect(!accepted_bad_cabinet &&
                    error == "cabinet syntax is: cabinet next" &&
                    command.kind == previous_cabinet_kind,
                "invalid Cabinet IR command preserves the previous command") && ok;
    const bool accepted_unknown_bypass = parse_live_command(
        "bypass stage maybe", command, error);
    ok = expect(!accepted_unknown_bypass,
                "bypass rejects an unknown state") && ok;
    const bool accepted_trailing_tokens = parse_live_command(
        "base extra", command, error);
    ok = expect(!accepted_trailing_tokens,
                "commands reject trailing tokens") && ok;
    const bool accepted_diagnostics_arguments = parse_live_command(
        "diagnostics private-name", command, error);
    ok = expect(!accepted_diagnostics_arguments,
                "diagnostics rejects appended identifying text") && ok;
    return ok;
}

bool test_diagnostic_report_is_bounded_and_private() {
    tabletfx::audio::LinuxJackDiagnosticSnapshot snapshot;
    snapshot.sample_rate_hz = 48000U;
    snapshot.buffer_frames = 128U;
    snapshot.channel_count = 2U;
    snapshot.configured_stage_count = 13U;
    snapshot.reported_graph_memory_bytes = 1024U;
    snapshot.audio_workspace_bytes = 3072U;
    snapshot.callback_capacity_frames = 256U;
    snapshot.xrun_count = 3U;
    snapshot.oversized_callback_count = 1U;
    snapshot.routing_connected = true;
    snapshot.graph_switch_pending = true;
    snapshot.jack_server_cpu_load_percent = 12.345;

    const auto report = tabletfx::audio::format_linux_jack_diagnostics_json(snapshot);
    bool ok = true;
    ok = expect(report.size() <= 512U && report.back() == '\n',
                "report is bounded and newline-terminated") && ok;
    const std::string expected_report =
        R"({"schema_version":1,"host":"linux-jack","sample_rate_hz":48000,"buffer_frames":128,"channel_count":2,"configured_stage_count":13,"reported_graph_memory_bytes":1024,"audio_workspace_bytes":3072,"callback_capacity_frames":256,"xrun_count":3,"oversized_callback_count":1,"callback_failed":false,"routing_connected":true,"graph_switch_pending":true,"jack_server_cpu_load_percent":12.35,"cpu_load_scope":"all JACK clients on this server"})"
        "\n";
    ok = expect(report == expected_report,
                "report matches the complete versioned JSON schema") && ok;
    ok = expect(report.find("\"sample_rate_hz\":48000") != std::string::npos,
                "report includes the sample rate") && ok;
    ok = expect(report.find("\"xrun_count\":3") != std::string::npos,
                "report includes the xrun count") && ok;
    ok = expect(report.find("\"jack_server_cpu_load_percent\":12.35") !=
                    std::string::npos &&
                    report.find("all JACK clients on this server") !=
                    std::string::npos,
                "CPU load is labeled as server-wide") && ok;
    ok = expect(report.find("preset.lift") == std::string::npos &&
                    report.find("scene.lift") == std::string::npos &&
                    report.find("/home/") == std::string::npos &&
                    report.find("jack_capture") == std::string::npos,
                "report excludes identifiers, paths, and JACK port names") && ok;
    snapshot.jack_server_cpu_load_percent =
        std::numeric_limits<double>::quiet_NaN();
    const auto invalid_load_report =
        tabletfx::audio::format_linux_jack_diagnostics_json(snapshot);
    ok = expect(invalid_load_report.find(
                    "\"jack_server_cpu_load_percent\":null") !=
                    std::string::npos,
                "non-finite CPU load serializes as null JSON") && ok;
    return ok;
}

} // namespace

int main() {
    return test_live_command_mapping() &&
                   test_diagnostic_report_is_bounded_and_private()
        ? 0 : 1;
}
