#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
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
        std::fprintf(stderr, "WASAPI_ADT_SPREAD_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_option_parser() {
    using tabletfx::audio::WasapiADTSpreadConfig;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("adt-spread", effect) &&
                    effect == WasapiLiveEffectId::adt_spread &&
                    wasapi_live_effect_id(effect) == "adt-spread",
                "recognize the distinct ADT Spread route")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> defaults{
        "--effect", "adt-spread"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(defaults, options, error) &&
                    options.selected_effect == effect &&
                    options.adt_spread.offset_ms == 15.0F &&
                    options.adt_spread.wobble_percent == 25.0F &&
                    options.adt_spread.crossover_hz == 130.0F &&
                    options.adt_spread.mix == 1.0F &&
                    options.adt_spread.wobble_enabled &&
                    options.adt_spread.crossover_enabled &&
                    options.adt_spread.diffuse_enabled,
                "use the core ADT Spread defaults at full wet mix")) {
        return false;
    }

    constexpr std::array<std::string_view, 16U> bounded{
        "--effect", "adt-spread", "--adt-spread-offset-ms", "-24",
        "--adt-spread-wobble-percent", "100",
        "--adt-spread-crossover-hz", "520",
        "--adt-spread-mix-percent", "65", "--adt-spread-wobble", "off",
        "--adt-spread-crossover", "off", "--adt-spread-diffuse", "off"};
    if (!expect(parse_wasapi_live_host_options(bounded, options, error) &&
                    options.adt_spread.offset_ms == -24.0F &&
                    options.adt_spread.wobble_percent == 100.0F &&
                    options.adt_spread.crossover_hz == 520.0F &&
                    options.adt_spread.mix == 0.65F &&
                    !options.adt_spread.wobble_enabled &&
                    !options.adt_spread.crossover_enabled &&
                    !options.adt_spread.diffuse_enabled,
                "parse documented control bounds and bypass flags")) {
        return false;
    }

    constexpr std::array<std::array<std::string_view, 4U>, 5U> invalid{{
        {"--effect", "adt-spread", "--adt-spread-offset-ms", "24.1"},
        {"--effect", "adt-spread", "--adt-spread-wobble-percent", "100.1"},
        {"--effect", "adt-spread", "--adt-spread-crossover-hz", "32"},
        {"--effect", "adt-spread", "--adt-spread-mix-percent", "101"},
        {"--effect", "peak-limiter", "--adt-spread-diffuse", "on"}}};
    for (const auto& arguments : invalid) {
        if (parse_wasapi_live_host_options(arguments, options, error)) {
            return expect(false,
                          "reject out-of-range controls and options on other effects");
        }
    }
    constexpr std::array<std::string_view, 4U> invalid_boolean{
        "--effect", "adt-spread", "--adt-spread-wobble", "sometimes"};
    return expect(!parse_wasapi_live_host_options(
                      invalid_boolean, options, error),
                  "reject an invalid ADT Spread switch value") &&
           expect(WasapiADTSpreadConfig::kMinimumOffsetMs == -24.0F &&
                      WasapiADTSpreadConfig::kMaximumOffsetMs == 24.0F,
                  "keep parser bounds aligned with the core ADT mode");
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
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr std::array<std::string_view, 2U> arguments{
        "--effect", "adt-spread"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(arguments, options, error),
                "parse the ADT Spread Windows route")) {
        return false;
    }

    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor mono_output(WasapiLiveEffectId::adt_spread);
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::adt_spread);
    if (!expect(processor.supported() &&
                    !wrong_effect.configure_adt_spread(options.adt_spread) &&
                    mono_output.configure_adt_spread(options.adt_spread) &&
                    processor.configure_adt_spread(options.adt_spread),
                "configure only ADT Spread, before runtime startup")) {
        return false;
    }
    constexpr WasapiRuntimeInfo mono_output_runtime{48000U, 128U, 2U, 1U};
    if (!expect(!mono_output.configure_runtime(mono_output_runtime),
                "reject mono output instead of silently losing stereo spread")) {
        return false;
    }

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(processor.configure_runtime(runtime) && processor.ready() &&
                    processor.adt_spread_memory_bytes() > sizeof(tabletfx::Enhancer) &&
                    !processor.configure_adt_spread(options.adt_spread),
                "allocate ADT delay state before callbacks and reject late configuration")) {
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
                "local Guitar-TECHS fixture has enough callback frames")) {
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
                                  "ADT Spread callback output remains finite");
                }
                const double input_sample = input[sample];
                const double output_sample = output[sample];
                input_energy += input_sample * input_sample;
                output_energy += output_sample * output_sample;
                block_input_energy += input_sample * input_sample;
                block_output_energy += output_sample * output_sample;
                const double difference = output_sample - input_sample;
                difference_energy += difference * difference;
                if (has_previous[channel]) {
                    maximum_step = std::max(
                        maximum_step,
                        std::abs(output_sample - previous_output[channel]));
                }
                previous_output[channel] = output[sample];
                has_previous[channel] = true;
            }
        }
        if (block_input_energy > 1.0e-10 &&
            block_output_energy <= 1.0e-12) {
            return expect(false,
                          "active ADT Spread does not insert a silent callback block");
        }
    }
    const auto allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(input_energy > 0.0 && output_energy > 0.0 &&
                      difference_energy > 1.0e-7 && maximum_step < 1.0 &&
                      allocations_before == allocations_after &&
                      !processor.callback_failed(),
                  "prerecorded DI ADT output stays continuous and allocates nothing in callbacks");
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
