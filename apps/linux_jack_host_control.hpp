#pragma once

#include "../include/tabletfx/audio/midi_controller.hpp"

#include <charconv>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string>
#include <string_view>
#include <system_error>
#include <utility>

namespace tabletfx::audio::linux_jack_host {

enum class LiveCommandKind {
    help,
    select_base,
    select_scene,
    list_multiband_profiles,
    set_multiband_profile,
    set_bypass,
    set_input_gain_db,
    set_output_gain_db,
    set_input_gate_enabled,
    set_input_gate_threshold,
    read_peaks,
    refresh_cabinet_ir_library,
    next_cabinet_ir,
    remember_cabinet_ir_recommendation,
    set_cabinet_ir_recommendation_lock,
    diagnostics,
    midi_learn_preset,
    midi_clear_preset,
    midi_learn_pedal,
    midi_clear_pedal,
    midi_learn_controller,
    midi_clear_controller,
    midi_list_bindings,
};

struct LiveCommand {
    LiveCommandKind kind = LiveCommandKind::help;
    std::string scene_id;
    std::string stage_id;
    std::string profile_id;
    bool bypassed = false;
    float gain_db = 0.0F;
    bool gate_enabled = false;
    float gate_threshold_db = -62.0F;
    std::uint32_t preset_slot = 0U;
    std::uint32_t pedal_slot = 0U;
    std::uint32_t controller_source_slot = 0U;
    bool cabinet_ir_recommendation_locked = false;
};

inline constexpr std::uint32_t kMaximumMidiEventsPerCallback =
    static_cast<std::uint32_t>(
        tabletfx::audio::midi::kMidiQueueCapacity);

[[nodiscard]] constexpr std::uint32_t bounded_midi_event_count(
    const std::uint32_t event_count) noexcept {
    return event_count < kMaximumMidiEventsPerCallback
        ? event_count : kMaximumMidiEventsPerCallback;
}

[[nodiscard]] constexpr bool midi_event_count_truncated(
    const std::uint32_t event_count) noexcept {
    return event_count > kMaximumMidiEventsPerCallback;
}

[[nodiscard]] inline bool parse_midi_preset_slot(
    const std::string_view text, std::uint32_t& slot) noexcept {
    if (text.empty()) return false;
    std::uint32_t parsed = 0U;
    const auto result = std::from_chars(
        text.data(), text.data() + text.size(), parsed);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size() ||
        parsed >= tabletfx::audio::midi::kPresetSlotCount) {
        return false;
    }
    slot = parsed;
    return true;
}

[[nodiscard]] inline bool parse_midi_pedal_slot(
    const std::string_view text, std::uint32_t& slot) noexcept {
    if (text.empty()) return false;
    std::uint32_t parsed = 0U;
    const auto result = std::from_chars(
        text.data(), text.data() + text.size(), parsed);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size() ||
        parsed >= tabletfx::audio::midi::kMaximumPedalTargets) {
        return false;
    }
    slot = parsed;
    return true;
}

[[nodiscard]] inline bool parse_midi_controller_source_slot(
    const std::string_view text, std::uint32_t& slot) noexcept {
    if (text.empty()) return false;
    std::uint32_t parsed = 0U;
    const auto result = std::from_chars(
        text.data(), text.data() + text.size(), parsed);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size() ||
        parsed >= tabletfx::audio::midi::kMaximumControllerSources) {
        return false;
    }
    slot = parsed;
    return true;
}

// Pedal target IDs are zero-based positions in the active preset's stage
// vector. Stage reordering deliberately changes the resolved target.
[[nodiscard]] constexpr bool midi_pedal_position_in_range(
    const std::size_t position, const std::size_t stage_count) noexcept {
    return position < stage_count;
}

[[nodiscard]] inline bool midi_learning_armed(
    const tabletfx::audio::midi::MidiControllerCore& controller) noexcept {
    using tabletfx::audio::midi::Target;
    for (std::uint32_t slot = 0U;
         slot < tabletfx::audio::midi::kPresetSlotCount; ++slot) {
        if (controller.is_learning(Target::preset_slot(slot))) return true;
    }
    for (std::uint32_t position = 0U;
         position < tabletfx::audio::midi::kMaximumPedalTargets; ++position) {
        if (controller.is_learning(Target::pedal(position))) return true;
    }
    for (std::uint32_t source = 0U;
         source < tabletfx::audio::midi::kMaximumControllerSources; ++source) {
        if (controller.is_learning(Target::controller_source(source))) return true;
    }
    return false;
}

[[nodiscard]] inline bool midi_binding_clear_allowed(
    const tabletfx::audio::midi::MidiControllerCore& controller) noexcept {
    return !midi_learning_armed(controller);
}

[[nodiscard]] inline bool parse_gate_threshold_db(
    const std::string_view text, float& threshold_db) noexcept {
    if (text.empty()) return false;
    float parsed = 0.0F;
    const auto result = std::from_chars(
        text.data(), text.data() + text.size(), parsed,
        std::chars_format::general);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size() ||
        !std::isfinite(parsed) || parsed < -80.0F || parsed > -20.0F) {
        return false;
    }
    threshold_db = parsed;
    return true;
}

[[nodiscard]] inline bool parse_global_gain_db(
    std::string_view text, float& gain_db) noexcept {
    if (text.empty()) return false;
    if (text.front() == '+') text.remove_prefix(1U);
    if (text.empty()) return false;
    float parsed = 0.0F;
    const auto result = std::from_chars(
        text.data(), text.data() + text.size(), parsed,
        std::chars_format::general);
    if (result.ec != std::errc{} || result.ptr != text.data() + text.size() ||
        !std::isfinite(parsed) || parsed < -24.0F || parsed > 12.0F) {
        return false;
    }
    gain_db = parsed;
    return true;
}

