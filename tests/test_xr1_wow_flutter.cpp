#include "tabletfx/effects/xr1_wow_flutter.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <numbers>
#include <span>
#include <string_view>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

void test_defaults_bounds_and_memory() {
    tabletfx::Xr1WowFlutter effect;
    const auto defaults = effect.parameters();
    const auto& descriptor = tabletfx::xr1_wow_flutter_descriptor();
    require(effect.id() == "xr1-wow-flutter", "stable effect ID changed");
    require(descriptor.stable_id == effect.id() &&
                descriptor.category_key == "modulation" &&
                descriptor.category_label == "Modulation" &&
                descriptor.parameters.size() == 6U &&
                descriptor.channel_support ==
                    tabletfx::EffectChannelSupport::mono_and_stereo &&
                descriptor.fixed_latency_frames == 0U &&
                descriptor.state_bytes == sizeof(effect) &&
                descriptor.default_parameter_smoothing_ms == 10.0F &&
                !descriptor.process_allocates && !descriptor.process_uses_locks,
            "static descriptor disagrees with effect capabilities");
    require(descriptor.parameters[0].key == "wow_rate_hz" &&
                descriptor.parameters[0].default_value == 0.31F &&
                descriptor.parameters[0].minimum == 0.1F &&
                descriptor.parameters[0].maximum == 2.0F &&
                descriptor.parameters[4].key == "mix" &&
                descriptor.parameters[4].minimum == 0.0F &&
                descriptor.parameters[4].maximum == 1.0F,
            "static parameter schema disagrees with project controls");
    require(defaults.wow_rate_hz == 0.31F && defaults.wow_depth_ms == 0.25F &&
                defaults.flutter_rate_hz == 6.2F &&
                defaults.flutter_depth_ms == 0.10F && defaults.mix == 0.25F &&
                defaults.smoothing_ms == 10.0F,
            "project-authored defaults changed");

    const std::size_t owned_storage = effect.memory_bytes() - sizeof(effect);
    const std::size_t minimum_storage = 194U * 2U * sizeof(float);
    const std::size_t maximum_storage = 202U * 2U * sizeof(float);
    require(owned_storage >= minimum_storage && owned_storage <= maximum_storage,
            "stereo delay storage is not bounded near the four-millisecond ring");

    tabletfx::Xr1WowFlutterParameters parameters;
    parameters.wow_rate_hz = 100.0F;
    parameters.wow_depth_ms = 4.0F;
    parameters.flutter_rate_hz = 100.0F;
    parameters.flutter_depth_ms = 4.0F;
    parameters.mix = -1.0F;
    parameters.smoothing_ms = 2000.0F;
    effect.set_parameters(parameters);
    const auto bounded = effect.parameters();
    require(bounded.wow_rate_hz == 2.0F && bounded.wow_depth_ms == 1.0F &&
                bounded.flutter_rate_hz == 12.0F &&
                bounded.flutter_depth_ms == 0.5F && bounded.mix == 0.0F &&
                bounded.smoothing_ms == 1000.0F,
            "project control bounds changed");

    parameters.wow_rate_hz = std::numeric_limits<float>::quiet_NaN();
    parameters.wow_depth_ms = std::numeric_limits<float>::infinity();
    parameters.flutter_rate_hz = std::numeric_limits<float>::quiet_NaN();
    parameters.flutter_depth_ms = std::numeric_limits<float>::infinity();
    parameters.mix = std::numeric_limits<float>::quiet_NaN();
    parameters.smoothing_ms = std::numeric_limits<float>::quiet_NaN();
    effect.set_parameters(parameters);
    const auto finite = effect.parameters();
    require(finite.wow_rate_hz == 0.31F && finite.wow_depth_ms == 0.25F &&
                finite.flutter_rate_hz == 6.2F &&
                finite.flutter_depth_ms == 0.10F && finite.mix == 0.25F &&
                finite.smoothing_ms == 10.0F,
            "non-finite project controls did not use safe defaults");

    struct ParameterBinding {
        std::string_view key;
        float tabletfx::Xr1WowFlutterParameters::*field;
    };
    constexpr std::array<ParameterBinding, 6> bindings{{
        {"wow_rate_hz", &tabletfx::Xr1WowFlutterParameters::wow_rate_hz},
        {"wow_depth_ms", &tabletfx::Xr1WowFlutterParameters::wow_depth_ms},
        {"flutter_rate_hz", &tabletfx::Xr1WowFlutterParameters::flutter_rate_hz},
        {"flutter_depth_ms", &tabletfx::Xr1WowFlutterParameters::flutter_depth_ms},
        {"mix", &tabletfx::Xr1WowFlutterParameters::mix},
        {"smoothing_ms", &tabletfx::Xr1WowFlutterParameters::smoothing_ms},
    }};
    for (const auto& binding : bindings) {
        const auto found = std::find_if(
            descriptor.parameters.begin(), descriptor.parameters.end(),
            [&](const auto& parameter) { return parameter.key == binding.key; });
        require(found != descriptor.parameters.end(),
                "parameter field has no descriptor entry");
        require(std::count_if(
                    descriptor.parameters.begin(), descriptor.parameters.end(),
                    [&](const auto& parameter) {
                        return parameter.key == binding.key;
                    }) == 1,
                "parameter field has duplicate descriptor entries");
        require(defaults.*(binding.field) == found->default_value,
                "parameter default disagrees with its descriptor");
        require(found->default_value >= found->minimum &&
                    found->default_value <= found->maximum && found->step > 0.0F,
                "descriptor contains an invalid default, range, or editor step");

        tabletfx::Xr1WowFlutterParameters candidate{};
        candidate.*(binding.field) = found->minimum - 1.0F;
        effect.set_parameters(candidate);
        require(effect.parameters().*(binding.field) == found->minimum,
                "control lower bound disagrees with its descriptor");

        candidate.*(binding.field) = found->maximum + 1.0F;
        effect.set_parameters(candidate);
        require(effect.parameters().*(binding.field) == found->maximum,
                "control upper bound disagrees with its descriptor");

        candidate.*(binding.field) = std::numeric_limits<float>::quiet_NaN();
        effect.set_parameters(candidate);
        require(effect.parameters().*(binding.field) == found->default_value,
                "non-finite control fallback disagrees with its descriptor");
    }
}

