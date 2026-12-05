#include "tabletfx/effects/mice_distortion.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

std::vector<float> tone(float frequency_hz, float amplitude,
                        std::size_t frames, float sample_rate = 48000.0F) {
    constexpr float two_pi = 6.28318530717958647692F;
    std::vector<float> result(frames);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        result[frame] = amplitude * std::sin(
            two_pi * frequency_hz * static_cast<float>(frame) / sample_rate);
    }
    return result;
}

float rms(const std::vector<float>& signal, std::size_t skip) {
    double sum = 0.0;
    for (std::size_t frame = skip; frame < signal.size(); ++frame) {
        const double sample = static_cast<double>(signal[frame]);
        sum += sample * sample;
    }
    const auto count = signal.size() - skip;
    return static_cast<float>(std::sqrt(sum / static_cast<double>(count)));
}

float peak(const std::vector<float>& signal, std::size_t skip) {
    float result = 0.0F;
    for (std::size_t frame = skip; frame < signal.size(); ++frame) {
        result = std::max(result, std::abs(signal[frame]));
    }
    return result;
}

float run_tone_rms(float frequency_hz, float distortion, float filter) {
    tabletfx::MiceDistortionParameters parameters;
    parameters.distortion = distortion;
    parameters.filter = filter;
    parameters.volume_db = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::MiceDistortion effect(48000.0F, parameters);
    auto signal = tone(frequency_hz, 0.1F, 48000U);
    effect.process(signal, 1U);
    return rms(signal, 8000U);
}

void test_identity_defaults_and_parameter_bounds() {
    tabletfx::MiceDistortion effect;
    const auto defaults = effect.parameters();
    require(effect.id() == "mice-distortion", "stable effect ID changed");
    require(defaults.distortion == 0.35F && defaults.filter == 0.25F &&
                defaults.volume_db == 0.0F && defaults.mix == 1.0F &&
                defaults.smoothing_ms == 10.0F,
            "project-authored Mice Distortion defaults changed");
    require(effect.memory_bytes() == sizeof(effect),
            "Mice Distortion memory report changed");

    tabletfx::MiceDistortionParameters invalid;
    invalid.distortion = std::numeric_limits<float>::quiet_NaN();
    invalid.filter = std::numeric_limits<float>::infinity();
    invalid.volume_db = -std::numeric_limits<float>::infinity();
    invalid.mix = std::numeric_limits<float>::quiet_NaN();
    invalid.smoothing_ms = std::numeric_limits<float>::infinity();
    effect.set_parameters(invalid);
    const auto recovered = effect.parameters();
    require(recovered.distortion == 0.35F && recovered.filter == 0.25F &&
                recovered.volume_db == 0.0F && recovered.mix == 1.0F &&
                recovered.smoothing_ms == 10.0F,
            "non-finite controls did not fall back to project defaults");

    tabletfx::MiceDistortionParameters extremes;
    extremes.distortion = 5.0F;
    extremes.filter = -1.0F;
    extremes.volume_db = 100.0F;
    extremes.mix = -2.0F;
    extremes.smoothing_ms = 1000.0F;
    effect.set_parameters(extremes);
    const auto bounded = effect.parameters();
    require(bounded.distortion == 1.0F && bounded.filter == 0.0F &&
                bounded.volume_db == 12.0F && bounded.mix == 0.0F &&
                bounded.smoothing_ms == 100.0F,
            "project control bounds were not enforced");

    tabletfx::MiceDistortionParameters dry;
    dry.distortion = 1.0F;
    dry.filter = 1.0F;
    dry.volume_db = 0.0F;
    dry.mix = 0.0F;
    dry.smoothing_ms = 0.0F;
    effect.set_parameters(dry);
    std::array<float, 6> impulse{1.0F, -0.5F, 0.25F, -1.0F, 0.75F, -0.25F};
    const auto original = impulse;
    effect.process(impulse, 1U);
    require(impulse == original, "zero Mix did not keep the dry path immediate");
}

