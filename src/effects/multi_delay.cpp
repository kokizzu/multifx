#include "tabletfx/effects/multi_delay.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx {
namespace {

constexpr double kPiOverTwo = 1.57079632679489661923;
constexpr double kPi = 3.14159265358979323846;
constexpr float kTwoPi = 4.0F * static_cast<float>(kPiOverTwo);
constexpr float kMaximumSeriesFeedback = 0.9F;

float next_random_lfo_value(std::uint32_t& state) noexcept {
    state ^= state << 13U;
    state ^= state >> 17U;
    state ^= state << 5U;
    const float unit = static_cast<float>(state >> 8U) / 16777215.0F;
    return unit * 2.0F - 1.0F;
}

std::uint32_t bounded_cut_slope(std::uint32_t requested) noexcept {
    const std::uint32_t bounded = std::clamp(requested, 6U, 36U);
    return ((bounded + 3U) / 6U) * 6U;
}

} // namespace

MultiDelay::MultiDelay(float sample_rate, float max_delay_ms,
                       MultiDelayParameters parameters)
    : sample_rate_(sample_rate), requested_max_delay_ms_(max_delay_ms) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate ||
        !std::isfinite(requested_max_delay_ms_) ||
        requested_max_delay_ms_ < kMinimumDelayMs ||
        requested_max_delay_ms_ > kMaximumDelayMs) {
        throw std::invalid_argument(
            "Multi-Delay requires 8–384 kHz and a 1–2000 ms storage request");
    }

    constexpr std::size_t maximum_storage_samples =
        multi_delay_storage_limit_bytes / sizeof(float);
    constexpr std::size_t maximum_frames_by_memory =
        maximum_storage_samples / multi_delay_line_count;
    const double requested_frames = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>(requested_max_delay_ms_) / 1000.0);
    if (!std::isfinite(requested_frames) || requested_frames < 1.0 ||
        requested_frames >=
            static_cast<double>(std::numeric_limits<std::size_t>::max())) {
        throw std::length_error("Multi-Delay storage size is invalid");
    }

    capacity_frames_ = std::min(
        static_cast<std::size_t>(requested_frames) + 1U,
        maximum_frames_by_memory);
    if (capacity_frames_ < 2U ||
        capacity_frames_ > storage_.max_size() / multi_delay_line_count) {
        throw std::length_error("Multi-Delay exceeds its fixed memory cap");
    }
    storage_.assign(capacity_frames_ * multi_delay_line_count, 0.0F);
    if (storage_.capacity() > maximum_storage_samples) {
        throw std::length_error(
            "Multi-Delay allocator exceeded its fixed delay-ring storage cap");
    }

    const double maximum_comb_frames = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>(multi_delay_comb_max_time_ms) / 1000.0);
    if (!std::isfinite(maximum_comb_frames) || maximum_comb_frames < 1.0 ||
        maximum_comb_frames >=
            static_cast<double>(std::numeric_limits<std::size_t>::max())) {
        throw std::length_error("Multi-Delay Comb storage size is invalid");
    }
    comb_capacity_frames_ =
        static_cast<std::size_t>(maximum_comb_frames) + 1U;
    comb_history_.assign(comb_capacity_frames_ * multi_delay_line_count, 0.0F);
    if (comb_history_.capacity() * sizeof(float) >
        multi_delay_comb_storage_limit_bytes) {
        throw std::length_error(
            "Multi-Delay allocator exceeded the project Comb history cap");
    }

    configure(parameters);
}

float MultiDelay::bounded(float value, float fallback,
                          float minimum, float maximum) noexcept {
    if (!std::isfinite(value)) value = fallback;
    return std::clamp(value, minimum, maximum);
}

bool MultiDelay::valid_time_mode(DelayTimeMode mode) noexcept {
    switch (mode) {
    case DelayTimeMode::milliseconds:
    case DelayTimeMode::tempo_sync:
        return true;
    }
    return false;
}

bool MultiDelay::valid_division(DelayDivision division) noexcept {
    switch (division) {
    case DelayDivision::whole:
    case DelayDivision::dotted_half:
    case DelayDivision::half:
    case DelayDivision::dotted_quarter:
    case DelayDivision::quarter:
    case DelayDivision::quarter_triplet:
    case DelayDivision::dotted_eighth:
    case DelayDivision::eighth:
    case DelayDivision::eighth_triplet:
    case DelayDivision::dotted_sixteenth:
    case DelayDivision::sixteenth:
    case DelayDivision::sixteenth_triplet:
    case DelayDivision::thirty_second:
    case DelayDivision::sixty_fourth:
        return true;
    }
    return false;
}

bool MultiDelay::valid_lfo_waveform(MultiDelayLfoWaveform waveform) noexcept {
    switch (waveform) {
    case MultiDelayLfoWaveform::sine:
    case MultiDelayLfoWaveform::triangle:
    case MultiDelayLfoWaveform::square:
    case MultiDelayLfoWaveform::saw_up:
    case MultiDelayLfoWaveform::saw_down:
    case MultiDelayLfoWaveform::random:
    case MultiDelayLfoWaveform::log:
    case MultiDelayLfoWaveform::exponential:
    case MultiDelayLfoWaveform::trapezoid:
    case MultiDelayLfoWaveform::astable:
        return true;
    }
    return false;
}

float MultiDelay::lfo_waveform_value(MultiDelayLfoWaveform waveform,
                                     float phase, float sine,
                                     float random_value) noexcept {
    switch (waveform) {
    case MultiDelayLfoWaveform::sine:
        return sine;
    case MultiDelayLfoWaveform::triangle:
        return phase < 0.5F ? -1.0F + 4.0F * phase
                            : 3.0F - 4.0F * phase;
    case MultiDelayLfoWaveform::square:
        return phase < 0.5F ? 1.0F : -1.0F;
    case MultiDelayLfoWaveform::saw_up:
        return 2.0F * phase - 1.0F;
    case MultiDelayLfoWaveform::saw_down:
        return 1.0F - 2.0F * phase;
    case MultiDelayLfoWaveform::random:
        return random_value;
    case MultiDelayLfoWaveform::log:
        return 2.0F * std::log1p(9.0F * phase) / 2.302585093F - 1.0F;
    case MultiDelayLfoWaveform::exponential:
        return 2.0F * (std::exp(5.0F * phase) - 1.0F) /
                   147.413162F - 1.0F;
    case MultiDelayLfoWaveform::trapezoid:
        if (phase < 0.25F) return -1.0F + 8.0F * phase;
        if (phase < 0.75F) return 1.0F;
        return 7.0F - 8.0F * phase;
    case MultiDelayLfoWaveform::astable:
        return phase < 0.25F ? 1.0F : -1.0F;
    }
    return 0.0F;
}

float MultiDelay::beats_for_division(DelayDivision division) noexcept {
    switch (division) {
    case DelayDivision::whole: return 4.0F;
    case DelayDivision::dotted_half: return 3.0F;
    case DelayDivision::half: return 2.0F;
    case DelayDivision::dotted_quarter: return 1.5F;
    case DelayDivision::quarter: return 1.0F;
    case DelayDivision::quarter_triplet: return 2.0F / 3.0F;
    case DelayDivision::dotted_eighth: return 0.75F;
    case DelayDivision::eighth: return 0.5F;
    case DelayDivision::eighth_triplet: return 1.0F / 3.0F;
    case DelayDivision::dotted_sixteenth: return 0.375F;
    case DelayDivision::sixteenth: return 0.25F;
    case DelayDivision::sixteenth_triplet: return 1.0F / 6.0F;
    case DelayDivision::thirty_second: return 0.125F;
    case DelayDivision::sixty_fourth: return 0.0625F;
    }
    return 1.0F;
}

float MultiDelay::maximum_delay_ms() const noexcept {
    if (capacity_frames_ < 2U) return 0.0F;
    const double available = static_cast<double>(capacity_frames_ - 1U) *
                             1000.0 / static_cast<double>(sample_rate_);
    return static_cast<float>(std::min(
        static_cast<double>(requested_max_delay_ms_), available));
}

std::size_t MultiDelay::delay_samples(std::size_t line) const noexcept {
    return line < multi_delay_line_count ? delay_frames_[line] : 0U;
}

