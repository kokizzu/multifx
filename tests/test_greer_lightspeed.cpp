#include "tabletfx/effects/greer_lightspeed.hpp"
#include "greer_lightspeed_goose.h"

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

extern "C" void tfx_greer_lightspeed_goose_init(int argc, char** argv);
extern "C" void tfx_greer_lightspeed_goose_exit();

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

std::vector<float> tone(float frequency_hz, float amplitude,
                        std::size_t frames) {
    constexpr float sample_rate = 48000.0F;
    constexpr float two_pi = 6.28318530717958647692F;
    std::vector<float> result(frames);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        result[frame] = amplitude * std::sin(
            two_pi * frequency_hz * static_cast<float>(frame) / sample_rate);
    }
    return result;
}

double rms(std::span<const float> samples, std::size_t skip) {
    double sum = 0.0;
    for (std::size_t i = skip; i < samples.size(); ++i) {
        const double sample = samples[i];
        sum += sample * sample;
    }
    return std::sqrt(sum / static_cast<double>(samples.size() - skip));
}

double harmonic_amplitude(std::span<const float> samples,
                          float frequency_hz, std::size_t harmonic) {
    constexpr double two_pi = 6.28318530717958647692;
    constexpr double sample_rate = 48000.0;
    const std::size_t skip = samples.size() / 2U;
    double real = 0.0;
    double imaginary = 0.0;
    for (std::size_t i = skip; i < samples.size(); ++i) {
        const double phase = two_pi * static_cast<double>(frequency_hz) *
                             static_cast<double>(harmonic) *
                             static_cast<double>(i) / sample_rate;
        real += static_cast<double>(samples[i]) * std::cos(phase);
        imaginary += static_cast<double>(samples[i]) * std::sin(phase);
    }
    return 2.0 * std::hypot(real, imaginary) /
           static_cast<double>(samples.size() - skip);
}

std::array<float, 4U> kernel_controls(
    const tabletfx::GreerLightspeedParameters& parameters) {
    constexpr float sample_rate = 48000.0F;
    constexpr float pi = 3.14159265358979323846F;
    return {
        1.0F + 11.0F * parameters.drive,
        std::pow(10.0F, ((parameters.freq - 0.5F) * 12.0F) / 20.0F),
        std::pow(10.0F, parameters.loudness_db / 20.0F),
        1.0F - std::exp(-2.0F * pi * 1000.0F / sample_rate),
    };
}

float smoothing_alpha(float smoothing_ms) {
    constexpr double sample_rate = 48000.0;
    const double samples = sample_rate *
                           static_cast<double>(smoothing_ms) / 1000.0;
    return samples <= 0.0
               ? 1.0F
               : static_cast<float>(1.0 - std::exp(-1.0 / samples));
}

std::vector<float> render(tabletfx::GreerLightspeedParameters parameters,
                          std::vector<float> samples) {
    tabletfx::GreerLightspeed effect(48000.0F, parameters);
    effect.process(samples, 1U);
    return samples;
}

