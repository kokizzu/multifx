#pragma once

#include "tabletfx/effect.hpp"

#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace tabletfx {

struct FractalReverseDelayParameters {
    // Project limits are 80 ms–2 s. The guide documents Delay Time but does not
    // specify this project's range or default.
    float time_ms = 250.0F;
    // Project-authored overlap setting; the Blocks Guide describes this as
    // extending recording beyond the window so reverse snippets can crossfade.
    float crossfade_ms = 12.0F;
    float feedback = 0.15F;
    float mix = 0.25F;
    float level_db = 0.0F;
    bool run = true;
    bool trigger_restart = true;
};

// Project-authored continuous reverse-snippet delay inspired by the FM9 Blocks
// Guide. It uses overlapping captured windows, reverses each window, and uses an
// linear overlap at the joins. This is not Fractal DSP or settings parity.
// The dry path has no fixed latency; the wet path begins after the selected
// window length. Bounded storage is prepared at construction/control updates;
// process() allocates nothing and performs no locking.
class FractalReverseDelay final : public Effect {
public:
    explicit FractalReverseDelay(
        float sample_rate = 48000.0F,
        FractalReverseDelayParameters parameters = {});

    [[nodiscard]] std::string_view id() const noexcept override {
        return "fractal-reverse-delay";
    }
    [[nodiscard]] std::size_t memory_bytes() const noexcept override;

    // Configuration may grow the delay history outside the audio callback.
    // It returns false and retains the prior settings if bounded storage cannot
    // be prepared. The audio callback itself never allocates.
    bool configure(FractalReverseDelayParameters parameters) noexcept;
    [[nodiscard]] FractalReverseDelayParameters parameters() const noexcept {
        return parameters_;
    }
    [[nodiscard]] std::size_t wet_latency_frames() const noexcept {
        return segment_frames_;
    }
    [[nodiscard]] float sample_rate() const noexcept { return sample_rate_; }

    void process(std::span<float> interleaved,
                 std::uint16_t channels) noexcept override;
    void reset() noexcept override;

private:
    static constexpr std::uint16_t kMaximumChannels = 2U;
    static constexpr float kMinimumSampleRate = 8000.0F;
    static constexpr float kMaximumSampleRate = 192000.0F;
    static constexpr float kMinimumTimeMs = 80.0F;
    static constexpr float kMaximumTimeMs = 2000.0F;
    static constexpr float kMaximumFeedback = 0.85F;
    static constexpr float kMaximumMix = 1.0F;
    static constexpr std::size_t kMaximumFramesPerWindow = 384001U;

    [[nodiscard]] float sample_at(std::uint64_t frame,
                                  std::uint16_t channel) const noexcept;
    void update_window();

    float sample_rate_ = 48000.0F;
    FractalReverseDelayParameters parameters_{};
    std::vector<float> input_ring_;
    std::size_t ring_capacity_frames_ = 0U;
    std::size_t segment_frames_ = 12000U;
    std::size_t overlap_frames_ = 576U;
    std::size_t hop_frames_ = 11424U;
    std::uint64_t processed_frames_ = 0U;
    bool previous_run_ = false;
    std::uint16_t active_channels_ = 0U;
    float feedback_linear_ = 0.15F;
    float mix_ = 0.25F;
    float level_linear_ = 1.0F;
};

} // namespace tabletfx
