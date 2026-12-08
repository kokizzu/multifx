#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>

namespace tabletfx {

enum class ShimmerVerbDirection : std::uint8_t {
    Forward = 0,
    Reverse = 1,
};

enum class ShimmerVerbPitchShift : std::uint8_t {
    OctaveUp = 0,
    OctaveDown = 1,
};

// All numeric settings below are project-authored. Fractal Audio documents the
// control names and Shimmer Intensity's 0–10 range, but does not publish the
// other numeric ranges/defaults or the DSP topology reproduced here.
struct ShimmerVerbParameters {
    float size = 1.0F;                 // Reverb Size: project range 0.5–2.0.
    float decay_time_seconds = 3.0F;   // Decay Time: project range 0.2–12 s.
    float shimmer_intensity = 3.0F;    // Shimmer Intensity: documented 0–10.
    // Project grain-reader direction; Reverse reverses only pitch-shifted wet
    // snippets, not the complete reverb tail or the input signal.
    ShimmerVerbDirection direction = ShimmerVerbDirection::Forward;
    float mix = 0.0F;                 // Project wet mix: 0–1; transparent default.
    // Project-authored feedback transposition. The Fractal manual does not
    // publish a numeric range for the Reverb block's Voice 1/2 shift controls.
    ShimmerVerbPitchShift pitch_shift = ShimmerVerbPitchShift::OctaveUp;
    // Project-authored block-bypass policy, default Off for lower CPU use.
    bool spillover = false;
};

enum class ShimmerVerbParameterKind : std::uint8_t {
    Continuous,
    Choice,
};

struct ShimmerVerbParameterMetadata {
    std::string_view key;
    std::string_view label;
    std::string_view unit;
    ShimmerVerbParameterKind kind;
    float default_value;
    float minimum;
    float maximum;
    float step;
    float smoothing_ms;
};

struct ShimmerVerbDescriptor {
    std::string_view stable_id;
    std::string_view display_name;
    std::string_view category;
    const ShimmerVerbParameterMetadata* parameters;
    std::size_t parameter_count;
    std::string_view channel_behavior;
    std::uint32_t fixed_dry_latency_frames;
    std::uint32_t wet_onset_frames_at_48k_default_size;
    std::string_view wet_latency_note;
    std::size_t fixed_state_bytes;
};

inline constexpr std::array<ShimmerVerbParameterMetadata, 7>
    kShimmerVerbParameterMetadata{{
        {"size", "Reverb Size", "x", ShimmerVerbParameterKind::Continuous,
         1.0F, 0.5F, 2.0F, 0.01F, 20.0F},
        {"decay_time_seconds", "Decay Time", "s",
         ShimmerVerbParameterKind::Continuous, 3.0F, 0.2F, 12.0F, 0.01F,
         20.0F},
        {"shimmer_intensity", "Shimmer Intensity", "",
         ShimmerVerbParameterKind::Continuous, 3.0F, 0.0F, 10.0F, 0.1F,
         20.0F},
        {"direction", "Direction", "Forward / Reverse",
         ShimmerVerbParameterKind::Choice, 0.0F, 0.0F, 1.0F, 1.0F, 20.0F},
        {"mix", "Mix", "%", ShimmerVerbParameterKind::Continuous,
         0.0F, 0.0F, 100.0F, 1.0F, 10.0F},
        {"pitch_shift", "Pitch Shift", "Octave up / octave down",
         ShimmerVerbParameterKind::Choice, 0.0F, 0.0F, 1.0F, 1.0F, 20.0F},
        {"spillover", "Tails on bypass", "Off / On",
         ShimmerVerbParameterKind::Choice, 0.0F, 0.0F, 1.0F, 1.0F, 0.0F},
    }};

// Independent project-authored effect informed by documented reverb control
// roles. It is a four-line feedback-delay network with bounded dual-grain
// octave-up or octave-down feedback; it does not reproduce a vendor algorithm,
// DSP implementation, or sound. All buffers are fixed at construction, and
// process() performs no allocations, locks, or trigonometric calculations.
class ShimmerVerb final : public Effect {
public:
    explicit ShimmerVerb(float sample_rate = 48000.0F,
                         ShimmerVerbParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "project-shimmer-verb";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }
    [[nodiscard]] ShimmerVerbParameters parameters() const noexcept {
        return parameters_;
    }