void MultiDelay::configure(MultiDelayParameters parameters) noexcept {
    const bool was_quad_tape =
        parameters_.topology == MultiDelayTopology::quad_tape;
    const std::uint32_t previous_low_cut_slope =
        parameters_.low_cut_slope_db_per_octave;
    const std::uint32_t previous_high_cut_slope =
        parameters_.high_cut_slope_db_per_octave;
    const float maximum_time = std::max(
        kMinimumDelayMs, std::min(kMaximumDelayMs, maximum_delay_ms()));
    parameters.tempo_bpm = bounded(parameters.tempo_bpm,
        parameters_.tempo_bpm, kMinimumTempoBpm, kMaximumTempoBpm);
    switch (parameters.topology) {
    case MultiDelayTopology::quad_parallel:
    case MultiDelayTopology::quad_series:
    case MultiDelayTopology::quad_diffusor:
    case MultiDelayTopology::quad_tap:
    case MultiDelayTopology::quad_tap_band:
    case MultiDelayTopology::quad_tape:
        break;
    default:
        parameters.topology = parameters_.topology;
        break;
    }
    switch (parameters.input_select) {
    case MultiDelayInputSelect::left:
    case MultiDelayInputSelect::right:
    case MultiDelayInputSelect::sum:
        break;
    default:
        parameters.input_select = parameters_.input_select;
        break;
    }
    parameters.series_feedback = bounded(parameters.series_feedback,
        parameters_.series_feedback, -kMaximumSeriesFeedback,
        kMaximumSeriesFeedback);
    parameters.series_feedback_send = std::min(
        parameters.series_feedback_send,
        static_cast<std::uint32_t>(multi_delay_line_count - 1U));
    parameters.series_feedback_return = std::min(
        parameters.series_feedback_return,
        static_cast<std::uint32_t>(multi_delay_line_count - 1U));
    parameters.master_time = bounded(parameters.master_time,
        parameters_.master_time, 0.1F, 2.0F);
    parameters.motor_speed = bounded(parameters.motor_speed,
        parameters_.motor_speed, kMinimumMotorSpeed, kMaximumMotorSpeed);
    const float motor_speed_change =
        std::abs(parameters.motor_speed - parameters_.motor_speed);
    if (motor_speed_change > 0.0F) {
        read_head_slew_per_sample_ = std::min(
            motor_speed_change, kMaximumReadHeadSlewPerSample);
    }
    const float maximum_master_feedback =
        parameters.topology == MultiDelayTopology::quad_tap ||
                parameters.topology == MultiDelayTopology::quad_tap_band ||
                parameters.topology == MultiDelayTopology::quad_tape
            ? 2.0F
            : 0.9F;
    parameters.master_feedback = bounded(parameters.master_feedback,
        parameters_.master_feedback, 0.0F, maximum_master_feedback);

    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        parameters.time_ms[line] = bounded(parameters.time_ms[line],
            parameters_.time_ms[line], kMinimumDelayMs, maximum_time);
        if (!valid_time_mode(parameters.time_mode[line])) {
            parameters.time_mode[line] = parameters_.time_mode[line];
        }
        if (!valid_division(parameters.division[line])) {
            parameters.division[line] = parameters_.division[line];
        }
        const float maximum_feedback =
            parameters.topology == MultiDelayTopology::quad_diffusor
                ? 0.9F
                : kMaximumLinkFeedback;
        parameters.feedback[line] = bounded(parameters.feedback[line],
            parameters_.feedback[line], -maximum_feedback, maximum_feedback);
        parameters.cross_feedback[line] = bounded(
            parameters.cross_feedback[line],
            parameters_.cross_feedback[line], -kMaximumLinkFeedback,
            kMaximumLinkFeedback);
        parameters.level[line] = bounded(parameters.level[line],
            parameters_.level[line], -kMaximumLevel, kMaximumLevel);
        parameters.pan[line] = bounded(parameters.pan[line],
            parameters_.pan[line], 0.0F, 1.0F);
    }

    for (std::size_t lfo = 0; lfo < multi_delay_time_lfo_count; ++lfo) {
        auto& lfo_parameters = parameters.time_lfo[lfo];
        const auto& previous = parameters_.time_lfo[lfo];
        if (!valid_lfo_waveform(lfo_parameters.waveform)) {
            lfo_parameters.waveform = previous.waveform;
        }
        lfo_parameters.phase_degrees = bounded(
            lfo_parameters.phase_degrees, previous.phase_degrees,
            kMinimumTimeLfoPhaseDegrees, kMaximumTimeLfoPhaseDegrees);
        lfo_parameters.rate_hz = bounded(
            lfo_parameters.rate_hz, previous.rate_hz,
            kMinimumTimeLfoRateHz, kMaximumTimeLfoRateHz);
        if (!valid_division(lfo_parameters.division)) {
            lfo_parameters.division = previous.division;
        }
        lfo_parameters.depth_ms = bounded(
            lfo_parameters.depth_ms, previous.depth_ms, 0.0F,
            kMaximumTimeLfoDepthMs);
    }

    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        auto& chorus = parameters.chorus_lfo[line];
        const auto& previous = parameters_.chorus_lfo[line];
        chorus.rate_hz = bounded(
            chorus.rate_hz, previous.rate_hz,
            kMinimumChorusLfoRateHz, kMaximumChorusLfoRateHz);
        chorus.depth_ms = bounded(
            chorus.depth_ms, previous.depth_ms,
            0.0F, kMaximumChorusLfoDepthMs);
    }
    parameters.master_chorus_rate_scale = bounded(
        parameters.master_chorus_rate_scale,
        parameters_.master_chorus_rate_scale,
        kMinimumMasterChorusRateScale, kMaximumMasterChorusRateScale);
    parameters.master_chorus_depth_scale = bounded(
        parameters.master_chorus_depth_scale,
        parameters_.master_chorus_depth_scale,
        0.0F, kMaximumMasterChorusDepthScale);

    const float maximum_filter_hz = std::max(
        20.0F, std::min(20000.0F, sample_rate_ * 0.45F));
    const float maximum_ring_mod_frequency_hz = std::max(
        kMinimumRingModFrequencyHz,
        std::min(20000.0F, sample_rate_ * 0.45F));
    parameters.master_ring_mod_frequency_scale = bounded(
        parameters.master_ring_mod_frequency_scale,
        parameters_.master_ring_mod_frequency_scale,
        kMinimumMasterRingModFrequencyScale,
        kMaximumMasterRingModFrequencyScale);
    parameters.master_ring_mod_mix = bounded(
        parameters.master_ring_mod_mix, parameters_.master_ring_mod_mix,
        0.0F, 1.0F);
    ring_mod_active_ = parameters.topology == MultiDelayTopology::quad_parallel ||
                       parameters.topology == MultiDelayTopology::quad_series;
    bool has_ring_mod_mix = false;
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        parameters.ring_mod_frequency_hz[line] = bounded(
            parameters.ring_mod_frequency_hz[line],
            parameters_.ring_mod_frequency_hz[line],
            kMinimumRingModFrequencyHz, maximum_ring_mod_frequency_hz);
        parameters.ring_mod_mix[line] = bounded(
            parameters.ring_mod_mix[line], parameters_.ring_mod_mix[line],
            0.0F, 1.0F);
        ring_mod_effective_mix_[line] =
            parameters.ring_mod_mix[line] * parameters.master_ring_mod_mix;
        has_ring_mod_mix = has_ring_mod_mix ||
                           ring_mod_effective_mix_[line] > 0.0F;
        const float effective_frequency = std::clamp(
            parameters.ring_mod_frequency_hz[line] *
                parameters.master_ring_mod_frequency_scale,
            kMinimumRingModFrequencyHz, maximum_ring_mod_frequency_hz);
        const float angle = kTwoPi * effective_frequency / sample_rate_;
        ring_mod_sine_increment_[line] = std::sin(angle);
        ring_mod_cosine_increment_[line] = std::cos(angle);
    }
    ring_mod_active_ = ring_mod_active_ && has_ring_mod_mix;

    parameters.master_chorus_rate_scale = bounded(
        parameters.master_chorus_rate_scale,
        parameters_.master_chorus_rate_scale,
        kMinimumMasterChorusRateScale,
        kMaximumMasterChorusRateScale);
    parameters.master_chorus_depth_scale = bounded(
        parameters.master_chorus_depth_scale,
        parameters_.master_chorus_depth_scale,
        kMinimumMasterChorusDepthScale,
        kMaximumMasterChorusDepthScale);
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        auto& chorus = parameters.chorus_lfo[line];
        const auto& previous = parameters_.chorus_lfo[line];
        chorus.rate_hz = bounded(chorus.rate_hz, previous.rate_hz,
            kMinimumChorusLfoRateHz, kMaximumChorusLfoRateHz);
        chorus.depth_ms = bounded(chorus.depth_ms, previous.depth_ms,
            0.0F, kMaximumChorusLfoDepthMs);
    }

    const float maximum_bandpass_hz = std::max(
        kMinimumBandpassFrequencyHz,
        std::min(kMaximumBandpassFrequencyHz, sample_rate_ * 0.45F));
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        parameters.bandpass_frequency_hz[line] = bounded(
            parameters.bandpass_frequency_hz[line],
            parameters_.bandpass_frequency_hz[line],
            kMinimumBandpassFrequencyHz, maximum_bandpass_hz);
        parameters.bandpass_q[line] = bounded(
            parameters.bandpass_q[line], parameters_.bandpass_q[line],
            kMinimumBandpassQ, kMaximumBandpassQ);
    }
    parameters.master_filter_frequency_scale = bounded(
        parameters.master_filter_frequency_scale,
        parameters_.master_filter_frequency_scale,
        kMinimumMasterFilterFrequencyScale,
        kMaximumMasterFilterFrequencyScale);
    parameters.master_filter_q_scale = bounded(
        parameters.master_filter_q_scale, parameters_.master_filter_q_scale,
        0.0F, kMaximumMasterFilterQScale);

    for (std::size_t side = 0; side < 2U; ++side) {
        parameters.diffusor_filter_frequency_hz[side] = bounded(
            parameters.diffusor_filter_frequency_hz[side],
            parameters_.diffusor_filter_frequency_hz[side],
            kMinimumBandpassFrequencyHz, maximum_bandpass_hz);
        parameters.diffusor_filter_q[side] = bounded(
            parameters.diffusor_filter_q[side],
            parameters_.diffusor_filter_q[side],
            0.0F, kMaximumBandpassQ);
    }
    parameters.diffusor_master_filter_frequency_scale = bounded(
        parameters.diffusor_master_filter_frequency_scale,
        parameters_.diffusor_master_filter_frequency_scale,
        kMinimumMasterFilterFrequencyScale,
        kMaximumMasterFilterFrequencyScale);
    parameters.diffusor_master_filter_q_scale = bounded(
        parameters.diffusor_master_filter_q_scale,
        parameters_.diffusor_master_filter_q_scale,
        0.0F, kMaximumMasterFilterQScale);
    parameters.diffusor_stereo_spread = bounded(
        parameters.diffusor_stereo_spread,
        parameters_.diffusor_stereo_spread, -1.0F, 1.0F);

    auto& bandpass_lfo = parameters.bandpass_lfo;
    const auto& previous_bandpass_lfo = parameters_.bandpass_lfo;
    if (!valid_lfo_waveform(bandpass_lfo.waveform)) {
        bandpass_lfo.waveform = previous_bandpass_lfo.waveform;
    }
    bandpass_lfo.phase_degrees = bounded(
        bandpass_lfo.phase_degrees, previous_bandpass_lfo.phase_degrees,
        kMinimumTimeLfoPhaseDegrees, kMaximumTimeLfoPhaseDegrees);
    bandpass_lfo.rate_hz = bounded(
        bandpass_lfo.rate_hz, previous_bandpass_lfo.rate_hz,
        kMinimumBandpassLfoRateHz, kMaximumBandpassLfoRateHz);
    if (!valid_division(bandpass_lfo.division)) {
        bandpass_lfo.division = previous_bandpass_lfo.division;
    }
    bandpass_lfo.depth_octaves = bounded(
        bandpass_lfo.depth_octaves,
        previous_bandpass_lfo.depth_octaves, 0.0F,
        kMaximumBandpassLfoDepthOctaves);
    auto& diffusor_filter_lfo = parameters.diffusor_filter_lfo;
    const auto& previous_diffusor_filter_lfo =
        parameters_.diffusor_filter_lfo;
    if (!valid_lfo_waveform(diffusor_filter_lfo.waveform)) {
        diffusor_filter_lfo.waveform =
            previous_diffusor_filter_lfo.waveform;
    }
    diffusor_filter_lfo.phase_degrees = bounded(
        diffusor_filter_lfo.phase_degrees,
        previous_diffusor_filter_lfo.phase_degrees,
        kMinimumTimeLfoPhaseDegrees, kMaximumTimeLfoPhaseDegrees);
    diffusor_filter_lfo.rate_hz = bounded(
        diffusor_filter_lfo.rate_hz,
        previous_diffusor_filter_lfo.rate_hz,
        kMinimumBandpassLfoRateHz, kMaximumBandpassLfoRateHz);
    if (!valid_division(diffusor_filter_lfo.division)) {
        diffusor_filter_lfo.division =
            previous_diffusor_filter_lfo.division;
    }
    diffusor_filter_lfo.depth_octaves = bounded(
        diffusor_filter_lfo.depth_octaves,
        previous_diffusor_filter_lfo.depth_octaves, 0.0F,
        kMaximumBandpassLfoDepthOctaves);
    const bool was_diffusor_swell_active = diffusor_swell_active_;
    parameters.diffusor_swell_threshold_db = bounded(
        parameters.diffusor_swell_threshold_db,
        parameters_.diffusor_swell_threshold_db,
        kMinimumDiffusorSwellThresholdDb,
        kMaximumDiffusorSwellThresholdDb);
    parameters.diffusor_swell_attack_ms = bounded(
        parameters.diffusor_swell_attack_ms,
        parameters_.diffusor_swell_attack_ms,
        kMinimumDiffusorSwellTimeMs, kMaximumDiffusorSwellTimeMs);
    parameters.diffusor_swell_release_ms = bounded(
        parameters.diffusor_swell_release_ms,
        parameters_.diffusor_swell_release_ms,
        kMinimumDiffusorSwellTimeMs, kMaximumDiffusorSwellTimeMs);
    diffusor_swell_active_ =
        parameters.topology == MultiDelayTopology::quad_diffusor &&
        parameters.diffusor_swell_enabled;
    if (!diffusor_swell_active_ || !was_diffusor_swell_active) {
        diffusor_swell_envelope_ = 0.0F;
    }
    const bool filter_lfo_phase_changed =
        parameters.topology == MultiDelayTopology::quad_diffusor
            ? diffusor_filter_lfo.phase_degrees !=
                  previous_diffusor_filter_lfo.phase_degrees
            : bandpass_lfo.phase_degrees !=
                  previous_bandpass_lfo.phase_degrees;

    const bool was_comb_filter_active = comb_filter_active_;
    const MultiDelayCombType previous_comb_type = parameters_.comb_type;
    const bool comb_topology_supported =
        parameters.topology == MultiDelayTopology::quad_parallel ||
        parameters.topology == MultiDelayTopology::quad_series;
    switch (parameters.comb_type) {
    case MultiDelayCombType::feedback:
    case MultiDelayCombType::feedforward:
        break;
    default:
        parameters.comb_type = parameters_.comb_type;
        break;
    }
    parameters.master_comb_time_scale = bounded(
        parameters.master_comb_time_scale,
        parameters_.master_comb_time_scale,
        kMinimumMasterCombTimeScale, kMaximumMasterCombTimeScale);
    parameters.master_comb_depth = bounded(
        parameters.master_comb_depth, parameters_.master_comb_depth,
        0.0F, 1.0F);
    bool has_comb_feedback = false;
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        const bool was_line_active = comb_line_active_[line];
        parameters.comb_time_ms[line] = bounded(
            parameters.comb_time_ms[line], parameters_.comb_time_ms[line],
            kMinimumCombTimeMs, kMaximumCombTimeMs);
        parameters.comb_feedback[line] = bounded(
            parameters.comb_feedback[line], parameters_.comb_feedback[line],
            -kMaximumCombFeedback, kMaximumCombFeedback);
        const float effective_time_ms =
            parameters.comb_time_ms[line] *
            parameters.master_comb_time_scale;
        const long requested_comb_frames = std::lround(
            static_cast<double>(effective_time_ms) *
            static_cast<double>(sample_rate_) / 1000.0);
        const long maximum_comb_frames =
            static_cast<long>(comb_capacity_frames_ - 1U);
        comb_delay_frames_[line] = static_cast<std::size_t>(std::clamp(
            requested_comb_frames, 1L, maximum_comb_frames));
        comb_feedback_gain_[line] = parameters.comb_feedback[line] *
            parameters.master_comb_depth * kMaximumEffectiveCombFeedback;
        comb_line_active_[line] = comb_topology_supported &&
                                  comb_feedback_gain_[line] != 0.0F;
        has_comb_feedback = has_comb_feedback || comb_line_active_[line];
        if (was_line_active != comb_line_active_[line]) {
            const std::size_t begin = line * comb_capacity_frames_;
            std::fill(comb_history_.begin() +
                          static_cast<std::ptrdiff_t>(begin),
                      comb_history_.begin() + static_cast<std::ptrdiff_t>(
                          begin + comb_capacity_frames_), 0.0F);
        }
    }
    comb_filter_active_ = has_comb_feedback;
    if ((!was_comb_filter_active && comb_filter_active_) ||
        (comb_filter_active_ && parameters.comb_type != previous_comb_type)) {
        std::fill(comb_history_.begin(), comb_history_.end(), 0.0F);
        comb_write_frame_ = 0U;
    }

    const bool was_ducker_active = ducker_active_;
    parameters.ducker_threshold_db = bounded(
        parameters.ducker_threshold_db, parameters_.ducker_threshold_db,
        kMinimumDuckerThresholdDb, kMaximumDuckerThresholdDb);
    parameters.ducker_attenuation_db = bounded(
        parameters.ducker_attenuation_db,
        parameters_.ducker_attenuation_db,
        0.0F, kMaximumDuckerAttenuationDb);
    parameters.ducker_release_ms = bounded(
        parameters.ducker_release_ms, parameters_.ducker_release_ms,
        kMinimumDuckerReleaseMs, kMaximumDuckerReleaseMs);
    const bool ducker_topology_supported =
        parameters.topology == MultiDelayTopology::quad_tap ||
        parameters.topology == MultiDelayTopology::quad_parallel ||
        parameters.topology == MultiDelayTopology::quad_series;
    ducker_active_ = ducker_topology_supported &&
                     parameters.ducker_attenuation_db > 0.0F;
    if (!ducker_active_ || !was_ducker_active) {
        ducker_envelope_ = 0.0F;
        ducker_gain_ = 1.0F;
    }

    parameters.low_cut_hz = bounded(parameters.low_cut_hz,
        parameters_.low_cut_hz, 0.0F, maximum_filter_hz);
    parameters.high_cut_hz = bounded(parameters.high_cut_hz,
        parameters_.high_cut_hz, 20.0F, maximum_filter_hz);
    if (parameters.low_cut_hz > 0.0F &&
        parameters.high_cut_hz < parameters.low_cut_hz) {
        parameters.high_cut_hz = parameters.low_cut_hz;
    }
    parameters.low_cut_slope_db_per_octave = bounded_cut_slope(
        parameters.low_cut_slope_db_per_octave);
    parameters.high_cut_slope_db_per_octave = bounded_cut_slope(
        parameters.high_cut_slope_db_per_octave);
    const bool low_cut_slope_changed =
        parameters.low_cut_slope_db_per_octave != previous_low_cut_slope;
    const bool high_cut_slope_changed =
        parameters.high_cut_slope_db_per_octave != previous_high_cut_slope;
    if (low_cut_slope_changed) low_cut_slope_state_.fill({});
    if (high_cut_slope_changed) high_cut_slope_state_.fill({});
    parameters.input_gain_db = bounded(parameters.input_gain_db,
        parameters_.input_gain_db, -24.0F, 24.0F);
    parameters.mix = bounded(parameters.mix, parameters_.mix, 0.0F, 1.0F);
    parameters.global_mix_offset = bounded(parameters.global_mix_offset,
        parameters_.global_mix_offset, -0.5F, 0.5F);
    parameters.level_db = bounded(parameters.level_db,
        parameters_.level_db, -24.0F, 12.0F);
    parameters.echo_drive_db = bounded(parameters.echo_drive_db,
        parameters_.echo_drive_db, 0.0F, kMaximumEchoDriveDb);
    const float requested_echo_drive_gain = static_cast<float>(std::pow(
        10.0, static_cast<double>(parameters.echo_drive_db) / 20.0));
    const float requested_echo_drive_mix =
        parameters.echo_drive_enabled ? 1.0F : 0.0F;
    if (parameters.echo_drive_enabled != parameters_.echo_drive_enabled ||
        requested_echo_drive_gain != echo_drive_target_gain_) {
        echo_drive_target_mix_ = requested_echo_drive_mix;
        echo_drive_target_gain_ = requested_echo_drive_gain;
        if (echo_drive_target_mix_ == 0.0F && echo_drive_mix_ == 0.0F) {
            // Amount edits while inactive are inaudible and need no ramp.
            echo_drive_gain_ = echo_drive_target_gain_;
            echo_drive_mix_step_ = 0.0F;
            echo_drive_gain_step_ = 0.0F;
            echo_drive_transition_remaining_ = 0U;
        } else {
            echo_drive_transition_remaining_ = kEchoDriveTransitionFrames;
            const float transition_frames =
                static_cast<float>(kEchoDriveTransitionFrames);
            echo_drive_mix_step_ =
                (echo_drive_target_mix_ - echo_drive_mix_) /
                transition_frames;
            echo_drive_gain_step_ =
                (echo_drive_target_gain_ - echo_drive_gain_) /
                transition_frames;
        }
    }
    const float requested_direct_path_gain =
        parameters.kill_dry ? 0.0F : 1.0F;
    const float current_direct_path_target = parameters_.kill_dry
        ? 0.0F : 1.0F;
    if (requested_direct_path_gain != current_direct_path_target) {
        if (!processing_started_) {
            direct_path_gain_ = requested_direct_path_gain;
            direct_path_gain_step_ = 0.0F;
            kill_dry_transition_remaining_ = 0U;
        } else {
            direct_path_gain_step_ =
                (requested_direct_path_gain - direct_path_gain_) /
                static_cast<float>(kKillDryTransitionFrames);
            kill_dry_transition_remaining_ = kKillDryTransitionFrames;
        }
    }
    parameters_ = parameters;
    prepare_bandpass_filter_lfo(filter_lfo_phase_changed);
    prepare_bandpass_filters();
    prepare_diffusor_output_filters();
    effective_mix_ = parameters_.global_mix_enabled
        ? std::clamp(parameters_.mix + parameters_.global_mix_offset,
                     0.0F, 1.0F)
        : parameters_.mix;
    effective_dry_gain_ = (1.0F - effective_mix_) * direct_path_gain_;

    input_gain_linear_ = static_cast<float>(std::pow(
        10.0, static_cast<double>(parameters_.input_gain_db) / 20.0));
    ducker_threshold_linear_ = static_cast<float>(std::pow(
        10.0, static_cast<double>(parameters_.ducker_threshold_db) / 20.0));
    ducker_attenuation_linear_ = static_cast<float>(std::pow(
        10.0, -static_cast<double>(parameters_.ducker_attenuation_db) / 20.0));
    ducker_attack_coefficient_ = std::exp(
        -1.0F / (kDuckerAttackSeconds * sample_rate_));
    ducker_release_coefficient_ = std::exp(
        -1.0F / (parameters_.ducker_release_ms * 0.001F * sample_rate_));
    diffusor_swell_threshold_linear_ = static_cast<float>(std::pow(
        10.0, static_cast<double>(parameters_.diffusor_swell_threshold_db) /
                  20.0));
    const float diffusor_swell_top = std::max(
        0.25F, diffusor_swell_threshold_linear_ * 4.0F);
    diffusor_swell_gain_inverse_range_ = 1.0F / std::max(
        1.0e-4F,
        diffusor_swell_top - diffusor_swell_threshold_linear_);
    diffusor_swell_attack_coefficient_ = std::exp(
        -1.0F / (parameters_.diffusor_swell_attack_ms * 0.001F *
                 sample_rate_));
    diffusor_swell_release_coefficient_ = std::exp(
        -1.0F / (parameters_.diffusor_swell_release_ms * 0.001F *
                 sample_rate_));
    output_level_linear_ = static_cast<float>(std::pow(
        10.0, static_cast<double>(parameters_.level_db) / 20.0));
    low_cut_enabled_ = parameters_.low_cut_hz > 0.0F;
    low_cut_alpha_ = low_cut_enabled_
        ? std::exp(-2.0F * static_cast<float>(kPiOverTwo) * 2.0F *
                   parameters_.low_cut_hz / sample_rate_)
        : 0.0F;
    high_cut_coefficient_ = 1.0F - std::exp(
        -2.0F * static_cast<float>(kPiOverTwo) * 2.0F *
        parameters_.high_cut_hz / sample_rate_);
    prepare_cut_filter_coefficients();

    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        line_gains_[line] = parameters_.level[line];
        const float pan = parameters_.pan[line];
        const double angle = static_cast<double>(pan) * kPiOverTwo;
        left_gains_[line] = static_cast<float>(std::cos(angle));
        right_gains_[line] = static_cast<float>(std::sin(angle));
    }
    update_line_times(!was_quad_tape &&
                      parameters_.topology == MultiDelayTopology::quad_tape);
    prepare_time_lfos();
    prepare_chorus_lfos();
}

