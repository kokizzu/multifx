#include "tabletfx/effects/loop_quantizer.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <string>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

std::uint64_t expected_boundary(std::uint64_t grid_index,
                               std::uint64_t numerator,
                               std::uint64_t denominator) {
    return (grid_index * numerator + denominator / 2U) / denominator;
}

void test_default_disabled_and_exact_or_mid_beat_countdown() {
    using namespace tabletfx::effects;
    LoopQuantizer quantizer;
    require(!quantizer.enabled(), "quantizer must default to disabled");
    require(quantizer.frames_until_next_boundary(1'000U) == 0U,
            "disabled quantizer must return immediately");

    quantizer.set_enabled(true);
    quantizer.set_bpm(120.0);
    quantizer.set_subdivision(LoopBeatSubdivision::quarter_note);
    require(quantizer.frames_until_next_boundary(0U) == 0U,
            "frame zero is an exact grid boundary");
    require(quantizer.frames_until_next_boundary(24'000U) == 0U,
            "one quarter note at 120 BPM is an exact boundary");
    require(quantizer.frames_until_next_boundary(1U) == 23'999U,
            "countdown immediately after frame zero is incorrect");
    require(quantizer.frames_until_next_boundary(12'000U) == 12'000U,
            "mid-beat countdown is incorrect");

    quantizer.set_subdivision(LoopBeatSubdivision::eighth_note);
    require(quantizer.frames_until_next_boundary(12'000U) == 0U,
            "eighth-note boundary was not recognized");
    require(quantizer.frames_until_next_boundary(12'001U) == 11'999U,
            "eighth-note mid-grid countdown is incorrect");

    quantizer.set_subdivision(LoopBeatSubdivision::sixteenth_note_triplet);
    require(quantizer.frames_until_next_boundary(4'000U) == 0U,
            "sixteenth-note triplet boundary was not recognized");
}

void test_next_four_four_bar_boundary_uses_tempo_without_record_quantize() {
    using namespace tabletfx::effects;
    LoopQuantizer quantizer(8'000.0);
    quantizer.set_bpm(120.0);
    require(!quantizer.enabled(),
            "speed-change bar timing must not require record quantization");
    require(quantizer.frames_until_next_bar_boundary(0U) == 0U &&
                quantizer.frames_until_next_bar_boundary(1U) == 15'999U &&
                quantizer.frames_until_next_bar_boundary(15'999U) == 1U &&
                quantizer.frames_until_next_bar_boundary(16'000U) == 0U &&
                quantizer.frames_until_next_bar_boundary(16'001U) == 15'999U,
            "4/4 measure countdown must use the local BPM from frame zero");

    constexpr std::uint64_t sample_rate = 44'100U;
    constexpr std::uint64_t bpm_millibpm = 123'457U;
    constexpr std::uint64_t numerator = sample_rate * 60'000U * 4U;
    constexpr std::uint64_t denominator = bpm_millibpm;
    quantizer.set_sample_rate(static_cast<double>(sample_rate));
    quantizer.set_bpm(123.457);
    const std::uint64_t first_bar =
        expected_boundary(1U, numerator, denominator);
    const std::uint64_t second_bar =
        expected_boundary(2U, numerator, denominator);
    require(quantizer.frames_until_next_bar_boundary(first_bar - 1U) == 1U &&
                quantizer.frames_until_next_bar_boundary(first_bar) == 0U &&
                quantizer.frames_until_next_bar_boundary(first_bar + 1U) ==
                    second_bar - first_bar - 1U,
            "fractional 4/4 bars must stay sample-rounded and phase-stable");

    const std::uint64_t maximum = std::numeric_limits<std::uint64_t>::max();
    require(quantizer.frames_until_next_bar_boundary(maximum - 1U) == 1U &&
                quantizer.frames_until_next_bar_boundary(maximum) == 0U,
            "bar countdown must saturate safely at uint64 frame limits");
}

void test_fractional_grid_is_absolute_and_partition_independent() {
    using namespace tabletfx::effects;
    constexpr std::uint64_t sample_rate = 44'100U;
    constexpr std::uint64_t bpm_millibpm = 123'457U;
    constexpr std::uint64_t numerator = sample_rate * 60'000U;
    constexpr std::uint64_t denominator = bpm_millibpm;
    LoopQuantizer quantizer(static_cast<double>(sample_rate));
    quantizer.set_bpm(123.457);
    quantizer.set_enabled(true);

    const std::uint64_t first_boundary =
        expected_boundary(1U, numerator, denominator);
    const std::uint64_t second_boundary =
        expected_boundary(2U, numerator, denominator);
    require(quantizer.frames_until_next_boundary(1U) == first_boundary - 1U,
            "fractional first grid interval was rounded incorrectly");
    require(quantizer.frames_until_next_boundary(first_boundary) == 0U,
            "fractional beat boundary was not recognized exactly");
    require(quantizer.frames_until_next_boundary(first_boundary - 1U) == 1U,
            "one frame before a fractional boundary must count down one");
    require(quantizer.frames_until_next_boundary(first_boundary + 1U) ==
                second_boundary - first_boundary - 1U,
            "fractional boundary sequence accumulated timing drift");

    // Query identical absolute frame positions reached through different
    // callback partitions. The helper has no mutable phase to accumulate.
    constexpr std::array<std::uint64_t, 7U> partitions{
        13U, 97U, 256U, 61U, 389U, 1'024U, 37U};
    std::uint64_t frame = 0U;
    std::size_t partition_index = 0U;
    for (std::size_t boundary_index = 0U; boundary_index < 1'000U;
         ++boundary_index) {
        const std::uint64_t boundary = expected_boundary(
            boundary_index, numerator, denominator);
        while (frame < boundary) {
            const std::uint64_t remaining = boundary - frame;
            frame += std::min(partitions[partition_index % partitions.size()],
                              remaining);
            ++partition_index;
        }
        require(quantizer.frames_until_next_boundary(frame) == 0U,
                "partitioned traversal changed an absolute grid boundary");
        const std::uint64_t probe = frame + 17U;
        const std::uint64_t expected_next = expected_boundary(
            boundary_index + 1U, numerator, denominator);
        require(quantizer.frames_until_next_boundary(probe) ==
                    expected_next - probe,
                "partitioned traversal changed the next-boundary result");
    }
}

void test_rounded_down_boundary_and_loop_position_wrap() {
    using namespace tabletfx::effects;
    // This project-selected configuration yields a 266 2/3-frame grid.
    // Boundary 2 rounds down to sample 533, so deriving the grid index only
    // from floor(frame / ideal_interval) must still recognize it exactly.
    LoopQuantizer quantizer(8'000.0);
    quantizer.set_bpm(300.0);
    quantizer.set_subdivision(LoopBeatSubdivision::sixteenth_note_triplet);
    quantizer.set_enabled(true);

    constexpr std::uint64_t numerator = 8'000U * 60'000U;
    constexpr std::uint64_t denominator = 300'000U * 6U;
    const std::uint64_t second_boundary =
        expected_boundary(2U, numerator, denominator);
    const std::uint64_t third_boundary =
        expected_boundary(3U, numerator, denominator);
    require(second_boundary == 533U,
            "test setup no longer creates the rounded-down boundary");
    require(quantizer.frames_until_next_boundary(second_boundary) == 0U,
            "rounded-down grid boundary was not recognized exactly");
    require(quantizer.frames_until_next_boundary(second_boundary - 1U) == 1U,
            "frame immediately before rounded-down boundary is incorrect");
    require(quantizer.frames_until_next_boundary(second_boundary + 1U) ==
                third_boundary - second_boundary - 1U,
            "frame immediately after rounded-down boundary chose wrong grid");

    // The loop-local playhead wraps from 299 to 0 here, while the caller's
    // absolute frame clock advances from 299 to 300. Quantization remains
    // continuous when the absolute clock is supplied.
    constexpr std::uint64_t loop_length_frames = 300U;
    const std::uint64_t before_wrap = loop_length_frames - 1U;
    const std::uint64_t after_wrap = loop_length_frames;
    require(quantizer.frames_until_next_boundary(after_wrap) + 1U ==
                quantizer.frames_until_next_boundary(before_wrap),
            "absolute-frame countdown changed across loop-position wrap");
}

void test_all_subdivisions_and_uint64_frame_saturation() {
    using namespace tabletfx::effects;
    LoopQuantizer quantizer(48'000.0);
    quantizer.set_enabled(true);
    quantizer.set_bpm(120.0);

    quantizer.set_subdivision(LoopBeatSubdivision::sixteenth_note);
    require(quantizer.frames_until_next_boundary(6'000U) == 0U &&
                quantizer.frames_until_next_boundary(6'001U) == 5'999U,
            "sixteenth-note subdivision did not use the expected grid");

    quantizer.set_subdivision(LoopBeatSubdivision::eighth_note_triplet);
    require(quantizer.frames_until_next_boundary(8'000U) == 0U &&
                quantizer.frames_until_next_boundary(8'001U) == 7'999U,
            "eighth-note triplet subdivision did not use the expected grid");

    quantizer.set_subdivision(LoopBeatSubdivision::sixteenth_note_triplet);
    require(quantizer.frames_until_next_boundary(4'000U) == 0U &&
                quantizer.frames_until_next_boundary(4'001U) == 3'999U,
            "sixteenth-note triplet subdivision did not use the expected grid");

    quantizer.set_subdivision(LoopBeatSubdivision::quarter_note);
    const std::uint64_t maximum = std::numeric_limits<std::uint64_t>::max();
    require(quantizer.frames_until_next_boundary(maximum - 1U) == 1U,
            "next-boundary countdown did not saturate at frame-space edge");
    require(quantizer.frames_until_next_boundary(maximum) == 0U,
            "frame-space saturation did not return a bounded result");
}

void test_bounded_configuration_and_nonfinite_fallback() {
    using namespace tabletfx::effects;
    LoopQuantizer quantizer(1'000.0);
    require(quantizer.sample_rate_hz() == 8'000U,
            "sample rate below range was not clamped");
    quantizer.set_sample_rate(500'000.0);
    require(quantizer.sample_rate_hz() == 384'000U,
            "sample rate above range was not clamped");
    quantizer.set_sample_rate(std::numeric_limits<double>::quiet_NaN());
    require(quantizer.sample_rate_hz() == 384'000U,
            "NaN sample rate must preserve the last valid rate");
    quantizer.set_sample_rate(std::numeric_limits<double>::infinity());
    require(quantizer.sample_rate_hz() == 384'000U,
            "infinite sample rate must preserve the last valid rate");

    quantizer.set_bpm(1.0);
    require(quantizer.bpm() == 40.0,
            "BPM below range was not clamped");
    quantizer.set_bpm(999.0);
    require(quantizer.bpm() == 300.0,
            "BPM above range was not clamped");
    quantizer.set_bpm(std::numeric_limits<double>::quiet_NaN());
    require(quantizer.bpm() == 300.0,
            "NaN BPM must preserve the last valid tempo");
    quantizer.set_bpm(std::numeric_limits<double>::infinity());
    require(quantizer.bpm() == 300.0,
            "infinite BPM must preserve the last valid tempo");

    quantizer.set_subdivision(static_cast<LoopBeatSubdivision>(255U));
    require(quantizer.subdivision() == LoopBeatSubdivision::quarter_note,
            "invalid subdivision must preserve the last valid choice");
}

void test_queries_do_not_allocate() {
    using namespace tabletfx::effects;
    LoopQuantizer quantizer(44'100.0);
    quantizer.set_bpm(123.457);
    quantizer.set_subdivision(LoopBeatSubdivision::sixteenth_note);
    quantizer.set_enabled(true);

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    std::uint64_t total = 0U;
    for (std::uint64_t frame = 1U; frame <= 100'000U; frame += 31U) {
        total += quantizer.frames_until_next_boundary(frame);
        total += quantizer.frames_until_next_bar_boundary(frame);
    }
    count_allocations.store(false, std::memory_order_release);
    require(total > 0U, "test queries were unexpectedly optimized away");
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "quantizer queries must not allocate");
}

}  // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_default_disabled_and_exact_or_mid_beat_countdown();
        test_next_four_four_bar_boundary_uses_tempo_without_record_quantize();
        test_fractional_grid_is_absolute_and_partition_independent();
        test_rounded_down_boundary_and_loop_position_wrap();
        test_all_subdivisions_and_uint64_frame_saturation();
        test_bounded_configuration_and_nonfinite_fallback();
        test_queries_do_not_allocate();
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
