#pragma once

#include <cstdint>

namespace tabletfx::effects {

// Project-authored loop-recording grid choices. XRecer documents that its
// XR1 Looper can quantize loop start/end to a selected beat, but does not
// publish the available divisions or defaults. These options are not claims
// about XR1's exact choices or implementation.
enum class LoopBeatSubdivision : std::uint8_t {
    quarter_note = 0,
    eighth_note = 1,
    sixteenth_note = 2,
    eighth_note_triplet = 3,
    sixteenth_note_triplet = 4,
};

// Stateless timing helper for scheduling a loop event at the next beat-grid
// boundary. Tempo is stored in millibpm and boundaries are calculated from a
// monotonically increasing absolute frame counter, so callback/block
// partitioning cannot accumulate timing drift. Do not pass a loop-local play
// position that resets to zero at wrap. Configuration bounds and defaults are
// project choices, not published hardware ranges. This class owns no audio
// memory and performs no allocation. HeadRush Prime v5.0 documents a recording
// start on the next bar while its Drum Machine is playing; its separate
// `Quantize Changes` setting syncs loop tempo and does not document start/end
// boundary snapping. This helper does not claim Prime parameter or timing
// parity.
class LoopQuantizer final {
public:
    explicit LoopQuantizer(double sample_rate_hz = 48000.0) noexcept;

    void set_enabled(bool enabled) noexcept { enabled_ = enabled; }
    void set_sample_rate(double sample_rate_hz) noexcept;
    void set_bpm(double bpm) noexcept;
    void set_subdivision(LoopBeatSubdivision subdivision) noexcept;

    [[nodiscard]] bool enabled() const noexcept { return enabled_; }
    [[nodiscard]] std::uint32_t sample_rate_hz() const noexcept {
        return sample_rate_hz_;
    }
    [[nodiscard]] double bpm() const noexcept {
        return static_cast<double>(bpm_millibpm_) / 1000.0;
    }
    [[nodiscard]] LoopBeatSubdivision subdivision() const noexcept {
        return subdivision_;
    }

    // Return zero when disabled or already on a (sample-rounded) boundary.
    // Otherwise return the exact positive frame count to the next boundary.
    // If that boundary lies beyond uint64_t frame space, the result saturates
    // at the remaining representable frame count.
    [[nodiscard]] std::uint64_t frames_until_next_boundary(
        std::uint64_t absolute_frame) const noexcept;

    // Project-authored 4/4 measure boundary for speed changes. This uses the
    // configured sample rate and BPM independently of the record-grid enable
    // flag and selected record subdivision.
    [[nodiscard]] std::uint64_t frames_until_next_bar_boundary(
        std::uint64_t absolute_frame) const noexcept;

private:
    static constexpr std::uint32_t kDefaultSampleRate = 48000U;
    static constexpr std::uint32_t kMinimumSampleRate = 8000U;
    static constexpr std::uint32_t kMaximumSampleRate = 384000U;
    static constexpr std::uint32_t kDefaultBpmMilli = 120000U;
    static constexpr std::uint32_t kMinimumBpmMilli = 40000U;
    static constexpr std::uint32_t kMaximumBpmMilli = 300000U;

    [[nodiscard]] static bool valid_subdivision(
        LoopBeatSubdivision subdivision) noexcept;
    [[nodiscard]] static std::uint32_t subdivision_denominator(
        LoopBeatSubdivision subdivision) noexcept;
    [[nodiscard]] std::uint64_t grid_numerator() const noexcept;
    [[nodiscard]] std::uint64_t grid_denominator() const noexcept;
    [[nodiscard]] std::uint64_t frames_until_grid_boundary(
        std::uint64_t absolute_frame, std::uint64_t numerator,
        std::uint64_t denominator) const noexcept;
    [[nodiscard]] static std::uint64_t boundary_frame(
        std::uint64_t grid_index, std::uint64_t numerator,
        std::uint64_t denominator) noexcept;
    [[nodiscard]] static std::uint64_t approximate_grid_index(
        std::uint64_t absolute_frame, std::uint64_t numerator,
        std::uint64_t denominator) noexcept;

    std::uint32_t sample_rate_hz_ = kDefaultSampleRate;
    std::uint32_t bpm_millibpm_ = kDefaultBpmMilli;
    LoopBeatSubdivision subdivision_ = LoopBeatSubdivision::quarter_note;
    bool enabled_ = false;
};

}  // namespace tabletfx::effects
