#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"
#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <new>
#include <string>
#include <string_view>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0U};

bool expect(const bool condition, const char* label) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_FRACTAL_SYNTH_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool load_local_guitar_fixture(tabletfx::AudioBuffer& audio) {
#ifdef TABLETFX_SOURCE_DIR
    const auto path = std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
    if (!std::filesystem::exists(path)) return false;
    audio = tabletfx::read_wav(path);
    return audio.sample_rate == 48000U && audio.channels == 2U &&
           audio.frames() > 128U;
#else
    (void)audio;
    return false;
#endif
}

}  // namespace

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
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("fractal-three-voice-synth", effect) &&
                    effect == WasapiLiveEffectId::fractal_three_voice_synth &&
                    wasapi_live_effect_id(effect) == "fractal-three-voice-synth",
                "select and stringify the stable Fractal Synth host ID")) {
        return 1;
    }

    const std::array<std::string_view, 2> default_arguments{
        "--effect", "fractal-three-voice-synth"};
    WasapiLiveHostOptions default_options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(
                    default_arguments, default_options, error) &&
                    default_options.selected_effect == effect &&
                    default_options.fractal_three_voice_synth.tracking_mode ==
                        tabletfx::effects::FractalSynthTrackingMode::Guitar &&
                    default_options.fractal_three_voice_synth.mix == 0.5F &&
                    default_options.fractal_three_voice_synth.voices[0].waveform ==
                        tabletfx::effects::FractalSynthWaveform::Sawtooth &&
                    !default_options.fractal_three_voice_synth_bypassed,
                "preserve the existing safe default Synth settings")) {
        return 1;
    }

    const std::vector<std::string_view> arguments{
        "--effect", "fractal-three-voice-synth",
        "--fractal-three-voice-synth-tracking-mode", "bass",
        "--fractal-three-voice-synth-output-level-db", "-6",
        "--fractal-three-voice-synth-mix", "0.4",
        "--fractal-three-voice-synth-balance", "25",
        "--fractal-three-voice-synth-global-mix", "on",
        "--fractal-three-voice-synth-global-mix-offset-percentage-points", "10",
        "--fractal-three-voice-synth-bypass-mode", "mute",
        "--fractal-three-voice-synth-bypassed", "off",
        "--fractal-three-voice-synth-voice-1-waveform", "square",
        "--fractal-three-voice-synth-voice-2-shift-semitones", "7.4",
        "--fractal-three-voice-synth-voice-3-pan", "-0.5"};
    WasapiLiveHostOptions options;
    if (!expect(parse_wasapi_live_host_options(arguments, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::fractal_three_voice_synth &&
                    options.fractal_three_voice_synth.tracking_mode ==
                        tabletfx::effects::FractalSynthTrackingMode::Bass &&
                    options.fractal_three_voice_synth.output_level_db == -6.0F &&
                    options.fractal_three_voice_synth.mix == 0.4F &&
                    options.fractal_three_voice_synth.balance == 25.0F &&
                    options.fractal_three_voice_synth.global_mix_enabled &&
                    options.fractal_three_voice_synth
                            .global_mix_offset_percentage_points == 10.0F &&
                    options.fractal_three_voice_synth.bypass_mode ==
                        tabletfx::effects::FractalSynthBypassMode::Mute &&
                    !options.fractal_three_voice_synth_bypassed &&
                    options.fractal_three_voice_synth.voices[0].waveform ==
                        tabletfx::effects::FractalSynthWaveform::Square &&
                    options.fractal_three_voice_synth.voices[1].shift_semitones == 7 &&
                    options.fractal_three_voice_synth.voices[2].pan == -0.5F,
                "parse the project-authored Synth startup controls")) {
        return 1;
    }

    const std::vector<std::string_view> wrong_effect{
        "--effect", "peak-limiter", "--fractal-three-voice-synth-mix", "0.5"};
    if (!expect(!parse_wasapi_live_host_options(wrong_effect, options, error),
                "reject Synth settings when another effect is selected")) {
        return 1;
    }
    const std::vector<std::string_view> invalid_pan{
        "--effect", "fractal-three-voice-synth",
        "--fractal-three-voice-synth-voice-1-pan", "2"};
    if (!expect(!parse_wasapi_live_host_options(invalid_pan, options, error),
                "reject per-voice values outside the project range")) {
        return 1;
    }

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    WasapiLiveEffectProcessor processor(effect);
    if (!expect(processor.supported() &&
                    processor.configure_fractal_three_voice_synth(
                        options.fractal_three_voice_synth,
                        options.fractal_three_voice_synth_bypassed) &&
                    processor.configure_runtime(runtime),
                "prepare the selected Synth before callback processing")) {
        return 1;
    }
    const std::size_t effect_state_bytes =
        processor.fractal_three_voice_synth_memory_bytes();
    if (!expect(effect_state_bytes > 0U &&
                    !processor.configure_fractal_three_voice_synth(
                        options.fractal_three_voice_synth),
                "report preallocated Synth state and reject callback-time reconfiguration")) {
        return 1;
    }

    WasapiLiveEffectProcessor too_high_rate(effect);
    if (!expect(too_high_rate.configure_fractal_three_voice_synth(
                    options.fractal_three_voice_synth) &&
                    !too_high_rate.configure_runtime(
                        WasapiRuntimeInfo{96001U, 128U, 2U, 2U}),
                "enforce the Synth processor's 96 kHz runtime ceiling")) {
        return 1;
    }

    tabletfx::AudioBuffer audio;
    const bool local_fixture = load_local_guitar_fixture(audio);
    const std::size_t frame_count = std::min<std::size_t>(audio.frames(), 48000U);
    if (!expect(local_fixture && frame_count >= 128U,
                "load the local prerecorded Guitar-TECHS DI for WASAPI")) {
        return 1;
    }

    std::array<float, 256U> bypass_input{};
    std::array<float, 256U> bypass_output{};
    for (std::size_t sample = 0U; sample < bypass_input.size(); ++sample) {
        bypass_input[sample] = 0.1F * audio.interleaved[sample];
    }
    for (const auto mode : {
             tabletfx::effects::FractalSynthBypassMode::Thru,
             tabletfx::effects::FractalSynthBypassMode::Mute}) {
        auto bypass_config = options.fractal_three_voice_synth;
        bypass_config.bypass_mode = mode;
        WasapiLiveEffectProcessor bypass_processor(effect);
        if (!expect(bypass_processor.configure_fractal_three_voice_synth(
                        bypass_config, true) &&
                        bypass_processor.configure_runtime(runtime),
                    "prepare the Synth bypass route before processing")) {
            return 1;
        }
        const std::size_t before =
            allocation_count.load(std::memory_order_relaxed);
        WasapiLiveEffectProcessor::process_callback(
            &bypass_processor, bypass_input.data(), 2U,
            bypass_output.data(), 2U, 128U);
        const std::size_t after =
            allocation_count.load(std::memory_order_relaxed);
        float maximum_error = 0.0F;
        for (std::size_t sample = 0U; sample < bypass_output.size(); ++sample) {
            const float expected =
                mode == tabletfx::effects::FractalSynthBypassMode::Thru
                    ? bypass_input[sample]
                    : 0.0F;
            maximum_error = std::max(
                maximum_error, std::abs(bypass_output[sample] - expected));
        }
        const float tolerance =
            mode == tabletfx::effects::FractalSynthBypassMode::Thru
                ? 1.0e-6F
                : 1.0e-7F;
        if (!expect(maximum_error <= tolerance && before == after &&
                        !bypass_processor.callback_failed(),
                    "WASAPI Synth bypass honors project THRU/MUTE without allocation")) {
            return 1;
        }
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    double output_energy = 0.0;
    double difference_energy = 0.0;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < frame_count; offset += 128U) {
        input.fill(0.0F);
        output.fill(0.0F);
        const std::size_t frames =
            std::min<std::size_t>(128U, frame_count - offset);
        const std::size_t samples = frames * 2U;
        std::copy_n(audio.interleaved.data() + offset * 2U, samples,
                    input.data());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(frames));
        for (std::size_t sample = 0U; sample < samples; ++sample) {
            if (!std::isfinite(output[sample])) {
                return expect(false, "keep all WASAPI Synth output finite") ? 0 : 1;
            }
            const double value = output[sample];
            const double difference = value - input[sample];
            output_energy += value * value;
            difference_energy += difference * difference;
        }
    }

    constexpr std::size_t kWarmupCallbacks = 3000U;
    constexpr std::size_t kMeasuredCallbacks = 20000U;
    std::array<double, kMeasuredCallbacks> callback_us{};
    constexpr std::size_t kCallbackFrames = 128U;
    constexpr std::size_t kCallbackSamples = kCallbackFrames * 2U;
    const std::size_t benchmark_frame_count =
        frame_count - frame_count % kCallbackFrames;
    std::size_t benchmark_frame_offset = 0U;
    const auto load_next_fixture_block = [&] {
        std::copy_n(audio.interleaved.data() + benchmark_frame_offset * 2U,
                    kCallbackSamples, input.data());
        benchmark_frame_offset += kCallbackFrames;
        if (benchmark_frame_offset + kCallbackFrames > benchmark_frame_count) {
            benchmark_frame_offset = 0U;
        }
    };
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        load_next_fixture_block();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
    }
    const double callback_budget_us = 1000000.0 * runtime.max_block_frames /
                                      runtime.sample_rate_hz;
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        load_next_fixture_block();
        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        const auto elapsed = std::chrono::steady_clock::now() - start;
        callback_us[callback] =
            std::chrono::duration<double, std::micro>(elapsed).count();
        deadline_misses += callback_us[callback] > callback_budget_us ? 1U : 0U;
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_us.begin(), callback_us.end());
    const auto percentile = [&](const std::size_t numerator,
                                const std::size_t denominator) {
        const std::size_t index = (callback_us.size() * numerator +
                                   denominator - 1U) / denominator - 1U;
        return callback_us[index];
    };
    std::printf(
        "WASAPI_FRACTAL_THREE_VOICE_SYNTH fixture=%s frames=%zu "
        "effect_state_bytes=%zu output_difference_rms=%.8f "
        "callback_budget_us=%.4f p50_p95_p99_p999_max_pct=%.4f/%.4f/%.4f/%.4f/%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        "local-Guitar-TECHS-DI",
        frame_count, effect_state_bytes,
        std::sqrt(difference_energy / static_cast<double>(frame_count * 2U)),
        callback_budget_us,
        100.0 * percentile(50U, 100U) / callback_budget_us,
        100.0 * percentile(95U, 100U) / callback_budget_us,
        100.0 * percentile(99U, 100U) / callback_budget_us,
        100.0 * percentile(999U, 1000U) / callback_budget_us,
        100.0 * percentile(100U, 100U) / callback_budget_us,
        deadline_misses, kMeasuredCallbacks,
        allocations_after - allocations_before);
    const std::size_t effect_state_after_processing =
        processor.fractal_three_voice_synth_memory_bytes();
    if (!expect(output_energy > 1.0e-7 && difference_energy > 1.0e-7 &&
                    allocations_before == allocations_after &&
                    effect_state_after_processing == effect_state_bytes &&
                    processor.ready() && !processor.callback_failed(),
                "process guitar audio with finite output, stable state, and no callback allocations")) {
        return 1;
    }

    return 0;
}
