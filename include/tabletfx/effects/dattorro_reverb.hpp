#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace tabletfx {

enum class DattorroReverbMode : std::uint8_t {
    Room,
    Plate,
    Large,
};

struct DattorroReverbParameters {
    DattorroReverbMode mode = DattorroReverbMode::Room;
    float time_seconds = 1.5F;
    float predelay_ms = 12.0F;
    float color_percent = 40.0F;
    float mix_percent = 15.0F;
};

// Independently authored plate-class reverb based on the published Dattorro
// topology: four input allpass diffusers feed two cross-coupled tank halves.
// This is a project-authored design, not a bit-exact implementation or a claim
// of parity with any commercial processor. Delay lengths scale from the paper's
// 29,761 Hz reference. Time is an approximate decay target, not measured RT60.
//
// Storage is allocated at construction. process() and process_bypassed() do
// not allocate. The dry path has no fixed latency; predelay applies only to the
// wet path. Bypass passes dry input and continues processing the existing tail.
// configure() is safe to call between audio callbacks and smoothly ramps the
// affected coefficients over 20 ms without clearing any delay/filter state.
class DattorroReverb final : public Effect {
public:
    DattorroReverb(float sample_rate, std::uint16_t channels,
                   DattorroReverbParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "dattorro-reverb";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] DattorroReverbParameters parameters() const noexcept {
        return parameters_;
    }

    void configure(DattorroReverbParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::size_t kInputDiffuserCount = 4U;

    struct DelayLine {
        std::size_t offset = 0U;
        std::size_t capacity = 1U;
        std::size_t write_index = 0U;
        float base_delay = 1.0F;
    };

    struct Diffuser {
        DelayLine line{};
        float coefficient = 0.0F;
        float target_coefficient = 0.0F;
        float coefficient_step = 0.0F;
    };

    struct TankSide {
        Diffuser first_diffuser{};
        DelayLine long_delay{};
        float damping_state = 0.0F;
        Diffuser second_diffuser{};
        DelayLine output_delay{};
        float return_sample = 0.0F;
    };

    [[nodiscard]] DelayLine allocate_line(float reference_samples,
                                          float extra_samples = 0.0F) noexcept;
    [[nodiscard]] float read_delay(const DelayLine& line,
                                   float delay_samples) const noexcept;
    void write_delay(DelayLine& line, float sample) noexcept;
    [[nodiscard]] float process_diffuser(Diffuser& diffuser, float input,
                                         float delay_samples) noexcept;
    void process_tank(TankSide& side, float input,
                      float modulation_samples) noexcept;
    void update_targets() noexcept;
    void advance_parameters() noexcept;
    void settle_parameters() noexcept;
    void process_internal(std::span<float> interleaved,
                          bool bypassed) noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    DattorroReverbParameters parameters_{};
    std::vector<float> storage_;
    std::size_t storage_samples_ = 0U;
    std::array<Diffuser, kInputDiffuserCount> input_diffusers_{};
    std::array<TankSide, 2U> tanks_{};
    DelayLine predelay_{};
    std::size_t predelay_index_ = 0U;
    float input_color_state_ = 0.0F;
    std::array<float, 2U> lfo_phase_{};

    float predelay_samples_ = 0.0F;
    float target_predelay_samples_ = 0.0F;
    float predelay_step_ = 0.0F;
    float input_color_alpha_ = 0.0F;
    float target_input_color_alpha_ = 0.0F;
    float input_color_alpha_step_ = 0.0F;
    float damping_alpha_ = 0.0F;
    float target_damping_alpha_ = 0.0F;
    float damping_alpha_step_ = 0.0F;
    float feedback_gain_ = 0.0F;
    float target_feedback_gain_ = 0.0F;
    float feedback_gain_step_ = 0.0F;
    float mix_ = 0.0F;
    float target_mix_ = 0.0F;
    float mix_step_ = 0.0F;
    std::size_t ramp_remaining_ = 0U;
    std::size_t ramp_total_ = 1U;
};

} // namespace tabletfx
