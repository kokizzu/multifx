#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"
#include "tabletfx/effects/stereo_filter.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <string>
#include <string_view>

namespace {

std::atomic<std::size_t> allocation_count{0U};

bool expect(const bool condition, const char* label) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_STEREO_FILTER_RANDOM_LFO_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_options() {
    using tabletfx::StereoFilterLfoShape;
    using tabletfx::StereoFilterType;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr std::array<std::string_view, 14U> valid_arguments{
        "--effect", "stereo-filter",
        "--stereo-filter-lfo", "on",
        "--stereo-filter-lfo-shape", "random",
        "--stereo-filter-lfo-rate-hz", "4",
        "--stereo-filter-frequency-hz", "250",
        "--stereo-filter-mod-frequency-hz", "5000",
        "--stereo-filter-lfo-quantize-steps", "16"};
    constexpr std::array<std::string_view, 4U> wrong_effect_arguments{
        "--effect", "peak-limiter", "--stereo-filter-lfo-shape", "random"};
    constexpr std::array<std::string_view, 4U> invalid_shape_arguments{
        "--effect", "stereo-filter", "--stereo-filter-lfo-shape", "noise"};
    constexpr std::array<std::string_view, 4U> invalid_rate_arguments{
        "--effect", "stereo-filter", "--stereo-filter-lfo-rate-hz", "20.01"};
    constexpr std::array<std::string_view, 4U> invalid_cutoff_arguments{
        "--effect", "stereo-filter", "--stereo-filter-frequency-hz", "19"};
    constexpr std::array<std::string_view, 4U> invalid_quantize_arguments{
        "--effect", "stereo-filter", "--stereo-filter-lfo-quantize-steps", "33"};
    constexpr std::array<std::string_view, 4U> invalid_one_step_arguments{
        "--effect", "stereo-filter", "--stereo-filter-lfo-quantize-steps", "1"};

    WasapiLiveHostOptions parsed;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(valid_arguments, parsed, error) &&
                    parsed.selected_effect == WasapiLiveEffectId::stereo_filter &&
                    parsed.stereo_filter.type == StereoFilterType::Lowpass &&
                    parsed.stereo_filter.lfo_enabled &&
                    parsed.stereo_filter.lfo_shape == StereoFilterLfoShape::Random &&
                    parsed.stereo_filter.lfo_rate_hz == 4.0F &&
                    parsed.stereo_filter.frequency_hz == 250.0F &&
                    parsed.stereo_filter.mod_frequency_hz == 5000.0F &&
                    parsed.stereo_filter.lfo_quantize_steps == 16U &&
                    parsed.stereo_filter.lfo_astable_beta == 0.0F,
                "parse generic Windows Low-Pass Random LFO controls")) {
        return false;
    }
    if (!expect(!parse_wasapi_live_host_options(wrong_effect_arguments, parsed, error) &&
                    !parse_wasapi_live_host_options(invalid_shape_arguments, parsed, error) &&
                    !parse_wasapi_live_host_options(invalid_rate_arguments, parsed, error) &&
                    !parse_wasapi_live_host_options(invalid_cutoff_arguments, parsed, error) &&
                    !parse_wasapi_live_host_options(invalid_quantize_arguments, parsed, error) &&
                    !parse_wasapi_live_host_options(invalid_one_step_arguments, parsed, error),
                "reject mismatched and out-of-range Windows Random LFO options")) {
        return false;
    }

    struct ShapeCase {
        std::string_view name;
        StereoFilterLfoShape shape;
    };
    constexpr std::array<ShapeCase, 4U> new_shapes{{
        {"log", StereoFilterLfoShape::Log},
        {"exponential", StereoFilterLfoShape::Exponential},
        {"trapezoid", StereoFilterLfoShape::Trapezoid},
        {"astable", StereoFilterLfoShape::Astable},
    }};
    for (const ShapeCase& shape : new_shapes) {
        constexpr std::array<std::string_view, 6U> shape_template{
            "--effect", "stereo-filter", "--stereo-filter-lfo-shape", "",
            "--stereo-filter-lfo-beta", ""};
        auto arguments = shape_template;
        arguments[3] = shape.name;
        arguments[5] = "0.75";
        WasapiLiveHostOptions shape_options;
        if (!expect(parse_wasapi_live_host_options(arguments, shape_options, error) &&
                        shape_options.stereo_filter.lfo_shape == shape.shape &&
                        shape_options.stereo_filter.lfo_astable_beta == 0.75F,
                    "parse Fractal-chart Windows LFO shape and project Beta")) {
            return false;
        }
    }

    constexpr std::array<std::string_view, 6U> beta_zero_arguments{
        "--effect", "stereo-filter", "--stereo-filter-lfo-beta", "0",
        "--stereo-filter-lfo-shape", "astable"};
    constexpr std::array<std::string_view, 6U> beta_one_arguments{
        "--effect", "stereo-filter", "--stereo-filter-lfo-beta", "1",
        "--stereo-filter-lfo-shape", "astable"};
    constexpr std::array<std::string_view, 4U> invalid_beta_low_arguments{
        "--effect", "stereo-filter", "--stereo-filter-lfo-beta", "-0.01"};
    constexpr std::array<std::string_view, 4U> invalid_beta_high_arguments{
        "--effect", "stereo-filter", "--stereo-filter-lfo-beta", "1.01"};
    constexpr std::array<std::string_view, 4U> invalid_beta_nan_arguments{
        "--effect", "stereo-filter", "--stereo-filter-lfo-beta", "nan"};
    constexpr std::array<std::string_view, 4U> invalid_beta_inf_arguments{
        "--effect", "stereo-filter", "--stereo-filter-lfo-beta", "inf"};
    WasapiLiveHostOptions beta_options;
    return expect(parse_wasapi_live_host_options(beta_zero_arguments, beta_options, error) &&
                      beta_options.stereo_filter.lfo_astable_beta == 0.0F &&
                      parse_wasapi_live_host_options(beta_one_arguments, beta_options, error) &&
                      beta_options.stereo_filter.lfo_astable_beta == 1.0F &&
                      !parse_wasapi_live_host_options(invalid_beta_low_arguments, parsed, error) &&
                      !parse_wasapi_live_host_options(invalid_beta_high_arguments, parsed, error) &&
                      !parse_wasapi_live_host_options(invalid_beta_nan_arguments, parsed, error) &&
                      !parse_wasapi_live_host_options(invalid_beta_inf_arguments, parsed, error),
                  "accept Beta endpoints and reject non-finite/out-of-range Windows Beta");
}