// The JACK process callback uses this bounded helper to decode only supported
// short messages and enqueue them for the serialized control thread.
[[nodiscard]] inline bool enqueue_short_midi_message(
    const std::span<const std::uint8_t> bytes,
    tabletfx::audio::midi::MidiControllerCore& controller) noexcept {
    tabletfx::audio::midi::Message message;
    return tabletfx::audio::midi::decode_short_message(bytes, message) &&
           controller.enqueue(message);
}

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
                "mbc-profile <STAGE-ID> <PROFILE-ID>, "
                "mbc-profiles, "
                "input-gain <-24..12>, output-gain <-24..12>, "
                "bypass <STAGE-ID> on|off, gate on|off, gate threshold <DB>, "
                "meter, cabinet refresh|next|remember <NAM-STAGE-ID>|lock on|off, "
                "diagnostics, or help";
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
    } else if (action == "mbc-profiles") {
        candidate.kind = LiveCommandKind::list_multiband_profiles;
    } else if (action == "mbc-profile") {
        const auto stage_id = next_token();
        const auto profile_id = next_token();
        if (stage_id.empty() || profile_id.empty()) {
            error = "MBC profile syntax is: mbc-profile <STAGE-ID> <PROFILE-ID>";
            return false;
        }
        candidate.kind = LiveCommandKind::set_multiband_profile;
        candidate.stage_id.assign(stage_id);
        candidate.profile_id.assign(profile_id);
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
    } else if (action == "input-gain" || action == "output-gain") {
        if (!parse_global_gain_db(next_token(), candidate.gain_db)) {
            error = "global gain must be a finite dB value from -24 through +12";
            return false;
        }
        candidate.kind = action == "input-gain"
            ? LiveCommandKind::set_input_gain_db
            : LiveCommandKind::set_output_gain_db;
    } else if (action == "gate") {
        const auto operation = next_token();
        if (operation == "on" || operation == "off") {
            candidate.kind = LiveCommandKind::set_input_gate_enabled;
            candidate.gate_enabled = operation == "on";
        } else if (operation == "threshold") {
            if (!parse_gate_threshold_db(
                    next_token(), candidate.gate_threshold_db)) {
                error = "gate threshold must be a finite dB value from -80 through -20";
                return false;
            }
            candidate.kind = LiveCommandKind::set_input_gate_threshold;
        } else {
            error = "gate syntax is: gate on|off | gate threshold <-80..-20>";
            return false;
        }
    } else if (action == "meter") {
        candidate.kind = LiveCommandKind::read_peaks;
    } else if (action == "diagnostics") {
        candidate.kind = LiveCommandKind::diagnostics;
    } else if (action == "cabinet") {
        const auto operation = next_token();
        if (operation == "refresh") {
            candidate.kind = LiveCommandKind::refresh_cabinet_ir_library;
        } else if (operation == "next") {
            candidate.kind = LiveCommandKind::next_cabinet_ir;
        } else if (operation == "remember") {
            const auto stage_id = next_token();
            if (stage_id.empty()) {
                error = "cabinet remember syntax is: cabinet remember <NAM-STAGE-ID>";
                return false;
            }
            candidate.kind = LiveCommandKind::remember_cabinet_ir_recommendation;
            candidate.stage_id.assign(stage_id);
        } else if (operation == "lock") {
            const auto state = next_token();
            if (state != "on" && state != "off") {
                error = "cabinet lock syntax is: cabinet lock on|off";
                return false;
            }
            candidate.kind = LiveCommandKind::set_cabinet_ir_recommendation_lock;
            candidate.cabinet_ir_recommendation_locked = state == "on";
        } else {
            error = "cabinet syntax is: cabinet refresh | cabinet next | cabinet remember <NAM-STAGE-ID> | cabinet lock on|off";
            return false;
        }
    } else if (action == "midi") {
        const auto operation = next_token();
        if (operation == "bindings") {
            candidate.kind = LiveCommandKind::midi_list_bindings;
        } else if (operation == "learn" || operation == "clear") {
            const auto target = next_token();
            if (target == "pedal") {
                if (!parse_midi_pedal_slot(next_token(), candidate.pedal_slot)) {
                    error = "MIDI pedal slot must be an integer from 0 through 63";
                    return false;
                }
                candidate.kind = operation == "learn"
                    ? LiveCommandKind::midi_learn_pedal
                    : LiveCommandKind::midi_clear_pedal;
            } else if (target == "expression") {
                if (!parse_midi_controller_source_slot(
                        next_token(), candidate.controller_source_slot)) {
                    error = "MIDI expression source slot must be an integer from 0 through 63";
                    return false;
                }
                candidate.kind = operation == "learn"
                    ? LiveCommandKind::midi_learn_controller
                    : LiveCommandKind::midi_clear_controller;
            } else if (target == "preset") {
                if (!parse_midi_preset_slot(next_token(), candidate.preset_slot)) {
                    error = "MIDI preset slot must be an integer from 0 through 127";
                    return false;
                }
                candidate.kind = operation == "learn"
                    ? LiveCommandKind::midi_learn_preset
                    : LiveCommandKind::midi_clear_preset;
            } else {
                error = "MIDI syntax is: midi bindings | midi learn preset <0-127> | midi clear preset <0-127> | midi learn pedal <0-63> | midi clear pedal <0-63> | midi learn expression <0-63> | midi clear expression <0-63>";
                return false;
            }
        } else {
            error = "MIDI syntax is: midi bindings | midi learn preset <0-127> | midi clear preset <0-127> | midi learn pedal <0-63> | midi clear pedal <0-63> | midi learn expression <0-63> | midi clear expression <0-63>";
            return false;
        }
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