void test_immediate_dry_and_fixed_wet_center() {
    tabletfx::Xr1WowFlutterParameters parameters;
    parameters.mix = 0.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::Xr1WowFlutter dry(48000.0F, 1U, parameters);
    std::array<float, 257> input{};
    for (std::size_t i = 0U; i < input.size(); ++i) {
        input[i] = static_cast<float>(static_cast<int>(i % 19U) - 9) / 9.0F;
    }
    const auto original = input;
    dry.process(input, 1U);
    require(input == original, "Mix=0 did not preserve the exact immediate dry path");

    parameters.wow_depth_ms = 0.0F;
    parameters.flutter_depth_ms = 0.0F;
    parameters.mix = 1.0F;
    tabletfx::Xr1WowFlutter wet(48000.0F, 1U, parameters);
    std::array<float, 160> impulse{};
    impulse[0] = 1.0F;
    wet.process(impulse, 1U);
    require(std::all_of(impulse.begin(), impulse.begin() + 95,
                        [](float value) { return std::abs(value) < 1.0e-7F; }),
            "wet output arrived before its fixed 2 ms center delay");
    require(std::abs(impulse[96] - 1.0F) < 1.0e-5F,
            "zero-modulation wet impulse did not land at exactly 2 ms");
}

void test_modulation_response_and_depth_bound() {
    tabletfx::Xr1WowFlutterParameters parameters;
    parameters.wow_rate_hz = 0.5F;
    parameters.wow_depth_ms = 1.0F;
    parameters.flutter_rate_hz = 8.0F;
    parameters.flutter_depth_ms = 0.5F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::Xr1WowFlutter effect(48000.0F, 2U, parameters);

    constexpr std::size_t frames = 48000U;
    constexpr float source_hz = 1000.0F;
    std::vector<float> signal(frames * 2U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float phase = 2.0F * std::numbers::pi_v<float> * source_hz *
                            static_cast<float>(frame) / 48000.0F;
        signal[frame * 2U] = std::sin(phase);
        signal[frame * 2U + 1U] = std::cos(phase);
    }
    effect.process(signal, 2U);

    double previous_phase = 0.0;
    double unwrapped_phase = 0.0;
    double window_start_phase = 0.0;
    float minimum_frequency = std::numeric_limits<float>::max();
    float maximum_frequency = 0.0F;
    for (std::size_t frame = 256U; frame < frames; ++frame) {
        const double phase = std::atan2(
            static_cast<double>(signal[frame * 2U]),
            static_cast<double>(signal[frame * 2U + 1U]));
        if (frame > 256U) {
            unwrapped_phase += std::remainder(
                phase - previous_phase, 2.0 * std::numbers::pi_v<double>);
        }
        previous_phase = phase;
        if ((frame - 255U) % 240U == 0U) {
            const float estimate = static_cast<float>(
                (unwrapped_phase - window_start_phase) * 48000.0 /
                (2.0 * std::numbers::pi_v<double> * 240.0));
            minimum_frequency = std::min(minimum_frequency, estimate);
            maximum_frequency = std::max(maximum_frequency, estimate);
            window_start_phase = unwrapped_phase;
        }
    }
    require(minimum_frequency < 990.0F && maximum_frequency > 1010.0F,
            "wow/flutter did not produce bounded bidirectional pitch modulation");
    require(std::all_of(signal.begin(), signal.end(),
                        [](float value) { return std::isfinite(value); }),
            "maximum summed depth produced a non-finite signal");
}

