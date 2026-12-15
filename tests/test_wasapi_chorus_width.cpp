#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"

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

bool expect(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_CHORUS_WIDTH_FAIL %s\n", message);
        return false;
    }
    return true;
}

tabletfx::audio::WasapiLiveEffectProcessor make_processor(
    const tabletfx::ChorusParameters& chorus) {
    using tabletfx::audio::WasapiLiveEffectId;
    return tabletfx::audio::WasapiLiveEffectProcessor(
        WasapiLiveEffectId::chorus, {}, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, {}, {}, true, {}, chorus);
}

bool parse_width_option(float width, float& result) {
    using namespace tabletfx::audio;
    const std::string width_text = std::to_string(width);
    const std::array<std::string_view, 4U> arguments{
        "--effect", "chorus", "--chorus-right-delay-width-percent", width_text};
    WasapiLiveHostOptions options;
    std::string error;
    if (!parse_wasapi_live_host_options(arguments, options, error)) return false;
    result = options.chorus.right_delay_width_percent;
    return options.selected_effect == WasapiLiveEffectId::chorus;
}

bool test_parser_bounds() {
    using namespace tabletfx::audio;
    WasapiLiveHostOptions defaults;
    std::string error;
    if (!expect(defaults.chorus.right_delay_width_percent == 0.0F,
                "Windows Chorus Width defaults to legacy-neutral 0%")) return false;

    float parsed = -1.0F;
    if (!expect(parse_width_option(0.0F, parsed) && parsed == 0.0F &&
                    parse_width_option(50.0F, parsed) && parsed == 50.0F &&
                    parse_width_option(100.0F, parsed) && parsed == 100.0F,
                "Windows CLI parses Chorus Width at 0, 50 and 100%")) return false;

    const std::array<std::string_view, 4U> too_large{
        "--effect", "chorus", "--chorus-right-delay-width-percent", "100.1"};
    const std::array<std::string_view, 4U> below_zero{
        "--effect", "chorus", "--chorus-right-delay-width-percent", "-0.1"};
    const std::array<std::string_view, 4U> non_finite{
        "--effect", "chorus", "--chorus-right-delay-width-percent", "nan"};
    const std::array<std::string_view, 3U> missing{
        "--effect", "chorus", "--chorus-right-delay-width-percent"};
    const std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--chorus-right-delay-width-percent", "50"};
    WasapiLiveHostOptions options;
    return expect(!parse_wasapi_live_host_options(too_large, options, error) &&
                      !parse_wasapi_live_host_options(below_zero, options, error) &&
                      !parse_wasapi_live_host_options(non_finite, options, error) &&
                      !parse_wasapi_live_host_options(missing, options, error) &&
                      !parse_wasapi_live_host_options(wrong_effect, options, error),
                  "Windows CLI rejects invalid Width ranges and non-Chorus routes");
}

bool test_width_audio_and_callback_continuity() {
    using namespace tabletfx::audio;
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    std::array<float, 3U> widths{0.0F, 50.0F, 100.0F};
    std::array<WasapiLiveEffectProcessor, 3U> processors{
        make_processor([&] {
            tabletfx::ChorusParameters parameters;
            parameters.mix = 1.0F;
            parameters.lfo_phase_degrees = 0.0F;
            parameters.right_delay_width_percent = widths[0];
            return parameters;
        }()),
        make_processor([&] {
            tabletfx::ChorusParameters parameters;
            parameters.mix = 1.0F;
            parameters.lfo_phase_degrees = 0.0F;
            parameters.right_delay_width_percent = widths[1];
            return parameters;
        }()),
        make_processor([&] {
            tabletfx::ChorusParameters parameters;
            parameters.mix = 1.0F;
            parameters.lfo_phase_degrees = 0.0F;
            parameters.right_delay_width_percent = widths[2];
            return parameters;
        }()),
    };
    for (auto& processor : processors) {
        if (!expect(processor.supported() && processor.configure_runtime(runtime),
                    "prepare Windows Chorus Width callback route")) return false;
    }

    std::array<std::array<float, 256U>, 3U> outputs{};
    std::array<float, 256U> input{};
    std::array<double, 3U> window_energy{};
    std::array<double, 2U> right_difference_energy{};
    std::array<float, 3U> maximum_adjacent_step{};
    float previous_right_0 = 0.0F;
    float previous_right_50 = 0.0F;
    float previous_right_100 = 0.0F;
    constexpr std::size_t callbacks = 1200U;
    constexpr double pi = 3.14159265358979323846;
    allocation_count.store(0U, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < callbacks; ++callback) {
        for (std::size_t frame = 0U; frame < runtime.max_block_frames; ++frame) {
            const double absolute_frame = static_cast<double>(
                callback * runtime.max_block_frames + frame);
            const float sample = static_cast<float>(0.32 * std::sin(
                2.0 * pi * 223.0 * absolute_frame / runtime.sample_rate_hz));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        for (std::size_t profile = 0U; profile < processors.size(); ++profile) {
            WasapiLiveEffectProcessor::process_callback(
                &processors[profile], input.data(), 2U, outputs[profile].data(),
                2U, runtime.max_block_frames);
            for (std::size_t frame = 0U; frame < runtime.max_block_frames; ++frame) {
                const float left = outputs[profile][frame * 2U];
                const float right = outputs[profile][frame * 2U + 1U];
                if (!std::isfinite(left) || !std::isfinite(right)) {
                    return expect(false, "Windows Chorus Width output remains finite");
                }
                window_energy[profile] += static_cast<double>(right) * right;
                float* previous = profile == 0U ? &previous_right_0
                    : profile == 1U ? &previous_right_50 : &previous_right_100;
                if (callback != 0U || frame != 0U) {
                    maximum_adjacent_step[profile] = std::max(
                        maximum_adjacent_step[profile], std::abs(right - *previous));
                }
                *previous = right;
            }
        }
        if (callback >= 100U) {
            for (std::size_t frame = 0U; frame < runtime.max_block_frames; ++frame) {
                for (std::size_t profile = 1U; profile < processors.size(); ++profile) {
                    const double difference =
                        static_cast<double>(outputs[profile][frame * 2U + 1U]) -
                        outputs[0U][frame * 2U + 1U];
                    right_difference_energy[profile - 1U] += difference * difference;
                }
            }
        }
    }
    const std::size_t allocations = allocation_count.load(std::memory_order_relaxed);
    const double compared_samples = static_cast<double>(
        (callbacks - 100U) * runtime.max_block_frames);
    return expect(allocations == 0U,
                  "Windows Chorus Width processing performs no allocations") &&
        expect(right_difference_energy[0] / compared_samples > 1.0e-7 &&
                   right_difference_energy[1] / compared_samples > 1.0e-7,
               "Windows 50% and 100% Width alter the right guitar channel") &&
        expect(window_energy[0] > 0.01 && window_energy[1] > 0.01 &&
                   window_energy[2] > 0.01,
               "Windows Chorus Width profiles never create silent callback windows") &&
        expect(maximum_adjacent_step[0] < 0.25F &&
                   maximum_adjacent_step[1] < 0.25F &&
                   maximum_adjacent_step[2] < 0.25F,
               "Windows Chorus Width profiles retain bounded sample continuity") &&
        expect(std::all_of(processors.begin(), processors.end(),
                   [](const auto& processor) { return !processor.callback_failed(); }),
               "Windows Chorus Width callbacks remain healthy");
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
    if (!test_parser_bounds() || !test_width_audio_and_callback_continuity()) return 1;
    std::puts("WASAPI Fractal Chorus right-delay Width tests passed.");
    return 0;
}
