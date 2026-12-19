#include "tabletfx/effects/multiband_compressor.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace tabletfx {

MultibandCompressor::MultibandCompressor(
    float sample_rate, std::uint16_t channels,
    MultibandCompressorParameters parameters)
    : sample_rate_(sample_rate), channels_(channels) {
    if (!std::isfinite(sample_rate_) || sample_rate_ < kMinimumSampleRate ||
        sample_rate_ > kMaximumSampleRate || channels_ == 0 ||
        channels_ > kMaximumChannels) {
        throw std::invalid_argument(
            "MultibandCompressor requires 8–192 kHz and mono or stereo channels");
    }
    configure(sample_rate_, parameters);
}

void MultibandCompressor::configure(
    float sample_rate, MultibandCompressorParameters parameters) noexcept {
    sample_rate_ = std::isfinite(sample_rate) &&
                           sample_rate >= kMinimumSampleRate &&
                           sample_rate <= kMaximumSampleRate
        ? sample_rate
        : 48000.0F;
    prepare_low_band_audio_high_pass();
    peak_maximizer_release_coefficient_ = std::exp(
        -1.0F / (sample_rate_ * kPeakMaximizerReleaseMs * 0.001F));
    peak_maximizer_inverse_release_coefficient_ =
        1.0F / peak_maximizer_release_coefficient_;
    peak_maximizer_envelope_ = 0.0F;
    peak_maximizer_target_gain_ = 1.0F;
    peak_maximizer_gain_ = 1.0F;
    peak_maximizer_disable_ramp_remaining_ = 0U;
    peak_maximizer_disable_gain_step_ = 0.0F;
    harmonic_mode_mix_ = {};
    harmonic_mode_step_ = {};
    harmonic_mode_ramp_remaining_ = {};
    harmonic_dc_x1_ = {};
    harmonic_dc_y1_ = {};
    harmonic_dc_initialized_ = {};
    for (auto& mix : harmonic_mode_mix_) {
        mix[static_cast<std::size_t>(MultibandHarmonicMode::Clean)] = 1.0F;
    }
    harmonic_dc_blocker_coefficient_ = std::exp(
        -2.0F * kPi * kHarmonicDcBlockerHz / sample_rate_);
    set_parameters(parameters);
    restart_harmonic_modes_from_clean();
    was_bypassed_ = false;
}

void MultibandCompressor::set_parameters(
    MultibandCompressorParameters parameters) noexcept {
    const bool was_peak_maximize_enabled = parameters_.peak_maximize;
    const float maximum_frequency = sample_rate_ * 0.45F;
    const float maximum_low_mid = std::min(5000.0F, maximum_frequency);
    const float maximum_mid_high = std::min(10000.0F, maximum_frequency);
    parameters.mid_high_crossover_hz = bounded(
        parameters.mid_high_crossover_hz, 3000.0F, 100.0F,
        maximum_mid_high);
    const float low_mid_maximum = std::min(
        maximum_low_mid, parameters.mid_high_crossover_hz - 10.0F);
    parameters.low_mid_crossover_hz = bounded(
        parameters.low_mid_crossover_hz, 250.0F, 50.0F,
        std::max(50.0F, low_mid_maximum));
    parameters.mix = bounded(parameters.mix, 1.0F, 0.0F, 1.0F);
    parameters.cross_band_link = bounded(
        parameters.cross_band_link, 0.0F, 0.0F, 1.0F);
    if (parameters.crossover_slope !=
            MultibandCrossoverSlope::TwelveDbPerOctave &&
        parameters.crossover_slope !=
            MultibandCrossoverSlope::TwentyFourDbPerOctave) {
        parameters.crossover_slope =
            MultibandCrossoverSlope::TwentyFourDbPerOctave;
    }

    parameters.output_level_db = bounded(
        parameters.output_level_db, 0.0F, -24.0F, 12.0F);
    parameters.balance_percent = bounded(
        parameters.balance_percent, 0.0F, -100.0F, 100.0F);
    if (parameters.bypass_mode != MultibandBypassMode::Thru &&
        parameters.bypass_mode != MultibandBypassMode::Mute) {
        parameters.bypass_mode = MultibandBypassMode::Thru;
    }

    if (parameters.peak_maximize && !was_peak_maximize_enabled) {
        peak_maximizer_envelope_ = 0.0F;
        peak_maximizer_target_gain_ = 1.0F;
        peak_maximizer_disable_ramp_remaining_ = 0U;
        peak_maximizer_disable_gain_step_ = 0.0F;
    } else if (!parameters.peak_maximize && was_peak_maximize_enabled) {
        peak_maximizer_disable_ramp_remaining_ = std::max<std::size_t>(
            1U, static_cast<std::size_t>(std::lround(
                    static_cast<double>(sample_rate_) *
                    kPeakMaximizerDisableRampMs / 1000.0)));
        peak_maximizer_disable_gain_step_ =
            (1.0F - peak_maximizer_gain_) /
            static_cast<float>(peak_maximizer_disable_ramp_remaining_);
    }

    for (std::size_t band_index = 0U; band_index < kBandCount;
         ++band_index) {
        MultibandBandParameters& band = parameters.bands[band_index];
        band.threshold_db = bounded(band.threshold_db, -18.0F, -60.0F, 0.0F);
        band.ratio = bounded(band.ratio, 1.0F, 1.0F, 20.0F);
        band.attack_ms = bounded(band.attack_ms, 10.0F, 0.1F, 200.0F);
        band.release_ms = bounded(band.release_ms, 100.0F, 5.0F, 2000.0F);
        band.level_db = bounded(band.level_db, 0.0F, -24.0F, 24.0F);
        band.knee_db = bounded(band.knee_db, 6.0F, 0.0F, 18.0F);
        if (band.detector != MultibandDetector::Rms &&
            band.detector != MultibandDetector::Peak) {
            band.detector = MultibandDetector::Rms;
        }
        if (band.harmonic_mode != MultibandHarmonicMode::Clean &&
            band.harmonic_mode != MultibandHarmonicMode::Dist2 &&
            band.harmonic_mode != MultibandHarmonicMode::Dist3) {
            band.harmonic_mode = MultibandHarmonicMode::Clean;
        }
        if (band.harmonic_mode !=
            parameters_.bands[band_index].harmonic_mode) {
            const std::size_t ramp_frames = std::max<std::size_t>(
                1U, static_cast<std::size_t>(std::lround(
                        static_cast<double>(sample_rate_) *
                        kHarmonicModeRampMs / 1000.0)));
            auto& mix = harmonic_mode_mix_[band_index];
            auto& step = harmonic_mode_step_[band_index];
            const std::size_t target =
                static_cast<std::size_t>(band.harmonic_mode);
            harmonic_mode_ramp_remaining_[band_index] = ramp_frames;
            for (std::size_t mode = 0U; mode < mix.size(); ++mode) {
                const float target_mix = mode == target ? 1.0F : 0.0F;
                step[mode] = (target_mix - mix[mode]) /
                             static_cast<float>(ramp_frames);
            }
        }
    }
    const float high_pass_target =
        parameters.low_band_audio_high_pass ? 1.0F : 0.0F;
    const float mix_target = parameters.mix;
    parameters_ = parameters;
    if (mix_target != mix_target_) {
        mix_target_ = mix_target;
        mix_ramp_remaining_ = mix_target_ == mix_
            ? 0U
            : std::max<std::size_t>(
                  1U, static_cast<std::size_t>(std::lround(
                          static_cast<double>(sample_rate_) *
                          kMixRampMs / 1000.0)));
        mix_step_ = mix_ramp_remaining_ > 0U
            ? (mix_target_ - mix_) /
                  static_cast<float>(mix_ramp_remaining_)
            : 0.0F;
    }
    if (high_pass_target != low_band_audio_high_pass_target_mix_) {
        low_band_audio_high_pass_target_mix_ = high_pass_target;
        low_band_audio_high_pass_ramp_remaining_ = std::max<std::size_t>(
            1U, static_cast<std::size_t>(std::lround(
                    static_cast<double>(sample_rate_) *
                    kLowBandAudioHighPassRampMs / 1000.0)));
        low_band_audio_high_pass_mix_step_ =
            (low_band_audio_high_pass_target_mix_ -
             low_band_audio_high_pass_mix_) /
            static_cast<float>(low_band_audio_high_pass_ramp_remaining_);
    }
    prepare_crossover();
    prepare_time_coefficients();
    prepare_band_levels();
}

