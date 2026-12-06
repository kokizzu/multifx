#pragma once

#include "tabletfx/effect.hpp"
#include "tabletfx/effect_descriptor.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

// Project-authored envelope-driven filter and waveshaper for guitar. It uses
// the input waveform directly, so it does not estimate pitch, generate a
// tracked oscillator, or add fixed audio-path latency. It is functional Synth
// category coverage, not a Line 6 algorithm, setting, or sound match.
struct AudioDrivenSynthParameters {
    float sensitivity = 5.0F;
    float attack_ms = 1.5F;
    float release_ms = 180.0F;
    float cutoff_min_hz = 180.0F;
    float cutoff_max_hz = 8000.0F;
    float resonance_q = 1.5F;
    float drive_db = 9.0F;
    float mix = 0.25F;
    float smoothing_ms = 10.0F;
};

class AudioDrivenSynth final : public Effect {
public:
    explicit AudioDrivenSynth(float sample_rate = 48000.0F,
                              AudioDrivenSynthParameters parameters = {}) noexcept;
    void configure(float sample_rate,
                   AudioDrivenSynthParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "audio-driven-synth";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    [[nodiscard]] AudioDrivenSynthParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }
    [[nodiscard]] float fixed_latency_ms() const noexcept { return 0.0F; }

    void set_parameters(AudioDrivenSynthParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kCutoffTableSize = 256U;
    struct ChannelState {
        float envelope = 0.0F;
        float integrator_1 = 0.0F;
        float integrator_2 = 0.0F;
    };

    [[nodiscard]] AudioDrivenSynthParameters sanitize(
        AudioDrivenSynthParameters parameters) const noexcept;
    [[nodiscard]] float lookup_g(float cutoff_hz) const noexcept;

    float sample_rate_ = 48000.0F;
    AudioDrivenSynthParameters parameters_{};
    std::array<float, kCutoffTableSize> cutoff_g_{};
    std::array<ChannelState, 2U> channels_{};
    float envelope_attack_coefficient_ = 0.0F;
    float envelope_release_coefficient_ = 0.0F;
    float control_smoothing_coefficient_ = 0.0F;
    float drive_gain_ = 1.0F;
    float drive_gain_target_ = 1.0F;
    float mix_ = 0.25F;
    float mix_target_ = 0.25F;
};

inline constexpr std::array<EffectParameterDescriptor, 9>
    kAudioDrivenSynthParameterDescriptors{{
        {"sensitivity", "Sensitivity", "", EffectParameterKind::continuous,
         5.0F, 0.25F, 20.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"attack_ms", "Attack", "ms", EffectParameterKind::continuous,
         1.5F, 0.1F, 50.0F, 0.1F,
         EffectParameterSmoothing::immediate},
        {"release_ms", "Release", "ms", EffectParameterKind::continuous,
         180.0F, 5.0F, 2000.0F, 1.0F,
         EffectParameterSmoothing::immediate},
        {"cutoff_min_hz", "Cutoff minimum", "Hz",
         EffectParameterKind::continuous, 180.0F, 40.0F, 18000.0F, 1.0F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::minimum_of_fixed_and_sample_rate_fraction,
         0.45F, "Effective maximum is min(18,000 Hz, 0.45 x sample rate)."},
        {"cutoff_max_hz", "Cutoff maximum", "Hz",
         EffectParameterKind::continuous, 8000.0F, 200.0F, 18000.0F, 1.0F,
         EffectParameterSmoothing::effect_controlled,
         EffectParameterMaximumRule::minimum_of_fixed_and_sample_rate_fraction,
         0.45F, "Effective maximum is min(18,000 Hz, 0.45 x sample rate)."},
        {"resonance_q", "Resonance", "Q", EffectParameterKind::continuous,
         1.5F, 0.5F, 8.0F, 0.01F,
         EffectParameterSmoothing::immediate},
        {"drive_db", "Drive", "dB", EffectParameterKind::continuous,
         9.0F, 0.0F, 18.0F, 0.1F,
         EffectParameterSmoothing::effect_controlled},
        {"mix", "Mix", "%", EffectParameterKind::continuous,
         0.25F, 0.0F, 1.0F, 0.01F,
         EffectParameterSmoothing::effect_controlled},
        {"smoothing_ms", "Drive/mix smoothing", "ms",
         EffectParameterKind::continuous, 10.0F, 0.0F, 100.0F, 1.0F,
         EffectParameterSmoothing::immediate},
    }};

inline constexpr EffectDescriptor kAudioDrivenSynthDescriptor{
    "audio-driven-synth",
    "Audio-Driven Synth Filter",
    "synth",
    "Synth",
    kAudioDrivenSynthParameterDescriptors,
    EffectChannelSupport::mono_and_stereo,
    0U,
    sizeof(AudioDrivenSynth),
    10.0F,
    false,
    false,
    "Envelope and resonant-filter state are independent per channel.",
};

[[nodiscard]] inline constexpr const EffectDescriptor&
audio_driven_synth_descriptor() noexcept {
    return kAudioDrivenSynthDescriptor;
}

static_assert(kAudioDrivenSynthDescriptor.stable_id == "audio-driven-synth");
static_assert(kAudioDrivenSynthDescriptor.parameters.size() == 9U);
static_assert(kAudioDrivenSynthDescriptor.state_bytes == sizeof(AudioDrivenSynth));
static_assert(kAudioDrivenSynthDescriptor.fixed_latency_frames == 0U);
static_assert(!kAudioDrivenSynthDescriptor.process_allocates);
static_assert(!kAudioDrivenSynthDescriptor.process_uses_locks);
static_assert(kAudioDrivenSynthParameterDescriptors[3].sample_rate_maximum_fraction ==
              0.45F);

} // namespace tabletfx