void test_identity_descriptor_bounds_and_fallbacks() {
    tabletfx::GreerLightspeed effect;
    const auto defaults = effect.parameters();
    require(effect.id() == "greer-lightspeed-project-authored",
            "stable effect ID changed");
    require(defaults.drive == 0.25F && defaults.freq == 0.5F &&
                defaults.loudness_db == 0.0F &&
                defaults.smoothing_ms == 10.0F,
            "project defaults changed");
    require(effect.memory_bytes() == sizeof(effect),
            "fixed state memory was misreported");

    const auto& descriptor = tabletfx::greer_lightspeed_descriptor();
    require(descriptor.stable_id == effect.id() &&
                descriptor.display_name == "Lightspeed · project-authored" &&
                descriptor.category_key == "drive" &&
                descriptor.category_label == "Drive & fuzz" &&
                descriptor.parameters.size() == 4U &&
                descriptor.state_bytes == sizeof(effect) &&
                descriptor.fixed_latency_frames == 0U &&
                !descriptor.process_allocates && !descriptor.process_uses_locks,
            "descriptor identity or bounded-runtime metadata changed");

    tabletfx::GreerLightspeedParameters invalid;
    invalid.drive = std::numeric_limits<float>::quiet_NaN();
    invalid.freq = std::numeric_limits<float>::infinity();
    invalid.loudness_db = -100.0F;
    invalid.smoothing_ms = std::numeric_limits<float>::quiet_NaN();
    effect.set_parameters(invalid);
    const auto recovered = effect.parameters();
    require(recovered.drive == 0.25F && recovered.freq == 0.5F &&
                recovered.loudness_db == -12.0F &&
                recovered.smoothing_ms == 10.0F,
            "invalid values did not use safe project defaults and bounds");

    tabletfx::GreerLightspeedParameters extremes;
    extremes.drive = 3.0F;
    extremes.freq = -1.0F;
    extremes.loudness_db = 100.0F;
    extremes.smoothing_ms = 1000.0F;
    effect.set_parameters(extremes);
    const auto bounded = effect.parameters();
    require(bounded.drive == 1.0F && bounded.freq == 0.0F &&
                bounded.loudness_db == 12.0F &&
                bounded.smoothing_ms == 100.0F,
            "control bounds were not enforced");
}

void test_drive_generates_overtones_and_freq_is_neutral_at_center() {
    tabletfx::GreerLightspeedParameters clean;
    clean.drive = 0.0F;
    clean.freq = 0.5F;
    clean.smoothing_ms = 0.0F;
    auto dry = tone(440.0F, 0.2F, 48000U);
    auto processed = render(clean, dry);
    for (std::size_t i = 0U; i < processed.size(); ++i) {
        require(std::abs(processed[i] - dry[i]) < 2.0e-7F,
                "zero Drive and centered Freq should preserve a below-clip signal");
    }

    auto driven = clean;
    driven.drive = 1.0F;
    const auto clipped = render(driven, tone(440.0F, 0.2F, 48000U));
    require(harmonic_amplitude(clipped, 440.0F, 3U) > 0.02,
            "higher Drive did not add measurable third-harmonic energy");

    auto dark = clean;
    dark.freq = 0.0F;
    auto bright = clean;
    bright.freq = 1.0F;
    const auto dark_high = render(dark, tone(6000.0F, 0.2F, 48000U));
    const auto bright_high = render(bright, tone(6000.0F, 0.2F, 48000U));
    require(rms(bright_high, 4000U) > rms(dark_high, 4000U) * 2.0,
            "clockwise Freq did not produce a brighter high-frequency response");
}

void test_loudness_bounds_stereo_and_partial_frames() {
    tabletfx::GreerLightspeedParameters unity;
    unity.drive = 0.0F;
    unity.freq = 0.5F;
    unity.smoothing_ms = 0.0F;
    auto raised = unity;
    raised.loudness_db = 6.0F;
    const auto input = tone(220.0F, 0.1F, 4096U);
    const auto unity_output = render(unity, input);
    const auto raised_output = render(raised, input);
    const double measured_gain = rms(raised_output, 1024U) /
                                 rms(unity_output, 1024U);
    require(std::abs(measured_gain - std::pow(10.0, 6.0 / 20.0)) < 1.0e-5,
            "Loudness dB mapping did not produce the expected gain ratio");

    tabletfx::GreerLightspeedParameters params;
    params.drive = 0.62F;
    params.freq = 0.73F;
    params.loudness_db = -2.0F;
    params.smoothing_ms = 0.0F;
    auto left = tone(220.0F, 0.4F, 512U);
    auto right = tone(5100.0F, 0.25F, 512U);
    std::array<float, 1024U> stereo{};
    for (std::size_t i = 0U; i < left.size(); ++i) {
        stereo[i * 2U] = left[i];
        stereo[i * 2U + 1U] = right[i];
    }
    tabletfx::GreerLightspeed left_effect(48000.0F, params);
    tabletfx::GreerLightspeed right_effect(48000.0F, params);
    tabletfx::GreerLightspeed stereo_effect(48000.0F, params);
    left_effect.process(left, 1U);
    right_effect.process(right, 1U);
    stereo_effect.process(stereo, 2U);
    for (std::size_t i = 0U; i < left.size(); ++i) {
        require(stereo[i * 2U] == left[i] &&
                    stereo[i * 2U + 1U] == right[i],
                "stereo filter state leaked between channels");
    }

    std::array<float, 5U> partial{0.1F, 0.2F, 0.3F, 0.4F, 9.0F};
    tabletfx::GreerLightspeed partial_effect(48000.0F, params);
    partial_effect.process(partial, 2U);
    require(partial[4U] == 9.0F,
            "incomplete trailing frame was modified");
    const auto before = partial;
    partial_effect.process(partial, 3U);
    require(partial == before,
            "unsupported channel count modified the input");
}

