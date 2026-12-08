#pragma once

#include "tabletfx/effect.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace tabletfx {

// The November 2026 Fractal Blocks Guide names Reverb Size and Decay Time for
// Plex Verb but supplies no numeric bounds or defaults. These values and the
// normalized size mapping below are project-authored controls, not Fractal
// settings or an emulation claim.
struct PlexVerbParameters {
    // Project range 0..1, default 0.5. Maps to the project's bounded delay span.
    float reverb_size = 0.5F;
    // Project range 0.2..12 seconds, default 3 seconds.
    float decay_seconds = 3.0F;
    // Project range 0..1, default 0.25; linear dry/wet crossfade. A settled
    // Mix of 0 passes finite input samples through sample-exactly; only the
    // feedback-network excitation uses the bounded wet-input level.
    float mix = 0.25F;
    // Project-authored block-bypass tail policy. Off clears the network when
    // bypassed; On processes its existing tail with no new wet input.
    bool spillover = false;
};

class PlexVerb final : public Effect {
public:
    // Supports mono or stereo at 8..384 kHz. The feedback buffers are allocated
    // once at construction and are bounded by the project maximum delay span.
    explicit PlexVerb(float sample_rate = 48000.0F,
                      std::uint16_t channels = 2,
                      PlexVerbParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "plex-verb";
    }
    [[nodiscard]] PlexVerbParameters parameters() const noexcept {
        return parameters_;
    }
    void configure(PlexVerbParameters parameters) noexcept;
    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void process_bypassed(std::span<float> interleaved,
                          std::uint16_t channels) noexcept override;
    void reset() noexcept override;
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

private:
    static constexpr std::size_t kLineCount = 4U;
    static constexpr std::size_t kMaximumChannels = 2U;
    static constexpr std::size_t kMaximumSlots =
        kLineCount * kMaximumChannels;

    [[nodiscard]] std::size_t slot(std::uint16_t channel,
                                   std::size_t line) const noexcept;
    [[nodiscard]] float read_delay(std::size_t slot_index,
                                   float delay_samples) const noexcept;
    void update_targets() noexcept;
    void advance_parameters() noexcept;
    void process_impl(std::span<float> interleaved, std::uint16_t channels,
                      bool bypassed) noexcept;
    [[nodiscard]] static float finite_or(float value,
                                         float fallback) noexcept;

    float sample_rate_;
    std::uint16_t channels_;
    std::size_t ring_capacity_ = 0U;
    std::size_t write_frame_ = 0U;
    std::vector<float> storage_;
    PlexVerbParameters parameters_{};

    std::array<float, kMaximumSlots> delay_samples_{};
    std::array<float, kMaximumSlots> delay_target_samples_{};
    std::array<float, kMaximumSlots> delay_step_{};
    std::array<float, kMaximumSlots> feedback_gain_{};
    std::array<float, kMaximumSlots> feedback_target_{};
    std::array<float, kMaximumSlots> feedback_step_{};
    std::array<float, kMaximumSlots> damping_state_{};

    float mix_ = 0.25F;
    float mix_step_ = 0.0F;
    std::size_t parameter_ramp_total_ = 0U;
    std::size_t parameter_ramp_remaining_ = 0U;
    float damping_alpha_ = 0.0F;
    bool cleared_while_bypassed_ = true;
};

} // namespace tabletfx
