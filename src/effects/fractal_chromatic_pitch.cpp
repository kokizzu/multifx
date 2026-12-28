#include "tabletfx/effects/fractal_chromatic_pitch.hpp"

#include <algorithm>
#include <cmath>
#include <new>
#include <utility>

namespace tabletfx {
namespace {

constexpr float kMinSampleRate = 8000.0F;
constexpr float kMaxSampleRate = 384000.0F;
constexpr float kMinDelayMs = 0.0F;
constexpr float kMaxDelayMs = 2000.0F;
constexpr float kMinShift = -24.0F;
constexpr float kMaxShift = 24.0F;
constexpr float kMinDetune = -50.0F;
constexpr float kMaxDetune = 50.0F;
constexpr float kMinLevelDb = -60.0F;
constexpr float kMaxLevelDb = 12.0F;
constexpr float kMinMix = 0.0F;
constexpr float kMaxMix = 1.0F;
constexpr float kMinGlobalMixOffsetPercentagePoints = -50.0F;
constexpr float kMaxGlobalMixOffsetPercentagePoints = 50.0F;
constexpr float kMinInputGainDb = -24.0F;
constexpr float kMaxInputGainDb = 12.0F;
constexpr float kMinBlockLevelDb = -24.0F;
constexpr float kMaxBlockLevelDb = 12.0F;
constexpr float kMinWetCutHz = 0.0F;
constexpr float kMaxWetCutHz = 20000.0F;
constexpr float kPi = 3.14159265358979323846F;
constexpr float kDryGainRampMilliseconds = 5.0F;
constexpr float kVoiceMixRampMilliseconds = 5.0F;
constexpr float kBlockLevelRampMilliseconds = 5.0F;

float finite_or(float value, float fallback) noexcept {
    return std::isfinite(value) ? value : fallback;
}

float clamp_finite(float value, float fallback, float minimum,
                   float maximum) noexcept {
    return std::clamp(finite_or(value, fallback), minimum, maximum);
}

float db_to_linear(float db) noexcept {
    return std::pow(10.0F, db / 20.0F);
}

float one_pole_lowpass_alpha(float cutoff_hz, float sample_rate) noexcept {
    if (cutoff_hz <= 0.0F) return 1.0F;
    const float maximum_hz = std::min(20000.0F, sample_rate * 0.45F);
    const float bounded_hz = std::clamp(cutoff_hz, 1.0F, maximum_hz);
    return 1.0F - std::exp(-2.0F * kPi * bounded_hz / sample_rate);
}

float safe_signal(float value) noexcept {
    if (!std::isfinite(value)) {
        return 0.0F;
    }
    constexpr float kSignalLimit = 16.0F;
    return std::clamp(value, -kSignalLimit, kSignalLimit);
}

std::size_t voice_count_for_mode(FractalChromaticPitchMode mode) noexcept {
    return mode == FractalChromaticPitchMode::Dual ? 2U : 4U;
}

std::uint32_t voice_mix_ramp_frames(float sample_rate) noexcept {
    return std::max<std::uint32_t>(
        1U, static_cast<std::uint32_t>(std::lround(
                sample_rate * kVoiceMixRampMilliseconds / 1000.0F)));
}

float effective_mix_for(
    const FractalChromaticPitchParameters& parameters) noexcept {
    const float offset = parameters.global_mix_enabled
        ? parameters.global_mix_offset_percentage_points * 0.01F
        : 0.0F;
    return std::clamp(parameters.mix + offset, 0.0F, 1.0F);
}

float dry_gain_for(const FractalChromaticPitchParameters& parameters) noexcept {
    return parameters.kill_dry ? 0.0F : 1.0F - effective_mix_for(parameters);
}

} // namespace

FractalChromaticPitch::FractalChromaticPitch(
    float sample_rate, FractalChromaticPitchParameters parameters,
    std::uint8_t reserved_voice_count,
    bool reserve_post_delay_storage) noexcept
    : reserved_voice_count_(std::clamp<std::uint8_t>(reserved_voice_count,
                                                    2U, 4U)),
      reserve_post_delay_storage_(reserve_post_delay_storage) {
    configure(sample_rate, parameters);
}

void FractalChromaticPitch::configure(
    float sample_rate, FractalChromaticPitchParameters parameters) noexcept {
    sample_rate_ = clamp_finite(sample_rate, 48000.0F, kMinSampleRate,
                                kMaxSampleRate);
    parameters_ = sanitize(parameters);
    input_gain_ = db_to_linear(parameters_.input_gain_db);
    block_level_current_ = db_to_linear(parameters_.block_level_db);
    block_level_target_ = block_level_current_;
    block_level_ramp_remaining_ = 0U;
    dry_gain_ = dry_gain_for(parameters_);
    dry_gain_ramp_remaining_ = 0U;
    const std::size_t required_voices = std::max<std::size_t>(
        reserved_voice_count_, voice_count_for_mode(parameters_.mode));
    const auto maximum_delay_frames = static_cast<std::size_t>(
        std::ceil(sample_rate_ * kMaxDelayMs / 1000.0F)) + 2U;
    if (!ensure_post_delay_storage(
            maximum_delay_frames,
            post_delay_voice_mask(parameters_, required_voices)) ||
        !ensure_pitch_shifters(required_voices, parameters_.profile)) {
        return;
    }
    reserved_voice_count_ = static_cast<std::uint8_t>(required_voices);
    update_wet_filter_coefficients();
    update_output_balance_gains();
    update_lfo_rate();
    rebuild_voice_states();
    for (std::size_t voice = 0U; voice < voice_state_.size(); ++voice) {
        if (pitch_shifters_[voice]) {
            pitch_shifters_[voice]->set_mix(parameters_.voices[voice].mix);
        }
    }
}

bool FractalChromaticPitch::ensure_pitch_shifters(
    std::size_t voices, PolyPitchShifterProfile profile) noexcept {
    if (voices > pitch_shifters_.size()) return false;
    std::array<std::unique_ptr<PolyPitchShifter>, 4> pending{};
    try {
        for (std::size_t voice = 0U; voice < voices; ++voice) {
            if (pitch_shifters_[voice] &&
                pitch_shifters_[voice]->profile() == profile) continue;
            pending[voice] =
                std::make_unique<PolyPitchShifter>(sample_rate_, 1U, 60.0F,
                                                   profile);
            pending[voice]->set_mix(1.0F);
        }
    } catch (...) {
        return false;
    }
    for (std::size_t voice = 0U; voice < voices; ++voice) {
        if (pending[voice]) pitch_shifters_[voice] = std::move(pending[voice]);
    }
    return true;
}

bool FractalChromaticPitch::ensure_post_delay_storage(
    std::size_t frames, std::uint8_t voice_mask) noexcept {
    std::array<std::vector<float>, 4> pending{};
    try {
        for (std::size_t voice = 0U; voice < post_delay_history_.size(); ++voice) {
            if ((voice_mask & (1U << voice)) == 0U) continue;
            if (post_delay_history_[voice].size() >= frames) continue;
            pending[voice].resize(frames, 0.0F);
        }
    } catch (...) {
        return false;
    }
    for (std::size_t voice = 0U; voice < post_delay_history_.size(); ++voice) {
        if (!pending[voice].empty()) {
            post_delay_history_[voice].swap(pending[voice]);
        }
    }
    return true;
}

std::uint8_t FractalChromaticPitch::post_delay_voice_mask(
    const FractalChromaticPitchParameters& parameters,
    std::size_t active_voices) const noexcept {
    const std::size_t bounded_voices =
        std::min(active_voices, parameters.voices.size());
    std::uint8_t mask = 0U;
    for (std::size_t voice = 0U; voice < bounded_voices; ++voice) {
        const auto& voice_parameters = parameters.voices[voice];
        const bool has_delay = voice_parameters.delay_ms > 0.0F ||
                               voice_parameters.delay_tempo_beats > 0.0F;
        if (reserve_post_delay_storage_ || has_delay) {
            mask = static_cast<std::uint8_t>(mask | (1U << voice));
        }
    }
    return mask;
}

void FractalChromaticPitch::set_parameters(
    FractalChromaticPitchParameters parameters) noexcept {
    parameters = sanitize(parameters);
    const float previous_dry_gain = dry_gain_for(parameters_);
    const bool previous_kill_dry = parameters_.kill_dry;
    const std::size_t required_voices = std::max<std::size_t>(
        reserved_voice_count_, voice_count_for_mode(parameters.mode));
    const auto maximum_delay_frames = static_cast<std::size_t>(
        std::ceil(sample_rate_ * kMaxDelayMs / 1000.0F)) + 2U;
    if (!ensure_post_delay_storage(
            maximum_delay_frames,
            post_delay_voice_mask(parameters, required_voices)) ||
        !ensure_pitch_shifters(required_voices, parameters.profile)) {
        return;
    }
    reserved_voice_count_ = static_cast<std::uint8_t>(required_voices);
    const bool reset_pitch = parameters.mode != parameters_.mode;
    for (std::size_t voice = 0; voice < voice_state_.size(); ++voice) {
        if ((reset_pitch || parameters.voices[voice].enabled !=
                               parameters_.voices[voice].enabled) &&
            pitch_shifters_[voice]) {
            pitch_shifters_[voice]->reset();
        }
    }
    parameters_ = sanitize(parameters);
    input_gain_ = db_to_linear(parameters_.input_gain_db);
    const float requested_block_level = db_to_linear(parameters_.block_level_db);
    if (requested_block_level != block_level_target_) {
        block_level_target_ = requested_block_level;
        block_level_ramp_remaining_ = std::max<std::uint32_t>(
            1U, static_cast<std::uint32_t>(std::lround(
                    sample_rate_ * kBlockLevelRampMilliseconds / 1000.0F)));
    }
    update_output_balance_gains();
    const std::uint32_t mix_ramp_frames = voice_mix_ramp_frames(sample_rate_);
    for (std::size_t voice = 0U; voice < voice_state_.size(); ++voice) {
        if (pitch_shifters_[voice]) {
            pitch_shifters_[voice]->set_mix_smoothed(
                parameters_.voices[voice].mix, mix_ramp_frames);
        }
    }
    update_dry_gain_target(previous_dry_gain, previous_kill_dry);
    update_wet_filter_coefficients();
    rebuild_voice_states();
}

bool FractalChromaticPitch::can_rebuild_voice_states_realtime(
    const FractalChromaticPitchParameters& parameters) const noexcept {
    for (const auto& shifter : pitch_shifters_) {
        if (shifter && shifter->profile() != parameters.profile) return false;
    }
    const std::size_t active_voices = parameters.mode ==
                                              FractalChromaticPitchMode::Dual
                                          ? 2U
                                          : 4U;
    for (std::size_t voice = 0U; voice < active_voices; ++voice) {
        if (!pitch_shifters_[voice] ||
            pitch_shifters_[voice]->profile() != parameters.profile) {
            return false;
        }
    }
    for (std::size_t voice = 0; voice < parameters.voices.size(); ++voice) {
        const auto& requested = parameters.voices[voice];
        if (voice >= active_voices || !requested.enabled) continue;
        const float delay_ms = requested.delay_tempo_beats > 0.0F
            ? 60000.0F * requested.delay_tempo_beats /
                  parameters.lfo_tempo_bpm
            : requested.delay_ms;
        const float bounded_ms = std::clamp(
            delay_ms * parameters.master_delay_scale,
            kMinDelayMs, kMaxDelayMs);
        if (bounded_ms <= 0.0F) continue;
        const std::size_t required_frames = static_cast<std::size_t>(
            std::ceil(sample_rate_ * bounded_ms / 1000.0F)) + 2U;
        if (voice >= post_delay_history_.size() ||
            post_delay_history_[voice].size() < required_frames) {
            return false;
        }
    }
    return true;
}

void FractalChromaticPitch::rebuild_voice_state_realtime(
    std::size_t index) noexcept {
    if (index >= voice_state_.size()) return;
    const auto& parameters = parameters_.voices[index];
    auto& state = voice_state_[index];
    if (pitch_shifters_[index]) {
        pitch_shifters_[index]->set_mix_smoothed(
            parameters.mix, voice_mix_ramp_frames(sample_rate_));
        pitch_shifters_[index]->set_formant_controls(
            parameters_.formant_correction_enabled,
            parameters_.formant_correction_enabled
                ? parameters_.formant_shift_semitones
                : 0.0F);
    }
    update_voice_pitch(index, 0.0F);
    const float delay_ms = parameters.delay_tempo_beats > 0.0F
        ? 60000.0F * parameters.delay_tempo_beats /
              parameters_.lfo_tempo_bpm
        : parameters.delay_ms;
    const float delay_frames = sample_rate_ * std::clamp(
        delay_ms * parameters_.master_delay_scale,
        kMinDelayMs, kMaxDelayMs) / 1000.0F;
    state.post_delay_frames = delay_frames;
    state.level = db_to_linear(parameters.level_db);
    const float pan_percent = std::clamp(
        parameters.pan_percent * parameters_.master_pan_scale,
        -100.0F, 100.0F);
    const float pan = (pan_percent + 100.0F) * 0.005F;
    state.pan_left = std::cos(pan * kPi * 0.5F);
    state.pan_right = std::sin(pan * kPi * 0.5F);
    state.enabled = parameters.enabled;
}

bool FractalChromaticPitch::set_parameters_realtime(
    FractalChromaticPitchParameters parameters) noexcept {
    parameters = sanitize(parameters);
    if (!can_rebuild_voice_states_realtime(parameters)) return false;
    const float previous_dry_gain = dry_gain_for(parameters_);
    const bool previous_kill_dry = parameters_.kill_dry;
    // A mode switch keeps the common voices running through the STFT window.
    // Inactive voices must not replay stale pitch or delay data when recalled.
    const auto before = voice_count_for_mode(parameters_.mode);
    const auto after = voice_count_for_mode(parameters.mode);
    for (std::size_t voice = 0; voice < voice_state_.size(); ++voice) {
        const bool was_active = voice < before && parameters_.voices[voice].enabled;
        const bool active = voice < after && parameters.voices[voice].enabled;
        if (active == was_active) continue;
        if (pitch_shifters_[voice]) pitch_shifters_[voice]->reset();
        voice_state_[voice].post_delay_write_frame = 0U;
        voice_state_[voice].post_delay_valid_frames = 0U;
        if (voice < feedback_last_.size()) feedback_last_[voice] = 0.0F;
    }
    parameters_ = parameters;
    input_gain_ = db_to_linear(parameters_.input_gain_db);
    const float requested_block_level = db_to_linear(parameters_.block_level_db);
    if (requested_block_level != block_level_target_) {
        block_level_target_ = requested_block_level;
        block_level_ramp_remaining_ = std::max<std::uint32_t>(
            1U, static_cast<std::uint32_t>(std::lround(
                    sample_rate_ * kBlockLevelRampMilliseconds / 1000.0F)));
    }
    update_output_balance_gains();
    update_dry_gain_target(previous_dry_gain, previous_kill_dry);
    update_wet_filter_coefficients();
    for (std::size_t voice = 0; voice < voice_state_.size(); ++voice) {
        rebuild_voice_state_realtime(voice);
    }
    master_level_ = db_to_linear(parameters_.master_level_db);
    update_lfo_rate();
    return true;
}

bool FractalChromaticPitch::set_voice_pitch_realtime(
    std::size_t voice, float shift_semitones) noexcept {
    if (voice >= voice_state_.size() || !pitch_shifters_[voice] ||
        !std::isfinite(shift_semitones)) {
        return false;
    }
    auto& parameters = parameters_.voices[voice];
    parameters.shift_semitones = std::clamp(
        shift_semitones, kMinShift, kMaxShift);
    update_voice_pitch(voice, 0.0F);
    return true;
}

bool FractalChromaticPitch::set_voice_enabled_realtime(
    std::size_t voice, bool enabled) noexcept {
    if (voice >= voice_state_.size() || !pitch_shifters_[voice]) return false;
    if (parameters_.voices[voice].enabled != enabled && pitch_shifters_[voice]) {
        pitch_shifters_[voice]->reset();
    }
    parameters_.voices[voice].enabled = enabled;
    voice_state_[voice].enabled = enabled;
    return true;
}

bool FractalChromaticPitch::set_voice_formant_controls_realtime(
    std::size_t voice, bool correction_enabled,
    float formant_shift_semitones) noexcept {
    if (voice >= pitch_shifters_.size() || !pitch_shifters_[voice] ||
        !std::isfinite(formant_shift_semitones)) {
        return false;
    }
    pitch_shifters_[voice]->set_formant_controls(
        correction_enabled, formant_shift_semitones);
    return true;
}

FractalChromaticPitchParameters FractalChromaticPitch::sanitize(
    FractalChromaticPitchParameters parameters) noexcept {
    switch (parameters.profile) {
    case PolyPitchShifterProfile::EcoV1:
    case PolyPitchShifterProfile::BalancedV1:
    case PolyPitchShifterProfile::HighQualityV1:
        break;
    default:
        parameters.profile = PolyPitchShifterProfile::BalancedV1;
        break;
    }
    if (parameters.mode != FractalChromaticPitchMode::Dual &&
        parameters.mode != FractalChromaticPitchMode::Quad &&
        parameters.mode != FractalChromaticPitchMode::QuadDelay) {
        parameters.mode = FractalChromaticPitchMode::Dual;
    }
    if (parameters.bypass_mode != FractalChromaticPitchBypassMode::Thru &&
        parameters.bypass_mode !=
            FractalChromaticPitchBypassMode::MuteFxIn) {
        parameters.bypass_mode = FractalChromaticPitchBypassMode::Thru;
    }
    for (auto& voice : parameters.voices) {
        voice.shift_semitones = clamp_finite(voice.shift_semitones, 0.0F,
                                             kMinShift, kMaxShift);
        voice.detune_cents = clamp_finite(voice.detune_cents, 0.0F,
                                          kMinDetune, kMaxDetune);
        voice.delay_ms = clamp_finite(voice.delay_ms, 0.0F,
                                      kMinDelayMs, kMaxDelayMs);
        voice.level_db = clamp_finite(voice.level_db, 0.0F,
                                      kMinLevelDb, kMaxLevelDb);
        voice.pan_percent = clamp_finite(voice.pan_percent, 0.0F,
                                         -100.0F, 100.0F);
        voice.feedback = clamp_finite(voice.feedback, 0.0F, 0.0F, 0.9F);
        voice.delay_tempo_beats = clamp_finite(
            voice.delay_tempo_beats, 0.0F, 0.0F, 16.0F);
        voice.mix = clamp_finite(voice.mix, 1.0F, 0.0F, 1.0F);
    }
    parameters.mix = clamp_finite(parameters.mix, 0.35F, kMinMix, kMaxMix);
    parameters.global_mix_offset_percentage_points = clamp_finite(
        parameters.global_mix_offset_percentage_points, 0.0F,
        kMinGlobalMixOffsetPercentagePoints,
        kMaxGlobalMixOffsetPercentagePoints);
    parameters.input_gain_db = clamp_finite(
        parameters.input_gain_db, 0.0F, kMinInputGainDb, kMaxInputGainDb);
    parameters.master_level_db = clamp_finite(parameters.master_level_db, 0.0F,
                                              kMinLevelDb, kMaxLevelDb);
    parameters.balance_percent = clamp_finite(
        parameters.balance_percent, 0.0F, -100.0F, 100.0F);
    parameters.block_level_db = clamp_finite(
        parameters.block_level_db, 0.0F, kMinBlockLevelDb, kMaxBlockLevelDb);
    parameters.master_pan_scale = clamp_finite(
        parameters.master_pan_scale, 1.0F, -2.0F, 2.0F);
    parameters.master_feedback_scale = clamp_finite(
        parameters.master_feedback_scale, 1.0F, 0.0F, 2.0F);
    parameters.master_pitch_scale = clamp_finite(
        parameters.master_pitch_scale, 1.0F, -2.0F, 2.0F);
    parameters.master_delay_scale = clamp_finite(
        parameters.master_delay_scale, 1.0F, 0.0F, 2.0F);
    parameters.lfo_rate_hz = clamp_finite(parameters.lfo_rate_hz, 0.5F,
                                          0.05F, 10.0F);
    parameters.lfo_tempo_bpm = clamp_finite(parameters.lfo_tempo_bpm, 120.0F,
                                             20.0F, 300.0F);
    parameters.lfo_tempo_beats = clamp_finite(parameters.lfo_tempo_beats, 0.0F,
                                              0.0F, 16.0F);
    parameters.lfo_depth_cents = clamp_finite(parameters.lfo_depth_cents, 0.0F,
                                              0.0F, 50.0F);
    parameters.low_cut_hz = clamp_finite(parameters.low_cut_hz, 0.0F,
                                         kMinWetCutHz, kMaxWetCutHz);
    parameters.high_cut_hz = clamp_finite(parameters.high_cut_hz, 0.0F,
                                          kMinWetCutHz, kMaxWetCutHz);
    parameters.formant_shift_semitones = clamp_finite(
        parameters.formant_shift_semitones, 0.0F, -12.0F, 12.0F);
    return parameters;
}

std::size_t FractalChromaticPitch::memory_bytes() const noexcept {
    std::size_t bytes = sizeof(*this);
    for (const auto& shifter : pitch_shifters_) {
        if (shifter) bytes += shifter->memory_bytes();
    }
    for (const auto& line : post_delay_history_) {
        bytes += line.capacity() * sizeof(float);
    }
    return bytes;
}

void FractalChromaticPitch::rebuild_voice_states() noexcept {
    wet_low_cut_state_.fill(0.0F);
    wet_high_cut_state_.fill(0.0F);
    for (std::size_t index = 0; index < voice_state_.size(); ++index) {
        const auto& parameters = parameters_.voices[index];
        auto& state = voice_state_[index];
        const float tempo_delay_ms = parameters.delay_tempo_beats > 0.0F
            ? 60000.0F * parameters.delay_tempo_beats /
                  parameters_.lfo_tempo_bpm
            : parameters.delay_ms;
        const float delay_ms = std::clamp(
            tempo_delay_ms * parameters_.master_delay_scale,
            kMinDelayMs, kMaxDelayMs);
        const float delay_frames = sample_rate_ * delay_ms / 1000.0F;
        state.post_delay_frames = delay_frames;
        state.level = db_to_linear(parameters.level_db);
        const float pan_percent = std::clamp(
            parameters.pan_percent * parameters_.master_pan_scale,
            -100.0F, 100.0F);
        const float pan = (pan_percent + 100.0F) * 0.005F;
        state.pan_left = std::cos(pan * kPi * 0.5F);
        state.pan_right = std::sin(pan * kPi * 0.5F);
        state.enabled = parameters.enabled;
        if (pitch_shifters_[index]) {
            pitch_shifters_[index]->reset();
            pitch_shifters_[index]->set_formant_controls(
                parameters_.formant_correction_enabled,
                parameters_.formant_correction_enabled
                    ? parameters_.formant_shift_semitones
                    : 0.0F);
        }
        state.post_delay_write_frame = 0U;
        state.post_delay_valid_frames = 0U;
    }
    master_level_ = db_to_linear(parameters_.master_level_db);
    feedback_last_.fill(0.0F);
    update_lfo_rate();
    for (std::size_t index = 0; index < voice_state_.size(); ++index) {
        update_voice_pitch(index, 0.0F);
    }
}

void FractalChromaticPitch::update_wet_filter_coefficients() noexcept {
    wet_low_cut_alpha_ = one_pole_lowpass_alpha(
        parameters_.low_cut_hz, sample_rate_);
    wet_high_cut_alpha_ = one_pole_lowpass_alpha(
        parameters_.high_cut_hz, sample_rate_);
}

void FractalChromaticPitch::update_output_balance_gains() noexcept {
    const float balance = parameters_.balance_percent * 0.01F;
    output_balance_left_gain_ = balance > 0.0F ? 1.0F - balance : 1.0F;
    output_balance_right_gain_ = balance < 0.0F ? 1.0F + balance : 1.0F;
}

void FractalChromaticPitch::update_dry_gain_target(
    float previous_target, bool previous_kill_dry) noexcept {
    const float target = dry_gain_for(parameters_);
    if (target == previous_target) return;
    if (!previous_kill_dry && !parameters_.kill_dry) {
        // Preserve the existing immediate Mix-slider behavior. Only the new
        // Kill Dry switch needs a de-click transition.
        dry_gain_ = target;
        dry_gain_ramp_remaining_ = 0U;
        return;
    }
    dry_gain_ramp_remaining_ = static_cast<std::uint32_t>(std::max(
        1L, std::lround(sample_rate_ * kDryGainRampMilliseconds / 1000.0F)));
}

float FractalChromaticPitch::filter_wet_sample(
    float input, std::size_t channel, bool low_cut_enabled,
    bool high_cut_enabled) noexcept {
    if (channel >= wet_low_cut_state_.size()) return safe_signal(input);
    float output = input;
    if (low_cut_enabled) {
        float& state = wet_low_cut_state_[channel];
        state += wet_low_cut_alpha_ * (input - state);
        output = input - state;
    } else {
        wet_low_cut_state_[channel] = input;
    }
    if (high_cut_enabled) {
        float& state = wet_high_cut_state_[channel];
        state += wet_high_cut_alpha_ * (output - state);
        output = state;
    } else {
        wet_high_cut_state_[channel] = output;
    }
    return safe_signal(output);
}

float FractalChromaticPitch::process_voice_delay(
    std::size_t voice, float input) noexcept {
    auto& state = voice_state_[voice];
    auto& line = post_delay_history_[voice];
    if (line.size() < 3U) {
        return input;
    }

    if (state.post_delay_frames <= 0.0F) {
        return input;
    }

    const float delay = std::clamp(
        state.post_delay_frames, 1.0F,
        static_cast<float>(line.size() - 2U));
    const float write_position = static_cast<float>(state.post_delay_write_frame);
    float read_position = write_position - delay;
    if (read_position < 0.0F) {
        read_position += static_cast<float>(line.size());
    }
    float delayed = 0.0F;
    if (state.post_delay_valid_frames >=
        static_cast<std::size_t>(std::ceil(delay))) {
        const auto first_index = static_cast<std::size_t>(read_position);
        const auto second_index = first_index + 1U == line.size()
            ? 0U
            : first_index + 1U;
        const float fraction = read_position - static_cast<float>(first_index);
        delayed = line[first_index] +
            fraction * (line[second_index] - line[first_index]);
    }
    const float feedback = parameters_.mode ==
                                   FractalChromaticPitchMode::QuadDelay
                               ? std::clamp(
                                     parameters_.voices[voice].feedback *
                                         parameters_.master_feedback_scale,
                                     0.0F, 0.9F)
                               : 0.0F;
    line[state.post_delay_write_frame] = safe_signal(input + delayed * feedback);
    if (++state.post_delay_write_frame == line.size()) {
        state.post_delay_write_frame = 0U;
    }
    state.post_delay_valid_frames = std::min(
        state.post_delay_valid_frames + 1U, line.size());
    return safe_signal(delayed);
}

void FractalChromaticPitch::update_lfo_rate() noexcept {
    float rate_hz = parameters_.lfo_rate_hz;
    if (parameters_.lfo_tempo_beats > 0.0F) {
        rate_hz = parameters_.lfo_tempo_bpm /
                  (60.0F * parameters_.lfo_tempo_beats);
    }
    rate_hz = std::clamp(rate_hz, 0.0F, kMaximumLfoRateHz);
    const float angle = 2.0F * kPi * rate_hz / sample_rate_;
    lfo_step_sine_ = std::sin(angle);
    lfo_step_cosine_ = std::cos(angle);
    lfo_sine_ = 0.0F;
    lfo_cosine_ = 1.0F;
    lfo_normalize_counter_ = 0U;
    pitch_update_counter_ = 0U;
}

void FractalChromaticPitch::update_voice_pitch(
    std::size_t voice, float lfo_cents) noexcept {
    if (voice >= voice_state_.size() || !pitch_shifters_[voice]) return;
    const auto& parameters = parameters_.voices[voice];
    const float shift = std::clamp(
        parameters.shift_semitones * parameters_.master_pitch_scale,
        kMinShift, kMaxShift);
    const float semitones = shift +
        (parameters.detune_cents + lfo_cents) * 0.01F;
    pitch_shifters_[voice]->set_pitch_semitones(semitones);
}

void FractalChromaticPitch::process(std::span<float> interleaved,
                                    std::uint16_t channels) noexcept {
    process_impl(interleaved, channels, false);
}

void FractalChromaticPitch::process_bypassed(
    std::span<float> interleaved, std::uint16_t channels) noexcept {
    if (parameters_.bypass_mode ==
        FractalChromaticPitchBypassMode::Thru) {
        return;
    }
    process_impl(interleaved, channels, true);
}

void FractalChromaticPitch::process_impl(
    std::span<float> interleaved, std::uint16_t channels,
    bool mute_pitch_input) noexcept {
    if (channels == 0U || channels > 2U || interleaved.size() < channels) {
        return;
    }
    const std::size_t active_voices = parameters_.mode ==
                                              FractalChromaticPitchMode::Dual
                                          ? 2U
                                          : 4U;
    for (std::size_t voice = 0U; voice < active_voices; ++voice) {
        if (!pitch_shifters_[voice]) return;
    }
    const float mix = effective_mix_for(parameters_);
    const float input_gain = input_gain_;
    const bool input_gain_enabled = input_gain != 1.0F;
    const bool output_balance_enabled = parameters_.balance_percent != 0.0F;
    const bool block_level_enabled = block_level_current_ != 1.0F ||
                                     block_level_target_ != 1.0F ||
                                     block_level_ramp_remaining_ > 0U;
    float block_level = block_level_current_;
    std::uint32_t block_level_ramp_remaining =
        block_level_ramp_remaining_;
    const float target_dry_gain = dry_gain_for(parameters_);
    float dry_gain = dry_gain_;
    std::uint32_t dry_gain_ramp_remaining = dry_gain_ramp_remaining_;
    const bool low_cut_enabled = parameters_.low_cut_hz > 0.0F;
    const bool high_cut_enabled = parameters_.high_cut_hz > 0.0F;
    const bool stereo_input = parameters_.stereo_input && channels == 2U;
    for (std::size_t offset = 0; offset + channels <= interleaved.size();
         offset += channels) {
        if (dry_gain_ramp_remaining > 0U) {
            dry_gain += (target_dry_gain - dry_gain) /
                        static_cast<float>(dry_gain_ramp_remaining);
            --dry_gain_ramp_remaining;
        } else {
            dry_gain = target_dry_gain;
        }
        const float dry_left = safe_signal(interleaved[offset]);
        const float dry_right = channels == 2U
                                    ? safe_signal(interleaved[offset + 1U])
                                    : dry_left;
        float source_left = dry_left;
        float source_right = dry_right;
        if (!stereo_input && channels == 2U) {
            source_left = source_right = 0.5F * (dry_left + dry_right);
        }
        float effect_source_left = mute_pitch_input ? 0.0F : source_left;
        float effect_source_right = mute_pitch_input ? 0.0F : source_right;
        if (input_gain_enabled) {
            effect_source_left = safe_signal(effect_source_left * input_gain);
            effect_source_right = safe_signal(effect_source_right * input_gain);
        }
        float feedback_input_left = 0.0F;
        float feedback_input_right = 0.0F;
        if (parameters_.mode == FractalChromaticPitchMode::Dual) {
            const float feedback_one = std::clamp(
                parameters_.voices[0].feedback *
                    parameters_.master_feedback_scale,
                0.0F, 0.9F);
            const float feedback_two = std::clamp(
                parameters_.voices[1].feedback *
                    parameters_.master_feedback_scale,
                0.0F, 0.9F);
            feedback_input_left = feedback_last_[1] * feedback_two;
            feedback_input_right = feedback_last_[0] * feedback_one;
        }

        float wet_left = 0.0F;
        float wet_right = 0.0F;
        float wet_mono = 0.0F;
        std::array<float, 2> dual_voice_outputs{};
        const float lfo_offsets[4] = {
            lfo_sine_ * parameters_.lfo_depth_cents,
            lfo_cosine_ * parameters_.lfo_depth_cents,
            -lfo_sine_ * parameters_.lfo_depth_cents,
            -lfo_cosine_ * parameters_.lfo_depth_cents,
        };
        if (pitch_update_counter_ == 0U) {
            for (std::size_t voice = 0; voice < active_voices; ++voice) {
                if (voice_state_[voice].enabled) {
                    update_voice_pitch(voice, lfo_offsets[voice]);
                }
            }
        }
        for (std::size_t voice = 0; voice < active_voices; ++voice) {
            const auto& voice_parameters = parameters_.voices[voice];
            if (!voice_parameters.enabled) {
                continue;
            }
            std::size_t source_channel = 0U;
            if (parameters_.mode == FractalChromaticPitchMode::Dual) {
                // Dual voices keep separate histories even for a mono-summed
                // input so each cross-fed return reaches the other shifter.
                source_channel = voice;
            } else if (stereo_input) {
                source_channel = voice % 2U;
            }
            float voice_input = source_channel == 0U
                                    ? effect_source_left
                                    : effect_source_right;
            if (parameters_.mode == FractalChromaticPitchMode::Dual) {
                voice_input += voice == 0U ? feedback_input_left
                                           : feedback_input_right;
            }
            std::array<float, 1> pitch_sample{safe_signal(voice_input)};
            pitch_shifters_[voice]->process(pitch_sample, 1U);
            float raw_shifted = safe_signal(pitch_sample[0]);
            raw_shifted = process_voice_delay(voice, raw_shifted);
            if (voice < dual_voice_outputs.size()) {
                // Dual feedback taps follow each voice's delay but remain
                // before voice/master output gain. The return is cross-fed to
                // the other shifter on the next frame.
                dual_voice_outputs[voice] = raw_shifted;
            }
            const float shifted = safe_signal(raw_shifted *
                                              voice_state_[voice].level *
                                              master_level_);
            if (channels == 1U) {
                wet_mono += shifted * 0.5F *
                            (voice_state_[voice].pan_left +
                             voice_state_[voice].pan_right);
            } else {
                wet_left += shifted * voice_state_[voice].pan_left;
                wet_right += shifted * voice_state_[voice].pan_right;
            }
        }

        if (parameters_.mode == FractalChromaticPitchMode::Dual) {
            feedback_last_ = dual_voice_outputs;
        } else {
            feedback_last_.fill(0.0F);
        }

        const float next_sine = lfo_sine_ * lfo_step_cosine_ +
                                lfo_cosine_ * lfo_step_sine_;
        const float next_cosine = lfo_cosine_ * lfo_step_cosine_ -
                                  lfo_sine_ * lfo_step_sine_;
        lfo_sine_ = next_sine;
        lfo_cosine_ = next_cosine;
        if (++lfo_normalize_counter_ == 2048U) {
            const float magnitude = std::sqrt(lfo_sine_ * lfo_sine_ +
                                              lfo_cosine_ * lfo_cosine_);
            if (magnitude > 0.0F) {
                lfo_sine_ /= magnitude;
                lfo_cosine_ /= magnitude;
            }
            lfo_normalize_counter_ = 0U;
        }
        if (++pitch_update_counter_ == kPitchUpdateFrames) {
            pitch_update_counter_ = 0U;
        }
        if (channels == 1U) {
            wet_mono = filter_wet_sample(
                wet_mono, 0U, low_cut_enabled, high_cut_enabled);
            float output = dry_left * dry_gain + wet_mono * mix;
            if (block_level_enabled) {
                if (block_level_ramp_remaining > 0U) {
                    block_level += (block_level_target_ - block_level) /
                                   static_cast<float>(block_level_ramp_remaining);
                    --block_level_ramp_remaining;
                }
                output *= block_level;
            }
            interleaved[offset] = safe_signal(output);
        } else {
            wet_left = filter_wet_sample(
                wet_left, 0U, low_cut_enabled, high_cut_enabled);
            wet_right = filter_wet_sample(
                wet_right, 1U, low_cut_enabled, high_cut_enabled);
            float output_left = dry_left * dry_gain + wet_left * mix;
            float output_right = dry_right * dry_gain + wet_right * mix;
            if (output_balance_enabled) {
                output_left *= output_balance_left_gain_;
                output_right *= output_balance_right_gain_;
            }
            if (block_level_enabled) {
                if (block_level_ramp_remaining > 0U) {
                    block_level += (block_level_target_ - block_level) /
                                   static_cast<float>(block_level_ramp_remaining);
                    --block_level_ramp_remaining;
                }
                output_left *= block_level;
                output_right *= block_level;
            }
            interleaved[offset] = safe_signal(output_left);
            interleaved[offset + 1U] = safe_signal(output_right);
        }
    }
    dry_gain_ = dry_gain;
    dry_gain_ramp_remaining_ = dry_gain_ramp_remaining;
    block_level_current_ = block_level;
    block_level_ramp_remaining_ = block_level_ramp_remaining;
}

void FractalChromaticPitch::reset() noexcept {
    for (auto& shifter : pitch_shifters_) {
        if (shifter) shifter->reset();
    }
    for (auto& state : voice_state_) {
        state.post_delay_write_frame = 0U;
        state.post_delay_valid_frames = 0U;
    }
    feedback_last_.fill(0.0F);
    wet_low_cut_state_.fill(0.0F);
    wet_high_cut_state_.fill(0.0F);
    block_level_current_ = block_level_target_;
    block_level_ramp_remaining_ = 0U;
    dry_gain_ = dry_gain_for(parameters_);
    dry_gain_ramp_remaining_ = 0U;
    lfo_sine_ = 0.0F;
    lfo_cosine_ = 1.0F;
    lfo_normalize_counter_ = 0U;
    pitch_update_counter_ = 0U;
}

} // namespace tabletfx
