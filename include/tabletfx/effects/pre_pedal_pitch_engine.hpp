#pragma once

#include "tabletfx/effects/poly_pitch_shifter.hpp"

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <span>
#include <vector>

namespace tabletfx {

enum class PrePedalPitchMode : std::uint8_t {
    Off,
    Transpose,
    Octaver,
};

struct PrePedalPitchParameters final {
    PrePedalPitchMode mode = PrePedalPitchMode::Off;
    std::int32_t semitones = 0;
    float dry_percent = 100.0F;
    float down_percent = 50.0F;
    float up_percent = 0.0F;
};

[[nodiscard]] bool valid_pre_pedal_pitch_parameters(
    const PrePedalPitchParameters& parameters) noexcept;

// A pre-effect-chain pitch stage. It stays outside the effect picker. All
// shifter state, a 128-sample active-path alignment delay, and scratch storage
// are created in the constructor. Off stays immediate/zero-latency while the
// delay warms in the background; transitions crossfade direct input to aligned
// pitch output without a silent block. The audio path allocates and locks
// nothing. Stereo is preserved while dry and folds to dual-mono only while the
// mono pitch shifter is audible.
class PrePedalPitchEngine final {
public:
    explicit PrePedalPitchEngine(
        float sample_rate = 48000.0F,
        std::uint32_t maximum_block_frames = 1024U);
    ~PrePedalPitchEngine();

    PrePedalPitchEngine(const PrePedalPitchEngine&) = delete;
    PrePedalPitchEngine& operator=(const PrePedalPitchEngine&) = delete;

    [[nodiscard]] bool set_parameters(
        const PrePedalPitchParameters& parameters) noexcept;
    [[nodiscard]] PrePedalPitchParameters parameters() const noexcept;

    // Mono float input/output, in place. Off is immediate and zero-latency.
    // Handles variable blocks larger than prepared scratch capacity.
    void process(std::span<float> mono) noexcept;
    // Accepts mono or stereo float buses. Stereo is preserved in the dry path
    // and folds to dual-mono while a pitch voice is audible.
    void process_interleaved(std::span<float> interleaved,
                             std::uint16_t channels) noexcept;
    void reset() noexcept;

    [[nodiscard]] std::uint32_t latency_samples() const noexcept;
    [[nodiscard]] std::size_t memory_bytes() const noexcept;
    [[nodiscard]] std::uint32_t maximum_block_frames() const noexcept {
        return maximum_block_frames_;
    }

private:
    enum class Phase : std::uint8_t {
        Idle,
        Warmup,
        FadeIn,
        Active,
        FadeOut,
        PendingWarmup,
    };

    void apply_requested_mode(const PrePedalPitchParameters& parameters) noexcept;
    void start_warmup(PrePedalPitchMode mode,
                      std::int32_t semitones) noexcept;
    void start_fade_in() noexcept;
    void start_fade_out(PrePedalPitchMode next_mode,
                        std::int32_t next_semitones) noexcept;
    void process_chunk(std::span<float> mono,
                       std::span<const float> delayed_dry,
                       const PrePedalPitchParameters& parameters) noexcept;
    [[nodiscard]] float process_dry_delay(float input) noexcept;
    [[nodiscard]] float next_smoothed(float& current, float target,
                                      float& step,
                                      std::uint32_t& remaining) noexcept;

    float sample_rate_ = 48000.0F;
    std::uint32_t maximum_block_frames_ = 1024U;
    std::uint32_t transition_frames_ = 480U;
    std::uint32_t warmup_frames_ = 0U;
    std::uint32_t dry_delay_position_ = 0U;
    PrePedalPitchMode active_mode_ = PrePedalPitchMode::Off;
    PrePedalPitchMode pending_mode_ = PrePedalPitchMode::Off;
    std::int32_t active_semitones_ = 0;
    std::int32_t pending_semitones_ = 0;
    PrePedalPitchMode last_requested_mode_ = PrePedalPitchMode::Off;
    std::int32_t last_requested_semitones_ = 0;
    Phase phase_ = Phase::Idle;
    float wet_mix_ = 0.0F;
    float wet_mix_step_ = 0.0F;
    std::uint32_t wet_mix_remaining_ = 0U;
    float dry_gain_ = 1.0F;
    float dry_target_ = 1.0F;
    float dry_gain_step_ = 0.0F;
    std::uint32_t dry_gain_remaining_ = 0U;
    float down_gain_ = 0.5F;
    float down_target_ = 0.5F;
    float down_gain_step_ = 0.0F;
    std::uint32_t down_gain_remaining_ = 0U;
    float up_gain_ = 0.0F;
    float up_target_ = 0.0F;
    float up_gain_step_ = 0.0F;
    std::uint32_t up_gain_remaining_ = 0U;

    // One lock-free 32-bit snapshot: mode (2), semitone offset (6), then
    // three 0.5%-resolution levels (8 bits each).
    std::atomic<std::uint32_t> requested_parameters_{
        (24U << 2U) | (200U << 8U) | (100U << 16U)};

    std::unique_ptr<PolyPitchShifter> voice_a_;
    std::unique_ptr<PolyPitchShifter> voice_b_;
    std::vector<float> raw_scratch_;
    std::vector<float> voice_a_scratch_;
    std::vector<float> voice_b_scratch_;
    std::vector<float> delayed_dry_scratch_;
    std::vector<float> wet_candidate_scratch_;
    std::vector<float> wet_mix_scratch_;
    std::vector<float> dry_delay_left_;
    std::vector<float> dry_delay_right_;
};

} // namespace tabletfx