float MultibandCompressor::effective_attack_ms(std::size_t band) const noexcept {
    return band < kBandCount ? effective_attack_ms_[band] : 0.0F;
}

float MultibandCompressor::effective_release_ms(std::size_t band) const noexcept {
    return band < kBandCount ? effective_release_ms_[band] : 0.0F;
}

void MultibandCompressor::process(std::span<float> interleaved,
                                  std::uint16_t channels) noexcept {
    process_impl(interleaved, channels, {}, 0U);
}

void MultibandCompressor::process_with_detector(
    std::span<float> interleaved, std::uint16_t channels,
    std::span<const float> detector,
    std::uint16_t detector_channels) noexcept {
    if (detector.empty()) {
        process(interleaved, channels);
        return;
    }
    if (channels != channels_ || channels == 0U ||
        interleaved.size() % channels != 0U || detector_channels == 0U ||
        detector_channels > kMaximumChannels ||
        detector.size() % detector_channels != 0U ||
        detector.size() / detector_channels != interleaved.size() / channels) {
        return;
    }
    process_impl(interleaved, channels, detector, detector_channels);
}

void MultibandCompressor::process_impl(
    std::span<float> interleaved, std::uint16_t channels,
    std::span<const float> detector_bus,
    std::uint16_t detector_channels) noexcept {
    if (channels != channels_ || channels == 0) {
        return;
    }
    if (was_bypassed_) {
        restart_harmonic_modes_from_clean();
        was_bypassed_ = false;
    }

    const float output_level_gain = db_to_linear(parameters_.output_level_db);
    const float balance = parameters_.balance_percent / 100.0F;
    const std::array<float, kMaximumChannels> balance_gain{
        channels_ == 2U ? 1.0F - std::max(0.0F, balance) : 1.0F,
        1.0F - std::max(0.0F, -balance)};

    const std::size_t frames = interleaved.size() / channels_;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        std::array<std::array<float, kMaximumChannels>, kBandCount> band_audio{};
        std::array<float, kMaximumChannels> aligned_dry{};

        const std::size_t offset = frame * channels_;
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const float input = std::clamp(
                std::isfinite(interleaved[offset + channel])
                    ? interleaved[offset + channel]
                    : 0.0F,
                -kInputLimit, kInputLimit);
            const float low_band = run_crossover_low(
                0U, input, channel, kProgramLowMidPath);
            const float above_low = run_crossover_high(
                0U, input, channel, kProgramLowMidPath);
            // Matching the second crossover's all-pass phase path on Low keeps
            // the neutral three-band sum flat after the sequential split.
            band_audio[0U][channel] = run_crossover_allpass(
                1U, low_band, channel, kProgramLowMidPath);
            band_audio[1U][channel] = run_crossover_low(
                1U, above_low, channel, kProgramMidHighPath);
            band_audio[2U][channel] = run_crossover_high(
                1U, above_low, channel, kProgramMidHighPath);
            if (mix_ < 1.0F || mix_target_ < 1.0F ||
                mix_ramp_remaining_ > 0U) {
                aligned_dry[channel] = band_audio[0U][channel] +
                                       band_audio[1U][channel] +
                                       band_audio[2U][channel];
            }
        }

        std::array<float, kBandCount> detector_levels{};
        if (detector_bus.empty()) {
            for (std::size_t band = 0; band < kBandCount; ++band) {
                float peak = 0.0F;
                float square_sum = 0.0F;
                for (std::uint16_t channel = 0; channel < channels_; ++channel) {
                    const float value = band_audio[band][channel];
                    peak = std::max(peak, std::abs(value));
                    square_sum += value * value;
                }
                detector_levels[band] =
                    parameters_.bands[band].detector ==
                            MultibandDetector::Peak
                        ? peak
                        : std::sqrt(square_sum / static_cast<float>(channels_));
            }
        } else {
            std::array<std::array<float, kMaximumChannels>, kBandCount>
                detector_audio{};
            for (std::uint16_t detector_channel = 0U;
                 detector_channel < detector_channels; ++detector_channel) {
                const float input = std::clamp(
                    std::isfinite(detector_bus[
                        frame * detector_channels + detector_channel])
                        ? detector_bus[
                              frame * detector_channels + detector_channel]
                        : 0.0F,
                    -kInputLimit, kInputLimit);
                const float low_band = run_crossover_low(
                    0U, input, detector_channel, kDetectorLowMidPath);
                const float above_low = run_crossover_high(
                    0U, input, detector_channel, kDetectorLowMidPath);
                detector_audio[0U][detector_channel] =
                    run_crossover_allpass(
                        1U, low_band, detector_channel,
                        kDetectorLowMidPath);
                detector_audio[1U][detector_channel] = run_crossover_low(
                    1U, above_low, detector_channel,
                    kDetectorMidHighPath);
                detector_audio[2U][detector_channel] = run_crossover_high(
                    1U, above_low, detector_channel,
                    kDetectorMidHighPath);
            }

            for (std::size_t band = 0U; band < kBandCount; ++band) {
                float peak = 0.0F;
                float square_sum = 0.0F;
                for (std::uint16_t detector_channel = 0U;
                     detector_channel < detector_channels;
                     ++detector_channel) {
                    const float value = detector_audio[band][detector_channel];
                    peak = std::max(peak, std::abs(value));
                    square_sum += value * value;
                }
                detector_levels[band] =
                    parameters_.bands[band].detector ==
                            MultibandDetector::Peak
                        ? peak
                        : std::sqrt(square_sum /
                                    static_cast<float>(detector_channels));
            }
        }

        for (std::size_t band = 0; band < kBandCount; ++band) {
            const float detector_level = detector_levels[band];
            BandState& state = band_state_[band];
            float transient_strength = 0.0F;
            if (parameters_.auto_attack_release) {
                state.auto_fast_probe = auto_fast_probe_coefficient_ *
                                            state.auto_fast_probe +
                                        (1.0F - auto_fast_probe_coefficient_) *
                                            detector_level;
                state.auto_slow_probe = auto_slow_probe_coefficient_ *
                                            state.auto_slow_probe +
                                        (1.0F - auto_slow_probe_coefficient_) *
                                            detector_level;
                const float probe_max = std::max(
                    {state.auto_fast_probe, state.auto_slow_probe, 1.0e-4F});
                const float change = std::abs(state.auto_fast_probe -
                                              state.auto_slow_probe) /
                                     probe_max;
                state.transient_strength = std::clamp(
                    std::max(change, state.transient_strength *
                                         auto_hold_decay_coefficient_),
                    0.0F, 1.0F);
                transient_strength = state.transient_strength;
            } else {
                state.transient_strength = 0.0F;
                state.auto_fast_probe = detector_level;
                state.auto_slow_probe = detector_level;
            }

            const MultibandBandParameters& band_parameters =
                parameters_.bands[band];
            const float scale = 1.0F -
                (1.0F - kMinimumAutoTimeScale) * transient_strength;
            effective_attack_ms_[band] = band_parameters.attack_ms * scale;
            effective_release_ms_[band] = band_parameters.release_ms * scale;
            const float envelope_coefficient = detector_level > state.envelope
                ? time_coefficient_for(attack_coefficient_, band,
                                       transient_strength)
                : time_coefficient_for(release_coefficient_, band,
                                       transient_strength);
            state.envelope = envelope_coefficient * state.envelope +
                             (1.0F - envelope_coefficient) * detector_level;
            if (state.envelope < kDenormalGuard) {
                state.envelope = 0.0F;
            }
        }

        std::array<float, kBandCount> band_reduction_db{};
        float maximum_reduction_db = 0.0F;
        for (std::size_t band = 0U; band < kBandCount; ++band) {
            band_reduction_db[band] = compression_reduction_db(
                band_state_[band].envelope, parameters_.bands[band]);
            maximum_reduction_db = std::max(
                maximum_reduction_db, band_reduction_db[band]);
        }

        if (low_band_audio_high_pass_ramp_remaining_ > 0U) {
            low_band_audio_high_pass_mix_ +=
                low_band_audio_high_pass_mix_step_;
            --low_band_audio_high_pass_ramp_remaining_;
            if (low_band_audio_high_pass_ramp_remaining_ == 0U) {
                low_band_audio_high_pass_mix_ =
                    low_band_audio_high_pass_target_mix_;
                if (low_band_audio_high_pass_target_mix_ == 0.0F) {
                    low_band_audio_high_pass_state_ = {};
                }
            }
        }

        std::array<float, kMaximumChannels> wet_output{};
        for (std::size_t band = 0; band < kBandCount; ++band) {
            const MultibandBandParameters& band_parameters =
                parameters_.bands[band];
            const float linked_reduction_db = band_reduction_db[band] +
                parameters_.cross_band_link *
                    (maximum_reduction_db - band_reduction_db[band]);
            const float compression = db_to_linear(-linked_reduction_db);
            const bool harmonic_mode_active =
                harmonic_mode_ramp_remaining_[band] > 0U ||
                band_parameters.harmonic_mode != MultibandHarmonicMode::Clean;
            for (std::uint16_t channel = 0; channel < channels_; ++channel) {
                float band_sample = band_audio[band][channel] * compression;
                if (band == 0U &&
                    (low_band_audio_high_pass_mix_ > 0.0F ||
                     low_band_audio_high_pass_target_mix_ > 0.0F)) {
                    const float filtered = run_biquad(
                        band_sample, low_band_audio_high_pass_state_[channel],
                        low_band_audio_high_pass_coefficients_);
                    band_sample += low_band_audio_high_pass_mix_ *
                                   (filtered - band_sample);
                }
                if (harmonic_mode_active) {
                    band_sample = process_harmonic_mode(
                        band, channel, band_sample);
                }
                if (!band_parameters.muted) {
                    wet_output[channel] += band_sample * band_level_gain_[band] *
                                           output_level_gain * balance_gain[channel];
                }
            }
            if (harmonic_mode_active) {
                advance_harmonic_mode(band);
            }
        }

        advance_mix();
        std::array<float, kMaximumChannels> output{};
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            if (mix_ >= 1.0F) {
                output[channel] = wet_output[channel];
            } else {
                const float dry_output = aligned_dry[channel] *
                    output_level_gain * balance_gain[channel];
                output[channel] = wet_output[channel] * mix_ +
                    dry_output * (1.0F - mix_);
            }
        }

        float frame_peak = 0.0F;
        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            const float value = std::isfinite(output[channel])
                ? output[channel]
                : 0.0F;
            output[channel] = std::clamp(value, -kOutputLimit, kOutputLimit);
            frame_peak = std::max(frame_peak, std::abs(output[channel]));
        }

        bool enforce_peak_ceiling = parameters_.peak_maximize;
        if (parameters_.peak_maximize) {
            const float released_peak = peak_maximizer_envelope_ *
                peak_maximizer_release_coefficient_;
            if (frame_peak > released_peak) {
                peak_maximizer_envelope_ = frame_peak;
                const float maximum_gain_peak =
                    kPeakMaximizerCeiling / kPeakMaximizerMaximumGain;
                peak_maximizer_target_gain_ = frame_peak > maximum_gain_peak
                    ? kPeakMaximizerCeiling / frame_peak
                    : kPeakMaximizerMaximumGain;
            } else {
                peak_maximizer_envelope_ = released_peak;
                peak_maximizer_target_gain_ = std::min(
                    kPeakMaximizerMaximumGain,
                    peak_maximizer_target_gain_ *
                        peak_maximizer_inverse_release_coefficient_);
            }
            if (peak_maximizer_target_gain_ < peak_maximizer_gain_) {
                peak_maximizer_gain_ = peak_maximizer_target_gain_;
            } else {
                peak_maximizer_gain_ = peak_maximizer_target_gain_ -
                    (peak_maximizer_target_gain_ - peak_maximizer_gain_) *
                        peak_maximizer_release_coefficient_;
            }
        } else if (peak_maximizer_disable_ramp_remaining_ > 0U) {
            peak_maximizer_gain_ += peak_maximizer_disable_gain_step_;
            // A newly arriving transient can rise above full scale while the
            // control is fading back to unity. Keep the ceiling active for
            // the remaining transition samples, then return to normal MBC
            // output behavior once the control is fully off.
            if (frame_peak > 0.0F) {
                peak_maximizer_gain_ = std::min(
                    peak_maximizer_gain_,
                    kPeakMaximizerCeiling / frame_peak);
            }
            enforce_peak_ceiling = true;
            --peak_maximizer_disable_ramp_remaining_;
            if (peak_maximizer_disable_ramp_remaining_ == 0U) {
                peak_maximizer_gain_ = 1.0F;
                peak_maximizer_envelope_ = 0.0F;
                peak_maximizer_target_gain_ = 1.0F;
                peak_maximizer_disable_gain_step_ = 0.0F;
            }
        } else {
            peak_maximizer_envelope_ = 0.0F;
            peak_maximizer_target_gain_ = 1.0F;
            peak_maximizer_gain_ = 1.0F;
        }

        for (std::uint16_t channel = 0; channel < channels_; ++channel) {
            float value = output[channel] * peak_maximizer_gain_;
            if (enforce_peak_ceiling) {
                value = std::clamp(value, -1.0F, 1.0F);
            }
            interleaved[offset + channel] = value;
        }
    }
}