bool test_configured_wasapi_callback() {
    using tabletfx::StereoFilter;
    using tabletfx::StereoFilterParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    constexpr std::array<std::string_view, 14U> arguments{
        "--effect", "stereo-filter",
        "--stereo-filter-lfo", "on",
        "--stereo-filter-lfo-shape", "random",
        "--stereo-filter-lfo-rate-hz", "4",
        "--stereo-filter-frequency-hz", "250",
        "--stereo-filter-mod-frequency-hz", "5000",
        "--stereo-filter-lfo-quantize-steps", "16"};
    tabletfx::audio::WasapiLiveHostOptions options;
    std::string error;
    if (!expect(tabletfx::audio::parse_wasapi_live_host_options(
                    arguments, options, error),
                "parse the callback-test configuration")) {
        return false;
    }

    StereoFilterParameters static_parameters = options.stereo_filter;
    static_parameters.lfo_enabled = false;
    WasapiLiveEffectProcessor random_filter(WasapiLiveEffectId::stereo_filter);
    WasapiLiveEffectProcessor static_filter(WasapiLiveEffectId::stereo_filter);
    if (!expect(random_filter.supported() && static_filter.supported() &&
                    random_filter.configure_stereo_filter(options.stereo_filter) &&
                    static_filter.configure_stereo_filter(static_parameters) &&
                    random_filter.configure_runtime(runtime) &&
                    static_filter.configure_runtime(runtime) &&
                    random_filter.ready() && static_filter.ready() &&
                    random_filter.stereo_filter_memory_bytes() > 0U &&
                    random_filter.stereo_filter_memory_bytes() ==
                        static_filter.stereo_filter_memory_bytes(),
                "prepare equal fixed-memory WASAPI Random and static filter routes")) {
        return false;
    }

    StereoFilter random_reference(48000.0F, options.stereo_filter);
    std::array<float, 256U> input{};
    std::array<float, 256U> random_output{};
    std::array<float, 256U> static_output{};
    double dry_difference_energy = 0.0;
    double mode_difference_energy = 0.0;
    double reference_error_energy = 0.0;
    constexpr std::size_t callback_count = 256U;
    const std::size_t memory_before = random_filter.stereo_filter_memory_bytes();
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);

    for (std::size_t callback = 0U; callback < callback_count; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const double phase =
                6.28318530717958647692 * 440.0 * absolute_frame / 48000.0;
            const float sample = static_cast<float>(
                0.16 * std::sin(phase) + 0.05 * std::sin(phase * 3.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample * 0.8F;
        }
        auto expected_random = input;
        random_reference.process(expected_random, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &random_filter, input.data(), 2U, random_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &static_filter, input.data(), 2U, static_output.data(), 2U, 128U);

        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double dry_delta =
                static_cast<double>(random_output[sample]) - input[sample];
            const double mode_delta =
                static_cast<double>(random_output[sample]) - static_output[sample];
            const double reference_delta =
                static_cast<double>(random_output[sample]) - expected_random[sample];
            dry_difference_energy += dry_delta * dry_delta;
            mode_difference_energy += mode_delta * mode_delta;
            reference_error_energy += reference_delta * reference_delta;
            if (!std::isfinite(random_output[sample]) ||
                !std::isfinite(static_output[sample])) {
                return expect(false, "WASAPI Random LFO produced non-finite audio");
            }
        }
    }

    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double sample_count = static_cast<double>(callback_count * input.size());
    const double dry_difference_rms = std::sqrt(dry_difference_energy / sample_count);
    const double mode_difference_rms = std::sqrt(mode_difference_energy / sample_count);
    const double reference_error_rms =
        std::sqrt(reference_error_energy / sample_count);
    const std::size_t memory_after = random_filter.stereo_filter_memory_bytes();
    std::printf(
        "WASAPI_STEREO_FILTER_RANDOM_LFO callbacks=%zu rate_hz=%.2f steps=%u "
        "memory_bytes=%zu dry_difference_rms=%.8f mode_difference_rms=%.8f "
        "shared_core_error_rms=%.9f callback_allocations=%zu\n",
        callback_count, options.stereo_filter.lfo_rate_hz,
        static_cast<unsigned>(options.stereo_filter.lfo_quantize_steps),
        memory_after, dry_difference_rms, mode_difference_rms,
        reference_error_rms, allocations_after - allocations_before);

    return expect(random_filter.ready() && static_filter.ready() &&
                      !random_filter.callback_failed() &&
                      !static_filter.callback_failed() &&
                      dry_difference_rms > 0.01 &&
                      mode_difference_rms > 0.001 &&
                      reference_error_rms < 1.0e-5 &&
                      memory_before == memory_after &&
                      allocations_before == allocations_after,
                  "WASAPI Random LFO changes guitar audio with fixed memory and no callback allocations");
}

