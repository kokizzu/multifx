#include "tabletfx/effects/plex_delay.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace tabletfx {
namespace {

constexpr double kPi = 3.14159265358979323846;
constexpr float kInvSqrtTwo = 0.7071067811865475244F;
constexpr float kInputDiffusionCoefficient = 0.55F;
constexpr std::array<float, 3U> kInputDiffusionDelayRatios{
    0.31F, 0.47F, 0.59F};

} // namespace

PlexDelay::PlexDelay(float sample_rate, float max_delay_ms,
                     PlexDelayParameters parameters)
    : sample_rate_(sample_rate), requested_max_delay_ms_(max_delay_ms) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate ||
        !std::isfinite(requested_max_delay_ms_) ||
        requested_max_delay_ms_ < kMinimumDelayMs ||
        requested_max_delay_ms_ > kMaximumDelayMs) {
        throw std::invalid_argument(
            "Plex Delay requires 8–384 kHz and a 1–2000 ms ring request");
    }

    constexpr std::size_t maximum_storage_samples =
        plex_delay_storage_limit_bytes / sizeof(float);
    constexpr std::size_t maximum_frames_by_memory =
        maximum_storage_samples / kRingCount;
    const double requested_frames = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>(requested_max_delay_ms_) / 1000.0);
    if (!std::isfinite(requested_frames) || requested_frames < 1.0 ||
        requested_frames >=
            static_cast<double>(std::numeric_limits<std::size_t>::max())) {
        throw std::length_error("Plex Delay storage size is invalid");
    }

    capacity_frames_ = std::min(
        static_cast<std::size_t>(requested_frames) + 1U,
        maximum_frames_by_memory);
    if (capacity_frames_ < 2U ||
        capacity_frames_ > storage_.max_size() / kRingCount) {
        throw std::length_error("Plex Delay exceeds its fixed memory cap");
    }
    storage_.assign(capacity_frames_ * kRingCount, 0.0F);
    if (storage_.capacity() > maximum_storage_samples) {
        throw std::length_error(
            "Plex Delay allocator exceeded its 1 MiB storage cap");
    }
    const double maximum_diffusion_frames = std::ceil(
        static_cast<double>(sample_rate_) *
        static_cast<double>(kMaximumInputDiffusionTimeMs) *
        static_cast<double>(kInputDiffusionDelayRatios.back()) / 1000.0);
    input_diffusion_capacity_frames_ =
        static_cast<std::size_t>(maximum_diffusion_frames) + 1U;
    const std::size_t diffusion_samples = input_diffusion_capacity_frames_ *
        kInputDiffusionStages;
    if (diffusion_samples > plex_delay_input_diffusion_storage_limit_bytes /
                                sizeof(float)) {
        throw std::length_error(
            "Plex Delay input diffuser exceeds its 256 KiB storage cap");
    }
    input_diffusion_storage_.assign(diffusion_samples, 0.0F);
    if (input_diffusion_storage_.capacity() * sizeof(float) >
        plex_delay_input_diffusion_storage_limit_bytes) {
        throw std::length_error(
            "Plex Delay allocator exceeded its input diffuser storage cap");
    }
    constexpr std::size_t maximum_pitch_history_frames =
        plex_shift_history_storage_limit_bytes /
        (plex_delay_line_count * sizeof(float));
    const double maximum_granule_frames = std::round(
        static_cast<double>(sample_rate_) *
        static_cast<double>(plex_shift_max_granule_length_ms) / 1000.0);
    const std::size_t maximum_granule_frame_count =
        static_cast<std::size_t>(std::max(1.0, maximum_granule_frames));
    const std::size_t frames_per_granule =
        kPitchHistoryFramesPerGranule;
    const std::size_t requested_pitch_history_frames =
        maximum_granule_frame_count * frames_per_granule + 2U;
    pitch_history_capacity_frames_ = std::min(
        maximum_pitch_history_frames, requested_pitch_history_frames);
    const std::size_t pitch_history_samples =
        pitch_history_capacity_frames_ * plex_delay_line_count;
    if (pitch_history_samples >
        pitch_history_storage_.max_size()) {
        throw std::length_error("Plex Shift history size is invalid");
    }
    pitch_history_storage_.assign(pitch_history_samples, 0.0F);
    if (pitch_history_storage_.capacity() * sizeof(float) >
        plex_shift_history_storage_limit_bytes) {
        throw std::length_error(
            "Plex Shift history exceeds its 256 KiB storage cap");
    }
    configure(parameters);
}

float PlexDelay::bounded(float value, float fallback,
                         float minimum, float maximum) noexcept {
    if (!std::isfinite(value)) value = fallback;
    return std::clamp(value, minimum, maximum);
}

bool PlexDelay::valid_time_mode(DelayTimeMode mode) noexcept {
    switch (mode) {
    case DelayTimeMode::milliseconds:
    case DelayTimeMode::tempo_sync:
        return true;
    }
    return false;
}

