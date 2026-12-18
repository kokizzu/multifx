#pragma once

#include "tabletfx/effects/shelf_tilt_eq.hpp"

#include <cstddef>
#include <optional>
#include <span>

namespace tabletfx::nam {

struct AmpEqSettings final {
    bool enabled = false;
    float bass_db = 0.0F;
    float mid_db = 0.0F;
    float treble_db = 0.0F;
    bool low_cut_enabled = false;
    bool high_cut_enabled = false;
    float low_cut_hz = 80.0F;
    float high_cut_hz = 8000.0F;
    float low_mid_hz = 250.0F;
    float low_mid_db = 0.0F;
    float low_mid_q = 1.0F;
    float presence_hz = 3000.0F;
    float presence_db = 0.0F;
    float presence_q = 1.0F;
    float depth_db = 0.0F;
    float depth_hz = 100.0F;
};

struct PostProcessingOptions final {
    bool normalization_enabled = false;
    float normalization_trim_db = 0.0F;
    AmpEqSettings amp_eq{};
    // ToneGrid's role is a per-NAM post-inference tilt. This remains distinct
    // from the same project's serial tone-tilt picker effect.
    float tone_tilt_gain_db = 0.0F;
};

// ToneGrid-inspired static correction semantics, independently implemented:
// valid loudness metadata is corrected toward -18 LUFS by at most +/-12 dB;
// a valid manual trim is then added without re-clamping the sum.
[[nodiscard]] float amp_normalization_adjustment_db(
    std::optional<double> loudness_db, float trim_db = 0.0F) noexcept;

[[nodiscard]] bool valid_post_processing_options(
    const PostProcessingOptions& options) noexcept;

// Fixed-state mono post-model DSP. Construct and prepare off the audio thread.
// The NAM model is mono, so processing before its stereo fan-out avoids doing
// the same filter work twice. All samples remain float32; the stage adds no
// block buffering and no fixed sample latency.
class PostProcessor final {
public:
    static constexpr double kTargetLoudnessDb = -18.0;
    static constexpr double kSmoothingSeconds = 0.025;

    [[nodiscard]] bool prepare(
        double sample_rate_hz, std::optional<double> loudness_db,
        const PostProcessingOptions& options) noexcept;
    void process(std::span<float> mono_samples) noexcept;
    [[nodiscard]] float process_sample(float mono_sample) noexcept;
    void reset() noexcept;
    // Audio-thread only. The caller computes the linear gain off callback and
    // publishes it through its lock-free control target. The filter ramps the
    // applied gain over its fixed 20 ms control interval without allocation.
    void set_tone_tilt_target_gain(float linear_gain) noexcept;

    [[nodiscard]] float normalization_adjustment_db() const noexcept {
        return normalization_adjustment_db_;
    }
    // Indicates non-neutral post-processing settings. Tone Tilt state is still
    // advanced at 0 dB so a later live change starts from a warm filter.
    [[nodiscard]] bool active() const noexcept {
        return normalization_active_ || eq_active_ || tone_tilt_active_;
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        return sizeof(*this);
    }
    [[nodiscard]] static constexpr std::size_t fixed_latency_samples() noexcept {
        return 0U;
    }

private:
    struct Biquad final {
        double b0 = 1.0;
        double b1 = 0.0;
        double b2 = 0.0;
        double a1 = 0.0;
        double a2 = 0.0;
        double z1 = 0.0;
        double z2 = 0.0;

        [[nodiscard]] float process(float input) noexcept;
        void clear() noexcept { z1 = 0.0; z2 = 0.0; }
    };

    [[nodiscard]] static bool make_low_shelf(
        double rate, double frequency, double gain_db, Biquad& output) noexcept;
    [[nodiscard]] static bool make_high_shelf(
        double rate, double frequency, double gain_db, Biquad& output) noexcept;
    [[nodiscard]] static bool make_peak(
        double rate, double frequency, double gain_db, double q,
        Biquad& output) noexcept;
    [[nodiscard]] static bool make_low_pass(
        double rate, double frequency, Biquad& output) noexcept;
    [[nodiscard]] static bool make_high_pass(
        double rate, double frequency, Biquad& output) noexcept;
    void append_filter(const Biquad& filter) noexcept;

    double sample_rate_hz_ = 48000.0;
    float normalization_adjustment_db_ = 0.0F;
    float normalization_gain_ = 1.0F;
    float normalization_target_ = 1.0F;
    float normalization_step_ = 0.0F;
    float eq_mix_ = 0.0F;
    float eq_mix_step_ = 0.0F;
    std::size_t normalization_remaining_ = 0U;
    std::size_t eq_mix_remaining_ = 0U;
    std::size_t filter_count_ = 0U;
    bool normalization_active_ = false;
    bool eq_active_ = false;
    bool tone_tilt_active_ = false;
    Biquad filters_[8]{};
    ShelfTiltEQ tone_tilt_{48000.0F, 1U, ShelfTiltMode::ToneTilt,
                           ShelfTiltEQ::kToneTiltPivotHz, 0.0F};
};

} // namespace tabletfx::nam