void MultiDelay::update_line_times(bool initialize_tape_heads) noexcept {
    const float maximum_time = std::max(
        kMinimumDelayMs, std::min(kMaximumDelayMs, maximum_delay_ms()));
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        float time_ms = parameters_.time_ms[line];
        if (parameters_.time_mode[line] == DelayTimeMode::tempo_sync) {
            time_ms = 60000.0F / parameters_.tempo_bpm *
                      beats_for_division(parameters_.division[line]);
        }
        if (parameters_.topology == MultiDelayTopology::quad_diffusor ||
            parameters_.topology == MultiDelayTopology::quad_tap ||
            parameters_.topology == MultiDelayTopology::quad_tap_band ||
            parameters_.topology == MultiDelayTopology::quad_tape) {
            time_ms *= parameters_.master_time;
        }
        if (parameters_.topology == MultiDelayTopology::quad_tape) {
            time_ms /= parameters_.motor_speed;
        }
        time_ms = std::clamp(time_ms, kMinimumDelayMs, maximum_time);
        const double requested_frames = std::round(
            static_cast<double>(sample_rate_) *
            static_cast<double>(time_ms) / 1000.0);
        delay_frames_[line] = std::clamp<std::size_t>(
            static_cast<std::size_t>(std::max(1.0, requested_frames)),
            1U, capacity_frames_ - 1U);
        if (parameters_.topology != MultiDelayTopology::quad_tape ||
            initialize_tape_heads) {
            read_delay_frames_[line] = static_cast<float>(delay_frames_[line]);
        }
    }
}

