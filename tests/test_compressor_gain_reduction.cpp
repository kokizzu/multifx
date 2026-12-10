#include "tabletfx/effects/compressor.hpp"
#include "tabletfx/effects/fet_compressor.hpp"
#include "tabletfx/effects/multiband_compressor.hpp"
#include "tabletfx/effects/optical_compressor.hpp"
#include "tabletfx/effects/pedal_compressor.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <iostream>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr float kInputLevel = 0.5F;
constexpr std::size_t kFrames = 48000U;
constexpr std::size_t kBlockFrames = 128U;

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

template <typename Compressor>
float verify_applied_reduction(Compressor& measured,
                               Compressor& unmeasured,
                               float makeup_db) {
    require(std::abs(measured.gain_reduction_db()) < 1.0e-6F,
            "a fresh compressor must report zero gain reduction");
    const std::size_t state_bytes = measured.memory_bytes();
    std::vector<float> with_meter(kFrames, kInputLevel);
    std::vector<float> without_meter(kFrames, kInputLevel);

    for (std::size_t offset = 0; offset < kFrames; offset += kBlockFrames) {
        const std::size_t count = std::min(kBlockFrames, kFrames - offset);
        measured.process(std::span<float>(with_meter.data() + offset, count), 1U);
        unmeasured.process(std::span<float>(without_meter.data() + offset, count), 1U);
        const float current_reduction = measured.gain_reduction_db();
        require(std::isfinite(current_reduction) && current_reduction >= 0.0F,
                "compressor meter must report finite non-negative dB");
    }

    require(with_meter == without_meter,
            "reading the gain-reduction meter changed the processed samples");
    const float applied_gain = with_meter.back() / kInputLevel;
    require(applied_gain > 0.0F && std::isfinite(applied_gain),
            "steady-state compressor gain must be finite and positive");
    const float applied_gain_db = 20.0F * std::log10(applied_gain);
    const float expected_reduction = std::max(0.0F, makeup_db - applied_gain_db);
    const float reported_reduction = measured.gain_reduction_db();
    require(reported_reduction > 1.0F,
            "the configured over-threshold signal must produce measurable reduction");
    require(std::abs(reported_reduction - expected_reduction) < 0.02F,
            "reported reduction must describe applied gain with makeup excluded");
    require(measured.memory_bytes() == state_bytes,
            "reading gain reduction must not grow compressor state");

    measured.reset();
    require(std::abs(measured.gain_reduction_db()) < 1.0e-6F,
            "reset must clear the compressor gain-reduction reading");
    return reported_reduction;
}

void test_simple_compressor_meter() {
    tabletfx::CompressorParameters parameters;
    parameters.threshold_db = -30.0F;
    parameters.ratio = 4.0F;
    parameters.knee_db = 0.0F;
    parameters.attack_ms = 0.1F;
    parameters.release_ms = 100.0F;
    parameters.makeup_db = 6.0F;
    tabletfx::Compressor measured(kSampleRate, parameters);
    tabletfx::Compressor unmeasured(kSampleRate, parameters);
    static_cast<void>(verify_applied_reduction(measured, unmeasured, 6.0F));
}

void test_pedal_compressor_meter() {
    tabletfx::PedalCompressorParameters parameters;
    parameters.sensitivity = 0.9F;
    parameters.sustain = 0.9F;
    parameters.attack = 0.0F;
    parameters.level_db = 6.0F;
    tabletfx::PedalCompressor measured(kSampleRate, parameters);
    tabletfx::PedalCompressor unmeasured(kSampleRate, parameters);
    static_cast<void>(verify_applied_reduction(measured, unmeasured, 6.0F));
}

