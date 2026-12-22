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
        std::fprintf(stderr, "WASAPI_ROTARY_SPEAKER_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("rotary-speaker", effect) &&
                    effect == WasapiLiveEffectId::rotary_speaker &&
                    wasapi_live_effect_id(effect) == "rotary-speaker",
                "recognize the stable Rotary Speaker Windows route")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> defaults{
        "--effect", "rotary-speaker"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(defaults, options, error) &&
                    options.selected_effect == effect &&
                    options.rotary_speaker.tone_db == 0.0F,
                "use neutral project Tone by default")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> bright{
        "--effect", "rotary-speaker", "--rotary-tone-db", "12"};
    constexpr std::array<std::string_view, 4U> dark{
        "--effect", "rotary-speaker", "--rotary-tone-db", "-12"};
    if (!expect(parse_wasapi_live_host_options(bright, options, error) &&
                    options.rotary_speaker.tone_db == 12.0F &&
                    parse_wasapi_live_host_options(dark, options, error) &&
                    options.rotary_speaker.tone_db == -12.0F,
                "parse both project Tone endpoints")) {
        return false;
    }

    constexpr std::array<std::array<std::string_view, 4U>, 5U> invalid{{
        {{"--effect", "rotary-speaker", "--rotary-tone-db", "12.1"}},
        {{"--effect", "rotary-speaker", "--rotary-tone-db", "-12.1"}},
        {{"--effect", "rotary-speaker", "--rotary-tone-db", "nan"}},
        {{"--effect", "peak-limiter", "--rotary-tone-db", "6"}},
        {{"--effect", "rotary-speaker", "--rotary-tone-db", ""}},
    }};
    for (std::size_t index = 0U; index < invalid.size(); ++index) {
        const auto& arguments = invalid[index];
        const bool accepted = index == invalid.size() - 1U
            ? parse_wasapi_live_host_options(
                  std::span<const std::string_view>(arguments.data(), 3U),
                  options, error)
            : parse_wasapi_live_host_options(arguments, options, error);
        if (accepted) {
            return expect(false,
                          "reject out-of-range, non-finite, wrong-effect, or missing Tone values");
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
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    tabletfx::RotarySpeakerParameters neutral_parameters;
    neutral_parameters.low_depth = 0.0F;
    neutral_parameters.hi_depth = 0.0F;
    neutral_parameters.rotor_length = 0.0F;
    neutral_parameters.stereo_spread = 0.0F;
    tabletfx::RotarySpeakerParameters bright_parameters = neutral_parameters;
    bright_parameters.tone_db = 12.0F;

    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor neutral(WasapiLiveEffectId::rotary_speaker);
    WasapiLiveEffectProcessor bright(WasapiLiveEffectId::rotary_speaker);
    if (!expect(neutral.supported() && bright.supported() &&
                    !wrong_effect.configure_rotary_speaker(bright_parameters) &&
                    neutral.configure_rotary_speaker(neutral_parameters) &&
                    bright.configure_rotary_speaker(bright_parameters),
                "configure only the selected Rotary Speaker before startup")) {
        return false;
    }

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(neutral.configure_runtime(runtime) &&
                    bright.configure_runtime(runtime) &&
                    neutral.rotary_speaker_memory_bytes() > 0U &&
                    bright.rotary_speaker_memory_bytes() ==
                        neutral.rotary_speaker_memory_bytes() &&
                    !bright.configure_rotary_speaker(bright_parameters),
                "prepare fixed Rotary state before callbacks and reject late configuration")) {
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
    std::array<float, kSamples> neutral_output{};
    std::array<float, kSamples> bright_output{};
    double difference_energy = 0.0;
    double output_energy = 0.0;
    const std::size_t callbacks = std::min<std::size_t>(64U,
        guitar.frames() / kFrames);
    if (!expect(callbacks >= 8U,
                "local Guitar-TECHS fixture has enough frames for callback coverage")) {
        return false;
    }

    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < callbacks; ++callback) {
        const std::size_t start = callback * kSamples;
        std::copy_n(guitar.interleaved.begin() +
                        static_cast<std::ptrdiff_t>(start),
                    kSamples, input.begin());
        WasapiLiveEffectProcessor::process_callback(
            &neutral, input.data(), 2U, neutral_output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        WasapiLiveEffectProcessor::process_callback(
            &bright, input.data(), 2U, bright_output.data(), 2U,
            static_cast<std::uint32_t>(kFrames));
        for (std::size_t sample = 0U; sample < kSamples; ++sample) {
            if (!std::isfinite(neutral_output[sample]) ||
                !std::isfinite(bright_output[sample])) {
                return expect(false,
                              "Rotary Speaker tone callback output remains finite");
            }
            const double difference = bright_output[sample] - neutral_output[sample];
            difference_energy += difference * difference;
            output_energy += static_cast<double>(bright_output[sample]) *
                             bright_output[sample];
        }
    }
    const auto allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(output_energy > 1.0e-8 && difference_energy > 1.0e-5 &&
                      allocations_before == allocations_after &&
                      !neutral.callback_failed() && !bright.callback_failed(),
                  "Windows Rotary Tone changes prerecorded guitar with zero callback allocations");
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