std::size_t MultiDelay::read_frame(std::size_t delay,
                                   std::size_t line) const noexcept {
    const std::size_t offset = std::min(delay, capacity_frames_ - 1U);
    const std::size_t frame = write_frame_ >= offset
        ? write_frame_ - offset
        : write_frame_ + capacity_frames_ - offset;
    return line * capacity_frames_ + frame;
}

float MultiDelay::read_interpolated(float delay,
                                    std::size_t line) const noexcept {
    const float bounded_delay = std::clamp(
        delay, 1.0F, static_cast<float>(capacity_frames_ - 1U));
    const std::size_t whole_delay = static_cast<std::size_t>(bounded_delay);
    const float fraction = bounded_delay - static_cast<float>(whole_delay);
    const float nearer = storage_[read_frame(whole_delay, line)];
    const std::size_t farther_delay = std::min(whole_delay + 1U,
                                                capacity_frames_ - 1U);
    const float farther = storage_[read_frame(farther_delay, line)];
    return nearer + fraction * (farther - nearer);
}

float MultiDelay::read_voice_delay(std::size_t line) const noexcept {
    if (line >= multi_delay_line_count) return 0.0F;
    float offset_frames = time_lfo_active_
        ? time_lfo_offset_frames(line)
        : 0.0F;
    const bool chorus_enabled = chorus_lfo_active_ &&
        parameters_.chorus_lfo[line].depth_ms > 0.0F;
    if (chorus_enabled) {
        offset_frames += chorus_lfo_offset_frames(line);
    }
    if (time_lfo_active_ || chorus_enabled) {
        return read_interpolated(
            static_cast<float>(delay_frames_[line]) + offset_frames, line);
    }
    return storage_[read_frame(delay_frames_[line], line)];
}

void MultiDelay::prepare_chorus_lfos() noexcept {
    constexpr float two_pi = 4.0F * static_cast<float>(kPiOverTwo);
    chorus_lfo_active_ = false;
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        const auto& parameters = parameters_.chorus_lfo[line];
        const float rate_hz = std::clamp(
            parameters.rate_hz * parameters_.master_chorus_rate_scale,
            kMinimumChorusLfoRateHz,
            kMaximumChorusLfoRateHz);
        const float phase = two_pi * static_cast<float>(line) /
                            static_cast<float>(multi_delay_line_count);
        const float step_radians = two_pi * rate_hz / sample_rate_;
        const float depth_ms = std::clamp(
            parameters.depth_ms * parameters_.master_chorus_depth_scale,
            0.0F, kMaximumChorusLfoDepthMs);
        chorus_lfo_depth_frames_[line] = depth_ms * sample_rate_ / 1000.0F;
        if (!chorus_lfo_initialized_) {
            chorus_lfo_sine_[line] = std::sin(phase);
            chorus_lfo_cosine_[line] = std::cos(phase);
            chorus_lfo_normalization_counter_[line] = 0U;
        }
        chorus_lfo_sine_increment_[line] = std::sin(step_radians);
        chorus_lfo_cosine_increment_[line] = std::cos(step_radians);
        chorus_lfo_active_ = chorus_lfo_active_ ||
            (parameters_.topology != MultiDelayTopology::quad_tape &&
             depth_ms > 0.0F);
    }
    chorus_lfo_initialized_ = true;
}

float MultiDelay::chorus_lfo_offset_frames(std::size_t line) const noexcept {
    if (line >= multi_delay_line_count) return 0.0F;
    const float unipolar_phase = 0.5F + 0.5F * chorus_lfo_sine_[line];
    return unipolar_phase * chorus_lfo_depth_frames_[line];
}

