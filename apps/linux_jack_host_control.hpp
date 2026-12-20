#pragma once

#include <string>
#include <string_view>
#include <utility>

namespace tabletfx::audio::linux_jack_host {

enum class LiveCommandKind {
    help,
    select_base,
    select_scene,
    set_bypass,
    next_cabinet_ir,
    diagnostics,
};

struct LiveCommand {
    LiveCommandKind kind = LiveCommandKind::help;
    std::string scene_id;
    std::string stage_id;
    bool bypassed = false;
};

[[nodiscard]] inline bool parse_live_command(std::string_view input,
                                             LiveCommand& command,
                                             std::string& error) {
    const auto next_token = [&input]() -> std::string_view {
        while (!input.empty() &&
               (input.front() == ' ' || input.front() == '\t' ||
                input.front() == '\r')) {
            input.remove_prefix(1U);
        }
        const auto end = input.find_first_of(" \t\r");
        const auto token = input.substr(0U, end);
        input = end == std::string_view::npos
            ? std::string_view{} : input.substr(end);
        return token;
    };

    const auto action = next_token();
    if (action.empty()) {
        error = "enter a command: base, scene <ID>, "
                "bypass <STAGE-ID> on|off, cabinet next, diagnostics, or help";
        return false;
    }

    LiveCommand candidate;
    if (action == "help") {
        candidate.kind = LiveCommandKind::help;
    } else if (action == "base") {
        candidate.kind = LiveCommandKind::select_base;
    } else if (action == "scene") {
        const auto scene_id = next_token();
        if (scene_id.empty()) {
            error = "scene command requires a scene ID";
            return false;
        }
        candidate.kind = LiveCommandKind::select_scene;
        candidate.scene_id.assign(scene_id);
    } else if (action == "bypass") {
        const auto stage_id = next_token();
        const auto state = next_token();
        if (stage_id.empty() || (state != "on" && state != "off")) {
            error = "bypass syntax is: bypass <STAGE-ID> on|off";
            return false;
        }
        candidate.kind = LiveCommandKind::set_bypass;
        candidate.stage_id.assign(stage_id);
        candidate.bypassed = state == "on";
    } else if (action == "diagnostics") {
        candidate.kind = LiveCommandKind::diagnostics;
    } else if (action == "cabinet") {
        if (next_token() != "next") {
            error = "cabinet syntax is: cabinet next";
            return false;
        }
        candidate.kind = LiveCommandKind::next_cabinet_ir;
    } else {
        error = "unknown live command: " + std::string(action);
        return false;
    }

    if (!next_token().empty()) {
        error = "unexpected text after live command";
        return false;
    }

    command = std::move(candidate);
    error.clear();
    return true;
}

} // namespace tabletfx::audio::linux_jack_host