bool PlexDelay::valid_division(DelayDivision division) noexcept {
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

bool PlexDelay::valid_stack_mode(PlexDelayStackMode mode) noexcept {
    switch (mode) {
    case PlexDelayStackMode::off:
    case PlexDelayStackMode::stack:
    case PlexDelayStackMode::hold:
        return true;
    }
    return false;
}

bool PlexDelay::valid_input_select(
    PlexDelayInputSelect input_select) noexcept {
    switch (input_select) {
    case PlexDelayInputSelect::sum_lr:
    case PlexDelayInputSelect::left:
    case PlexDelayInputSelect::right:
        return true;
    }
    return false;
}

bool PlexDelay::valid_filter_type(PlexWetFilterType type) noexcept {
    switch (type) {
    case PlexWetFilterType::bypass:
    case PlexWetFilterType::low_pass:
    case PlexWetFilterType::band_pass:
    case PlexWetFilterType::high_pass:
    case PlexWetFilterType::low_shelf:
    case PlexWetFilterType::high_shelf:
    case PlexWetFilterType::peaking:
    case PlexWetFilterType::notch:
    case PlexWetFilterType::all_pass:
        return true;
    }
    return false;
}

bool PlexDelay::valid_lfo_type(PlexFilterLfoType type) noexcept {
    switch (type) {
    case PlexFilterLfoType::sine:
    case PlexFilterLfoType::triangle:
    case PlexFilterLfoType::square:
    case PlexFilterLfoType::saw:
        return true;
    }
    return false;
}

float PlexDelay::beats_for_division(DelayDivision division) noexcept {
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

float PlexDelay::maximum_delay_ms() const noexcept {
    if (capacity_frames_ < 2U) return 0.0F;
    return static_cast<float>(capacity_frames_ - 1U) * 1000.0F /
           sample_rate_;
}

std::size_t PlexDelay::delay_samples(std::size_t line) const noexcept {
    return line < plex_delay_line_count ? delay_frames_[line] : 0U;
}

void PlexDelay::configure(PlexDelayParameters parameters) noexcept {
    const float maximum_time = std::max(
        kMinimumDelayMs, std::min(requested_max_delay_ms_, maximum_delay_ms()));
    parameters.active_lines = std::clamp<std::uint8_t>(
        parameters.active_lines, 1U,
        static_cast<std::uint8_t>(plex_delay_line_count));
    parameters.tempo_bpm = bounded(parameters.tempo_bpm,
        parameters_.tempo_bpm, 20.0F, 300.0F);
    parameters.master_time = bounded(parameters.master_time,
        parameters_.master_time, 0.25F, 4.0F);
    parameters.master_level = bounded(parameters.master_level,
        parameters_.master_level, 0.0F, 2.0F);
    parameters.master_pan = bounded(parameters.master_pan,
        parameters_.master_pan, 0.0F, 2.0F);
    parameters.decay_seconds = bounded(parameters.decay_seconds,
        parameters_.decay_seconds, 0.1F, 30.0F);
    parameters.diffusion = bounded(parameters.diffusion,
        parameters_.diffusion, 0.0F, 1.0F);
    parameters.input_diffusion_mix = bounded(
        parameters.input_diffusion_mix, parameters_.input_diffusion_mix,
        0.0F, 1.0F);
    parameters.input_diffusion_time_ms = bounded(
        parameters.input_diffusion_time_ms,
        parameters_.input_diffusion_time_ms, 0.1F,
        kMaximumInputDiffusionTimeMs);
    const float maximum_filter_hz = std::max(
        20.0F, std::min(20000.0F, sample_rate_ * 0.45F));
    parameters.low_cut_hz = bounded(parameters.low_cut_hz,
        parameters_.low_cut_hz, 0.0F, maximum_filter_hz);
    parameters.high_cut_hz = bounded(parameters.high_cut_hz,
        parameters_.high_cut_hz, 20.0F, maximum_filter_hz);
    if (parameters.low_cut_hz > 0.0F &&
        parameters.high_cut_hz < parameters.low_cut_hz) {
        parameters.high_cut_hz = parameters.low_cut_hz;
    }
    parameters.pre_delay_ms = bounded(parameters.pre_delay_ms,
        parameters_.pre_delay_ms, 0.0F, maximum_time);
    if (!valid_stack_mode(parameters.stack_mode)) {
        parameters.stack_mode = parameters_.stack_mode;
    }
    if (!valid_input_select(parameters.input_select)) {
        parameters.input_select = parameters_.input_select;
    }
    for (std::size_t line = 0; line < plex_delay_line_count; ++line) {
        parameters.time_ms[line] = bounded(parameters.time_ms[line],
            parameters_.time_ms[line], kMinimumDelayMs, maximum_time);
        if (!valid_time_mode(parameters.time_mode[line])) {
            parameters.time_mode[line] = parameters_.time_mode[line];
        }
        if (!valid_division(parameters.division[line])) {
            parameters.division[line] = parameters_.division[line];
        }
        parameters.line_level[line] = bounded(parameters.line_level[line],
            parameters_.line_level[line], 0.0F, 2.0F);
        parameters.line_pan[line] = bounded(parameters.line_pan[line],
            parameters_.line_pan[line], -1.0F, 1.0F);
        parameters.pitch_shift_semitones[line] = bounded(
            parameters.pitch_shift_semitones[line],
            parameters_.pitch_shift_semitones[line], -24.0F, 24.0F);
        parameters.pitch_detune_cents[line] = bounded(
            parameters.pitch_detune_cents[line],
            parameters_.pitch_detune_cents[line], -50.0F, 50.0F);
    }
    parameters.master_pitch = bounded(parameters.master_pitch,
        parameters_.master_pitch, 0.0F, 2.0F);
    parameters.master_detune = bounded(parameters.master_detune,
        parameters_.master_detune, 0.0F, 2.0F);
    if (parameters.pitch_direction != PlexPitchDirection::forward &&
        parameters.pitch_direction != PlexPitchDirection::reverse) {
        parameters.pitch_direction = parameters_.pitch_direction;
    }
    parameters.input_gain_db = bounded(parameters.input_gain_db,
        parameters_.input_gain_db, -24.0F, 24.0F);
    parameters.mix = bounded(parameters.mix, parameters_.mix, 0.0F, 1.0F);
    parameters.global_mix_offset_percentage_points = bounded(
        parameters.global_mix_offset_percentage_points,
        parameters_.global_mix_offset_percentage_points, -50.0F, 50.0F);
    parameters.level_db = bounded(parameters.level_db,
        parameters_.level_db, -24.0F, 12.0F);
    parameters.balance = bounded(parameters.balance,
        parameters_.balance, -1.0F, 1.0F);
    if (!valid_filter_type(parameters.wet_filter_type)) {
        parameters.wet_filter_type = parameters_.wet_filter_type;
    }
    parameters.wet_filter_frequency_hz = bounded(
        parameters.wet_filter_frequency_hz,
        parameters_.wet_filter_frequency_hz, 20.0F, maximum_filter_hz);
    parameters.wet_filter_q = bounded(parameters.wet_filter_q,
        parameters_.wet_filter_q, 0.25F, 12.0F);
    parameters.wet_filter_gain_db = bounded(parameters.wet_filter_gain_db,
        parameters_.wet_filter_gain_db, -18.0F, 18.0F);
    if (!valid_lfo_type(parameters.filter_lfo_type)) {
        parameters.filter_lfo_type = parameters_.filter_lfo_type;
    }
    parameters.filter_lfo_rate_hz = bounded(parameters.filter_lfo_rate_hz,
        parameters_.filter_lfo_rate_hz, 0.01F, 10.0F);
    parameters.filter_mod_frequency_hz = bounded(
        parameters.filter_mod_frequency_hz,
        parameters_.filter_mod_frequency_hz, 20.0F, maximum_filter_hz);
    parameters.delay_lfo_rate_hz = bounded(
        parameters.delay_lfo_rate_hz, parameters_.delay_lfo_rate_hz,
        plex_delay_lfo_min_rate_hz, plex_delay_lfo_max_rate_hz);
    parameters.delay_lfo_depth_ms = bounded(
        parameters.delay_lfo_depth_ms, parameters_.delay_lfo_depth_ms,
        0.0F, plex_delay_lfo_max_depth_ms);
    if (!valid_division(parameters.delay_lfo_division)) {
        parameters.delay_lfo_division = parameters_.delay_lfo_division;
    }
    parameters.envelope_threshold_db = bounded(
        parameters.envelope_threshold_db,
        parameters_.envelope_threshold_db, -90.0F, 0.0F);
    parameters.envelope_attack_ms = bounded(parameters.envelope_attack_ms,
        parameters_.envelope_attack_ms, 1.0F, 5000.0F);
    parameters.envelope_release_ms = bounded(parameters.envelope_release_ms,
        parameters_.envelope_release_ms, 1.0F, 5000.0F);
    parameters.ducker_attenuation_db = bounded(
        parameters.ducker_attenuation_db,
        parameters_.ducker_attenuation_db, 0.0F, 36.0F);
    parameters.ducker_threshold_db = bounded(parameters.ducker_threshold_db,
        parameters_.ducker_threshold_db, -90.0F, 0.0F);
    parameters.ducker_release_ms = bounded(parameters.ducker_release_ms,
        parameters_.ducker_release_ms, 1.0F, 5000.0F);
    parameters.stereo_spread = bounded(parameters.stereo_spread,
        parameters_.stereo_spread, -2.0F, 2.0F);
    const std::size_t maximum_pitch_granule_frames = std::max<std::size_t>(
        1U, (pitch_history_capacity_frames_ - 2U) /
                kPitchHistoryFramesPerGranule);
    const float maximum_pitch_granule_ms = std::min(
        plex_shift_max_granule_length_ms,
        static_cast<float>(maximum_pitch_granule_frames) * 1000.0F /
            sample_rate_);
    parameters.pitch_granule_length_ms = bounded(
        parameters.pitch_granule_length_ms,
        parameters_.pitch_granule_length_ms,
        plex_shift_min_granule_length_ms, maximum_pitch_granule_ms);
    const double requested_pitch_granule_frames = std::round(
        static_cast<double>(sample_rate_) *
        static_cast<double>(parameters.pitch_granule_length_ms) / 1000.0);
    const std::size_t target_pitch_granule_frames =
        std::clamp<std::size_t>(
            static_cast<std::size_t>(std::max(
                1.0, requested_pitch_granule_frames)),
            1U, maximum_pitch_granule_frames);
    const bool input_diffusion_time_changed =
        parameters.input_diffusion_time_ms !=
            parameters_.input_diffusion_time_ms;
    const bool input_diffusion_turned_off =
        parameters.input_diffusion_mix == 0.0F &&
        parameters_.input_diffusion_mix > 0.0F;
    parameters_ = parameters;
    pitch_granule_target_frames_ = target_pitch_granule_frames;
    if (pitch_granule_frames_ == 0U) {
        pitch_granule_frames_ = pitch_granule_target_frames_;
        pitch_granule_phase_increment_ =
            1.0F / static_cast<float>(pitch_granule_frames_);
    }
    effective_mix_ = parameters_.global_mix_enabled
        ? std::clamp(parameters_.mix +
                         parameters_.global_mix_offset_percentage_points / 100.0F,
                     0.0F, 1.0F)
        : parameters_.mix;
    for (std::size_t line = 0; line < plex_delay_line_count; ++line) {
        const float semitones = std::clamp(
            parameters_.pitch_shift_semitones[line] * parameters_.master_pitch,
            -24.0F, 24.0F);
        const float detune = std::clamp(
            parameters_.pitch_detune_cents[line] * parameters_.master_detune,
            -50.0F, 50.0F);
        pitch_ratios_[line] = static_cast<float>(std::pow(
            2.0, static_cast<double>(semitones + detune / 100.0F) / 12.0));
    }
    update_input_diffusion_times();
    if (input_diffusion_time_changed || input_diffusion_turned_off) {
        clear_input_diffusion();
    }

    input_gain_linear_ = static_cast<float>(std::pow(
        10.0, static_cast<double>(parameters_.input_gain_db) / 20.0));
    output_level_linear_ = static_cast<float>(std::pow(
        10.0, static_cast<double>(parameters_.level_db) / 20.0));
    low_cut_enabled_ = parameters_.low_cut_hz > 0.0F;
    low_cut_alpha_ = low_cut_enabled_
        ? std::exp(-2.0F * static_cast<float>(kPi) *
                   parameters_.low_cut_hz / sample_rate_)
        : 0.0F;
    high_cut_coefficient_ = 1.0F - std::exp(
        -2.0F * static_cast<float>(kPi) *
        parameters_.high_cut_hz / sample_rate_);
    filter_lfo_phase_increment_ = 2.0F * static_cast<float>(kPi) *
        parameters_.filter_lfo_rate_hz / sample_rate_;
    envelope_threshold_linear_ = static_cast<float>(std::pow(
        10.0, static_cast<double>(parameters_.envelope_threshold_db) / 20.0));
    envelope_attack_coefficient_ = std::exp(
        -1.0F / (parameters_.envelope_attack_ms * 0.001F * sample_rate_));
    envelope_release_coefficient_ = std::exp(
        -1.0F / (parameters_.envelope_release_ms * 0.001F * sample_rate_));
    ducker_threshold_linear_ = static_cast<float>(std::pow(
        10.0, static_cast<double>(parameters_.ducker_threshold_db) / 20.0));
    ducker_attenuation_linear_ = static_cast<float>(std::pow(
        10.0, -static_cast<double>(parameters_.ducker_attenuation_db) / 20.0));
    ducker_attack_coefficient_ = std::exp(-1.0F / (0.005F * sample_rate_));
    ducker_release_coefficient_ = std::exp(
        -1.0F / (parameters_.ducker_release_ms * 0.001F * sample_rate_));
    if (!parameters_.filter_lfo_enabled) {
        update_wet_filter_target(parameters_.wet_filter_frequency_hz);
    }

    update_times();
    float delay_lfo_rate_hz = parameters_.delay_lfo_rate_hz;
    if (parameters_.delay_lfo_tempo_sync) {
        delay_lfo_rate_hz = parameters_.tempo_bpm /
            (60.0F * beats_for_division(parameters_.delay_lfo_division));
    }
    delay_lfo_rate_hz = std::clamp(delay_lfo_rate_hz,
        plex_delay_lfo_min_rate_hz, plex_delay_lfo_max_rate_hz);
    delay_lfo_phase_increment_ = 2.0F * static_cast<float>(kPi) *
        delay_lfo_rate_hz / sample_rate_;

    bool depth_target_changed = false;
    bool has_delay_lfo_depth = false;
    const float requested_depth_frames = parameters_.delay_lfo_enabled
        ? parameters_.delay_lfo_depth_ms * sample_rate_ / 1000.0F
        : 0.0F;
    for (std::size_t line = 0; line < plex_delay_line_count; ++line) {
        const float base_delay_frames = static_cast<float>(delay_frames_[line]);
        const float lower_room = std::max(0.0F, base_delay_frames - 1.0F);
        const float upper_room = std::max(
            0.0F, static_cast<float>(capacity_frames_ - 1U) -
                      base_delay_frames);
        const float target_depth = std::min(
            requested_depth_frames, std::min(lower_room, upper_room));
        depth_target_changed = depth_target_changed ||
            target_depth != delay_lfo_target_depth_frames_[line];
        delay_lfo_target_depth_frames_[line] = target_depth;
        has_delay_lfo_depth = has_delay_lfo_depth ||
            (line < parameters_.active_lines && target_depth > 0.0F);
        const float pan = std::clamp(
            parameters_.line_pan[line] * parameters_.master_pan, -1.0F, 1.0F);
        const double angle = (static_cast<double>(pan) + 1.0) * kPi / 4.0;
        output_left_gains_[line] = static_cast<float>(std::cos(angle));
        output_right_gains_[line] = static_cast<float>(std::sin(angle));
        const float delay_seconds = static_cast<float>(delay_frames_[line]) /
                                    sample_rate_;
        feedback_gains_[line] = std::exp(
            -3.0F * delay_seconds / parameters_.decay_seconds);
    }
    if (depth_target_changed) {
        delay_lfo_ramp_remaining_ = static_cast<std::size_t>(
            std::max(1.0, std::ceil(static_cast<double>(sample_rate_) * 0.005)));
        const float ramp_frames =
            static_cast<float>(delay_lfo_ramp_remaining_);
        for (std::size_t line = 0; line < plex_delay_line_count; ++line) {
            delay_lfo_depth_step_[line] =
                (delay_lfo_target_depth_frames_[line] -
                 delay_lfo_depth_frames_[line]) / ramp_frames;
        }
    }
    bool has_current_delay_lfo_depth = false;
    for (std::size_t line = 0; line < parameters_.active_lines; ++line) {
        has_current_delay_lfo_depth = has_current_delay_lfo_depth ||
            delay_lfo_depth_frames_[line] > 0.0F;
    }
    delay_lfo_active_ = has_delay_lfo_depth || has_current_delay_lfo_depth;
}

PlexDelay::BiquadCoefficients PlexDelay::make_wet_filter(
    float frequency_hz) const noexcept {
    BiquadCoefficients coefficients;
    if (parameters_.wet_filter_type == PlexWetFilterType::bypass) {
        return coefficients;
    }

    const float maximum_hz = std::max(
        20.0F, std::min(20000.0F, sample_rate_ * 0.45F));
    const double frequency = std::clamp(
        static_cast<double>(frequency_hz), 20.0,
        static_cast<double>(maximum_hz));
    const double q = static_cast<double>(parameters_.wet_filter_q);
    const double gain = std::pow(
        10.0, static_cast<double>(parameters_.wet_filter_gain_db) / 40.0);
    const double omega = 2.0 * kPi * frequency /
                         static_cast<double>(sample_rate_);
    const double sine = std::sin(omega);
    const double cosine = std::cos(omega);
    const double alpha = sine / (2.0 * q);
    double b0 = 1.0;
    double b1 = 0.0;
    double b2 = 0.0;
    double a0 = 1.0;
    double a1 = 0.0;
    double a2 = 0.0;

    switch (parameters_.wet_filter_type) {
    case PlexWetFilterType::bypass:
        return coefficients;
    case PlexWetFilterType::low_pass:
        b0 = (1.0 - cosine) * 0.5;
        b1 = 1.0 - cosine;
        b2 = b0;
        a0 = 1.0 + alpha;
        a1 = -2.0 * cosine;
        a2 = 1.0 - alpha;
        break;
    case PlexWetFilterType::high_pass:
        b0 = (1.0 + cosine) * 0.5;
        b1 = -(1.0 + cosine);
        b2 = b0;
        a0 = 1.0 + alpha;
        a1 = -2.0 * cosine;
        a2 = 1.0 - alpha;
        break;
    case PlexWetFilterType::band_pass:
        b0 = alpha;
        b1 = 0.0;
        b2 = -alpha;
        a0 = 1.0 + alpha;
        a1 = -2.0 * cosine;
        a2 = 1.0 - alpha;
        break;
    case PlexWetFilterType::notch:
        b0 = 1.0;
        b1 = -2.0 * cosine;
        b2 = 1.0;
        a0 = 1.0 + alpha;
        a1 = -2.0 * cosine;
        a2 = 1.0 - alpha;
        break;
    case PlexWetFilterType::all_pass:
        b0 = 1.0 - alpha;
        b1 = -2.0 * cosine;
        b2 = 1.0 + alpha;
        a0 = 1.0 + alpha;
        a1 = -2.0 * cosine;
        a2 = 1.0 - alpha;
        break;
    case PlexWetFilterType::peaking:
        b0 = 1.0 + alpha * gain;
        b1 = -2.0 * cosine;
        b2 = 1.0 - alpha * gain;
        a0 = 1.0 + alpha / gain;
        a1 = -2.0 * cosine;
        a2 = 1.0 - alpha / gain;
        break;
    case PlexWetFilterType::low_shelf: {
        const double beta = std::sqrt(gain) / q;
        b0 = gain * ((gain + 1.0) - (gain - 1.0) * cosine + beta * sine);
        b1 = 2.0 * gain * ((gain - 1.0) - (gain + 1.0) * cosine);
        b2 = gain * ((gain + 1.0) - (gain - 1.0) * cosine - beta * sine);
        a0 = (gain + 1.0) + (gain - 1.0) * cosine + beta * sine;
        a1 = -2.0 * ((gain - 1.0) + (gain + 1.0) * cosine);
        a2 = (gain + 1.0) + (gain - 1.0) * cosine - beta * sine;
        break;
    }
    case PlexWetFilterType::high_shelf: {
        const double beta = std::sqrt(gain) / q;
        b0 = gain * ((gain + 1.0) + (gain - 1.0) * cosine + beta * sine);
        b1 = -2.0 * gain * ((gain - 1.0) + (gain + 1.0) * cosine);
        b2 = gain * ((gain + 1.0) + (gain - 1.0) * cosine - beta * sine);
        a0 = (gain + 1.0) - (gain - 1.0) * cosine + beta * sine;
        a1 = 2.0 * ((gain - 1.0) - (gain + 1.0) * cosine);
        a2 = (gain + 1.0) - (gain - 1.0) * cosine - beta * sine;
        break;
    }
    }

    if (!std::isfinite(a0) || std::abs(a0) < 1.0e-12) return {};
    const double reciprocal = 1.0 / a0;
    coefficients.b0 = static_cast<float>(b0 * reciprocal);
    coefficients.b1 = static_cast<float>(b1 * reciprocal);
    coefficients.b2 = static_cast<float>(b2 * reciprocal);
    coefficients.a1 = static_cast<float>(a1 * reciprocal);
    coefficients.a2 = static_cast<float>(a2 * reciprocal);
    return coefficients;
}

void PlexDelay::update_wet_filter_target(float frequency_hz) noexcept {
    wet_filter_target_coefficients_ = make_wet_filter(frequency_hz);
    const float ramp = static_cast<float>(kFilterCoefficientUpdateFrames);
    wet_filter_coefficient_step_ = {
        (wet_filter_target_coefficients_.b0 - wet_filter_coefficients_.b0) / ramp,
        (wet_filter_target_coefficients_.b1 - wet_filter_coefficients_.b1) / ramp,
        (wet_filter_target_coefficients_.b2 - wet_filter_coefficients_.b2) / ramp,
        (wet_filter_target_coefficients_.a1 - wet_filter_coefficients_.a1) / ramp,
        (wet_filter_target_coefficients_.a2 - wet_filter_coefficients_.a2) / ramp,
    };
    wet_filter_ramp_remaining_ = kFilterCoefficientUpdateFrames;
}

float PlexDelay::lfo_value() const noexcept {
    const float phase = filter_lfo_phase_ / (2.0F * static_cast<float>(kPi));
    switch (parameters_.filter_lfo_type) {
    case PlexFilterLfoType::sine:
        return std::sin(filter_lfo_phase_);
    case PlexFilterLfoType::triangle:
        return 1.0F - 4.0F * std::abs(phase - std::floor(phase + 0.5F));
    case PlexFilterLfoType::square:
        return std::sin(filter_lfo_phase_) >= 0.0F ? 1.0F : -1.0F;
    case PlexFilterLfoType::saw:
        return 2.0F * (phase - std::floor(phase)) - 1.0F;
    }
    return 0.0F;
}

void PlexDelay::advance_wet_filter() noexcept {
    if (wet_filter_update_remaining_ == 0U) {
        if (parameters_.filter_lfo_enabled) {
            const float position = 0.5F * (lfo_value() + 1.0F);
            const float frequency = parameters_.wet_filter_frequency_hz +
                (parameters_.filter_mod_frequency_hz -
                 parameters_.wet_filter_frequency_hz) * position;
            update_wet_filter_target(frequency);
        }
        wet_filter_update_remaining_ = kFilterCoefficientUpdateFrames;
    }
    if (wet_filter_ramp_remaining_ > 0U) {
        wet_filter_coefficients_.b0 += wet_filter_coefficient_step_.b0;
        wet_filter_coefficients_.b1 += wet_filter_coefficient_step_.b1;
        wet_filter_coefficients_.b2 += wet_filter_coefficient_step_.b2;
        wet_filter_coefficients_.a1 += wet_filter_coefficient_step_.a1;
        wet_filter_coefficients_.a2 += wet_filter_coefficient_step_.a2;
        --wet_filter_ramp_remaining_;
        if (wet_filter_ramp_remaining_ == 0U) {
            wet_filter_coefficients_ = wet_filter_target_coefficients_;
        }
    }
    --wet_filter_update_remaining_;
    filter_lfo_phase_ += filter_lfo_phase_increment_;
    if (filter_lfo_phase_ >= 2.0F * static_cast<float>(kPi)) {
        filter_lfo_phase_ -= 2.0F * static_cast<float>(kPi);
    }
}

float PlexDelay::process_wet_filter(float input,
                                    std::size_t channel) noexcept {
    if (parameters_.wet_filter_type == PlexWetFilterType::bypass) return input;
    auto& state = wet_filter_state_[channel];
    const float output = safe_signal(
        wet_filter_coefficients_.b0 * input +
        wet_filter_coefficients_.b1 * state.input_1 +
        wet_filter_coefficients_.b2 * state.input_2 -
        wet_filter_coefficients_.a1 * state.output_1 -
        wet_filter_coefficients_.a2 * state.output_2);
    state.input_2 = state.input_1;
    state.input_1 = input;
    state.output_2 = state.output_1;
    state.output_1 = output;
    return output;
}

void PlexDelay::update_times() noexcept {
    const float maximum_time = std::max(
        kMinimumDelayMs, std::min(requested_max_delay_ms_, maximum_delay_ms()));
    const std::size_t maximum_frames = capacity_frames_ - 1U;
    const double sample_rate = static_cast<double>(sample_rate_);
    for (std::size_t line = 0; line < plex_delay_line_count; ++line) {
        float time_ms = parameters_.time_ms[line];
        if (parameters_.time_mode[line] == DelayTimeMode::tempo_sync) {
            time_ms = 60000.0F / parameters_.tempo_bpm *
                      beats_for_division(parameters_.division[line]);
        }
        time_ms = bounded(time_ms * parameters_.master_time,
                          parameters_.time_ms[line], kMinimumDelayMs,
                          maximum_time);
        const double frames = std::round(
            static_cast<double>(time_ms) * sample_rate / 1000.0);
        delay_frames_[line] = std::clamp<std::size_t>(
            static_cast<std::size_t>(std::max(1.0, frames)),
            1U, maximum_frames);
    }
    const double pre_delay_frames = std::round(
        static_cast<double>(parameters_.pre_delay_ms) * sample_rate / 1000.0);
    pre_delay_frames_ = std::clamp<std::size_t>(
        static_cast<std::size_t>(std::max(0.0, pre_delay_frames)),
        0U, maximum_frames);
}

std::size_t PlexDelay::read_index(std::size_t delay,
                                  std::size_t ring) const noexcept {
    const std::size_t offset = std::min(delay, capacity_frames_ - 1U);
    const std::size_t frame = write_frame_ >= offset
        ? write_frame_ - offset
        : write_frame_ + capacity_frames_ - offset;
    return ring * capacity_frames_ + frame;
}

float PlexDelay::read_pitch_history(float delay_frames,
                                    std::size_t line) const noexcept {
    if (pitch_history_capacity_frames_ < 2U ||
        line >= plex_delay_line_count || !std::isfinite(delay_frames)) {
        return 0.0F;
    }
    const float bounded_delay = std::clamp(
        delay_frames, 1.0F,
        static_cast<float>(pitch_history_capacity_frames_ - 1U));
    const std::size_t lower_delay = static_cast<std::size_t>(bounded_delay);
    const std::size_t upper_delay = std::min(
        lower_delay + 1U, pitch_history_capacity_frames_ - 1U);
    const float fraction = bounded_delay - static_cast<float>(lower_delay);
    const std::size_t lower_frame =
        (pitch_history_write_frame_ + pitch_history_capacity_frames_ -
         lower_delay) % pitch_history_capacity_frames_;
    const std::size_t upper_frame =
        (pitch_history_write_frame_ + pitch_history_capacity_frames_ -
         upper_delay) % pitch_history_capacity_frames_;
    const std::size_t base = line * pitch_history_capacity_frames_;
    const float lower = pitch_history_storage_[base + lower_frame];
    const float upper = pitch_history_storage_[base + upper_frame];
    return lower + (upper - lower) * fraction;
}

float PlexDelay::read_modulated_delay(float modulation,
                                      std::size_t line) const noexcept {
    const float delay = std::clamp(
        static_cast<float>(delay_frames_[line]) +
            modulation * delay_lfo_depth_frames_[line],
        1.0F, static_cast<float>(capacity_frames_ - 1U));
    const std::size_t lower_delay = static_cast<std::size_t>(delay);
    const std::size_t upper_delay = std::min(
        lower_delay + 1U, capacity_frames_ - 1U);
    const float fraction = delay - static_cast<float>(lower_delay);
    const float lower = storage_[read_index(lower_delay, line)];
    const float upper = storage_[read_index(upper_delay, line)];
    return lower + (upper - lower) * fraction;
}

float PlexDelay::filter_feedback(float input, std::size_t line) noexcept {
    float value = input;
    if (low_cut_enabled_) {
        const float high_pass = low_cut_alpha_ *
            (low_cut_output_[line] + value - low_cut_input_[line]);
        low_cut_input_[line] = value;
        low_cut_output_[line] = high_pass;
        value = high_pass;
    }
    high_cut_output_[line] += high_cut_coefficient_ *
        (value - high_cut_output_[line]);
    return safe_signal(high_cut_output_[line]);
}

void PlexDelay::update_input_diffusion_times() noexcept {
    if (input_diffusion_capacity_frames_ < 2U) return;
    for (std::size_t stage = 0; stage < kInputDiffusionStages; ++stage) {
        const double requested_frames = std::round(
            static_cast<double>(sample_rate_) *
            static_cast<double>(parameters_.input_diffusion_time_ms) *
            static_cast<double>(kInputDiffusionDelayRatios[stage]) / 1000.0);
        const auto frames = static_cast<std::size_t>(
            std::max(1.0, requested_frames));
        input_diffusion_delay_frames_[stage] = std::min(
            frames, input_diffusion_capacity_frames_ - 1U);
    }
}

void PlexDelay::clear_input_diffusion() noexcept {
    std::fill(input_diffusion_storage_.begin(),
              input_diffusion_storage_.end(), 0.0F);
    input_diffusion_write_frame_ = 0U;
}

float PlexDelay::process_input_diffusion(float input) noexcept {
    const float mix = parameters_.input_diffusion_mix;
    if (mix <= 0.0F || input_diffusion_capacity_frames_ < 2U) {
        return input;
    }

    float diffused = input;
    for (std::size_t stage = 0; stage < kInputDiffusionStages; ++stage) {
        const std::size_t delay = input_diffusion_delay_frames_[stage];
        const std::size_t read_frame = input_diffusion_write_frame_ >= delay
            ? input_diffusion_write_frame_ - delay
            : input_diffusion_write_frame_ +
                input_diffusion_capacity_frames_ - delay;
        const std::size_t base = stage * input_diffusion_capacity_frames_;
        const float delayed = input_diffusion_storage_[base + read_frame];
        const float output = safe_signal(
            delayed - kInputDiffusionCoefficient * diffused);
        input_diffusion_storage_[base + input_diffusion_write_frame_] =
            safe_signal(diffused + kInputDiffusionCoefficient * output);
        diffused = output;
    }
    input_diffusion_write_frame_ = (input_diffusion_write_frame_ + 1U) %
                                   input_diffusion_capacity_frames_;
    return safe_signal(input * (1.0F - mix) + diffused * mix);
}

float PlexDelay::safe_signal(float value) noexcept {
    if (!std::isfinite(value)) return 0.0F;
    return std::clamp(value, -kMaximumSignal, kMaximumSignal);
}

void PlexDelay::process(std::span<float> interleaved,
                        std::uint16_t channels) noexcept {
    if (channels == 0U || channels > 2U || capacity_frames_ < 2U) return;
    const std::size_t frames = interleaved.size() /
                               static_cast<std::size_t>(channels);
    const std::size_t active_lines = parameters_.active_lines;
    const float mix = effective_mix_;
    const float dry_mix = parameters_.kill_dry ? 0.0F : 1.0F - mix;
    const float balance_left = parameters_.balance > 0.0F
        ? 1.0F - parameters_.balance : 1.0F;
    const float balance_right = parameters_.balance < 0.0F
        ? 1.0F + parameters_.balance : 1.0F;
    std::array<float, plex_delay_line_count> pitch_age_base{};
    std::array<float, plex_delay_line_count> pitch_age_slope{};
    for (std::size_t line = 0; line < active_lines; ++line) {
        const float ratio = pitch_ratios_[line];
        if (parameters_.pitch_direction == PlexPitchDirection::reverse) {
            pitch_age_base[line] = static_cast<float>(pitch_granule_frames_);
            pitch_age_slope[line] = static_cast<float>(pitch_granule_frames_) *
                                    (1.0F + ratio);
        } else {
            pitch_age_base[line] = static_cast<float>(pitch_granule_frames_) *
                                   std::max(1.0F, ratio);
            pitch_age_slope[line] = static_cast<float>(pitch_granule_frames_) *
                                    (1.0F - ratio);
        }
    }

    for (std::size_t frame = 0; frame < frames; ++frame) {
        if (delay_lfo_ramp_remaining_ > 0U) {
            for (std::size_t line = 0; line < plex_delay_line_count; ++line) {
                delay_lfo_depth_frames_[line] += delay_lfo_depth_step_[line];
            }
            --delay_lfo_ramp_remaining_;
            if (delay_lfo_ramp_remaining_ == 0U) {
                delay_lfo_depth_frames_ = delay_lfo_target_depth_frames_;
                delay_lfo_active_ = false;
                for (std::size_t line = 0; line < active_lines; ++line) {
                    delay_lfo_active_ = delay_lfo_active_ ||
                        delay_lfo_depth_frames_[line] > 0.0F;
                }
            }
        }
        const float delay_lfo_modulation = delay_lfo_active_
            ? std::sin(delay_lfo_phase_) : 0.0F;
        const std::size_t offset = frame * static_cast<std::size_t>(channels);
        const float dry_left = safe_signal(interleaved[offset]);
        const float dry_right = channels == 2U
            ? safe_signal(interleaved[offset + 1U]) : dry_left;
        const float summed_input = channels == 2U
            ? 0.5F * (dry_left + dry_right) : dry_left;
        const float selected_input = channels == 1U
            ? dry_left
            : parameters_.input_select == PlexDelayInputSelect::left
                ? dry_left
                : parameters_.input_select == PlexDelayInputSelect::right
                    ? dry_right : summed_input;
        const float detector_peak = std::abs(selected_input);
        const float envelope_coefficient = detector_peak > envelope_value_
            ? envelope_attack_coefficient_ : envelope_release_coefficient_;
        envelope_value_ = envelope_coefficient * envelope_value_ +
            (1.0F - envelope_coefficient) * detector_peak;
        const float envelope_send_gain = !parameters_.envelope_enabled
            ? 1.0F
            : (envelope_value_ < envelope_threshold_linear_ ? 0.0F
                : std::clamp((envelope_value_ - envelope_threshold_linear_) /
                    std::max(1.0e-6F, 1.0F - envelope_threshold_linear_),
                    0.0F, 1.0F));
        const float input = parameters_.stack_mode == PlexDelayStackMode::hold
            ? 0.0F : safe_signal(selected_input * input_gain_linear_ *
                                 envelope_send_gain);
        const float diffused_input = process_input_diffusion(input);
        const float ducker_envelope_coefficient =
            detector_peak > ducker_envelope_
                ? ducker_attack_coefficient_ : ducker_release_coefficient_;
        ducker_envelope_ = ducker_envelope_coefficient * ducker_envelope_ +
            (1.0F - ducker_envelope_coefficient) * detector_peak;
        const float ducker_target =
            parameters_.ducker_attenuation_db > 0.0F &&
                    ducker_envelope_ >= ducker_threshold_linear_
                ? ducker_attenuation_linear_ : 1.0F;
        const float ducker_gain_coefficient = ducker_target < ducker_gain_
            ? ducker_attack_coefficient_ : ducker_release_coefficient_;
        ducker_gain_ = ducker_gain_coefficient * ducker_gain_ +
            (1.0F - ducker_gain_coefficient) * ducker_target;
        const float pre_delayed = pre_delay_frames_ == 0U
            ? diffused_input
            : storage_[read_index(pre_delay_frames_, plex_delay_line_count)];

        const float phase = pitch_granule_phase_;
        const float half_phase = phase < 0.5F ? phase + 0.5F : phase - 0.5F;
        const float fade = phase < 0.5F ? phase * 2.0F : (1.0F - phase) * 2.0F;
        const float fade_smooth = fade * fade * (3.0F - 2.0F * fade);
        const float fade_other = 1.0F - fade_smooth;
        std::array<float, plex_delay_line_count> taps{};
        std::array<float, plex_delay_line_count> feedback_taps{};
        float tap_sum = 0.0F;
        for (std::size_t line = 0; line < active_lines; ++line) {
            const float delayed = delay_lfo_active_ &&
                    delay_lfo_depth_frames_[line] > 0.0F
                ? read_modulated_delay(delay_lfo_modulation, line)
                : storage_[read_index(delay_frames_[line], line)];
            const float unshifted_tap = filter_feedback(delayed, line);
            if (pitch_history_capacity_frames_ > 1U) {
                pitch_history_storage_[line * pitch_history_capacity_frames_ +
                                       pitch_history_write_frame_] =
                    unshifted_tap;
            }
            taps[line] = unshifted_tap;
            if (parameters_.pitch_shift_enabled &&
                std::abs(pitch_ratios_[line] - 1.0F) > 1.0e-6F) {
                const float shifted_a = read_pitch_history(
                    pitch_age_base[line] + pitch_age_slope[line] * phase,
                    line);
                const float shifted_b = read_pitch_history(
                    pitch_age_base[line] + pitch_age_slope[line] * half_phase,
                    line);
                taps[line] = safe_signal(
                    shifted_a * fade_smooth + shifted_b * fade_other);
            }
            feedback_taps[line] = parameters_.stack_mode ==
                    PlexDelayStackMode::off
                ? taps[line] : delayed;
            tap_sum += feedback_taps[line];
        }
        const float tap_mean = tap_sum / static_cast<float>(active_lines);

        float wet_left = 0.0F;
        float wet_right = 0.0F;
        float wet_mono = 0.0F;
        for (std::size_t line = 0; line < active_lines; ++line) {
            const float levelled = taps[line] * parameters_.line_level[line] *
                                   parameters_.master_level;
            if (channels == 1U) {
                wet_mono += levelled *
                    (output_left_gains_[line] + output_right_gains_[line]) *
                    kInvSqrtTwo;
            } else {
                wet_left += levelled * output_left_gains_[line];
                wet_right += levelled * output_right_gains_[line];
            }
        }

        for (std::size_t line = 0; line < active_lines; ++line) {
            const float householder = 2.0F * tap_mean - feedback_taps[line];
            const float mixed_feedback = feedback_taps[line] *
                    (1.0F - parameters_.diffusion) +
                householder * parameters_.diffusion;
            const float feedback_gain =
                parameters_.stack_mode == PlexDelayStackMode::off
                    ? feedback_gains_[line] : 1.0F;
            storage_[line * capacity_frames_ + write_frame_] = safe_signal(
                pre_delayed + mixed_feedback * feedback_gain);
        }
        if (pre_delay_frames_ != 0U) {
            storage_[plex_delay_line_count * capacity_frames_ + write_frame_] =
                diffused_input;
        }
        write_frame_ = (write_frame_ + 1U) % capacity_frames_;
        pitch_history_write_frame_ = (pitch_history_write_frame_ + 1U) %
                                     pitch_history_capacity_frames_;
        pitch_granule_phase_ += pitch_granule_phase_increment_;
        if (pitch_granule_phase_ >= 1.0F) {
            pitch_granule_phase_ -= 1.0F;
            if (pitch_granule_target_frames_ != pitch_granule_frames_) {
                pitch_granule_frames_ = pitch_granule_target_frames_;
                pitch_granule_phase_increment_ =
                    1.0F / static_cast<float>(pitch_granule_frames_);
            }
        }
        if (delay_lfo_active_) {
            delay_lfo_phase_ += delay_lfo_phase_increment_;
            if (delay_lfo_phase_ >= 2.0F * static_cast<float>(kPi)) {
                delay_lfo_phase_ -= 2.0F * static_cast<float>(kPi);
            }
        }

        advance_wet_filter();
        if (channels == 1U) {
            wet_mono = process_wet_filter(wet_mono, 0U) * ducker_gain_;
        } else {
            wet_left = process_wet_filter(wet_left, 0U) * ducker_gain_;
            wet_right = process_wet_filter(wet_right, 1U) * ducker_gain_;
            const float mid = 0.5F * (wet_left + wet_right);
            const float side = 0.5F * (wet_left - wet_right) *
                               parameters_.stereo_spread;
            wet_left = safe_signal(mid + side);
            wet_right = safe_signal(mid - side);
        }

        if (channels == 1U) {
            interleaved[offset] = safe_signal(
                dry_left * dry_mix +
                wet_mono * mix * output_level_linear_);
        } else {
            interleaved[offset] = safe_signal(
                dry_left * dry_mix +
                wet_left * mix * output_level_linear_ * balance_left);
            interleaved[offset + 1U] = safe_signal(
                dry_right * dry_mix +
                wet_right * mix * output_level_linear_ * balance_right);
        }
    }
}

void PlexDelay::reset() noexcept {
    std::fill(storage_.begin(), storage_.end(), 0.0F);
    std::fill(pitch_history_storage_.begin(), pitch_history_storage_.end(), 0.0F);
    clear_input_diffusion();
    low_cut_input_.fill(0.0F);
    low_cut_output_.fill(0.0F);
    high_cut_output_.fill(0.0F);
    wet_filter_state_.fill({});
    wet_filter_coefficients_ = make_wet_filter(
        parameters_.wet_filter_frequency_hz);
    wet_filter_target_coefficients_ = wet_filter_coefficients_;
    wet_filter_coefficient_step_ = {0.0F, 0.0F, 0.0F, 0.0F, 0.0F};
    wet_filter_ramp_remaining_ = 0U;
    wet_filter_update_remaining_ = 0U;
    filter_lfo_phase_ = 0.0F;
    delay_lfo_phase_ = 0.0F;
    delay_lfo_ramp_remaining_ = 0U;
    delay_lfo_depth_frames_ = delay_lfo_target_depth_frames_;
    delay_lfo_active_ = false;
    if (parameters_.delay_lfo_enabled) {
        for (std::size_t line = 0; line < parameters_.active_lines; ++line) {
            delay_lfo_active_ = delay_lfo_active_ ||
                delay_lfo_depth_frames_[line] > 0.0F;
        }
    }
    envelope_value_ = 0.0F;
    ducker_envelope_ = 0.0F;
    ducker_gain_ = 1.0F;
    write_frame_ = 0U;
    pitch_history_write_frame_ = 0U;
    pitch_granule_phase_ = 0.0F;
    pitch_granule_frames_ = pitch_granule_target_frames_;
    pitch_granule_phase_increment_ =
        1.0F / static_cast<float>(pitch_granule_frames_);
}

} // namespace tabletfx