void MultibandCompressor::process_bypassed(
    std::span<float> interleaved, std::uint16_t channels) noexcept {
    if (channels == channels_ && channels != 0U &&
        interleaved.size() % channels == 0U) {
        was_bypassed_ = true;
        const std::size_t frames = interleaved.size() / channels;
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            std::array<std::array<float, kMaximumChannels>, kBandCount>
                band_audio{};
            const std::size_t offset = frame * channels;
            for (std::uint16_t channel = 0U; channel < channels; ++channel) {
                const float input = std::clamp(
                    std::isfinite(interleaved[offset + channel])
                        ? interleaved[offset + channel]
                        : 0.0F,
                    -kInputLimit, kInputLimit);
                const float low_band = run_crossover_low(
                    0U, input, channel, kProgramLowMidPath);
                const float above_low = run_crossover_high(
                    0U, input, channel, kProgramLowMidPath);
                band_audio[0U][channel] = run_crossover_allpass(
                    1U, low_band, channel, kProgramLowMidPath);
                band_audio[1U][channel] = run_crossover_low(
                    1U, above_low, channel, kProgramMidHighPath);
                band_audio[2U][channel] = run_crossover_high(
                    1U, above_low, channel, kProgramMidHighPath);
            }

            advance_mix();

            if (low_band_audio_high_pass_ramp_remaining_ > 0U) {
                low_band_audio_high_pass_mix_ +=
                    low_band_audio_high_pass_mix_step_;
                --low_band_audio_high_pass_ramp_remaining_;
                if (low_band_audio_high_pass_ramp_remaining_ == 0U) {
                    low_band_audio_high_pass_mix_ =
                        low_band_audio_high_pass_target_mix_;
                    if (low_band_audio_high_pass_target_mix_ == 0.0F) {
                        low_band_audio_high_pass_state_ = {};
                    }
                }
            }
            if (low_band_audio_high_pass_mix_ > 0.0F ||
                low_band_audio_high_pass_target_mix_ > 0.0F) {
                float maximum_reduction_db = 0.0F;
                std::array<float, kBandCount> reduction_db{};
                for (std::size_t band = 0U; band < kBandCount; ++band) {
                    reduction_db[band] = compression_reduction_db(
                        band_state_[band].envelope, parameters_.bands[band]);
                    maximum_reduction_db = std::max(
                        maximum_reduction_db, reduction_db[band]);
                }
                const float linked_reduction_db = reduction_db[0U] +
                    parameters_.cross_band_link *
                        (maximum_reduction_db - reduction_db[0U]);
                const float compression = db_to_linear(-linked_reduction_db);
                for (std::uint16_t channel = 0U; channel < channels;
                     ++channel) {
                    const float band_sample =
                        band_audio[0U][channel] * compression;
                    (void)run_biquad(
                        band_sample, low_band_audio_high_pass_state_[channel],
                        low_band_audio_high_pass_coefficients_);
                }
            }
        }
    }
    if (parameters_.bypass_mode == MultibandBypassMode::Mute) {
        std::fill(interleaved.begin(), interleaved.end(), 0.0F);
    }
    peak_maximizer_envelope_ = 0.0F;
    peak_maximizer_target_gain_ = 1.0F;
    peak_maximizer_gain_ = 1.0F;
    peak_maximizer_disable_gain_step_ = 0.0F;
    peak_maximizer_disable_ramp_remaining_ = 0U;
    (void)channels;
}

