#pragma once

#include "tabletfx/wav.hpp"

#include <cstddef>
#include <string>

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

} // namespace tabletfx::audio::input_calibration
