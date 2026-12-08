#include "tabletfx/audio/wasapi_live_effect_processor.hpp"

#include "tabletfx/channel_conversion.hpp"

#include <algorithm>
#include <span>

namespace tabletfx::audio {
namespace {

constexpr std::uint32_t kMinimumSampleRate = 8000U;
constexpr std::uint32_t kMaximumSampleRate = 192000U;
constexpr std::uint16_t kMaximumBackendChannels = 8U;
constexpr float kLimiterCeilingDb = -1.0F;
constexpr float kLimiterReleaseMs = 80.0F;

[[nodiscard]] bool supported_processor_channels(
    std::uint16_t channels) noexcept {
    return channels == 1U || channels == 2U;
}

} // namespace

bool parse_wasapi_live_effect_id(std::string_view text,
                                WasapiLiveEffectId& effect) noexcept {
    if (text == "clean-boost") {
        effect = WasapiLiveEffectId::clean_boost;
        return true;
    }
    if (text == "peak-limiter") {
        effect = WasapiLiveEffectId::peak_limiter;
        return true;
    }
    if (text == "audio-driven-synth") {
        effect = WasapiLiveEffectId::audio_driven_synth;
        return true;
    }
    if (text == "prime-drum-machine") {
        effect = WasapiLiveEffectId::prime_drum_machine;
        return true;
    }
    if (text == "prime-drum-machine-count-in") {
        effect = WasapiLiveEffectId::prime_drum_machine_count_in;
        return true;
    }
    if (text == "mono-guitar-synth") {
        effect = WasapiLiveEffectId::mono_guitar_synth;
        return true;
    }
    return false;
}

std::string_view wasapi_live_effect_id(WasapiLiveEffectId effect) noexcept {
    switch (effect) {
    case WasapiLiveEffectId::clean_boost:
        return "clean-boost";
    case WasapiLiveEffectId::peak_limiter:
        return "peak-limiter";
    case WasapiLiveEffectId::audio_driven_synth:
        return "audio-driven-synth";
    case WasapiLiveEffectId::prime_drum_machine:
        return "prime-drum-machine";
    case WasapiLiveEffectId::prime_drum_machine_count_in:
        return "prime-drum-machine-count-in";
    case WasapiLiveEffectId::mono_guitar_synth:
        return "mono-guitar-synth";
    }
    return {};
}

WasapiLiveEffectProcessor::WasapiLiveEffectProcessor(
    WasapiLiveEffectId effect,
    effects::MonoGuitarSynthConfig mono_guitar_synth_config) noexcept
    : clean_boost_(0.0F, 48000.0F, 10.0F),
      audio_driven_synth_(48000.0F),
      mono_guitar_synth_config_(mono_guitar_synth_config),
      peak_limiter_(48000.0F, kLimiterCeilingDb, kLimiterReleaseMs),
      selected_effect_(effect) {
    global_output_eq_parameters_.bypass = true;
    if (wasapi_live_effect_id(effect).empty()) {
        return;
    }

    if (effect == WasapiLiveEffectId::clean_boost &&
        !chain_.add(clean_boost_, true)) {
        return;
    }
    if (effect == WasapiLiveEffectId::audio_driven_synth &&
        !chain_.add(audio_driven_synth_, true)) {
        return;
    }
    if (effect == WasapiLiveEffectId::prime_drum_machine ||
        effect == WasapiLiveEffectId::prime_drum_machine_count_in) {
        try {
            drum_machine_ = std::make_unique<effects::DrumMachine>(
                48000.0F, 2U);
        } catch (...) {
            return;
        }
        if (!chain_.add(*drum_machine_, true)) return;
    }
    supported_ = true;
}

bool WasapiLiveEffectProcessor::configure_global_output_eq(
    const XR1GlobalEQParameters& parameters) noexcept {
    if (!supported_ || ready_.load(std::memory_order_acquire)) {
        return false;
    }
    global_output_eq_parameters_ = parameters;
    if (global_output_eq_) {
        global_output_eq_->configure(parameters);
    }
    return true;
}

std::size_t WasapiLiveEffectProcessor::global_output_eq_memory_bytes()
    const noexcept {
    return global_output_eq_ ? global_output_eq_->memory_bytes() : 0U;
}

bool WasapiLiveEffectProcessor::configure_runtime(
    const WasapiRuntimeInfo& runtime) noexcept {
    if (!supported_ || ready_.load(std::memory_order_acquire) ||
        runtime.sample_rate_hz < kMinimumSampleRate ||
        runtime.sample_rate_hz > kMaximumSampleRate ||
        (selected_effect_ == WasapiLiveEffectId::mono_guitar_synth &&
         runtime.sample_rate_hz > 96000U) ||
        runtime.max_block_frames == 0U ||
        runtime.max_block_frames > kMaxCallbackFrames ||
        !supported_processor_channels(runtime.input_channels) ||
        !supported_processor_channels(runtime.output_channels)) {
        return false;
    }

    const float sample_rate = static_cast<float>(runtime.sample_rate_hz);
    const bool drum_machine_selected =
        selected_effect_ == WasapiLiveEffectId::prime_drum_machine ||
        selected_effect_ == WasapiLiveEffectId::prime_drum_machine_count_in;
    const std::uint16_t processing_channels = drum_machine_selected
        ? static_cast<std::uint16_t>(2U)
        : std::max(runtime.input_channels, runtime.output_channels);
    if (drum_machine_selected &&
        (!drum_machine_ || !drum_machine_->set_sample_rate(sample_rate))) {
        return false;
    }

    std::unique_ptr<XR1GlobalEQ> prepared_output_eq;
    std::unique_ptr<effects::MonoGuitarSynth> prepared_mono_guitar_synth;
    try {
        prepared_output_eq = std::make_unique<XR1GlobalEQ>(
            sample_rate, processing_channels);
        if (selected_effect_ == WasapiLiveEffectId::mono_guitar_synth) {
            prepared_mono_guitar_synth =
                std::make_unique<effects::MonoGuitarSynth>(
                    sample_rate, mono_guitar_synth_config_);
        }
    } catch (...) {
        return false;
    }
    prepared_output_eq->configure(global_output_eq_parameters_);

    if (prepared_mono_guitar_synth &&
        !chain_.add(*prepared_mono_guitar_synth, true)) {
        return false;
    }

    if (selected_effect_ == WasapiLiveEffectId::audio_driven_synth) {
        audio_driven_synth_.configure(sample_rate,
                                      audio_driven_synth_.parameters());
    }
    clean_boost_.configure_smoothing(sample_rate, 10.0F);
    clean_boost_.set_gain_db_immediate(0.0F);
    peak_limiter_.configure(sample_rate, kLimiterCeilingDb,
                            kLimiterReleaseMs);
    global_output_eq_ = std::move(prepared_output_eq);
    mono_guitar_synth_ = std::move(prepared_mono_guitar_synth);
    chain_.reset();
    global_output_eq_->reset();
    peak_limiter_.reset();
    if (selected_effect_ == WasapiLiveEffectId::prime_drum_machine_count_in) {
        drum_machine_->start_with_count_in();
    } else if (selected_effect_ == WasapiLiveEffectId::prime_drum_machine) {
        drum_machine_->set_running(true);
    }
    max_callback_frames_ = runtime.max_block_frames;
    input_channels_ = runtime.input_channels;
    output_channels_ = runtime.output_channels;
    callback_failed_.store(false, std::memory_order_relaxed);
    ready_.store(true, std::memory_order_release);
    return true;
}

void WasapiLiveEffectProcessor::process_callback(
    void* context, const float* input_interleaved,
    std::uint16_t input_channels, float* output_interleaved,
    std::uint16_t output_channels, std::uint32_t frames) noexcept {
    if (context == nullptr) {
        if (output_interleaved != nullptr && frames <= kMaxCallbackFrames &&
            output_channels >= 1U && output_channels <= kMaximumBackendChannels) {
            std::fill_n(output_interleaved,
                        static_cast<std::size_t>(frames) * output_channels,
                        0.0F);
        }
        return;
    }
    static_cast<WasapiLiveEffectProcessor*>(context)->process(
        input_interleaved, input_channels, output_interleaved,
        output_channels, frames);
}

void WasapiLiveEffectProcessor::process(
    const float* input_interleaved, std::uint16_t input_channels,
    float* output_interleaved, std::uint16_t output_channels,
    std::uint32_t frames) noexcept {
    if (output_interleaved != nullptr && frames <= kMaxCallbackFrames &&
        output_channels >= 1U && output_channels <= kMaximumBackendChannels) {
        std::fill_n(output_interleaved,
                    static_cast<std::size_t>(frames) * output_channels,
                    0.0F);
    }

    if (!ready_.load(std::memory_order_acquire)) {
        return;
    }
    if (input_interleaved == nullptr || output_interleaved == nullptr ||
        frames == 0U || frames > max_callback_frames_ ||
        input_channels != input_channels_ ||
        output_channels != output_channels_ ||
        !supported_processor_channels(input_channels) ||
        !supported_processor_channels(output_channels)) {
        callback_failed_.store(true, std::memory_order_release);
        return;
    }

    const bool drum_machine_selected =
        selected_effect_ == WasapiLiveEffectId::prime_drum_machine ||
        selected_effect_ == WasapiLiveEffectId::prime_drum_machine_count_in;
    const auto processing_channels = drum_machine_selected
        ? static_cast<std::uint16_t>(2U)
        : std::max(input_channels, output_channels);
    const std::size_t input_samples =
        static_cast<std::size_t>(frames) * input_channels;
    const std::size_t processing_samples =
        static_cast<std::size_t>(frames) * processing_channels;
    const std::size_t output_samples =
        static_cast<std::size_t>(frames) * output_channels;
    const auto input = std::span<const float>(input_interleaved,
                                               input_samples);
    const auto processing = std::span<float>(processing_scratch_.data(),
                                              processing_samples);
    const auto converted_input = convert_channels(
        input, input_channels, processing, processing_channels);
    if (!converted_input.succeeded() || !global_output_eq_ ||
        !chain_.process(processing, processing_channels)) {
        callback_failed_.store(true, std::memory_order_release);
        return;
    }
    global_output_eq_->process(processing, processing_channels);
    peak_limiter_.process(processing, processing_channels);

    const auto converted_output = convert_channels(
        std::span<const float>(processing_scratch_.data(), processing_samples),
        processing_channels,
        std::span<float>(output_interleaved, output_samples), output_channels);
    if (!converted_output.succeeded()) {
        std::fill_n(output_interleaved, output_samples, 0.0F);
        callback_failed_.store(true, std::memory_order_release);
    }
}

} // namespace tabletfx::audio