void MultibandCompressor::reset() noexcept {
    crossover_state_ = {};
    low_band_audio_high_pass_state_ = {};
    low_band_audio_high_pass_mix_ = 0.0F;
    low_band_audio_high_pass_ramp_remaining_ =
        low_band_audio_high_pass_target_mix_ > 0.0F
            ? std::max<std::size_t>(
                  1U, static_cast<std::size_t>(std::lround(
                          static_cast<double>(sample_rate_) *
                          kLowBandAudioHighPassRampMs / 1000.0)))
            : 0U;
    low_band_audio_high_pass_mix_step_ =
        low_band_audio_high_pass_ramp_remaining_ > 0U
            ? low_band_audio_high_pass_target_mix_ /
                  static_cast<float>(low_band_audio_high_pass_ramp_remaining_)
            : 0.0F;
    mix_ = 1.0F;
    mix_ramp_remaining_ = mix_target_ < mix_
        ? std::max<std::size_t>(
              1U, static_cast<std::size_t>(std::lround(
                      static_cast<double>(sample_rate_) *
                      kMixRampMs / 1000.0)))
        : 0U;
    mix_step_ = mix_ramp_remaining_ > 0U
        ? (mix_target_ - mix_) / static_cast<float>(mix_ramp_remaining_)
        : 0.0F;
    band_state_ = {};
    harmonic_dc_x1_ = {};
    harmonic_dc_y1_ = {};
    harmonic_dc_initialized_ = {};
    was_bypassed_ = false;
    peak_maximizer_envelope_ = 0.0F;
    peak_maximizer_target_gain_ = 1.0F;
    peak_maximizer_gain_ = 1.0F;
    peak_maximizer_disable_gain_step_ = 0.0F;
    peak_maximizer_disable_ramp_remaining_ = 0U;
    restart_harmonic_modes_from_clean();
    for (std::size_t band = 0; band < kBandCount; ++band) {
        effective_attack_ms_[band] = parameters_.bands[band].attack_ms;
        effective_release_ms_[band] = parameters_.bands[band].release_ms;
    }
}

