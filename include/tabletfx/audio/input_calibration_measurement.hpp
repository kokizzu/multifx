#pragma once

#include "tabletfx/audio/input_calibration_profile.hpp"
#include "tabletfx/wav.hpp"

#include <cstddef>
#include <string>
#include <string_view>

namespace tabletfx::audio::input_calibration {

struct Measurement {
    double frequency_hz = 0.0;
    double measured_rms_dbfs = 0.0;
    double signal_to_residual_db = 0.0;
    double peak = 0.0;
    std::size_t frames = 0U;
};

// Analyze an offline recording of a known sine reference. This control-thread
// helper rejects unstable, noisy, clipped, or incorrectly tuned signals and
// never allocates audio scratch proportional to the input size.
bool measure_reference_tone(const AudioBuffer& audio, std::size_t channel,
                            double expected_frequency_hz,
                            Measurement& measurement, std::string& error);

// Create a validated exact-route profile from a known analog reference. The
// caller persists the returned profile on the control thread after verifying
// that its endpoint/input keys came from the currently selected host route.
bool make_profile_from_reference_tone(
    const AudioBuffer& audio, std::size_t channel,
    double expected_frequency_hz, std::string_view endpoint_key,
    std::string_view input_key, double reference_level_dbu,
    ReferenceSource reference_source, Profile& profile,
    Measurement& measurement, double& full_scale_reference_db_u_out,
    std::string& error);

} // namespace tabletfx::audio::input_calibration