void test_smoothing_reset_and_nonfinite_recovery() {
    tabletfx::GreerLightspeedParameters params;
    params.drive = 0.0F;
    params.freq = 0.5F;
    params.smoothing_ms = 10.0F;
    tabletfx::GreerLightspeed effect(48000.0F, params);
    const std::array<float, 1U> start{0.2F};
    auto first = start;
    effect.process(first, 1U);
    params.drive = 1.0F;
    effect.set_parameters(params);
    std::array<float, 512U> transition{};
    transition.fill(0.2F);
    effect.process(transition, 1U);
    require(std::abs(transition.front() - first.front()) < 0.02F &&
                std::abs(transition.back()) > std::abs(transition.front()),
            "Drive target did not smooth monotonically across audio frames");

    auto whole = tone(880.0F, 0.45F, 4096U);
    auto partitioned = whole;
    tabletfx::GreerLightspeedParameters smoothing_start;
    smoothing_start.drive = 0.0F;
    smoothing_start.freq = 0.5F;
    smoothing_start.smoothing_ms = 3.0F;
    tabletfx::GreerLightspeed whole_effect(48000.0F, smoothing_start);
    tabletfx::GreerLightspeed split_effect(48000.0F, smoothing_start);
    whole_effect.set_parameters(params);
    split_effect.set_parameters(params);
    whole_effect.process(whole, 1U);
    constexpr std::array<std::size_t, 6U> chunks{1U, 13U, 64U, 3U, 127U, 3888U};
    std::size_t offset = 0U;
    for (const std::size_t chunk : chunks) {
        split_effect.process(std::span<float>(partitioned).subspan(offset, chunk), 1U);
        offset += chunk;
    }
    require(offset == partitioned.size() && whole == partitioned,
            "parameter smoothing depended on callback partitioning");

    std::array<float, 4U> invalid{
        0.2F, std::numeric_limits<float>::quiet_NaN(),
        0.3F, std::numeric_limits<float>::infinity()};
    effect.process(invalid, 1U);
    require(invalid[1U] == 0.0F && invalid[3U] == 0.0F &&
                std::isfinite(invalid[0U]) && std::isfinite(invalid[2U]),
            "non-finite input did not recover to finite samples");
    effect.reset();
    auto replay_a = tone(440.0F, 0.2F, 512U);
    auto replay_b = replay_a;
    effect.process(replay_a, 1U);
    effect.reset();
    effect.process(replay_b, 1U);
    require(replay_a == replay_b,
            "reset did not restore deterministic state");
}

void test_process_has_no_allocations() {
    tabletfx::GreerLightspeedParameters params;
    tabletfx::GreerLightspeed effect(48000.0F, params);
    std::array<float, 512U> samples{};
    samples.fill(0.25F);
    const auto memory_before = effect.memory_bytes();
    const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t iteration = 0U; iteration < 100U; ++iteration) {
        effect.process(samples, 2U);
    }
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == allocations_before,
            "process() allocated memory");
    require(effect.memory_bytes() == memory_before,
            "process() changed fixed memory accounting");
}