float MultibandCompressor::run_harmonic_mode(
    std::size_t band, std::uint16_t channel, float input,
    MultibandHarmonicMode mode) noexcept {
    if (mode == MultibandHarmonicMode::Clean) {
        return input;
    }
    const float magnitude = std::abs(input);
    const float normalized = input / (1.0F + magnitude);
    if (mode == MultibandHarmonicMode::Dist2) {
        const float shaped = normalized + 0.35F * normalized * normalized;
        if (!harmonic_dc_initialized_[band][channel]) {
            harmonic_dc_x1_[band][channel] = shaped;
            harmonic_dc_y1_[band][channel] = 0.0F;
            harmonic_dc_initialized_[band][channel] = true;
            return 0.0F;
        }
        const float output = shaped - harmonic_dc_x1_[band][channel] +
            harmonic_dc_blocker_coefficient_ *
                harmonic_dc_y1_[band][channel];
        harmonic_dc_x1_[band][channel] = shaped;
        harmonic_dc_y1_[band][channel] = output;
        return output;
    }
    // Odd-symmetric cubic saturation emphasizes odd harmonics while the
    // shared rational normalization bounds high-level inputs without a
    // separate limiter, lookahead, buffer, or oversampling delay.
    return normalized * (1.30F - 0.30F * normalized * normalized);
}

