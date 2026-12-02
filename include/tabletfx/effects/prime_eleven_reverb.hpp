#pragma once

#include "tabletfx/effects/hall_reverb.hpp"

#include <cstdint>

namespace tabletfx {

struct PrimeElevenReverbParameters {
    // Prime's guide names Decay, Tone, Pre-Delay, Mix, and Tails. The guide's
    // displayed values are examples, not published bounds or defaults. All
    // values and mappings below are project-authored and do not claim Prime DSP
    // or sound parity.
    float decay_seconds = 3.0F; // Project range: 0.5..12 s.
    float tone = 0.55F;         // Project range: 0..1, mapped to wet damping.
    float pre_delay_ms = 20.0F; // Project range: 0..120 ms.
    float mix = 0.25F;          // Project range: 0..1.
    bool tails = true;
};

// Project-authored Prime Eleven Reverb control-role implementation. It reuses
// TabletFX's existing HallReverb engine and therefore is not a HeadRush Eleven
// Reverb algorithm, DSP, or sound emulation. The dry path has zero algorithmic
// latency; pre-delay affects only the wet path. Engine memory is allocated in
// construction and processing is allocation-free.
class PrimeElevenReverb final : public Effect {
public:
    explicit PrimeElevenReverb(float sample_rate = 48000.0F,
                               std::uint16_t channels = 2,
                               PrimeElevenReverbParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "prime-eleven-reverb";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;
    [[nodiscard]] const PrimeElevenReverbParameters& parameters() const noexcept {
        return parameters_;
    }

    void configure(PrimeElevenReverbParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    float sample_rate_;
    HallReverb engine_;
    PrimeElevenReverbParameters parameters_{};
};

} // namespace tabletfx
