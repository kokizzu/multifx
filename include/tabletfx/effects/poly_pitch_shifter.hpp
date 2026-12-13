#pragma once

#include "tabletfx/effect.hpp"

#include <cstddef>
#include <cstdint>
#include <memory>
#include <string_view>

namespace tabletfx {

enum class PolyPitchShifterProfile : std::uint8_t {
    EcoV1,
    BalancedV1,
    HighQualityV1,
};

struct PolyPitchShifterProfileInfo {
    std::string_view backend_id;
    std::string_view backend_version;
    std::string_view profile_id;
    std::uint32_t analysis_window_samples;
    std::uint32_t processing_block_samples;
    std::uint32_t analysis_hop_samples;
    std::uint32_t algorithmic_latency_samples;
};

// Polyphonic pitch transposition using the pinned stftPitchShift engine.
// FFT/window state is prepared in the constructor; process() uses fixed-size
// blocks and performs no allocation after construction.
//
// Fractal Audio's November 2026 Blocks Guide (printed pp. 4–5, 86) lists a
// Pitch-block Global Mix opt-in and a shared ±50% Effects Mix offset, but does
// not publish the Pitch block's exact offset equation. This project uses an
// additive percentage-point offset, clamped to [0, 1]. It is project-authored
// behavior, not a Fractal setting or mix-law parity claim. The current FM9
// downloads page lists firmware v12.0 for FM9 Original/Turbo; installed
// firmware and exact Mark II Turbo applicability are unknown.
class PolyPitchShifter final : public Effect {
public:
    // The backend version is the Git tree hash of the vendored implementation,
    // not an upstream tag. Update it whenever third_party/stft-pitch-shift
    // changes. Profile settings are project-authored quality/latency choices.
    [[nodiscard]] static constexpr PolyPitchShifterProfileInfo profile_info()
        noexcept {
        return profile_info(PolyPitchShifterProfile::BalancedV1);
    }

    [[nodiscard]] static constexpr PolyPitchShifterProfileInfo profile_info(
        PolyPitchShifterProfile profile) noexcept {
        switch (profile) {
        case PolyPitchShifterProfile::EcoV1:
            return {
                "tabletfx.stft-pitch-shift.rfft-phase-vocoder",
                "git-tree-9095a1f818252c327d74a69679e4bed3b367358c",
                "stft-1024-window-64-block-32-hop-v1",
                1024U,
                64U,
                32U,
                128U,
            };
        case PolyPitchShifterProfile::HighQualityV1:
            return {
                "tabletfx.stft-pitch-shift.rfft-phase-vocoder",
                "git-tree-9095a1f818252c327d74a69679e4bed3b367358c",
                "stft-4096-window-256-block-128-hop-v1",
                4096U,
                256U,
                128U,
                512U,
            };
        case PolyPitchShifterProfile::BalancedV1:
            break;
        }
        return {
            "tabletfx.stft-pitch-shift.rfft-phase-vocoder",
            "git-tree-9095a1f818252c327d74a69679e4bed3b367358c",
            "stft-2048-window-128-block-64-hop-v1",
            2048U,
            128U,
            64U,
            256U,
        };
    }

    explicit PolyPitchShifter(float sample_rate = 48000.0F,
                              std::uint16_t channels = 2,
                              float max_shift_semitones = 12.0F,
                              PolyPitchShifterProfile profile =
                                  PolyPitchShifterProfile::BalancedV1);
    ~PolyPitchShifter() override;

    PolyPitchShifter(const PolyPitchShifter&) = delete;
    PolyPitchShifter& operator=(const PolyPitchShifter&) = delete;
    PolyPitchShifter(PolyPitchShifter&&) = delete;
    PolyPitchShifter& operator=(PolyPitchShifter&&) = delete;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "poly-pitch-shifter";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] float pitch_semitones() const noexcept { return pitch_semitones_; }
    // Project-authored base wet mix: 0.0 returns only the aligned original
    // input, 1.0 returns only the shifted signal. Global Mix never overwrites
    // this stored base value. The default preserves existing fully shifted
    // output.
    [[nodiscard]] float mix() const noexcept { return mix_; }
    [[nodiscard]] float effective_mix() const noexcept { return effective_mix_; }
    // Project-authored post-mix output level, inspired by the Level control
    // named for the older Helix/HX Poly Pitch model. This does not claim the
    // same range or control mapping as Helix Stadium.
    [[nodiscard]] float level_db() const noexcept { return level_db_; }
    [[nodiscard]] bool global_mix_enabled() const noexcept {
        return global_mix_enabled_;
    }
    [[nodiscard]] float global_mix_offset_percentage_points() const noexcept {
        return global_mix_offset_percentage_points_;
    }
    [[nodiscard]] float max_shift_semitones() const noexcept {
        return max_shift_semitones_;
    }
    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }
    [[nodiscard]] PolyPitchShifterProfile profile() const noexcept {
        return profile_;
    }
    [[nodiscard]] std::uint16_t channels() const noexcept { return channels_; }
    [[nodiscard]] float algorithmic_latency_ms() const noexcept;
    [[nodiscard]] std::uint32_t analysis_block_samples() const noexcept;
    [[nodiscard]] std::uint32_t analysis_interval_samples() const noexcept;

    // Range is limited to the per-instance maximum (±12 by default, or the
    // explicit ±24/±60 profiles for wider-range processors). Parameter updates
    // are intended to be applied by the audio thread or while processing is
    // stopped.
    // Maps an expression position to a target pitch: 0 is unison and 1
    // reaches the selected target. Both values saturate to this instance's
    // supported range; NaN inputs leave the current pitch unchanged.
    void set_expression_position(float target_semitones, float position) noexcept;

    void set_pitch_semitones(float semitones) noexcept;
    void set_mix(float mix) noexcept;
    // Project-authored, latency-aligned mix ramp. Existing callers retain the
    // immediate set_mix() behavior; multi-voice controls may request smoothing.
    void set_mix_smoothed(float mix, std::uint32_t ramp_frames) noexcept;
    void set_level_db(float level_db) noexcept;
    // Project-authored spectral-envelope controls. Formant correction uses a
    // 1 ms cepstral lifter; the shift rescales that envelope independently of
    // the pitch-shifted excitation. Both are off/neutral by default.
    void set_formant_controls(bool correction_enabled,
                              float formant_shift_semitones) noexcept;
    void set_global_mix_enabled(bool enabled) noexcept;
    void set_global_mix_offset_percentage_points(float percentage_points) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
    float sample_rate_;
    std::uint16_t channels_;
    float max_shift_semitones_;
    PolyPitchShifterProfile profile_;
    float pitch_semitones_ = 0.0F;
    float mix_ = 1.0F;
    float effective_mix_ = 1.0F;
    float effective_mix_target_ = 1.0F;
    float mix_ramp_step_ = 0.0F;
    std::uint32_t mix_ramp_remaining_ = 0U;
    float level_db_ = 0.0F;
    float level_gain_ = 1.0F;
    bool formant_correction_enabled_ = false;
    float formant_shift_semitones_ = 0.0F;
    bool global_mix_enabled_ = false;
    float global_mix_offset_percentage_points_ = 0.0F;

    void update_effective_mix() noexcept;
};

} // namespace tabletfx