float MultibandCompressor::process_harmonic_mode(
    std::size_t band, std::uint16_t channel, float input) noexcept {
    if (harmonic_mode_ramp_remaining_[band] == 0U) {
        return run_harmonic_mode(
            band, channel, input, parameters_.bands[band].harmonic_mode);
    }
    constexpr std::array<MultibandHarmonicMode, 3U> modes{
        MultibandHarmonicMode::Clean, MultibandHarmonicMode::Dist2,
        MultibandHarmonicMode::Dist3};
    float output = 0.0F;
    for (std::size_t mode = 0U; mode < modes.size(); ++mode) {
        const float weight = harmonic_mode_mix_[band][mode];
        if (weight != 0.0F) {
            output += weight * run_harmonic_mode(
                band, channel, input, modes[mode]);
        }
    }
    return output;
}

void MultibandCompressor::advance_harmonic_mode(std::size_t band) noexcept {
    if (harmonic_mode_ramp_remaining_[band] == 0U) {
        return;
    }
    auto& mix = harmonic_mode_mix_[band];
    const auto& step = harmonic_mode_step_[band];
    for (std::size_t mode = 0U; mode < mix.size(); ++mode) {
        mix[mode] += step[mode];
    }
    --harmonic_mode_ramp_remaining_[band];
    if (harmonic_mode_ramp_remaining_[band] == 0U) {
        mix = {};
        const std::size_t target = static_cast<std::size_t>(
            parameters_.bands[band].harmonic_mode);
        mix[target] = 1.0F;
        harmonic_mode_step_[band] = {};
        if (target !=
            static_cast<std::size_t>(MultibandHarmonicMode::Dist2)) {
            harmonic_dc_initialized_[band] = {};
            harmonic_dc_x1_[band] = {};
            harmonic_dc_y1_[band] = {};
        }
    }
}

float MultibandCompressor::gain_reduction_db() const noexcept {
    float maximum_reduction_db = 0.0F;
    for (std::size_t band = 0; band < kBandCount; ++band) {
        const MultibandBandParameters& parameters = parameters_.bands[band];
        if (parameters.muted) {
            continue;
        }
        const float reduction_db = compression_reduction_db(
            band_state_[band].envelope, parameters);
        maximum_reduction_db = std::max(maximum_reduction_db, reduction_db);
    }
    return maximum_reduction_db;
}

std::array<float, 3> MultibandCompressor::gain_reduction_db_by_band() const noexcept {
    std::array<float, kBandCount> reduction_db{};
    float maximum_reduction_db = 0.0F;
    for (std::size_t band = 0U; band < kBandCount; ++band) {
        reduction_db[band] = compression_reduction_db(
            band_state_[band].envelope, parameters_.bands[band]);
        maximum_reduction_db = std::max(maximum_reduction_db, reduction_db[band]);
    }
    for (float& band_reduction_db : reduction_db) {
        band_reduction_db += parameters_.cross_band_link *
            (maximum_reduction_db - band_reduction_db);
    }
    return reduction_db;
}

void MultibandCompressor::advance_mix() noexcept {
    if (mix_ramp_remaining_ == 0U) {
        return;
    }
    mix_ += mix_step_;
    --mix_ramp_remaining_;
    if (mix_ramp_remaining_ == 0U) {
        mix_ = mix_target_;
        mix_step_ = 0.0F;
    }
}

float MultibandCompressor::bounded(float value, float fallback,
                                   float minimum, float maximum) noexcept {
    return std::isfinite(value) ? std::clamp(value, minimum, maximum) : fallback;
}

float MultibandCompressor::time_coefficient(float milliseconds,
                                            float sample_rate) noexcept {
    return std::exp(-1.0F / (milliseconds * 0.001F * sample_rate));
}

float MultibandCompressor::db_to_linear(float decibels) noexcept {
    return std::pow(10.0F, decibels / 20.0F);
}

