#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <string>
#include <string_view>

namespace {

std::atomic<std::size_t> allocation_count{0U};

bool expect(bool condition, const char* label) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_LIVE_HOST_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_live_host_option_parser() {
    using tabletfx::XR1GlobalEQAssign;
    using tabletfx::XR1GlobalEQType;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(options.output_eq.bypass,
                "Windows output EQ starts master-bypassed")) return false;

    constexpr std::array<std::string_view, 10U> active_band_args{
        "--effect", "clean-boost", "--output-eq-band", "3", "peak",
        "left", "4", "1000", "0.707", "active"};
    if (!expect(parse_wasapi_live_host_options(active_band_args, options, error),
                "parse Windows output EQ band controls")) return false;
    const auto& third_band = options.output_eq.bands[2U];
    if (!expect(options.selected_effect == WasapiLiveEffectId::clean_boost &&
                    !options.output_eq.bypass &&
                    third_band.type == XR1GlobalEQType::Peak &&
                    third_band.assign == XR1GlobalEQAssign::Left &&
                    third_band.gain_db == 4.0F &&
                    third_band.frequency_hz == 1000.0F &&
                    third_band.q == 0.707F && !third_band.bypass,
                "active band parses and enables master EQ by default")) return false;

    constexpr std::array<std::string_view, 10U> explicit_bypass_args{
        "--output-eq-band", "1", "low-shelf", "right", "-3", "250",
        "1.2", "active", "--output-eq-bypass", "on"};
    if (!expect(parse_wasapi_live_host_options(
                    explicit_bypass_args, options, error) &&
                    options.output_eq.bypass &&
                    options.output_eq.bands[0U].type == XR1GlobalEQType::LowShelf &&
                    options.output_eq.bands[0U].assign == XR1GlobalEQAssign::Right &&
                    !options.output_eq.bands[0U].bypass,
                "explicit master bypass overrides an active band")) return false;

    constexpr std::array<std::string_view, 2U> master_active_args{
        "--output-eq-bypass", "off"};
    if (!expect(parse_wasapi_live_host_options(
                    master_active_args, options, error) &&
                    !options.output_eq.bypass,
                "accept explicit master EQ activation")) return false;

    const WasapiLiveHostOptions previous = options;
    constexpr std::array<std::string_view, 8U> invalid_range_args{
        "--output-eq-band", "2", "peak", "stereo", "13", "1000",
        "0.707", "active"};
    if (!expect(!parse_wasapi_live_host_options(
                    invalid_range_args, options, error) &&
                    options.output_eq.bypass == previous.output_eq.bypass &&
                    options.output_eq.bands[0U].gain_db ==
                        previous.output_eq.bands[0U].gain_db,
                "reject out-of-range EQ without changing saved options")) return false;

    constexpr std::array<std::string_view, 1U> unknown_args{"--unknown"};
    return expect(!parse_wasapi_live_host_options(unknown_args, options, error),
                  "reject unsupported Windows host options");
}