void MultiDelay::advance_chorus_lfos() noexcept {
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        if (chorus_lfo_depth_frames_[line] <= 0.0F) continue;
        const float sine = chorus_lfo_sine_[line];
        const float cosine = chorus_lfo_cosine_[line];
        chorus_lfo_sine_[line] =
            sine * chorus_lfo_cosine_increment_[line] +
            cosine * chorus_lfo_sine_increment_[line];
        chorus_lfo_cosine_[line] =
            cosine * chorus_lfo_cosine_increment_[line] -
            sine * chorus_lfo_sine_increment_[line];

        auto& counter = chorus_lfo_normalization_counter_[line];
        ++counter;
        if (counter >= 1024U) {
            const float magnitude = std::sqrt(
                chorus_lfo_sine_[line] * chorus_lfo_sine_[line] +
                chorus_lfo_cosine_[line] * chorus_lfo_cosine_[line]);
            if (magnitude > 0.0F) {
                chorus_lfo_sine_[line] /= magnitude;
                chorus_lfo_cosine_[line] /= magnitude;
            }
            counter = 0U;
        }
    }
}

void MultiDelay::prepare_time_lfos() noexcept {
    constexpr float two_pi = 4.0F * static_cast<float>(kPiOverTwo);
    time_lfo_active_ = false;
    for (std::size_t lfo = 0; lfo < multi_delay_time_lfo_count; ++lfo) {
        const auto& parameters = parameters_.time_lfo[lfo];
        float rate_hz = parameters.tempo_sync
            ? parameters_.tempo_bpm /
                  (60.0F * beats_for_division(parameters.division))
            : parameters.rate_hz;
        const float maximum_rate_hz = parameters.tempo_sync
            ? kMaximumTimeLfoSyncRateHz
            : kMaximumTimeLfoRateHz;
        rate_hz = std::clamp(rate_hz, kMinimumTimeLfoRateHz,
                             maximum_rate_hz);
        const float phase_increment = rate_hz / sample_rate_;
        time_lfo_phase_increment_[lfo] = phase_increment;
        const float step_radians = two_pi * phase_increment;
        time_lfo_sine_increment_[lfo] = std::sin(step_radians);
        time_lfo_cosine_increment_[lfo] = std::cos(step_radians);
        time_lfo_depth_frames_[lfo] =
            parameters.depth_ms * sample_rate_ / 1000.0F;
        time_lfo_active_ = time_lfo_active_ || parameters.depth_ms > 0.0F;
        time_lfo_normalization_counter_[lfo] = 0U;

        for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
            if (time_lfo_random_state_[lfo][line] == 0U) {
                std::uint32_t seed = 0xA341316CU ^
                    (static_cast<std::uint32_t>(lfo + 1U) * 0x9E3779B9U) ^
                    (static_cast<std::uint32_t>(line + 1U) * 0x85EBCA6BU);
                if (seed == 0U) seed = 1U;
                time_lfo_random_state_[lfo][line] = seed;
                time_lfo_random_value_[lfo][line] =
                    next_random_lfo_value(time_lfo_random_state_[lfo][line]);
            }
            float phase_offset_degrees = 0.0F;
            if (line == 1U) {
                phase_offset_degrees = parameters.phase_degrees;
            } else if (line == 2U) {
                phase_offset_degrees = 180.0F;
            } else if (line == 3U) {
                phase_offset_degrees = parameters.phase_degrees + 180.0F;
            }
            float phase = time_lfo_base_phase_[lfo] +
                          phase_offset_degrees / 360.0F;
            phase -= std::floor(phase);
            time_lfo_tap_phase_[lfo][line] = phase;
            const float radians = two_pi * phase;
            time_lfo_tap_sine_[lfo][line] = std::sin(radians);
            time_lfo_tap_cosine_[lfo][line] = std::cos(radians);
        }
    }
}

void MultiDelay::reset_time_lfos() noexcept {
    time_lfo_base_phase_.fill(0.0F);
    time_lfo_normalization_counter_.fill(0U);
    for (std::size_t lfo = 0; lfo < multi_delay_time_lfo_count; ++lfo) {
        time_lfo_random_state_[lfo].fill(0U);
        time_lfo_random_value_[lfo].fill(0.0F);
    }
    prepare_time_lfos();
}

float MultiDelay::time_lfo_waveform_value(std::size_t lfo,
                                          std::size_t line) const noexcept {
    if (lfo >= multi_delay_time_lfo_count ||
        line >= multi_delay_line_count) {
        return 0.0F;
    }
    const float phase = time_lfo_tap_phase_[lfo][line];
    return lfo_waveform_value(parameters_.time_lfo[lfo].waveform, phase,
                              time_lfo_tap_sine_[lfo][line],
                              time_lfo_random_value_[lfo][line]);
}

float MultiDelay::time_lfo_offset_frames(std::size_t line) const noexcept {
    float offset_frames = 0.0F;
    for (std::size_t lfo = 0; lfo < multi_delay_time_lfo_count; ++lfo) {
        offset_frames += time_lfo_depth_frames_[lfo] *
                         time_lfo_waveform_value(lfo, line);
    }
    return offset_frames;
}

void MultiDelay::advance_time_lfos() noexcept {
    for (std::size_t lfo = 0; lfo < multi_delay_time_lfo_count; ++lfo) {
        const float increment = time_lfo_phase_increment_[lfo];
        time_lfo_base_phase_[lfo] += increment;
        if (time_lfo_base_phase_[lfo] >= 1.0F) {
            time_lfo_base_phase_[lfo] -= 1.0F;
        }

        for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
            float& phase = time_lfo_tap_phase_[lfo][line];
            phase += increment;
            if (phase >= 1.0F) {
                phase -= 1.0F;
                if (parameters_.time_lfo[lfo].waveform ==
                    MultiDelayLfoWaveform::random) {
                    time_lfo_random_value_[lfo][line] =
                        next_random_lfo_value(time_lfo_random_state_[lfo][line]);
                }
            }
            const float old_sine = time_lfo_tap_sine_[lfo][line];
            time_lfo_tap_sine_[lfo][line] =
                old_sine * time_lfo_cosine_increment_[lfo] +
                time_lfo_tap_cosine_[lfo][line] *
                    time_lfo_sine_increment_[lfo];
            time_lfo_tap_cosine_[lfo][line] =
                time_lfo_tap_cosine_[lfo][line] *
                    time_lfo_cosine_increment_[lfo] -
                old_sine * time_lfo_sine_increment_[lfo];
        }

        if (++time_lfo_normalization_counter_[lfo] == 4096U) {
            for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
                const float sine = time_lfo_tap_sine_[lfo][line];
                const float cosine = time_lfo_tap_cosine_[lfo][line];
                const float magnitude_squared = sine * sine + cosine * cosine;
                if (std::isfinite(magnitude_squared) &&
                    magnitude_squared > 0.0F) {
                    const float inverse_magnitude =
                        1.0F / std::sqrt(magnitude_squared);
                    time_lfo_tap_sine_[lfo][line] *= inverse_magnitude;
                    time_lfo_tap_cosine_[lfo][line] *= inverse_magnitude;
                } else {
                    time_lfo_tap_sine_[lfo][line] = 0.0F;
                    time_lfo_tap_cosine_[lfo][line] = 1.0F;
                }
            }
            time_lfo_normalization_counter_[lfo] = 0U;
        }
    }
}

float MultiDelay::apply_ring_modulation(float input,
                                        std::size_t line) const noexcept {
    if (line >= multi_delay_line_count) return input;
    const float mix = ring_mod_effective_mix_[line];
    if (mix <= 0.0F) return input;
    const float modulated = input * ring_mod_sine_[line];
    return input * (1.0F - mix) + modulated * mix;
}

void MultiDelay::advance_ring_modulators() noexcept {
    ++ring_mod_normalization_counter_;
    const bool normalize = ring_mod_normalization_counter_ >= 1024U;
    if (normalize) ring_mod_normalization_counter_ = 0U;
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        if (parameters_.ring_mod_mix[line] <= 0.0F) continue;
        const float sine = ring_mod_sine_[line];
        const float cosine = ring_mod_cosine_[line];
        ring_mod_sine_[line] =
            sine * ring_mod_cosine_increment_[line] +
            cosine * ring_mod_sine_increment_[line];
        ring_mod_cosine_[line] =
            cosine * ring_mod_cosine_increment_[line] -
            sine * ring_mod_sine_increment_[line];
        if (normalize) {
            const float magnitude = std::sqrt(
                ring_mod_sine_[line] * ring_mod_sine_[line] +
                ring_mod_cosine_[line] * ring_mod_cosine_[line]);
            if (std::isfinite(magnitude) && magnitude > 1.0e-12F) {
                const float inverse_magnitude = 1.0F / magnitude;
                ring_mod_sine_[line] *= inverse_magnitude;
                ring_mod_cosine_[line] *= inverse_magnitude;
            } else {
                ring_mod_sine_[line] = 0.0F;
                ring_mod_cosine_[line] = 1.0F;
            }
        }
    }
}

float MultiDelay::filter_line(float input, std::size_t line) noexcept {
    float value = input;
    if (low_cut_enabled_) {
        if (parameters_.low_cut_slope_db_per_octave == 6U) {
            const float high_pass = low_cut_alpha_ *
                (low_cut_output_[line] + value - low_cut_input_[line]);
            low_cut_input_[line] = value;
            low_cut_output_[line] = high_pass;
            value = high_pass;
        } else {
            value = apply_cut_filter(value, low_cut_slope_coefficients_,
                low_cut_slope_state_[line], low_cut_slope_section_count_);
        }
    }
    if (parameters_.high_cut_slope_db_per_octave == 6U) {
        high_cut_output_[line] += high_cut_coefficient_ *
            (value - high_cut_output_[line]);
        value = high_cut_output_[line];
    } else {
        value = apply_cut_filter(value, high_cut_slope_coefficients_,
            high_cut_slope_state_[line], high_cut_slope_section_count_);
    }
    if (std::isfinite(value)) return value;
    low_cut_slope_state_[line].fill({});
    high_cut_slope_state_[line].fill({});
    low_cut_input_[line] = 0.0F;
    low_cut_output_[line] = 0.0F;
    high_cut_output_[line] = 0.0F;
    return 0.0F;
}

