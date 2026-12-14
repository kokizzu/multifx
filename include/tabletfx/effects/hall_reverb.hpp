#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstdint>
#include <vector>

namespace tabletfx {

struct HallReverbParameters {
    float decay_seconds = 3.2F;
    float pre_delay_ms = 32.0F;
    float damping_hz = 9000.0F;
    float low_cut_hz = 100.0F;
    float mix = 0.25F;
    float level_db = 0.0F;
    bool spillover = false;
    // Project-only opt-in. The offset is percentage points and leaves base
    // Mix intact; it is applied when configuring the effect.
    bool global_mix_enabled = false;
    float global_mix_offset = 0.0F;
    // Project-authored wet-bus ducking. The Legacy Stadium Ducking model is
    // documented as ducking the complete reverb output, but current Stadium
    // parameter values and detector behavior are not published.
    bool ducking_enabled = false;
    float ducking_threshold_db = -36.0F;
    float ducking_amount_db = 12.0F;
    float ducking_attack_ms = 5.0F;
    float ducking_release_ms = 250.0F;
    // Project-authored control for the existing two allpass diffuser stages.
    // 72% maps to the prior fixed 0.72 coefficient; this is not a Fender range.
    float diffuse_percent = 72.0F;
    // Project-authored control for scaling the Hall reflection times. This is
    // not a published Fender parameter range or calibrated sound match.
    float hall_size_percent = 100.0F;
    // Project-authored first-order shelves on wet reflections. The ranges,
    // coefficient frequencies, curve, and defaults are not Fender settings.
    float low_eq_db = 0.0F;
    float high_eq_db = 0.0F;
    // Project-authored wet-tail low-frequency dispersion. Its crossover,
    // delay, and smoothing are implementation choices, not Fender settings.
    bool dispersion_enabled = false;
    // Project-authored modulation of late comb read positions. The range,
    // fixed rate, and delay excursion are implementation choices, not Fender
    // settings; zero preserves the unmodulated output.
    float modulation_depth_percent = 0.0F;
};

// Project-authored, algorithmic Hall reverb. The dry path has no added
// algorithmic latency; pre-delay affects only the wet path. Storage is fixed
// during construction, and process() never allocates. The tail continues to
// evolve when process() is called at zero mix; reset() clears it immediately.
class HallReverb final : public Effect {
public:
    HallReverb(float sample_rate, std::uint16_t channels,
               HallReverbParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override { return "hall-reverb"; }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] HallReverbParameters parameters() const noexcept { return parameters_; }
    void configure(HallReverbParameters parameters) noexcept;
    void process(std::span<float> interleaved, std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    struct DelayLine {
        std::size_t offset = 0;
        std::size_t nominal_length = 1;
        // Fixed ring capacity sized for the full supported Hall Size range.
        std::size_t length = 1;
        std::size_t index = 0;
        float damping_state = 0.0F;
        float feedback = 0.0F;
        float feedback_target = 0.0F;
        float feedback_step = 0.0F;
    };

    void update_targets() noexcept;
    void advance_parameters() noexcept;
    void process_internal(std::span<float> interleaved, bool bypassed) noexcept;
    [[nodiscard]] float read_predelay(std::uint16_t channel, float input) noexcept;
    [[nodiscard]] float process_comb(DelayLine& line, float input,
                                     float size_scale,
                                     float modulation_offset_samples) noexcept;
    [[nodiscard]] float process_diffuser(DelayLine& line, float input,
                                        float size_scale) noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    HallReverbParameters parameters_{};
    float target_decay_seconds_ = 3.2F;
    float highpass_alpha_ = 0.0F;
    float target_highpass_alpha_ = 0.0F;
    float highcut_alpha_ = 0.0F;
    float target_highcut_alpha_ = 0.0F;
    float predelay_samples_ = 0.0F;
    float target_predelay_samples_ = 0.0F;
    float mix_ = 0.25F;
    float target_mix_ = 0.25F;
    float hall_size_scale_ = 1.0F;
    float target_hall_size_scale_ = 1.0F;
    float diffuser_coefficient_ = 0.72F;
    float target_diffuser_coefficient_ = 0.72F;
    float low_eq_alpha_ = 0.0F;
    float high_eq_alpha_ = 0.0F;
    float low_eq_gain_ = 1.0F;
    float target_low_eq_gain_ = 1.0F;
    float high_eq_gain_ = 1.0F;
    float target_high_eq_gain_ = 1.0F;
    float dispersion_alpha_ = 0.0F;
    float dispersion_mix_ = 0.0F;
    float target_dispersion_mix_ = 0.0F;
    float modulation_phase_ = 0.0F;
    float modulation_phase_increment_ = 0.0F;
    float modulation_depth_samples_ = 0.0F;
    float target_modulation_depth_samples_ = 0.0F;
    float level_ = 1.0F;
    float target_level_ = 1.0F;
    float ducking_threshold_ = 0.015848932F;
    float ducking_min_gain_ = 0.251188636F;
    float ducking_attack_coefficient_ = 0.0F;
    float ducking_release_coefficient_ = 0.0F;
    float ducking_envelope_ = 0.0F;
    float highpass_step_ = 0.0F;
    float highcut_step_ = 0.0F;
    float predelay_step_ = 0.0F;
    float mix_step_ = 0.0F;
    float hall_size_scale_step_ = 0.0F;
    float diffuser_coefficient_step_ = 0.0F;
    float low_eq_gain_step_ = 0.0F;
    float high_eq_gain_step_ = 0.0F;
    float dispersion_step_ = 0.0F;
    float modulation_depth_step_ = 0.0F;
    float level_step_ = 0.0F;
    std::size_t parameter_ramp_remaining_ = 0;
    std::size_t parameter_ramp_total_ = 1;
    std::vector<float> storage_;
    std::vector<float> dispersion_storage_;
    std::size_t predelay_capacity_ = 1;
    std::array<std::size_t, 2> predelay_offset_{};
    std::array<std::size_t, 2> predelay_index_{};
    std::array<float, 2> input_previous_{};
    std::array<float, 2> highpass_previous_{};
    std::array<float, 2> low_eq_state_{};
    std::array<float, 2> high_eq_state_{};
    std::array<float, 2> dispersion_low_state_{};
    std::array<std::size_t, 2> dispersion_index_{};
    std::size_t dispersion_delay_samples_ = 1;
    std::size_t dispersion_capacity_ = 2;
    std::array<DelayLine, 12> combs_{};
    std::array<DelayLine, 4> diffusers_{};
    bool wet_eq_active_ = false;
    bool dispersion_active_ = false;
    std::uint8_t wet_eq_reseed_mask_ = 0U;
    bool bypass_cleared_ = true;
};

} // namespace tabletfx
