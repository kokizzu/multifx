#include "tabletfx/effects/fast_hard_gate.hpp"
#include "tabletfx/effects/gate_expander.hpp"
#include "tabletfx/effects/adaptive_noise_reducer.hpp"
#include "tabletfx/effects/audio_driven_synth.hpp"
#include "tabletfx/effects/greer_lightspeed.hpp"
#include "tabletfx/effects/grunt_boost.hpp"
#include "tabletfx/effects/mice_distortion.hpp"
#include "tabletfx/effects/treble_booster.hpp"
#include "tabletfx/effects/reel_distorted.hpp"
#include "tabletfx/effects/brit_viceroy.hpp"
#include "tabletfx/effects/rock_box_boost.hpp"
#include "tabletfx/effects/rock_box_dist.hpp"
#include "tabletfx/effects/stereo_harmonic_tremolo.hpp"
#include "tabletfx/effects/xr1_wow_flutter.hpp"
#include "tabletfx/effects/pick_burst.hpp"

#include <array>
#include <charconv>
#include <iostream>
#include <string_view>

namespace {

void write_json_string(std::ostream& output, std::string_view value) {
    output << '"';
    for (const unsigned char character : value) {
        switch (character) {
            case '"': output << "\\\""; break;
            case '\\': output << "\\\\"; break;
            case '\b': output << "\\b"; break;
            case '\f': output << "\\f"; break;
            case '\n': output << "\\n"; break;
            case '\r': output << "\\r"; break;
            case '\t': output << "\\t"; break;
            default:
                if (character < 0x20U) {
                    constexpr char hex[] = "0123456789abcdef";
                    output << "\\u00" << hex[(character >> 4U) & 0x0FU]
                           << hex[character & 0x0FU];
                } else {
                    output << static_cast<char>(character);
                }
        }
    }
    output << '"';
}

void write_json_number(std::ostream& output, float value) {
    char buffer[64]{};
    const auto result = std::to_chars(buffer, buffer + sizeof(buffer), value);
    if (result.ec != std::errc{}) {
        output << '0';
        return;
    }
    output.write(buffer, result.ptr - buffer);
}

const char* parameter_kind(tabletfx::EffectParameterKind kind) {
    using tabletfx::EffectParameterKind;
    switch (kind) {
        case EffectParameterKind::continuous: return "continuous";
        case EffectParameterKind::integer: return "integer";
        case EffectParameterKind::toggle: return "toggle";
        case EffectParameterKind::choice: return "choice";
    }
    return "unknown";
}

const char* smoothing(tabletfx::EffectParameterSmoothing value) {
    using tabletfx::EffectParameterSmoothing;
    switch (value) {
        case EffectParameterSmoothing::immediate: return "immediate";
        case EffectParameterSmoothing::effect_controlled: return "effect-controlled";
    }
    return "unknown";
}

const char* maximum_rule(tabletfx::EffectParameterMaximumRule value) {
    using tabletfx::EffectParameterMaximumRule;
    switch (value) {
        case EffectParameterMaximumRule::fixed: return "fixed";
        case EffectParameterMaximumRule::minimum_of_fixed_and_sample_rate_fraction:
            return "minimum-of-fixed-and-sample-rate-fraction";
        case EffectParameterMaximumRule::minimum_of_fixed_and_parameter:
            return "minimum-of-fixed-and-parameter";
    }
    return "unknown";
}

const char* channel_support(tabletfx::EffectChannelSupport value) {
    using tabletfx::EffectChannelSupport;
    switch (value) {
        case EffectChannelSupport::mono_only: return "mono-only";
        case EffectChannelSupport::stereo_only: return "stereo-only";
        case EffectChannelSupport::mono_and_stereo: return "mono-and-stereo";
    }
    return "unknown";
}

void write_descriptor(std::ostream& output,
                      const tabletfx::EffectDescriptor& descriptor) {
    output << "    {\n      \"id\": ";
    write_json_string(output, descriptor.stable_id);
    output << ",\n      \"name\": ";
    write_json_string(output, descriptor.display_name);
    output << ",\n      \"categoryKey\": ";
    write_json_string(output, descriptor.category_key);
    output << ",\n      \"categoryLabel\": ";
    write_json_string(output, descriptor.category_label);
    output << ",\n      \"channelSupport\": \"" << channel_support(descriptor.channel_support)
           << "\",\n      \"fixedLatencyFrames\": " << descriptor.fixed_latency_frames
            << ",\n      \"nativeStateBytes\": " << descriptor.state_bytes
           << ",\n      \"defaultParameterSmoothingMs\": ";
    write_json_number(output, descriptor.default_parameter_smoothing_ms);
    output << ",\n      \"processAllocates\": "
           << (descriptor.process_allocates ? "true" : "false")
           << ",\n      \"processUsesLocks\": "
           << (descriptor.process_uses_locks ? "true" : "false")
           << ",\n      \"parameters\": [\n";

    for (std::size_t index = 0; index < descriptor.parameters.size(); ++index) {
        const auto& parameter = descriptor.parameters[index];
        output << "        {\n          \"key\": ";
        write_json_string(output, parameter.key);
        output << ",\n          \"label\": ";
        write_json_string(output, parameter.label);
        output << ",\n          \"unit\": ";
        write_json_string(output, parameter.unit);
        output << ",\n          \"kind\": \"" << parameter_kind(parameter.kind)
               << "\",\n          \"default\": ";
        write_json_number(output, parameter.default_value);
        output << ",\n          \"minimum\": ";
        write_json_number(output, parameter.minimum);
        output << ",\n          \"maximum\": ";
        write_json_number(output, parameter.maximum);
        output << ",\n          \"step\": ";
        write_json_number(output, parameter.step);
        output << ",\n          \"smoothing\": \"" << smoothing(parameter.smoothing)
               << "\",\n          \"maximumRule\": \""
               << maximum_rule(parameter.maximum_rule)
               << "\",\n          \"sampleRateMaximumFraction\": ";
        write_json_number(output, parameter.sample_rate_maximum_fraction);
        output << ",\n          \"maximumParameterKey\": ";
        write_json_string(output, parameter.maximum_parameter_key);
        output << ",\n          \"editorVisible\": "
               << (parameter.editor_visible ? "true" : "false")
               << ",\n          \"rangeCaveat\": ";
        write_json_string(output, parameter.range_caveat);
        output << "\n        }";
        if (index + 1U != descriptor.parameters.size()) output << ',';
        output << '\n';
    }
    output << "      ]\n    }";
}

}  // namespace

