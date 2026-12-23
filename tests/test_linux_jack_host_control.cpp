#include "linux_jack_host_control.hpp"
#include "linux_jack_diagnostics.hpp"

#include <array>
#include <cstdint>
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

    const bool parsed_mbc_profile = parse_live_command(
        "mbc-profile stage.mbc parallel-density", command, error);
    ok = expect(parsed_mbc_profile &&
                    command.kind == LiveCommandKind::set_multiband_profile &&
                    command.stage_id == "stage.mbc" &&
                    command.profile_id == "parallel-density",
                "MBC profile command carries the exact stage and stable profile IDs") && ok;
    const bool listed_mbc_profiles = parse_live_command(
        "mbc-profiles", command, error);
    ok = expect(listed_mbc_profiles &&
                    command.kind == LiveCommandKind::list_multiband_profiles,
                "MBC profile listing is an explicit user-facing command") && ok;
    ok = parse_live_command(
        "mbc-profile stage.mbc parallel-density", command, error) && ok;
    const auto previous_profile_stage = command.stage_id;
    const auto previous_profile_id = command.profile_id;
    ok = expect(!parse_live_command("mbc-profile stage.mbc", command, error) &&
                    !parse_live_command(
                        "mbc-profile stage.mbc parallel-density trailing",
                        command, error) &&
                    command.kind == LiveCommandKind::set_multiband_profile &&
                    command.stage_id == previous_profile_stage &&
                    command.profile_id == previous_profile_id,
                "MBC profile command rejects incomplete/trailing input transactionally") && ok;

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

    const bool parsed_input_gain = parse_live_command(
        "input-gain -24", command, error);
    ok = expect(parsed_input_gain &&
                    command.kind == LiveCommandKind::set_input_gain_db &&
                    command.gain_db == -24.0F,
                "input gain accepts the lowest shared global dB bound") && ok;
    const bool parsed_output_gain = parse_live_command(
        "output-gain +12", command, error);
    ok = expect(parsed_output_gain &&
                    command.kind == LiveCommandKind::set_output_gain_db &&
                    command.gain_db == 12.0F,
                "output gain accepts an explicit positive upper dB bound") && ok;
    ok = expect(!parse_live_command("input-gain -24.1", command, error) &&
                    !parse_live_command("output-gain 12.1", command, error) &&
                    !parse_live_command("input-gain nan", command, error) &&
                    !parse_live_command("output-gain 6dB", command, error),
                "global gain commands reject malformed and out-of-range values") && ok;

    const bool parsed_gate_on = parse_live_command("gate on", command, error);
    ok = expect(parsed_gate_on &&
                    command.kind == LiveCommandKind::set_input_gate_enabled &&
                    command.gate_enabled,
                "gate on maps to the global gate enable control") && ok;
    const bool parsed_gate_off = parse_live_command("gate off", command, error);
    ok = expect(parsed_gate_off &&
                    command.kind == LiveCommandKind::set_input_gate_enabled &&
                    !command.gate_enabled,
                "gate off maps to the global gate disable control") && ok;
    const bool parsed_gate_threshold = parse_live_command(
        "gate threshold -40.5", command, error);
    ok = expect(parsed_gate_threshold &&
                    command.kind == LiveCommandKind::set_input_gate_threshold &&
                    command.gate_threshold_db == -40.5F,
                "gate threshold parses a bounded fractional dB value") && ok;
    ok = expect(!parse_live_command("gate threshold -80.1", command, error) &&
                    !parse_live_command("gate threshold -19.9", command, error) &&
                    !parse_live_command("gate threshold nan", command, error) &&
                    !parse_live_command("gate threshold -40dB", command, error),
                "gate threshold rejects non-finite, malformed, and out-of-range values") && ok;
    const bool parsed_meter = parse_live_command("meter", command, error);
    ok = expect(parsed_meter && command.kind == LiveCommandKind::read_peaks,
                "meter maps to the held input/output peak read and reset") && ok;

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
    const bool parsed_cabinet_refresh = parse_live_command(
        "cabinet refresh", command, error);
    ok = expect(parsed_cabinet_refresh &&
                    command.kind == LiveCommandKind::refresh_cabinet_ir_library,
                "cabinet refresh maps to the off-callback library rescan") && ok;
    const bool parsed_recommendation = parse_live_command(
        "cabinet remember stage.nam", command, error);
    ok = expect(parsed_recommendation &&
                    command.kind ==
                        LiveCommandKind::remember_cabinet_ir_recommendation &&
                    command.stage_id == "stage.nam",
                "cabinet remember selects one explicit NAM stage for exact-hash mapping") && ok;
    const bool parsed_lock = parse_live_command(
        "cabinet lock on", command, error);
    ok = expect(parsed_lock &&
                    command.kind ==
                        LiveCommandKind::set_cabinet_ir_recommendation_lock &&
                    command.cabinet_ir_recommendation_locked,
                "cabinet lock on persists the automatic-selection lock") && ok;
    const bool parsed_unlock = parse_live_command(
        "cabinet lock off", command, error);
    ok = expect(parsed_unlock &&
                    command.kind ==
                        LiveCommandKind::set_cabinet_ir_recommendation_lock &&
                    !command.cabinet_ir_recommendation_locked,
                "cabinet lock off re-enables automatic selection") && ok;
    ok = expect(!parse_live_command("cabinet remember", command, error) &&
                    !parse_live_command("cabinet lock maybe", command, error) &&
                    !parse_live_command("cabinet remember stage.nam extra",
                                        command, error) &&
                    command.kind ==
                        LiveCommandKind::set_cabinet_ir_recommendation_lock &&
                    !command.cabinet_ir_recommendation_locked,
                "malformed Cabinet recommendation commands preserve the previous command") && ok;

    const auto previous_kind = command.kind;
    ok = expect(!parse_live_command("scene", command, error) &&
                    error == "scene command requires a scene ID" &&
                    command.kind == previous_kind,
                "malformed command leaves the previous parsed command intact") && ok;
    const auto previous_cabinet_kind = command.kind;
    const bool accepted_bad_cabinet = parse_live_command(
        "cabinet previous", command, error);
    ok = expect(!accepted_bad_cabinet &&
                    error == "cabinet syntax is: cabinet refresh | cabinet next | cabinet remember <NAM-STAGE-ID> | cabinet lock on|off" &&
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

    const bool parsed_midi_learn = parse_live_command(
        "midi learn preset 127", command, error);
    ok = expect(parsed_midi_learn &&
                    command.kind == LiveCommandKind::midi_learn_preset &&
                    command.preset_slot == 127U,
                "MIDI learn accepts the highest preset slot") && ok;
    const bool parsed_midi_clear = parse_live_command(
        "midi clear preset 0", command, error);
    ok = expect(parsed_midi_clear &&
                    command.kind == LiveCommandKind::midi_clear_preset &&
                    command.preset_slot == 0U,
                "MIDI clear accepts the lowest preset slot") && ok;
    const bool parsed_midi_bindings = parse_live_command(
        "midi bindings", command, error);
    ok = expect(parsed_midi_bindings &&
                    command.kind == LiveCommandKind::midi_list_bindings,
                "MIDI bindings maps to the persisted global map view") && ok;
    const bool parsed_midi_pedal = parse_live_command(
        "midi learn pedal 12", command, error);
    ok = expect(parsed_midi_pedal &&
                    command.kind == LiveCommandKind::midi_learn_pedal &&
                    command.pedal_slot == 12U,
                "MIDI pedal learn records the explicit zero-based stage position") && ok;
    const bool rejected_midi_pedal = parse_live_command(
        "midi clear pedal 64", command, error);
    ok = expect(!rejected_midi_pedal,
                "MIDI pedal position rejects values outside the fixed target range") && ok;
    const bool parsed_midi_expression = parse_live_command(
        "midi learn expression 63", command, error);
    ok = expect(parsed_midi_expression &&
                    command.kind == LiveCommandKind::midi_learn_controller &&
                    command.controller_source_slot == 63U,
                "MIDI expression Learn accepts the final zero-based source slot") && ok;
    const bool parsed_midi_expression_clear = parse_live_command(
        "midi clear expression 0", command, error);
    ok = expect(parsed_midi_expression_clear &&
                    command.kind == LiveCommandKind::midi_clear_controller &&
                    command.controller_source_slot == 0U,
                "MIDI expression clear accepts the first source slot") && ok;
    ok = expect(!parse_live_command("midi learn expression 64", command, error) &&
                    !parse_live_command("midi clear expression -1", command, error),
                "MIDI expression source IDs reject out-of-range and signed values") && ok;
    const bool rejected_bad_slot = parse_live_command(
        "midi learn preset 128", command, error);
    ok = expect(!rejected_bad_slot,
                "MIDI preset slot rejects values outside 0 through 127") && ok;
    std::uint32_t slot = 0U;
    ok = expect(tabletfx::audio::linux_jack_host::parse_midi_preset_slot(
                    "0", slot) && slot == 0U,
                "MIDI slot parser preserves slot zero") && ok;
    ok = expect(!tabletfx::audio::linux_jack_host::parse_midi_preset_slot(
                    "-1", slot) &&
                    !tabletfx::audio::linux_jack_host::parse_midi_preset_slot(
                        "12x", slot),
                "MIDI slot parser rejects signs and trailing text") && ok;
    return ok;
}

