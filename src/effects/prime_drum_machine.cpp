#include "tabletfx/effects/prime_drum_machine.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace tabletfx::effects {

DrumMachine::DrumMachine(float sample_rate, std::uint16_t channels,
                         DrumMachineParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate) {
        throw std::invalid_argument("Drum Machine sample rate is unsupported");
    }
    if (channels_ == 0U || channels_ > 2U) {
        throw std::invalid_argument("Drum Machine supports mono or stereo");
    }
    kick_.random_state = 0xA341316CU;
    snare_.random_state = 0xC8013EA4U;
    hat_.random_state = 0xAD90777DU;
    tom_.random_state = 0x7E95761EU;
    crash_.random_state = 0x9E3779B9U;
    accent_voice_.random_state = 0xD1B54A35U;
    configure(parameters);
    reset();
}

void DrumMachine::configure(DrumMachineParameters parameters) noexcept {
    const DrumMachineStyle previous_style = parameters_.style;
    const bool auto_fill_configuration_changed =
        parameters.auto_fill != parameters_.auto_fill ||
        parameters.auto_fill_rate_bars != parameters_.auto_fill_rate_bars;
    parameters.tempo_bpm = bounded(parameters.tempo_bpm,
                                   parameters_.tempo_bpm, 40.0, 300.0);
    parameters.mix = bounded(parameters.mix, parameters_.mix, 0.0F, 1.0F);
    parameters.volume = bounded(parameters.volume, parameters_.volume,
                                 0.0F, 1.0F);
    parameters.intensity = bounded(parameters.intensity,
                                    parameters_.intensity, 0.0F, 1.0F);
    parameters.groove = bounded(parameters.groove, parameters_.groove,
                                0.0F, 1.0F);
    parameters.kick_mix = bounded(parameters.kick_mix,
                                   parameters_.kick_mix, 0.0F, 1.0F);
    parameters.snare_mix = bounded(parameters.snare_mix,
                                    parameters_.snare_mix, 0.0F, 1.0F);
    parameters.cymbal_mix = bounded(parameters.cymbal_mix,
                                    parameters_.cymbal_mix, 0.0F, 1.0F);
    parameters.tom_mix = bounded(parameters.tom_mix,
                                 parameters_.tom_mix, 0.0F, 1.0F);
    parameters.eq_db = bounded(parameters.eq_db, parameters_.eq_db,
                                -12.0F, 12.0F);
    parameters.timbre = bounded(parameters.timbre, parameters_.timbre,
                                0.0F, 1.0F);
    parameters.tuning_semitones = bounded(
        parameters.tuning_semitones, parameters_.tuning_semitones,
        -12.0F, 12.0F);
    parameters.reverb = bounded(parameters.reverb, parameters_.reverb,
                                 0.0F, 1.0F);
    parameters.drive = bounded(parameters.drive, parameters_.drive,
                               0.0F, 1.0F);
    parameters.accent_volume = bounded(parameters.accent_volume,
                                       parameters_.accent_volume, 0.0F, 1.0F);
    parameters.length_bars = std::clamp<std::uint8_t>(
        parameters.length_bars, static_cast<std::uint8_t>(1U),
        static_cast<std::uint8_t>(4U));
    parameters.auto_fill_rate_bars = std::clamp<std::uint8_t>(
        parameters.auto_fill_rate_bars, static_cast<std::uint8_t>(1U),
        static_cast<std::uint8_t>(16U));
    if (!valid_style(parameters.style)) {
        parameters.style = parameters_.style;
    }
    if (static_cast<std::uint8_t>(parameters.accent_select) >
        static_cast<std::uint8_t>(DrumMachineAccent::crash)) {
        parameters.accent_select = parameters_.accent_select;
    }
    if (static_cast<std::uint8_t>(parameters.fill_select) >
        static_cast<std::uint8_t>(DrumMachineFillSelect::fixed)) {
        parameters.fill_select = parameters_.fill_select;
    }
    if (static_cast<std::uint8_t>(parameters.next_pattern_mode) >
        static_cast<std::uint8_t>(DrumMachineNextPatternMode::fill_hold)) {
        parameters.next_pattern_mode = parameters_.next_pattern_mode;
    }
    parameters.fill_enabled_mask &= 0x0FU;
    parameters.fixed_fill_index = std::min<std::uint8_t>(
        parameters.fixed_fill_index, 3U);
    if (parameters.auto_tempo && parameters.style != previous_style) {
        parameters.tempo_bpm = project_tempo_for_style(parameters.style);
    }
    parameters_ = parameters;
    if (auto_fill_configuration_changed || !parameters_.auto_fill) {
        bars_since_auto_fill_ = 0U;
    }

    const double frames_per_step = static_cast<double>(sample_rate_) * 60.0 /
                                  (parameters_.tempo_bpm * 4.0);
    step_phase_increment_ = 1.0 / frames_per_step;
    tuning_ratio_ = std::pow(2.0F, parameters_.tuning_semitones / 12.0F);
    high_shelf_gain_ = std::pow(10.0F, parameters_.eq_db / 20.0F);
    const float cutoff_hz = 350.0F + parameters_.timbre * 7'500.0F;
    tone_coefficient_ = 1.0F - std::exp(-kTwoPi * cutoff_hz / sample_rate_);

    const auto phase_increment = [this](const float frequency_hz) {
        return kTwoPi * frequency_hz * tuning_ratio_ / sample_rate_;
    };
    kick_.phase_increment = phase_increment(44.0F + parameters_.timbre * 22.0F);
    snare_.phase_increment = phase_increment(150.0F + parameters_.timbre * 90.0F);
    tom_.phase_increment = phase_increment(90.0F + parameters_.timbre * 90.0F);
    switch (parameters_.accent_select) {
        case DrumMachineAccent::kick:
            accent_voice_.phase_increment =
                phase_increment(44.0F + parameters_.timbre * 22.0F);
            break;
        case DrumMachineAccent::snare:
            accent_voice_.phase_increment =
                phase_increment(150.0F + parameters_.timbre * 90.0F);
            break;
        case DrumMachineAccent::hi_hat:
        case DrumMachineAccent::crash:
            accent_voice_.phase_increment = 0.0F;
            break;
        case DrumMachineAccent::tom:
            accent_voice_.phase_increment =
                phase_increment(90.0F + parameters_.timbre * 90.0F);
            break;
    }

    decay_kick_ = std::exp(-1.0F / (sample_rate_ * 0.16F));
    decay_snare_ = std::exp(-1.0F / (sample_rate_ * 0.20F));
    decay_hat_ = std::exp(-1.0F / (sample_rate_ * 0.12F));
    decay_tom_ = std::exp(-1.0F / (sample_rate_ * 0.24F));
    decay_crash_ = std::exp(-1.0F / (sample_rate_ * 0.85F));

    const std::array<float, 4U> delay_ms{17.3F, 21.7F, 25.1F, 29.9F};
    for (std::size_t line = 0U; line < reverb_delays_.size(); ++line) {
        const auto requested = static_cast<std::size_t>(std::lround(
            sample_rate_ * delay_ms[line] * 0.001F));
        reverb_delays_[line] = std::clamp<std::size_t>(
            requested, 1U, kReverbLineLength - 1U);
    }
}

