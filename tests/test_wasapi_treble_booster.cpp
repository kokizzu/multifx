#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <new>
#include <string>
#include <string_view>

#ifndef TABLETFX_SOURCE_DIR
#define TABLETFX_SOURCE_DIR "."
#endif

namespace {

std::atomic<std::size_t> allocation_count{0U};

bool expect(const bool condition, const char* label) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_TREBLE_BOOSTER_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_host_option_defaults_and_bounds() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("treble-booster", effect) &&
                    wasapi_live_effect_id(effect) == "treble-booster",
                "Windows host recognizes the Treble Booster effect ID")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> default_args{
        "--effect", "treble-booster"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(default_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::treble_booster &&
                    options.treble_booster.cutoff_hz == 500.0F &&
                    options.treble_booster.boost_db == 6.0F &&
                    options.treble_booster.level_db == 0.0F &&
                    options.treble_booster.mix == 1.0F &&
                    options.treble_booster.smoothing_ms == 10.0F,
                "Treble Booster CLI defaults match the project parameters")) {
        return false;
    }

    constexpr std::array<std::string_view, 12U> minimum_args{
        "--effect", "treble-booster",
        "--treble-booster-cutoff-hz", "200",
        "--treble-booster-boost-db", "0",
        "--treble-booster-level-db", "-24",
        "--treble-booster-mix", "0",
        "--treble-booster-smoothing-ms", "0"};
    constexpr std::array<std::string_view, 12U> maximum_args{
        "--effect", "treble-booster",
        "--treble-booster-cutoff-hz", "1800",
        "--treble-booster-boost-db", "18",
        "--treble-booster-level-db", "12",
        "--treble-booster-mix", "1",
        "--treble-booster-smoothing-ms", "100"};
    WasapiLiveHostOptions minimum_options;
    WasapiLiveHostOptions maximum_options;
    if (!expect(parse_wasapi_live_host_options(minimum_args, minimum_options,
                                               error) &&
                    parse_wasapi_live_host_options(maximum_args, maximum_options,
                                                   error) &&
                    minimum_options.treble_booster.cutoff_hz == 200.0F &&
                    minimum_options.treble_booster.boost_db == 0.0F &&
                    minimum_options.treble_booster.level_db == -24.0F &&
                    minimum_options.treble_booster.mix == 0.0F &&
                    minimum_options.treble_booster.smoothing_ms == 0.0F &&
                    maximum_options.treble_booster.cutoff_hz == 1800.0F &&
                    maximum_options.treble_booster.boost_db == 18.0F &&
                    maximum_options.treble_booster.level_db == 12.0F &&
                    maximum_options.treble_booster.mix == 1.0F &&
                    maximum_options.treble_booster.smoothing_ms == 100.0F,
                "Treble Booster accepts every documented parameter endpoint")) {
        return false;
    }

    constexpr std::array<std::array<std::string_view, 4U>, 12U>
        invalid_arguments{{
            {"--effect", "treble-booster", "--treble-booster-cutoff-hz", "199"},
            {"--effect", "treble-booster", "--treble-booster-cutoff-hz", "1801"},
            {"--effect", "treble-booster", "--treble-booster-boost-db", "-0.1"},
            {"--effect", "treble-booster", "--treble-booster-boost-db", "18.1"},
            {"--effect", "treble-booster", "--treble-booster-level-db", "-24.1"},
            {"--effect", "treble-booster", "--treble-booster-level-db", "12.1"},
            {"--effect", "treble-booster", "--treble-booster-mix", "-0.01"},
            {"--effect", "treble-booster", "--treble-booster-mix", "1.01"},
            {"--effect", "treble-booster", "--treble-booster-smoothing-ms", "-0.1"},
            {"--effect", "treble-booster", "--treble-booster-smoothing-ms", "100.1"},
            {"--effect", "treble-booster", "--treble-booster-cutoff-hz", "nan"},
            {"--effect", "peak-limiter", "--treble-booster-boost-db", "6"},
        }};
    for (const auto& arguments : invalid_arguments) {
        WasapiLiveHostOptions rejected_options;
        if (!parse_wasapi_live_host_options(arguments, rejected_options, error)) {
            continue;
        }
        return expect(false,
                      "Treble Booster rejects out-of-range, nonfinite, and mismatched options");
    }
    return true;
}

bool test_portable_wasapi_callback_with_local_guitar_di() {
    using tabletfx::TrebleBoosterParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    const auto fixture_path = std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    tabletfx::AudioBuffer guitar_di;
    try {
        guitar_di = tabletfx::read_wav(fixture_path);
    } catch (const std::exception&) {
        return expect(false, "load the local Guitar-TECHS DI WAV fixture");
    }
    if (!expect(guitar_di.sample_rate == 48000U && guitar_di.channels == 2U &&
                    guitar_di.frames() >= 128U,
                "local guitar DI fixture is 48 kHz stereo audio")) {
        return false;
    }

    WasapiLiveEffectProcessor other_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::treble_booster);
    TrebleBoosterParameters parameters{};
    if (!expect(processor.supported() &&
                    !other_effect.configure_treble_booster(parameters) &&
                    processor.configure_treble_booster(parameters),
                "configure Treble Booster only for its selected route")) {
        return false;
    }

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(processor.configure_runtime(runtime) && processor.ready(),
                "prepare the portable 48 kHz stereo WASAPI callback route")) {
        return false;
    }
    const std::size_t memory_before = processor.treble_booster_memory_bytes();
    if (!expect(memory_before > 0U,
                "prepared Treble Booster reports its fixed effect memory")) {
        return false;
    }

    constexpr std::size_t kFramesPerCallback = 128U;
    constexpr std::size_t kCallbacks = 64U;
    constexpr std::size_t kSamplesPerCallback = kFramesPerCallback * 2U;
    const std::size_t start_frame = guitar_di.frames() > 16384U ? 4096U : 0U;
    if (!expect(start_frame + kFramesPerCallback * kCallbacks <=
                    guitar_di.frames(),
                "local guitar DI contains the callback test window")) {
        return false;
    }

    std::array<float, kSamplesPerCallback> input{};
    std::array<float, kSamplesPerCallback> output{};
    double difference_energy = 0.0;
    bool finite_output = true;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        const std::size_t source_offset =
            (start_frame + callback * kFramesPerCallback) * 2U;
        std::copy_n(guitar_di.interleaved.data() + source_offset,
                    kSamplesPerCallback, input.data());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(kFramesPerCallback));
        for (std::size_t sample = 0U; sample < kSamplesPerCallback; ++sample) {
            finite_output = finite_output && std::isfinite(output[sample]);
            const double difference =
                static_cast<double>(output[sample]) - input[sample];
            difference_energy += difference * difference;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const std::size_t memory_after = processor.treble_booster_memory_bytes();
    return expect(finite_output && difference_energy > 1.0e-9 &&
                      memory_before == memory_after &&
                      allocations_before == allocations_after &&
                      !processor.callback_failed(),
                  "local guitar DI is changed by finite Treble Booster output with stable memory and no callback allocations");
}

} // namespace

void* operator new(const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    if (!test_host_option_defaults_and_bounds()) return 1;
    if (!test_portable_wasapi_callback_with_local_guitar_di()) return 1;
    std::puts("WASAPI_TREBLE_BOOSTER_TEST_PASS");
    return 0;
}