bool measure_output_eq_callback_budget() {
    using tabletfx::XR1GlobalEQParameters;
    using tabletfx::XR1GlobalEQType;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    XR1GlobalEQParameters parameters;
    parameters.bypass = false;
    for (std::size_t band = 0U; band < parameters.bands.size(); ++band) {
        parameters.bands[band].bypass = false;
        parameters.bands[band].type = XR1GlobalEQType::Peak;
        parameters.bands[band].gain_db = band % 2U == 0U ? 2.0F : -2.0F;
    }

    WasapiLiveEffectProcessor bypassed;
    WasapiLiveEffectProcessor active;
    if (!active.configure_global_output_eq(parameters)) return false;
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!bypassed.configure_runtime(runtime) ||
        !active.configure_runtime(runtime)) return false;
    const std::size_t eq_memory_bytes =
        active.global_output_eq_memory_bytes();
    if (eq_memory_bytes == 0U) return false;

    std::array<float, 256U> input{};
    std::array<float, 256U> bypassed_output{};
    std::array<float, 256U> active_output{};
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        const float phase = 6.28318530717958647692F *
                            static_cast<float>(frame) / 128.0F;
        input[frame * 2U] = 0.1F * std::sin(phase * 2.0F);
        input[frame * 2U + 1U] = 0.1F * std::sin(phase * 5.0F);
    }

    for (std::size_t call = 0U; call < 512U; ++call) {
        WasapiLiveEffectProcessor::process_callback(
            &bypassed, input.data(), 2U, bypassed_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &active, input.data(), 2U, active_output.data(), 2U, 128U);
    }

    constexpr std::size_t kBatchCount = 64U;
    constexpr std::size_t kCallsPerBatch = 128U;
    std::array<double, kBatchCount> bypassed_callback_us{};
    std::array<double, kBatchCount> active_callback_us{};
    std::array<double, kBatchCount> incremental_callback_us{};
    const auto measure_batch = [&](WasapiLiveEffectProcessor& processor,
                                   std::array<float, 256U>& output) {
        const auto start = std::chrono::steady_clock::now();
        for (std::size_t call = 0U; call < kCallsPerBatch; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        const auto elapsed = std::chrono::steady_clock::now() - start;
        return std::chrono::duration<double, std::micro>(elapsed).count() /
               static_cast<double>(kCallsPerBatch);
    };
    for (std::size_t batch = 0U; batch < kBatchCount; ++batch) {
        if ((batch % 2U) == 0U) {
            bypassed_callback_us[batch] =
                measure_batch(bypassed, bypassed_output);
            active_callback_us[batch] = measure_batch(active, active_output);
        } else {
            active_callback_us[batch] = measure_batch(active, active_output);
            bypassed_callback_us[batch] =
                measure_batch(bypassed, bypassed_output);
        }
        incremental_callback_us[batch] =
            active_callback_us[batch] - bypassed_callback_us[batch];
    }
    std::sort(bypassed_callback_us.begin(), bypassed_callback_us.end());
    std::sort(active_callback_us.begin(), active_callback_us.end());
    std::sort(incremental_callback_us.begin(), incremental_callback_us.end());
    const double deadline_us =
        static_cast<double>(runtime.max_block_frames) * 1000000.0 /
        static_cast<double>(runtime.sample_rate_hz);
    const double p50_bypassed_us = bypassed_callback_us[kBatchCount / 2U];
    const double p95_bypassed_us = bypassed_callback_us[
        (kBatchCount * 95U + 99U) / 100U - 1U];
    const double p50_active_us = active_callback_us[kBatchCount / 2U];
    const double p95_active_us = active_callback_us[
        (kBatchCount * 95U + 99U) / 100U - 1U];
    const double p50_incremental_us = incremental_callback_us[kBatchCount / 2U];
    const double p95_incremental_us = incremental_callback_us[
        (kBatchCount * 95U + 99U) / 100U - 1U];
    std::printf(
        "WASAPI_LIVE_OUTPUT_EQ_BENCH frames=%u sample_rate=%u deadline_us=%.3f "
        "processor_object_bytes=%zu eq_memory_bytes=%zu "
        "bypassed_batchavg_p50_p95_us=%.3f/%.3f "
        "active_batchavg_p50_p95_us=%.3f/%.3f "
        "increment_batchavg_p50_p95_us=%.3f/%.3f active_p95_pct=%.4f "
        "increment_p95_pct=%.4f\n",
        runtime.max_block_frames, runtime.sample_rate_hz, deadline_us,
        sizeof(active), eq_memory_bytes, p50_bypassed_us, p95_bypassed_us,
        p50_active_us, p95_active_us, p50_incremental_us,
        p95_incremental_us, 100.0 * p95_active_us / deadline_us,
        100.0 * p95_incremental_us / deadline_us);
    return !bypassed.callback_failed() && !active.callback_failed();
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::wasapi_live_effect_id;

    if (!test_live_host_option_parser()) return 1;

    WasapiLiveEffectId selected = WasapiLiveEffectId::clean_boost;
    if (!expect(parse_wasapi_live_effect_id("peak-limiter", selected) &&
                    selected == WasapiLiveEffectId::peak_limiter,
                "stable peak-limiter ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("clean-boost", selected) &&
                    wasapi_live_effect_id(selected) == "clean-boost",
                "stable clean-boost ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("audio-driven-synth", selected) &&
                    selected == WasapiLiveEffectId::audio_driven_synth &&
                    wasapi_live_effect_id(selected) == "audio-driven-synth",
                "stable Audio-Driven Synth ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("prime-drum-machine", selected) &&
                    selected == WasapiLiveEffectId::prime_drum_machine &&
                    wasapi_live_effect_id(selected) == "prime-drum-machine",
                "stable Prime-inspired Drum Machine ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id(
                    "prime-drum-machine-count-in", selected) &&
                    selected == WasapiLiveEffectId::prime_drum_machine_count_in &&
                    wasapi_live_effect_id(selected) == "prime-drum-machine-count-in",
                "stable Drum Machine Count-In ID")) return 1;
    if (!expect(!parse_wasapi_live_effect_id("unknown-effect", selected),
                "reject unknown effect ID")) return 1;

    {
        WasapiLiveEffectProcessor processor;
        std::array<float, 2U> input{0.25F, -0.25F};
        std::array<float, 2U> output{9.0F, 9.0F};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 1U);
        if (!expect(output == std::array<float, 2U>{0.0F, 0.0F} &&
                        !processor.callback_failed(),
                    "startup remains silent until runtime is configured")) return 1;

        const WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.global_output_eq_memory_bytes() == 0U,
                    "output EQ storage is prepared outside the constructor")) return 1;
        if (!expect(processor.configure_runtime(stereo_runtime),
                    "configure default stereo runtime")) return 1;
        if (!expect(processor.global_output_eq_memory_bytes() > 0U,
                    "runtime prepares fixed output EQ storage")) return 1;
        if (!expect(processor.global_output_eq_memory_bytes() ==
                        sizeof(tabletfx::XR1GlobalEQ),
                    "output EQ memory reports the fixed processor size")) return 1;
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 1U);
        if (!expect(output == input, "default limiter leaves safe signal unchanged")) return 1;
        if (!expect(!processor.configure_global_output_eq(
                        tabletfx::XR1GlobalEQParameters{}),
                    "reject output EQ edits after runtime publication")) return 1;

        input = {1.0F, -1.0F};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 1U);
        if (!expect(std::abs(output[0]) <= 0.891251F &&
                        std::abs(output[1]) <= 0.891251F,
                    "default limiter clamps to its -1 dBFS ceiling")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor(WasapiLiveEffectId::clean_boost);
        const WasapiRuntimeInfo mono_to_stereo{44100U, 64U, 1U, 2U};
        if (!expect(processor.configure_runtime(mono_to_stereo),
                    "configure mono-in stereo-out runtime")) return 1;
        const std::array<float, 2U> input{0.2F, -0.4F};
        std::array<float, 4U> output{};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 1U, output.data(), 2U, 2U);
        if (!expect(output == std::array<float, 4U>{0.2F, 0.2F, -0.4F, -0.4F},
                    "mono capture duplicates to stereo without allocation")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor(WasapiLiveEffectId::audio_driven_synth);
        const WasapiRuntimeInfo stereo_runtime{44100U, 128U, 2U, 2U};
        if (!expect(processor.supported() && processor.configure_runtime(stereo_runtime),
                    "configure 44.1 kHz stereo synth runtime")) return 1;
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const float sample = 0.3F * std::sin(
                6.28318530717958647692F * 440.0F *
                static_cast<float>(frame) / 44100.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = -0.8F * sample;
        }
        const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        double difference_energy = 0.0;
        for (std::size_t index = 0U; index < output.size(); ++index) {
            const double difference = static_cast<double>(output[index]) - input[index];
            difference_energy += difference * difference;
        }
        for (std::size_t call = 0U; call < 500U; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
        if (!expect(difference_energy > 1.0e-5 &&
                        allocations_before == allocations_after &&
                        !processor.callback_failed(),
                    "synth produces processed audio without callback allocation")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor(
            WasapiLiveEffectId::prime_drum_machine_count_in);
        const WasapiRuntimeInfo mono_to_stereo{44100U, 128U, 1U, 2U};
        if (!expect(processor.supported() && processor.configure_runtime(mono_to_stereo),
                    "configure 44.1 kHz Drum Machine Count-In runtime")) return 1;

        std::array<float, 128U> input{};
        std::array<float, 256U> output{};
        const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 690U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 1U, output.data(), 2U, 128U);
        }
        const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
        double pattern_energy = 0.0;
        for (std::size_t index = 16U; index < output.size(); ++index) {
            pattern_energy += static_cast<double>(output[index]) * output[index];
        }
        if (!expect(pattern_energy > 1.0e-5 &&
                        allocations_before == allocations_after &&
                        !processor.callback_failed(),
                    "WASAPI Count-In enters the pattern at 44.1 kHz without callback allocation")) return 1;
    }

    {
        using tabletfx::XR1GlobalEQAssign;
        using tabletfx::XR1GlobalEQParameters;
        using tabletfx::XR1GlobalEQType;

        WasapiLiveEffectProcessor processor;
        XR1GlobalEQParameters parameters;
        parameters.bypass = false;
        for (auto& band : parameters.bands) band.bypass = true;
        parameters.bands[0].assign = XR1GlobalEQAssign::Left;
        parameters.bands[0].type = XR1GlobalEQType::HighPass;
        parameters.bands[0].frequency_hz = 1000.0F;
        parameters.bands[0].bypass = false;
        if (!expect(processor.configure_global_output_eq(parameters),
                    "configure pre-runtime output EQ")) return 1;
        const WasapiRuntimeInfo stereo_runtime{44100U, 128U, 2U, 2U};
        if (!expect(processor.configure_runtime(stereo_runtime),
                    "configure active output EQ runtime")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            input[frame * 2U] = 0.25F;
            input[frame * 2U + 1U] = 0.4F;
        }
        const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 16U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
        double left_energy = 0.0;
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            left_energy += static_cast<double>(output[frame * 2U]) *
                           output[frame * 2U];
        }
        if (!expect(left_energy / 128.0 < 0.0025 &&
                        std::abs(output[255] - 0.4F) < 1.0e-6F &&
                        allocations_before == allocations_after &&
                        !processor.callback_failed(),
                    "active output EQ filters only its assigned side without callback allocation")) return 1;
    }

    {
        using tabletfx::XR1GlobalEQParameters;
        using tabletfx::XR1GlobalEQType;

        WasapiLiveEffectProcessor processor;
        XR1GlobalEQParameters parameters;
        parameters.bypass = false;
        for (auto& band : parameters.bands) band.bypass = true;
        parameters.bands[2].type = XR1GlobalEQType::Peak;
        parameters.bands[2].frequency_hz = 1000.0F;
        parameters.bands[2].gain_db = 12.0F;
        parameters.bands[2].q = 0.707F;
        parameters.bands[2].bypass = false;
        if (!expect(processor.configure_global_output_eq(parameters),
                    "configure output EQ ahead of safety limiter")) return 1;
        const WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.configure_runtime(stereo_runtime),
                    "configure boosted output EQ runtime")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        double output_peak = 0.0;
        for (std::size_t callback = 0U; callback < 24U; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                const float sample = static_cast<float>(0.5 * std::sin(
                    6.28318530717958647692 * 1000.0 * absolute_frame /
                    static_cast<double>(stereo_runtime.sample_rate_hz)));
                input[frame * 2U] = sample;
                input[frame * 2U + 1U] = sample;
            }
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            for (float sample : output) {
                output_peak = std::max(output_peak,
                                       std::abs(static_cast<double>(sample)));
            }
        }
        if (!expect(output_peak > 0.7 && output_peak <= 0.8914 &&
                        !processor.callback_failed(),
                    "output EQ boost precedes the final -1 dBFS safety limiter")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        const WasapiRuntimeInfo stereo_to_mono{48000U, 128U, 2U, 1U};
        if (!expect(processor.configure_runtime(stereo_to_mono),
                    "configure stereo-in mono-out runtime")) return 1;
        const std::array<float, 2U> input{0.2F, 0.4F};
        std::array<float, 1U> output{};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 1U, 1U);
        if (!expect(std::abs(output[0] - 0.3F) < 1.0e-6F,
                    "stereo capture averages to mono")) return 1;

        std::array<float, 2U> invalid_output{7.0F, 7.0F};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, invalid_output.data(), 2U, 1U);
        if (!expect(processor.callback_failed() &&
                        invalid_output == std::array<float, 2U>{0.0F, 0.0F},
                    "runtime layout change silences output and raises status")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        const WasapiRuntimeInfo unsupported_runtime{48000U, 128U, 6U, 2U};
        if (!expect(!processor.configure_runtime(unsupported_runtime),
                    "reject multichannel core layout")) return 1;
        if (!expect(!processor.configure_runtime(
                        WasapiRuntimeInfo{192001U, 128U, 2U, 2U}),
                    "reject unsupported sample rate")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        if (!expect(processor.configure_runtime(
                        WasapiRuntimeInfo{48000U, 128U, 2U, 2U}),
                    "configure callback allocation test")) return 1;
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        input.fill(0.1F);
        const auto before = allocation_count.load(std::memory_order_relaxed);
        for (std::size_t call = 0U; call < 500U; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        const auto after = allocation_count.load(std::memory_order_relaxed);
        if (!expect(before == after && !processor.callback_failed(),
                    "500 prepared callbacks allocate nothing")) return 1;
    }

    if (!expect(measure_output_eq_callback_budget(),
                "measure active output EQ callback budget")) return 1;
    std::puts("WASAPI live host processor tests passed");
    return 0;
}
