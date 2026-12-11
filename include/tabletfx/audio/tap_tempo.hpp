#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>

namespace tabletfx::audio {

enum class TapTempoResult : std::uint8_t {
    first_tap,
    accepted,
    too_fast,
    too_slow,
};

// Fixed-storage tap interval estimator shared by interactive host controls.
// Timestamps are monotonic milliseconds; accepted tempos are 20–300 BPM.
class TapTempoEstimator final {
public:
    [[nodiscard]] TapTempoResult tap(std::uint64_t timestamp_ms,
                                     unsigned& bpm) noexcept {
        if (!has_last_tap_) {
            has_last_tap_ = true;
            last_tap_ms_ = timestamp_ms;
            return TapTempoResult::first_tap;
        }

        const std::uint64_t interval_ms = timestamp_ms >= last_tap_ms_
            ? timestamp_ms - last_tap_ms_
            : 0U;
        last_tap_ms_ = timestamp_ms;
        if (interval_ms < minimum_interval_ms) {
            interval_count_ = 0U;
            return TapTempoResult::too_fast;
        }
        if (interval_ms > maximum_interval_ms) {
            interval_count_ = 0U;
            return TapTempoResult::too_slow;
        }

        if (interval_count_ < intervals_ms_.size()) {
            intervals_ms_[interval_count_++] = interval_ms;
        } else {
            std::move(intervals_ms_.begin() + 1, intervals_ms_.end(),
                      intervals_ms_.begin());
            intervals_ms_.back() = interval_ms;
        }

        auto sorted = intervals_ms_;
        std::sort(sorted.begin(), sorted.begin() +
                                  static_cast<std::ptrdiff_t>(interval_count_));
        const std::size_t middle = interval_count_ / 2U;
        const double median_ms = interval_count_ % 2U == 0U
            ? (static_cast<double>(sorted[middle - 1U]) +
               static_cast<double>(sorted[middle])) * 0.5
            : static_cast<double>(sorted[middle]);
        bpm = static_cast<unsigned>(std::lround(60000.0 / median_ms));
        return TapTempoResult::accepted;
    }

    void reset() noexcept {
        has_last_tap_ = false;
        last_tap_ms_ = 0U;
        interval_count_ = 0U;
    }

    static constexpr std::uint64_t minimum_interval_ms = 200U;
    static constexpr std::uint64_t maximum_interval_ms = 3000U;

private:
    bool has_last_tap_ = false;
    std::uint64_t last_tap_ms_ = 0U;
    std::array<std::uint64_t, 4U> intervals_ms_{};
    std::size_t interval_count_ = 0U;
};

} // namespace tabletfx::audio