int main() {
    constexpr std::array descriptors{
        &tabletfx::kFastHardGateDescriptor,
        &tabletfx::kGateExpanderDescriptor,
        &tabletfx::kAdaptiveNoiseReducerDescriptor,
        &tabletfx::kAudioDrivenSynthDescriptor,
        &tabletfx::kGreerLightspeedDescriptor,
        &tabletfx::kGruntBoostDescriptor,
        &tabletfx::kMiceDistortionDescriptor,
        &tabletfx::kTrebleBoosterDescriptor,
        &tabletfx::kReelDistortedDescriptor,
        &tabletfx::kBritViceroyDescriptor,
        &tabletfx::kRockBoxBoostDescriptor,
        &tabletfx::kRockBoxDistortionDescriptor,
        &tabletfx::kStereoHarmonicTremoloDescriptor,
        &tabletfx::kPickBurstDescriptor,
        &tabletfx::kXr1WowFlutterDescriptor,
    };
    std::cout << "{\n  \"schemaVersion\": 2,\n  \"effects\": [\n";
    for (std::size_t index = 0; index < descriptors.size(); ++index) {
        write_descriptor(std::cout, *descriptors[index]);
        if (index + 1U != descriptors.size()) std::cout << ',';
        std::cout << '\n';
    }
    std::cout << "  ]\n}\n";
    return std::cout ? 0 : 1;
}
