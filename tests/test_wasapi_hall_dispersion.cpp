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
    if (!condition) std::fprintf(stderr, "WASAPI_HALL_DISPERSION_TEST_FAIL %s\n", label);
    return condition;
}

tabletfx::audio::WasapiLiveEffectProcessor make_hall_processor(
    const tabletfx::HallReverbParameters& hall_parameters) {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    return WasapiLiveEffectProcessor(
        WasapiLiveEffectId::hall_reverb,
        {}, // Mono guitar synth
        {}, // Guitar graphic EQ
        {}, // Greer Lightspeed
        {}, // Gate expander
        {}, // Adaptive noise reducer
        {}, // Fractal chromatic pitch
        {}, // Five-band EQ
        {}, // Manual TZF flanger
        {}, // Drum machine
        {}, // Plate reverb
        {}, // Four-band resonator
        {}, // Multi-delay
        {}, // Room reverb
        {}, // Plex delay
        true,
        {}, // Rhythm tap delay
        {}, // Chorus
        {}, // Standard delay
        hall_parameters);
}

bool test_dispersion_cli_options() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr std::array<std::string_view, 2U> defaults{
        "--effect", "hall-reverb"};
    constexpr std::array<std::string_view, 4U> enabled{
        "--effect", "hall-reverb", "--hall-reverb-dispersion", "on"};
    constexpr std::array<std::string_view, 4U> disabled{
        "--effect", "hall-reverb", "--hall-reverb-dispersion", "off"};
    constexpr std::array<std::string_view, 4U> invalid_value{
        "--effect", "hall-reverb", "--hall-reverb-dispersion", "enabled"};
    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--hall-reverb-dispersion", "on"};
    constexpr std::array<std::string_view, 3U> missing_value{
        "--effect", "hall-reverb", "--hall-reverb-dispersion"};

    WasapiLiveHostOptions parsed;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(defaults, parsed, error) &&
                    parsed.selected_effect == WasapiLiveEffectId::hall_reverb &&
                    !parsed.hall_reverb.dispersion_enabled,
                "the live-host switch defaults Off")) return false;
    if (!expect(parse_wasapi_live_host_options(enabled, parsed, error) &&
                    parsed.hall_reverb.dispersion_enabled,
                "the live host accepts explicit dispersion On")) return false;
    if (!expect(parse_wasapi_live_host_options(disabled, parsed, error) &&
                    !parsed.hall_reverb.dispersion_enabled,
                "the live host accepts explicit dispersion Off")) return false;
    if (!expect(!parse_wasapi_live_host_options(invalid_value, parsed, error) &&
                    !parse_wasapi_live_host_options(wrong_effect, parsed, error) &&
                    !parse_wasapi_live_host_options(missing_value, parsed, error),
                "the live host rejects invalid, mismatched, and missing values")) return false;
    return true;
}

bool test_modulation_depth_cli_options() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr std::array<std::string_view, 2U> defaults{
        "--effect", "hall-reverb"};
    constexpr std::array<std::string_view, 4U> minimum{
        "--effect", "hall-reverb", "--hall-reverb-mod-depth-percent", "0"};
    constexpr std::array<std::string_view, 4U> maximum{
        "--effect", "hall-reverb", "--hall-reverb-mod-depth-percent", "100"};
    constexpr std::array<std::string_view, 4U> invalid_range{
        "--effect", "hall-reverb", "--hall-reverb-mod-depth-percent", "100.1"};
    constexpr std::array<std::string_view, 4U> invalid_number{
        "--effect", "hall-reverb", "--hall-reverb-mod-depth-percent", "nan"};
    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--hall-reverb-mod-depth-percent", "50"};
    constexpr std::array<std::string_view, 3U> missing_value{
        "--effect", "hall-reverb", "--hall-reverb-mod-depth-percent"};

    WasapiLiveHostOptions parsed;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(defaults, parsed, error) &&
                    parsed.selected_effect == WasapiLiveEffectId::hall_reverb &&
                    parsed.hall_reverb.modulation_depth_percent == 0.0F,
                "Hall Mod Depth defaults Off in the live host")) return false;
    if (!expect(parse_wasapi_live_host_options(minimum, parsed, error) &&
                    parsed.hall_reverb.modulation_depth_percent == 0.0F,
                "the live host accepts the 0 percent Hall Mod Depth minimum")) return false;
    if (!expect(parse_wasapi_live_host_options(maximum, parsed, error) &&
                    parsed.hall_reverb.modulation_depth_percent == 100.0F,
                "the live host accepts the 100 percent Hall Mod Depth maximum")) return false;
    if (!expect(!parse_wasapi_live_host_options(invalid_range, parsed, error) &&
                    !parse_wasapi_live_host_options(invalid_number, parsed, error) &&
                    !parse_wasapi_live_host_options(wrong_effect, parsed, error) &&
                    !parse_wasapi_live_host_options(missing_value, parsed, error),
                "the live host rejects out-of-range, non-finite, mismatched, and missing Mod Depth values")) return false;
    return true;
}

