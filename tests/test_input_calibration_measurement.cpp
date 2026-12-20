#include "tabletfx/audio/input_calibration_measurement.hpp"
#include "linux_jack_preset_host_support.hpp"
#include "windows_preset_host_support.hpp"

#include <algorithm>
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
using tabletfx::audio::input_calibration::Profile;
using tabletfx::audio::input_calibration::ReferenceSource;
using tabletfx::audio::input_calibration::make_profile_from_reference_tone;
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

void test_creates_exact_keyed_profile_transactionally() {
    const auto audio = make_tone(48000U, 1.0, 1000.0, 0.1);
    Profile profile{"old-endpoint", "old-input", -12.0, -18.0,
                    ReferenceSource::manual};
    Measurement measurement{123.0, -20.0, 40.0, 0.2, 99U};
    double full_scale_db_u = -3.0;
    std::string error;
    expect(make_profile_from_reference_tone(
               audio, 0U, 1000.0, "endpoint-opaque", "input-opaque",
               -18.0, ReferenceSource::manufacturer, profile, measurement,
               full_scale_db_u, error),
           "valid reference recording creates a profile");
    expect(profile.endpoint_key == "endpoint-opaque" &&
               profile.input_key == "input-opaque" &&
               profile.reference_source == ReferenceSource::manufacturer,
           "created profile retains the exact selected route keys and source");
    expect(std::abs(profile.measured_reference_dbfs -
                    20.0 * std::log10(0.1 / std::sqrt(2.0))) < 0.03,
           "created profile stores measured fundamental RMS dBFS");
    expect(std::abs(full_scale_db_u -
                    (profile.reference_level_dbu - profile.measured_reference_dbfs)) <
                    1.0e-12,
           "created profile derives full-scale analog dBu");
    expect(measurement.frames == 48000U && error.empty(),
           "profile creation returns the validated measurement report");

    const auto original_profile = profile;
    const auto original_measurement = measurement;
    const auto original_full_scale = full_scale_db_u;
    auto clipped = make_tone(48000U, 1.0, 1000.0, 1.0);
    expect(!make_profile_from_reference_tone(
               clipped, 0U, 1000.0, "different-endpoint", "different-input",
               -18.0, ReferenceSource::manual, profile, measurement,
               full_scale_db_u, error),
           "clipped reference cannot create or replace a profile");
    expect(profile == original_profile && measurement.frequency_hz ==
               original_measurement.frequency_hz &&
               measurement.measured_rms_dbfs == original_measurement.measured_rms_dbfs &&
               full_scale_db_u == original_full_scale,
           "failed profile creation leaves all output values unchanged");
}

void test_windows_profile_uses_the_opened_endpoint_identity() {
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::input_calibration::ProfileStore;
    using tabletfx::audio::preset_host::add_wasapi_input_calibration_from_recording;
    using tabletfx::audio::preset_host::input_calibration_reference_for_capture;

    constexpr std::string_view endpoint = "opaque-wasapi-endpoint";
    WasapiRuntimeInfo runtime{48000U, 128U, 1U, 1U};
    std::copy(endpoint.begin(), endpoint.end(),
              runtime.capture_endpoint_id_utf8.begin());
    runtime.capture_endpoint_id_utf8_length =
        static_cast<std::uint16_t>(endpoint.size());

    ProfileStore profiles;
    Measurement measurement{};
    double full_scale_db_u = 0.0;
    std::string error;
    expect(add_wasapi_input_calibration_from_recording(
               profiles, runtime, make_tone(48000U, 1.0, 1000.0, 0.1), 0U,
               1000.0, -18.0, ReferenceSource::manual, measurement,
               full_scale_db_u, error),
           "WASAPI profile records the opened capture endpoint");
    const auto* const profile = profiles.find(
        endpoint, "wasapi/capture/channel-0");
    expect(profile != nullptr &&
               std::abs(full_scale_db_u -
                        (-18.0 - measurement.measured_rms_dbfs)) < 1.0e-12,
           "WASAPI profile uses the channel-zero key and measured full scale");
    expect(input_calibration_reference_for_capture(profiles, runtime) ==
               std::optional<double>(full_scale_db_u),
           "WASAPI route resolves the profile only for its exact open endpoint");

    const auto profiles_before = profiles.profiles();
    const auto measurement_before = measurement;
    const auto full_scale_before = full_scale_db_u;
    runtime.capture_endpoint_id_utf8_length = 0U;
    expect(!add_wasapi_input_calibration_from_recording(
               profiles, runtime, make_tone(48000U, 1.0, 1000.0, 0.1), 0U,
               1000.0, -18.0, ReferenceSource::manual, measurement,
               full_scale_db_u, error),
           "WASAPI profile creation rejects an unidentified capture endpoint");
    expect(profiles.profiles() == profiles_before &&
               measurement.frames == measurement_before.frames &&
               full_scale_db_u == full_scale_before,
           "failed WASAPI route identification does not alter calibration state");

    const std::string overlong_endpoint(
        tabletfx::audio::input_calibration::kMaxOpaqueKeyBytes + 1U, 'x');
    std::copy(overlong_endpoint.begin(), overlong_endpoint.end(),
              runtime.capture_endpoint_id_utf8.begin());
    runtime.capture_endpoint_id_utf8_length =
        static_cast<std::uint16_t>(overlong_endpoint.size());
    expect(!input_calibration_reference_for_capture(profiles, runtime),
           "overlong WASAPI endpoint identity keeps calibration neutral");
    expect(!add_wasapi_input_calibration_from_recording(
               profiles, runtime, make_tone(48000U, 1.0, 1000.0, 0.1), 0U,
               1000.0, -18.0, ReferenceSource::manual, measurement,
               full_scale_db_u, error) && profiles.profiles() == profiles_before,
           "overlong WASAPI endpoint identity cannot create or replace a profile");
}

