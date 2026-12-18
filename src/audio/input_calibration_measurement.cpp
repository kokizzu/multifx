#include "tabletfx/audio/input_calibration_measurement.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <numbers>
#include <string>
#include <utility>

namespace tabletfx::audio::input_calibration {
namespace {

constexpr std::uint32_t kMinSampleRate = 8000U;
constexpr std::uint32_t kMaxSampleRate = 192000U;
constexpr double kMinFrequencyHz = 20.0;
constexpr double kMaxFrequencyHz = 20000.0;
constexpr double kMinimumSeconds = 0.25;
constexpr double kMinimumCycles = 20.0;
constexpr double kMaximumFrequencyErrorRatio = 0.015;
constexpr double kMinimumSignalToResidualDb = 30.0;
constexpr double kMaximumPeak = 0.999;
constexpr double kMaximumLevelDriftDb = 0.5;

bool fail(std::string& error, const char* message) {
    error = message;
    return false;
}

bool solve_three_by_three(double matrix[3][4],
                          std::array<double, 3>& solution) noexcept {
    for (std::size_t column = 0U; column < 3U; ++column) {
        std::size_t pivot = column;
        for (std::size_t row = column + 1U; row < 3U; ++row) {
            if (std::abs(matrix[row][column]) >
                std::abs(matrix[pivot][column])) {
                pivot = row;
            }
        }
        if (std::abs(matrix[pivot][column]) < 1.0e-12) return false;
        if (pivot != column) {
            for (std::size_t entry = column; entry < 4U; ++entry) {
                std::swap(matrix[pivot][entry], matrix[column][entry]);
            }
        }
        const auto divisor = matrix[column][column];
        for (std::size_t entry = column; entry < 4U; ++entry) {
            matrix[column][entry] /= divisor;
        }
        for (std::size_t row = 0U; row < 3U; ++row) {
            if (row == column) continue;
            const auto factor = matrix[row][column];
            for (std::size_t entry = column; entry < 4U; ++entry) {
                matrix[row][entry] -= factor * matrix[column][entry];
            }
        }
    }
    for (std::size_t row = 0U; row < 3U; ++row) {
        solution[row] = matrix[row][3];
    }
    return true;
}

bool stable_level(const AudioBuffer& audio, std::size_t channel,
                  double& spread_db) noexcept {
    double minimum_db = std::numeric_limits<double>::infinity();
    double maximum_db = -std::numeric_limits<double>::infinity();
    for (std::size_t part = 0U; part < 4U; ++part) {
        const auto begin = audio.frames() * part / 4U;
        const auto end = audio.frames() * (part + 1U) / 4U;
        if (end <= begin) return false;
        double mean = 0.0;
        for (auto frame = begin; frame < end; ++frame) {
            mean += audio.interleaved[frame * audio.channels + channel];
        }
        const auto count = static_cast<double>(end - begin);
        mean /= count;
        double square_sum = 0.0;
        for (auto frame = begin; frame < end; ++frame) {
            const auto centered =
                static_cast<double>(audio.interleaved[frame * audio.channels + channel]) -
                mean;
            square_sum += centered * centered;
        }
        const auto rms = std::sqrt(square_sum / count);
        if (!(rms > 0.0) || !std::isfinite(rms)) return false;
        const auto level_db = 20.0 * std::log10(rms);
        minimum_db = std::min(minimum_db, level_db);
        maximum_db = std::max(maximum_db, level_db);
    }
    spread_db = maximum_db - minimum_db;
    return std::isfinite(spread_db);
}

} // namespace

bool measure_reference_tone(const AudioBuffer& audio, std::size_t channel,
                            double expected_frequency_hz,
                            Measurement& measurement, std::string& error) {
    if (audio.sample_rate < kMinSampleRate || audio.sample_rate > kMaxSampleRate) {
        return fail(error, "reference recording sample rate is outside 8-192 kHz");
    }
    if (audio.channels == 0U || channel >= audio.channels ||
        audio.interleaved.empty() ||
        audio.interleaved.size() % audio.channels != 0U) {
        return fail(error, "reference recording has no selected channel or is malformed");
    }
    if (!std::isfinite(expected_frequency_hz) ||
        expected_frequency_hz < kMinFrequencyHz ||
        expected_frequency_hz > kMaxFrequencyHz ||
        expected_frequency_hz >= static_cast<double>(audio.sample_rate) * 0.45) {
        return fail(error, "reference frequency is outside the supported audio range");
    }

    const auto frames = audio.frames();
    const auto duration = static_cast<double>(frames) / audio.sample_rate;
    if (duration < kMinimumSeconds ||
        duration * expected_frequency_hz < kMinimumCycles) {
        return fail(error, "reference recording is too short for a stable measurement");
    }

    double sum_y = 0.0;
    double peak = 0.0;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const auto value = static_cast<double>(
            audio.interleaved[frame * audio.channels + channel]);
        if (!std::isfinite(value)) {
            return fail(error, "reference recording contains a non-finite sample");
        }
        peak = std::max(peak, std::abs(value));
        if (peak >= kMaximumPeak) {
            return fail(error, "reference recording is clipped or too close to full scale");
        }
        sum_y += value;
    }

