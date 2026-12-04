#include "tabletfx/effects.hpp"
#include "sweep_delay_cpp_reference.hpp"

#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <vector>

namespace {

struct ErrorStats {
    double squared_error = 0.0;
    float max_absolute = 0.0F;
    std::uint32_t max_ulp = 0;
    std::size_t samples = 0;
    std::size_t differing_samples = 0;
};

void record_error(ErrorStats& stats, float goose, float reference) {
    const float delta = goose - reference;
    stats.max_absolute = std::max(stats.max_absolute, std::abs(delta));
    stats.squared_error += static_cast<double>(delta) * delta;
    ++stats.samples;
    if (goose == reference) return;
    ++stats.differing_samples;
    const auto ordered_bits = [](float value) {
        const std::uint32_t bits = std::bit_cast<std::uint32_t>(value);
        return (bits & 0x80000000U) != 0U
            ? 0x80000000U - (bits & 0x7fffffffU)
            : 0x80000000U + bits;
    };
    const std::uint32_t goose_bits = ordered_bits(goose);
    const std::uint32_t reference_bits = ordered_bits(reference);
    const std::uint32_t ulp = goose_bits > reference_bits
        ? goose_bits - reference_bits : reference_bits - goose_bits;
    stats.max_ulp = std::max(stats.max_ulp, ulp);
}

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

std::vector<float> input_signal(std::size_t samples, std::uint32_t seed) {
    std::vector<float> result(samples);
    for (std::size_t i = 0; i < samples; ++i) {
        const float n = static_cast<float>((i * 37U + seed * 19U) % 997U);
        result[i] = 0.37F * std::sin(n * 0.0173F) +
                    0.21F * std::cos(n * 0.0071F);
    }
    if (samples > 17U) result[17] = std::numeric_limits<float>::quiet_NaN();
    return result;
}

void compare_block(tabletfx::SweepDelay& goose,
                   tabletfx::SweepDelayCppReference& reference,
                   std::vector<float>& source, std::uint16_t channels,
                   std::size_t block_frames, ErrorStats& stage,
                   ErrorStats& total) {
    for (std::size_t offset = 0; offset < source.size();) {
        const std::size_t frame_count = std::min(
            block_frames, (source.size() - offset) / channels);
        const std::size_t count = frame_count * channels;
        if (count == 0) break;
        std::vector<float> left(source.begin() + static_cast<std::ptrdiff_t>(offset),
                                source.begin() + static_cast<std::ptrdiff_t>(offset + count));
        std::vector<float> right = left;
        goose.process(left, channels);
        reference.process(right, channels);
        for (std::size_t i = 0; i < count; ++i) {
            record_error(stage, left[i], right[i]);
            record_error(total, left[i], right[i]);
        }
        offset += count;
    }
}

void compare_profile(float sample_rate, std::uint16_t channels,
                     float max_delay_ms, tabletfx::SweepDelayParameters params,
                     std::uint32_t seed, ErrorStats& total) {
    tabletfx::SweepDelay goose(sample_rate, channels, max_delay_ms, params);
    tabletfx::SweepDelayCppReference reference(sample_rate, channels,
                                               max_delay_ms, params);
    ErrorStats initial;
    ErrorStats configured;
    ErrorStats reset_errors;
    auto first = input_signal(24001U * channels, seed);
    compare_block(goose, reference, first, channels, 127U, initial, total);

    params.time_ms = max_delay_ms * 0.73F;
    params.feedback = 0.82F;
    params.mix = 0.77F;
    params.start_hz = 150.0F;
    params.stop_hz = 9000.0F;
    params.resonance_q = 3.7F;
    params.rate_hz = 2.25F;
    params.phase_degrees = 233.0F;
    params.waveform = tabletfx::SweepDelayWaveform::triangle;
    params.filter_type = tabletfx::SweepDelayFilterType::highpass;
    params.sweep_rate_mode = tabletfx::DelayTimeMode::tempo_sync;
    params.sweep_tempo_bpm = 137.0F;
    params.sweep_tempo_division = tabletfx::DelayDivision::eighth_triplet;
    goose.configure(params);
    reference.configure(params);
    auto second = input_signal(4097U * channels, seed + 1U);
    compare_block(goose, reference, second, channels, 64U, configured, total);

    goose.reset();
    reference.reset();
    auto reset_input = input_signal(2049U * channels, seed + 2U);
    compare_block(goose, reference, reset_input, channels, 128U,
                  reset_errors, total);

    require(initial.max_absolute == 0.0F,
            "default SweepDelay output should remain bit-exact");
    require(reset_errors.max_absolute == 0.0F,
            "reset SweepDelay output should remain bit-exact");
    require(configured.max_absolute <= 3.0e-8F,
            "dynamic SweepDelay output exceeded the measured parity tolerance");
}

} // namespace

int main() {
    try {
        ErrorStats total;
        tabletfx::SweepDelayParameters defaults;
        compare_profile(48000.0F, 2, 2000.0F, defaults, 1U, total);

        tabletfx::SweepDelayParameters filters;
        filters.waveform = tabletfx::SweepDelayWaveform::square;
        filters.filter_type = tabletfx::SweepDelayFilterType::lowpass;
        filters.sweep_rate_mode = tabletfx::DelayTimeMode::tempo_sync;
        filters.sweep_tempo_division = tabletfx::DelayDivision::quarter;
        compare_profile(44100.0F, 1, 650.0F, filters, 7U, total);

        const double rms = total.samples == 0 ? 0.0 :
            std::sqrt(total.squared_error / static_cast<double>(total.samples));
        std::cout << std::setprecision(9)
                  << "SweepDelay Goose parity: default + mono + dynamic configure + tempo + reset"
                  << " samples=" << total.samples
                  << " differing=" << total.differing_samples
                  << " max_abs=" << total.max_absolute
                  << " rms=" << rms
                  << " max_ulp=" << total.max_ulp << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "SweepDelay Goose parity: FAIL: " << error.what() << '\n';
        return 1;
    }
}