bool DrumMachine::set_sample_rate(const float sample_rate) noexcept {
    if (!std::isfinite(sample_rate) || sample_rate < kMinimumSampleRate ||
        sample_rate > kMaximumSampleRate) {
        return false;
    }
    sample_rate_ = sample_rate;
    configure(parameters_);
    return true;
}

void DrumMachine::reset() noexcept {
    step_phase_ = 0.0;
    current_step_ = 0U;
    current_bar_ = 0U;
    bars_since_auto_fill_ = 0U;
    started_ = false;
    count_in_active_ = false;
    accent_pending_ = false;
    accent_beat_boundary_ = false;
    accent_releasing_ = false;
    accent_release_remaining_frames_ = 0U;
    accent_release_total_frames_ = 0U;
    fill_pending_ = false;
    next_pattern_pressed_ = false;
    next_pattern_fill_pending_ = false;
    next_pattern_fill_selected_ = false;
    next_pattern_fill_completed_ = false;
    next_pattern_action_pending_ = false;
    bridge_transition_active_ = false;
    bridge_transition_release_pending_ = false;
    outro_requested_ = false;
    outro_active_ = false;
    selected_fill_index_ = parameters_.fixed_fill_index;
    round_robin_next_fill_ = 0U;
    fill_random_state_ = 0x6D2B79F5U;
    swing_hat_delay_frames_ = 0U;
    swing_hat_amplitude_ = 0.0F;
    kick_.envelope = 0.0F;
    snare_.envelope = 0.0F;
    hat_.envelope = 0.0F;
    tom_.envelope = 0.0F;
    crash_.envelope = 0.0F;
    accent_voice_.envelope = 0.0F;
    kick_.phase = snare_.phase = tom_.phase = 0.0F;
    kick_.random_state = 0xA341316CU;
    snare_.random_state = 0xC8013EA4U;
    hat_.random_state = 0xAD90777DU;
    tom_.random_state = 0x7E95761EU;
    crash_.random_state = 0x9E3779B9U;
    accent_voice_.random_state = 0xD1B54A35U;
    kick_.previous_noise = kick_.highpass_state = 0.0F;
    snare_.previous_noise = snare_.highpass_state = 0.0F;
    hat_.previous_noise = hat_.highpass_state = 0.0F;
    tom_.previous_noise = tom_.highpass_state = 0.0F;
    crash_.previous_noise = crash_.highpass_state = 0.0F;
    accent_voice_.previous_noise = accent_voice_.highpass_state = 0.0F;
    tone_state_[0] = tone_state_[1] = 0.0F;
    for (auto& line : reverb_lines_) {
        line.fill(0.0F);
    }
    reverb_write_ = 0U;
}