    const auto count = static_cast<double>(frames);
    const auto mean = sum_y / count;
    double crossing_count = 0.0;
    double first_crossing = 0.0;
    double last_crossing = 0.0;
    double previous = static_cast<double>(audio.interleaved[channel]) - mean;
    for (std::size_t frame = 1U; frame < frames; ++frame) {
        const auto value = static_cast<double>(
            audio.interleaved[frame * audio.channels + channel]);
        const auto centered = value - mean;
        if (previous <= 0.0 && centered > 0.0) {
            const auto fraction = -previous / (centered - previous);
            const auto crossing = static_cast<double>(frame - 1U) + fraction;
            if (crossing_count == 0.0) first_crossing = crossing;
            last_crossing = crossing;
            crossing_count += 1.0;
        }
        previous = centered;
    }
    if (crossing_count < 2.0 || !(last_crossing > first_crossing)) {
        return fail(error, "reference recording has too few clean sine cycles");
    }
    const auto measured_frequency = (crossing_count - 1.0) *
        static_cast<double>(audio.sample_rate) / (last_crossing - first_crossing);
    if (!std::isfinite(measured_frequency) ||
        std::abs(measured_frequency - expected_frequency_hz) >
            expected_frequency_hz * kMaximumFrequencyErrorRatio) {
        return fail(error, "recorded sine frequency differs from the selected reference");
    }

    // Fit using the measured frequency, not the nominal generator frequency,
    // so small reference-clock error does not bias the level estimate.
    const auto omega = 2.0 * std::numbers::pi * measured_frequency /
        static_cast<double>(audio.sample_rate);
    double sum_sin = 0.0;
    double sum_cos = 0.0;
    double sum_sin_sin = 0.0;
    double sum_sin_cos = 0.0;
    double sum_cos_cos = 0.0;
    double sum_y_sin = 0.0;
    double sum_y_cos = 0.0;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const auto angle = omega * static_cast<double>(frame);
        const auto sine = std::sin(angle);
        const auto cosine = std::cos(angle);
        const auto value = static_cast<double>(
            audio.interleaved[frame * audio.channels + channel]);
        sum_sin += sine;
        sum_cos += cosine;
        sum_sin_sin += sine * sine;
        sum_sin_cos += sine * cosine;
        sum_cos_cos += cosine * cosine;
        sum_y_sin += value * sine;
        sum_y_cos += value * cosine;
    }

    double normal_equations[3][4] = {
        {count, sum_sin, sum_cos, sum_y},
        {sum_sin, sum_sin_sin, sum_sin_cos, sum_y_sin},
        {sum_cos, sum_sin_cos, sum_cos_cos, sum_y_cos},
    };
    std::array<double, 3> coefficients{};
    if (!solve_three_by_three(normal_equations, coefficients)) {
        return fail(error, "reference recording cannot be fitted as a sine tone");
    }

    const auto amplitude = std::hypot(coefficients[1], coefficients[2]);
    const auto tone_rms = amplitude / std::sqrt(2.0);
    if (!(tone_rms > 0.0) || !std::isfinite(tone_rms)) {
        return fail(error, "reference tone level is too low to measure");
    }

    double residual_square_sum = 0.0;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const auto value = static_cast<double>(
            audio.interleaved[frame * audio.channels + channel]);
        const auto angle = omega * static_cast<double>(frame);
        const auto predicted = coefficients[0] + coefficients[1] * std::sin(angle) +
            coefficients[2] * std::cos(angle);
        const auto residual = value - predicted;
        residual_square_sum += residual * residual;
    }

    const auto residual_power = residual_square_sum / count;
    const auto tone_power = tone_rms * tone_rms;
    const auto signal_to_residual_db = residual_power <= 1.0e-24
        ? 240.0
        : 10.0 * std::log10(tone_power / residual_power);
    if (!std::isfinite(signal_to_residual_db) ||
        signal_to_residual_db < kMinimumSignalToResidualDb) {
        return fail(error, "reference recording contains too much noise or distortion");
    }

    double level_spread_db = 0.0;
    if (!stable_level(audio, channel, level_spread_db) ||
        level_spread_db > kMaximumLevelDriftDb) {
        return fail(error, "reference tone level changes during the recording");
    }

    const auto measured_rms_dbfs = 20.0 * std::log10(tone_rms);
    if (!std::isfinite(measured_rms_dbfs) || measured_rms_dbfs < -80.0 ||
        measured_rms_dbfs > 0.0) {
        return fail(error, "reference tone level is outside the measurable dBFS range");
    }

    measurement = Measurement{measured_frequency, measured_rms_dbfs,
                              signal_to_residual_db, peak, frames};
    error.clear();
    return true;
}

bool make_profile_from_reference_tone(
    const AudioBuffer& audio, const std::size_t channel,
    const double expected_frequency_hz, const std::string_view endpoint_key,
    const std::string_view input_key, const double reference_level_dbu,
    const ReferenceSource reference_source, Profile& profile,
    Measurement& measurement, double& full_scale_reference_db_u_out,
    std::string& error) {
    Profile candidate{std::string(endpoint_key), std::string(input_key),
                      reference_level_dbu, 0.0, reference_source};
    Measurement candidate_measurement;
    if (!measure_reference_tone(audio, channel, expected_frequency_hz,
                                candidate_measurement, error)) {
        return false;
    }
    candidate.measured_reference_dbfs = candidate_measurement.measured_rms_dbfs;
    if (!validate_profile(candidate, error)) return false;
    const auto full_scale = full_scale_reference_db_u(candidate);
    if (!full_scale.has_value()) {
        return fail(error, "measured profile is outside the supported full-scale dBu range");
    }

    profile = std::move(candidate);
    measurement = candidate_measurement;
    full_scale_reference_db_u_out = *full_scale;
    error.clear();
    return true;
}

} // namespace tabletfx::audio::input_calibration