bool test_midi_callback_bound_and_clear_preserves_learning() {
    using tabletfx::audio::linux_jack_host::bounded_midi_event_count;
    using tabletfx::audio::linux_jack_host::midi_binding_clear_allowed;
    using tabletfx::audio::linux_jack_host::midi_event_count_truncated;
    using tabletfx::audio::linux_jack_host::midi_learning_armed;
    using tabletfx::audio::midi::BindingStatus;
    using tabletfx::audio::midi::MessageKind;
    using tabletfx::audio::midi::MidiControllerCore;
    using tabletfx::audio::midi::Target;
    using tabletfx::audio::midi::make_binding;

    constexpr auto callback_limit = static_cast<std::uint32_t>(
        tabletfx::audio::midi::kMidiQueueCapacity);
    bool ok = expect(bounded_midi_event_count(callback_limit) == callback_limit &&
                         !midi_event_count_truncated(callback_limit),
                     "MIDI callback keeps the complete queue-sized batch") &&
              expect(bounded_midi_event_count(callback_limit + 1U) ==
                             callback_limit &&
                         midi_event_count_truncated(callback_limit + 1U),
                     "MIDI callback caps excess events and reports truncation");

    MidiControllerCore controller;
    const auto target = Target::preset_slot(5U);
    const auto assigned = controller.assign(make_binding(
        target, MessageKind::program_change, 1U, 22U));
    ok = expect(assigned == BindingStatus::assigned,
                "MIDI clear fixture has an existing binding") && ok;
    ok = expect(controller.start_learning(Target::pedal(2U)),
                "MIDI clear fixture arms a separate pedal Learn") && ok;
    ok = expect(midi_learning_armed(controller) &&
                    !midi_binding_clear_allowed(controller),
                "binding clear is rejected whenever MIDI Learn is armed") && ok;
    ok = expect(controller.is_learning(Target::pedal(2U)) &&
                    controller.bindings().find_target(target) != nullptr,
                "rejected clear guard preserves both Learn and existing binding") && ok;
    controller.cancel_learning();
    ok = expect(controller.start_learning(Target::controller_source(4U)) &&
                    midi_learning_armed(controller) &&
                    !midi_binding_clear_allowed(controller),
                "binding clear is also guarded while expression Learn is armed") && ok;
    return ok;
}