void MultiDelay::prepare_cut_filter_coefficients() noexcept {
    const auto prepare = [this](std::uint32_t slope_db_per_octave,
                                float cutoff_hz, bool high_pass,
                                std::array<BandpassCoefficients, 3U>& output) {
        output.fill(BandpassCoefficients{});
        const std::uint32_t order = slope_db_per_octave / 6U;
        if (order <= 1U || cutoff_hz <= 0.0F) return std::uint8_t{0U};
        const double cutoff = std::clamp(
            static_cast<double>(cutoff_hz), 1.0,
            static_cast<double>(sample_rate_) * 0.45);
        const double k = std::tan(kPi * cutoff /
                                  static_cast<double>(sample_rate_));
        std::uint8_t section = 0U;
        if ((order & 1U) != 0U) {
            const double denominator = 1.0 + k;
            const double b0 = high_pass ? 1.0 / denominator
                                        : k / denominator;
            output[section++] = {
                static_cast<float>(b0),
                static_cast<float>(high_pass ? -b0 : b0), 0.0F,
                static_cast<float>((k - 1.0) / denominator), 0.0F};
        }
        const std::uint32_t biquad_count = order / 2U;
        for (std::uint32_t index = 0U; index < biquad_count; ++index) {
            const double angle =
                (2.0 * static_cast<double>(index) + 1.0) * kPi /
                (2.0 * static_cast<double>(order));
            const double q = 1.0 / (2.0 * std::sin(angle));
            const double norm = 1.0 / (1.0 + k / q + k * k);
            const double b0 = high_pass ? norm : k * k * norm;
            const double b1 = high_pass ? -2.0 * norm : 2.0 * b0;
            const double b2 = b0;
            const double a1 = 2.0 * (k * k - 1.0) * norm;
            const double a2 = (1.0 - k / q + k * k) * norm;
            output[section++] = {
                static_cast<float>(b0), static_cast<float>(b1),
                static_cast<float>(b2), static_cast<float>(a1),
                static_cast<float>(a2)};
        }
        return section;
    };
    low_cut_slope_section_count_ = prepare(
        parameters_.low_cut_slope_db_per_octave, parameters_.low_cut_hz,
        true, low_cut_slope_coefficients_);
    high_cut_slope_section_count_ = prepare(
        parameters_.high_cut_slope_db_per_octave, parameters_.high_cut_hz,
        false, high_cut_slope_coefficients_);
}

float MultiDelay::apply_cut_filter(
    float input,
    const std::array<BandpassCoefficients, 3U>& coefficients,
    std::array<BandpassState, 3U>& states,
    std::uint8_t section_count) noexcept {
    float value = input;
    for (std::uint8_t section = 0U; section < section_count; ++section) {
        const auto& coefficient = coefficients[section];
        auto& state = states[section];
        const float output = coefficient.b0 * value + state.z1;
        state.z1 = coefficient.b1 * value - coefficient.a1 * output + state.z2;
        state.z2 = coefficient.b2 * value - coefficient.a2 * output;
        value = output;
    }
    return value;
}

void MultiDelay::prepare_bandpass_filters() noexcept {
    const bool supported =
        parameters_.topology != MultiDelayTopology::quad_diffusor;
    const bool output_only =
        parameters_.topology == MultiDelayTopology::quad_tap_band;
    if (output_only != bandpass_output_only_) {
        bandpass_state_.fill({});
        bandpass_output_only_ = output_only;
    }
    bandpass_lfo_active_ = false;
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        const bool enabled = supported && parameters_.master_filter_q_scale > 0.0F;
        if (!enabled && bandpass_enabled_[line]) {
            bandpass_state_[line] = {};
        }
        bandpass_enabled_[line] = enabled;
        bool feedback_route = false;
        if (enabled && !output_only) {
            switch (parameters_.topology) {
            case MultiDelayTopology::quad_parallel:
                feedback_route = parameters_.feedback[line] != 0.0F ||
                                 parameters_.cross_feedback[line] != 0.0F;
                break;
            case MultiDelayTopology::quad_series:
                feedback_route = parameters_.series_feedback != 0.0F;
                break;
            case MultiDelayTopology::quad_tap:
            case MultiDelayTopology::quad_tape:
                feedback_route = parameters_.feedback[line] != 0.0F;
                break;
            case MultiDelayTopology::quad_diffusor:
            case MultiDelayTopology::quad_tap_band:
                break;
            }
        }
        if (!feedback_route && bandpass_feedback_enabled_[line]) {
            bandpass_state_[line] = {};
        }
        bandpass_feedback_enabled_[line] = feedback_route;
        if (!enabled) continue;
        bandpass_lfo_active_ = bandpass_lfo_active_ ||
            (parameters_.bandpass_lfo.depth_octaves > 0.0F &&
             (output_only || feedback_route));
        update_bandpass_coefficients(line);
    }
}

void MultiDelay::prepare_bandpass_filter_lfo(bool phase_changed) noexcept {
    const bool diffusor_scope =
        parameters_.topology == MultiDelayTopology::quad_diffusor;
    if (diffusor_scope != bandpass_lfo_uses_diffusor_) {
        bandpass_lfo_uses_diffusor_ = diffusor_scope;
        phase_changed = true;
        bandpass_lfo_update_counter_ = 0U;
    }
    const auto& parameters = diffusor_scope
        ? parameters_.diffusor_filter_lfo
        : parameters_.bandpass_lfo;
    float rate_hz = parameters.tempo_sync
        ? parameters_.tempo_bpm /
              (60.0F * beats_for_division(parameters.division))
        : parameters.rate_hz;
    const float maximum_rate_hz = parameters.tempo_sync
        ? kMaximumTimeLfoSyncRateHz
        : kMaximumBandpassLfoRateHz;
    rate_hz = std::clamp(rate_hz, kMinimumBandpassLfoRateHz,
                         maximum_rate_hz);
    bandpass_lfo_phase_increment_ = rate_hz / sample_rate_;

    if (!bandpass_lfo_initialized_ || phase_changed) {
        for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
            float phase_offset_degrees = 0.0F;
            if (line == 1U) {
                phase_offset_degrees = parameters.phase_degrees;
            } else if (line == 2U) {
                phase_offset_degrees = 180.0F;
            } else if (line == 3U) {
                phase_offset_degrees = parameters.phase_degrees + 180.0F;
            }
            float phase = bandpass_lfo_base_phase_ +
                          phase_offset_degrees / 360.0F;
            phase -= std::floor(phase);
            bandpass_lfo_tap_phase_[line] = phase;
            if (bandpass_lfo_random_state_[line] == 0U) {
                std::uint32_t seed = 0xC2B2AE35U ^
                    (static_cast<std::uint32_t>(line + 1U) * 0x27D4EB2FU);
                if (seed == 0U) seed = 1U;
                bandpass_lfo_random_state_[line] = seed;
                bandpass_lfo_random_value_[line] = next_random_lfo_value(
                    bandpass_lfo_random_state_[line]);
            }
        }
        bandpass_lfo_initialized_ = true;
    }
}

float MultiDelay::bandpass_lfo_waveform_value(std::size_t line) const noexcept {
    if (line >= multi_delay_line_count) return 0.0F;
    const auto& parameters =
        parameters_.topology == MultiDelayTopology::quad_diffusor
            ? parameters_.diffusor_filter_lfo
            : parameters_.bandpass_lfo;
    const auto waveform = parameters.waveform;
    const float phase = bandpass_lfo_tap_phase_[line];
    const float sine = waveform == MultiDelayLfoWaveform::sine
        ? std::sin(kTwoPi * phase)
        : 0.0F;
    return lfo_waveform_value(waveform, phase, sine,
                              bandpass_lfo_random_value_[line]);
}

void MultiDelay::update_bandpass_coefficients(std::size_t line) noexcept {
    if (line >= multi_delay_line_count) return;
    const float maximum_frequency = std::max(
        kMinimumBandpassFrequencyHz,
        std::min(kMaximumBandpassFrequencyHz, sample_rate_ * 0.45F));
    const float base_frequency = std::clamp(
        parameters_.bandpass_frequency_hz[line] *
            parameters_.master_filter_frequency_scale,
        kMinimumBandpassFrequencyHz, maximum_frequency);
    const float modulation_octaves =
        parameters_.bandpass_lfo.depth_octaves > 0.0F
            ? bandpass_lfo_waveform_value(line) *
                  parameters_.bandpass_lfo.depth_octaves
            : 0.0F;
    const float frequency = std::clamp(
        base_frequency * std::exp2(modulation_octaves),
        kMinimumBandpassFrequencyHz, maximum_frequency);
    const float q = std::clamp(
        parameters_.bandpass_q[line] * parameters_.master_filter_q_scale,
        kMinimumBandpassQ, kMaximumEffectiveBandpassQ);
    const double omega = 2.0 * kPi * static_cast<double>(frequency) /
                         static_cast<double>(sample_rate_);
    const double sine = std::sin(omega);
    const double cosine = std::cos(omega);
    const double alpha = sine / (2.0 * static_cast<double>(q));
    const double inverse_a0 = 1.0 / (1.0 + alpha);

    // Project-authored RBJ constant-peak band-pass. This avoids the
    // resonant gain boost that the Fractal guide warns can run away.
    bandpass_coefficients_[line] = {
        static_cast<float>(alpha * inverse_a0),
        0.0F,
        static_cast<float>(-alpha * inverse_a0),
        static_cast<float>(-2.0 * cosine * inverse_a0),
        static_cast<float>((1.0 - alpha) * inverse_a0),
    };
}