bool test_new_shape_callbacks() {
    using tabletfx::StereoFilter;
    using tabletfx::StereoFilterLfoShape;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    struct ShapeCase {
        std::string_view name;
        StereoFilterLfoShape shape;
        std::string_view beta;
    };
    constexpr std::array<ShapeCase, 4U> shapes{{
        {"log", StereoFilterLfoShape::Log, "0.75"},
        {"exponential", StereoFilterLfoShape::Exponential, "0.75"},
        {"trapezoid", StereoFilterLfoShape::Trapezoid, "0.75"},
        {"astable", StereoFilterLfoShape::Astable, "1"},
    }};
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    constexpr std::size_t callback_count = 256U;

    for (const ShapeCase& shape : shapes) {
        const std::array<std::string_view, 14U> arguments{
            "--effect", "stereo-filter",
            "--stereo-filter-lfo", "on",
            "--stereo-filter-lfo-shape", shape.name,
            "--stereo-filter-lfo-beta", shape.beta,
            "--stereo-filter-lfo-rate-hz", "4",
            "--stereo-filter-frequency-hz", "250",
            "--stereo-filter-mod-frequency-hz", "5000"};
        tabletfx::audio::WasapiLiveHostOptions options;
        std::string error;
        if (!expect(tabletfx::audio::parse_wasapi_live_host_options(
                        arguments, options, error) &&
                        options.stereo_filter.lfo_shape == shape.shape,
                    "parse Windows callback shape and Beta")) {
            return false;
        }

        WasapiLiveEffectProcessor processor(WasapiLiveEffectId::stereo_filter);
        if (!expect(processor.supported() &&
                        processor.configure_stereo_filter(options.stereo_filter) &&
                        processor.configure_runtime(runtime) && processor.ready(),
                    "prepare new-shape WASAPI Stereo Filter route")) {
            return false;
        }
        StereoFilter reference(48000.0F, options.stereo_filter);
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        double dry_difference_energy = 0.0;
        double reference_error_energy = 0.0;
        float expected_peak = 0.0F;
        float callback_peak = 0.0F;
        const std::size_t memory_before = processor.stereo_filter_memory_bytes();
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);

        for (std::size_t callback = 0U; callback < callback_count; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                const double phase =
                    6.28318530717958647692 * 440.0 * absolute_frame / 48000.0;
                const float sample = static_cast<float>(
                    0.08 * std::sin(phase) + 0.025 * std::sin(phase * 3.0));
                input[frame * 2U] = sample;
                input[frame * 2U + 1U] = sample * 0.8F;
            }
            auto expected = input;
            reference.process(expected, 2U);
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            for (std::size_t sample = 0U; sample < input.size(); ++sample) {
                const double dry_delta =
                    static_cast<double>(output[sample]) - input[sample];
                const double reference_delta =
                    static_cast<double>(output[sample]) - expected[sample];
                expected_peak = std::max(expected_peak, std::abs(expected[sample]));
                callback_peak = std::max(callback_peak, std::abs(output[sample]));
                dry_difference_energy += dry_delta * dry_delta;
                reference_error_energy += reference_delta * reference_delta;
                if (!std::isfinite(output[sample])) {
                    return expect(false, "new Windows LFO shape produced non-finite audio");
                }
            }
        }

        const double sample_count =
            static_cast<double>(callback_count * input.size());
        const double dry_difference_rms =
            std::sqrt(dry_difference_energy / sample_count);
        const double reference_error_rms =
            std::sqrt(reference_error_energy / sample_count);
        const std::size_t allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        const std::size_t memory_after = processor.stereo_filter_memory_bytes();
        std::printf(
            "WASAPI_STEREO_FILTER_LFO_SHAPE shape=%.*s beta=%.*s callbacks=%zu "
            "memory_bytes=%zu dry_difference_rms=%.8f shared_core_error_rms=%.9f "
            "expected_peak=%.8f callback_peak=%.8f callback_allocations=%zu\n",
            static_cast<int>(shape.name.size()), shape.name.data(),
            static_cast<int>(shape.beta.size()), shape.beta.data(), callback_count,
            memory_after, dry_difference_rms, reference_error_rms,
            expected_peak, callback_peak,
            allocations_after - allocations_before);
        if (!expect(processor.ready() && !processor.callback_failed() &&
                        dry_difference_rms > 0.001 &&
                        expected_peak < 0.85F &&
                        reference_error_rms < 1.0e-5 &&
                        memory_before == memory_after &&
                        allocations_before == allocations_after,
                    "new Windows LFO callback is audible, shared-core exact, fixed-memory, and allocation-free")) {
            return false;
        }
    }
    return true;
}

}  // namespace

void* operator new(const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    if (!test_options() || !test_configured_wasapi_callback() ||
        !test_new_shape_callbacks()) return 1;
    std::puts("All Windows Stereo Filter Random LFO tests passed.");
    return 0;
}