void test_distortion_increases_saturation() {
    tabletfx::MiceDistortionParameters clean_parameters;
    clean_parameters.distortion = 0.0F;
    clean_parameters.filter = 0.0F;
    clean_parameters.volume_db = 0.0F;
    clean_parameters.mix = 1.0F;
    clean_parameters.smoothing_ms = 0.0F;
    tabletfx::MiceDistortion clean(48000.0F, clean_parameters);

    tabletfx::MiceDistortionParameters driven_parameters = clean_parameters;
    driven_parameters.distortion = 1.0F;
    tabletfx::MiceDistortion driven(48000.0F, driven_parameters);

    auto clean_signal = tone(440.0F, 0.3F, 48000U);
    auto driven_signal = clean_signal;
    clean.process(clean_signal, 1U);
    driven.process(driven_signal, 1U);
    const float clean_rms = rms(clean_signal, 8000U);
    const float driven_rms = rms(driven_signal, 8000U);
    require(driven_rms > clean_rms * 2.0F,
            "higher Distortion did not increase gain compression/saturation");
    require(peak(driven_signal, 8000U) <= 1.001F,
            "project clipper exceeded its unity saturation ceiling");
}

void test_filter_clockwise_darkens_output() {
    const float bright_high = run_tone_rms(6000.0F, 0.0F, 0.0F);
    const float dark_high = run_tone_rms(6000.0F, 0.0F, 1.0F);
    const float dark_low = run_tone_rms(300.0F, 0.0F, 1.0F);
    require(bright_high > dark_high * 4.0F,
            "increasing Filter did not apply a stronger high-cut");
    require(dark_low > dark_high * 2.0F,
            "high Filter setting attenuated low frequencies as much as highs");

    tabletfx::MiceDistortionParameters parameters;
    parameters.filter = 0.0F;
    tabletfx::MiceDistortion open_effect(48000.0F, parameters);
    parameters.filter = 1.0F;
    tabletfx::MiceDistortion dark_effect(48000.0F, parameters);
    require(open_effect.filter_cutoff_hz() > dark_effect.filter_cutoff_hz(),
            "clockwise Filter did not lower the project cutoff frequency");
}

void test_mono_stereo_independence_and_partial_frames() {
    tabletfx::MiceDistortionParameters parameters;
    parameters.distortion = 0.6F;
    parameters.filter = 0.4F;
    parameters.volume_db = -2.0F;
    parameters.mix = 0.8F;
    parameters.smoothing_ms = 0.0F;

    constexpr std::size_t frames = 256U;
    constexpr float two_pi = 6.28318530717958647692F;
    std::array<float, frames> left{};
    std::array<float, frames> right{};
    std::array<float, frames * 2U> stereo{};
    for (std::size_t frame = 0; frame < frames; ++frame) {
        left[frame] = 0.45F * std::sin(two_pi * 220.0F *
                                      static_cast<float>(frame) / 48000.0F);
        right[frame] = 0.3F * std::sin(two_pi * 5100.0F *
                                      static_cast<float>(frame) / 48000.0F);
        stereo[frame * 2U] = left[frame];
        stereo[frame * 2U + 1U] = right[frame];
    }
    tabletfx::MiceDistortion left_effect(48000.0F, parameters);
    tabletfx::MiceDistortion right_effect(48000.0F, parameters);
    tabletfx::MiceDistortion stereo_effect(48000.0F, parameters);
    left_effect.process(left, 1U);
    right_effect.process(right, 1U);
    stereo_effect.process(stereo, 2U);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        require(stereo[frame * 2U] == left[frame] &&
                    stereo[frame * 2U + 1U] == right[frame],
                "stereo channel filter state leaked between channels");
    }

    tabletfx::MiceDistortionParameters transparent;
    transparent.distortion = 0.0F;
    transparent.filter = 0.0F;
    transparent.volume_db = 0.0F;
    transparent.mix = 0.0F;
    transparent.smoothing_ms = 0.0F;
    tabletfx::MiceDistortion partial(48000.0F, transparent);
    std::array<float, 5> odd_frames{0.1F, 0.2F, 0.3F, 0.4F, 9.0F};
    partial.set_parameters(parameters);
    partial.process(odd_frames, 2U);
    require(odd_frames[4] == 9.0F,
            "incomplete trailing interleaved frame was modified");

    const std::array<float, 6> invalid_input{0.1F, 0.2F, 0.3F,
                                             0.4F, 0.5F, 0.6F};
    auto invalid_channels = invalid_input;
    partial.process(invalid_channels, 3U);
    require(invalid_channels == invalid_input,
            "unsupported channel count modified the input");
}