void test_goose_kernel_matches_cpp_and_allocates_nothing() {
    constexpr float sample_rate = 48000.0F;
    const std::array<tabletfx::GreerLightspeedParameters, 2U> initial{
        tabletfx::GreerLightspeedParameters{0.0F, 0.5F, 0.0F, 0.0F},
        tabletfx::GreerLightspeedParameters{0.0F, 0.5F, 0.0F, 10.0F},
    };
    const std::array<tabletfx::GreerLightspeedParameters, 2U> targets{
        tabletfx::GreerLightspeedParameters{0.82F, 0.76F, -3.0F, 0.0F},
        tabletfx::GreerLightspeedParameters{0.82F, 0.76F, -3.0F, 10.0F},
    };
    for (std::size_t scenario = 0U; scenario < initial.size(); ++scenario) {
        tabletfx::GreerLightspeed cpp_effect(sample_rate, initial[scenario]);
        cpp_effect.set_parameters(targets[scenario]);
        auto cpp_audio = tone(220.0F, 0.6F, 2048U);
        std::vector<float> stereo(cpp_audio.size() * 2U);
        for (std::size_t i = 0U; i < cpp_audio.size(); ++i) {
            stereo[i * 2U] = cpp_audio[i];
            stereo[i * 2U + 1U] = -cpp_audio[i] * 0.7F;
        }
        auto goose_audio = stereo;
        std::array<float, 4U> controls = kernel_controls(initial[scenario]);
        const auto target_controls = kernel_controls(targets[scenario]);
        std::array<float, 2U> low_state{};
        const gs_i32 status = tfx_lightspeed_process(
            sl_f32{goose_audio.data(), static_cast<std::int64_t>(goose_audio.size())},
            2, target_controls[0U], target_controls[3U], target_controls[1U],
            target_controls[2U], smoothing_alpha(targets[scenario].smoothing_ms),
            sl_f32{controls.data(), static_cast<std::int64_t>(controls.size())},
            sl_f32{low_state.data(), static_cast<std::int64_t>(low_state.size())});
        require(status == 0, "Goose kernel rejected valid project controls");
        cpp_effect.process(stereo, 2U);
        for (std::size_t i = 0U; i < stereo.size(); ++i) {
            require(std::abs(stereo[i] - goose_audio[i]) < 2.0e-6F,
                    "Goose kernel output diverged from the C++ processor");
        }
    }

    auto parameters = tabletfx::GreerLightspeedParameters{};
    const auto targets_for_allocation = kernel_controls(parameters);
    std::array<float, 4U> controls = targets_for_allocation;
    std::array<float, 2U> low_state{};
    std::array<float, 256U> block{};
    block.fill(0.2F);
    const auto before = allocation_count.load(std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t iteration = 0U; iteration < 100U; ++iteration) {
        const gs_i32 status = tfx_lightspeed_process(
            sl_f32{block.data(), static_cast<std::int64_t>(block.size())}, 2,
            targets_for_allocation[0U], targets_for_allocation[3U],
            targets_for_allocation[1U], targets_for_allocation[2U],
            smoothing_alpha(parameters.smoothing_ms),
            sl_f32{controls.data(), static_cast<std::int64_t>(controls.size())},
            sl_f32{low_state.data(), static_cast<std::int64_t>(low_state.size())});
        require(status == 0, "Goose allocation probe call failed");
    }
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == before,
            "Goose kernel allocated C++ memory during processing");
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
        test_identity_descriptor_bounds_and_fallbacks();
        test_drive_generates_overtones_and_freq_is_neutral_at_center();
        test_loudness_bounds_stereo_and_partial_frames();
        test_smoothing_reset_and_nonfinite_recovery();
        test_process_has_no_allocations();
        tfx_greer_lightspeed_goose_init(0, nullptr);
        test_goose_kernel_matches_cpp_and_allocates_nothing();
        tfx_greer_lightspeed_goose_exit();
        std::cout << "Greer Lightspeed project-authored core tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Greer Lightspeed tests failed: " << error.what() << '\n';
        return 1;
    }
}