float MultibandCompressor::compression_reduction_db(
    float detector_level,
    const MultibandBandParameters& parameters) noexcept {
    if (detector_level <= 0.0F || parameters.ratio <= 1.0F) {
        return 0.0F;
    }

    const float level_db = 20.0F * std::log10(detector_level);
    const float slope = 1.0F - 1.0F / parameters.ratio;
    float reduction_db = 0.0F;
    if (parameters.knee_db <= 0.0F) {
        if (level_db > parameters.threshold_db) {
            reduction_db = -slope * (level_db - parameters.threshold_db);
        }
    } else {
        const float lower_knee = parameters.threshold_db -
                                 0.5F * parameters.knee_db;
        const float upper_knee = parameters.threshold_db +
                                 0.5F * parameters.knee_db;
        if (level_db >= upper_knee) {
            reduction_db = -slope * (level_db - parameters.threshold_db);
        } else if (level_db > lower_knee) {
            const float knee_position = level_db - lower_knee;
            reduction_db = -slope * knee_position * knee_position /
                           (2.0F * parameters.knee_db);
        }
    }
    return -reduction_db;
}

float MultibandCompressor::run_crossover_low(
    std::size_t crossover, float input, std::uint16_t channel,
    std::size_t input_path) noexcept {
    CrossoverChannelState& state =
        crossover_state_[crossover][channel][input_path];
    float value = input;
    if (parameters_.crossover_slope ==
        MultibandCrossoverSlope::TwelveDbPerOctave) {
        const OnePoleCoefficients& coefficients =
            one_pole_low_coefficients_[crossover];
        for (std::size_t stage = 0; stage < 2U; ++stage) {
            float& memory = state.lowpass_output[stage];
            const float output = coefficients.b0 * value +
                coefficients.b1 * state.lowpass_previous_input[stage] -
                coefficients.a1 * memory;
            state.lowpass_previous_input[stage] = value;
            memory = output;
            if (!std::isfinite(memory) || std::abs(memory) < kDenormalGuard) {
                state.lowpass_previous_input[stage] = 0.0F;
                memory = 0.0F;
            }
            value = memory;
        }
        return value;
    }

    for (std::size_t stage = 0; stage < 2U; ++stage) {
        value = run_biquad(value, state.low_biquad[stage],
                           low_biquad_coefficients_[crossover][stage]);
    }
    return value;
}

float MultibandCompressor::run_crossover_high(
    std::size_t crossover, float input, std::uint16_t channel,
    std::size_t input_path) noexcept {
    CrossoverChannelState& state =
        crossover_state_[crossover][channel][input_path];
    float value = input;
    if (parameters_.crossover_slope ==
        MultibandCrossoverSlope::TwelveDbPerOctave) {
        const OnePoleCoefficients& coefficients =
            one_pole_high_coefficients_[crossover];
        for (std::size_t stage = 0; stage < 2U; ++stage) {
            const float output = coefficients.b0 * value +
                coefficients.b1 * state.highpass_previous_input[stage] -
                coefficients.a1 * state.highpass_previous_output[stage];
            state.highpass_previous_input[stage] = value;
            state.highpass_previous_output[stage] =
                std::isfinite(output) && std::abs(output) >= kDenormalGuard
                    ? output
                    : 0.0F;
            value = state.highpass_previous_output[stage];
        }
        // The two cascaded first-order branches are 180 degrees apart at the
        // crossover; invert this branch for a complementary LR2-style sum.
        return -value;
    }

    for (std::size_t stage = 0; stage < 2U; ++stage) {
        value = run_biquad(value, state.high_biquad[stage],
                           high_biquad_coefficients_[crossover][stage]);
    }
    return value;
}

float MultibandCompressor::run_crossover_allpass(
    std::size_t crossover, float input, std::uint16_t channel,
    std::size_t input_path) noexcept {
    const float low = run_crossover_low(
        crossover, input, channel, input_path);
    const float high = run_crossover_high(
        crossover, input, channel, input_path);
    return low + high;
}

float MultibandCompressor::run_biquad(
    float input, BiquadState& state,
    const BiquadCoefficients& coefficients) noexcept {
    const float output = coefficients.b0 * input + state.z1;
    state.z1 = coefficients.b1 * input - coefficients.a1 * output + state.z2;
    state.z2 = coefficients.b2 * input - coefficients.a2 * output;
    if (!std::isfinite(output) || !std::isfinite(state.z1) ||
        !std::isfinite(state.z2)) {
        state = {};
        return 0.0F;
    }
    if (std::abs(state.z1) < kDenormalGuard) state.z1 = 0.0F;
    if (std::abs(state.z2) < kDenormalGuard) state.z2 = 0.0F;
    return output;
}

float MultibandCompressor::time_coefficient_for(
    const TimeCoefficientTable& table, std::size_t band,
    float transient_strength) const noexcept {
    if (band >= kBandCount) {
        return 0.0F;
    }
    const float bounded_strength = std::clamp(
        std::isfinite(transient_strength) ? transient_strength : 0.0F,
        0.0F, 1.0F);
    const float position = bounded_strength *
                           static_cast<float>(kAutoCoefficientSegments);
    const std::size_t lower = static_cast<std::size_t>(position);
    const std::size_t upper = std::min(lower + 1U,
                                       kAutoCoefficientSegments);
    const float fraction = position - static_cast<float>(lower);
    return table[band][lower] +
           fraction * (table[band][upper] - table[band][lower]);
}

