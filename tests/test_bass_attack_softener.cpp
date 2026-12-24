#include "tabletfx/effects/bass_attack_softener.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <new>
#include <span>
#include <vector>

namespace {

using tabletfx::BassAttackSoftener;
using tabletfx::BassAttackSoftenerParameters;

std::atomic<std::size_t> allocations{0U};
constexpr float kPi = 3.14159265358979323846F;
constexpr float kSampleRate = 48000.0F;

void fill_pluck(std::span<float> samples, float base_hz, std::size_t burst_end,
                std::uint16_t channels) {
    for (std::size_t frame = 0U; frame < samples.size() / channels; ++frame) {
        const float time = static_cast<float>(frame) / kSampleRate;
        const float base = 0.20F * std::sin(2.0F * kPi * base_hz * time);
        const float burst = frame < burst_end
            ? 0.36F * std::sin(2.0F * kPi * 5200.0F * time)
            : 0.0F;
        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            samples[frame * channels + channel] =
                channel == 0U ? base + burst :
                    0.15F * std::sin(2.0F * kPi * 110.0F * time) + burst;
        }
    }
}

double rms(std::span<const float> samples, std::size_t stride = 1U,
           std::size_t offset = 0U) {
    double sum = 0.0;
    std::size_t count = 0U;
    for (std::size_t index = offset; index < samples.size(); index += stride) {
        const double value = static_cast<double>(samples[index]);
        sum += value * value;
        ++count;
    }
    return count == 0U ? 0.0 : std::sqrt(sum / static_cast<double>(count));
}

void test_descriptor_and_defaults() {
    BassAttackSoftener effect;
    const auto parameters = effect.parameters();
    assert(effect.id() == "bass-attack-softener");
    assert(parameters.sensitivity == 1.5F);
    assert(parameters.softening == 0.45F);
    assert(parameters.tone_hz == 4500.0F);
    assert(parameters.mix == 0.5F);
    assert(effect.fixed_latency_ms() == 0.0F);
    assert(effect.memory_bytes() == sizeof(effect));
    assert(tabletfx::bass_attack_softener_descriptor().category_id ==
           "instrument-simulation");
    assert(tabletfx::bass_attack_softener_descriptor().parameters.size() == 6U);
}

void test_bass_range_transient_softening_preserves_low_note() {
    constexpr std::size_t kFrames = 24000U;
    constexpr std::size_t kBurstFrames = 1200U;
    std::vector<float> input(kFrames);
    std::vector<float> unsoftened(kFrames);
    fill_pluck(input, 82.4F, kBurstFrames, 1U);
    unsoftened = input;

    BassAttackSoftenerParameters baseline;
    baseline.sensitivity = 4.0F;
    baseline.softening = 0.0F;
    baseline.tone_hz = 5200.0F;
    baseline.mix = 1.0F;
    baseline.smoothing_ms = 0.0F;
    BassAttackSoftener dry_mode(kSampleRate, baseline);
    dry_mode.process(unsoftened, 1U);

    auto active = baseline;
    active.softening = 1.0F;
    BassAttackSoftener effect(kSampleRate, active);
    effect.process(input, 1U);

    double early_difference = 0.0;
    for (std::size_t frame = 16U; frame < kBurstFrames; ++frame) {
        const double difference = static_cast<double>(input[frame]) -
                                  static_cast<double>(unsoftened[frame]);
        early_difference += difference * difference;
    }
    double settled_difference = 0.0;
    for (std::size_t frame = 8000U; frame < 16000U; ++frame) {
        const double difference = static_cast<double>(input[frame]) -
                                  static_cast<double>(unsoftened[frame]);
        settled_difference += difference * difference;
    }
    assert(early_difference > 0.1);
    assert(early_difference > settled_difference * 4.0);

    const double input_fundamental = rms(
        std::span<const float>(unsoftened).subspan(16000U));
    const double output_fundamental = rms(
        std::span<const float>(input).subspan(16000U));
    assert(std::abs(output_fundamental - input_fundamental) < 0.01);
    assert(std::all_of(input.begin(), input.end(),
                       [](float sample) { return std::isfinite(sample); }));
}

