#pragma once

#include "tabletfx/effect.hpp"

#include <cstddef>
#include <cstdint>
#include <span>

namespace tabletfx {

// Project-authored fast, stereo-linked gate. It uses a direct peak detector,
// hysteresis, and a short gain ramp to avoid adding lookahead latency or
// discontinuous sample changes. The controls and defaults are project choices;
// this class does not claim to reproduce a commercial gate's settings or DSP.
struct FastHardGateParameters {
    float threshold_db = -55.0F;
    float floor_db = -96.0F;
    float hysteresis_db = 4.0F;
    float attack_ms = 0.2F;
    float hold_ms = 35.0F;
    float release_ms = 30.0F;
};

class FastHardGate final : public Effect {
public:
    explicit FastHardGate(float sample_rate = 48000.0F,
                          FastHardGateParameters parameters = {}) noexcept;

    [[nodiscard]] std::string_view id() const noexcept override {
        return "fast-hard-gate";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override {
        return sizeof(*this);
    }

    void configure(float sample_rate,
                   FastHardGateParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

    [[nodiscard]] FastHardGateParameters parameters() const noexcept {
        return parameters_;
    }

private:
    float sample_rate_ = 48000.0F;
    FastHardGateParameters parameters_{};
    float open_threshold_ = 0.0F;
    float close_threshold_ = 0.0F;
    float floor_gain_ = 0.0F;
    float attack_coefficient_ = 0.0F;
    float release_coefficient_ = 0.0F;
    float gain_ = 0.0F;
    std::size_t hold_duration_samples_ = 0;
    std::size_t hold_remaining_samples_ = 0;
    bool open_ = false;
};

} // namespace tabletfx
