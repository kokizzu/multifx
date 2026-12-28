#include "tabletfx/effects/mono_guitar_synth.hpp"

#include <algorithm>
#include <cmath>

namespace tabletfx::effects {
namespace {

constexpr float kPi = 3.14159265358979323846F;
constexpr float kTau = 2.0F * kPi;
constexpr float kDefaultSampleRate = 48000.0F;
constexpr float kMinimumTrackedHz = 55.0F;
constexpr float kMaximumTrackedHz = 1100.0F;
constexpr float kInputFollowerAttackMs = 1.0F;
constexpr float kInputFollowerReleaseMs = 25.0F;
constexpr float kMaximumOutputMagnitude = 1000000.0F;
constexpr std::size_t kOrganSineTableSize = 512U;
constexpr std::array<unsigned, 6U> kOrganPartialNumbers{1U, 2U, 3U, 4U,
                                                        6U, 8U};
constexpr std::array<float, 6U> kOrganPartialWeights{
    0.52F, 0.20F, 0.12F, 0.08F, 0.05F, 0.03F};
constexpr std::array<float, 4U> kDefaultFmRatios{
    1.0F, 2.0F, 3.0F, 4.0F};
constexpr std::array<float, 4U> kDefaultFmLevels{
    1.0F, 0.75F, 0.5F, 0.25F};

struct FourOperatorRouting {
    std::array<std::uint8_t, 4U> modulators{};
    std::uint8_t carriers = 1U;
};

constexpr std::array<FourOperatorRouting, 12U> kFourOperatorRoutings{{
    {{{2U, 4U, 8U, 0U}}, 1U},
    {{{2U, 0U, 8U, 0U}}, 5U},
    {{{14U, 0U, 0U, 0U}}, 1U},
    {{{6U, 8U, 0U, 0U}}, 1U},
    {{{6U, 0U, 8U, 0U}}, 1U},
    {{{2U, 12U, 0U, 0U}}, 1U},
    {{{10U, 4U, 0U, 0U}}, 1U},
    {{{14U, 0U, 8U, 0U}}, 1U},
    {{{14U, 8U, 0U, 0U}}, 1U},
    {{{2U, 4U, 8U, 0U}}, 5U},
    {{{2U, 4U, 8U, 0U}}, 9U},
    {{{0U, 0U, 0U, 0U}}, 15U},
}};

constexpr float sine_quarter_cycle(float turns) noexcept {
    const float x = turns * 2.0F * kPi;
    const float x_squared = x * x;
    return x * (1.0F + x_squared *
        (-1.0F / 6.0F + x_squared *
        (1.0F / 120.0F + x_squared *
        (-1.0F / 5040.0F + x_squared *
        (1.0F / 362880.0F + x_squared *
        (-1.0F / 39916800.0F))))));
}

constexpr float organ_sine_value(float phase) noexcept {
    float reduced_phase = phase;
    float sign = 1.0F;
    if (reduced_phase < 0.25F) {
        return sine_quarter_cycle(reduced_phase);
    }
    if (reduced_phase < 0.5F) {
        return sine_quarter_cycle(0.5F - reduced_phase);
    }
    sign = -1.0F;
    if (reduced_phase < 0.75F) {
        return sign * sine_quarter_cycle(reduced_phase - 0.5F);
    }
    // The table builder only passes phases in [0, 1), so this remains a
    // quarter-cycle reduction without a runtime remainder.
    return sign * sine_quarter_cycle(1.0F - reduced_phase);
}

constexpr std::array<float, kOrganSineTableSize> make_organ_sine_table() {
    std::array<float, kOrganSineTableSize> table{};
    for (std::size_t index = 0U; index < table.size(); ++index) {
        const float phase = static_cast<float>(index) /
                            static_cast<float>(table.size());
        table[index] = organ_sine_value(phase);
    }
    return table;
}

constexpr auto kOrganSineTable = make_organ_sine_table();

float organ_sine_lookup(float phase) noexcept {
    const float position = phase * static_cast<float>(kOrganSineTableSize);
    const std::size_t index = static_cast<std::size_t>(position);
    const std::size_t next = (index + 1U) & (kOrganSineTableSize - 1U);
    const float fraction = position - static_cast<float>(index);
    const float first = kOrganSineTable[index];
    return first + (kOrganSineTable[next] - first) * fraction;
}

// Four phase-locked sine operators. Modulation depth is in turns and
// follows picking level. Fade sidebands before very high arp transpositions.
float fm_voice(MonoGuitarSynthWaveform mode, float phase, float increment,
               float level) noexcept {
    const float depth = std::clamp(0.35F + 3.0F * level, 0.35F, 1.0F) *
                        std::clamp((0.06F - increment) * 30.0F, 0.0F, 1.0F);
    const auto op = [](float turns) {
        const float fraction = turns - std::floor(turns);
        return organ_sine_lookup(fraction < 1.0F ? fraction : 0.0F);
    };
    if (depth == 0.0F) return op(phase);
    if (mode == MonoGuitarSynthWaveform::FmBass) {
        // 4 → 3 → 2 → 1
        const float d = op(phase * 3.0F);
        const float c = op(phase * 2.0F + depth * 0.09F * d);
        const float b = op(phase + depth * 0.13F * c);
        return op(phase + depth * 0.21F * b);
    }
    if (mode == MonoGuitarSynthWaveform::FmBell) {
        // Three parallel modulators drive one carrier.
        const float mod = 0.09F * op(phase * 2.0F) + 0.11F * op(phase * 5.0F) +
                          0.065F * op(phase * 7.0F);
        return op(phase + depth * mod);
    }
    // Two pairs, with the bright pair receding as the note decays.
    const float a = op(phase + depth * 0.16F * op(phase * 2.0F));
    const float b = op(phase * 2.0F + depth * 0.11F * op(phase * 3.0F));
    return a + 0.32F * depth * (b - a);
}

bool same_config(const MonoGuitarSynthConfig& left,
                 const MonoGuitarSynthConfig& right) noexcept {
    return left.waveform == right.waveform && left.mix == right.mix &&
           left.level == right.level &&
           left.gate_threshold_db == right.gate_threshold_db &&
           left.attack_ms == right.attack_ms &&
           left.release_ms == right.release_ms &&
           left.portamento_ms == right.portamento_ms &&
           left.arpeggiator_enabled == right.arpeggiator_enabled &&
           left.arpeggiator_steps == right.arpeggiator_steps &&
           left.arpeggiator_semitone_steps ==
               right.arpeggiator_semitone_steps &&
           left.arpeggiator_division == right.arpeggiator_division &&
           left.arpeggiator_tempo_bpm == right.arpeggiator_tempo_bpm &&
           left.arpeggiator_gate_percent == right.arpeggiator_gate_percent &&
           left.arpeggiator_release_ms == right.arpeggiator_release_ms &&
           left.arpeggiator_free_step_ms ==
               right.arpeggiator_free_step_ms &&
           left.fm_algorithm == right.fm_algorithm &&
           left.fm_operator_ratios == right.fm_operator_ratios &&
           left.fm_operator_levels == right.fm_operator_levels &&
           left.fm_index == right.fm_index &&
           left.fm_operator_feedback == right.fm_operator_feedback;
}

}  // namespace

MonoGuitarSynth::MonoGuitarSynth(float sample_rate,
                                 MonoGuitarSynthConfig config)
    : sample_rate_(bounded(sample_rate, kDefaultSampleRate,
                           kMinimumSampleRate, kMaximumSampleRate)),
      tracker_(sample_rate_) {
    DiatonicHarmonizerConfig tracker_config;
    tracker_config.mix = 0.0F;
    tracker_config.pitch_interval = 0;
    tracker_config.delay_ms = 0.0F;
    tracker_config.feedback = 0.0F;
    tracker_config.spillover = false;
    tracker_.configure(tracker_config);
    // Detection continues while disabled; discarding the tracker's audio output
    // avoids feeding its shifted signal back into this effect's dry/synth mix.
    tracker_.set_enabled(false);

    input_attack_coefficient_ = time_coefficient(kInputFollowerAttackMs);
    input_release_coefficient_ = time_coefficient(kInputFollowerReleaseMs);
    configure(config);
}

std::size_t MonoGuitarSynth::memory_bytes() const noexcept {
    return sizeof(*this) + tracker_.memory_bytes() - sizeof(tracker_);
}

float MonoGuitarSynth::bounded(float value, float fallback,
                               float minimum, float maximum) noexcept {
    if (!std::isfinite(value)) {
        return fallback;
    }
    return std::clamp(value, minimum, maximum);
}

bool MonoGuitarSynth::valid_waveform(
    MonoGuitarSynthWaveform waveform) noexcept {
    return static_cast<unsigned>(waveform) <=
           static_cast<unsigned>(MonoGuitarSynthWaveform::FmFourOperator);
}

bool MonoGuitarSynth::valid_division(
    MonoGuitarSynthDivision division) noexcept {
    return static_cast<unsigned>(division) <=
           static_cast<unsigned>(MonoGuitarSynthDivision::ThirtySecond);
}

double MonoGuitarSynth::division_multiplier(
    MonoGuitarSynthDivision division) noexcept {
    switch (division) {
        case MonoGuitarSynthDivision::Free: return 0.0;
        case MonoGuitarSynthDivision::Whole: return 4.0;
        case MonoGuitarSynthDivision::Half: return 2.0;
        case MonoGuitarSynthDivision::DottedHalf: return 3.0;
        case MonoGuitarSynthDivision::Quarter: return 1.0;
        case MonoGuitarSynthDivision::DottedQuarter: return 1.5;
        case MonoGuitarSynthDivision::QuarterTriplet: return 2.0 / 3.0;
        case MonoGuitarSynthDivision::Eighth: return 0.5;
        case MonoGuitarSynthDivision::DottedEighth: return 0.75;
        case MonoGuitarSynthDivision::EighthTriplet: return 1.0 / 3.0;
        case MonoGuitarSynthDivision::Sixteenth: return 0.25;
        case MonoGuitarSynthDivision::DottedSixteenth: return 0.375;
        case MonoGuitarSynthDivision::SixteenthTriplet: return 1.0 / 6.0;
        case MonoGuitarSynthDivision::ThirtySecond: return 0.125;
    }
    return 0.5;
}

float MonoGuitarSynth::time_coefficient(float milliseconds) const noexcept {
    if (!(milliseconds > 0.0F)) {
        return 1.0F;
    }
    const float exponent = -1000.0F / (milliseconds * sample_rate_);
    return std::clamp(1.0F - std::exp(exponent), 0.0F, 1.0F);
}

void MonoGuitarSynth::configure(
    const MonoGuitarSynthConfig& requested) noexcept {
    const MonoGuitarSynthConfig previous = config_;
    const bool parameters_changed = !same_config(previous, requested);
    if (parameters_changed && last_effect_delta_valid_) {
        transition_old_effect_delta_ = last_effect_delta_;
        parameter_transition_remaining_ = kParameterTransitionFrames;
    }
    const double old_step_samples = arpeggiator_step_samples_;
    const double old_phase = old_step_samples > 0.0
        ? arpeggiator_elapsed_samples_ / old_step_samples
        : 0.0;
    config_ = requested;
    if (!valid_waveform(config_.waveform)) {
        config_.waveform = MonoGuitarSynthWaveform::Sawtooth;
    }
    config_.mix = bounded(config_.mix, 0.75F, 0.0F, 1.0F);
    config_.level = bounded(config_.level, 0.6F, 0.0F, 2.0F);
    config_.gate_threshold_db = bounded(
        config_.gate_threshold_db, -54.0F, -90.0F, 0.0F);
    config_.attack_ms = bounded(config_.attack_ms, 8.0F, 0.0F, 2000.0F);
    config_.release_ms = bounded(config_.release_ms, 180.0F, 0.0F, 5000.0F);
    config_.portamento_ms = bounded(
        config_.portamento_ms, 8.0F, 0.0F, 250.0F);
    config_.arpeggiator_steps = std::clamp<std::uint8_t>(
        config_.arpeggiator_steps, 1U, 16U);
    if (!valid_division(config_.arpeggiator_division)) {
        config_.arpeggiator_division = MonoGuitarSynthDivision::Eighth;
    }
    config_.arpeggiator_tempo_bpm = bounded(
        config_.arpeggiator_tempo_bpm, 120.0F, 30.0F, 300.0F);
    config_.arpeggiator_gate_percent = bounded(
        config_.arpeggiator_gate_percent, 80.0F, 5.0F, 100.0F);
    config_.arpeggiator_release_ms = bounded(
        config_.arpeggiator_release_ms, 5.0F, 1.0F, 100.0F);
    config_.arpeggiator_free_step_ms = bounded(
        config_.arpeggiator_free_step_ms, 250.0F, 10.0F, 2000.0F);
    config_.fm_algorithm = std::min<std::uint8_t>(config_.fm_algorithm, 11U);
    for (std::size_t op = 0U; op < config_.fm_operator_ratios.size(); ++op) {
        config_.fm_operator_ratios[op] = bounded(
            config_.fm_operator_ratios[op], kDefaultFmRatios[op],
            0.25F, 8.0F);
        config_.fm_operator_levels[op] = bounded(
            config_.fm_operator_levels[op], kDefaultFmLevels[op],
            0.0F, 1.0F);
        config_.fm_operator_feedback[op] = bounded(
            config_.fm_operator_feedback[op], 0.0F, 0.0F, 0.75F);
    }
    config_.fm_index = bounded(config_.fm_index, 1.0F, 0.0F, 4.0F);
    for (std::size_t step = 0U;
         step < config_.arpeggiator_semitone_steps.size(); ++step) {
        const int semitones = std::clamp(
            config_.arpeggiator_semitone_steps[step], -24, 24);
        config_.arpeggiator_semitone_steps[step] = semitones;
        arpeggiator_ratios_[step] = std::pow(
            2.0F, static_cast<float>(semitones) / 12.0F);
    }

    gate_open_threshold_ = std::pow(
        10.0F, config_.gate_threshold_db / 20.0F);
    gate_close_threshold_ = gate_open_threshold_ * 0.5F;
    synth_attack_coefficient_ = time_coefficient(config_.attack_ms);
    synth_release_coefficient_ = time_coefficient(config_.release_ms);
    portamento_coefficient_ = time_coefficient(config_.portamento_ms);
    arpeggiator_release_coefficient_ =
        time_coefficient(config_.arpeggiator_release_ms);

    const double multiplier =
        division_multiplier(config_.arpeggiator_division);
    arpeggiator_step_samples_ = multiplier > 0.0
        ? static_cast<double>(sample_rate_) *
              (60000.0 / static_cast<double>(config_.arpeggiator_tempo_bpm)) *
              multiplier / 1000.0
        : static_cast<double>(sample_rate_) *
              static_cast<double>(config_.arpeggiator_free_step_ms) / 1000.0;
    arpeggiator_step_samples_ = std::max(1.0, arpeggiator_step_samples_);
    if (arpeggiator_running_ && config_.arpeggiator_enabled &&
        previous.arpeggiator_enabled) {
        arpeggiator_elapsed_samples_ = std::clamp(old_phase, 0.0, 0.999999) *
                                       arpeggiator_step_samples_;
        arpeggiator_step_ = static_cast<std::uint8_t>(
            arpeggiator_step_ % config_.arpeggiator_steps);
    } else if (!config_.arpeggiator_enabled) {
        arpeggiator_running_ = false;
        arpeggiator_elapsed_samples_ = 0.0;
        arpeggiator_step_ = 0U;
        arpeggiator_note_gate_open_ = false;
        arpeggiator_envelope_ = 1.0F;
    } else if (!previous.arpeggiator_enabled) {
        arpeggiator_running_ = false;
        arpeggiator_elapsed_samples_ = 0.0;
        arpeggiator_step_ = 0U;
        arpeggiator_note_gate_open_ = false;
        arpeggiator_envelope_ = 0.0F;
    }
}

float MonoGuitarSynth::pitch_response_latency_ms() const noexcept {
    return static_cast<float>(pitch_response_latency_samples()) *
           1000.0F / sample_rate_;
}

void MonoGuitarSynth::reset() noexcept {
    tracker_.reset();
    input_level_ = 0.0F;
    synth_envelope_ = 0.0F;
    arpeggiator_envelope_ = config_.arpeggiator_enabled ? 0.0F : 1.0F;
    current_frequency_hz_ = 0.0F;
    phase_ = 0.0;
    fm_operator_phases_.fill(0.0);
    fm_feedback_state_.fill(0.0F);
    pwm_phase_ = 0.0F;
    arpeggiator_step_ = 0U;
    arpeggiator_elapsed_samples_ = 0.0;
    gate_open_ = false;
    arpeggiator_running_ = false;
    arpeggiator_note_gate_open_ = false;
    last_effect_delta_.fill(0.0F);
    transition_old_effect_delta_.fill(0.0F);
    parameter_transition_remaining_ = 0U;
    last_channels_ = 0U;
    last_effect_delta_valid_ = false;
}

float MonoGuitarSynth::poly_blep(float phase,
                                float phase_increment) noexcept {
    if (!(phase_increment > 0.0F) || phase_increment >= 0.5F) {
        return 0.0F;
    }
    if (phase < phase_increment) {
        const float t = phase / phase_increment;
        return t + t - t * t - 1.0F;
    }
    if (phase > 1.0F - phase_increment) {
        const float t = (phase - 1.0F) / phase_increment;
        return t * t + t + t + 1.0F;
    }
    return 0.0F;
}

float MonoGuitarSynth::oscillator_sample() noexcept {
    if (!(current_frequency_hz_ > 0.0F) ||
        !std::isfinite(current_frequency_hz_)) {
        return 0.0F;
    }

    const float phase = static_cast<float>(phase_);
    float increment = current_frequency_hz_ / sample_rate_;
    if (config_.arpeggiator_enabled) {
        const float stepped_frequency = std::clamp(
            current_frequency_hz_ * arpeggiator_ratios_[arpeggiator_step_],
            20.0F, sample_rate_ * 0.45F);
        increment = std::clamp(
            stepped_frequency / sample_rate_, 0.0F, 0.45F);
    }
    float sample = 0.0F;
    switch (config_.waveform) {
        case MonoGuitarSynthWaveform::Sine:
            sample = std::sin(kTau * phase);
            break;
        case MonoGuitarSynthWaveform::Triangle:
            sample = 1.0F - 4.0F * std::abs(phase - 0.5F);
            break;
        case MonoGuitarSynthWaveform::Sawtooth:
            sample = 2.0F * phase - 1.0F - poly_blep(phase, increment);
            break;
        case MonoGuitarSynthWaveform::Square: {
            float shifted_phase = phase + 0.5F;
            if (shifted_phase >= 1.0F) {
                shifted_phase -= 1.0F;
            }
            sample = (phase < 0.5F ? 1.0F : -1.0F) +
                     poly_blep(phase, increment) -
                     poly_blep(shifted_phase, increment);
            break;
        }
        case MonoGuitarSynthWaveform::PulseWidthModulated: {
            const float triangle =
                1.0F - 4.0F * std::abs(pwm_phase_ - 0.5F);
            const float duty = 0.5F + 0.2F * triangle;
            float shifted_phase = phase + (1.0F - duty);
            if (shifted_phase >= 1.0F) {
                shifted_phase -= 1.0F;
            }
            sample = (phase < duty ? 1.0F : -1.0F) +
                     poly_blep(phase, increment) -
                     poly_blep(shifted_phase, increment);
            pwm_phase_ += 0.5F / sample_rate_;
            if (pwm_phase_ >= 1.0F) {
                pwm_phase_ -= 1.0F;
            }
            break;
        }
        case MonoGuitarSynthWaveform::FmKeys:
        case MonoGuitarSynthWaveform::FmBass:
        case MonoGuitarSynthWaveform::FmBell:
            sample = fm_voice(config_.waveform, phase, increment, input_level_);
            break;
        case MonoGuitarSynthWaveform::FmFourOperator:
            sample = four_operator_sample(increment);
            break;
        case MonoGuitarSynthWaveform::AdditiveOrgan: {
            for (std::size_t partial = 0U;
                 partial < kOrganPartialNumbers.size(); ++partial) {
                const unsigned number = kOrganPartialNumbers[partial];
                if (increment * static_cast<float>(number) >= 0.5F) {
                    continue;
                }
                float partial_phase = phase * static_cast<float>(number);
                partial_phase -= static_cast<float>(
                    static_cast<unsigned>(partial_phase));
                sample += kOrganPartialWeights[partial] *
                          organ_sine_lookup(partial_phase);
            }
            break;
        }
    }

    phase_ += static_cast<double>(increment);
    phase_ -= std::floor(phase_);
    if (!std::isfinite(sample)) {
        return 0.0F;
    }
    return std::clamp(sample, -1.0F, 1.0F);
}

float MonoGuitarSynth::four_operator_sample(
    float carrier_increment) noexcept {
    const FourOperatorRouting& routing =
        kFourOperatorRoutings[config_.fm_algorithm];
    std::array<float, 4U> operators{};
    const float input_depth =
        std::clamp(0.35F + 3.0F * input_level_, 0.35F, 1.0F) *
        std::clamp((0.06F - carrier_increment) * 30.0F, 0.0F, 1.0F);
    for (std::size_t reverse = 0U; reverse < operators.size(); ++reverse) {
        const std::size_t op = operators.size() - reverse - 1U;
        float modulation = fm_feedback_state_[op] *
                           config_.fm_operator_feedback[op];
        for (std::size_t source = op + 1U; source < operators.size(); ++source) {
            const std::uint8_t source_bit = static_cast<std::uint8_t>(1U << source);
            if ((routing.modulators[op] & source_bit) != 0U) {
                modulation += operators[source];
            }
        }
        double phase = fm_operator_phases_[op] +
            static_cast<double>(modulation * config_.fm_index * input_depth);
        phase -= std::floor(phase);
        const float phase_increment = std::clamp(
            carrier_increment * config_.fm_operator_ratios[op],
            0.0F, 0.45F);
        operators[op] = organ_sine_lookup(static_cast<float>(phase)) *
                        config_.fm_operator_levels[op];
        fm_feedback_state_[op] = operators[op];
        fm_operator_phases_[op] += static_cast<double>(phase_increment);
        fm_operator_phases_[op] -= std::floor(fm_operator_phases_[op]);
    }

    float carriers = 0.0F;
    std::size_t carrier_count = 0U;
    for (std::size_t op = 0U; op < operators.size(); ++op) {
        if ((routing.carriers & static_cast<std::uint8_t>(1U << op)) != 0U) {
            carriers += operators[op];
            ++carrier_count;
        }
    }
    if (carrier_count == 0U) return 0.0F;
    return std::clamp(
        carriers / std::sqrt(static_cast<float>(carrier_count)), -1.0F, 1.0F);
}

float MonoGuitarSynth::finite_output(double sample) noexcept {
    if (!std::isfinite(sample)) {
        return 0.0F;
    }
    return static_cast<float>(std::clamp(
        sample, -static_cast<double>(kMaximumOutputMagnitude),
        static_cast<double>(kMaximumOutputMagnitude)));
}

void MonoGuitarSynth::process(std::span<float> interleaved,
                              std::uint16_t channels) noexcept {
    if (channels == 0U || channels > 2U) {
        return;
    }
    if (last_effect_delta_valid_ && last_channels_ != channels) {
        parameter_transition_remaining_ = 0U;
    }

    const std::size_t frames = interleaved.size() / channels;
    if (frames == 0U) {
        return;
    }
    float final_input_left = 0.0F;
    float final_input_right = 0.0F;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const std::size_t offset = frame * channels;
        const float input_left = std::isfinite(interleaved[offset])
                                     ? interleaved[offset]
                                     : 0.0F;
        const float input_right = channels == 2U &&
                                          std::isfinite(interleaved[offset + 1U])
                                      ? interleaved[offset + 1U]
                                      : 0.0F;
        final_input_left = input_left;
        final_input_right = input_right;

        // A linked peak follower avoids cancellation when stereo pickups or
        // effects produce opposite-polarity channels.
        const float input_magnitude = channels == 1U
            ? std::abs(input_left)
            : std::max(std::abs(input_left), std::abs(input_right));
        const float level_coefficient = input_magnitude > input_level_
            ? input_attack_coefficient_
            : input_release_coefficient_;
        input_level_ += level_coefficient * (input_magnitude - input_level_);
        if (!std::isfinite(input_level_)) {
            input_level_ = 0.0F;
        }
        input_level_ = std::clamp(input_level_, 0.0F, 1.0e6F);

        // Feed the original guitar sample to the monophonic detector only.
        // This skips the unused pitch-shifter, delay, and output path. One-frame
        // calls keep estimator timing independent of host block partitioning.
        const float* tracker_input_right = channels == 2U
            ? &input_right
            : nullptr;
        tracker_.process_detector_only(&input_left, tracker_input_right, 1U);

        float detected_hz = tracker_.detected_input_frequency_hz();
        if (!std::isfinite(detected_hz) || detected_hz < 0.0F) {
            detected_hz = 0.0F;
        }
        const bool has_pitch = detected_hz > 0.0F;
        if (has_pitch) {
            detected_hz = std::clamp(
                detected_hz, kMinimumTrackedHz, kMaximumTrackedHz);
            if (!(current_frequency_hz_ > 0.0F)) {
                current_frequency_hz_ = detected_hz;
            } else {
                current_frequency_hz_ += portamento_coefficient_ *
                    (detected_hz - current_frequency_hz_);
            }
            if (!std::isfinite(current_frequency_hz_)) {
                current_frequency_hz_ = detected_hz;
            }
        }

        if (gate_open_) {
            if (!has_pitch || input_level_ <= gate_close_threshold_) {
                gate_open_ = false;
            }
        } else if (has_pitch && input_level_ >= gate_open_threshold_) {
            gate_open_ = true;
        }

        bool arpeggiator_step_gate = false;
        if (config_.arpeggiator_enabled) {
            if (gate_open_ && has_pitch) {
                if (!arpeggiator_running_) {
                    arpeggiator_running_ = true;
                    arpeggiator_step_ = 0U;
                    arpeggiator_elapsed_samples_ = 0.0;
                }
                const double gate_samples = arpeggiator_step_samples_ *
                    static_cast<double>(config_.arpeggiator_gate_percent) /
                    100.0;
                arpeggiator_step_gate =
                    arpeggiator_elapsed_samples_ < gate_samples;
            } else {
                arpeggiator_running_ = false;
                arpeggiator_step_ = 0U;
                arpeggiator_elapsed_samples_ = 0.0;
            }
            arpeggiator_note_gate_open_ = arpeggiator_step_gate;
            const float step_target = arpeggiator_step_gate ? 1.0F : 0.0F;
            const float step_coefficient = step_target > arpeggiator_envelope_
                ? synth_attack_coefficient_
                : arpeggiator_release_coefficient_;
            arpeggiator_envelope_ += step_coefficient *
                                     (step_target - arpeggiator_envelope_);
            if (!std::isfinite(arpeggiator_envelope_)) {
                arpeggiator_envelope_ = 0.0F;
            }
            arpeggiator_envelope_ = std::clamp(
                arpeggiator_envelope_, 0.0F, 1.0F);
        }

        const float envelope_target = gate_open_ && has_pitch ? 1.0F : 0.0F;
        const float envelope_coefficient = envelope_target > synth_envelope_
            ? synth_attack_coefficient_
            : synth_release_coefficient_;
        synth_envelope_ += envelope_coefficient *
                           (envelope_target - synth_envelope_);
        if (!std::isfinite(synth_envelope_)) {
            synth_envelope_ = 0.0F;
        }
        synth_envelope_ = std::clamp(synth_envelope_, 0.0F, 1.0F);

        const float oscillator = oscillator_sample();
        float synth_envelope = synth_envelope_;
        if (config_.arpeggiator_enabled) {
            synth_envelope *= arpeggiator_envelope_;
        }
        const double synth = static_cast<double>(oscillator) *
                             synth_envelope * config_.level * config_.mix;
        const double dry_gain = 1.0 - static_cast<double>(config_.mix);
        float output_left = finite_output(
            static_cast<double>(input_left) * dry_gain + synth);
        float output_right = input_right;
        if (channels == 2U) {
            output_right = finite_output(
                static_cast<double>(input_right) * dry_gain + synth);
        }

        if (parameter_transition_remaining_ > 0U &&
            last_effect_delta_valid_) {
            const float progress = static_cast<float>(
                kParameterTransitionFrames -
                parameter_transition_remaining_) /
                static_cast<float>(kParameterTransitionFrames - 1U);
            const float old_gain = 1.0F - progress;
            output_left = finite_output(
                static_cast<double>(input_left) +
                static_cast<double>(transition_old_effect_delta_[0]) *
                    old_gain +
                static_cast<double>(output_left - input_left) * progress);
            if (channels == 2U) {
                output_right = finite_output(
                    static_cast<double>(input_right) +
                    static_cast<double>(transition_old_effect_delta_[1]) *
                        old_gain +
                    static_cast<double>(output_right - input_right) *
                        progress);
            }
            --parameter_transition_remaining_;
        }

        interleaved[offset] = output_left;
        if (channels == 2U) {
            interleaved[offset + 1U] = output_right;
        }

        if (arpeggiator_running_) {
            arpeggiator_elapsed_samples_ += 1.0;
            if (arpeggiator_elapsed_samples_ >= arpeggiator_step_samples_) {
                arpeggiator_elapsed_samples_ -= arpeggiator_step_samples_;
                arpeggiator_step_ = static_cast<std::uint8_t>(
                    (arpeggiator_step_ + 1U) % config_.arpeggiator_steps);
            }
        }
    }

    const std::size_t last_offset = (frames - 1U) * channels;
    last_effect_delta_[0] = interleaved[last_offset] - final_input_left;
    if (channels == 2U) {
        last_effect_delta_[1] =
            interleaved[last_offset + 1U] - final_input_right;
    }
    last_channels_ = channels;
    last_effect_delta_valid_ = true;
}

}  // namespace tabletfx::effects
