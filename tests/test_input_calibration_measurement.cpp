#include "tabletfx/audio/input_calibration_measurement.hpp"

#include <cmath>
#include <iostream>
#include <limits>
#include <numbers>
#include <string>
#include <string_view>
#include <vector>

namespace {

using tabletfx::AudioBuffer;
using tabletfx::audio::input_calibration::Measurement;
using tabletfx::audio::input_calibration::measure_reference_tone;

int failures = 0;

void expect(bool condition, std::string_view message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        ++failures;
    }
}

AudioBuffer make_tone(std::uint32_t sample_rate, double seconds,
                      double frequency_hz, double peak, std::uint16_t channels = 1U,
                      double dc_offset = 0.0) {
    const auto frames = static_cast<std::size_t>(sample_rate * seconds);
    AudioBuffer audio{sample_rate, channels, {}};
    audio.interleaved.resize(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const auto time = static_cast<double>(frame) / sample_rate;
        const auto value = dc_offset + peak * std::sin(
            2.0 * std::numbers::pi * frequency_hz * time);
        for (std::size_t channel = 0U; channel < channels; ++channel) {
            audio.interleaved[frame * channels + channel] =
                static_cast<float>(value * (channel == 0U ? 1.0 : 0.5));
        }
    }
    return audio;
}

void test_measures_selected_channel_rms_and_frequency() {
    auto audio = make_tone(48000U, 1.0, 1001.0, 0.1, 2U, 0.025);
    Measurement measurement;
    std::string error;
    expect(measure_reference_tone(audio, 0U, 1000.0, measurement, error),
           "stable sine within the reference-frequency tolerance measures");
    expect(std::abs(measurement.frequency_hz - 1001.0) < 0.5,
           "reported frequency reflects the selected channel");
    expect(std::abs(measurement.measured_rms_dbfs -
                    20.0 * std::log10(0.1 / std::sqrt(2.0))) < 0.03,
           "reported dBFS is the fitted sine RMS with DC removed");
    expect(measurement.signal_to_residual_db > 100.0,
           "clean sine has high fitted-signal to residual ratio");
    expect(measurement.frames == 48000U,
           "measurement reports analyzed frame count");

    Measurement second_channel;
    expect(measure_reference_tone(audio, 1U, 1000.0, second_channel, error),
           "second channel can be measured explicitly");
    expect(std::abs(second_channel.measured_rms_dbfs -
                    (measurement.measured_rms_dbfs - 6.020599913)) < 0.03,
           "channel selection does not combine stereo levels");
}

void test_rejects_wrong_frequency_clipping_short_and_noisy_input() {
    Measurement measurement;
    std::string error;
    expect(!measure_reference_tone(make_tone(48000U, 1.0, 800.0, 0.1), 0U,
                                   1000.0, measurement, error) && !error.empty(),
           "tone outside frequency tolerance is rejected");
    expect(!measure_reference_tone(make_tone(48000U, 1.0, 1000.0, 1.0), 0U,
                                   1000.0, measurement, error),
           "full-scale reference recording is rejected as clipped");
    expect(!measure_reference_tone(make_tone(48000U, 0.1, 1000.0, 0.1), 0U,
                                   1000.0, measurement, error),
           "too-short recording is rejected");

    auto noisy = make_tone(48000U, 1.0, 1000.0, 0.1);
    for (std::size_t frame = 0U; frame < noisy.frames(); ++frame) {
        const auto time = static_cast<double>(frame) / noisy.sample_rate;
        noisy.interleaved[frame] += static_cast<float>(0.03 * std::sin(
            2.0 * std::numbers::pi * 731.0 * time));
    }
    expect(!measure_reference_tone(noisy, 0U, 1000.0, measurement, error),
           "large non-reference component is rejected");
}

void test_rejects_unstable_or_invalid_capture() {
    auto unstable = make_tone(48000U, 1.0, 1000.0, 0.1);
    for (std::size_t frame = unstable.frames() / 2U;
         frame < unstable.frames(); ++frame) {
        unstable.interleaved[frame] *= 1.8F;
    }
    Measurement measurement;
    std::string error;
    expect(!measure_reference_tone(unstable, 0U, 1000.0, measurement, error),
           "level change during the recording is rejected");

    auto invalid = make_tone(48000U, 1.0, 1000.0, 0.1);
    invalid.interleaved[100U] = std::numeric_limits<float>::quiet_NaN();
    expect(!measure_reference_tone(invalid, 0U, 1000.0, measurement, error),
           "non-finite samples are rejected");
    expect(!measure_reference_tone(make_tone(48000U, 1.0, 1000.0, 0.1), 1U,
                                   1000.0, measurement, error),
           "missing channel is rejected");
    expect(!measure_reference_tone(make_tone(48000U, 1.0, 1000.0, 0.1), 0U,
                                   0.0, measurement, error),
           "invalid reference frequency is rejected");

    AudioBuffer malformed{48000U, 2U, {0.0F, 0.1F, 0.2F}};
    expect(!measure_reference_tone(malformed, 0U, 1000.0, measurement, error),
           "malformed interleaved buffer is rejected");
}

} // namespace

int main() {
    test_measures_selected_channel_rms_and_frequency();
    test_rejects_wrong_frequency_clipping_short_and_noisy_input();
    test_rejects_unstable_or_invalid_capture();
    if (failures != 0) {
        std::cerr << failures << " calibration measurement checks failed\n";
        return 1;
    }
    std::cout << "input calibration measurement checks passed\n";
    return 0;
}
