#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"

#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>
#include <string>
#include <string_view>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};
constexpr std::uint32_t kSampleRate = 48000U;
constexpr std::uint32_t kFrames = 128U;
constexpr std::size_t kBlocks = 900U;
constexpr double kPi = 3.14159265358979323846;

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

bool test_host_options() {
    using tabletfx::PrePedalPitchMode;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    const std::array<std::string_view, 10> arguments{
        "--pre-pedal-pitch-mode", "octaver",
        "--pre-pedal-pitch-semitones", "7",
        "--pre-pedal-pitch-dry-percent", "75",
        "--pre-pedal-pitch-down-percent", "25",
        "--pre-pedal-pitch-up-percent", "10"};
    require(parse_wasapi_live_host_options(arguments, options, error),
            "valid pre-pedal pitch options were rejected");
    require(options.pre_pedal_pitch.mode == PrePedalPitchMode::Octaver &&
                options.pre_pedal_pitch.semitones == 7 &&
                options.pre_pedal_pitch.dry_percent == 75.0F &&
                options.pre_pedal_pitch.down_percent == 25.0F &&
                options.pre_pedal_pitch.up_percent == 10.0F,
            "pre-pedal pitch options were not retained");

    const std::array<std::string_view, 2> invalid{
        "--pre-pedal-pitch-semitones", "25"};
    require(!parse_wasapi_live_host_options(invalid, options, error),
            "out-of-range pre-pedal pitch semitones were accepted");
    require(options.pre_pedal_pitch.mode == PrePedalPitchMode::Octaver &&
                options.pre_pedal_pitch.semitones == 7,
            "failed option parsing changed the prior configuration");
    return true;
}

bool test_live_float_route_switches_without_silence_or_allocations() {
    using tabletfx::PrePedalPitchMode;
    using tabletfx::PrePedalPitchParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{kSampleRate, kFrames, 1U, 1U};
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::clean_boost);
    PrePedalPitchParameters parameters;
    parameters.mode = PrePedalPitchMode::Transpose;
    parameters.semitones = 12;
    require(processor.configure_pre_pedal_pitch(parameters),
            "could not configure the pre-pedal stage before startup");
    require(processor.configure_runtime(runtime),
            "could not prepare the WASAPI processor runtime");
    require(processor.pre_pedal_pitch_memory_bytes() > 0U &&
                processor.pre_pedal_pitch_memory_bytes() < 1024U * 1024U,
            "pre-pedal pitch state exceeded its 1 MiB budget");
    require(processor.pre_pedal_pitch_latency_samples() == 128U,
            "Eco pitch mode should report 128 samples at 48 kHz");

    std::array<float, kFrames> input{};
    std::array<float, kFrames> output{};
    bool all_blocks_audible = true;
    bool all_samples_finite = true;
    bool adjacent_steps_bounded = true;
    bool requests_accepted = true;
    float previous_sample = 0.0F;
    bool have_previous_sample = false;

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t block = 0U; block < kBlocks; ++block) {
        if (block == 240U) {
            parameters.mode = PrePedalPitchMode::Off;
            requests_accepted = processor.set_pre_pedal_pitch_parameters(
                parameters) && requests_accepted;
        } else if (block == 360U) {
            parameters.mode = PrePedalPitchMode::Octaver;
            requests_accepted = processor.set_pre_pedal_pitch_parameters(
                parameters) && requests_accepted;
        } else if (block == 600U) {
            parameters.mode = PrePedalPitchMode::Off;
            requests_accepted = processor.set_pre_pedal_pitch_parameters(
                parameters) && requests_accepted;
        } else if (block == 720U) {
            parameters.mode = PrePedalPitchMode::Transpose;
            requests_accepted = processor.set_pre_pedal_pitch_parameters(
                parameters) && requests_accepted;
        }

        for (std::size_t frame = 0U; frame < input.size(); ++frame) {
            const std::size_t absolute_frame = block * input.size() + frame;
            input[frame] = 0.2F * static_cast<float>(std::sin(
                2.0 * kPi * 220.0 * static_cast<double>(absolute_frame) /
                static_cast<double>(kSampleRate)));
        }
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 1U, output.data(), 1U, kFrames);

        double sum_squares = 0.0;
        for (const float sample : output) {
            all_samples_finite = all_samples_finite && std::isfinite(sample);
            sum_squares += static_cast<double>(sample) * sample;
            if (have_previous_sample) {
                adjacent_steps_bounded = adjacent_steps_bounded &&
                    std::abs(sample - previous_sample) <= 0.12F;
            }
            previous_sample = sample;
            have_previous_sample = true;
        }
        const double rms = std::sqrt(sum_squares / output.size());
        all_blocks_audible = all_blocks_audible && rms > 0.01;
    }
    count_allocations.store(false, std::memory_order_release);

    require(all_samples_finite,
            "WASAPI pitch stage produced a non-finite sample");
    require(all_blocks_audible,
            "pitch stage toggle produced a silent or near-silent block");
    require(adjacent_steps_bounded,
            "pitch stage toggle exceeded the 0.12 adjacent-sample limit");
    require(requests_accepted,
            "WASAPI processor rejected a valid pre-pedal parameter change");
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "WASAPI pitch processing allocated in the callback");
    require(!processor.callback_failed(),
            "WASAPI processor rejected a valid float callback");
    return true;
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* pointer = std::malloc(size == 0U ? 1U : size)) return pointer;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* pointer = std::malloc(size == 0U ? 1U : size)) return pointer;
    throw std::bad_alloc();
}

void operator delete(void* pointer) noexcept { std::free(pointer); }
void operator delete[](void* pointer) noexcept { std::free(pointer); }
void operator delete(void* pointer, std::size_t) noexcept { std::free(pointer); }
void operator delete[](void* pointer, std::size_t) noexcept { std::free(pointer); }

int main() {
    try {
        test_host_options();
        test_live_float_route_switches_without_silence_or_allocations();
        std::cout << "WASAPI pre-pedal PitchEngine tests passed\n";
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_relaxed);
        std::cerr << "WASAPI pre-pedal PitchEngine test failure: "
                  << error.what() << '\n';
        return 1;
    }
    return 0;
}
