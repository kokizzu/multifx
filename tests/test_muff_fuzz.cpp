#include "tabletfx/effects/muff_fuzz.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <new>
#include <span>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};
constexpr float kSampleRate = 48000.0F;
constexpr double kPi = 3.14159265358979323846;

void require(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "FAIL: %s\n", message);
        std::abort();
    }
}

void fill_test_signal(std::span<float> samples, std::uint16_t channels = 1U,
                      std::uint16_t selected_channel = 0U) {
    const std::size_t channel_count = channels;
    const std::size_t frames = samples.size() / channel_count;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const double time = static_cast<double>(frame) /
                            static_cast<double>(kSampleRate);
        const float value = static_cast<float>(
            0.18 * std::sin(2.0 * kPi * 180.0 * time) +
            0.12 * std::sin(2.0 * kPi * 900.0 * time) +
            0.08 * std::sin(2.0 * kPi * 4200.0 * time));
        samples[frame * channel_count + selected_channel] = value;
    }
}

std::vector<float> render(tabletfx::MuffFuzzParameters parameters) {
    constexpr std::size_t frames = 12000U;
    std::vector<float> samples(frames, 0.0F);
    fill_test_signal(samples);
    tabletfx::MuffFuzz effect(kSampleRate, parameters);
    effect.process(samples, 1U);
    return samples;
}

double rms_difference(std::span<const float> left,
                      std::span<const float> right) {
    require(left.size() == right.size(), "RMS inputs must have matching sizes");
    double sum = 0.0;
    for (std::size_t index = 0U; index < left.size(); ++index) {
        const double difference = static_cast<double>(left[index]) -
                                  static_cast<double>(right[index]);
        sum += difference * difference;
    }
    return std::sqrt(sum / static_cast<double>(left.size()));
}

void test_defaults_bounds_and_bad_values() {
    using namespace tabletfx;
    MuffFuzz effect;
    require(effect.id() == "muff-fuzz", "unexpected effect id");
    require(effect.parameters().sustain == 0.65F, "wrong project Sustain default");
    require(effect.parameters().level_db == 0.0F, "wrong project Level default");
    require(effect.parameters().tone == 0.5F, "wrong project Tone default");
    require(effect.parameters().clean_blend == 0.0F,
            "wrong project Clean Blend default");
    require(effect.parameters().mids == 0.5F, "wrong neutral Mids default");
    require(effect.memory_bytes() == sizeof(effect),
            "fixed filter state should be owned by the effect object");

    MuffFuzzParameters parameters;
    parameters.sustain = -2.0F;
    parameters.level_db = -50.0F;
    parameters.tone = 2.0F;
    parameters.clean_blend = -1.0F;
    parameters.mids = 3.0F;
    effect.configure(parameters);
    require(effect.parameters().sustain == 0.0F, "Sustain lower bound failed");
    require(effect.parameters().level_db == -24.0F, "Level lower bound failed");
    require(effect.parameters().tone == 1.0F, "Tone upper bound failed");
    require(effect.parameters().clean_blend == 0.0F,
            "Clean Blend lower bound failed");
    require(effect.parameters().mids == 1.0F, "Mids upper bound failed");

    parameters.sustain = std::numeric_limits<float>::quiet_NaN();
    parameters.level_db = std::numeric_limits<float>::infinity();
    parameters.tone = -std::numeric_limits<float>::infinity();
    parameters.clean_blend = std::numeric_limits<float>::quiet_NaN();
    parameters.mids = std::numeric_limits<float>::quiet_NaN();
    effect.configure(parameters);
    require(effect.parameters().sustain == MuffFuzzParameters{}.sustain &&
                effect.parameters().level_db == 0.0F &&
                effect.parameters().tone == 0.5F &&
                effect.parameters().clean_blend == 0.0F &&
                effect.parameters().mids == 0.5F,
            "non-finite controls should return to project defaults");
}

void test_each_control_changes_the_render() {
    using namespace tabletfx;
    MuffFuzzParameters baseline;
    const auto reference = render(baseline);

    auto changed = baseline;
    changed.sustain = 0.05F;
    require(rms_difference(reference, render(changed)) > 0.005,
            "Sustain must change distortion amount");

    changed = baseline;
    changed.level_db = 6.0F;
    require(rms_difference(reference, render(changed)) > 0.01,
            "Level must change output gain");

    changed = baseline;
    changed.tone = 0.0F;
    require(rms_difference(reference, render(changed)) > 0.002,
            "Tone must change the wet spectrum");

    changed = baseline;
    changed.clean_blend = 0.6F;
    require(rms_difference(reference, render(changed)) > 0.002,
            "Clean Blend must change the dry/wet proportion");

    changed = baseline;
    changed.mids = 1.0F;
    require(rms_difference(reference, render(changed)) > 0.001,
            "Mids must change the mid band response");
}