void test_stereo_linking_and_channel_isolation() {
    tabletfx::Xr1WowFlutter stereo(48000.0F, 2U);
    constexpr std::size_t frames = 2048U;
    std::vector<float> linked(frames * 2U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float value = 0.4F * std::sin(
            2.0F * std::numbers::pi_v<float> * 440.0F *
            static_cast<float>(frame) / 48000.0F);
        linked[frame * 2U] = value;
        linked[frame * 2U + 1U] = value;
    }
    stereo.process(linked, 2U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        require(linked[frame * 2U] == linked[frame * 2U + 1U],
                "stereo channels did not share identical modulation phase");
    }

    tabletfx::Xr1WowFlutter isolated(48000.0F, 2U);
    std::array<float, 2048> left_only{};
    left_only[0] = 1.0F;
    isolated.process(left_only, 2U);
    for (std::size_t frame = 0U; frame < left_only.size() / 2U; ++frame) {
        require(left_only[frame * 2U + 1U] == 0.0F,
                "left wow/flutter input leaked into the right channel");
    }
}

void test_block_partition_reset_and_phase_reset() {
    tabletfx::Xr1WowFlutter whole(48000.0F, 2U);
    tabletfx::Xr1WowFlutter partitioned(48000.0F, 2U);
    std::vector<float> source(8192U);
    for (std::size_t i = 0U; i < source.size(); ++i) {
        source[i] = 0.3F * std::sin(
            2.0F * std::numbers::pi_v<float> * 330.0F *
            static_cast<float>(i / 2U) / 48000.0F);
    }
    auto a = source;
    auto b = source;
    whole.process(a, 2U);
    for (std::size_t offset = 0U; offset < b.size();) {
        const std::size_t count = std::min<std::size_t>(318U, b.size() - offset);
        partitioned.process(std::span<float>(b.data() + offset, count), 2U);
        offset += count;
    }
    require(a == b, "output changed with callback block partitioning");

    tabletfx::Xr1WowFlutterParameters changed;
    changed.wow_rate_hz = 0.7F;
    changed.wow_depth_ms = 0.8F;
    changed.flutter_rate_hz = 9.0F;
    changed.flutter_depth_ms = 0.4F;
    changed.mix = 0.65F;
    whole.set_parameters(changed);
    partitioned.set_parameters(changed);
    std::array<float, 256> change_a{};
    change_a.fill(0.2F);
    auto change_b = change_a;
    whole.process(change_a, 2U);
    partitioned.process(change_b, 2U);
    require(change_a == change_b, "smoothed retarget depends on block partitioning");

    whole.reset();
    tabletfx::Xr1WowFlutter fresh(48000.0F, 2U, changed);
    std::array<float, 512> reset_a{};
    reset_a[0] = 1.0F;
    auto reset_b = reset_a;
    whole.process(reset_a, 2U);
    fresh.process(reset_b, 2U);
    require(reset_a == reset_b, "reset state does not match a fresh processor");

    whole.process(change_a, 2U);
    whole.reset_modulation_phase();
    fresh.process(change_b, 2U);
    fresh.reset_modulation_phase();
    std::array<float, 512> phase_a{};
    phase_a.fill(0.1F);
    auto phase_b = phase_a;
    whole.process(phase_a, 2U);
    fresh.process(phase_b, 2U);
    require(phase_a == phase_b,
            "modulation-phase reset did not preserve deterministic state");
}

void test_non_finite_layout_and_process_allocations() {
    tabletfx::Xr1WowFlutter effect;
    std::array<float, 64> mismatched{};
    mismatched.fill(0.25F);
    const auto before = mismatched;
    effect.process(mismatched, 1U);
    require(mismatched == before, "mismatched layout modified input samples");

    std::array<float, 128> invalid{};
    invalid[0] = std::numeric_limits<float>::infinity();
    invalid[4] = std::numeric_limits<float>::quiet_NaN();
    effect.process(invalid, 2U);
    require(std::all_of(invalid.begin(), invalid.end(),
                        [](float value) { return std::isfinite(value); }),
            "non-finite samples were not replaced with finite output");

    std::array<float, 256> samples{};
    for (std::size_t i = 0U; i < samples.size(); ++i) {
        samples[i] = 0.4F * std::sin(static_cast<float>(i) * 0.13F);
    }
    const std::size_t before_allocations =
        allocation_count.load(std::memory_order_relaxed);
    for (int i = 0; i < 100; ++i) effect.process(samples, 2U);
    const std::size_t after_allocations =
        allocation_count.load(std::memory_order_relaxed);
    require(before_allocations == after_allocations,
            "process() allocated memory");
}

void test_invalid_construction() {
    bool invalid_rate = false;
    try {
        tabletfx::Xr1WowFlutter invalid(100.0F, 1U);
    } catch (const std::invalid_argument&) {
        invalid_rate = true;
    }
    require(invalid_rate, "unsupported sample rate was accepted");

    bool invalid_channels = false;
    try {
        tabletfx::Xr1WowFlutter invalid(48000.0F, 3U);
    } catch (const std::invalid_argument&) {
        invalid_channels = true;
    }
    require(invalid_channels, "unsupported channel count was accepted");
}

}  // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_memory();
        test_immediate_dry_and_fixed_wet_center();
        test_modulation_response_and_depth_bound();
        test_stereo_linking_and_channel_isolation();
        test_block_partition_reset_and_phase_reset();
        test_non_finite_layout_and_process_allocations();
        test_invalid_construction();
        std::cout << "XR1 Wow Flutter tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "XR1 Wow Flutter test failure: " << error.what() << '\n';
        return 1;
    }
}
