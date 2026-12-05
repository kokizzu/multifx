#pragma once

#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

enum class EffectParameterKind : std::uint8_t {
    continuous,
    integer,
    toggle,
    choice,
};

enum class EffectParameterSmoothing : std::uint8_t {
    immediate,
    effect_controlled,
};

enum class EffectParameterMaximumRule : std::uint8_t {
    fixed,
    minimum_of_fixed_and_sample_rate_fraction,
    minimum_of_fixed_and_parameter,
};

enum class EffectChannelSupport : std::uint8_t {
    mono_only,
    stereo_only,
    mono_and_stereo,
};

// Static, allocation-free metadata for validating and presenting an effect.
// Descriptors are read during setup, UI construction, or tests, never from the
// audio processing callback.
struct EffectParameterDescriptor {
    std::string_view key;
    std::string_view label;
    std::string_view unit;
    EffectParameterKind kind;
    float default_value;
    float minimum;
    float maximum;
    float step;
    EffectParameterSmoothing smoothing;
    EffectParameterMaximumRule maximum_rule = EffectParameterMaximumRule::fixed;
    float sample_rate_maximum_fraction = 0.0F;
    std::string_view range_caveat{};
    std::string_view maximum_parameter_key{};
    bool editor_visible = true;
};

struct EffectDescriptor {
    std::string_view stable_id;
    std::string_view display_name;
    std::string_view category_key;
    std::string_view category_label;
    std::span<const EffectParameterDescriptor> parameters;
    EffectChannelSupport channel_support;
    std::uint32_t fixed_latency_frames;
    std::size_t state_bytes;
    float default_parameter_smoothing_ms;
    bool process_allocates;
    bool process_uses_locks;
    std::string_view channel_caveat;
};

} // namespace tabletfx
