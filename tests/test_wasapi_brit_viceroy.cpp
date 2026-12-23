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
        std::fprintf(stderr, "WASAPI_BRIT_VICEROY_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_cli_defaults_bounds_and_validation() {
    using tabletfx::BritViceroyDiodeMode;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId id = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("brit-viceroy", id) &&
                    id == WasapiLiveEffectId::brit_viceroy &&
                    wasapi_live_effect_id(id) == "brit-viceroy",
                "portable host recognizes the Brit Viceroy effect ID")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> default_args{
        "--effect", "brit-viceroy"};
    WasapiLiveHostOptions defaults;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(default_args, defaults, error) &&
                    defaults.selected_effect == WasapiLiveEffectId::brit_viceroy &&
                    defaults.brit_viceroy.gain == 0.45F &&
                    defaults.brit_viceroy.diodes == BritViceroyDiodeMode::symmetric &&
                    defaults.brit_viceroy.bass_db == 0.0F &&
                    defaults.brit_viceroy.mid_db == 0.0F &&
                    defaults.brit_viceroy.treble_db == 0.0F &&
                    defaults.brit_viceroy.volume == 0.75F &&
                    defaults.brit_viceroy.level_db == 0.0F,
                "Brit Viceroy CLI defaults match the project processor")) {
        return false;
    }

    constexpr std::array<std::string_view, 16U> minimum_args{
        "--effect", "brit-viceroy",
        "--brit-viceroy-gain", "0",
        "--brit-viceroy-diodes", "symmetric",
        "--brit-viceroy-bass-db", "-12",
        "--brit-viceroy-mid-db", "-12",
        "--brit-viceroy-treble-db", "-12",
        "--brit-viceroy-volume", "0",
        "--brit-viceroy-level-db", "-24"};
    constexpr std::array<std::string_view, 16U> maximum_args{
        "--effect", "brit-viceroy",
        "--brit-viceroy-gain", "1",
        "--brit-viceroy-diodes", "asymmetric",
        "--brit-viceroy-bass-db", "12",
        "--brit-viceroy-mid-db", "12",
        "--brit-viceroy-treble-db", "12",
        "--brit-viceroy-volume", "1",
        "--brit-viceroy-level-db", "12"};
    WasapiLiveHostOptions minimum;
    WasapiLiveHostOptions maximum;
    if (!expect(parse_wasapi_live_host_options(minimum_args, minimum, error) &&
                    parse_wasapi_live_host_options(maximum_args, maximum, error) &&
                    minimum.brit_viceroy.gain == 0.0F &&
                    minimum.brit_viceroy.diodes == BritViceroyDiodeMode::symmetric &&
                    minimum.brit_viceroy.bass_db == -12.0F &&
                    minimum.brit_viceroy.mid_db == -12.0F &&
                    minimum.brit_viceroy.treble_db == -12.0F &&
                    minimum.brit_viceroy.volume == 0.0F &&
                    minimum.brit_viceroy.level_db == -24.0F &&
                    maximum.brit_viceroy.gain == 1.0F &&
                    maximum.brit_viceroy.diodes == BritViceroyDiodeMode::asymmetric &&
                    maximum.brit_viceroy.bass_db == 12.0F &&
                    maximum.brit_viceroy.mid_db == 12.0F &&
                    maximum.brit_viceroy.treble_db == 12.0F &&
                    maximum.brit_viceroy.volume == 1.0F &&
                    maximum.brit_viceroy.level_db == 12.0F,
                "CLI accepts the full project-authored parameter boundaries")) {
        return false;
    }

    constexpr std::array<std::array<std::string_view, 4U>, 13U> invalid_numeric{{
        {"--effect", "brit-viceroy", "--brit-viceroy-gain", "-0.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-gain", "1.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-bass-db", "-12.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-bass-db", "12.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-mid-db", "-12.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-mid-db", "12.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-treble-db", "-12.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-treble-db", "12.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-volume", "-0.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-volume", "1.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-level-db", "-24.1"},
        {"--effect", "brit-viceroy", "--brit-viceroy-level-db", "12.1"},
        {"--effect", "peak-limiter", "--brit-viceroy-level-db", "0"},
    }};
    for (const auto& arguments : invalid_numeric) {
        WasapiLiveHostOptions rejected;
        if (parse_wasapi_live_host_options(arguments, rejected, error)) {
            return expect(false,
                          "CLI rejects out-of-range and mismatched Brit Viceroy options");
        }
    }
    constexpr std::array<std::string_view, 3U> invalid_diode{
        "--effect", "brit-viceroy", "--brit-viceroy-diodes"};
    constexpr std::array<std::string_view, 4U> invalid_diode_value{
        "--effect", "brit-viceroy", "--brit-viceroy-diodes", "led"};
    WasapiLiveHostOptions rejected;
    if (parse_wasapi_live_host_options(invalid_diode, rejected, error) ||
        parse_wasapi_live_host_options(invalid_diode_value, rejected, error)) {
        return expect(false,
                      "CLI requires one of the two project diode-mode choices");
    }
    return true;
}

bool test_processor_uses_local_guitar_di_without_callback_allocations() {
    using tabletfx::BritViceroyDiodeMode;
    using tabletfx::BritViceroyParameters;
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

    WasapiLiveEffectProcessor other(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::brit_viceroy);
    BritViceroyParameters parameters{};
    parameters.gain = 0.8F;
    parameters.diodes = BritViceroyDiodeMode::asymmetric;
    parameters.bass_db = 1.0F;
    parameters.mid_db = -1.5F;
    parameters.treble_db = 2.0F;
    parameters.volume = 0.65F;
    parameters.level_db = 0.0F;
    BritViceroyParameters invalid_parameters = parameters;
    invalid_parameters.diodes = static_cast<BritViceroyDiodeMode>(99U);
    if (!expect(processor.supported() &&
                    !processor.configure_brit_viceroy(invalid_parameters) &&
                    !other.configure_brit_viceroy(parameters) &&
                    processor.configure_brit_viceroy(parameters),
                "reject invalid modes and configure only the selected route before startup")) {
        return false;
    }

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(processor.configure_runtime(runtime) && processor.ready(),
                "prepare the portable 48 kHz stereo route")) {
        return false;
    }
    if (!expect(!processor.configure_brit_viceroy(parameters),
                "reject parameter changes after audio startup")) {
        return false;
    }
    const std::size_t memory_before = processor.brit_viceroy_memory_bytes();
    if (!expect(memory_before > 0U,
                "prepared processor reports fixed Brit Viceroy state")) {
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
                      memory_before == processor.brit_viceroy_memory_bytes() &&
                      allocations_before == allocations_after &&
                      !processor.callback_failed(),
                  "guitar callback output stays finite and audible with fixed memory and no allocations");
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
    if (!test_cli_defaults_bounds_and_validation()) return 1;
    if (!test_processor_uses_local_guitar_di_without_callback_allocations()) {
        return 1;
    }
    std::puts("WASAPI_BRIT_VICEROY_TEST_PASS");
    return 0;
}
