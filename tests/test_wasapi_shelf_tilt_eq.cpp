#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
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
        std::fprintf(stderr, "WASAPI_SHELF_TILT_EQ_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_option_parser() {
    using tabletfx::ShelfTiltMode;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("shelf-tilt-eq", effect) &&
                    effect == WasapiLiveEffectId::shelf_tilt_eq &&
                    wasapi_live_effect_id(effect) == "shelf-tilt-eq",
                "recognize the stable Shelf/Tilt EQ Windows route")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> defaults{
        "--effect", "shelf-tilt-eq"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(defaults, options, error) &&
                    options.selected_effect == effect &&
                    options.shelf_tilt_eq.mode == ShelfTiltMode::ToneTilt &&
                    options.shelf_tilt_eq.frequency_hz == 1000.0F &&
                    options.shelf_tilt_eq.gain_db == 0.0F,
                "use neutral Tone Tilt defaults with the fixed 1 kHz pivot")) {
        return false;
    }

    constexpr std::array<std::string_view, 8U> tone_tilt_max{
        "--effect", "shelf-tilt-eq", "--shelf-tilt-mode", "tone-tilt",
        "--shelf-tilt-frequency-hz", "1000", "--shelf-tilt-gain-db", "6"};
    constexpr std::array<std::string_view, 8U> tone_tilt_min{
        "--effect", "shelf-tilt-eq", "--shelf-tilt-mode", "tone-tilt",
        "--shelf-tilt-frequency-hz", "1000", "--shelf-tilt-gain-db", "-6"};
    constexpr std::array<std::string_view, 8U> shelf_tilt{
        "--effect", "shelf-tilt-eq", "--shelf-tilt-mode", "tilt",
        "--shelf-tilt-frequency-hz", "350", "--shelf-tilt-gain-db", "12"};
    if (!expect(parse_wasapi_live_host_options(tone_tilt_max, options, error) &&
                    options.shelf_tilt_eq.mode == ShelfTiltMode::ToneTilt &&
                    options.shelf_tilt_eq.frequency_hz == 1000.0F &&
                    options.shelf_tilt_eq.gain_db == 6.0F &&
                    parse_wasapi_live_host_options(tone_tilt_min, options, error) &&
                    options.shelf_tilt_eq.gain_db == -6.0F &&
                    parse_wasapi_live_host_options(shelf_tilt, options, error) &&
                    options.shelf_tilt_eq.mode == ShelfTiltMode::Tilt &&
                    options.shelf_tilt_eq.frequency_hz == 350.0F &&
                    options.shelf_tilt_eq.gain_db == 12.0F,
                "parse Tone Tilt endpoints and existing Tilt controls")) {
        return false;
    }

    constexpr std::array<std::array<std::string_view, 8U>, 5U> invalid{
        {{"--effect", "shelf-tilt-eq", "--shelf-tilt-mode", "unknown",
          "--shelf-tilt-frequency-hz", "1000", "--shelf-tilt-gain-db", "0"},
         {"--effect", "shelf-tilt-eq", "--shelf-tilt-mode", "tone-tilt",
          "--shelf-tilt-frequency-hz", "1001", "--shelf-tilt-gain-db", "0"},
         {"--effect", "shelf-tilt-eq", "--shelf-tilt-mode", "tone-tilt",
          "--shelf-tilt-frequency-hz", "1000", "--shelf-tilt-gain-db", "6.1"},
         {"--effect", "shelf-tilt-eq", "--shelf-tilt-mode", "tilt",
          "--shelf-tilt-frequency-hz", "350", "--shelf-tilt-gain-db", "12.1"},
         {"--effect", "peak-limiter", "--shelf-tilt-mode", "tone-tilt",
          "--shelf-tilt-frequency-hz", "1000", "--shelf-tilt-gain-db", "0"}}};
    for (const auto& arguments : invalid) {
        if (parse_wasapi_live_host_options(arguments, options, error)) {
            return expect(false,
                          "reject invalid ranges, non-fixed pivot, unknown mode, or wrong effect");
        }
    }
    return true;
}

