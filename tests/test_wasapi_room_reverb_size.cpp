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
    if (!condition) std::fprintf(stderr, "WASAPI_ROOM_REVERB_SIZE_FAIL %s\n", label);
    return condition;
}

tabletfx::audio::WasapiLiveEffectProcessor make_room_processor(
    const tabletfx::RoomReverbParameters& room_parameters) {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    return WasapiLiveEffectProcessor(
        WasapiLiveEffectId::room_reverb,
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
        room_parameters,
        {}, // Plex delay
        true,
        {}, // Rhythm tap delay
        {}, // Chorus
        {}, // Standard delay
        {}, // Hall reverb
        {}, // Prime BBD delay
        {}  // Spring reverb
    );
}

bool test_room_size_cli_options() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr std::array<std::string_view, 2U> defaults{
        "--effect", "room-reverb"};
    constexpr std::array<std::string_view, 4U> minimum{
        "--effect", "room-reverb", "--room-reverb-size-percent", "50"};
    constexpr std::array<std::string_view, 4U> middle{
        "--effect", "room-reverb", "--room-reverb-size-percent", "75"};
    constexpr std::array<std::string_view, 4U> maximum{
        "--effect", "room-reverb", "--room-reverb-size-percent", "100"};
    constexpr std::array<std::string_view, 4U> too_small{
        "--effect", "room-reverb", "--room-reverb-size-percent", "49.9"};
    constexpr std::array<std::string_view, 4U> too_large{
        "--effect", "room-reverb", "--room-reverb-size-percent", "100.1"};
    constexpr std::array<std::string_view, 4U> non_finite{
        "--effect", "room-reverb", "--room-reverb-size-percent", "nan"};
    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--room-reverb-size-percent", "75"};
    constexpr std::array<std::string_view, 3U> missing_value{
        "--effect", "room-reverb", "--room-reverb-size-percent"};

    WasapiLiveHostOptions parsed;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(defaults, parsed, error) &&
                    parsed.selected_effect == WasapiLiveEffectId::room_reverb &&
                    parsed.room_reverb.room_size_percent == 100.0F,
                "Room Size scale defaults to 100 percent")) return false;
    if (!expect(parse_wasapi_live_host_options(minimum, parsed, error) &&
                    parsed.room_reverb.room_size_percent == 50.0F &&
                    parse_wasapi_live_host_options(middle, parsed, error) &&
                    parsed.room_reverb.room_size_percent == 75.0F &&
                    parse_wasapi_live_host_options(maximum, parsed, error) &&
                    parsed.room_reverb.room_size_percent == 100.0F,
                "the live host accepts 50, 75, and 100 percent")) return false;
    return expect(!parse_wasapi_live_host_options(too_small, parsed, error) &&
                      !parse_wasapi_live_host_options(too_large, parsed, error) &&
                      !parse_wasapi_live_host_options(non_finite, parsed, error) &&
                      !parse_wasapi_live_host_options(wrong_effect, parsed, error) &&
                      !parse_wasapi_live_host_options(missing_value, parsed, error),
                  "the live host rejects invalid range, non-finite, wrong-effect, and missing values");
}

bool test_guitar_di_callbacks_cover_room_size_without_allocations() {
    using tabletfx::RoomReverbParameters;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    const auto fixture = std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    tabletfx::AudioBuffer guitar_di;
    try {
        guitar_di = tabletfx::read_wav(fixture);
    } catch (const std::exception&) {
        return expect(false, "the local Guitar-TECHS DI fixture loads");
    }
    if (!expect(guitar_di.sample_rate == 48000U && guitar_di.channels == 2U &&
                    guitar_di.frames() >= 4096U + 128U * 64U,
                "the DI fixture provides a stereo callback window")) return false;

    RoomReverbParameters half_parameters;
    half_parameters.room_size_percent = 50.0F;
    half_parameters.pre_delay_ms = 0.0F;
    half_parameters.diffuse_percent = 0.0F;
    half_parameters.mix = 1.0F;
    RoomReverbParameters middle_parameters = half_parameters;
    middle_parameters.room_size_percent = 75.0F;
    RoomReverbParameters full_parameters = half_parameters;
    full_parameters.room_size_percent = 100.0F;
    auto half = make_room_processor(half_parameters);
    auto middle = make_room_processor(middle_parameters);
    auto full = make_room_processor(full_parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(half.supported() && middle.supported() && full.supported() &&
                    half.configure_runtime(runtime) &&
                    middle.configure_runtime(runtime) &&
                    full.configure_runtime(runtime) && half.ready() &&
                    middle.ready() && full.ready(),
                "the Room Reverb live route prepares at 48 kHz stereo")) return false;

    constexpr std::size_t kFrames = 128U;
    constexpr std::size_t kSamples = kFrames * 2U;
    constexpr std::size_t kCallbacks = 64U;
    std::array<float, kSamples> half_input{};
    std::array<float, kSamples> middle_input{};
    std::array<float, kSamples> full_input{};
    std::array<float, kSamples> half_output{};
    std::array<float, kSamples> middle_output{};
    std::array<float, kSamples> full_output{};
    double half_vs_full_squares = 0.0;
    double middle_vs_full_squares = 0.0;
    bool finite_output = true;
    const std::size_t start_frame = 4096U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        const std::size_t source_offset =
            (start_frame + callback * kFrames) * 2U;
        std::copy_n(guitar_di.interleaved.data() + source_offset, kSamples,
                    half_input.data());
        middle_input = half_input;
        full_input = half_input;
        WasapiLiveEffectProcessor::process_callback(
            &half, half_input.data(), 2U, half_output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        WasapiLiveEffectProcessor::process_callback(
            &middle, middle_input.data(), 2U, middle_output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        WasapiLiveEffectProcessor::process_callback(
            &full, full_input.data(), 2U, full_output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        for (std::size_t sample = 0U; sample < kSamples; ++sample) {
            finite_output = finite_output && std::isfinite(half_output[sample]) &&
                            std::isfinite(middle_output[sample]) &&
                            std::isfinite(full_output[sample]);
            const double half_difference =
                static_cast<double>(half_output[sample]) - full_output[sample];
            const double middle_difference =
                static_cast<double>(middle_output[sample]) - full_output[sample];
            half_vs_full_squares += half_difference * half_difference;
            middle_vs_full_squares += middle_difference * middle_difference;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double half_vs_full_rms = std::sqrt(
        half_vs_full_squares / static_cast<double>(kCallbacks * kSamples));
    const double middle_vs_full_rms = std::sqrt(
        middle_vs_full_squares / static_cast<double>(kCallbacks * kSamples));
    std::printf("WASAPI_ROOM_REVERB_SIZE size=50/75/100 rms_vs_full=%.9f/%.9f callback_allocations=%zu finite=%s\n",
                half_vs_full_rms, middle_vs_full_rms,
                allocations_after - allocations_before,
                finite_output ? "true" : "false");
    return expect(finite_output && allocations_before == allocations_after &&
                      half_vs_full_rms > 1.0e-5 &&
                      middle_vs_full_rms > 1.0e-5,
                  "prerecorded guitar callbacks respond to Room Size without allocations");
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
    if (!test_room_size_cli_options()) return 1;
    if (!test_guitar_di_callbacks_cover_room_size_without_allocations()) return 1;
    std::puts("WASAPI_ROOM_REVERB_SIZE_PASS");
    return 0;
}
