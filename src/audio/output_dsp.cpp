#include "tabletfx/audio/output_dsp.hpp"

#include "tabletfx/effects.hpp"
#include "tabletfx/effects/chorus.hpp"
#include "tabletfx/effects/flanger.hpp"
#include "tabletfx/effects/phaser.hpp"
#include "tabletfx/effects/dattorro_reverb.hpp"
#include "tabletfx/effects/enhancer.hpp"
#include "tabletfx/effects/spring_reverb.hpp"
#include "tabletfx/effects/tremolo.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <utility>

namespace tabletfx::audio {
namespace {

constexpr float kMinimumRateHz = 0.05F;
constexpr float kMaximumRateHz = 10.0F;
constexpr float kMinimumDelayMs = 1.0F;
constexpr float kMaximumDelayMs = 2000.0F;
constexpr float kMinimumReverbTimeSeconds = 0.2F;
constexpr float kMaximumReverbTimeSeconds = 10.0F;
constexpr float kMaximumReverbPredelayMs = 100.0F;
constexpr float kMinimumSpreadCrossoverHz = 32.5F;
constexpr float kMaximumSpreadCrossoverHz = 520.0F;
constexpr float kMaximumSpreadOffsetMs = 24.0F;
constexpr float kMaximumSpreadWobbleMs = 1.2F;
// Six first-order diffuser stages decay below the switcher's silence threshold
// within this conservative allowance at the supported sample rates.
constexpr float kSpreadDiffuserDecayAllowanceMs = 50.0F;

bool valid_type(const OutputModulationType type) noexcept {
    return type == OutputModulationType::Chorus ||
        type == OutputModulationType::Tremolo ||
        type == OutputModulationType::Phaser ||
        type == OutputModulationType::Flanger;
}

bool valid_reverb_mode(const OutputReverbMode mode) noexcept {
    return mode == OutputReverbMode::Room ||
           mode == OutputReverbMode::Plate ||
           mode == OutputReverbMode::Large ||
           mode == OutputReverbMode::Spring;
}

const OutputModulationVoiceSettings& selected_voice(
    const OutputModulationSettings& settings) noexcept {
    return settings.voices[output_modulation_index(settings.type)];
}

std::unique_ptr<Effect> make_modulation(
    const float sample_rate_hz, const std::uint16_t channels,
    const OutputModulationType type,
    const OutputModulationVoiceSettings& voice) {
    switch (type) {
    case OutputModulationType::Chorus: {
        tabletfx::ChorusParameters parameters;
        parameters.rate_hz = voice.rate_hz;
        parameters.minimum_delay_ms = 8.0F;
        parameters.delay_range_ms = std::clamp(
            voice.depth_percent * 0.4F, 1.0F, 40.0F);
        parameters.mix = 0.30F;
        return std::make_unique<tabletfx::Chorus>(
            sample_rate_hz, channels, parameters, true);
    }
    case OutputModulationType::Tremolo: {
        tabletfx::TremoloParameters parameters;
        parameters.rate_hz = voice.rate_hz;
        parameters.depth = voice.depth_percent * 0.01F;
        return std::make_unique<tabletfx::Tremolo>(sample_rate_hz, parameters);
    }
    case OutputModulationType::Phaser: {
        tabletfx::PhaserParameters parameters;
        parameters.rate_hz = voice.rate_hz;
        const float center_hz = std::sqrt(250.0F * 1600.0F);
        const float default_ratio = 1600.0F / 250.0F;
        const float full_range_ratio = std::pow(default_ratio, 100.0F / 55.0F);
        const float ratio = std::pow(full_range_ratio,
                                     voice.depth_percent * 0.01F);
        const float half_span = std::sqrt(ratio);
        parameters.minimum_hz = center_hz / half_span;
        parameters.maximum_hz = center_hz * half_span;
        parameters.feedback = 0.20F;
        parameters.stages = 4U;
        parameters.mix = 0.50F;
        return std::make_unique<tabletfx::Phaser>(
            sample_rate_hz, channels, parameters, true);
    }
    case OutputModulationType::Flanger: {
        tabletfx::FlangerParameters parameters;
        parameters.rate_hz = voice.rate_hz;
        parameters.base_delay_ms = 2.0F;
        parameters.depth_ms = voice.depth_percent * 0.045F;
        parameters.feedback = 0.35F;
        parameters.mix = 0.35F;
        return std::make_unique<tabletfx::Flanger>(
            sample_rate_hz, channels, parameters, true);
    }
    }
    return nullptr;
}

} // namespace

bool validate_output_dsp_settings(const OutputDspSettings& settings,
                                  std::string& error) {
    error.clear();
    if (!valid_type(settings.modulation.type)) {
        error = "output modulation type is unsupported";
        return false;
    }
    for (const auto& voice : settings.modulation.voices) {
        if (!std::isfinite(voice.rate_hz) ||
            voice.rate_hz < kMinimumRateHz || voice.rate_hz > kMaximumRateHz ||
            !std::isfinite(voice.depth_percent) ||
            voice.depth_percent < 0.0F || voice.depth_percent > 100.0F ||
            !std::isfinite(voice.level_percent) ||
            voice.level_percent < 0.0F || voice.level_percent > 100.0F) {
            error = "output modulation rate, depth, and level are outside their bounds";
            return false;
        }
    }
    if (!std::isfinite(settings.delay.time_ms) ||
        settings.delay.time_ms < kMinimumDelayMs ||
        settings.delay.time_ms > kMaximumDelayMs ||
        !std::isfinite(settings.delay.feedback_percent) ||
        settings.delay.feedback_percent < 0.0F ||
        settings.delay.feedback_percent > 95.0F ||
        !std::isfinite(settings.delay.mix_percent) ||
        settings.delay.mix_percent < 0.0F ||
        settings.delay.mix_percent > 100.0F) {
        error = "output delay time, feedback, or mix are outside their bounds";
        return false;
    }
    if (!valid_reverb_mode(settings.reverb.mode) ||
        !std::isfinite(settings.reverb.time_seconds) ||
        settings.reverb.time_seconds < kMinimumReverbTimeSeconds ||
        settings.reverb.time_seconds > kMaximumReverbTimeSeconds ||
        !std::isfinite(settings.reverb.predelay_ms) ||
        settings.reverb.predelay_ms < 0.0F ||
        settings.reverb.predelay_ms > kMaximumReverbPredelayMs ||
        !std::isfinite(settings.reverb.color_percent) ||
        settings.reverb.color_percent < 0.0F ||
        settings.reverb.color_percent > 100.0F ||
        !std::isfinite(settings.reverb.mix_percent) ||
        settings.reverb.mix_percent < 0.0F ||
        settings.reverb.mix_percent > 100.0F) {
        error = "output reverb mode, time, predelay, color, or mix are outside their bounds";
        return false;
    }
    if (!std::isfinite(settings.spread.offset_ms) ||
        settings.spread.offset_ms < -kMaximumSpreadOffsetMs ||
        settings.spread.offset_ms > kMaximumSpreadOffsetMs ||
        !std::isfinite(settings.spread.wobble_percent) ||
        settings.spread.wobble_percent < 0.0F ||
        settings.spread.wobble_percent > 100.0F ||
        !std::isfinite(settings.spread.crossover_hz) ||
        settings.spread.crossover_hz < kMinimumSpreadCrossoverHz ||
        settings.spread.crossover_hz > kMaximumSpreadCrossoverHz ||
        !std::isfinite(settings.spread.mix_percent) ||
        settings.spread.mix_percent < 0.0F ||
        settings.spread.mix_percent > 100.0F) {
        error = "output Stereo Spread offset, wobble, crossover, or mix are outside their bounds";
        return false;
    }
    return true;
}

OutputDspProcessor::~OutputDspProcessor() = default;

bool OutputDspProcessor::configure(
    const float sample_rate_hz, const std::uint16_t channels,
    const OutputDspSettings& settings, std::string& error) {
    if (!std::isfinite(sample_rate_hz) || sample_rate_hz < 8000.0F ||
        sample_rate_hz > 192000.0F || (channels != 1U && channels != 2U)) {
        error = "output DSP requires 8–192 kHz and mono or stereo";
        return false;
    }
    if (!validate_output_dsp_settings(settings, error)) return false;
    if (settings.spread.enabled && channels != 2U) {
        error = "output Stereo Spread requires a stereo graph";
        return false;
    }

    std::unique_ptr<Effect> modulation;
    std::unique_ptr<Effect> delay;
    std::unique_ptr<Effect> reverb;
    std::unique_ptr<Effect> spread;
    std::size_t delay_tail_lead_frames = 0U;
    std::size_t reverb_tail_lead_frames = 0U;
    std::size_t spread_tail_lead_frames = 0U;
    const auto& voice = selected_voice(settings.modulation);
    if (settings.modulation.enabled) {
        modulation = make_modulation(sample_rate_hz, channels,
                                     settings.modulation.type, voice);
        if (modulation == nullptr) {
            error = "could not prepare the selected output modulator";
            return false;
        }
    }
    if (settings.delay.enabled) {
        const float feedback = settings.delay.feedback_percent * 0.01F;
        const float mix = settings.delay.mix_percent * 0.01F;
        delay = std::make_unique<tabletfx::Delay>(
            sample_rate_hz, channels, kMaximumDelayMs,
            settings.delay.time_ms, feedback, mix);
        const double frames = std::ceil(
            static_cast<double>(sample_rate_hz) *
            static_cast<double>(settings.delay.time_ms) / 1000.0);
        if (frames > static_cast<double>(
                std::numeric_limits<std::size_t>::max())) {
            error = "output delay tail lead exceeds the supported frame range";
            return false;
        }
        delay_tail_lead_frames = static_cast<std::size_t>(frames);
    }
    if (settings.reverb.enabled) {
        if (settings.reverb.mode == OutputReverbMode::Spring) {
            SpringReverbParameters parameters;
            parameters.decay_seconds = settings.reverb.time_seconds;
            parameters.pre_delay_ms = settings.reverb.predelay_ms;
            parameters.damping_hz = 1000.0F +
                settings.reverb.color_percent * 170.0F;
            parameters.mix = settings.reverb.mix_percent * 0.01F;
            reverb = std::make_unique<tabletfx::SpringReverb>(
                sample_rate_hz, channels, parameters);
        } else {
            DattorroReverbParameters parameters;
            parameters.mode = settings.reverb.mode == OutputReverbMode::Plate
                ? DattorroReverbMode::Plate
                : settings.reverb.mode == OutputReverbMode::Large
                    ? DattorroReverbMode::Large : DattorroReverbMode::Room;
            parameters.time_seconds = settings.reverb.time_seconds;
            parameters.predelay_ms = settings.reverb.predelay_ms;
            parameters.color_percent = settings.reverb.color_percent;
            parameters.mix_percent = settings.reverb.mix_percent;
            reverb = std::make_unique<tabletfx::DattorroReverb>(
                sample_rate_hz, channels, parameters);
        }
        const double mode_scale = settings.reverb.mode == OutputReverbMode::Large
            ? 1.2 : 1.0;
        const double seconds =
            static_cast<double>(settings.reverb.time_seconds) * mode_scale +
            static_cast<double>(settings.reverb.predelay_ms) / 1000.0;
        const double frames = std::ceil(
            static_cast<double>(sample_rate_hz) * seconds);
        if (!std::isfinite(frames) || frames < 1.0 ||
            frames > static_cast<double>(
                std::numeric_limits<std::size_t>::max())) {
            error = "output reverb tail lead exceeds the supported frame range";
            return false;
        }
        reverb_tail_lead_frames = static_cast<std::size_t>(frames);
    }
    if (settings.spread.enabled) {
        tabletfx::EnhancerParameters parameters;
        parameters.mode = tabletfx::EnhancerMode::ADTSpread;
        parameters.mix = settings.spread.mix_percent * 0.01F;
        parameters.adt_spread_offset_ms = settings.spread.offset_ms;
        parameters.adt_spread_wobble_percent = settings.spread.wobble_percent;
        parameters.adt_spread_crossover_hz = settings.spread.crossover_hz;
        parameters.adt_spread_wobble_enabled = settings.spread.wobble_enabled;
        parameters.adt_spread_crossover_enabled =
            settings.spread.crossover_enabled;
        parameters.adt_spread_diffuse_enabled = settings.spread.diffuse_enabled;
        spread = std::make_unique<tabletfx::Enhancer>(
            sample_rate_hz, channels, parameters);
        const double frames = std::ceil(
            static_cast<double>(sample_rate_hz) *
            static_cast<double>(kMaximumSpreadOffsetMs +
                                kMaximumSpreadWobbleMs +
                                kSpreadDiffuserDecayAllowanceMs) / 1000.0);
        if (!std::isfinite(frames) || frames < 1.0 ||
            frames > static_cast<double>(
                std::numeric_limits<std::size_t>::max())) {
            error = "output Stereo Spread tail lead exceeds the supported frame range";
            return false;
        }
        spread_tail_lead_frames = static_cast<std::size_t>(frames);
    }

    sample_rate_hz_ = sample_rate_hz;
    channels_ = channels;
    modulation_level_gain_ = voice.level_percent * 0.01F;
    delay_tail_lead_frames_ = delay_tail_lead_frames;
    reverb_tail_lead_frames_ = reverb_tail_lead_frames;
    spread_tail_lead_frames_ = spread_tail_lead_frames;
    settings_ = settings;
    modulation_ = std::move(modulation);
    delay_ = std::move(delay);
    reverb_ = std::move(reverb);
    spread_ = std::move(spread);
    error.clear();
    return true;
}

bool OutputDspProcessor::process(std::span<float> interleaved,
                                 const std::uint16_t channels) noexcept {
    if (channels != channels_ || (channels != 1U && channels != 2U) ||
        interleaved.size() % channels != 0U) {
        return false;
    }
    if (modulation_ != nullptr) {
        modulation_->process(interleaved, channels);
        if (modulation_level_gain_ != 1.0F) {
            for (float& sample : interleaved) sample *= modulation_level_gain_;
        }
    }
    if (delay_ != nullptr) delay_->process(interleaved, channels);
    if (spread_ != nullptr) spread_->process(interleaved, channels);
    if (reverb_ != nullptr) reverb_->process(interleaved, channels);
    return true;
}

std::size_t OutputDspProcessor::memory_bytes() const noexcept {
    std::size_t bytes = sizeof(*this);
    if (modulation_ != nullptr) bytes += modulation_->memory_bytes();
    if (delay_ != nullptr) bytes += delay_->memory_bytes();
    if (spread_ != nullptr) bytes += spread_->memory_bytes();
    if (reverb_ != nullptr) bytes += reverb_->memory_bytes();
    return bytes;
}

} // namespace tabletfx::audio
