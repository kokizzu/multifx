#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace tabletfx {

struct ChamberReverbParameters {
    // Project-authored ranges/defaults; they are not copied from a hardware
    // model. The effect is deliberately disabled by default in the chain.
    float mix = 0.22F;
    float decay_seconds = 1.35F;
    float pre_delay_ms = 8.0F;
    float size = 0.75F;
    float diffusion = 0.72F;
    float early_level = 0.40F;
    float damping_hz = 8000.0F;
    float low_cut_hz = 80.0F;
    float level_db = 0.0F;
    bool spillover = false;
    float late_level = 1.0F;
    float early_decay = 0.0F;
    float early_diffusion = 0.0F;
    float early_diffusion_time_ms = 2.0F;
    float late_input_mix = 0.0F;
    float stereo_spacing_ms = 0.0F;
};

// Project-authored compact chamber ambience. It uses independent early
// reflection taps and a short, four-line orthogonal feedback-delay network;
// it is distinct from the project's Schroeder Room and longer Hall designs.
// The dry path has no algorithmic latency. All state is allocated during
// construction and process() performs no allocation.
class ChamberReverb final : public Effect {
public:
    ChamberReverb(float sample_rate, std::uint16_t channels,
                  ChamberReverbParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "chamber-reverb";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] ChamberReverbParameters parameters() const noexcept {
        return parameters_;
    }
    void configure(ChamberReverbParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kMaximumChannels = 2U;
    static constexpr std::size_t kFeedbackLinesPerChannel = 4U;
    static constexpr std::size_t kDiffusersPerChannel = 2U;
    static constexpr std::size_t kFeedbackLineCount =
        kMaximumChannels * kFeedbackLinesPerChannel;
    static constexpr std::size_t kDiffuserCount =
        kMaximumChannels * kDiffusersPerChannel;

    struct DelayLine {
        std::size_t offset = 0U;
        std::size_t length = 1U;
        std::size_t index = 0U;
        float nominal_delay_samples = 1.0F;
        float damping_state = 0.0F;
        float feedback = 0.0F;
        float feedback_target = 0.0F;
        float feedback_step = 0.0F;
    };

    void update_targets() noexcept;
    void advance_parameters() noexcept;
    void settle_parameters() noexcept;
    void process_internal(std::span<float> interleaved,
                          bool bypassed) noexcept;
    [[nodiscard]] float process_channel(float input,
                                        std::uint16_t channel) noexcept;
    [[nodiscard]] float read_input_history(std::uint16_t channel,
                                           float delay_samples) const noexcept;
    [[nodiscard]] float read_delay(const DelayLine& line,
                                   float delay_samples) const noexcept;
    [[nodiscard]] float process_diffuser(DelayLine& line,
                                         float input) noexcept;
    void clear_tail_state() noexcept;
    [[nodiscard]] static float safe_sample(float sample) noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    ChamberReverbParameters parameters_{};
    std::vector<float> storage_;
    std::size_t input_history_capacity_ = 1U;
    std::array<std::size_t, kMaximumChannels> input_history_offset_{};
    std::array<std::size_t, kMaximumChannels> input_history_index_{};
    std::array<DelayLine, kFeedbackLineCount> feedback_lines_{};
    std::array<DelayLine, kDiffuserCount> diffusers_{};
    std::array<float, kMaximumChannels> highpass_input_state_{};
    std::array<float, kMaximumChannels> highpass_output_state_{};

    float predelay_samples_ = 0.0F;
    float predelay_target_samples_ = 0.0F;
    float size_ = 0.75F;
    float size_target_ = 0.75F;
    float diffusion_ = 0.72F;
    float diffusion_target_ = 0.72F;
    float early_level_ = 0.40F;
    float early_level_target_ = 0.40F;
    float late_level_ = 1.0F;
    float late_level_target_ = 1.0F;
    float early_decay_ = 0.0F;
    float early_decay_target_ = 0.0F;
    float early_diffusion_ = 0.0F;
    float early_diffusion_target_ = 0.0F;
    float early_diffusion_time_samples_ = 96.0F;
    float early_diffusion_time_target_samples_ = 96.0F;
    float late_input_mix_ = 0.0F;
    float late_input_mix_target_ = 0.0F;
    float stereo_spacing_samples_ = 0.0F;
    float stereo_spacing_target_samples_ = 0.0F;
    float mix_ = 0.22F;
    float mix_target_ = 0.22F;
    float level_ = 1.0F;
    float level_target_ = 1.0F;
    float damping_alpha_ = 0.0F;
    float damping_target_alpha_ = 0.0F;
    float low_cut_alpha_ = 0.0F;
    float low_cut_target_alpha_ = 0.0F;
    float predelay_step_ = 0.0F;
    float size_step_ = 0.0F;
    float diffusion_step_ = 0.0F;
    float early_level_step_ = 0.0F;
    float late_level_step_ = 0.0F;
    float early_decay_step_ = 0.0F;
    float early_diffusion_step_ = 0.0F;
    float early_diffusion_time_step_ = 0.0F;
    float late_input_mix_step_ = 0.0F;
    float stereo_spacing_step_ = 0.0F;
    float mix_step_ = 0.0F;
    float level_step_ = 0.0F;
    float damping_alpha_step_ = 0.0F;
    float low_cut_alpha_step_ = 0.0F;
    std::size_t parameter_ramp_remaining_ = 0U;
    std::size_t parameter_ramp_total_ = 1U;
    bool bypass_cleared_ = false;
};

} // namespace tabletfx