    // Call between process() calls. This object has no locks; hosts must not
    // mutate its controls concurrently with the audio callback.
    void configure(ShimmerVerbParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kLineCount = 4U;
    static constexpr std::size_t kLineBufferFrames = 4096U;
    static constexpr std::size_t kShifterBufferFrames = 4096U;
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 96000.0F;

    void process_impl(std::span<float> interleaved, std::uint16_t channels,
                      bool bypassed) noexcept;
    void advance_controls() noexcept;
    [[nodiscard]] float read_line(std::size_t channel,
                                  std::size_t line) const noexcept;
    [[nodiscard]] float read_shifter(std::size_t channel,
                                     float delay_frames) const noexcept;
    [[nodiscard]] float read_pitch_shift(std::size_t channel, bool reverse,
                                         bool octave_down,
                                         float phase) const noexcept;
    [[nodiscard]] float safe_sample(float sample) const noexcept;
    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;

    float sample_rate_ = 48000.0F;
    ShimmerVerbParameters parameters_{};
    bool configured_ = false;

    // Fixed delay lines: two channels × four lines × 4096 float samples.
    std::array<std::array<std::array<float, kLineBufferFrames>, kLineCount>, 2>
        line_buffer_{};
    std::array<std::array<float, kLineCount>, 2> damping_state_{};
    std::array<float, kLineCount> line_delay_frames_{};
    std::array<float, kLineCount> target_line_delay_frames_{};
    std::array<float, kLineCount> line_delay_step_{};
    std::size_t line_write_frame_ = 0U;

    // Shared stereo phases keep the octave-up image coherent across channels.
    std::array<std::array<float, kShifterBufferFrames>, 2> shifter_buffer_{};
    std::size_t shifter_write_frame_ = 0U;
    float forward_phase_ = 0.0F;
    float reverse_phase_ = 0.0F;

    float damping_alpha_ = 0.0F;
    float feedback_gain_ = 0.0F;
    float target_feedback_gain_ = 0.0F;
    float feedback_gain_step_ = 0.0F;
    float mix_ = 0.0F;
    float target_mix_ = 0.0F;
    float mix_step_ = 0.0F;
    float intensity_ = 3.0F;
    float target_intensity_ = 3.0F;
    float intensity_step_ = 0.0F;
    float direction_mix_ = 0.0F;
    float target_direction_mix_ = 0.0F;
    float direction_mix_step_ = 0.0F;
    float pitch_shift_mix_ = 0.0F;
    float target_pitch_shift_mix_ = 0.0F;
    float pitch_shift_mix_step_ = 0.0F;
    std::size_t ramp_remaining_ = 0U;
    std::size_t mix_ramp_remaining_ = 0U;
    bool cleared_while_bypassed_ = true;
};

// Descriptor values and parameter metadata are immutable and available without
// audio-thread work. Numeric ranges/defaults except Intensity 0–10 are project
// choices. State size is a compile-time object-size estimate; memory_bytes()
// reports the actual runtime object size and excludes allocator/runtime costs.
inline constexpr ShimmerVerbDescriptor kShimmerVerbDescriptor{
    "project-shimmer-verb",
    "Shimmer Verb",
    "Reverb",
    kShimmerVerbParameterMetadata.data(),
    kShimmerVerbParameterMetadata.size(),
    "Mono or stereo in/out; stereo channels retain independent fixed DSP state.",
    0U,
    528U,
    "At 48 kHz and project Size 1, dry latency is 0 frames and the first base "
    "reverb return is one 11 ms line (528 frames). The regenerated shimmer "
    "return adds a direction-dependent grain-read interval.",
    sizeof(ShimmerVerb),
};

} // namespace tabletfx