bool test_midi_pedal_positions_fail_closed() {
    using tabletfx::audio::linux_jack_host::midi_pedal_position_in_range;

    bool ok = expect(midi_pedal_position_in_range(0U, 2U) &&
                         midi_pedal_position_in_range(1U, 2U),
                     "configured zero-based stage positions are accepted");
    ok = expect(!midi_pedal_position_in_range(2U, 2U),
                "absent pedal positions fail closed") && ok;
    return ok;
}

bool test_jack_short_message_enqueue_and_preset_dispatch() {
    using tabletfx::audio::midi::BindingStatus;
    using tabletfx::audio::midi::CommandKind;
    using tabletfx::audio::midi::MessageKind;
    using tabletfx::audio::midi::MidiControllerCore;
    using tabletfx::audio::midi::Target;
    using tabletfx::audio::midi::make_binding;
    using tabletfx::audio::linux_jack_host::enqueue_short_midi_message;

    MidiControllerCore controller;
    const auto assign_status = controller.assign(make_binding(
        Target::preset_slot(9U), MessageKind::program_change, 1U, 42U));
    bool ok = expect(assign_status == BindingStatus::assigned,
                     "MIDI fixture assigns a global Program Change target");
    const std::array<std::uint8_t, 2U> program_change{{0xc0U, 42U}};
    ok = expect(enqueue_short_midi_message(program_change, controller),
                "JACK Program Change decodes and enters the fixed queue") && ok;
    const auto recalled = controller.process_next();
    ok = expect(recalled.kind ==
                    tabletfx::audio::midi::OutcomeKind::command &&
                    recalled.command.kind == CommandKind::recall_preset &&
                    recalled.command.target_id == 9U,
                "control-thread MIDI dispatch resolves the mapped preset slot") && ok;

    const std::array<std::uint8_t, 3U> note_on{{0x90U, 60U, 100U}};
    ok = expect(!enqueue_short_midi_message(note_on, controller) &&
                    controller.process_next().kind ==
                        tabletfx::audio::midi::OutcomeKind::none,
                "unsupported JACK short messages are ignored without dispatch") && ok;
    const std::array<std::uint8_t, 3U> invalid_cc{{0xb0U, 128U, 127U}};
    ok = expect(!enqueue_short_midi_message(invalid_cc, controller),
                "out-of-range MIDI data bytes are rejected before enqueue") && ok;

    MidiControllerCore pedal_controller;
    const auto pedal_status = pedal_controller.assign(make_binding(
        Target::pedal(12U), MessageKind::control_change, 1U, 7U));
    ok = expect(pedal_status == BindingStatus::assigned,
                "MIDI fixture assigns a CC to an explicit pedal slot") && ok;
    const std::array<std::uint8_t, 3U> pedal_press{{0xb0U, 7U, 127U}};
    ok = expect(enqueue_short_midi_message(pedal_press, pedal_controller),
                "JACK CC press decodes and enters the fixed queue") && ok;
    const auto toggled = pedal_controller.process_next();
    ok = expect(toggled.kind ==
                    tabletfx::audio::midi::OutcomeKind::command &&
                    toggled.command.kind == CommandKind::toggle_pedal &&
                    toggled.command.target_id == 12U,
                "control-thread CC rising edge resolves the explicit pedal slot") && ok;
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
                   test_midi_callback_bound_and_clear_preserves_learning() &&
                   test_midi_pedal_positions_fail_closed() &&
                   test_jack_short_message_enqueue_and_preset_dispatch() &&
                   test_diagnostic_report_is_bounded_and_private()
        ? 0 : 1;
}