void test_linux_profiles_are_per_port_and_transactional() {
    using tabletfx::audio::input_calibration::ProfileStore;
    using tabletfx::audio::linux_jack::add_input_calibration_from_recording;
    using tabletfx::audio::linux_jack::input_calibration_reference_for_capture;

    AudioBuffer recording = make_tone(48000U, 1.0, 1000.0, 0.1, 2U);
    for (std::size_t frame = 0U; frame < recording.frames(); ++frame) {
        recording.interleaved[frame * 2U + 1U] =
            recording.interleaved[frame * 2U];
    }
    const std::vector<std::string> ports{"guitar:left", "guitar:right"};
    ProfileStore profiles;
    std::vector<Measurement> measurements;
    std::string error;
    expect(add_input_calibration_from_recording(
               profiles, recording, 1000.0, -18.0, ReferenceSource::manual,
               ports, measurements, error),
           "JACK creates one profile for each explicitly selected capture port");
    expect(profiles.find("guitar:left", "jack/capture/channel-0") != nullptr &&
               profiles.find("guitar:right", "jack/capture/channel-1") != nullptr &&
               measurements.size() == 2U,
           "JACK profiles retain exact port/channel mappings");
    const auto reference = input_calibration_reference_for_capture(
        profiles, ports, false, 2U);
    expect(reference.has_value() && measurements.size() == 2U &&
               std::abs(*reference - (-18.0 - measurements[0].measured_rms_dbfs)) <
                   1.0e-12,
           "matching stereo JACK port profiles resolve a common reference");

    const auto profiles_before = profiles.profiles();
    const auto measurements_before = measurements;
    for (std::size_t frame = 0U; frame < recording.frames(); ++frame) {
        recording.interleaved[frame * 2U + 1U] *= 10.0F;
    }
    expect(!add_input_calibration_from_recording(
               profiles, recording, 1000.0, -18.0, ReferenceSource::manual,
               ports, measurements, error),
           "JACK rejects the whole stereo profile update if one reference is clipped");
    expect(profiles.profiles() == profiles_before &&
               measurements.size() == measurements_before.size() &&
               measurements[0].frames == measurements_before[0].frames &&
               measurements[1].frames == measurements_before[1].frames,
           "failed JACK channel measurement leaves all existing profiles and reports unchanged");

    const std::vector<std::string> overlong_port{
        std::string(tabletfx::audio::input_calibration::kMaxOpaqueKeyBytes + 1U, 'p')};
    expect(!input_calibration_reference_for_capture(
               profiles, overlong_port, false, 1U),
           "overlong JACK port label remains a session key and activates no profile");
    const auto one_channel_recording = make_tone(48000U, 1.0, 1000.0, 0.1);
    const auto prior_profiles = profiles.profiles();
    expect(!add_input_calibration_from_recording(
               profiles, one_channel_recording, 1000.0, -18.0,
               ReferenceSource::manual, overlong_port, measurements, error) &&
               profiles.profiles() == prior_profiles,
           "overlong JACK port label cannot create or replace a profile");
}

} // namespace

int main() {
    test_measures_selected_channel_rms_and_frequency();
    test_rejects_wrong_frequency_clipping_short_and_noisy_input();
    test_rejects_unstable_or_invalid_capture();
    test_creates_exact_keyed_profile_transactionally();
    test_windows_profile_uses_the_opened_endpoint_identity();
    test_linux_profiles_are_per_port_and_transactional();
    if (failures != 0) {
        std::cerr << failures << " calibration measurement checks failed\n";
        return 1;
    }
    std::cout << "input calibration measurement checks passed\n";
    return 0;
}
