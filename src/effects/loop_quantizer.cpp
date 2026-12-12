#include "tabletfx/effects/loop_quantizer.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace tabletfx::effects {

LoopQuantizer::LoopQuantizer(double sample_rate_hz) noexcept {
    set_sample_rate(sample_rate_hz);
}

void LoopQuantizer::set_sample_rate(double sample_rate_hz) noexcept {
    if (!std::isfinite(sample_rate_hz)) {
        return;
    }
    const double bounded = std::clamp(
        sample_rate_hz, static_cast<double>(kMinimumSampleRate),
        static_cast<double>(kMaximumSampleRate));
    sample_rate_hz_ = static_cast<std::uint32_t>(std::llround(bounded));
}

void LoopQuantizer::set_bpm(double bpm) noexcept {
    if (!std::isfinite(bpm)) {
        return;
    }
    const double bounded = std::clamp(bpm, 40.0, 300.0);
    bpm_millibpm_ = static_cast<std::uint32_t>(std::llround(bounded * 1000.0));
}

void LoopQuantizer::set_subdivision(
    LoopBeatSubdivision subdivision) noexcept {
    if (valid_subdivision(subdivision)) {
        subdivision_ = subdivision;
    }
}

std::uint64_t LoopQuantizer::frames_until_next_boundary(
    std::uint64_t absolute_frame) const noexcept {
    if (!enabled_) {
        return 0U;
    }

    return frames_until_grid_boundary(absolute_frame, grid_numerator(),
                                      grid_denominator());
}

std::uint64_t LoopQuantizer::frames_until_next_bar_boundary(
    std::uint64_t absolute_frame) const noexcept {
    constexpr std::uint64_t kQuarterNotesPerBar = 4U;
    const std::uint64_t bar_numerator =
        grid_numerator() * kQuarterNotesPerBar;
    return frames_until_grid_boundary(absolute_frame, bar_numerator,
                                      bpm_millibpm_);
}

std::uint64_t LoopQuantizer::frames_until_grid_boundary(
    std::uint64_t absolute_frame, const std::uint64_t numerator,
    const std::uint64_t denominator) const noexcept {
    if (numerator == 0U || denominator == 0U) return 0U;

    const std::uint64_t index =
        approximate_grid_index(absolute_frame, numerator, denominator);
    const std::uint64_t boundary =
        boundary_frame(index, numerator, denominator);
    // Rounding an ideal boundary to an integer sample can put it just before
    // the frame-derived index. Treat that rounded sample as the boundary and
    // check the following grid point before saturating.
    if (boundary >= absolute_frame) {
        return boundary - absolute_frame;
    }

    if (index == std::numeric_limits<std::uint64_t>::max()) {
        return std::numeric_limits<std::uint64_t>::max() - absolute_frame;
    }
    const std::uint64_t next_boundary =
        boundary_frame(index + 1U, numerator, denominator);
    if (next_boundary >= absolute_frame) {
        return next_boundary - absolute_frame;
    }

    // Supported grid intervals are at least 266 frames, so the nearest-frame
    // rounding above can shift the estimated index by at most one. Reaching
    // this fallback would mean a future configuration changed that invariant;
    // keep the result bounded instead of returning an underflowed distance.
    return std::numeric_limits<std::uint64_t>::max() - absolute_frame;
}

bool LoopQuantizer::valid_subdivision(
    LoopBeatSubdivision subdivision) noexcept {
    switch (subdivision) {
        case LoopBeatSubdivision::quarter_note:
        case LoopBeatSubdivision::eighth_note:
        case LoopBeatSubdivision::sixteenth_note:
        case LoopBeatSubdivision::eighth_note_triplet:
        case LoopBeatSubdivision::sixteenth_note_triplet:
            return true;
    }
    return false;
}

std::uint32_t LoopQuantizer::subdivision_denominator(
    LoopBeatSubdivision subdivision) noexcept {
    switch (subdivision) {
        case LoopBeatSubdivision::quarter_note:
            return 1U;
        case LoopBeatSubdivision::eighth_note:
            return 2U;
        case LoopBeatSubdivision::sixteenth_note:
            return 4U;
        case LoopBeatSubdivision::eighth_note_triplet:
            return 3U;
        case LoopBeatSubdivision::sixteenth_note_triplet:
            return 6U;
    }
    return 1U;
}

std::uint64_t LoopQuantizer::grid_numerator() const noexcept {
    return static_cast<std::uint64_t>(sample_rate_hz_) * 60'000U;
}

std::uint64_t LoopQuantizer::grid_denominator() const noexcept {
    return static_cast<std::uint64_t>(bpm_millibpm_) *
           subdivision_denominator(subdivision_);
}

std::uint64_t LoopQuantizer::boundary_frame(
    const std::uint64_t grid_index, const std::uint64_t numerator,
    const std::uint64_t denominator) noexcept {
    const std::uint64_t whole_grids = grid_index / denominator;
    const std::uint64_t partial_grids = grid_index % denominator;
    constexpr std::uint64_t maximum =
        std::numeric_limits<std::uint64_t>::max();

    if (whole_grids > maximum / numerator) {
        return maximum;
    }
    const std::uint64_t whole_frames = whole_grids * numerator;
    // For record grids, partial_grids < 1,800,000 and numerator <= 23.04e9.
    // For 4/4 bars, partial_grids < 300,000 and numerator <= 92.16e9. Both
    // products stay below uint64_t's limit for supported settings.
    const std::uint64_t partial_product = partial_grids * numerator;
    std::uint64_t partial_frames = partial_product / denominator;
    const std::uint64_t remainder = partial_product % denominator;
    if (remainder * 2U >= denominator && partial_frames < maximum) {
        ++partial_frames;
    }
    if (partial_frames > maximum - whole_frames) {
        return maximum;
    }
    return whole_frames + partial_frames;
}

std::uint64_t LoopQuantizer::approximate_grid_index(
    const std::uint64_t absolute_frame, const std::uint64_t numerator,
    const std::uint64_t denominator) noexcept {
    const std::uint64_t whole_frames = absolute_frame / numerator;
    const std::uint64_t remainder_frames = absolute_frame % numerator;
    // The quotient form avoids multiplying the potentially large absolute
    // frame counter by denominator. The supported bounds keep both products
    // below uint64_t's limit.
    return whole_frames * denominator +
           (remainder_frames * denominator) / numerator;
}

}  // namespace tabletfx::effects