bool test_local_guitar_di_route_and_fixed_state() {
    using tabletfx::HallReverbParameters;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    const auto fixture = std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    tabletfx::AudioBuffer guitar_di;
    try {
        guitar_di = tabletfx::read_wav(fixture);
    } catch (const std::exception&) {
        return expect(false, "the existing local Guitar-TECHS DI fixture loads");
    }
    if (!expect(guitar_di.sample_rate == 48000U && guitar_di.channels == 2U &&
                    guitar_di.frames() >= 4096U + 128U * 64U,
                "the fixture provides a 48 kHz stereo callback window")) return false;

    HallReverbParameters off_parameters;
    off_parameters.mix = 0.75F;
    HallReverbParameters on_parameters = off_parameters;
    on_parameters.dispersion_enabled = true;
    auto off = make_hall_processor(off_parameters);
    auto on = make_hall_processor(on_parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(off.supported() && on.supported() &&
                    off.configure_runtime(runtime) && on.configure_runtime(runtime) &&
                    off.ready() && on.ready(),
                "the portable WASAPI Hall route prepares at 48 kHz stereo")) return false;

    const std::size_t off_memory_before = off.hall_reverb_memory_bytes();
    const std::size_t on_memory_before = on.hall_reverb_memory_bytes();
    if (!expect(off_memory_before > 0U && off_memory_before == on_memory_before,
                "the Off and On settings use the same preallocated Hall state")) return false;

    constexpr std::size_t kFrames = 128U;
    constexpr std::size_t kSamples = kFrames * 2U;
    constexpr std::size_t kCallbacks = 64U;
    std::array<float, kSamples> off_input{};
    std::array<float, kSamples> on_input{};
    std::array<float, kSamples> off_output{};
    std::array<float, kSamples> on_output{};
    double difference_energy = 0.0;
    bool finite_output = true;
    const std::size_t start_frame = 4096U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        const std::size_t source_offset =
            (start_frame + callback * kFrames) * 2U;
        std::copy_n(guitar_di.interleaved.data() + source_offset, kSamples,
                    off_input.data());
        on_input = off_input;
        WasapiLiveEffectProcessor::process_callback(
            &off, off_input.data(), 2U, off_output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        WasapiLiveEffectProcessor::process_callback(
            &on, on_input.data(), 2U, on_output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        for (std::size_t sample = 0U; sample < kSamples; ++sample) {
            finite_output = finite_output && std::isfinite(off_output[sample]) &&
                            std::isfinite(on_output[sample]);
            const double difference =
                static_cast<double>(on_output[sample]) - off_output[sample];
            difference_energy += difference * difference;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(finite_output && difference_energy > 1.0e-8 &&
                      off.hall_reverb_memory_bytes() == off_memory_before &&
                      on.hall_reverb_memory_bytes() == on_memory_before &&
                      allocations_before == allocations_after &&
                      !off.callback_failed() && !on.callback_failed(),
                  "local Guitar-TECHS DI changes with dispersion while state stays fixed and callbacks allocate nothing");
}

bool test_dispersion_keeps_dry_path_immediate() {
    using tabletfx::HallReverbParameters;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    HallReverbParameters parameters;
    parameters.mix = 0.0F;
    parameters.dispersion_enabled = true;
    auto processor = make_hall_processor(parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(processor.configure_runtime(runtime),
                "prepare the wet-mix-zero WASAPI route")) return false;

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    for (std::size_t sample = 0U; sample < input.size(); ++sample) {
        input[sample] = 0.3F * std::sin(0.031F * static_cast<float>(sample));
    }
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, 128U);
    return expect(output == input && !processor.callback_failed(),
                  "wet low-band dispersion leaves the zero-latency dry path unchanged");
}

bool test_modulation_depth_uses_local_guitar_di_without_extra_state_or_allocations() {
    using tabletfx::HallReverbParameters;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    const auto fixture = std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    tabletfx::AudioBuffer guitar_di;
    try {
        guitar_di = tabletfx::read_wav(fixture);
    } catch (const std::exception&) {
        return expect(false, "the local Guitar-TECHS DI fixture loads for Mod Depth");
    }
    if (!expect(guitar_di.sample_rate == 48000U && guitar_di.channels == 2U &&
                    guitar_di.frames() >= 4096U + 128U * 64U,
                "the guitar DI fixture provides stereo callback frames")) return false;

    HallReverbParameters off_parameters;
    off_parameters.mix = 0.75F;
    HallReverbParameters on_parameters = off_parameters;
    on_parameters.modulation_depth_percent = 100.0F;
    auto off = make_hall_processor(off_parameters);
    auto on = make_hall_processor(on_parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(off.configure_runtime(runtime) && on.configure_runtime(runtime) &&
                    off.ready() && on.ready(),
                "the Windows Hall route prepares at 48 kHz stereo")) return false;
    const std::size_t off_memory = off.hall_reverb_memory_bytes();
    const std::size_t on_memory = on.hall_reverb_memory_bytes();
    if (!expect(off_memory > 0U && off_memory == on_memory,
                "Mod Depth uses the existing fixed Hall state at every value")) return false;

    constexpr std::size_t kFrames = 128U;
    constexpr std::size_t kSamples = kFrames * 2U;
    constexpr std::size_t kCallbacks = 64U;
    std::array<float, kSamples> off_input{};
    std::array<float, kSamples> on_input{};
    std::array<float, kSamples> off_output{};
    std::array<float, kSamples> on_output{};
    double difference_energy = 0.0;
    bool finite_output = true;
    const std::size_t start_frame = 4096U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        const std::size_t source_offset =
            (start_frame + callback * kFrames) * 2U;
        std::copy_n(guitar_di.interleaved.data() + source_offset, kSamples,
                    off_input.data());
        on_input = off_input;
        WasapiLiveEffectProcessor::process_callback(
            &off, off_input.data(), 2U, off_output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        WasapiLiveEffectProcessor::process_callback(
            &on, on_input.data(), 2U, on_output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        for (std::size_t sample = 0U; sample < kSamples; ++sample) {
            finite_output = finite_output && std::isfinite(off_output[sample]) &&
                            std::isfinite(on_output[sample]);
            const double difference =
                static_cast<double>(on_output[sample]) - off_output[sample];
            difference_energy += difference * difference;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(finite_output && difference_energy > 1.0e-8 &&
                      off.hall_reverb_memory_bytes() == off_memory &&
                      on.hall_reverb_memory_bytes() == on_memory &&
                      allocations_before == allocations_after &&
                      !off.callback_failed() && !on.callback_failed(),
                  "local Guitar-TECHS DI changes with Mod Depth while state stays fixed and callbacks allocate nothing");
}

bool test_modulation_depth_keeps_dry_path_immediate() {
    using tabletfx::HallReverbParameters;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    HallReverbParameters parameters;
    parameters.mix = 0.0F;
    parameters.modulation_depth_percent = 100.0F;
    auto processor = make_hall_processor(parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(processor.configure_runtime(runtime),
                "prepare the wet-mix-zero Windows Hall route")) return false;
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    for (std::size_t sample = 0U; sample < input.size(); ++sample) {
        input[sample] = 0.3F * std::sin(0.031F * static_cast<float>(sample));
    }
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, 128U);
    return expect(output == input && !processor.callback_failed(),
                  "Hall Mod Depth leaves the Windows zero-latency dry path unchanged");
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
    if (!test_dispersion_cli_options()) return 1;
    if (!test_modulation_depth_cli_options()) return 1;
    if (!test_local_guitar_di_route_and_fixed_state()) return 1;
    if (!test_dispersion_keeps_dry_path_immediate()) return 1;
    if (!test_modulation_depth_uses_local_guitar_di_without_extra_state_or_allocations()) return 1;
    if (!test_modulation_depth_keeps_dry_path_immediate()) return 1;
    std::puts("WASAPI_HALL_DISPERSION_TEST_PASS");
    return 0;
}