void test_stereo_channels_are_independent() {
    using namespace tabletfx;
    constexpr std::size_t frames = 4096U;
    MuffFuzzParameters parameters;
    parameters.clean_blend = 0.2F;
    MuffFuzz stereo(kSampleRate, parameters);
    MuffFuzz left(kSampleRate, parameters);
    MuffFuzz right(kSampleRate, parameters);
    std::vector<float> interleaved(frames * 2U, 0.0F);
    std::vector<float> left_samples(frames, 0.0F);
    std::vector<float> right_samples(frames, 0.0F);
    fill_test_signal(interleaved, 2U, 0U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float sample = static_cast<float>(0.25 * std::sin(
            2.0 * kPi * 710.0 * static_cast<double>(frame) /
            static_cast<double>(kSampleRate)));
        interleaved[frame * 2U + 1U] = sample;
        right_samples[frame] = sample;
        left_samples[frame] = interleaved[frame * 2U];
    }

    stereo.process(interleaved, 2U);
    left.process(left_samples, 1U);
    right.process(right_samples, 1U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        require(std::abs(interleaved[frame * 2U] - left_samples[frame]) < 1.0e-6F &&
                    std::abs(interleaved[frame * 2U + 1U] - right_samples[frame]) <
                        1.0e-6F,
                "stereo processing must keep independent filter histories");
    }

    MuffFuzz isolated(kSampleRate, parameters);
    std::array<float, 512U> left_only{};
    fill_test_signal(left_only, 2U, 0U);
    isolated.process(left_only, 2U);
    for (std::size_t frame = 0U; frame < left_only.size() / 2U; ++frame) {
        require(left_only[frame * 2U + 1U] == 0.0F,
                "left input must not leak into the right channel");
    }
}

void test_finite_recovery_reset_and_invalid_layout() {
    using namespace tabletfx;
    MuffFuzzParameters parameters;
    parameters.sustain = 0.9F;
    parameters.level_db = 12.0F;
    parameters.clean_blend = 0.25F;
    MuffFuzz effect(kSampleRate, parameters);

    std::array<float, 8U> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(),
        std::numeric_limits<float>::max(),
        -std::numeric_limits<float>::max(),
        0.1F, -0.1F, 0.0F};
    effect.process(invalid, 1U);
    require(std::all_of(invalid.begin(), invalid.end(), [](float value) {
                return std::isfinite(value);
            }),
            "invalid and large samples must recover to finite output");
    require(invalid[0] == 0.0F && invalid[1] == 0.0F && invalid[2] == 0.0F,
            "non-finite inputs should become silence");

    MuffFuzz after_reset(kSampleRate, parameters);
    std::array<float, 1024U> reset_input{};
    std::array<float, 1024U> fresh_input{};
    fill_test_signal(reset_input);
    fill_test_signal(fresh_input);
    effect.reset();
    effect.process(reset_input, 1U);
    after_reset.process(fresh_input, 1U);
    require(rms_difference(reset_input, fresh_input) < 1.0e-7,
            "reset must clear filter memory and restore settled parameters");

    std::array<float, 6U> unsupported{0.1F, -0.2F, 0.3F, -0.4F, 0.5F, -0.6F};
    const auto before = unsupported;
    effect.process(unsupported, 3U);
    require(unsupported == before, "unsupported channel layouts must remain untouched");
}

void test_control_changes_are_smoothed_and_processing_allocates_nothing() {
    using namespace tabletfx;
    MuffFuzz effect;
    std::array<float, 512U> audio{};
    audio.fill(0.1F);
    effect.process(std::span<float>(audio).first(64U), 1U);
    const float before = audio[63U];

    auto parameters = effect.parameters();
    parameters.level_db = 12.0F;
    effect.configure(parameters);
    std::array<float, 512U> next{};
    next.fill(0.1F);
    count_allocations.store(true, std::memory_order_release);
    effect.process(next, 1U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "process() must not allocate");
    require(std::abs(next[0U] - before) < 0.01F,
            "control changes should ramp instead of stepping abruptly");
    require(std::all_of(next.begin(), next.end(), [](float value) {
                return std::isfinite(value);
            }),
            "smoothed processing must remain finite");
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
    test_defaults_bounds_and_bad_values();
    test_each_control_changes_the_render();
    test_stereo_channels_are_independent();
    test_finite_recovery_reset_and_invalid_layout();
    test_control_changes_are_smoothed_and_processing_allocates_nothing();
}
