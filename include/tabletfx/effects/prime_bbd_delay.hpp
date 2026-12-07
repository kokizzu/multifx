#pragma once

#include "tabletfx/effect.hpp"

#include <cstddef>
#include <cstdint>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

enum class PrimeBbdDelayMode : std::uint8_t {
    classic,
    mod,
};

// Project-authored control values. HeadRush's Prime v5.1 notes name the
// Classic/Mod choices and describe qualitative differences, but publish no
// BBD Delay numeric ranges, defaults, circuit topology, or parameter table.
// These values and mappings are local design choices, not Prime settings.
struct PrimeBbdDelayParameters {
    PrimeBbdDelayMode mode = PrimeBbdDelayMode::classic;
    float delay_ms = 350.0F;
    float feedback = 0.35F;
    float mix = 0.25F;
};

// Bounded, project-authored delay control-role experiment based on the
// qualitative Prime Classic/Mod description. It is not a bucket-brigade
// circuit model, a recreation of firmware v5.0, or a claim of HeadRush DSP or
// sound parity. The ring is allocated in the constructor and never resized.
// configure() is a control-thread operation; process() uses fixed state only,
// with no allocation or lock. The dry path has zero fixed sample latency.
// Project Mix and Feedback gains move linearly to new targets over 5 ms; this
// control response is a project choice, not a Prime firmware time constant.
// Processing must be serialized with configure()/reset(). The first valid
// process call fixes the instance to mono or stereo; later layout changes are
// ignored to avoid reinterpreting stale samples from the other ring channel.
class PrimeBbdDelay final : public Effect {
public:
    static constexpr float maximum_delay_ms = 2000.0F;
    static constexpr float control_transition_ms = 5.0F;

    explicit PrimeBbdDelay(float sample_rate = 48000.0F,
                           PrimeBbdDelayParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "prime-bbd-delay";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    // Project ranges: delay 1–2000 ms, Feedback and Mix 0–1. Invalid enum or
    // non-finite values revert to safe project defaults. This changes control
    // state only and does not allocate; call outside process().
    void configure(PrimeBbdDelayParameters parameters) noexcept;

    [[nodiscard]] PrimeBbdDelayParameters parameters() const noexcept {
        return parameters_;
    }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr float minimum_sample_rate = 8000.0F;
    static constexpr float maximum_sample_rate = 192000.0F;

    [[nodiscard]] static float bounded(float value, float fallback,
                                       float minimum, float maximum) noexcept;
    void prepare_controls() noexcept;

    float sample_rate_ = 48000.0F;
    std::size_t capacity_frames_ = 0;
    std::size_t write_frame_ = 0;
    std::size_t frames_since_reset_ = 0;
    std::uint16_t channels_ = 0;
    std::vector<float> storage_;
    PrimeBbdDelayParameters parameters_{};
    float dry_gain_ = 0.75F;
    float wet_gain_ = 0.25F;
    float feedback_gain_ = 0.10045F;
    float current_dry_gain_ = 0.75F;
    float current_wet_gain_ = 0.25F;
    float current_feedback_gain_ = 0.10045F;
    float dry_gain_step_ = 0.0F;
    float wet_gain_step_ = 0.0F;
    float feedback_gain_step_ = 0.0F;
    std::size_t delay_frames_ = 16800;
    std::uint16_t transition_frames_remaining_ = 0U;
    bool controls_initialized_ = false;
};

} // namespace tabletfx