void test_optical_compressor_meter() {
    tabletfx::OpticalCompressorParameters parameters;
    parameters.threshold_db = -30.0F;
    parameters.ratio = 4.0F;
    parameters.knee_db = 0.0F;
    parameters.attack_ms = 0.1F;
    parameters.release_ms = 20.0F;
    parameters.program_release_ms = 1000.0F;
    parameters.rms_window_ms = 2.0F;
    parameters.makeup_db = 6.0F;
    tabletfx::OpticalCompressor measured(kSampleRate, parameters);
    tabletfx::OpticalCompressor unmeasured(kSampleRate, parameters);
    static_cast<void>(verify_applied_reduction(measured, unmeasured, 6.0F));
}

void test_fet_compressor_meter() {
    tabletfx::FetCompressorParameters parameters;
    parameters.threshold_db = -30.0F;
    parameters.ratio = 4.0F;
    parameters.knee_db = 0.0F;
    parameters.attack_ms = 0.1F;
    parameters.release_ms = 20.0F;
    parameters.makeup_db = 6.0F;
    tabletfx::FetCompressor measured(kSampleRate, parameters);
    tabletfx::FetCompressor unmeasured(kSampleRate, parameters);
    static_cast<void>(verify_applied_reduction(measured, unmeasured, 6.0F));
}

void test_multiband_meter_reports_strongest_unmuted_band() {
    tabletfx::MultibandCompressorParameters boosted;
    boosted.bands[0].threshold_db = -40.0F;
    boosted.bands[0].ratio = 6.0F;
    boosted.bands[0].knee_db = 0.0F;
    boosted.bands[0].level_db = 6.0F;
    for (std::size_t band = 1; band < boosted.bands.size(); ++band) {
        boosted.bands[band].ratio = 1.0F;
    }
    auto neutral = boosted;
    neutral.bands[0].level_db = 0.0F;
    tabletfx::MultibandCompressor measured(kSampleRate, 1U, boosted);
    tabletfx::MultibandCompressor unmeasured(kSampleRate, 1U, boosted);
    tabletfx::MultibandCompressor neutral_level_reference(kSampleRate, 1U, neutral);
    const std::size_t state_bytes = measured.memory_bytes();
    std::vector<float> with_meter(kFrames, 0.8F);
    std::vector<float> without_meter(kFrames, 0.8F);
    std::vector<float> neutral_level(kFrames, 0.8F);

    for (std::size_t offset = 0; offset < kFrames; offset += kBlockFrames) {
        const std::size_t count = std::min(kBlockFrames, kFrames - offset);
        measured.process(std::span<float>(with_meter.data() + offset, count), 1U);
        unmeasured.process(std::span<float>(without_meter.data() + offset, count), 1U);
        neutral_level_reference.process(
            std::span<float>(neutral_level.data() + offset, count), 1U);
        require(std::isfinite(measured.gain_reduction_db()) &&
                    measured.gain_reduction_db() >= 0.0F,
                "multiband meter must report finite non-negative dB");
    }

    require(with_meter == without_meter,
            "reading multiband gain reduction changed processed samples");
    const float reported = measured.gain_reduction_db();
    const float unlevelled = neutral_level_reference.gain_reduction_db();
    require(reported > 1.0F,
            "the active low band must report gain reduction");
    require(std::abs(reported - unlevelled) < 1.0e-4F,
            "multiband meter must exclude band output-level gain");
    require(measured.memory_bytes() == state_bytes,
            "multiband gain-reduction reads must not grow processor state");

    boosted.bands[0].muted = true;
    measured.configure(kSampleRate, boosted);
    require(std::abs(measured.gain_reduction_db()) < 1.0e-6F,
            "muted bands must not contribute to the maximum meter reading");
    measured.reset();
    require(std::abs(measured.gain_reduction_db()) < 1.0e-6F,
            "reset must clear the multiband gain-reduction reading");
}

} // namespace

int main() {
    try {
        test_simple_compressor_meter();
        test_pedal_compressor_meter();
        test_optical_compressor_meter();
        test_fet_compressor_meter();
        test_multiband_meter_reports_strongest_unmuted_band();
        std::cout << "All compressor gain-reduction meter tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Compressor gain-reduction meter test failed: "
                  << error.what() << '\n';
        return 1;
    }
}
