#include "tabletfx/effects/prime_global_eq.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <new>
#include <span>

using tabletfx::effects::PrimeGlobalEq;
using tabletfx::effects::PrimeGlobalEqConfig;
using tabletfx::effects::PrimeGlobalEqEdgeMode;

#ifdef assert
#undef assert
#endif
#define assert(...)                                                         \
    do {                                                                    \
        if (!static_cast<bool>((__VA_ARGS__))) {                            \
            std::fprintf(stderr, "TEST FAILURE: %s (%s:%d)\n",             \
                         #__VA_ARGS__, __FILE__, __LINE__);                 \
            std::abort();                                                   \
        }                                                                   \
    } while (false)

namespace {

std::atomic<std::size_t> allocation_count{0U};
constexpr float kSampleRate = 48000.0F;
constexpr float kPi = 3.14159265358979323846F;

template <std::size_t Size>
void fill_sine(std::array<float, Size>& samples, const float frequency_hz,
               const float amplitude) {
    for (std::size_t i = 0U; i < Size; ++i) {
        samples[i] = amplitude * std::sin(
            2.0F * kPi * frequency_hz * static_cast<float>(i) / kSampleRate);
    }
}

float rms(std::span<const float> samples) {
    double energy = 0.0;
    for (const float sample : samples) {
        energy += static_cast<double>(sample) * sample;
    }
    return static_cast<float>(std::sqrt(energy / samples.size()));
}

void test_default_and_separate_output_levels() {
    PrimeGlobalEq eq(kSampleRate);
    assert(eq.config().xlr.eq_on == false);
    assert(eq.config().quarter_inch.eq_on == false);
    assert(eq.config().xlr.level_db == 0.0F);
    assert(eq.config().quarter_inch.level_db == 0.0F);
    assert(eq.memory_bytes() == sizeof(eq));

    std::array<float, 512> input{};
    for (std::size_t i = 0U; i < input.size(); ++i) {
        input[i] = 0.2F * std::sin(2.0F * kPi * 440.0F *
                                  static_cast<float>(i) / kSampleRate);
    }
    auto xlr = input;
    auto quarter = input;
    eq.process_xlr(xlr, 1U);
    eq.process_quarter_inch(quarter, 1U);
    assert(xlr == input);
    assert(quarter == input);

    PrimeGlobalEqConfig config;
    config.xlr.level_db = -6.0F;
    eq.configure(config);
    xlr = input;
    quarter = input;
    eq.process_xlr(xlr, 1U);
    eq.process_quarter_inch(quarter, 1U);
    const float expected_gain = std::pow(10.0F, -6.0F / 20.0F);
    for (std::size_t i = 0U; i < input.size(); ++i) {
        assert(std::abs(xlr[i] - input[i] * expected_gain) < 2.0e-7F);
        assert(quarter[i] == input[i]);
    }
}

void test_four_band_shelf_peak_and_cut_response() {
    PrimeGlobalEqConfig config;
    config.xlr.eq_on = true;
    config.xlr.bands[0].frequency_hz = 120.0F;
    config.xlr.bands[0].gain_db = 12.0F;
    config.xlr.bands[1].frequency_hz = 500.0F;
    config.xlr.bands[1].gain_db = 0.0F;
    config.xlr.bands[2].frequency_hz = 2400.0F;
    config.xlr.bands[2].gain_db = 0.0F;
    config.xlr.bands[3].frequency_hz = 8000.0F;
    config.xlr.bands[3].gain_db = 0.0F;

    std::array<float, 16384> low{};
    std::array<float, 16384> high{};
    fill_sine(low, 50.0F, 0.25F);
    fill_sine(high, 4000.0F, 0.25F);
    PrimeGlobalEq shelf(kSampleRate, config);
    shelf.process_xlr(low, 1U);
    shelf.process_xlr(high, 1U);
    const std::size_t half = low.size() / 2U;
    const float low_ratio = rms(std::span<const float>(low.data() + half,
                                                       low.size() - half)) /
        0.25F / 0.70710678F;
    const float high_ratio = rms(std::span<const float>(high.data() + half,
                                                        high.size() - half)) /
        0.25F / 0.70710678F;
    assert(low_ratio > 2.5F);
    assert(high_ratio > 0.85F && high_ratio < 1.15F);

    config.xlr.bands[0].gain_db = 0.0F;
    config.xlr.low_band_mode = PrimeGlobalEqEdgeMode::Cut;
    config.xlr.bands[0].frequency_hz = 240.0F;
    PrimeGlobalEq low_cut(kSampleRate, config);
    std::array<float, 16384> bass{};
    std::array<float, 16384> mid{};
    fill_sine(bass, 45.0F, 0.25F);
    fill_sine(mid, 1000.0F, 0.25F);
    low_cut.process_xlr(bass, 1U);
    low_cut.process_xlr(mid, 1U);
    const float bass_rms = rms(std::span<const float>(bass.data() + half,
                                                      bass.size() - half));
    const float mid_rms = rms(std::span<const float>(mid.data() + half,
                                                     mid.size() - half));
    assert(bass_rms < mid_rms * 0.12F);

    config.xlr.low_band_mode = PrimeGlobalEqEdgeMode::Shelf;
    config.xlr.high_band_mode = PrimeGlobalEqEdgeMode::Cut;
    config.xlr.bands[3].frequency_hz = 1000.0F;
    PrimeGlobalEq high_cut(kSampleRate, config);
    std::array<float, 16384> treble{};
    fill_sine(treble, 8000.0F, 0.25F);
    high_cut.process_xlr(treble, 1U);
    const float treble_rms = rms(std::span<const float>(treble.data() + half,
                                                        treble.size() - half));
    assert(treble_rms < mid_rms * 0.25F);

    config.xlr.high_band_mode = PrimeGlobalEqEdgeMode::Shelf;
    config.xlr.bands[1].gain_db = 8.0F;
    config.xlr.bands[1].quality = 1.0F;
    PrimeGlobalEq peak(kSampleRate, config);
    std::array<float, 16384> peak_tone{};
    fill_sine(peak_tone, 500.0F, 0.25F);
    peak.process_xlr(peak_tone, 1U);
    const float peak_rms = rms(std::span<const float>(
        peak_tone.data() + half, peak_tone.size() - half));
    assert(peak_rms > mid_rms * 1.8F);
}

void test_stereo_partition_reset_and_bus_independence() {
    PrimeGlobalEqConfig config;
    config.xlr.eq_on = true;
    config.xlr.low_band_mode = PrimeGlobalEqEdgeMode::Cut;
    config.xlr.high_band_mode = PrimeGlobalEqEdgeMode::Shelf;
    config.xlr.bands[0].frequency_hz = 100.0F;
    config.xlr.bands[3].gain_db = 5.0F;
    config.xlr.level_db = -2.0F;
    config.quarter_inch.level_db = 3.0F;

    std::array<float, 4096> input{};
    for (std::size_t frame = 0U; frame < input.size() / 2U; ++frame) {
        input[frame * 2U] = 0.3F * std::sin(
            2.0F * kPi * 180.0F * static_cast<float>(frame) / kSampleRate);
        input[frame * 2U + 1U] = 0.2F * std::sin(
            2.0F * kPi * 660.0F * static_cast<float>(frame) / kSampleRate);
    }
    auto whole_audio = input;
    auto partitioned_audio = input;
    PrimeGlobalEq whole(kSampleRate, config);
    PrimeGlobalEq partitioned(kSampleRate, config);
    whole.process_xlr(whole_audio, 2U);

    std::size_t offset_frames = 0U;
    const std::size_t total_frames = partitioned_audio.size() / 2U;
    for (const std::size_t block_frames : {1U, 7U, 64U, 255U, 31U, 512U}) {
        const std::size_t frames = std::min(
            block_frames, total_frames - offset_frames);
        partitioned.process_xlr(
            std::span<float>(partitioned_audio.data() + offset_frames * 2U,
                             frames * 2U),
            2U);
        offset_frames += frames;
        if (offset_frames == total_frames) break;
    }
    if (offset_frames < total_frames) {
        partitioned.process_xlr(
            std::span<float>(partitioned_audio.data() + offset_frames * 2U,
                             (total_frames - offset_frames) * 2U),
            2U);
    }
    assert(whole_audio == partitioned_audio);

    whole.reset();
    auto reset_audio = input;
    whole.process_xlr(reset_audio, 2U);
    assert(whole_audio == reset_audio);

    whole.reset();
    auto xlr = input;
    auto quarter = input;
    whole.process_xlr(xlr, 2U);
    whole.process_quarter_inch(quarter, 2U);
    assert(xlr == reset_audio);
    assert(std::abs(quarter[100] - input[100] * std::pow(10.0F, 3.0F / 20.0F)) <
           2.0e-6F);
}

void test_bounds_invalid_inputs_and_no_allocation() {
    PrimeGlobalEqConfig config;
    config.xlr.eq_on = true;
    config.xlr.level_db = 100.0F;
    config.xlr.low_band_mode = static_cast<PrimeGlobalEqEdgeMode>(99U);
    config.xlr.high_band_mode = static_cast<PrimeGlobalEqEdgeMode>(99U);
    config.xlr.bands[0].frequency_hz = std::numeric_limits<float>::infinity();
    config.xlr.bands[0].gain_db = std::numeric_limits<float>::quiet_NaN();
    config.xlr.bands[0].quality = -4.0F;
    PrimeGlobalEq eq(8000.0F, config);
    assert(eq.config().xlr.level_db == 12.0F);
    assert(eq.config().xlr.low_band_mode == PrimeGlobalEqEdgeMode::Shelf);
    assert(eq.config().xlr.high_band_mode == PrimeGlobalEqEdgeMode::Shelf);
    assert(eq.config().xlr.bands[0].frequency_hz == 90.0F);
    assert(eq.config().xlr.bands[0].gain_db == 0.0F);
    assert(eq.config().xlr.bands[0].quality == 0.25F);
    assert(eq.config().xlr.bands[3].frequency_hz <= 3600.0F);

    std::array<float, 1024> audio{};
    fill_sine(audio, 440.0F, 0.1F);
    audio[12] = std::numeric_limits<float>::quiet_NaN();
    allocation_count.store(0U, std::memory_order_relaxed);
    eq.process_xlr(audio, 1U);
    assert(allocation_count.load(std::memory_order_relaxed) == 0U);
    for (const float sample : audio) {
        assert(std::isfinite(sample));
    }

    std::array<float, 32> unsupported{};
    unsupported.fill(0.25F);
    const auto original = unsupported;
    eq.process_xlr(unsupported, 3U);
    assert(unsupported == original);
}

}  // namespace

void* operator new(const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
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
    test_default_and_separate_output_levels();
    test_four_band_shelf_peak_and_cut_response();
    test_stereo_partition_reset_and_bus_independence();
    test_bounds_invalid_inputs_and_no_allocation();
    std::fprintf(stdout, "All TabletFX Prime Global EQ tests passed.\n");
    return 0;
}