void MultiDelay::advance_bandpass_filter_lfo() noexcept {
    if (!bandpass_lfo_active_) return;
    const auto& parameters =
        parameters_.topology == MultiDelayTopology::quad_diffusor
            ? parameters_.diffusor_filter_lfo
            : parameters_.bandpass_lfo;
    bandpass_lfo_base_phase_ += bandpass_lfo_phase_increment_;
    if (bandpass_lfo_base_phase_ >= 1.0F) {
        bandpass_lfo_base_phase_ -= 1.0F;
    }
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        float& phase = bandpass_lfo_tap_phase_[line];
        phase += bandpass_lfo_phase_increment_;
        if (phase >= 1.0F) {
            phase -= 1.0F;
            if (parameters.waveform == MultiDelayLfoWaveform::random) {
                bandpass_lfo_random_value_[line] = next_random_lfo_value(
                    bandpass_lfo_random_state_[line]);
            }
        }
    }
    if (++bandpass_lfo_update_counter_ <
        kBandpassLfoCoefficientUpdateFrames) {
        return;
    }
    bandpass_lfo_update_counter_ = 0U;
    if (parameters_.topology == MultiDelayTopology::quad_diffusor) {
        for (std::size_t side = 0; side < 2U; ++side) {
            if (diffusor_filter_enabled_[side]) {
                update_diffusor_filter_coefficients(side);
            }
        }
        return;
    }
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        if (bandpass_enabled_[line] &&
            (bandpass_output_only_ || bandpass_feedback_enabled_[line])) {
            update_bandpass_coefficients(line);
        }
    }
}

float MultiDelay::apply_bandpass(float input, std::size_t line) noexcept {
    if (line >= multi_delay_line_count || !bandpass_enabled_[line]) {
        return input;
    }
    const auto& coefficients = bandpass_coefficients_[line];
    auto& state = bandpass_state_[line];
    const float output = coefficients.b0 * input + state.z1;
    const float z1 = coefficients.b1 * input -
                     coefficients.a1 * output + state.z2;
    const float z2 = coefficients.b2 * input - coefficients.a2 * output;
    if (!std::isfinite(output) || !std::isfinite(z1) || !std::isfinite(z2)) {
        state = {};
        return 0.0F;
    }
    state.z1 = z1;
    state.z2 = z2;
    return output;
}

void MultiDelay::prepare_diffusor_output_filters() noexcept {
    diffusor_filter_active_ = false;
    const bool diffusor =
        parameters_.topology == MultiDelayTopology::quad_diffusor;
    for (std::size_t side = 0; side < 2U; ++side) {
        const float side_q = parameters_.diffusor_filter_q[side];
        const bool enabled = diffusor && side_q > 0.0F &&
            parameters_.diffusor_master_filter_q_scale > 0.0F;
        if (!enabled) {
            if (diffusor_filter_enabled_[side]) {
                diffusor_filter_state_[side] = {};
            }
            diffusor_filter_enabled_[side] = false;
            continue;
        }

        diffusor_filter_enabled_[side] = true;
        diffusor_filter_active_ = true;
        update_diffusor_filter_coefficients(side);
        bandpass_lfo_active_ = bandpass_lfo_active_ ||
            parameters_.diffusor_filter_lfo.depth_octaves > 0.0F;
    }
}

void MultiDelay::update_diffusor_filter_coefficients(
    std::size_t side) noexcept {
    if (side >= diffusor_filter_enabled_.size() ||
        !diffusor_filter_enabled_[side]) {
        return;
    }
    const float maximum_frequency = std::max(
        kMinimumBandpassFrequencyHz,
        std::min(kMaximumBandpassFrequencyHz, sample_rate_ * 0.45F));
    const float base_frequency = std::clamp(
        parameters_.diffusor_filter_frequency_hz[side] *
            parameters_.diffusor_master_filter_frequency_scale,
        kMinimumBandpassFrequencyHz, maximum_frequency);
    const auto& lfo = parameters_.diffusor_filter_lfo;
    const float modulation_octaves = lfo.depth_octaves > 0.0F
        ? bandpass_lfo_waveform_value(side) * lfo.depth_octaves
        : 0.0F;
    const float frequency = std::clamp(
        base_frequency * std::exp2(modulation_octaves),
        kMinimumBandpassFrequencyHz, maximum_frequency);
    const float q = std::clamp(
        parameters_.diffusor_filter_q[side] *
            parameters_.diffusor_master_filter_q_scale,
        kMinimumBandpassQ, kMaximumEffectiveBandpassQ);
    const double omega = 2.0 * kPi * static_cast<double>(frequency) /
                         static_cast<double>(sample_rate_);
    const double sine = std::sin(omega);
    const double cosine = std::cos(omega);
    const double alpha = sine / (2.0 * static_cast<double>(q));
    const double inverse_a0 = 1.0 / (1.0 + alpha);

    // Project-authored RBJ constant-peak output band-pass. Filter LFO center
    // modulation uses the same bounded ±octave law as the tap-filter LFO.
    diffusor_filter_coefficients_[side] = {
        static_cast<float>(alpha * inverse_a0),
        0.0F,
        static_cast<float>(-alpha * inverse_a0),
        static_cast<float>(-2.0 * cosine * inverse_a0),
        static_cast<float>((1.0 - alpha) * inverse_a0),
    };
}

float MultiDelay::apply_diffusor_output_filter(float input,
                                               std::size_t side) noexcept {
    if (side >= diffusor_filter_enabled_.size() ||
        !diffusor_filter_enabled_[side]) {
        return input;
    }
    const auto& coefficients = diffusor_filter_coefficients_[side];
    auto& state = diffusor_filter_state_[side];
    const float output = coefficients.b0 * input + state.z1;
    const float z1 = coefficients.b1 * input -
                     coefficients.a1 * output + state.z2;
    const float z2 = coefficients.b2 * input - coefficients.a2 * output;
    if (!std::isfinite(output) || !std::isfinite(z1) || !std::isfinite(z2)) {
        state = {};
        return 0.0F;
    }
    state.z1 = z1;
    state.z2 = z2;
    return output;
}

float MultiDelay::apply_comb_filter(float input, std::size_t line) noexcept {
    if (!comb_filter_active_ || line >= multi_delay_line_count ||
        !comb_line_active_[line] || comb_capacity_frames_ < 2U) {
        return input;
    }
    const std::size_t delay_frames = std::min(
        comb_delay_frames_[line], comb_capacity_frames_ - 1U);
    const std::size_t read_frame =
        (comb_write_frame_ + comb_capacity_frames_ - delay_frames) %
        comb_capacity_frames_;
    const std::size_t line_offset = line * comb_capacity_frames_;
    const float delayed = comb_history_[line_offset + read_frame];
    const float output = safe_signal(
        input + comb_feedback_gain_[line] * delayed);
    const std::size_t write_index = line_offset + comb_write_frame_;
    comb_history_[write_index] =
        parameters_.comb_type == MultiDelayCombType::feedforward
            ? input
            : output;
    return output;
}

float MultiDelay::safe_signal(float value) noexcept {
    if (!std::isfinite(value)) return 0.0F;
    return std::clamp(value, -kMaximumSignal, kMaximumSignal);
}

float MultiDelay::saturate_echo(float value, float drive_gain) noexcept {
    const float driven = std::clamp(
        safe_signal(value * drive_gain), -3.0F, 3.0F);
    const float square = driven * driven;
    // A bounded rational soft clip avoids transcendental functions in the
    // audio loop and tends smoothly to ±1 at the clamp boundary.
    return driven * (27.0F + square) / (27.0F + 9.0F * square);
}