void DrumMachine::set_running(bool running) noexcept {
    if (!running && count_in_active_) {
        // Cancelling a pre-roll restarts the next immediate/count-in start
        // from the top of a bar. Ordinary pause/resume retains its position.
        count_in_active_ = false;
        started_ = false;
        current_step_ = 0U;
        current_bar_ = 0U;
        step_phase_ = 0.0;
    }
    if (!running) {
        next_pattern_pressed_ = false;
        next_pattern_fill_pending_ = false;
        next_pattern_fill_selected_ = false;
        next_pattern_fill_completed_ = false;
        next_pattern_action_pending_ = false;
        bridge_transition_active_ = false;
        bridge_transition_release_pending_ = false;
        outro_requested_ = false;
        outro_active_ = false;
    }
    running_ = running;
}

void DrumMachine::start_with_count_in() noexcept {
    running_ = true;
    started_ = false;
    count_in_active_ = true;
    current_step_ = 0U;
    current_bar_ = 0U;
    bars_since_auto_fill_ = 0U;
    step_phase_ = 0.0;
}

void DrumMachine::process(std::span<float> interleaved,
                          std::uint16_t channels) noexcept {
    if (channels != channels_ || channels == 0U || channels > 2U) {
        return;
    }
    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        if (running_ && !started_) {
            if (count_in_active_) {
                trigger_count_in_beat();
            } else {
                trigger_step();
            }
            started_ = true;
        }
        if (accent_pending_ &&
            (!parameters_.accent_quantize || !running_ ||
             accent_beat_boundary_)) {
            start_accent();
            accent_pending_ = false;
        }
        accent_beat_boundary_ = false;
        if (swing_hat_delay_frames_ > 0U) {
            --swing_hat_delay_frames_;
            if (swing_hat_delay_frames_ == 0U) {
                trigger_voice(hat_, swing_hat_amplitude_);
            }
        }

        const float drum = saturate(
            process_kick(kick_) * parameters_.kick_mix +
            process_snare(snare_) * parameters_.snare_mix +
            process_hat(hat_) * parameters_.cymbal_mix +
            process_tom(tom_) * parameters_.tom_mix +
            process_crash(crash_) * parameters_.cymbal_mix +
            process_accent());

        float wet_left = 0.0F;
        float wet_right = 0.0F;
        reverb_sample(drum, wet_left, wet_right);
        const float dry_amount = 1.0F - parameters_.reverb * 0.4F;
        const float drum_left = muted_ ? 0.0F :
            (drum * dry_amount + wet_left * parameters_.reverb) *
                parameters_.mix * parameters_.volume;
        const float drum_right = muted_ ? 0.0F :
            (drum * dry_amount + wet_right * parameters_.reverb) *
                parameters_.mix * parameters_.volume;

        const std::size_t offset = frame * channels_;
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            const float input = finite_input(interleaved[offset + channel]);
            const float channel_drum = channel == 0U ? drum_left : drum_right;
            tone_state_[channel] += tone_coefficient_ *
                                    (channel_drum - tone_state_[channel]);
            const float low = tone_state_[channel];
            const float high = channel_drum - low;
            const float eq_drum = std::clamp(
                low + high * high_shelf_gain_, -kMaximumGeneratedSample,
                kMaximumGeneratedSample);
            const float output = input + eq_drum;
            interleaved[offset + channel] =
                std::isfinite(output) ? output : input;
        }

        ++reverb_write_;
        if (reverb_write_ == kReverbLineLength) {
            reverb_write_ = 0U;
        }
        if (running_) {
            step_phase_ += step_phase_increment_;
            if (step_phase_ >= 1.0) {
                step_phase_ -= 1.0;
                current_step_ = static_cast<std::uint8_t>(current_step_ + 1U);
                if (current_step_ >= kStepCount) {
                    current_step_ = 0U;
                    current_bar_ = static_cast<std::uint8_t>(current_bar_ + 1U);
                    if (current_bar_ >= parameters_.length_bars) {
                        current_bar_ = 0U;
                    }
                }
                if (count_in_active_) {
                    if (current_step_ == 0U) {
                        count_in_active_ = false;
                        bars_since_auto_fill_ = 0U;
                        trigger_step();
                    } else if (current_step_ % 4U == 0U) {
                        trigger_count_in_beat();
                    }
                } else {
                    if (current_step_ == 0U) {
                        handle_pattern_bar_boundary();
                    }
                    if (running_) {
                        trigger_step();
                    }
                }
            }
        }
    }
}