void test_zero_softening_is_identity_and_bounds_are_finite() {
    BassAttackSoftenerParameters parameters;
    parameters.softening = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    BassAttackSoftener effect(8000.0F, parameters);
    std::array<float, 512U> samples{};
    for (std::size_t index = 0U; index < samples.size(); ++index) {
        samples[index] = 0.4F * std::sin(2.0F * kPi * 72.0F *
                                         static_cast<float>(index) / 8000.0F);
    }
    const auto input = samples;
    effect.process(samples, 1U);
    for (std::size_t index = 0U; index < samples.size(); ++index) {
        assert(std::abs(samples[index] - input[index]) < 1.0e-6F);
    }

    parameters.sensitivity = 1000.0F;
    parameters.softening = -20.0F;
    parameters.tone_hz = 20000.0F;
    parameters.mix = 20.0F;
    parameters.level_db = 100.0F;
    effect.set_parameters(parameters);
    const auto bounded = effect.parameters();
    assert(bounded.sensitivity == 4.0F);
    assert(bounded.softening == 0.0F);
    assert(bounded.tone_hz <= 3600.0F);
    assert(bounded.mix == 1.0F);
    assert(bounded.level_db == 12.0F);
}

void test_stereo_independence_reset_partition_and_allocations() {
    constexpr std::size_t kFrames = 8192U;
    std::vector<float> full(kFrames * 2U);
    std::vector<float> split(kFrames * 2U);
    fill_pluck(full, 55.0F, 960U, 2U);
    split = full;
    BassAttackSoftenerParameters parameters;
    parameters.softening = 0.9F;
    parameters.sensitivity = 3.0F;
    parameters.smoothing_ms = 0.0F;
    BassAttackSoftener whole(kSampleRate, parameters);
    BassAttackSoftener partitioned(kSampleRate, parameters);
    allocations.store(0U, std::memory_order_relaxed);
    whole.process(full, 2U);
    const std::size_t first_block = 257U * 2U;
    partitioned.process(std::span<float>(split).first(first_block), 2U);
    partitioned.process(std::span<float>(split).subspan(first_block, 511U * 2U), 2U);
    partitioned.process(std::span<float>(split).subspan(768U * 2U), 2U);
    assert(allocations.load(std::memory_order_relaxed) == 0U);
    for (std::size_t index = 0U; index < full.size(); ++index) {
        assert(std::abs(full[index] - split[index]) < 1.0e-6F);
    }

    std::array<float, 256U> left_only{};
    std::array<float, 256U> right_only{};
    for (std::size_t frame = 0U; frame < left_only.size() / 2U; ++frame) {
        left_only[frame * 2U] = 0.5F * std::sin(
            2.0F * kPi * 55.0F * static_cast<float>(frame) / kSampleRate);
        right_only[frame * 2U + 1U] = 0.5F * std::sin(
            2.0F * kPi * 110.0F * static_cast<float>(frame) / kSampleRate);
    }
    partitioned.reset();
    partitioned.process(left_only, 2U);
    partitioned.reset();
    partitioned.process(right_only, 2U);
    assert(std::all_of(left_only.begin(), left_only.end(),
                       [](float sample) { return std::isfinite(sample); }));
    assert(std::all_of(right_only.begin(), right_only.end(),
                       [](float sample) { return std::isfinite(sample); }));
}

} // namespace

void* operator new(std::size_t size) {
    allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocations.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    test_descriptor_and_defaults();
    test_bass_range_transient_softening_preserves_low_note();
    test_zero_softening_is_identity_and_bounds_are_finite();
    test_stereo_independence_reset_partition_and_allocations();
    return 0;
}