bool load_guitar_di(tabletfx::AudioBuffer& audio) {
    const auto path = std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    try {
        audio = tabletfx::read_wav(path);
    } catch (const std::exception&) {
        return false;
    }
    return audio.sample_rate == 48000U && audio.channels == 2U &&
           audio.frames() >= 128U;
}

bool test_portable_callback_route() {
    using tabletfx::ShelfTiltMode;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr std::array<std::string_view, 6U> arguments{
        "--effect", "shelf-tilt-eq", "--shelf-tilt-mode", "tone-tilt",
        "--shelf-tilt-gain-db", "6"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(arguments, options, error),
                "parse a configured Tone Tilt Windows route")) {
        return false;
    }

    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::shelf_tilt_eq);
    if (!expect(processor.supported() &&
                    !wrong_effect.configure_shelf_tilt_eq(options.shelf_tilt_eq) &&
                    processor.configure_shelf_tilt_eq(options.shelf_tilt_eq),
                "configure only the selected Shelf/Tilt EQ before startup")) {
        return false;
    }
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(processor.configure_runtime(runtime) && processor.ready() &&
                    processor.shelf_tilt_eq_memory_bytes() > 0U &&
                    !processor.configure_shelf_tilt_eq(options.shelf_tilt_eq),
                "prepare fixed-state Tone Tilt before callbacks and reject late configuration")) {
        return false;
    }

    tabletfx::AudioBuffer guitar;
    if (!expect(load_guitar_di(guitar),
                "load the local 48 kHz stereo Guitar-TECHS direct-input fixture")) {
        return false;
    }

    constexpr std::size_t kFrames = 128U;
    constexpr std::size_t kSamples = kFrames * 2U;
    std::array<float, kSamples> input{};
    std::array<float, kSamples> output{};
    double input_energy = 0.0;
    double output_energy = 0.0;
    double difference_energy = 0.0;
    double maximum_step = 0.0;
    std::array<float, 2U> previous_output{};
    std::array<bool, 2U> has_previous{};
    const std::size_t callbacks = std::min<std::size_t>(64U,
        guitar.frames() / kFrames);
    if (!expect(callbacks >= 8U,
                "local Guitar-TECHS fixture has enough frames for callback coverage")) {
        return false;
    }

    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < callbacks; ++callback) {
        const std::size_t start = callback * kFrames * 2U;
        std::copy_n(guitar.interleaved.begin() +
                        static_cast<std::ptrdiff_t>(start),
                    kSamples, input.begin());
        double block_input_energy = 0.0;
        double block_output_energy = 0.0;
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        for (std::size_t frame = 0U; frame < kFrames; ++frame) {
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                const std::size_t sample = frame * 2U + channel;
                if (!std::isfinite(output[sample])) {
                    return expect(false,
                                  "Tone Tilt callback output remains finite");
                }
                input_energy +=
                    static_cast<double>(input[sample]) * input[sample];
                output_energy +=
                    static_cast<double>(output[sample]) * output[sample];
                block_input_energy +=
                    static_cast<double>(input[sample]) * input[sample];
                block_output_energy +=
                    static_cast<double>(output[sample]) * output[sample];
                const double difference = output[sample] - input[sample];
                difference_energy += difference * difference;
                if (has_previous[channel]) {
                    maximum_step = std::max(maximum_step,
                        std::abs(static_cast<double>(output[sample]) -
                                 previous_output[channel]));
                }
                previous_output[channel] = output[sample];
                has_previous[channel] = true;
            }
        }
        if (block_input_energy > 1.0e-10 &&
            block_output_energy <= 1.0e-12) {
            return expect(false,
                          "active WASAPI Tone Tilt does not insert a silent callback block");
        }
    }
    const auto allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(input_energy > 0.0 && output_energy > 0.0 &&
                      difference_energy > 1.0e-7 && maximum_step < 1.0 &&
                      allocations_before == allocations_after &&
                      !processor.callback_failed(),
                  "prerecorded DI Tone Tilt stays continuous, changes audio, and allocates nothing in callbacks");
}

} // namespace

void* operator new(const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size); memory != nullptr) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size == 0U ? 1U : size); memory != nullptr) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    return test_option_parser() && test_portable_callback_route() ? 0 : 1;
}