float DrumMachine::bounded(float value, float fallback,
                           float minimum, float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

double DrumMachine::bounded(double value, double fallback,
                            double minimum, double maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

bool DrumMachine::valid_style(DrumMachineStyle style) noexcept {
    switch (style) {
        case DrumMachineStyle::rock:
        case DrumMachineStyle::pop:
        case DrumMachineStyle::shuffle:
        case DrumMachineStyle::half_time:
            return true;
    }
    return false;
}

std::uint8_t DrumMachine::select_fill() noexcept {
    if (parameters_.fill_select == DrumMachineFillSelect::fixed) {
        return parameters_.fixed_fill_index;
    }

    const std::uint8_t enabled = parameters_.fill_enabled_mask & 0x0FU;
    std::uint8_t enabled_count = 0U;
    for (std::uint8_t index = 0U; index < 4U; ++index) {
        if ((enabled & static_cast<std::uint8_t>(1U << index)) != 0U) {
            ++enabled_count;
        }
    }
    if (enabled_count == 0U) {
        // Project-defined fallback when no selectable fill is enabled.
        return parameters_.fixed_fill_index;
    }

    if (parameters_.fill_select == DrumMachineFillSelect::random) {
        std::uint8_t choice = static_cast<std::uint8_t>(
            next_fill_random() % enabled_count);
        for (std::uint8_t index = 0U; index < 4U; ++index) {
            if ((enabled & static_cast<std::uint8_t>(1U << index)) == 0U) {
                continue;
            }
            if (choice == 0U) return index;
            --choice;
        }
        return parameters_.fixed_fill_index;
    }

    for (std::uint8_t offset = 0U; offset < 4U; ++offset) {
        const std::uint8_t index = static_cast<std::uint8_t>(
            (round_robin_next_fill_ + offset) % 4U);
        if ((enabled & static_cast<std::uint8_t>(1U << index)) != 0U) {
            round_robin_next_fill_ = static_cast<std::uint8_t>((index + 1U) % 4U);
            return index;
        }
    }
    return parameters_.fixed_fill_index;
}

std::uint32_t DrumMachine::next_fill_random() noexcept {
    std::uint32_t value = fill_random_state_;
    value ^= value << 13U;
    value ^= value >> 17U;
    value ^= value << 5U;
    fill_random_state_ = value == 0U ? 0x6D2B79F5U : value;
    return fill_random_state_;
}

double DrumMachine::project_tempo_for_style(
    const DrumMachineStyle style) noexcept {
    switch (style) {
        case DrumMachineStyle::rock: return 120.0;
        case DrumMachineStyle::pop: return 100.0;
        case DrumMachineStyle::shuffle: return 110.0;
        case DrumMachineStyle::half_time: return 80.0;
    }
    return 120.0;
}

float DrumMachine::next_noise(Voice& voice) noexcept {
    std::uint32_t value = voice.random_state;
    value ^= value << 13U;
    value ^= value >> 17U;
    value ^= value << 5U;
    voice.random_state = value == 0U ? 0xA341316CU : value;
    return static_cast<float>(voice.random_state >> 8U) *
               (2.0F / 16777215.0F) -
           1.0F;
}

float DrumMachine::process_kick(Voice& voice) noexcept {
    if (voice.envelope <= 1.0e-5F) {
        voice.envelope = 0.0F;
        return 0.0F;
    }
    voice.phase += voice.phase_increment;
    if (voice.phase >= kTwoPi) {
        voice.phase -= kTwoPi;
    }
    const float output = std::sin(voice.phase) * voice.envelope *
                         voice.amplitude;
    voice.envelope *= decay_kick_;
    return output;
}

float DrumMachine::process_snare(Voice& voice) noexcept {
    if (voice.envelope <= 1.0e-5F) {
        voice.envelope = 0.0F;
        return 0.0F;
    }
    voice.phase += voice.phase_increment;
    if (voice.phase >= kTwoPi) {
        voice.phase -= kTwoPi;
    }
    const float noise = next_noise(voice);
    const float filtered = noise - voice.previous_noise +
                           0.78F * voice.highpass_state;
    voice.previous_noise = noise;
    voice.highpass_state = filtered;
    const float body = std::sin(voice.phase);
    const float output = (0.72F * filtered + 0.28F * body) *
                         voice.envelope * voice.amplitude;
    voice.envelope *= decay_snare_;
    return output;
}

float DrumMachine::process_hat(Voice& voice) noexcept {
    if (voice.envelope <= 1.0e-5F) {
        voice.envelope = 0.0F;
        return 0.0F;
    }
    const float noise = next_noise(voice);
    const float filtered = noise - voice.previous_noise +
                           0.42F * voice.highpass_state;
    voice.previous_noise = noise;
    voice.highpass_state = filtered;
    const float output = filtered * voice.envelope * voice.amplitude;
    voice.envelope *= decay_hat_;
    return output;
}

float DrumMachine::process_tom(Voice& voice) noexcept {
    if (voice.envelope <= 1.0e-5F) {
        voice.envelope = 0.0F;
        return 0.0F;
    }
    voice.phase += voice.phase_increment;
    if (voice.phase >= kTwoPi) {
        voice.phase -= kTwoPi;
    }
    const float output = std::sin(voice.phase) * voice.envelope * voice.amplitude;
    voice.envelope *= decay_tom_;
    return output;
}

float DrumMachine::process_crash(Voice& voice) noexcept {
    if (voice.envelope <= 1.0e-5F) {
        voice.envelope = 0.0F;
        return 0.0F;
    }
    const float noise = next_noise(voice);
    const float filtered = noise - voice.previous_noise +
                           0.72F * voice.highpass_state;
    voice.previous_noise = noise;
    voice.highpass_state = filtered;
    const float output = filtered * voice.envelope * voice.amplitude;
    voice.envelope *= decay_crash_;
    return output;
}

float DrumMachine::process_accent() noexcept {
    if (accent_voice_.envelope <= 1.0e-5F) {
        accent_voice_.envelope = 0.0F;
        accent_releasing_ = false;
        accent_release_remaining_frames_ = 0U;
        accent_release_total_frames_ = 0U;
        return 0.0F;
    }
    if (accent_releasing_ && accent_release_remaining_frames_ == 0U) {
        accent_voice_.envelope = 0.0F;
        accent_releasing_ = false;
        accent_release_total_frames_ = 0U;
        return 0.0F;
    }
    float output = 0.0F;
    switch (active_accent_select_) {
        case DrumMachineAccent::kick: output = process_kick(accent_voice_); break;
        case DrumMachineAccent::snare: output = process_snare(accent_voice_); break;
        case DrumMachineAccent::hi_hat: output = process_hat(accent_voice_); break;
        case DrumMachineAccent::tom: output = process_tom(accent_voice_); break;
        case DrumMachineAccent::crash: output = process_crash(accent_voice_); break;
        default:
            accent_voice_.envelope = 0.0F;
            accent_releasing_ = false;
            accent_release_remaining_frames_ = 0U;
            accent_release_total_frames_ = 0U;
            return 0.0F;
    }
    if (!accent_releasing_) return output;

    const float release_gain = static_cast<float>(accent_release_remaining_frames_) /
        static_cast<float>(accent_release_total_frames_);
    --accent_release_remaining_frames_;
    if (accent_release_remaining_frames_ == 0U) {
        accent_voice_.envelope = 0.0F;
        accent_releasing_ = false;
        accent_release_total_frames_ = 0U;
    }
    return output * release_gain;
}

void DrumMachine::start_accent() noexcept {
    active_accent_select_ = parameters_.accent_select;
    accent_releasing_ = false;
    accent_release_remaining_frames_ = 0U;
    accent_release_total_frames_ = 0U;
    trigger_voice(accent_voice_, parameters_.intensity *
                                    parameters_.accent_volume);
}

void DrumMachine::trigger_accent() noexcept {
    accent_pending_ = true;
}

void DrumMachine::release_accent() noexcept {
    if (parameters_.accent_one_shot) {
        return;
    }
    accent_pending_ = false;
    accent_beat_boundary_ = false;
    if (accent_voice_.envelope <= 1.0e-5F) return;
    const auto release_frames = static_cast<std::uint32_t>(std::max(
        1L, std::lround(static_cast<double>(sample_rate_) *
                         static_cast<double>(kAccentReleaseMs) * 0.001)));
    accent_release_remaining_frames_ = release_frames;
    accent_release_total_frames_ = release_frames;
    accent_releasing_ = true;
}

void DrumMachine::trigger_fill() noexcept {
    if (!fill_pending_) {
        selected_fill_index_ = select_fill();
        fill_pending_ = true;
    }
}

void DrumMachine::next_pattern_press() noexcept {
    if (!running_ || next_pattern_pressed_ || outro_requested_ || outro_active_ ||
        bridge_transition_active_) {
        return;
    }
    next_pattern_pressed_ = true;
    if (!next_pattern_action_pending_) {
        next_pattern_fill_pending_ = true;
        next_pattern_fill_selected_ = false;
        next_pattern_fill_completed_ = false;
        next_pattern_action_pending_ = true;
    }
}

void DrumMachine::next_pattern_release() noexcept {
    if (!next_pattern_pressed_) {
        return;
    }
    next_pattern_pressed_ = false;
    if (bridge_transition_active_) {
        bridge_transition_release_pending_ = true;
    }
}

void DrumMachine::request_outro() noexcept {
    if (!running_ || outro_requested_ || outro_active_) {
        return;
    }
    next_pattern_pressed_ = false;
    next_pattern_fill_pending_ = false;
    next_pattern_fill_selected_ = false;
    next_pattern_fill_completed_ = false;
    next_pattern_action_pending_ = false;
    fill_pending_ = false;
    bridge_transition_active_ = false;
    bridge_transition_release_pending_ = false;
    outro_requested_ = true;
}

void DrumMachine::handle_pattern_bar_boundary() noexcept {
    if (outro_active_) {
        running_ = false;
        started_ = false;
        current_step_ = 0U;
        current_bar_ = 0U;
        step_phase_ = 0.0;
        outro_active_ = false;
        return;
    }
    if (outro_requested_) {
        outro_requested_ = false;
        outro_active_ = true;
        return;
    }
    if (next_pattern_action_pending_ && next_pattern_fill_completed_) {
        next_pattern_fill_completed_ = false;
        next_pattern_action_pending_ = false;
        switch (parameters_.next_pattern_mode) {
            case DrumMachineNextPatternMode::bridge:
                if (next_pattern_pressed_) {
                    bridge_transition_active_ = true;
                }
                break;
            case DrumMachineNextPatternMode::fill:
                if (!next_pattern_pressed_) {
                    variation_ = !variation_;
                }
                break;
            case DrumMachineNextPatternMode::fill_hold:
                if (next_pattern_pressed_) {
                    variation_ = !variation_;
                }
                break;
        }
    }
    if (bridge_transition_active_ && bridge_transition_release_pending_) {
        bridge_transition_active_ = false;
        bridge_transition_release_pending_ = false;
        variation_ = !variation_;
    }
}

void DrumMachine::trigger_step() noexcept {
    const std::uint8_t step = current_step_;
    if (step % 4U == 0U) {
        accent_beat_boundary_ = true;
    }
    const float accent = (step % 4U == 0U) ? 1.0F : 0.72F;

    bool kick = false;
    bool snare = false;
    bool hat = false;
    if (outro_active_) {
        kick = step == 0U;
        snare = step == 12U;
        hat = step == 0U || step == 4U || step == 8U || step == 12U;
    } else if (bridge_transition_active_) {
        kick = step == 0U || step == 8U || step == 14U;
        snare = step == 4U || step == 12U;
        hat = step % 2U == 0U;
    } else switch (parameters_.style) {
        case DrumMachineStyle::rock:
            kick = step == 0U || step == 8U || step == 11U ||
                   (variation_ && step == 14U);
            snare = step == 4U || step == 12U;
            hat = step % 2U == 0U;
            break;
        case DrumMachineStyle::pop:
            kick = step == 0U || step == 6U || step == 8U || step == 14U ||
                   (variation_ && step == 10U);
            snare = step == 4U || step == 12U;
            hat = step % 2U == 0U;
            break;
        case DrumMachineStyle::shuffle:
            kick = step == 0U || step == 8U || (variation_ && step == 10U);
            snare = step == 4U || step == 12U;
            hat = step % 4U == 0U || step % 4U == 3U;
            break;
        case DrumMachineStyle::half_time:
            kick = step == 0U || step == 10U || (variation_ && step == 6U);
            snare = step == 8U;
            hat = step % 2U == 0U;
            break;
    }

    const float velocity = accent * parameters_.intensity;
    if (kick) {
        trigger_voice(kick_, velocity);
    }
    if (snare) {
        trigger_voice(snare_, velocity);
    }
    if (hat) {
        if (step % 4U == 2U && parameters_.groove > 0.0F) {
            trigger_swing_hat(velocity);
        } else {
            trigger_voice(hat_, velocity);
        }
    }

    const bool phrase_last_bar =
        static_cast<std::uint8_t>(current_bar_ + 1U) >= parameters_.length_bars;
    const bool auto_fill_bar = !outro_active_ && parameters_.auto_fill &&
        static_cast<std::uint8_t>(bars_since_auto_fill_ + 1U) >=
            parameters_.auto_fill_rate_bars;
    const bool manual_fill_bar = !outro_active_ && fill_pending_ && phrase_last_bar;
    const bool next_pattern_fill_bar =
        !outro_active_ && next_pattern_fill_pending_;
    if (step == 0U && auto_fill_bar && !manual_fill_bar) {
        selected_fill_index_ = select_fill();
        if (next_pattern_fill_bar) {
            next_pattern_fill_selected_ = true;
        }
    }
    if (next_pattern_fill_bar && step >= 12U &&
        !next_pattern_fill_selected_) {
        if (!manual_fill_bar) {
            selected_fill_index_ = select_fill();
        }
        next_pattern_fill_selected_ = true;
    }
    const bool fill_this_bar = auto_fill_bar || manual_fill_bar ||
                               next_pattern_fill_bar;
    if (fill_this_bar && step >= 12U) {
        bool fill_tom = false;
        bool fill_snare = false;
        switch (selected_fill_index_) {
            case 0U:  // Existing default tom/crash turnaround.
                fill_tom = step == 12U || step == 14U || step == 15U;
                break;
            case 1U:  // Dense tom pickup into the final crash.
                fill_tom = step == 12U || step == 13U || step == 15U;
                break;
            case 2U:  // Project-authored alternating tom/snare pickup.
                fill_tom = step == 12U || step == 14U;
                fill_snare = step == 13U || step == 15U;
                break;
            case 3U:  // Project-authored snare roll into the final crash.
                fill_snare = true;
                fill_tom = step == 15U;
                break;
            default:
                fill_tom = step == 12U || step == 14U || step == 15U;
                break;
        }
        if (fill_tom) trigger_voice(tom_, velocity);
        if (fill_snare) trigger_voice(snare_, velocity);
    }
    if (step == 15U && fill_this_bar) {
        trigger_voice(crash_, 0.75F * parameters_.intensity);
        if (manual_fill_bar) {
            fill_pending_ = false;
        }
        if (next_pattern_fill_bar) {
            next_pattern_fill_pending_ = false;
            next_pattern_fill_selected_ = false;
            next_pattern_fill_completed_ = true;
        }
    } else if (step == 15U && phrase_last_bar) {
        // The phrase-length setting now changes audible content: the last
        // bar receives a light turnaround tom, unless a fill supplies it.
        trigger_voice(tom_, 0.42F * parameters_.intensity);
    }
    if (outro_active_ && step == 15U) {
        trigger_voice(crash_, 0.85F * parameters_.intensity);
    }
    if (step == 15U && parameters_.auto_fill) {
        if (auto_fill_bar) {
            bars_since_auto_fill_ = 0U;
        } else if (parameters_.auto_fill &&
                   bars_since_auto_fill_ < parameters_.auto_fill_rate_bars) {
            bars_since_auto_fill_ = static_cast<std::uint8_t>(
                bars_since_auto_fill_ + 1U);
        }
    }
}

void DrumMachine::trigger_count_in_beat() noexcept {
    accent_beat_boundary_ = true;
    const float accent = parameters_.intensity;
    if (current_step_ == 0U) {
        trigger_voice(kick_, accent);
    }
    trigger_voice(hat_, accent * 0.6F);
}

void DrumMachine::trigger_voice(Voice& voice, float amplitude) noexcept {
    voice.envelope = 1.0F;
    voice.amplitude = amplitude;
    voice.phase = 0.0F;
}

void DrumMachine::trigger_swing_hat(float amplitude) noexcept {
    const double frames_per_step = 1.0 / step_phase_increment_;
    // Swing moves the offbeat eighth by up to 16% of one quarter-note.
    const double delay_frames = frames_per_step * 0.64 * parameters_.groove;
    swing_hat_delay_frames_ = static_cast<std::uint32_t>(std::max(
        1.0, std::floor(delay_frames + 0.5)));
    swing_hat_amplitude_ = amplitude;
}

void DrumMachine::reverb_sample(float input, float& left,
                                float& right) noexcept {
    std::array<float, 4U> delayed{};
    for (std::size_t line = 0U; line < reverb_lines_.size(); ++line) {
        const std::size_t delay = reverb_delays_[line];
        const std::size_t read_index = reverb_write_ >= delay
            ? reverb_write_ - delay
            : reverb_write_ + kReverbLineLength - delay;
        delayed[line] = reverb_lines_[line][read_index];
        reverb_lines_[line][reverb_write_] =
            input + delayed[line] * reverb_feedback_[line];
    }
    left = 0.5F * (delayed[0U] + delayed[2U]);
    right = 0.5F * (delayed[1U] + delayed[3U]);
}

float DrumMachine::saturate(float sample) const noexcept {
    if (parameters_.drive <= 0.0F) {
        return sample;
    }
    const float gain = 1.0F + parameters_.drive * 6.0F;
    const float driven = sample * gain;
    const float square = driven * driven;
    const float normalized = driven * (27.0F + square) /
                             (27.0F + 9.0F * square);
    return sample + (normalized - sample) * parameters_.drive;
}

float DrumMachine::finite_input(float sample) noexcept {
    if (!std::isfinite(sample)) {
        return 0.0F;
    }
    return std::clamp(sample, -1.0e6F, 1.0e6F);
}

}  // namespace tabletfx::effects