void test_non_finite_recovery_reset_and_partition_continuity() {
    tabletfx::MiceDistortionParameters parameters;
    parameters.distortion = 0.7F;
    parameters.filter = 0.55F;
    parameters.volume_db = -1.0F;
    parameters.mix = 0.85F;
    parameters.smoothing_ms = 3.0F;
    tabletfx::MiceDistortion recovered(48000.0F, parameters);
    std::array<float, 4> bad_samples{
        0.1F, std::numeric_limits<float>::quiet_NaN(),
        0.2F, std::numeric_limits<float>::infinity()};
    recovered.process(bad_samples, 1U);
    require(bad_samples[1] == 0.0F && bad_samples[3] == 0.0F &&
                std::isfinite(bad_samples[0]) && std::isfinite(bad_samples[2]),
            "non-finite input did not recover to finite silence");
    recovered.reset();

    auto input = tone(880.0F, 0.72F, 4096U);
    auto whole_output = input;
    auto partitioned_output = input;
    tabletfx::MiceDistortion whole(48000.0F, parameters);
    tabletfx::MiceDistortion partitioned(48000.0F, parameters);
    whole.process(whole_output, 1U);

    constexpr std::array<std::size_t, 7> chunk_frames{1U, 17U, 64U, 3U,
                                                       127U, 256U, 3628U};
    std::size_t offset = 0U;
    for (const std::size_t count : chunk_frames) {
        const std::size_t bounded_count = std::min(count, input.size() - offset);
        partitioned.process(
            std::span<float>(partitioned_output).subspan(offset, bounded_count), 1U);
        offset += bounded_count;
    }
    if (offset < input.size()) {
        partitioned.process(
            std::span<float>(partitioned_output).subspan(offset), 1U);
    }
    require(whole_output == partitioned_output,
            "whole-block and partial-callback processing diverged");

    whole.reset();
    auto replay = input;
    whole.process(replay, 1U);
    require(replay == whole_output,
            "reset did not restore deterministic filter and ramp state");
}

void test_process_path_allocates_nothing() {
    tabletfx::MiceDistortionParameters parameters;
    parameters.smoothing_ms = 0.0F;
    tabletfx::MiceDistortion effect(48000.0F, parameters);
    std::array<float, 512> samples{};
    samples.fill(0.25F);

    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t iteration = 0; iteration < 200U; ++iteration) {
        effect.process(samples, 2U);
    }
    count_allocations.store(false, std::memory_order_relaxed);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "process() allocated memory");
    require(effect.memory_bytes() == sizeof(effect),
            "process() changed or omitted fixed memory accounting");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_identity_defaults_and_parameter_bounds();
        test_distortion_increases_saturation();
        test_filter_clockwise_darkens_output();
        test_mono_stereo_independence_and_partial_frames();
        test_non_finite_recovery_reset_and_partition_continuity();
        test_process_path_allocates_nothing();
        std::cout << "Mice Distortion core tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_relaxed);
        std::cerr << "Mice Distortion core test failure: " << error.what() << '\n';
        return 1;
    }
}
