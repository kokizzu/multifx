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

bool expect(bool condition, const char* label) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_REEL_DISTORTED_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_cli_defaults_and_bounds() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId id = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("reel-distorted", id) &&
                    id == WasapiLiveEffectId::reel_distorted &&
                    wasapi_live_effect_id(id) == "reel-distorted",
                "portable host recognizes the Reel Distorted effect ID")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> default_args{
        "--effect", "reel-distorted"};
    WasapiLiveHostOptions defaults;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(default_args, defaults, error) &&
                    defaults.selected_effect == WasapiLiveEffectId::reel_distorted &&
                    defaults.reel_distorted.saturation == 0.24F &&
                    defaults.reel_distorted.tape_speed == 0.55F &&
                    defaults.reel_distorted.texture == 0.4F &&
                    defaults.reel_distorted.low_cut_hz == 0.0F &&
                    defaults.reel_distorted.high_cut == 0.0F &&
                    defaults.reel_distorted.level_db == 0.0F,
                "Reel Distorted CLI defaults match the processor")) {
        return false;
    }

    constexpr std::array<std::string_view, 14U> limits{
        "--effect", "reel-distorted",
        "--reel-distorted-saturation", "0",
        "--reel-distorted-tape-speed", "0",
        "--reel-distorted-texture", "0",
        "--reel-distorted-low-cut-hz", "0",
        "--reel-distorted-high-cut", "0",
        "--reel-distorted-level-db", "-24"};
    constexpr std::array<std::string_view, 14U> maxima{
        "--effect", "reel-distorted",
        "--reel-distorted-saturation", "1",
        "--reel-distorted-tape-speed", "1",
        "--reel-distorted-texture", "1",
        "--reel-distorted-low-cut-hz", "300",
        "--reel-distorted-high-cut", "1",
        "--reel-distorted-level-db", "12"};
    WasapiLiveHostOptions minimum;
    WasapiLiveHostOptions maximum;
    if (!expect(parse_wasapi_live_host_options(limits, minimum, error) &&
                    parse_wasapi_live_host_options(maxima, maximum, error) &&
                    minimum.reel_distorted.saturation == 0.0F &&
                    minimum.reel_distorted.tape_speed == 0.0F &&
                    minimum.reel_distorted.texture == 0.0F &&
                    minimum.reel_distorted.low_cut_hz == 0.0F &&
                    minimum.reel_distorted.high_cut == 0.0F &&
                    minimum.reel_distorted.level_db == -24.0F &&
                    maximum.reel_distorted.saturation == 1.0F &&
                    maximum.reel_distorted.tape_speed == 1.0F &&
                    maximum.reel_distorted.texture == 1.0F &&
                    maximum.reel_distorted.low_cut_hz == 300.0F &&
                    maximum.reel_distorted.high_cut == 1.0F &&
                    maximum.reel_distorted.level_db == 12.0F,
                "CLI accepts each project parameter endpoint")) {
        return false;
    }

    constexpr std::array<std::array<std::string_view, 4U>, 13U> invalid{{
        {"--effect", "reel-distorted", "--reel-distorted-saturation", "-0.1"},
        {"--effect", "reel-distorted", "--reel-distorted-saturation", "1.1"},
        {"--effect", "reel-distorted", "--reel-distorted-tape-speed", "-0.1"},
        {"--effect", "reel-distorted", "--reel-distorted-tape-speed", "1.1"},
        {"--effect", "reel-distorted", "--reel-distorted-texture", "-0.1"},
        {"--effect", "reel-distorted", "--reel-distorted-texture", "1.1"},
        {"--effect", "reel-distorted", "--reel-distorted-low-cut-hz", "-1"},
        {"--effect", "reel-distorted", "--reel-distorted-low-cut-hz", "301"},
        {"--effect", "reel-distorted", "--reel-distorted-high-cut", "-0.1"},
        {"--effect", "reel-distorted", "--reel-distorted-high-cut", "1.1"},
        {"--effect", "reel-distorted", "--reel-distorted-level-db", "-24.1"},
        {"--effect", "reel-distorted", "--reel-distorted-level-db", "12.1"},
        {"--effect", "peak-limiter", "--reel-distorted-level-db", "0"},
    }};
    for (const auto& arguments : invalid) {
        WasapiLiveHostOptions rejected;
        if (parse_wasapi_live_host_options(arguments, rejected, error)) {
            return expect(false,
                          "CLI rejects invalid or mismatched Reel Distorted options");
        }
    }
    return true;
}

bool test_processor_uses_local_guitar_di_without_callback_allocations() {
    using tabletfx::ReelDistortedParameters;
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
                    guitar_di.frames() >= 128U * 64U,
                "local guitar DI is 48 kHz stereo and long enough")) {
        return false;
    }

    WasapiLiveEffectProcessor wrong_route(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::reel_distorted);
    ReelDistortedParameters parameters{};
    parameters.saturation = 0.7F;
    parameters.tape_speed = 0.35F;
    parameters.texture = 0.8F;
    parameters.low_cut_hz = 140.0F;
    parameters.high_cut = 0.35F;
    parameters.level_db = 0.0F;
    ReelDistortedParameters invalid_parameters = parameters;
    invalid_parameters.high_cut = 1.1F;
    if (!expect(processor.supported() &&
                    !processor.configure_reel_distorted(invalid_parameters) &&
                    !wrong_route.configure_reel_distorted(parameters) &&
                    processor.configure_reel_distorted(parameters),
                "reject invalid values and configure only the matching route before startup")) {
        return false;
    }

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(processor.configure_runtime(runtime) && processor.ready(),
                "prepare the portable 48 kHz stereo route")) {
        return false;
    }
    if (!expect(!processor.configure_reel_distorted(parameters),
                "reject parameter changes after audio startup")) {
        return false;
    }
    const std::size_t memory_before = processor.reel_distorted_memory_bytes();
    if (!expect(memory_before > 0U,
                "prepared processor reports Reel Distorted state memory")) {
        return false;
    }

    constexpr std::size_t kFramesPerCallback = 128U;
    constexpr std::size_t kCallbacks = 64U;
    constexpr std::size_t kSamples = kFramesPerCallback * 2U;
    const std::size_t start_frame = guitar_di.frames() > 16384U ? 4096U : 0U;
    if (!expect(start_frame + kFramesPerCallback * kCallbacks <=
                    guitar_di.frames(),
                "local guitar DI contains the callback test window")) {
        return false;
    }

    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    double difference_energy = 0.0;
    bool finite_output = true;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        const std::size_t source_offset =
            (start_frame + callback * kFramesPerCallback) * 2U;
        std::copy_n(guitar_di.interleaved.data() + source_offset,
                    kSamples, input.data());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(kFramesPerCallback));
        for (std::size_t sample = 0U; sample < kSamples; ++sample) {
            finite_output = finite_output && std::isfinite(output[sample]);
            const double difference =
                static_cast<double>(output[sample]) - input[sample];
            difference_energy += difference * difference;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(finite_output && difference_energy > 1.0e-9 &&
                      memory_before == processor.reel_distorted_memory_bytes() &&
                      allocations_before == allocations_after &&
                      !processor.callback_failed(),
                  "real local-guitar callbacks stay finite, audible, allocation-free, and fixed in memory");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    if (!test_cli_defaults_and_bounds()) return 1;
    if (!test_processor_uses_local_guitar_di_without_callback_allocations()) {
        return 1;
    }
    std::puts("WASAPI_REEL_DISTORTED_TEST_PASS");
    return 0;
}
