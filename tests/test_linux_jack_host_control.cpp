#include "linux_jack_host_control.hpp"

#include <cstdio>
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

    const auto previous_kind = command.kind;
    ok = expect(!parse_live_command("scene", command, error) &&
                    error == "scene command requires a scene ID" &&
                    command.kind == previous_kind,
                "malformed command leaves the previous parsed command intact") && ok;
    const bool accepted_unknown_bypass = parse_live_command(
        "bypass stage maybe", command, error);
    ok = expect(!accepted_unknown_bypass,
                "bypass rejects an unknown state") && ok;
    const bool accepted_trailing_tokens = parse_live_command(
        "base extra", command, error);
    ok = expect(!accepted_trailing_tokens,
                "commands reject trailing tokens") && ok;
    return ok;
}

} // namespace

int main() {
    return test_live_command_mapping() ? 0 : 1;
}