void MultiDelay::process(std::span<float> interleaved,
                         std::uint16_t channels) noexcept {
    if (channels == 0U || channels > 2U) return;
    const std::size_t frames = interleaved.size() /
                               static_cast<std::size_t>(channels);
    if (frames == 0U) return;
    processing_started_ = true;
    const float mix = effective_mix_;
    const MultiDelayInputSelect input_select = parameters_.input_select;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        if (echo_drive_transition_remaining_ > 0U) {
            echo_drive_mix_ += echo_drive_mix_step_;
            echo_drive_gain_ += echo_drive_gain_step_;
            --echo_drive_transition_remaining_;
            if (echo_drive_transition_remaining_ == 0U) {
                echo_drive_mix_ = echo_drive_target_mix_;
                echo_drive_gain_ = echo_drive_target_gain_;
            }
        }
        if (kill_dry_transition_remaining_ > 0U) {
            direct_path_gain_ += direct_path_gain_step_;
            --kill_dry_transition_remaining_;
            if (kill_dry_transition_remaining_ == 0U) {
                direct_path_gain_ = parameters_.kill_dry ? 0.0F : 1.0F;
                direct_path_gain_step_ = 0.0F;
            }
            effective_dry_gain_ = (1.0F - mix) * direct_path_gain_;
        }
        const std::size_t offset = frame * static_cast<std::size_t>(channels);
        const float dry_left = safe_signal(interleaved[offset]);
        const float dry_right = channels == 2U
            ? safe_signal(interleaved[offset + 1U]) : dry_left;
        float selected_input = dry_left;
        if (channels == 2U) {
            switch (input_select) {
            case MultiDelayInputSelect::left:
                selected_input = dry_left;
                break;
            case MultiDelayInputSelect::right:
                selected_input = dry_right;
                break;
            case MultiDelayInputSelect::sum:
                selected_input = 0.5F * (dry_left + dry_right);
                break;
            }
        }
        const float effect_input = safe_signal(
            selected_input * input_gain_linear_);

        if (ducker_active_) {
            const float detector_peak = std::min(std::abs(selected_input), 1.0F);
            const float envelope_coefficient =
                detector_peak > ducker_envelope_
                    ? ducker_attack_coefficient_
                    : ducker_release_coefficient_;
            ducker_envelope_ = std::clamp(
                envelope_coefficient * ducker_envelope_ +
                    (1.0F - envelope_coefficient) * detector_peak,
                0.0F, 1.0F);
            const float target_gain = ducker_envelope_ >=
                    ducker_threshold_linear_
                ? ducker_attenuation_linear_
                : 1.0F;
            const float gain_coefficient = target_gain < ducker_gain_
                ? ducker_attack_coefficient_
                : ducker_release_coefficient_;
            ducker_gain_ = std::clamp(
                gain_coefficient * ducker_gain_ +
                    (1.0F - gain_coefficient) * target_gain,
                ducker_attenuation_linear_, 1.0F);
        }

        float wet_left = 0.0F;
        float wet_right = 0.0F;
        float wet_mono = 0.0F;
        if (parameters_.topology == MultiDelayTopology::quad_diffusor) {
            float stage_input = effect_input;
            if (diffusor_swell_active_) {
                const float magnitude = std::abs(effect_input);
                const float coefficient = magnitude > diffusor_swell_envelope_
                    ? diffusor_swell_attack_coefficient_
                    : diffusor_swell_release_coefficient_;
                diffusor_swell_envelope_ = std::clamp(
                    coefficient * diffusor_swell_envelope_ +
                        (1.0F - coefficient) * magnitude,
                    0.0F, kMaximumSignal);
                const float swell_gain = std::clamp(
                    (diffusor_swell_envelope_ -
                     diffusor_swell_threshold_linear_) *
                        diffusor_swell_gain_inverse_range_,
                    0.0F, 1.0F);
                stage_input = safe_signal(effect_input * swell_gain);
            }
            for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
                const float delayed_state = read_voice_delay(line);
                const float feedback = std::clamp(
                    parameters_.master_feedback,
                    -0.9F, 0.9F);
                const float stage_output = safe_signal(
                    delayed_state - feedback * stage_input);
                const std::size_t write_index =
                    line * capacity_frames_ + write_frame_;
                storage_[write_index] = safe_signal(
                    stage_input + feedback * stage_output);
                stage_input = stage_output;
            }
            const float wet = filter_line(stage_input, 0U);
            if (channels == 1U) {
                if (diffusor_filter_active_) {
                    const float left = apply_diffusor_output_filter(wet, 0U);
                    const float right = apply_diffusor_output_filter(wet, 1U);
                    wet_mono = 0.5F * (left + right);
                } else {
                    wet_mono = wet;
                }
            } else {
                if (diffusor_filter_active_) {
                    const float left = apply_diffusor_output_filter(wet, 0U);
                    const float right = apply_diffusor_output_filter(wet, 1U);
                    const float mid = 0.5F * (left + right);
                    const float side = 0.5F * (left - right) *
                        parameters_.diffusor_stereo_spread;
                    wet_left = safe_signal(mid + side);
                    wet_right = safe_signal(mid - side);
                } else {
                    wet_left = wet;
                    wet_right = wet;
                }
            }
        } else {
            std::array<float, multi_delay_line_count> tap_outputs{};
            std::array<float, multi_delay_line_count> feedback_taps{};
            for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
                float delayed = 0.0F;
                if (parameters_.topology == MultiDelayTopology::quad_tape) {
                    const float target = static_cast<float>(delay_frames_[line]);
                    const float difference = target - read_delay_frames_[line];
                    read_delay_frames_[line] += std::clamp(
                        difference, -read_head_slew_per_sample_,
                        read_head_slew_per_sample_);
                    const float read_delay = read_delay_frames_[line] +
                        (time_lfo_active_ ? time_lfo_offset_frames(line) : 0.0F);
                    delayed = read_interpolated(read_delay, line);
                } else {
                    delayed = read_voice_delay(line);
                }
                tap_outputs[line] = filter_line(delayed, line);
                if (parameters_.topology == MultiDelayTopology::quad_tap_band) {
                    tap_outputs[line] = apply_bandpass(tap_outputs[line], line);
                }
                if (ring_mod_active_) {
                    tap_outputs[line] = apply_ring_modulation(
                        tap_outputs[line], line);
                }
                feedback_taps[line] =
                    parameters_.topology == MultiDelayTopology::quad_tap_band
                        ? delayed
                        : bandpass_feedback_enabled_[line]
                            ? apply_bandpass(tap_outputs[line], line)
                            : tap_outputs[line];
                if (comb_filter_active_) {
                    tap_outputs[line] = apply_comb_filter(
                        tap_outputs[line], line);
                }
                const float levelled = tap_outputs[line] * line_gains_[line];
                if (channels == 1U) {
                    wet_mono += levelled;
                } else {
                    wet_left += levelled * left_gains_[line];
                    wet_right += levelled * right_gains_[line];
                }
            }

            if (parameters_.topology == MultiDelayTopology::quad_series) {
                std::array<float, multi_delay_line_count> line_inputs{};
                line_inputs[0] = effect_input;
                for (std::size_t line = 1;
                     line < multi_delay_line_count; ++line) {
                    line_inputs[line] = feedback_taps[line - 1U];
                }
                line_inputs[parameters_.series_feedback_return] = safe_signal(
                    line_inputs[parameters_.series_feedback_return] +
                    parameters_.series_feedback *
                        feedback_taps[parameters_.series_feedback_send]);
                for (std::size_t line = 0;
                     line < multi_delay_line_count; ++line) {
                    const std::size_t write_index =
                        line * capacity_frames_ + write_frame_;
                    storage_[write_index] = safe_signal(line_inputs[line]);
                }
            } else {
                for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
                    const std::size_t previous =
                        (line + multi_delay_line_count - 1U) % multi_delay_line_count;
                    const float cross_feedback =
                        parameters_.topology == MultiDelayTopology::quad_parallel
                            ? parameters_.cross_feedback[previous] *
                                  feedback_taps[previous]
                            : 0.0F;
                    const float self_feedback =
                        parameters_.feedback[line] * feedback_taps[line] *
                        (parameters_.topology == MultiDelayTopology::quad_tap ||
                         parameters_.topology == MultiDelayTopology::quad_tap_band ||
                         parameters_.topology == MultiDelayTopology::quad_tape
                            ? parameters_.master_feedback
                            : 1.0F);
                    const float feedback_input =
                        self_feedback + cross_feedback;
                    const std::size_t write_index =
                        line * capacity_frames_ + write_frame_;
                    storage_[write_index] = safe_signal(effect_input + feedback_input);
                }
            }
        }
        if (ducker_active_) {
            wet_mono *= ducker_gain_;
            wet_left *= ducker_gain_;
            wet_right *= ducker_gain_;
        }
        if (echo_drive_mix_ > 0.0F) {
            const float drive_mix = echo_drive_mix_;
            if (channels == 1U) {
                const float dry_wet = wet_mono;
                wet_mono = dry_wet +
                    (saturate_echo(dry_wet, echo_drive_gain_) - dry_wet) *
                        drive_mix;
            } else {
                const float dry_wet_left = wet_left;
                wet_left = dry_wet_left +
                    (saturate_echo(dry_wet_left, echo_drive_gain_) -
                     dry_wet_left) * drive_mix;
                const float dry_wet_right = wet_right;
                wet_right = dry_wet_right +
                    (saturate_echo(dry_wet_right, echo_drive_gain_) -
                     dry_wet_right) * drive_mix;
            }
        }
        if (comb_filter_active_) {
            comb_write_frame_ = (comb_write_frame_ + 1U) %
                                comb_capacity_frames_;
        }
        write_frame_ = (write_frame_ + 1U) % capacity_frames_;

        if (channels == 1U) {
            interleaved[offset] = safe_signal(
                dry_left * effective_dry_gain_ +
                wet_mono * mix * output_level_linear_);
        } else {
            interleaved[offset] = safe_signal(
                dry_left * effective_dry_gain_ +
                wet_left * mix * output_level_linear_);
            interleaved[offset + 1U] = safe_signal(
                dry_right * effective_dry_gain_ +
                wet_right * mix * output_level_linear_);
        }
        if (time_lfo_active_) {
            advance_time_lfos();
        }
        advance_bandpass_filter_lfo();
        if (chorus_lfo_active_) {
            advance_chorus_lfos();
        }
        if (ring_mod_active_) {
            advance_ring_modulators();
        }
    }
}

void MultiDelay::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    std::fill(comb_history_.begin(), comb_history_.end(), 0.0F);
    comb_write_frame_ = 0U;
    low_cut_input_.fill(0.0F);
    low_cut_output_.fill(0.0F);
    high_cut_output_.fill(0.0F);
    low_cut_slope_state_.fill({});
    high_cut_slope_state_.fill({});
    bandpass_state_.fill({});
    diffusor_filter_state_.fill({});
    bandpass_lfo_base_phase_ = 0.0F;
    bandpass_lfo_tap_phase_.fill(0.0F);
    bandpass_lfo_random_state_.fill(0U);
    bandpass_lfo_random_value_.fill(0.0F);
    bandpass_lfo_update_counter_ = 0U;
    bandpass_lfo_initialized_ = false;
    ring_mod_sine_.fill(0.0F);
    ring_mod_cosine_.fill(1.0F);
    ring_mod_normalization_counter_ = 0U;
    ducker_envelope_ = 0.0F;
    ducker_gain_ = 1.0F;
    diffusor_swell_envelope_ = 0.0F;
    chorus_lfo_initialized_ = false;
    for (std::size_t line = 0; line < multi_delay_line_count; ++line) {
        read_delay_frames_[line] = static_cast<float>(delay_frames_[line]);
    }
    write_frame_ = 0U;
    reset_time_lfos();
    prepare_bandpass_filter_lfo(true);
    prepare_bandpass_filters();
    prepare_diffusor_output_filters();
    chorus_lfo_initialized_ = false;
    prepare_chorus_lfos();
    ring_mod_sine_.fill(0.0F);
    ring_mod_cosine_.fill(1.0F);
    ring_mod_normalization_counter_ = 0U;
}

} // namespace tabletfx