void MultibandCompressor::prepare_crossover() noexcept {
    const std::array<float, kCrossoverCount> frequencies{
        parameters_.low_mid_crossover_hz,
        parameters_.mid_high_crossover_hz,
    };
    for (std::size_t crossover = 0; crossover < kCrossoverCount; ++crossover) {
        const float cutoff = frequencies[crossover];
        const float warped_frequency = std::tan(kPi * cutoff / sample_rate_);
        const float denominator = 1.0F + warped_frequency;
        one_pole_low_coefficients_[crossover] = {
            warped_frequency / denominator,
            warped_frequency / denominator,
            (warped_frequency - 1.0F) / denominator,
        };
        one_pole_high_coefficients_[crossover] = {
            1.0F / denominator,
            -1.0F / denominator,
            (warped_frequency - 1.0F) / denominator,
        };

        const float omega = 2.0F * kPi * cutoff / sample_rate_;
        const float cosine = std::cos(omega);
        const float sine = std::sin(omega);
        constexpr float butterworth_q = 0.70710678118F;
        const float alpha = sine / (2.0F * butterworth_q);
        const float inverse_a0 = 1.0F / (1.0F + alpha);
        const float low_numerator = (1.0F - cosine) * 0.5F;
        const float high_numerator = (1.0F + cosine) * 0.5F;
        const BiquadCoefficients low{
            low_numerator * inverse_a0,
            (1.0F - cosine) * inverse_a0,
            low_numerator * inverse_a0,
            (-2.0F * cosine) * inverse_a0,
            (1.0F - alpha) * inverse_a0,
        };
        const BiquadCoefficients high{
            high_numerator * inverse_a0,
            -(1.0F + cosine) * inverse_a0,
            high_numerator * inverse_a0,
            (-2.0F * cosine) * inverse_a0,
            (1.0F - alpha) * inverse_a0,
        };
        low_biquad_coefficients_[crossover].fill(low);
        high_biquad_coefficients_[crossover].fill(high);
    }
    const float fast_ms = kAutoFastProbeMs;
    const float slow_ms = kAutoSlowProbeMs;
    const float hold_ms = kAutoHoldMs;
    auto_fast_probe_coefficient_ = time_coefficient(fast_ms, sample_rate_);
    auto_slow_probe_coefficient_ = time_coefficient(slow_ms, sample_rate_);
    auto_hold_decay_coefficient_ = time_coefficient(hold_ms, sample_rate_);
}

void MultibandCompressor::prepare_low_band_audio_high_pass() noexcept {
    const float omega = 2.0F * kPi * kLowBandAudioHighPassHz / sample_rate_;
    const float cosine = std::cos(omega);
    const float sine = std::sin(omega);
    constexpr float butterworth_q = 0.70710678118F;
    const float alpha = sine / (2.0F * butterworth_q);
    const float inverse_a0 = 1.0F / (1.0F + alpha);
    const float numerator = (1.0F + cosine) * 0.5F;
    low_band_audio_high_pass_coefficients_ = {
        numerator * inverse_a0,
        -(1.0F + cosine) * inverse_a0,
        numerator * inverse_a0,
        (-2.0F * cosine) * inverse_a0,
        (1.0F - alpha) * inverse_a0,
    };
}

void MultibandCompressor::prepare_time_coefficients() noexcept {
    for (std::size_t band = 0; band < kBandCount; ++band) {
        const MultibandBandParameters& parameters = parameters_.bands[band];
        for (std::size_t segment = 0;
             segment <= kAutoCoefficientSegments; ++segment) {
            const float strength = static_cast<float>(segment) /
                                  static_cast<float>(kAutoCoefficientSegments);
            const float scale = 1.0F -
                (1.0F - kMinimumAutoTimeScale) * strength;
            attack_coefficient_[band][segment] = time_coefficient(
                parameters.attack_ms * scale, sample_rate_);
            release_coefficient_[band][segment] = time_coefficient(
                parameters.release_ms * scale, sample_rate_);
        }
        effective_attack_ms_[band] = parameters.attack_ms;
        effective_release_ms_[band] = parameters.release_ms;
    }
}

void MultibandCompressor::prepare_band_levels() noexcept {
    for (std::size_t band = 0; band < kBandCount; ++band) {
        band_level_gain_[band] = db_to_linear(parameters_.bands[band].level_db);
    }
}

void MultibandCompressor::restart_harmonic_modes_from_clean() noexcept {
    harmonic_mode_mix_ = {};
    harmonic_mode_step_ = {};
    harmonic_mode_ramp_remaining_ = {};
    harmonic_dc_x1_ = {};
    harmonic_dc_y1_ = {};
    harmonic_dc_initialized_ = {};
    for (std::size_t band = 0U; band < kBandCount; ++band) {
        harmonic_mode_mix_[band][
            static_cast<std::size_t>(MultibandHarmonicMode::Clean)] = 1.0F;
        const std::size_t target = static_cast<std::size_t>(
            parameters_.bands[band].harmonic_mode);
        if (target ==
            static_cast<std::size_t>(MultibandHarmonicMode::Clean)) {
            continue;
        }
        const std::size_t ramp_frames = std::max<std::size_t>(
            1U, static_cast<std::size_t>(std::lround(
                    static_cast<double>(sample_rate_) *
                    kHarmonicModeRampMs / 1000.0)));
        harmonic_mode_ramp_remaining_[band] = ramp_frames;
        harmonic_mode_step_[band][
            static_cast<std::size_t>(MultibandHarmonicMode::Clean)] =
                -1.0F / static_cast<float>(ramp_frames);
        harmonic_mode_step_[band][target] =
            1.0F / static_cast<float>(ramp_frames);
    }
}

} // namespace tabletfx
