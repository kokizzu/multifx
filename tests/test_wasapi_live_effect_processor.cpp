#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/audio/wasapi_live_host_options.hpp"
#include "tabletfx/audio/tap_tempo.hpp"
#include "tabletfx/effects/multi_delay.hpp"
#include "tabletfx/effects/gate_expander.hpp"
#include "tabletfx/effects/optical_compressor.hpp"
#include "tabletfx/effects/pedal_compressor.hpp"
#include "tabletfx/effects/auto_swell.hpp"
#include "tabletfx/effects/pitch_sequence.hpp"
#include "tabletfx/effects/plex_delay.hpp"
#include "tabletfx/effects/mice_distortion.hpp"
#include "tabletfx/effects/stereo_harmonic_tremolo.hpp"
#include "tabletfx/effects/tone_master_tube_bias_tremolo.hpp"
#include "tabletfx/effects/tesselator_delay.hpp"
#include "tabletfx/effects/poly_sustain.hpp"
#include "tabletfx/effects/prime_bbd_delay.hpp"
#include "tabletfx/effects/studio_pan_delay.hpp"
#include "tabletfx/effects/peak_limiter.hpp"
#include "tabletfx/effects/xr1_wow_flutter.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <memory>
#include <new>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0U};

bool load_guitar_techs_fixture(std::vector<float>& samples,
                               bool& fixture_found);

bool expect(bool condition, const char* label) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_LIVE_HOST_TEST_FAIL %s\n", label);
        return false;
    }
    return true;
}

bool test_convolution_effect_id_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("convolution-reverb", effect) &&
                    wasapi_live_effect_id(effect) == "convolution-reverb",
                "Windows host recognizes the Convolution Reverb route")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> valid_args{
        "--effect", "convolution-reverb", "--convolution-ir",
        "testdata/convolution-ir.wav"};
    constexpr std::array<std::string_view, 2U> missing_ir_args{
        "--effect", "convolution-reverb"};
    constexpr std::array<std::string_view, 2U> wrong_effect_args{
        "--convolution-ir", "testdata/ir.wav"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(valid_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::convolution_reverb &&
                    options.convolution_ir_path ==
                        "testdata/convolution-ir.wav",
                "Convolution Reverb requires and retains its IR path option")) {
        return false;
    }
    return expect(!parse_wasapi_live_host_options(missing_ir_args, options, error) &&
                      !parse_wasapi_live_host_options(wrong_effect_args, options, error),
                  "reject missing or mismatched Convolution Reverb IR options");
}

bool test_convolution_reverb_live_wasapi_route() {
    using tabletfx::ConvolutionReverb;
    using tabletfx::ConvolutionReverbParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    WasapiLiveEffectProcessor missing_ir(
        WasapiLiveEffectId::convolution_reverb);
    if (!expect(!missing_ir.configure_runtime(runtime),
                "WASAPI Convolution Reverb requires a prepared IR")) {
        return false;
    }
    WasapiLiveEffectProcessor other_effect(WasapiLiveEffectId::plate_reverb);
    if (!expect(!other_effect.configure_convolution_reverb_ir(
                    std::vector<float>{1.0F}, 1U, 48000U),
                "reject Convolution IR configuration for another effect")) {
        return false;
    }
    constexpr std::size_t kMaximumLiveIrFrames =
        WasapiLiveEffectProcessor::kMaximumConvolutionIrDurationSeconds *
        WasapiLiveEffectProcessor::kMaximumConvolutionSampleRateHz;
    WasapiLiveEffectProcessor too_long_ir(
        WasapiLiveEffectId::convolution_reverb);
    if (!expect(!too_long_ir.configure_convolution_reverb_ir(
                    std::vector<float>(kMaximumLiveIrFrames + 1U, 0.0F),
                    1U, 48000U),
                "reject Windows IRs longer than two seconds")) {
        return false;
    }
    WasapiLiveEffectProcessor high_rate(
        WasapiLiveEffectId::convolution_reverb);
    if (!expect(high_rate.configure_convolution_reverb_ir(
                    std::vector<float>{1.0F}, 1U, 48000U) &&
                    !high_rate.configure_runtime(
                        WasapiRuntimeInfo{96000U, 128U, 2U, 2U}),
                "reject live convolution above the measured 48 kHz route")) {
        return false;
    }

    std::vector<float> ir(2U * kMaximumLiveIrFrames, 0.0F);
    ir[0] = 0.75F;
    ir[1] = 0.75F;
    for (std::size_t frame = 1U; frame < kMaximumLiveIrFrames; ++frame) {
        const float tap = 0.001F * std::sin(
            0.017F * static_cast<float>(frame));
        ir[frame * 2U] = tap;
        ir[frame * 2U + 1U] = 0.9F * tap;
    }
    ConvolutionReverbParameters parameters;
    parameters.mix = 1.0F;
    parameters.tails = true;
    WasapiLiveEffectProcessor processor(
        WasapiLiveEffectId::convolution_reverb);
    if (!expect(processor.supported(),
                "Convolution Reverb is a supported WASAPI selection")) {
        return false;
    }
    if (!expect(processor.configure_convolution_reverb_ir(
                    std::move(ir), 2U, 48000U, parameters),
                "accept the maximum Windows-supported WAV/AIFF IR shape")) {
        return false;
    }
    if (!expect(processor.configure_runtime(runtime),
                "prepare convolution partitions before WASAPI starts processing")) {
        return false;
    }
    const std::size_t effect_memory_bytes =
        processor.convolution_reverb_memory_bytes();
    std::printf("WASAPI_LIVE_CONVOLUTION_PREPARED frames=%zu effect_bytes=%zu\n",
                processor.convolution_reverb_impulse_frames(),
                effect_memory_bytes);
    if (!expect(processor.convolution_reverb_impulse_frames() ==
                    kMaximumLiveIrFrames &&
                    effect_memory_bytes >= 2U * 1024U * 1024U &&
                    effect_memory_bytes < 4U * 1024U * 1024U,
                "prepared Windows-capped stereo IR stays within the expected memory envelope")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input[0] = 0.05F;
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, 128U);
    if (!expect(std::abs(output[0] - 0.0375F) < 1.0e-5F &&
                    !processor.callback_failed(),
                "WASAPI convolution preserves the direct 0-frame onset")) {
        return false;
    }

    std::vector<float> guitar_samples;
    bool guitar_fixture_found = false;
    if (!load_guitar_techs_fixture(guitar_samples, guitar_fixture_found)) {
        return expect(false, "decode the local prerecorded Guitar-TECHS DI fixture");
    }
    double guitar_difference_energy = 0.0;
    if (guitar_fixture_found) {
        WasapiLiveEffectProcessor dry_processor;
        if (!dry_processor.configure_runtime(runtime)) {
            return expect(false, "prepare dry WASAPI comparison route");
        }
        std::array<float, 256U> dry_output{};
        const std::size_t frames = guitar_samples.size() / 2U;
        for (std::size_t offset = 0U; offset < frames; offset += 128U) {
            const auto* guitar_block = guitar_samples.data() + offset * 2U;
            WasapiLiveEffectProcessor::process_callback(
                &processor, guitar_block, 2U, output.data(), 2U, 128U);
            WasapiLiveEffectProcessor::process_callback(
                &dry_processor, guitar_block, 2U, dry_output.data(), 2U,
                128U);
            for (std::size_t sample = 0U; sample < output.size(); ++sample) {
                const double difference =
                    static_cast<double>(output[sample]) - dry_output[sample];
                guitar_difference_energy += difference * difference;
            }
        }
        const double guitar_difference_rms = std::sqrt(
            guitar_difference_energy /
            static_cast<double>(guitar_samples.size()));
        std::printf(
            "WASAPI_LIVE_CONVOLUTION_GUITAR_FIXTURE frames=%zu "
            "difference_rms=%.8f memory_bytes=%zu\n",
            frames, guitar_difference_rms,
            processor.convolution_reverb_memory_bytes());
        if (!expect(guitar_difference_rms > 1.0e-5 &&
                        !processor.callback_failed() &&
                        !dry_processor.callback_failed(),
                    "live WASAPI convolution changes the prerecorded guitar DI")) {
            return false;
        }
    }

    input.fill(0.0F);
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        const float value = static_cast<float>(
            0.01 * std::sin(6.28318530717958647692 *
                            static_cast<double>(frame) / 128.0));
        input[frame * 2U] = value;
        input[frame * 2U + 1U] = value;
    }
    constexpr std::size_t kWarmupCallbacks = 3000U;
    constexpr std::size_t kMeasuredCallbacks = 20000U;
    std::vector<double> callback_us(kMeasuredCallbacks);
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
    }
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    const double deadline_us = 1000000.0 * runtime.max_block_frames /
                               runtime.sample_rate_hz;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        const auto elapsed = std::chrono::steady_clock::now() - start;
        callback_us[callback] =
            std::chrono::duration<double, std::micro>(elapsed).count();
        deadline_misses += callback_us[callback] > deadline_us ? 1U : 0U;
    }
    const auto allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_us.begin(), callback_us.end());
    const auto percentile = [&](const std::size_t numerator,
                                const std::size_t denominator) {
        const std::size_t index = (callback_us.size() * numerator +
                                   denominator - 1U) / denominator - 1U;
        return callback_us[index];
    };
    std::printf(
        "WASAPI_LIVE_CONVOLUTION_BENCH frames=%u sample_rate=%u "
        "ir_frames=%zu deadline_us=%.3f processor_bytes=%zu "
        "effect_bytes=%zu p50_p95_p99_p999_max_pct=%.4f/%.4f/%.4f/%.4f/%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        runtime.max_block_frames, runtime.sample_rate_hz,
        processor.convolution_reverb_impulse_frames(), deadline_us,
        sizeof(processor), processor.convolution_reverb_memory_bytes(),
        100.0 * percentile(50U, 100U) / deadline_us,
        100.0 * percentile(95U, 100U) / deadline_us,
        100.0 * percentile(99U, 100U) / deadline_us,
        100.0 * percentile(999U, 1000U) / deadline_us,
        100.0 * percentile(100U, 100U) / deadline_us, deadline_misses,
        kMeasuredCallbacks, allocations_after - allocations_before);
    return expect(deadline_misses == 0U &&
                      allocations_before == allocations_after &&
                      !processor.callback_failed(),
                  "maximum-Windows-supported-length WASAPI Convolution Reverb meets this run's callback deadline without allocation");
}

std::uint16_t read_le16(const unsigned char* bytes) noexcept {
    return static_cast<std::uint16_t>(bytes[0]) |
           static_cast<std::uint16_t>(bytes[1] << 8U);
}

std::uint32_t read_le32(const unsigned char* bytes) noexcept {
    return static_cast<std::uint32_t>(bytes[0]) |
           (static_cast<std::uint32_t>(bytes[1]) << 8U) |
           (static_cast<std::uint32_t>(bytes[2]) << 16U) |
           (static_cast<std::uint32_t>(bytes[3]) << 24U);
}

bool load_guitar_techs_fixture(std::vector<float>& samples,
                               bool& fixture_found) {
    fixture_found = false;
#ifdef TABLETFX_SOURCE_DIR
    const auto path = std::filesystem::path(TABLETFX_SOURCE_DIR) /
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav";
#else
    return true;
#endif
    std::ifstream stream(path, std::ios::binary);
    if (!stream) return true;
    fixture_found = true;

    std::array<unsigned char, 12U> riff_header{};
    if (!stream.read(reinterpret_cast<char*>(riff_header.data()),
                     static_cast<std::streamsize>(riff_header.size())) ||
        std::string_view(reinterpret_cast<const char*>(riff_header.data()), 4U) !=
            "RIFF" ||
        std::string_view(reinterpret_cast<const char*>(riff_header.data() + 8U),
                         4U) != "WAVE") {
        return false;
    }

    bool have_format = false;
    std::uint16_t format = 0U;
    std::uint16_t channels = 0U;
    std::uint16_t bits_per_sample = 0U;
    std::uint32_t sample_rate = 0U;
    while (stream) {
        std::array<unsigned char, 8U> chunk_header{};
        if (!stream.read(reinterpret_cast<char*>(chunk_header.data()),
                         static_cast<std::streamsize>(chunk_header.size()))) {
            break;
        }
        const std::uint32_t chunk_size = read_le32(chunk_header.data() + 4U);
        const std::string_view chunk_id(
            reinterpret_cast<const char*>(chunk_header.data()), 4U);
        if (chunk_id == "fmt ") {
            std::array<unsigned char, 16U> format_chunk{};
            if (chunk_size < format_chunk.size() ||
                !stream.read(reinterpret_cast<char*>(format_chunk.data()),
                             static_cast<std::streamsize>(format_chunk.size()))) {
                return false;
            }
            format = read_le16(format_chunk.data());
            channels = read_le16(format_chunk.data() + 2U);
            sample_rate = read_le32(format_chunk.data() + 4U);
            bits_per_sample = read_le16(format_chunk.data() + 14U);
            have_format = true;
            const std::uint32_t remaining = chunk_size -
                static_cast<std::uint32_t>(format_chunk.size()) +
                (chunk_size & 1U);
            stream.seekg(static_cast<std::streamoff>(remaining),
                         std::ios::cur);
        } else if (chunk_id == "data") {
            if (!have_format || format != 1U || channels != 2U ||
                sample_rate != 48000U || bits_per_sample != 24U) {
                return false;
            }
            constexpr std::size_t kFrameLimit = 48000U;
            constexpr std::size_t kBytesPerFrame = 6U;
            const std::size_t frames = std::min<std::size_t>(
                kFrameLimit, chunk_size / kBytesPerFrame);
            if (frames == 0U) return false;
            std::vector<unsigned char> pcm(frames * kBytesPerFrame);
            if (!stream.read(reinterpret_cast<char*>(pcm.data()),
                             static_cast<std::streamsize>(pcm.size()))) {
                return false;
            }
            samples.resize(frames * channels);
            for (std::size_t sample = 0U; sample < samples.size(); ++sample) {
                const std::size_t offset = sample * 3U;
                std::int32_t value = static_cast<std::int32_t>(pcm[offset]) |
                    (static_cast<std::int32_t>(pcm[offset + 1U]) << 8U) |
                    (static_cast<std::int32_t>(pcm[offset + 2U]) << 16U);
                if ((value & 0x800000) != 0) value -= 0x1000000;
                samples[sample] = static_cast<float>(value) / 8388608.0F;
            }
            return true;
        } else {
            const std::uint32_t padded_size = chunk_size + (chunk_size & 1U);
            stream.seekg(static_cast<std::streamoff>(padded_size),
                         std::ios::cur);
        }
    }
    return false;
}

bool test_live_host_option_parser() {
    using tabletfx::GuitarGraphicEQBandwidthMode;
    using tabletfx::GuitarGraphicEQLayout;
    using tabletfx::GuitarGraphicEQOuterBandMode;
    using tabletfx::XR1GlobalEQAssign;
    using tabletfx::XR1GlobalEQType;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::effects::DrumMachineFillSelect;
    using tabletfx::effects::DrumMachineNextPatternMode;

    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(options.output_eq.bypass &&
                    options.lfo1_rate_hz == 0.8F &&
                    options.block_mix_percent == 100U &&
                    !options.mono_guitar_synth.arpeggiator_enabled &&
                    options.greer_lightspeed.drive == 0.25F &&
                    options.greer_lightspeed.freq == 0.5F &&
                    options.greer_lightspeed.loudness_db == 0.0F &&
                    options.adaptive_noise_reducer.line_frequency ==
                        tabletfx::ACLineFrequency::Hz50 &&
                    options.adaptive_noise_reducer.strength_percent == 75.0F &&
                    options.adaptive_noise_reducer.learn_below_dbfs == -36.0F &&
                    options.adaptive_noise_reducer.quiet_hold_ms == 250.0F &&
                    options.fractal_chromatic_pitch.low_cut_hz == 0.0F &&
                    options.fractal_chromatic_pitch.high_cut_hz == 0.0F &&
                    options.fractal_chromatic_pitch.input_gain_db == 0.0F &&
                    options.fractal_chromatic_pitch.block_level_db == 0.0F &&
                    !options.fractal_chromatic_pitch.global_mix_enabled &&
                    options.fractal_chromatic_pitch
                            .global_mix_offset_percentage_points == 0.0F &&
                    !options.fractal_chromatic_pitch.kill_dry &&
                    !options.fractal_chromatic_pitch.formant_correction_enabled &&
                    options.fractal_chromatic_pitch.formant_shift_semitones == 0.0F &&
                    options.plate_reverb.low_tone_db == 0.0F &&
                    options.plate_reverb.high_tone_db == 0.0F &&
                    options.plate_reverb.low_damp_db == 0.0F &&
                    options.room_reverb.diffuse_percent == 68.0F &&
                    options.hall_reverb.diffuse_percent == 72.0F &&
                    options.chorus.phase_reverse ==
                        tabletfx::ChorusPhaseReverse::None &&
                    !options.chorus.lfo1_sync &&
                    options.chorus.lfo_phase_degrees == 180.0F &&
                    options.four_band_resonator.output_level_db == 0.0F &&
                    options.four_band_resonator.balance_percent == 0.0F &&
                    options.four_band_resonator.bypass_mode ==
                        tabletfx::FourBandResonatorBypassMode::Thru &&
                    options.four_band_resonator_enabled &&
                    !options.four_band_resonator.global_mix_enabled &&
                    options.four_band_resonator
                            .global_mix_offset_percentage_points == 0.0F &&
                    options.multi_delay.low_cut_slope_db_per_octave == 6U &&
                    options.multi_delay.high_cut_slope_db_per_octave == 6U &&
                    !options.plex_delay.delay_lfo_enabled &&
                    options.plex_delay.delay_lfo_rate_hz == 0.5F &&
                    options.plex_delay.delay_lfo_depth_ms == 0.0F &&
                    !options.plex_delay.delay_lfo_tempo_sync &&
                    options.plex_delay.delay_lfo_division ==
                        tabletfx::DelayDivision::quarter &&
                    options.plex_delay.bypass_mode ==
                        tabletfx::PlexDelayBypassMode::mute_fx_in &&
                    !options.manual_thru_zero_flanger.tempo_sync &&
                    !options.manual_thru_zero_flanger.lfo1_sync &&
                    options.manual_thru_zero_flanger.tempo_bpm == 120.0F &&
                    options.manual_thru_zero_flanger.tap_division ==
                        tabletfx::DelayDivision::quarter &&
                    options.prime_drum_machine.accent_select ==
                        tabletfx::effects::DrumMachineAccent::crash &&
                    options.prime_drum_machine.accent_one_shot &&
                    !options.prime_drum_machine.accent_quantize &&
                    options.prime_drum_machine.accent_volume == 1.0F &&
                    options.prime_drum_machine.next_pattern_mode ==
                        DrumMachineNextPatternMode::bridge &&
                    std::all_of(
                        options.five_band_parametric_eq.bands.begin(),
                        options.five_band_parametric_eq.bands.end(),
                        [](const auto& band) { return band.enabled; }),
                "Windows output EQ starts bypassed and Five-band EQ starts enabled")) return false;

    constexpr std::array<std::string_view, 4U> block_mix_midpoint_args{
        "--effect", "clean-boost", "--block-mix-percent", "50"};
    constexpr std::array<std::string_view, 4U> block_mix_minimum_args{
        "--effect", "clean-boost", "--block-mix-percent", "0"};
    constexpr std::array<std::string_view, 4U> block_mix_maximum_args{
        "--effect", "clean-boost", "--block-mix-percent", "100"};
    constexpr std::array<std::string_view, 4U> block_mix_invalid_args{
        "--effect", "clean-boost", "--block-mix-percent", "101"};
    if (!expect(parse_wasapi_live_host_options(
                    block_mix_midpoint_args, options, error) &&
                    options.block_mix_percent == 50U &&
                    parse_wasapi_live_host_options(
                        block_mix_minimum_args, options, error) &&
                    options.block_mix_percent == 0U &&
                    parse_wasapi_live_host_options(
                        block_mix_maximum_args, options, error) &&
                    options.block_mix_percent == 100U &&
                    !parse_wasapi_live_host_options(
                        block_mix_invalid_args, options, error),
                "parse Windows per-block Mix from 0 through 100%")) return false;

    constexpr std::array<std::string_view, 6U> lfo1_flanger_args{
        "--effect", "manual-thru-zero-flanger",
        "--lfo1-rate-hz", "1.25",
        "--manual-thru-zero-flanger-lfo1-sync", "on"};
    constexpr std::array<std::string_view, 4U> lfo1_chorus_args{
        "--effect", "chorus", "--chorus-lfo1-sync", "on"};
    constexpr std::array<std::string_view, 4U> lfo1_invalid_rate_args{
        "--effect", "chorus", "--lfo1-rate-hz", "8.01"};
    constexpr std::array<std::string_view, 4U> lfo1_wrong_effect_args{
        "--effect", "peak-limiter", "--lfo1-rate-hz", "1"};
    constexpr std::array<std::string_view, 4U> lfo1_bad_flanger_switch_args{
        "--effect", "manual-thru-zero-flanger",
        "--manual-thru-zero-flanger-lfo1-sync", "yes"};
    if (!expect(parse_wasapi_live_host_options(
                    lfo1_flanger_args, options, error) &&
                    options.lfo1_rate_hz == 1.25F &&
                    options.manual_thru_zero_flanger.lfo1_sync &&
                    parse_wasapi_live_host_options(
                        lfo1_chorus_args, options, error) &&
                    options.chorus.lfo1_sync &&
                    !parse_wasapi_live_host_options(
                        lfo1_invalid_rate_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        lfo1_wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        lfo1_bad_flanger_switch_args, options, error),
                "parse shared Windows LFO1 rate and per-effect routing")) return false;

    constexpr std::array<std::string_view, 4U> plex_bypass_thru_args{
        "--effect", "plex-delay", "--plex-delay-bypass-mode", "thru"};
    constexpr std::array<std::string_view, 4U> plex_bypass_mute_fx_in_args{
        "--effect", "plex-delay", "--plex-delay-bypass-mode", "mute-fx-in"};
    constexpr std::array<std::string_view, 4U> plex_bypass_invalid_args{
        "--effect", "plex-delay", "--plex-delay-bypass-mode", "mute"};
    constexpr std::array<std::string_view, 4U> plex_bypass_wrong_effect_args{
        "--effect", "peak-limiter", "--plex-delay-bypass-mode", "thru"};
    if (!expect(parse_wasapi_live_host_options(
                    plex_bypass_thru_args, options, error) &&
                    options.plex_delay.bypass_mode ==
                        tabletfx::PlexDelayBypassMode::thru &&
                    parse_wasapi_live_host_options(
                        plex_bypass_mute_fx_in_args, options, error) &&
                    options.plex_delay.bypass_mode ==
                        tabletfx::PlexDelayBypassMode::mute_fx_in &&
                    !parse_wasapi_live_host_options(
                        plex_bypass_invalid_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        plex_bypass_wrong_effect_args, options, error),
                "parse project Plex Delay bypass choices and reject invalid use")) return false;

    constexpr std::array<std::string_view, 12U> plex_delay_lfo_args{
        "--effect", "plex-delay",
        "--plex-delay-lfo-enabled", "on",
        "--plex-delay-lfo-rate-hz", "3.5",
        "--plex-delay-lfo-depth-ms", "4",
        "--plex-delay-lfo-tempo-sync", "on",
        "--plex-delay-lfo-division", "dotted-eighth"};
    if (!expect(parse_wasapi_live_host_options(
                    plex_delay_lfo_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::plex_delay &&
                    options.plex_delay.delay_lfo_enabled &&
                    options.plex_delay.delay_lfo_rate_hz == 3.5F &&
                    options.plex_delay.delay_lfo_depth_ms == 4.0F &&
                    options.plex_delay.delay_lfo_tempo_sync &&
                    options.plex_delay.delay_lfo_division ==
                        tabletfx::DelayDivision::dotted_eighth,
                "parse Plex Delay LFO controls and exact effect selection")) return false;

    constexpr std::array<std::string_view, 4U> plex_delay_tempo_args{
        "--effect", "plex-delay", "--plex-delay-tempo-bpm", "90"};
    if (!expect(parse_wasapi_live_host_options(
                    plex_delay_tempo_args, options, error) &&
                    options.plex_delay.tempo_bpm == 90.0F,
                "parse Plex Delay tempo used by synchronized LFO")) return false;

    constexpr std::array<std::string_view, 4U> plex_delay_wrong_effect_args{
        "--effect", "peak-limiter", "--plex-delay-lfo-enabled", "on"};
    constexpr std::array<std::string_view, 4U> plex_delay_bad_depth_args{
        "--effect", "plex-delay", "--plex-delay-lfo-depth-ms", "8.1"};
    constexpr std::array<std::string_view, 4U> plex_delay_bad_division_args{
        "--effect", "plex-delay", "--plex-delay-lfo-division", "quarterish"};
    if (!expect(!parse_wasapi_live_host_options(
                    plex_delay_wrong_effect_args, options, error) &&
                    error.find("require --effect plex-delay") !=
                        std::string::npos &&
                    !parse_wasapi_live_host_options(
                        plex_delay_bad_depth_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        plex_delay_bad_division_args, options, error),
                "reject Plex Delay LFO options on other effects and invalid bounds")) return false;

    constexpr std::array<std::string_view, 28U> rhythm_tap_args{
        "--effect", "rhythm-tap-delay",
        "--rhythm-tap-repeat-count", "2",
        "--rhythm-tap-time", "1", "1",
        "--rhythm-tap-time", "2", "1",
        "--rhythm-tap-quantize", "free",
        "--rhythm-tap-tempo-bpm", "90",
        "--rhythm-tap-feedback-percent", "0",
        "--rhythm-tap-input-gain-db", "6.0206",
        "--rhythm-tap-mix", "50",
        "--rhythm-tap-global-mix", "on",
        "--rhythm-tap-global-mix-offset-pp", "25",
        "--rhythm-tap-balance-percent", "35",
        "--rhythm-tap-mono", "on"};
    if (!expect(parse_wasapi_live_host_options(
                    rhythm_tap_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::rhythm_tap_delay &&
                    options.rhythm_tap_delay.common.tap_count == 2U &&
                    options.rhythm_tap_delay.tap_time_values[0] == 1.0F &&
                    options.rhythm_tap_delay.tap_time_values[1] == 1.0F &&
                    options.rhythm_tap_delay.quantize ==
                        tabletfx::TenTapDivision::free &&
                    options.rhythm_tap_delay.common.tempo_bpm == 90.0F &&
                    options.rhythm_tap_delay.feedback_percent == 0.0F &&
                    std::abs(options.rhythm_tap_delay.input_gain_db - 6.0206F) <
                        1.0e-4F &&
                    options.rhythm_tap_delay.common.mix == 0.5F &&
                    options.rhythm_tap_delay.common.global_mix_enabled &&
                    options.rhythm_tap_delay.common.global_mix_offset == 25.0F &&
                    options.rhythm_tap_delay.balance_percent == 35.0F &&
                    options.rhythm_tap_delay.common.mono,
                "parse Windows Rhythm Tap custom pattern and mix controls")) return false;
    constexpr std::array<std::string_view, 4U> rhythm_tap_bad_count_args{
        "--effect", "rhythm-tap-delay", "--rhythm-tap-repeat-count", "11"};
    constexpr std::array<std::string_view, 4U> rhythm_tap_wrong_effect_args{
        "--effect", "peak-limiter", "--rhythm-tap-mix", "50"};
    constexpr std::array<std::string_view, 4U> rhythm_tap_bad_input_gain_args{
        "--effect", "rhythm-tap-delay", "--rhythm-tap-input-gain-db", "13"};
    constexpr std::array<std::string_view, 4U> rhythm_tap_bad_balance_args{
        "--effect", "rhythm-tap-delay", "--rhythm-tap-balance-percent", "101"};
    constexpr std::array<std::string_view, 4U> rhythm_tap_bad_global_offset_args{
        "--effect", "rhythm-tap-delay",
        "--rhythm-tap-global-mix-offset-pp", "51"};
    constexpr std::array<std::string_view, 4U> rhythm_tap_bad_global_switch_args{
        "--effect", "rhythm-tap-delay",
        "--rhythm-tap-global-mix", "sometimes"};
    constexpr std::array<std::string_view, 4U> rhythm_tap_wrong_global_effect_args{
        "--effect", "peak-limiter",
        "--rhythm-tap-global-mix-offset-pp", "10"};
    if (!expect(!parse_wasapi_live_host_options(
                    rhythm_tap_bad_count_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        rhythm_tap_wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        rhythm_tap_bad_input_gain_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        rhythm_tap_bad_balance_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        rhythm_tap_bad_global_offset_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        rhythm_tap_bad_global_switch_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        rhythm_tap_wrong_global_effect_args, options, error),
                "reject invalid Rhythm Tap counts, Balance, Global Mix, and mismatched effect controls")) return false;

    constexpr std::array<std::string_view, 12U> multi_delay_diffusor_args{
        "--effect", "multi-delay",
        "--multi-delay-topology", "diffusor",
        "--multi-delay-time-1-ms", "2000",
        "--multi-delay-time-2-ms", "2000",
        "--multi-delay-time-3-ms", "2000",
        "--multi-delay-time-4-ms", "2000"};
    if (!expect(parse_wasapi_live_host_options(
                    multi_delay_diffusor_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::multi_delay &&
                    options.multi_delay.topology ==
                        tabletfx::MultiDelayTopology::quad_diffusor &&
                    options.multi_delay.time_ms ==
                        std::array<float, 4U>{2000.0F, 2000.0F, 2000.0F, 2000.0F},
                "parse Windows Multi-Delay Diffusor and four 2,000 ms stages")) return false;

    constexpr std::array<std::string_view, 4U> multi_delay_bad_time_args{
        "--effect", "multi-delay", "--multi-delay-time-2-ms", "2000.1"};
    constexpr std::array<std::string_view, 4U> multi_delay_wrong_effect_time_args{
        "--effect", "peak-limiter", "--multi-delay-time-2-ms", "2000"};
    if (!expect(!parse_wasapi_live_host_options(
                    multi_delay_bad_time_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        multi_delay_wrong_effect_time_args, options, error) &&
                    error.find("require --effect multi-delay") !=
                        std::string::npos,
                "reject out-of-range Windows Multi-Delay times and mismatched effect controls")) return false;

    constexpr std::array<std::string_view, 6U> multi_delay_slope_args{
        "--effect", "multi-delay",
        "--multi-delay-low-cut-slope-db-oct", "36",
        "--multi-delay-high-cut-slope-db-oct", "24"};
    if (!expect(parse_wasapi_live_host_options(
                    multi_delay_slope_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::multi_delay &&
                    options.multi_delay.low_cut_slope_db_per_octave == 36U &&
                    options.multi_delay.high_cut_slope_db_per_octave == 24U,
                "parse Windows Multi-Delay cut slopes at their bounds")) return false;

    constexpr std::array<std::string_view, 4U> multi_delay_bad_slope{
        "--effect", "multi-delay",
        "--multi-delay-low-cut-slope-db-oct", "35"};
    if (!expect(!parse_wasapi_live_host_options(
                    multi_delay_bad_slope, options, error),
                "reject a Windows Multi-Delay slope outside 6 dB steps")) return false;

    constexpr std::array<std::string_view, 2U> multi_delay_slope_without_effect{
        "--multi-delay-high-cut-slope-db-oct", "12"};
    if (!expect(!parse_wasapi_live_host_options(
                    multi_delay_slope_without_effect, options, error) &&
                    error.find("require --effect multi-delay") !=
                        std::string::npos,
                "require Multi-Delay selection for Windows slope controls")) return false;

    constexpr std::array<std::string_view, 6U> multi_delay_echo_drive_args{
        "--effect", "multi-delay",
        "--multi-delay-echo-drive", "on",
        "--multi-delay-echo-drive-db", "18"};
    constexpr std::array<std::string_view, 4U> multi_delay_echo_drive_bad_range{
        "--effect", "multi-delay",
        "--multi-delay-echo-drive-db", "24.1"};
    constexpr std::array<std::string_view, 2U> multi_delay_echo_drive_no_effect{
        "--multi-delay-echo-drive", "on"};
    constexpr std::array<std::string_view, 4U> multi_delay_kill_dry_args{
        "--effect", "multi-delay", "--multi-delay-kill-dry", "on"};
    constexpr std::array<std::string_view, 4U> multi_delay_kill_dry_off_args{
        "--effect", "multi-delay", "--multi-delay-kill-dry", "off"};
    constexpr std::array<std::string_view, 4U> multi_delay_kill_dry_bad_args{
        "--effect", "multi-delay", "--multi-delay-kill-dry", "maybe"};
    constexpr std::array<std::string_view, 2U> multi_delay_kill_dry_no_effect{
        "--multi-delay-kill-dry", "on"};
    if (!expect(parse_wasapi_live_host_options(
                    multi_delay_echo_drive_args, options, error) &&
                    options.multi_delay.echo_drive_enabled &&
                    options.multi_delay.echo_drive_db == 18.0F &&
                    !parse_wasapi_live_host_options(
                        multi_delay_echo_drive_bad_range, options, error) &&
                    !parse_wasapi_live_host_options(
                        multi_delay_echo_drive_no_effect, options, error) &&
                    error.find("require --effect multi-delay") !=
                        std::string::npos,
                "parse bounded Windows Multi-Delay Echo Drive controls")) return false;
    if (!expect(parse_wasapi_live_host_options(
                    multi_delay_kill_dry_args, options, error) &&
                    options.multi_delay.kill_dry &&
                    parse_wasapi_live_host_options(
                        multi_delay_kill_dry_off_args, options, error) &&
                    !options.multi_delay.kill_dry &&
                    !parse_wasapi_live_host_options(
                        multi_delay_kill_dry_bad_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        multi_delay_kill_dry_no_effect, options, error) &&
                    error.find("require --effect multi-delay") !=
                        std::string::npos,
                "parse Windows Multi-Delay Kill Dry on/off and reject invalid scope")) return false;

    constexpr std::array<std::string_view, 10U> prime_accent_args{
        "--effect", "prime-drum-machine",
        "--prime-drum-accent-select", "hi-hat",
        "--prime-drum-one-shot", "off",
        "--prime-drum-quantize", "on",
        "--prime-drum-accent-volume", "0.4"};
    if (!expect(parse_wasapi_live_host_options(prime_accent_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::prime_drum_machine &&
                    options.prime_drum_machine.accent_select ==
                        tabletfx::effects::DrumMachineAccent::hi_hat &&
                    !options.prime_drum_machine.accent_one_shot &&
                    options.prime_drum_machine.accent_quantize &&
                    options.prime_drum_machine.accent_volume == 0.4F,
                "parse Prime project-accent controls from Windows CLI")) return false;

    constexpr std::array<std::string_view, 10U> prime_fill_select_args{
        "--effect", "prime-drum-machine",
        "--prime-drum-fill-mode", "random",
        "--prime-drum-fill-mask", "5",
        "--prime-drum-fixed-fill", "3",
        "--prime-drum-accent-volume", "0.7"};
    if (!expect(parse_wasapi_live_host_options(
                    prime_fill_select_args, options, error) &&
                    options.prime_drum_machine.fill_select ==
                        DrumMachineFillSelect::random &&
                    options.prime_drum_machine.fill_enabled_mask == 0x05U &&
                    options.prime_drum_machine.fixed_fill_index == 2U &&
                    options.prime_drum_machine.accent_volume == 0.7F,
                "parse Prime project Fill Select controls from Windows CLI")) return false;

    constexpr std::array<std::string_view, 4U> prime_next_pattern_args{
        "--effect", "prime-drum-machine",
        "--prime-drum-next-pattern-mode", "fill-hold"};
    constexpr std::array<std::string_view, 4U> prime_next_pattern_invalid_args{
        "--effect", "prime-drum-machine",
        "--prime-drum-next-pattern-mode", "variation"};
    if (!expect(parse_wasapi_live_host_options(
                    prime_next_pattern_args, options, error) &&
                    options.prime_drum_machine.next_pattern_mode ==
                        DrumMachineNextPatternMode::fill_hold &&
                    !parse_wasapi_live_host_options(
                        prime_next_pattern_invalid_args, options, error),
                "parse and bound project Next Pattern modes from Windows CLI")) return false;

    constexpr std::array<std::string_view, 10U> prime_round_robin_args{
        "--effect", "prime-drum-machine-count-in",
        "--prime-drum-fill-mode", "round-robin",
        "--prime-drum-fill-mask", "10",
        "--prime-drum-fixed-fill", "4",
        "--prime-drum-one-shot", "on"};
    if (!expect(parse_wasapi_live_host_options(
                    prime_round_robin_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::prime_drum_machine_count_in &&
                    options.prime_drum_machine.fill_select ==
                        DrumMachineFillSelect::round_robin &&
                    options.prime_drum_machine.fill_enabled_mask == 0x0aU &&
                    options.prime_drum_machine.fixed_fill_index == 3U,
                "parse Prime round-robin Fill Select for the Count-In host")) return false;

    constexpr std::array<std::string_view, 4U> prime_fill_wrong_effect_args{
        "--effect", "peak-limiter", "--prime-drum-fill-mode", "random"};
    if (!expect(!parse_wasapi_live_host_options(
                    prime_fill_wrong_effect_args, options, error) &&
                    error.find("require --effect prime-drum-machine") !=
                        std::string::npos,
                "reject Prime Fill Select controls for other Windows effects")) return false;

    constexpr std::array<std::string_view, 4U> prime_fill_invalid_mode_args{
        "--effect", "prime-drum-machine", "--prime-drum-fill-mode", "shuffle"};
    constexpr std::array<std::string_view, 4U> prime_fill_invalid_mask_args{
        "--effect", "prime-drum-machine", "--prime-drum-fill-mask", "16"};
    constexpr std::array<std::string_view, 4U> prime_fill_invalid_index_args{
        "--effect", "prime-drum-machine", "--prime-drum-fixed-fill", "5"};
    if (!expect(!parse_wasapi_live_host_options(
                    prime_fill_invalid_mode_args, options, error) &&
                    !parse_wasapi_live_host_options(
                    prime_fill_invalid_mask_args, options, error) &&
                    !parse_wasapi_live_host_options(
                    prime_fill_invalid_index_args, options, error),
                "reject unsupported Prime Fill Select mode, mask, or fixed fill")) return false;

    constexpr std::array<std::string_view, 4U> prime_accent_wrong_effect_args{
        "--effect", "peak-limiter", "--prime-drum-one-shot", "off"};
    if (!expect(!parse_wasapi_live_host_options(
                    prime_accent_wrong_effect_args, options, error) &&
                    error.find("require --effect prime-drum-machine") !=
                        std::string::npos,
                "reject Prime accent options for other Windows effects")) return false;

    constexpr std::array<std::string_view, 6U> prime_accent_invalid_args{
        "--effect", "prime-drum-machine",
        "--prime-drum-accent-volume", "1.01",
        "--prime-drum-accent-select", "gong"};
    if (!expect(!parse_wasapi_live_host_options(
                    prime_accent_invalid_args, options, error),
                "reject unsupported Prime accent value or out-of-range volume")) return false;

    constexpr std::array<std::string_view, 10U> fractal_flanger_tempo_args{
        "--effect", "manual-thru-zero-flanger",
        "--manual-thru-zero-flanger-mode", "auto",
        "--manual-thru-zero-flanger-tempo-sync", "on",
        "--manual-thru-zero-flanger-tempo-bpm", "90",
        "--manual-thru-zero-flanger-tap-division", "eighth"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_flanger_tempo_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::manual_thru_zero_flanger &&
                    options.manual_thru_zero_flanger.mode ==
                        tabletfx::ThruZeroMode::Auto &&
                    options.manual_thru_zero_flanger.tempo_sync &&
                    options.manual_thru_zero_flanger.tempo_bpm == 90.0F &&
                    options.manual_thru_zero_flanger.tap_division ==
                        tabletfx::DelayDivision::eighth,
                "parse Fractal through-zero flanger tempo sync for Windows")) return false;

    constexpr std::array<std::string_view, 4U> fractal_flanger_invalid_waveform_args{
        "--effect", "manual-thru-zero-flanger",
        "--manual-thru-zero-flanger-lfo-waveform", "pulse"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_flanger_invalid_waveform_args, options, error),
                "reject unsupported through-zero flanger LFO waveform on Windows")) return false;

    constexpr std::array<std::string_view, 4U> fractal_flanger_invalid_high_cut_args{
        "--effect", "manual-thru-zero-flanger",
        "--manual-thru-zero-flanger-lfo-high-cut-hz", "51"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_flanger_invalid_high_cut_args, options, error),
                "reject out-of-range through-zero flanger LFO High Cut on Windows")) return false;

    constexpr std::array<std::string_view, 4U> fractal_flanger_wrong_effect_args{
        "--effect", "peak-limiter",
        "--manual-thru-zero-flanger-lfo-waveform", "square"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_flanger_wrong_effect_args, options, error) &&
                    error.find("require --effect manual-thru-zero-flanger") !=
                        std::string::npos,
                "reject Fractal flanger controls with another Windows effect")) return false;

    constexpr std::array<std::string_view, 8U> fractal_flanger_invalid_tempo_args{
        "--effect", "manual-thru-zero-flanger",
        "--manual-thru-zero-flanger-mode", "auto",
        "--manual-thru-zero-flanger-tempo-bpm", "301",
        "--manual-thru-zero-flanger-tempo-sync", "on"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_flanger_invalid_tempo_args, options, error),
                "reject out-of-range project tempo on Windows")) return false;

    constexpr std::array<std::string_view, 2U> mono_synth_args{
        "--effect", "mono-guitar-synth"};
    if (!expect(parse_wasapi_live_host_options(mono_synth_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::mono_guitar_synth &&
                    !options.mono_guitar_synth.arpeggiator_enabled,
                "mono guitar synth selects with arpeggiator off by default")) return false;

    constexpr std::array<std::string_view, 2U> gate_expander_args{
        "--effect", "gate-expander"};
    if (!expect(parse_wasapi_live_host_options(gate_expander_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::gate_expander,
                "select Gate/Expander from the Windows live-host CLI")) return false;

    constexpr std::array<std::string_view, 10U> adaptive_noise_reducer_args{
        "--effect", "adaptive-noise-reducer",
        "--noise-reducer-frequency", "60",
        "--noise-reducer-strength", "100",
        "--noise-reducer-learn-below-dbfs", "-42",
        "--noise-reducer-quiet-hold-ms", "500"};
    if (!expect(parse_wasapi_live_host_options(
                    adaptive_noise_reducer_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::adaptive_noise_reducer &&
                    options.adaptive_noise_reducer.line_frequency ==
                        tabletfx::ACLineFrequency::Hz60 &&
                    options.adaptive_noise_reducer.strength_percent == 100.0F &&
                    options.adaptive_noise_reducer.learn_below_dbfs == -42.0F &&
                    options.adaptive_noise_reducer.quiet_hold_ms == 500.0F,
                "parse adaptive noise reducer controls from the Windows CLI")) return false;

    constexpr std::array<std::string_view, 4U> noise_reducer_wrong_effect_args{
        "--effect", "peak-limiter", "--noise-reducer-strength", "50"};
    if (!expect(!parse_wasapi_live_host_options(
                    noise_reducer_wrong_effect_args, options, error) &&
                    error.find("require --effect adaptive-noise-reducer") !=
                        std::string::npos,
                "reject noise reducer parameters with another selected effect")) return false;

    constexpr std::array<std::string_view, 6U> fractal_pitch_cut_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-low-cut-hz", "85",
        "--fractal-chromatic-high-cut-hz", "9000"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_cut_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::fractal_chromatic_pitch &&
                    options.fractal_chromatic_pitch.low_cut_hz == 85.0F &&
                    options.fractal_chromatic_pitch.high_cut_hz == 9000.0F,
                "parse Fractal Chromatic Pitch wet cutoffs from Windows CLI")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_input_gain_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-input-gain-db", "6.0206"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_input_gain_args, options, error) &&
                    options.fractal_chromatic_pitch.input_gain_db > 6.0F &&
                    options.fractal_chromatic_pitch.input_gain_db < 6.1F,
                "parse Fractal Chromatic Pitch Input Gain from Windows CLI")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_balance_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-balance-percent", "-65"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_balance_bound_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-balance-percent", "100"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_balance_out_of_range_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-balance-percent", "100.1"};
    constexpr std::array<std::string_view, 2U> fractal_pitch_balance_without_effect{
        "--fractal-chromatic-balance-percent", "50"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_balance_args, options, error) &&
                    options.fractal_chromatic_pitch.balance_percent == -65.0F &&
                    parse_wasapi_live_host_options(
                        fractal_pitch_balance_bound_args, options, error) &&
                    options.fractal_chromatic_pitch.balance_percent == 100.0F &&
                    !parse_wasapi_live_host_options(
                        fractal_pitch_balance_out_of_range_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        fractal_pitch_balance_without_effect, options, error) &&
                    error.find("require --effect fractal-chromatic-pitch") !=
                        std::string::npos,
                "parse and bound Fractal Chromatic Pitch Balance in Windows CLI")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_block_level_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-block-level-db", "-6"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_block_level_minimum{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-block-level-db", "-24"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_block_level_maximum{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-block-level-db", "12"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_block_level_too_low{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-block-level-db", "-24.1"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_block_level_too_high{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-block-level-db", "12.1"};
    constexpr std::array<std::string_view, 2U> fractal_pitch_block_level_without_effect{
        "--fractal-chromatic-block-level-db", "-6"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_block_level_args, options, error) &&
                    options.fractal_chromatic_pitch.block_level_db == -6.0F &&
                    parse_wasapi_live_host_options(
                        fractal_pitch_block_level_minimum, options, error) &&
                    options.fractal_chromatic_pitch.block_level_db == -24.0F &&
                    parse_wasapi_live_host_options(
                        fractal_pitch_block_level_maximum, options, error) &&
                    options.fractal_chromatic_pitch.block_level_db == 12.0F &&
                    !parse_wasapi_live_host_options(
                        fractal_pitch_block_level_too_low, options, error) &&
                    !parse_wasapi_live_host_options(
                        fractal_pitch_block_level_too_high, options, error) &&
                    !parse_wasapi_live_host_options(
                        fractal_pitch_block_level_without_effect, options, error) &&
                    error.find("require --effect fractal-chromatic-pitch") !=
                        std::string::npos,
                "parse and bound Fractal Chromatic Pitch Block Level in Windows CLI")) return false;

    constexpr std::array<std::string_view, 6U> fractal_pitch_global_mix_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-global-mix", "on",
        "--fractal-chromatic-global-mix-offset-pp", "20"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_global_mix_off_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-global-mix", "off"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_global_mix_low{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-global-mix-offset-pp", "-50"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_global_mix_high{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-global-mix-offset-pp", "50"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_global_mix_too_low{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-global-mix-offset-pp", "-50.1"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_global_mix_too_high{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-global-mix-offset-pp", "50.1"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_global_mix_bad_toggle{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-global-mix", "maybe"};
    constexpr std::array<std::string_view, 2U> fractal_pitch_global_mix_without_effect{
        "--fractal-chromatic-global-mix-offset-pp", "20"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_global_mix_args, options, error) &&
                    options.fractal_chromatic_pitch.global_mix_enabled &&
                    options.fractal_chromatic_pitch
                            .global_mix_offset_percentage_points == 20.0F &&
                    parse_wasapi_live_host_options(
                        fractal_pitch_global_mix_off_args, options, error) &&
                    !options.fractal_chromatic_pitch.global_mix_enabled &&
                    parse_wasapi_live_host_options(
                        fractal_pitch_global_mix_low, options, error) &&
                    options.fractal_chromatic_pitch
                            .global_mix_offset_percentage_points == -50.0F &&
                    parse_wasapi_live_host_options(
                        fractal_pitch_global_mix_high, options, error) &&
                    options.fractal_chromatic_pitch
                            .global_mix_offset_percentage_points == 50.0F &&
                    !parse_wasapi_live_host_options(
                        fractal_pitch_global_mix_too_low, options, error) &&
                    !parse_wasapi_live_host_options(
                        fractal_pitch_global_mix_too_high, options, error) &&
                    !parse_wasapi_live_host_options(
                        fractal_pitch_global_mix_bad_toggle, options, error) &&
                    !parse_wasapi_live_host_options(
                        fractal_pitch_global_mix_without_effect, options, error) &&
                    error.find("require --effect fractal-chromatic-pitch") !=
                        std::string::npos,
                "parse and bound Fractal Chromatic Pitch project Global Mix on Windows CLI")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_eco_profile_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-profile", "eco"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_balanced_profile_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-profile", "balanced"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_high_profile_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-profile", "high-quality"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_eco_profile_args, options, error) &&
                    options.fractal_chromatic_pitch.profile ==
                        tabletfx::PolyPitchShifterProfile::EcoV1 &&
                parse_wasapi_live_host_options(
                    fractal_pitch_balanced_profile_args, options, error) &&
                    options.fractal_chromatic_pitch.profile ==
                        tabletfx::PolyPitchShifterProfile::BalancedV1 &&
                parse_wasapi_live_host_options(
                    fractal_pitch_high_profile_args, options, error) &&
                    options.fractal_chromatic_pitch.profile ==
                        tabletfx::PolyPitchShifterProfile::HighQualityV1,
                "parse all Fractal Chromatic pitch profiles from Windows CLI")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_bad_profile_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-profile", "turbo"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_bad_profile_args, options, error),
                "reject an unknown Fractal Chromatic pitch profile")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_input_gain_bad_low{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-input-gain-db", "-24.1"};
    constexpr std::array<std::string_view, 4U> fractal_pitch_input_gain_bad_high{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-input-gain-db", "12.1"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_input_gain_bad_low, options, error) &&
                    !parse_wasapi_live_host_options(
                        fractal_pitch_input_gain_bad_high, options, error),
                "reject Fractal Chromatic Pitch Input Gain outside its project range")) return false;

    constexpr std::array<std::string_view, 2U> fractal_pitch_input_gain_without_effect{
        "--fractal-chromatic-input-gain-db", "6"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_input_gain_without_effect, options, error) &&
                    error.find("require --effect fractal-chromatic-pitch") !=
                        std::string::npos,
                "require Fractal Chromatic Pitch selection for Input Gain")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_kill_dry_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-kill-dry", "on"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_kill_dry_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::fractal_chromatic_pitch &&
                    options.fractal_chromatic_pitch.kill_dry,
                "parse Fractal Chromatic Pitch Kill Dry on from Windows CLI")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_kill_dry_off_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-kill-dry", "off"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_kill_dry_off_args, options, error) &&
                    !options.fractal_chromatic_pitch.kill_dry,
                "parse Fractal Chromatic Pitch Kill Dry off from Windows CLI")) return false;

    constexpr std::array<std::string_view, 2U> fractal_pitch_kill_dry_without_effect{
        "--fractal-chromatic-kill-dry", "on"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_kill_dry_without_effect, options, error) &&
                    error.find("require --effect fractal-chromatic-pitch") !=
                        std::string::npos,
                "require Fractal Chromatic Pitch selection when Kill Dry is supplied")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_kill_dry_bad_boolean{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-kill-dry", "maybe"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_kill_dry_bad_boolean, options, error),
                "reject invalid Fractal Chromatic Pitch Kill Dry value")) return false;

    constexpr std::array<std::string_view, 2U> fractal_pitch_without_effect{
        "--fractal-chromatic-low-cut-hz", "120"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_without_effect, options, error) &&
                    error.find("require --effect fractal-chromatic-pitch") !=
                        std::string::npos,
                "require Fractal Chromatic Pitch selection when cutoffs are supplied")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_bad_range{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-high-cut-hz", "20001"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_bad_range, options, error),
                "reject Fractal Chromatic Pitch cutoff above 20 kHz")) return false;

    constexpr std::array<std::string_view, 6U> fractal_pitch_cutoff_bounds{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-low-cut-hz", "0",
        "--fractal-chromatic-high-cut-hz", "20000"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_cutoff_bounds, options, error) &&
                    options.fractal_chromatic_pitch.low_cut_hz == 0.0F &&
                    options.fractal_chromatic_pitch.high_cut_hz == 20000.0F,
                "accept bypass and 20 kHz Fractal cutoff bounds")) return false;

    constexpr std::array<std::string_view, 6U> fractal_pitch_formant_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-formant-correction", "on",
        "--fractal-chromatic-formant-shift-semitones", "12"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_formant_args, options, error) &&
                    options.fractal_chromatic_pitch.formant_correction_enabled &&
                    options.fractal_chromatic_pitch.formant_shift_semitones == 12.0F,
                "parse Fractal Chromatic Formant Correction and +12 semitones")) return false;

    constexpr std::array<std::string_view, 6U> fractal_pitch_formant_lower_bound{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-formant-correction", "off",
        "--fractal-chromatic-formant-shift-semitones", "-12"};
    if (!expect(parse_wasapi_live_host_options(
                    fractal_pitch_formant_lower_bound, options, error) &&
                    !options.fractal_chromatic_pitch.formant_correction_enabled &&
                    options.fractal_chromatic_pitch.formant_shift_semitones == -12.0F,
                "accept -12 semitone stored shift while correction is off")) return false;

    constexpr std::array<std::string_view, 2U> fractal_pitch_formant_without_effect{
        "--fractal-chromatic-formant-correction", "on"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_formant_without_effect, options, error) &&
                    error.find("require --effect fractal-chromatic-pitch") !=
                        std::string::npos,
                "require Fractal Chromatic Pitch selection for formant controls")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_formant_bad_shift{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-formant-shift-semitones", "12.1"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_formant_bad_shift, options, error),
                "reject Fractal Chromatic formant shift above +12 semitones")) return false;

    constexpr std::array<std::string_view, 4U> fractal_pitch_formant_bad_boolean{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-formant-correction", "maybe"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_formant_bad_boolean, options, error),
                "reject invalid Fractal Chromatic Formant Correction value")) return false;

    constexpr std::array<std::string_view, 6U> fractal_pitch_crossed_cutoffs{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-low-cut-hz", "1200",
        "--fractal-chromatic-high-cut-hz", "800"};
    if (!expect(!parse_wasapi_live_host_options(
                    fractal_pitch_crossed_cutoffs, options, error),
                "reject Fractal Chromatic Pitch Low Cut at or above High Cut")) return false;

    constexpr std::array<std::string_view, 4U> mono_synth_arpeggiator_on_args{
        "--effect", "mono-guitar-synth",
        "--mono-guitar-synth-arpeggiator", "on"};
    if (!expect(parse_wasapi_live_host_options(
                    mono_synth_arpeggiator_on_args, options, error) &&
                    options.mono_guitar_synth.arpeggiator_enabled,
                "enable mono guitar synth arpeggiator from CLI")) return false;

    constexpr std::array<std::string_view, 4U> mono_synth_arpeggiator_off_args{
        "--effect", "mono-guitar-synth",
        "--mono-guitar-synth-arpeggiator", "off"};
    if (!expect(parse_wasapi_live_host_options(
                    mono_synth_arpeggiator_off_args, options, error) &&
                    !options.mono_guitar_synth.arpeggiator_enabled,
                "disable mono guitar synth arpeggiator from CLI")) return false;

    constexpr std::array<std::string_view, 4U> mono_synth_pwm_waveform_args{
        "--effect", "mono-guitar-synth",
        "--mono-guitar-synth-waveform", "pwm"};
    if (!expect(parse_wasapi_live_host_options(
                    mono_synth_pwm_waveform_args, options, error) &&
                    options.mono_guitar_synth.waveform ==
                        tabletfx::effects::MonoGuitarSynthWaveform::
                            PulseWidthModulated,
                "select Mono Guitar Synth PWM from Windows host CLI")) return false;

    constexpr std::array<std::string_view, 4U> mono_synth_organ_waveform_args{
        "--effect", "mono-guitar-synth",
        "--mono-guitar-synth-waveform", "organ"};
    if (!expect(parse_wasapi_live_host_options(
                    mono_synth_organ_waveform_args, options, error) &&
                    options.mono_guitar_synth.waveform ==
                        tabletfx::effects::MonoGuitarSynthWaveform::AdditiveOrgan,
                "select Mono Guitar Synth additive organ from Windows host CLI")) return false;

    constexpr std::array<std::string_view, 4U> fm_args{
        "--effect", "mono-guitar-synth", "--mono-guitar-synth-waveform", "fm-keys"};
    if (!expect(parse_wasapi_live_host_options(fm_args, options, error) &&
                options.mono_guitar_synth.waveform ==
                    tabletfx::effects::MonoGuitarSynthWaveform::FmKeys,
                "select FM Keys from Windows host CLI")) return false;

    constexpr std::array<std::string_view, 14U> four_operator_fm_args{
        "--effect", "mono-guitar-synth",
        "--mono-guitar-synth-waveform", "fm-four-operator",
        "--mono-guitar-synth-fm-algorithm", "12",
        "--mono-guitar-synth-fm-index", "1.5",
        "--mono-guitar-synth-fm-op4-ratio", "3.5",
        "--mono-guitar-synth-fm-op2-level", "0.8",
        "--mono-guitar-synth-fm-op3-feedback", "0.5"};
    if (!expect(parse_wasapi_live_host_options(
                    four_operator_fm_args, options, error) &&
                    options.mono_guitar_synth.waveform ==
                        tabletfx::effects::MonoGuitarSynthWaveform::FmFourOperator &&
                    options.mono_guitar_synth.fm_algorithm == 11U &&
                    options.mono_guitar_synth.fm_index == 1.5F &&
                    options.mono_guitar_synth.fm_operator_ratios[3] == 3.5F &&
                    options.mono_guitar_synth.fm_operator_levels[1] == 0.8F &&
                    options.mono_guitar_synth.fm_operator_feedback[2] == 0.5F,
                "configure four-operator FM from the Windows host CLI")) return false;

    constexpr std::array<std::string_view, 4U> invalid_synth_waveform_args{
        "--effect", "mono-guitar-synth",
        "--mono-guitar-synth-waveform", "noise"};
    if (!expect(!parse_wasapi_live_host_options(
                    invalid_synth_waveform_args, options, error),
                "reject an unknown Mono Guitar Synth waveform")) return false;

    constexpr std::array<std::string_view, 2U> synth_waveform_without_effect_args{
        "--mono-guitar-synth-waveform", "pwm"};
    if (!expect(!parse_wasapi_live_host_options(
                    synth_waveform_without_effect_args, options, error) &&
                    error.find("requires --effect mono-guitar-synth") !=
                        std::string::npos,
                "require Mono Guitar Synth for waveform selection")) return false;

    constexpr std::array<std::string_view, 16U> guitar_eq_args{
        "--effect", "guitar-graphic-eq",
        "--guitar-eq-layout", "10",
        "--guitar-eq-q-mode", "variable",
        "--guitar-eq-outer-bands", "shelf",
        "--guitar-eq-master-q", "1.5",
        "--guitar-eq-band", "5", "6",
        "--guitar-eq-band", "10", "-2"};
    if (!expect(parse_wasapi_live_host_options(guitar_eq_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::guitar_graphic_eq &&
                    options.guitar_graphic_eq.layout == GuitarGraphicEQLayout::TenBand &&
                    options.guitar_graphic_eq.bandwidth_mode ==
                        GuitarGraphicEQBandwidthMode::VariableQ &&
                    options.guitar_graphic_eq.outer_band_mode ==
                        GuitarGraphicEQOuterBandMode::Shelving &&
                    options.guitar_graphic_eq.master_q == 1.5F &&
                    options.guitar_graphic_eq.band_gains_db[4U] == 6.0F &&
                    options.guitar_graphic_eq.band_gains_db[9U] == -2.0F,
                "parse ten-band Variable-Q guitar EQ options")) return false;

    constexpr std::array<std::string_view, 8U> five_band_eq_args{
        "--effect", "five-band-parametric-eq",
        "--five-band-eq-band-enabled", "3", "off",
        "--five-band-eq-band-enabled", "5", "off"};
    if (!expect(parse_wasapi_live_host_options(
                    five_band_eq_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::five_band_parametric_eq &&
                    options.five_band_parametric_eq.bands[0U].enabled &&
                    options.five_band_parametric_eq.bands[1U].enabled &&
                    !options.five_band_parametric_eq.bands[2U].enabled &&
                    options.five_band_parametric_eq.bands[3U].enabled &&
                    !options.five_band_parametric_eq.bands[4U].enabled,
                "parse per-band startup bypass while retaining enabled defaults")) return false;

    constexpr std::array<std::string_view, 5U> five_band_eq_wrong_effect{
        "--effect", "peak-limiter",
        "--five-band-eq-band-enabled", "3", "off"};
    if (!expect(!parse_wasapi_live_host_options(
                    five_band_eq_wrong_effect, options, error) &&
                    error.find("require --effect five-band-parametric-eq") !=
                        std::string::npos,
                "reject Five-band EQ startup controls for other effects")) return false;

    constexpr std::array<std::string_view, 5U> five_band_eq_invalid_boolean{
        "--effect", "five-band-parametric-eq",
        "--five-band-eq-band-enabled", "3", "maybe"};
    if (!expect(!parse_wasapi_live_host_options(
                    five_band_eq_invalid_boolean, options, error),
                "reject invalid Five-band EQ startup bypass value")) return false;

    constexpr std::array<std::string_view, 2U> guitar_eq_without_effect{
        "--guitar-eq-layout", "10"};
    if (!expect(!parse_wasapi_live_host_options(
                    guitar_eq_without_effect, options, error) &&
                    error.find("require --effect guitar-graphic-eq") !=
                        std::string::npos,
                "reject guitar EQ controls without selecting that effect")) return false;

    constexpr std::array<std::string_view, 4U> guitar_eq_wrong_effect{
        "--effect", "peak-limiter", "--guitar-eq-q-mode", "variable"};
    if (!expect(!parse_wasapi_live_host_options(
                    guitar_eq_wrong_effect, options, error),
                "reject guitar EQ settings on a different selected effect")) return false;

    constexpr std::array<std::string_view, 6U> guitar_eq_bad_master_q{
        "--effect", "guitar-graphic-eq",
        "--guitar-eq-layout", "5",
        "--guitar-eq-master-q", "4.01"};
    if (!expect(!parse_wasapi_live_host_options(
                    guitar_eq_bad_master_q, options, error),
                "reject out-of-range guitar EQ Master Q")) return false;

    constexpr std::array<std::string_view, 7U> guitar_eq_bad_band_gain{
        "--effect", "guitar-graphic-eq",
        "--guitar-eq-layout", "5",
        "--guitar-eq-band", "5", "12.1"};
    if (!expect(!parse_wasapi_live_host_options(
                    guitar_eq_bad_band_gain, options, error),
                "reject out-of-range guitar EQ band gain")) return false;

    constexpr std::array<std::string_view, 7U> guitar_eq_band_outside_layout{
        "--effect", "guitar-graphic-eq",
        "--guitar-eq-layout", "5",
        "--guitar-eq-band", "6", "1"};
    if (!expect(!parse_wasapi_live_host_options(
                    guitar_eq_band_outside_layout, options, error),
                "reject band numbers outside the selected guitar EQ layout")) return false;

    constexpr std::array<std::string_view, 2U> arpeggiator_without_effect_args{
        "--mono-guitar-synth-arpeggiator", "on"};
    if (!expect(!parse_wasapi_live_host_options(
                    arpeggiator_without_effect_args, options, error) &&
                    error.find("requires --effect mono-guitar-synth") !=
                        std::string::npos,
                "reject arpeggiator option unless synth effect is selected")) return false;

    constexpr std::array<std::string_view, 4U> invalid_arpeggiator_args{
        "--effect", "mono-guitar-synth",
        "--mono-guitar-synth-arpeggiator", "sometimes"};
    if (!expect(!parse_wasapi_live_host_options(
                    invalid_arpeggiator_args, options, error),
                "reject invalid arpeggiator toggle")) return false;

    constexpr std::array<std::string_view, 10U> greer_lightspeed_args{
        "--effect", "greer-lightspeed",
        "--lightspeed-drive", "0.7",
        "--lightspeed-freq", "0.3",
        "--lightspeed-loudness-db", "3",
        "--lightspeed-smoothing-ms", "8.5"};
    if (!expect(parse_wasapi_live_host_options(
                    greer_lightspeed_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::greer_lightspeed &&
                    options.greer_lightspeed.drive == 0.7F &&
                    options.greer_lightspeed.freq == 0.3F &&
                    options.greer_lightspeed.loudness_db == 3.0F &&
                    options.greer_lightspeed.smoothing_ms == 8.5F,
                "parse project-authored Lightspeed controls from the CLI")) return false;

    constexpr std::array<std::string_view, 2U> greer_option_without_effect{
        "--lightspeed-drive", "0.5"};
    if (!expect(!parse_wasapi_live_host_options(
                    greer_option_without_effect, options, error) &&
                    error.find("require --effect greer-lightspeed") !=
                        std::string::npos,
                "require the Lightspeed effect when its controls are supplied")) return false;

    constexpr std::array<std::string_view, 4U> greer_option_wrong_effect{
        "--effect", "peak-limiter", "--lightspeed-freq", "0.5"};
    if (!expect(!parse_wasapi_live_host_options(
                    greer_option_wrong_effect, options, error),
                "reject Lightspeed controls for another selected effect")) return false;

    constexpr std::array<std::string_view, 4U> greer_drive_out_of_range{
        "--effect", "greer-lightspeed", "--lightspeed-drive", "1.01"};
    if (!expect(!parse_wasapi_live_host_options(
                    greer_drive_out_of_range, options, error),
                "reject out-of-range Lightspeed Drive")) return false;

    constexpr std::array<std::string_view, 4U> greer_loudness_out_of_range{
        "--effect", "greer-lightspeed", "--lightspeed-loudness-db", "-12.1"};
    if (!expect(!parse_wasapi_live_host_options(
                    greer_loudness_out_of_range, options, error),
                "reject out-of-range Lightspeed Loudness")) return false;

    constexpr std::array<std::string_view, 4U> greer_freq_not_finite{
        "--effect", "greer-lightspeed", "--lightspeed-freq", "nan"};
    if (!expect(!parse_wasapi_live_host_options(
                    greer_freq_not_finite, options, error),
                "reject non-finite Lightspeed control values")) return false;

    if (!expect(options.prime_rig_width_percent == 100.0F,
                "Windows Rig Width defaults to the safe 100% no-op")) return false;
    constexpr std::array<std::string_view, 2U> rig_width_mono{
        "--prime-rig-width", "0"};
    if (!expect(parse_wasapi_live_host_options(rig_width_mono, options, error) &&
                    options.prime_rig_width_percent == 0.0F,
                "parse the Prime Rig Width mono endpoint")) return false;
    constexpr std::array<std::string_view, 2U> rig_width_midpoint{
        "--prime-rig-width", "50"};
    if (!expect(parse_wasapi_live_host_options(
                    rig_width_midpoint, options, error) &&
                    options.prime_rig_width_percent == 50.0F,
                "parse a project Rig Width intermediate value")) return false;
    constexpr std::array<std::string_view, 2U> rig_width_invalid{
        "--prime-rig-width", "100.1"};
    if (!expect(!parse_wasapi_live_host_options(
                    rig_width_invalid, options, error),
                "reject out-of-range Prime Rig Width")) return false;
    constexpr std::array<std::string_view, 2U> rig_width_not_finite{
        "--prime-rig-width", "nan"};
    if (!expect(!parse_wasapi_live_host_options(
                    rig_width_not_finite, options, error),
                "reject non-finite Prime Rig Width")) return false;

    constexpr std::array<std::string_view, 10U> active_band_args{
        "--effect", "clean-boost", "--output-eq-band", "3", "peak",
        "left", "4", "1000", "0.707", "active"};
    if (!expect(parse_wasapi_live_host_options(active_band_args, options, error),
                "parse Windows output EQ band controls")) return false;
    const auto& third_band = options.output_eq.bands[2U];
    if (!expect(options.selected_effect == WasapiLiveEffectId::clean_boost &&
                    !options.output_eq.bypass &&
                    third_band.type == XR1GlobalEQType::Peak &&
                    third_band.assign == XR1GlobalEQAssign::Left &&
                    third_band.gain_db == 4.0F &&
                    third_band.frequency_hz == 1000.0F &&
                    third_band.q == 0.707F && !third_band.bypass,
                "active band parses and enables master EQ by default")) return false;

    constexpr std::array<std::string_view, 10U> explicit_bypass_args{
        "--output-eq-band", "1", "low-shelf", "right", "-3", "250",
        "1.2", "active", "--output-eq-bypass", "on"};
    if (!expect(parse_wasapi_live_host_options(
                    explicit_bypass_args, options, error) &&
                    options.output_eq.bypass &&
                    options.output_eq.bands[0U].type == XR1GlobalEQType::LowShelf &&
                    options.output_eq.bands[0U].assign == XR1GlobalEQAssign::Right &&
                    !options.output_eq.bands[0U].bypass,
                "explicit master bypass overrides an active band")) return false;

    constexpr std::array<std::string_view, 2U> master_active_args{
        "--output-eq-bypass", "off"};
    if (!expect(parse_wasapi_live_host_options(
                    master_active_args, options, error) &&
                    !options.output_eq.bypass,
                "accept explicit master EQ activation")) return false;

    const WasapiLiveHostOptions previous = options;
    constexpr std::array<std::string_view, 8U> invalid_range_args{
        "--output-eq-band", "2", "peak", "stereo", "13", "1000",
        "0.707", "active"};
    if (!expect(!parse_wasapi_live_host_options(
                    invalid_range_args, options, error) &&
                    options.output_eq.bypass == previous.output_eq.bypass &&
                    options.output_eq.bands[0U].gain_db ==
                        previous.output_eq.bands[0U].gain_db,
                "reject out-of-range EQ without changing saved options")) return false;

    constexpr std::array<std::string_view, 8U> plate_bounds{
        "--effect", "plate-reverb", "--plate-low-damp-db", "-12",
        "--plate-low-tone-db", "-12",
        "--plate-high-tone-db", "12"};
    if (!expect(parse_wasapi_live_host_options(
                    plate_bounds, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::plate_reverb &&
                    options.plate_reverb.low_damp_db == -12.0F &&
                    options.plate_reverb.low_tone_db == -12.0F &&
                    options.plate_reverb.high_tone_db == 12.0F,
                "parse Plate Reverb Low Damp and tone controls at inclusive bounds")) return false;

    constexpr std::array<std::string_view, 6U> plate_controls_without_effect{
        "--plate-low-damp-db", "-3", "--plate-low-tone-db", "-3",
        "--plate-high-tone-db", "4"};
    if (!expect(!parse_wasapi_live_host_options(
                    plate_controls_without_effect, options, error) &&
                    error.find("require --effect plate-reverb") !=
                        std::string::npos,
                "require Plate Reverb selection for its controls")) return false;

    constexpr std::array<std::string_view, 4U> plate_damp_bad_low{
        "--effect", "plate-reverb", "--plate-low-damp-db", "-12.1"};
    if (!expect(!parse_wasapi_live_host_options(
                    plate_damp_bad_low, options, error),
                "reject Plate Reverb Low Damp below -12 dB")) return false;

    constexpr std::array<std::string_view, 4U> plate_damp_bad_high{
        "--effect", "plate-reverb", "--plate-low-damp-db", "0.1"};
    if (!expect(!parse_wasapi_live_host_options(
                    plate_damp_bad_high, options, error),
                "reject Plate Reverb Low Damp above 0 dB")) return false;

    constexpr std::array<std::string_view, 4U> plate_tone_bad_low{
        "--effect", "plate-reverb", "--plate-low-tone-db", "-12.1"};
    if (!expect(!parse_wasapi_live_host_options(
                    plate_tone_bad_low, options, error),
                "reject Plate Reverb Low Tone below −12 dB")) return false;

    constexpr std::array<std::string_view, 4U> plate_tone_bad_high{
        "--effect", "plate-reverb", "--plate-high-tone-db", "12.1"};
    if (!expect(!parse_wasapi_live_host_options(
                    plate_tone_bad_high, options, error),
                "reject Plate Reverb High Tone above +12 dB")) return false;

    constexpr std::array<std::string_view, 2U> spring_reverb_default_args{
        "--effect", "spring-reverb"};
    constexpr std::array<std::string_view, 4U> spring_reverb_tone_bounds{
        "--effect", "spring-reverb", "--spring-reverb-wet-tone-db", "-12"};
    constexpr std::array<std::string_view, 4U> spring_reverb_tone_maximum{
        "--effect", "spring-reverb", "--spring-reverb-wet-tone-db", "12"};
    WasapiLiveHostOptions spring_default_options;
    WasapiLiveHostOptions spring_minimum_options;
    WasapiLiveHostOptions spring_maximum_options;
    if (!expect(parse_wasapi_live_host_options(
                    spring_reverb_default_args, spring_default_options, error) &&
                    parse_wasapi_live_host_options(
                        spring_reverb_tone_bounds, spring_minimum_options, error) &&
                    parse_wasapi_live_host_options(
                        spring_reverb_tone_maximum, spring_maximum_options, error) &&
                    spring_default_options.selected_effect ==
                        WasapiLiveEffectId::spring_reverb &&
                    spring_default_options.spring_reverb.wet_tone_db == 0.0F &&
                    spring_minimum_options.spring_reverb.wet_tone_db == -12.0F &&
                    spring_maximum_options.spring_reverb.wet_tone_db == 12.0F,
                "parse Spring Reverb wet Tone default and inclusive bounds")) return false;

    constexpr std::array<std::string_view, 2U> spring_reverb_tone_without_effect{
        "--spring-reverb-wet-tone-db", "3"};
    constexpr std::array<std::string_view, 4U> spring_reverb_tone_wrong_effect{
        "--effect", "hall-reverb", "--spring-reverb-wet-tone-db", "3"};
    constexpr std::array<std::string_view, 4U> spring_reverb_tone_too_low{
        "--effect", "spring-reverb", "--spring-reverb-wet-tone-db", "-12.1"};
    constexpr std::array<std::string_view, 4U> spring_reverb_tone_too_high{
        "--effect", "spring-reverb", "--spring-reverb-wet-tone-db", "12.1"};
    constexpr std::array<std::string_view, 4U> spring_reverb_tone_non_finite{
        "--effect", "spring-reverb", "--spring-reverb-wet-tone-db", "nan"};
    if (!expect(!parse_wasapi_live_host_options(
                    spring_reverb_tone_without_effect, options, error) &&
                    error.find("require --effect spring-reverb") !=
                        std::string::npos &&
                    !parse_wasapi_live_host_options(
                        spring_reverb_tone_wrong_effect, options, error) &&
                    !parse_wasapi_live_host_options(
                        spring_reverb_tone_too_low, options, error) &&
                    !parse_wasapi_live_host_options(
                        spring_reverb_tone_too_high, options, error) &&
                    !parse_wasapi_live_host_options(
                        spring_reverb_tone_non_finite, options, error),
                "reject Spring Reverb wet Tone without matching effect or valid finite bounds")) return false;

    constexpr std::array<std::string_view, 4U> room_reverb_diffuse_max{
        "--effect", "room-reverb",
        "--room-reverb-diffuse-percent", "90"};
    if (!expect(parse_wasapi_live_host_options(
                    room_reverb_diffuse_max, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::room_reverb &&
                    options.room_reverb.diffuse_percent == 90.0F,
                "parse Room Reverb Diffuse at its upper bound")) return false;

    constexpr std::array<std::string_view, 4U> room_reverb_diffuse_min{
        "--effect", "room-reverb",
        "--room-reverb-diffuse-percent", "0"};
    if (!expect(parse_wasapi_live_host_options(
                    room_reverb_diffuse_min, options, error) &&
                    options.room_reverb.diffuse_percent == 0.0F,
                "parse Room Reverb Diffuse at its lower bound")) return false;

    constexpr std::array<std::string_view, 2U> room_reverb_without_effect{
        "--room-reverb-diffuse-percent", "40"};
    if (!expect(!parse_wasapi_live_host_options(
                    room_reverb_without_effect, options, error) &&
                    error.find("require --effect room-reverb") !=
                        std::string::npos,
                "require Room Reverb selection for Diffuse")) return false;

    constexpr std::array<std::string_view, 4U> room_reverb_wrong_effect{
        "--effect", "plate-reverb",
        "--room-reverb-diffuse-percent", "40"};
    if (!expect(!parse_wasapi_live_host_options(
                    room_reverb_wrong_effect, options, error) &&
                    error.find("require --effect room-reverb") !=
                        std::string::npos,
                "reject Room Reverb Diffuse with another selected effect")) return false;

    constexpr std::array<std::string_view, 4U> room_reverb_diffuse_too_low{
        "--effect", "room-reverb",
        "--room-reverb-diffuse-percent", "-0.1"};
    constexpr std::array<std::string_view, 4U> room_reverb_diffuse_too_high{
        "--effect", "room-reverb",
        "--room-reverb-diffuse-percent", "90.1"};
    constexpr std::array<std::string_view, 4U> room_reverb_diffuse_non_finite{
        "--effect", "room-reverb",
        "--room-reverb-diffuse-percent", "nan"};
    if (!expect(!parse_wasapi_live_host_options(
                    room_reverb_diffuse_too_low, options, error) &&
                    !parse_wasapi_live_host_options(
                        room_reverb_diffuse_too_high, options, error) &&
                    !parse_wasapi_live_host_options(
                        room_reverb_diffuse_non_finite, options, error),
                "reject out-of-range and non-finite Room Reverb Diffuse")) return false;

    constexpr std::array<std::string_view, 6U> room_reverb_eq_endpoints{
        "--effect", "room-reverb",
        "--room-reverb-low-eq-db", "-12",
        "--room-reverb-high-eq-db", "12"};
    WasapiLiveHostOptions room_reverb_eq_options;
    if (!expect(parse_wasapi_live_host_options(
                    room_reverb_eq_endpoints, room_reverb_eq_options, error) &&
                    room_reverb_eq_options.room_reverb.low_eq_db == -12.0F &&
                    room_reverb_eq_options.room_reverb.high_eq_db == 12.0F,
                "parse Room Reverb EQ shelf endpoint options")) return false;

    constexpr std::array<std::string_view, 2U> room_reverb_eq_without_effect{
        "--room-reverb-low-eq-db", "4"};
    constexpr std::array<std::string_view, 4U> room_reverb_eq_wrong_effect{
        "--effect", "plate-reverb", "--room-reverb-high-eq-db", "4"};
    constexpr std::array<std::string_view, 4U> room_reverb_eq_below_range{
        "--effect", "room-reverb", "--room-reverb-low-eq-db", "-12.1"};
    constexpr std::array<std::string_view, 4U> room_reverb_eq_above_range{
        "--effect", "room-reverb", "--room-reverb-high-eq-db", "12.1"};
    constexpr std::array<std::string_view, 4U> room_reverb_eq_non_finite{
        "--effect", "room-reverb", "--room-reverb-high-eq-db", "nan"};
    if (!expect(!parse_wasapi_live_host_options(
                    room_reverb_eq_without_effect, room_reverb_eq_options, error) &&
                    error.find("require --effect room-reverb") !=
                        std::string::npos &&
                    !parse_wasapi_live_host_options(
                        room_reverb_eq_wrong_effect, room_reverb_eq_options, error) &&
                    !parse_wasapi_live_host_options(
                        room_reverb_eq_below_range, room_reverb_eq_options, error) &&
                    !parse_wasapi_live_host_options(
                        room_reverb_eq_above_range, room_reverb_eq_options, error) &&
                    !parse_wasapi_live_host_options(
                        room_reverb_eq_non_finite, room_reverb_eq_options, error),
                "reject missing, wrong-effect, out-of-range, and non-finite Room Reverb EQ options")) return false;

    constexpr std::array<std::string_view, 4U> room_reverb_dispersion_on{
        "--effect", "room-reverb", "--room-reverb-dispersion", "on"};
    constexpr std::array<std::string_view, 4U> room_reverb_dispersion_wrong_effect{
        "--effect", "plate-reverb", "--room-reverb-dispersion", "on"};
    constexpr std::array<std::string_view, 4U> room_reverb_dispersion_invalid{
        "--effect", "room-reverb", "--room-reverb-dispersion", "yes"};
    WasapiLiveHostOptions room_reverb_dispersion_options;
    if (!expect(parse_wasapi_live_host_options(
                    room_reverb_dispersion_on, room_reverb_dispersion_options,
                    error) &&
                    room_reverb_dispersion_options.room_reverb.dispersion_enabled &&
                    !parse_wasapi_live_host_options(
                        room_reverb_dispersion_wrong_effect,
                        room_reverb_dispersion_options, error) &&
                    !parse_wasapi_live_host_options(
                        room_reverb_dispersion_invalid,
                        room_reverb_dispersion_options, error),
                "parse project Room Reverb dispersion and reject invalid scope/value")) return false;

    constexpr std::array<std::string_view, 10U> room_reverb_frequency_decay_valid{
        "--effect", "room-reverb",
        "--room-reverb-frequency-decay", "on",
        "--room-reverb-crossover-hz", "8000",
        "--room-reverb-low-freq-time-seconds", "3",
        "--room-reverb-high-freq-time-seconds", "0.15"};
    WasapiLiveHostOptions room_reverb_frequency_decay_options;
    if (!expect(parse_wasapi_live_host_options(
                    room_reverb_frequency_decay_valid,
                    room_reverb_frequency_decay_options, error) &&
                    room_reverb_frequency_decay_options.room_reverb.frequency_dependent_decay &&
                    room_reverb_frequency_decay_options.room_reverb.crossover_hz == 8000.0F &&
                    room_reverb_frequency_decay_options.room_reverb.low_freq_time_seconds == 3.0F &&
                    room_reverb_frequency_decay_options.room_reverb.high_freq_time_seconds == 0.15F,
                "parse bounded Room Reverb frequency-dependent decay options")) return false;

    constexpr std::array<std::string_view, 2U> room_reverb_frequency_decay_without_effect{
        "--room-reverb-frequency-decay", "on"};
    constexpr std::array<std::string_view, 4U> room_reverb_frequency_decay_wrong_effect{
        "--effect", "plate-reverb", "--room-reverb-frequency-decay", "on"};
    constexpr std::array<std::string_view, 4U> room_reverb_frequency_crossover_low{
        "--effect", "room-reverb", "--room-reverb-crossover-hz", "79"};
    constexpr std::array<std::string_view, 4U> room_reverb_frequency_low_time_high{
        "--effect", "room-reverb", "--room-reverb-low-freq-time-seconds", "8.1"};
    constexpr std::array<std::string_view, 4U> room_reverb_frequency_high_time_nonfinite{
        "--effect", "room-reverb", "--room-reverb-high-freq-time-seconds", "nan"};
    if (!expect(!parse_wasapi_live_host_options(
                    room_reverb_frequency_decay_without_effect,
                    room_reverb_frequency_decay_options, error) &&
                    !parse_wasapi_live_host_options(
                        room_reverb_frequency_decay_wrong_effect,
                        room_reverb_frequency_decay_options, error) &&
                    !parse_wasapi_live_host_options(
                        room_reverb_frequency_crossover_low,
                        room_reverb_frequency_decay_options, error) &&
                    !parse_wasapi_live_host_options(
                        room_reverb_frequency_low_time_high,
                        room_reverb_frequency_decay_options, error) &&
                    !parse_wasapi_live_host_options(
                        room_reverb_frequency_high_time_nonfinite,
                        room_reverb_frequency_decay_options, error),
                "reject missing, wrong-effect, out-of-range, and non-finite Room Reverb frequency options")) return false;

    constexpr std::array<std::string_view, 10U> resonator_mix_page_bounds{
        "--effect", "four-band-resonator",
        "--four-band-resonator-output-level-db", "12",
        "--four-band-resonator-balance-percent", "-100",
        "--four-band-resonator-global-mix", "on",
        "--four-band-resonator-global-mix-offset-pp", "50"};
    if (!expect(parse_wasapi_live_host_options(
                    resonator_mix_page_bounds, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::four_band_resonator &&
                    options.four_band_resonator.output_level_db == 12.0F &&
                    options.four_band_resonator.balance_percent == -100.0F &&
                    options.four_band_resonator.global_mix_enabled &&
                    options.four_band_resonator
                            .global_mix_offset_percentage_points == 50.0F,
                "parse four-band Resonator Mix-page controls at their inclusive bounds")) return false;

    constexpr std::array<std::string_view, 6U> resonator_bypass_args{
        "--effect", "four-band-resonator",
        "--four-band-resonator-enabled", "off",
        "--four-band-resonator-bypass-mode", "mute"};
    constexpr std::array<std::string_view, 4U> resonator_bypass_wrong_effect{
        "--effect", "peak-limiter",
        "--four-band-resonator-enabled", "off"};
    constexpr std::array<std::string_view, 4U> resonator_bypass_invalid{
        "--effect", "four-band-resonator",
        "--four-band-resonator-bypass-mode", "mute-fx-in"};
    if (!expect(parse_wasapi_live_host_options(
                    resonator_bypass_args, options, error) &&
                    !options.four_band_resonator_enabled &&
                    options.four_band_resonator.bypass_mode ==
                        tabletfx::FourBandResonatorBypassMode::Mute &&
                    !parse_wasapi_live_host_options(
                        resonator_bypass_wrong_effect, options, error) &&
                    !parse_wasapi_live_host_options(
                        resonator_bypass_invalid, options, error),
                "parse project-authored Four-band Resonator bypass and reject invalid use")) return false;

    constexpr std::array<std::string_view, 2U> resonator_without_effect{
        "--four-band-resonator-balance-percent", "25"};
    if (!expect(!parse_wasapi_live_host_options(
                    resonator_without_effect, options, error) &&
                    error.find("require --effect four-band-resonator") !=
                        std::string::npos,
                "require Four-band Resonator selection for Mix-page controls")) return false;

    constexpr std::array<std::string_view, 4U> resonator_bad_level{
        "--effect", "four-band-resonator",
        "--four-band-resonator-output-level-db", "12.1"};
    if (!expect(!parse_wasapi_live_host_options(
                    resonator_bad_level, options, error),
                "reject Four-band Resonator output Level above +12 dB")) return false;

    constexpr std::array<std::string_view, 4U> resonator_bad_switch{
        "--effect", "four-band-resonator",
        "--four-band-resonator-global-mix", "sometimes"};
    if (!expect(!parse_wasapi_live_host_options(
                    resonator_bad_switch, options, error),
                "reject invalid Four-band Resonator Global Mix switch")) return false;

    constexpr std::array<std::string_view, 1U> unknown_args{"--unknown"};
    return expect(!parse_wasapi_live_host_options(unknown_args, options, error),
                  "reject unsupported Windows host options");
}

bool measure_output_eq_callback_budget() {
    using tabletfx::XR1GlobalEQParameters;
    using tabletfx::XR1GlobalEQType;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    XR1GlobalEQParameters parameters;
    parameters.bypass = false;
    for (std::size_t band = 0U; band < parameters.bands.size(); ++band) {
        parameters.bands[band].bypass = false;
        parameters.bands[band].type = XR1GlobalEQType::Peak;
        parameters.bands[band].gain_db = band % 2U == 0U ? 2.0F : -2.0F;
    }

    WasapiLiveEffectProcessor bypassed;
    WasapiLiveEffectProcessor active;
    if (!active.configure_global_output_eq(parameters)) return false;
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!bypassed.configure_runtime(runtime) ||
        !active.configure_runtime(runtime)) return false;
    const std::size_t eq_memory_bytes =
        active.global_output_eq_memory_bytes();
    if (eq_memory_bytes == 0U) return false;

    std::array<float, 256U> input{};
    std::array<float, 256U> bypassed_output{};
    std::array<float, 256U> active_output{};
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        const float phase = 6.28318530717958647692F *
                            static_cast<float>(frame) / 128.0F;
        input[frame * 2U] = 0.1F * std::sin(phase * 2.0F);
        input[frame * 2U + 1U] = 0.1F * std::sin(phase * 5.0F);
    }

    for (std::size_t call = 0U; call < 512U; ++call) {
        WasapiLiveEffectProcessor::process_callback(
            &bypassed, input.data(), 2U, bypassed_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &active, input.data(), 2U, active_output.data(), 2U, 128U);
    }

    constexpr std::size_t kBatchCount = 64U;
    constexpr std::size_t kCallsPerBatch = 128U;
    std::array<double, kBatchCount> bypassed_callback_us{};
    std::array<double, kBatchCount> active_callback_us{};
    std::array<double, kBatchCount> incremental_callback_us{};
    const auto measure_batch = [&](WasapiLiveEffectProcessor& processor,
                                   std::array<float, 256U>& output) {
        const auto start = std::chrono::steady_clock::now();
        for (std::size_t call = 0U; call < kCallsPerBatch; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        const auto elapsed = std::chrono::steady_clock::now() - start;
        return std::chrono::duration<double, std::micro>(elapsed).count() /
               static_cast<double>(kCallsPerBatch);
    };
    for (std::size_t batch = 0U; batch < kBatchCount; ++batch) {
        if ((batch % 2U) == 0U) {
            bypassed_callback_us[batch] =
                measure_batch(bypassed, bypassed_output);
            active_callback_us[batch] = measure_batch(active, active_output);
        } else {
            active_callback_us[batch] = measure_batch(active, active_output);
            bypassed_callback_us[batch] =
                measure_batch(bypassed, bypassed_output);
        }
        incremental_callback_us[batch] =
            active_callback_us[batch] - bypassed_callback_us[batch];
    }
    std::sort(bypassed_callback_us.begin(), bypassed_callback_us.end());
    std::sort(active_callback_us.begin(), active_callback_us.end());
    std::sort(incremental_callback_us.begin(), incremental_callback_us.end());
    const double deadline_us =
        static_cast<double>(runtime.max_block_frames) * 1000000.0 /
        static_cast<double>(runtime.sample_rate_hz);
    const double p50_bypassed_us = bypassed_callback_us[kBatchCount / 2U];
    const double p95_bypassed_us = bypassed_callback_us[
        (kBatchCount * 95U + 99U) / 100U - 1U];
    const double p50_active_us = active_callback_us[kBatchCount / 2U];
    const double p95_active_us = active_callback_us[
        (kBatchCount * 95U + 99U) / 100U - 1U];
    const double p50_incremental_us = incremental_callback_us[kBatchCount / 2U];
    const double p95_incremental_us = incremental_callback_us[
        (kBatchCount * 95U + 99U) / 100U - 1U];
    std::printf(
        "WASAPI_LIVE_OUTPUT_EQ_BENCH frames=%u sample_rate=%u deadline_us=%.3f "
        "processor_object_bytes=%zu eq_memory_bytes=%zu "
        "bypassed_batchavg_p50_p95_us=%.3f/%.3f "
        "active_batchavg_p50_p95_us=%.3f/%.3f "
        "increment_batchavg_p50_p95_us=%.3f/%.3f active_p95_pct=%.4f "
        "increment_p95_pct=%.4f\n",
        runtime.max_block_frames, runtime.sample_rate_hz, deadline_us,
        sizeof(active), eq_memory_bytes, p50_bypassed_us, p95_bypassed_us,
        p50_active_us, p95_active_us, p50_incremental_us,
        p95_incremental_us, 100.0 * p95_active_us / deadline_us,
        100.0 * p95_incremental_us / deadline_us);
    return !bypassed.callback_failed() && !active.callback_failed();
}

bool test_standard_delay_option_parser() {
    using tabletfx::DelayDivision;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(!options.standard_delay.tempo_sync &&
                    options.standard_delay.delay_time_ms == 350.0F &&
                    options.standard_delay.tempo_bpm == 120.0F &&
                    options.standard_delay.tap_division == DelayDivision::quarter &&
                    options.standard_delay.stereo_wet_width_percent == 100.0F &&
                    !options.standard_delay.repeat_filters_enabled &&
                    options.standard_delay.repeat_low_cut_hz == 120.0F &&
                    options.standard_delay.repeat_high_cut_hz == 6000.0F,
                "standard Delay starts in free time with repeat filters off and safe project reference values")) return false;
    constexpr std::array<std::string_view, 8U> tempo_args{
        "--effect", "delay", "--delay-tempo-sync", "on",
        "--delay-tempo-bpm", "92", "--delay-tap-division", "eighth"};
    constexpr std::array<std::string_view, 4U> wet_width_min{
        "--effect", "delay", "--delay-stereo-wet-width-percent", "0"};
    constexpr std::array<std::string_view, 4U> wet_width_max{
        "--effect", "delay", "--delay-stereo-wet-width-percent", "200"};
    constexpr std::array<std::string_view, 4U> wet_width_below_min{
        "--effect", "delay", "--delay-stereo-wet-width-percent", "-0.01"};
    constexpr std::array<std::string_view, 4U> wet_width_above_max{
        "--effect", "delay", "--delay-stereo-wet-width-percent", "200.01"};
    constexpr std::array<std::string_view, 4U> wet_width_wrong_effect{
        "--effect", "peak-limiter", "--delay-stereo-wet-width-percent", "50"};
    constexpr std::array<std::string_view, 4U> invalid_bpm{
        "--effect", "delay", "--delay-tempo-bpm", "301"};
    constexpr std::array<std::string_view, 4U> maximum_delay_args{
        "--effect", "delay", "--delay-time-ms", "16000"};
    constexpr std::array<std::string_view, 4U> minimum_delay_args{
        "--effect", "delay", "--delay-time-ms", "1"};
    constexpr std::array<std::string_view, 4U> invalid_short_delay_args{
        "--effect", "delay", "--delay-time-ms", "0"};
    constexpr std::array<std::string_view, 4U> invalid_long_delay_args{
        "--effect", "delay", "--delay-time-ms", "16001"};
    constexpr std::array<std::string_view, 4U> wrong_delay_effect{
        "--effect", "peak-limiter", "--delay-time-ms", "16000"};
    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--delay-tap-division", "eighth"};
    constexpr std::array<std::string_view, 8U> repeat_filter_args{
        "--effect", "delay", "--delay-repeat-filters", "on",
        "--delay-low-cut-hz", "850", "--delay-high-cut-hz", "4200"};
    constexpr std::array<std::string_view, 4U> invalid_low_cut{
        "--effect", "delay", "--delay-low-cut-hz", "19"};
    constexpr std::array<std::string_view, 4U> invalid_low_cut_max{
        "--effect", "delay", "--delay-low-cut-hz", "1001"};
    constexpr std::array<std::string_view, 4U> invalid_high_cut{
        "--effect", "delay", "--delay-high-cut-hz", "1000"};
    constexpr std::array<std::string_view, 4U> invalid_high_cut_min{
        "--effect", "delay", "--delay-high-cut-hz", "1999"};
    constexpr std::array<std::string_view, 4U> invalid_high_cut_max{
        "--effect", "delay", "--delay-high-cut-hz", "20001"};
    constexpr std::array<std::string_view, 4U> low_cut_min_bound{
        "--effect", "delay", "--delay-low-cut-hz", "20"};
    constexpr std::array<std::string_view, 4U> low_cut_max_bound{
        "--effect", "delay", "--delay-low-cut-hz", "1000"};
    constexpr std::array<std::string_view, 4U> high_cut_min_bound{
        "--effect", "delay", "--delay-high-cut-hz", "2000"};
    constexpr std::array<std::string_view, 4U> high_cut_max_bound{
        "--effect", "delay", "--delay-high-cut-hz", "20000"};
    constexpr std::array<std::string_view, 4U> wrong_filter_effect{
        "--effect", "peak-limiter", "--delay-repeat-filters", "on"};
    return expect(parse_wasapi_live_host_options(maximum_delay_args, options, error) &&
                      options.standard_delay.delay_time_ms == 16000.0F &&
                      parse_wasapi_live_host_options(minimum_delay_args, options, error) &&
                      options.standard_delay.delay_time_ms == 1.0F &&
                      !parse_wasapi_live_host_options(invalid_short_delay_args, options, error) &&
                      !parse_wasapi_live_host_options(invalid_long_delay_args, options, error) &&
                      !parse_wasapi_live_host_options(wrong_delay_effect, options, error) &&
                      parse_wasapi_live_host_options(wet_width_min, options, error) &&
                      options.standard_delay.stereo_wet_width_percent == 0.0F &&
                      parse_wasapi_live_host_options(wet_width_max, options, error) &&
                      options.standard_delay.stereo_wet_width_percent == 200.0F &&
                      !parse_wasapi_live_host_options(wet_width_below_min, options, error) &&
                      !parse_wasapi_live_host_options(wet_width_above_max, options, error) &&
                      !parse_wasapi_live_host_options(wet_width_wrong_effect, options, error) &&
                      parse_wasapi_live_host_options(tempo_args, options, error) &&
                      options.selected_effect == WasapiLiveEffectId::delay &&
                      options.standard_delay.tempo_sync &&
                      options.standard_delay.tempo_bpm == 92.0F &&
                      options.standard_delay.tap_division == DelayDivision::eighth &&
                      parse_wasapi_live_host_options(repeat_filter_args, options, error) &&
                      options.standard_delay.repeat_filters_enabled &&
                      options.standard_delay.repeat_low_cut_hz == 850.0F &&
                      options.standard_delay.repeat_high_cut_hz == 4200.0F &&
                      !parse_wasapi_live_host_options(invalid_bpm, options, error) &&
                      !parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      !parse_wasapi_live_host_options(invalid_low_cut, options, error) &&
                      !parse_wasapi_live_host_options(invalid_low_cut_max, options, error) &&
                      !parse_wasapi_live_host_options(invalid_high_cut, options, error) &&
                      !parse_wasapi_live_host_options(invalid_high_cut_min, options, error) &&
                      !parse_wasapi_live_host_options(invalid_high_cut_max, options, error) &&
                      parse_wasapi_live_host_options(low_cut_min_bound, options, error) &&
                      options.standard_delay.repeat_low_cut_hz == 20.0F &&
                      parse_wasapi_live_host_options(low_cut_max_bound, options, error) &&
                      options.standard_delay.repeat_low_cut_hz == 1000.0F &&
                      parse_wasapi_live_host_options(high_cut_min_bound, options, error) &&
                      options.standard_delay.repeat_high_cut_hz == 2000.0F &&
                      parse_wasapi_live_host_options(high_cut_max_bound, options, error) &&
                      options.standard_delay.repeat_high_cut_hz == 20000.0F &&
                      !parse_wasapi_live_host_options(wrong_filter_effect, options, error),
                  "parse and validate standard Delay tempo, wet-width, and repeat-filter startup options");
}

bool test_standard_delay_repeat_filter_callback() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    tabletfx::audio::WasapiStandardDelayConfig filtered_config;
    filtered_config.repeat_filters_enabled = true;
    filtered_config.repeat_low_cut_hz = 120.0F;
    filtered_config.repeat_high_cut_hz = 2000.0F;
    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::delay);
    WasapiLiveEffectProcessor filtered(
        WasapiLiveEffectId::delay,
        {}, // Mono guitar synth
        {}, // Guitar graphic EQ
        {}, // Greer Lightspeed
        {}, // Gate expander
        {}, // Adaptive noise reducer
        {}, // Fractal Chromatic Pitch
        {}, // Five-band Parametric EQ
        {}, // Manual Through-Zero Flanger
        {}, // Prime Drum Machine
        {}, // Plate Reverb
        {}, // Four-band Resonator
        {}, // Multi-Delay
        {}, // Room Reverb
        {}, // Plex Delay
        true, // Four-band Resonator enabled
        {}, // Rhythm Tap Delay
        {}, // Chorus
        filtered_config);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(baseline.supported() && filtered.supported() &&
                    baseline.configure_runtime(runtime) &&
                    filtered.configure_runtime(runtime),
                "prepare standard Delay and repeat-filter Windows host processors")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> baseline_output{};
    std::array<float, 256U> filtered_output{};
    double dry_difference_energy = 0.0;
    double repeat_difference_energy = 0.0;
    constexpr std::size_t kCallbacks = 240U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float phase = 6.28318530717958647692F *
                8000.0F * static_cast<float>(absolute_frame) / 48000.0F;
            const float sample = 0.2F * std::sin(phase);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &filtered, input.data(), 2U, filtered_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < baseline_output.size(); ++sample) {
            if (!std::isfinite(baseline_output[sample]) ||
                !std::isfinite(filtered_output[sample])) {
                return expect(false, "standard Delay repeat-filter output remains finite");
            }
            const double delta = static_cast<double>(filtered_output[sample]) -
                                 baseline_output[sample];
            if (callback < 110U) {
                dry_difference_energy += delta * delta;
            } else {
                repeat_difference_energy += delta * delta;
            }
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(dry_difference_energy < 1.0e-10 &&
                      repeat_difference_energy > 1.0e-5 &&
                      allocations_before == allocations_after &&
                      baseline.ready() && filtered.ready() &&
                      !baseline.callback_failed() && !filtered.callback_failed(),
                  "standard Delay repeat cuts preserve dry input and filter delayed repeats without callback allocation");
}

bool test_standard_delay_stereo_wet_width_callback() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    tabletfx::audio::WasapiStandardDelayConfig width_config;
    width_config.delay_time_ms = 1.0F;
    width_config.stereo_wet_width_percent = 0.0F;
    WasapiLiveEffectProcessor processor(
        WasapiLiveEffectId::delay,
        {}, // Mono guitar synth
        {}, // Guitar graphic EQ
        {}, // Greer Lightspeed
        {}, // Gate expander
        {}, // Adaptive noise reducer
        {}, // Fractal Chromatic Pitch
        {}, // Five-band Parametric EQ
        {}, // Manual Through-Zero Flanger
        {}, // Prime Drum Machine
        {}, // Plate Reverb
        {}, // Four-band Resonator
        {}, // Multi-Delay
        {}, // Room Reverb
        {}, // Plex Delay
        true, // Four-band Resonator enabled
        {}, // Rhythm Tap Delay
        {}, // Chorus
        width_config);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(processor.supported() && processor.configure_runtime(runtime),
                "prepare stereo Standard Delay with zero wet width")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 4U; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
    }
    input[0] = 1.0F;
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, 128U);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);

    return expect(std::fabs(output[0] - 0.75F) < 1.0e-5F &&
                      output[1] == 0.0F &&
                      std::fabs(output[96] - 0.125F) < 1.0e-5F &&
                      std::fabs(output[97] - 0.125F) < 1.0e-5F &&
                      allocations_before == allocations_after &&
                      processor.ready() && !processor.callback_failed(),
                  "zero wet width centers the delayed stereo echo without changing dry input or allocating in the callback");
}

bool test_standard_delay_sixteen_second_windows_configuration() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    tabletfx::audio::WasapiStandardDelayConfig config;
    config.delay_time_ms = tabletfx::standard_delay_maximum_ms;
    WasapiLiveEffectProcessor processor(
        WasapiLiveEffectId::delay,
        {}, // Mono guitar synth
        {}, // Guitar graphic EQ
        {}, // Greer Lightspeed
        {}, // Gate/Expander
        {}, // Adaptive Noise Reducer
        {}, // Fractal Chromatic Pitch
        {}, // Five-band Parametric EQ
        {}, // Manual Through-Zero Flanger
        {}, // Prime Drum Machine
        {}, // Plate Reverb
        {}, // Four-band Resonator
        {}, // Multi-Delay
        {}, // Room Reverb
        {}, // Plex Delay
        true, // Four-band Resonator enabled
        {}, // Rhythm Tap Delay
        {}, // Chorus
        config);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    const std::size_t expected_memory = sizeof(tabletfx::Delay) +
        (768000U + 1U) * 2U * sizeof(float);
    if (!expect(processor.supported() && processor.configure_runtime(runtime) &&
                    std::fabs(processor.standard_delay_time_ms() - 16000.0F) <
                        0.1F &&
                    processor.standard_delay_memory_bytes() == expected_memory,
                "Windows Standard Delay prepares the exact 16-second stereo ring")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    input.fill(0.25F);
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, 128U);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    return expect(std::fabs(output.front() - 0.1875F) < 1.0e-4F &&
                      before == after && !processor.callback_failed(),
                  "Windows Standard Delay keeps an immediate dry path and allocates nothing in its callback");
}

bool test_tap_tempo_estimator() {
    using tabletfx::audio::TapTempoEstimator;
    using tabletfx::audio::TapTempoResult;

    TapTempoEstimator estimator;
    unsigned bpm = 0U;
    if (!expect(estimator.tap(1000U, bpm) == TapTempoResult::first_tap &&
                    estimator.tap(1500U, bpm) == TapTempoResult::accepted &&
                    bpm == 120U &&
                    estimator.tap(2100U, bpm) == TapTempoResult::accepted &&
                    bpm == 109U &&
                    estimator.tap(2600U, bpm) == TapTempoResult::accepted &&
                    bpm == 120U &&
                    estimator.tap(3200U, bpm) == TapTempoResult::accepted &&
                    bpm == 109U &&
                    estimator.tap(3700U, bpm) == TapTempoResult::accepted &&
                    bpm == 109U,
                "tap tempo uses the rolling median of up to four intervals")) return false;
    estimator.reset();
    if (!expect(estimator.tap(0U, bpm) == TapTempoResult::first_tap &&
                    estimator.tap(200U, bpm) == TapTempoResult::accepted &&
                    bpm == 300U,
                "tap tempo accepts its 300 BPM boundary")) return false;
    estimator.reset();
    if (!expect(estimator.tap(0U, bpm) == TapTempoResult::first_tap &&
                    estimator.tap(3000U, bpm) == TapTempoResult::accepted &&
                    bpm == 20U,
                "tap tempo accepts its 20 BPM boundary")) return false;
    estimator.reset();
    if (!expect(estimator.tap(1000U, bpm) == TapTempoResult::first_tap &&
                    estimator.tap(1199U, bpm) == TapTempoResult::too_fast &&
                    estimator.tap(1699U, bpm) == TapTempoResult::accepted &&
                    bpm == 120U,
                "invalid fast taps clear the rolling estimate")) return false;
    estimator.reset();
    return expect(estimator.tap(1000U, bpm) == TapTempoResult::first_tap &&
                      estimator.tap(4001U, bpm) == TapTempoResult::too_slow &&
                      estimator.tap(4501U, bpm) == TapTempoResult::accepted &&
                      bpm == 120U,
                  "stale taps restart the estimate");
}

bool test_standard_delay_live_tap_tempo() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::delay);
    WasapiLiveEffectProcessor tapped(WasapiLiveEffectId::delay);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(baseline.supported() && tapped.supported() &&
                    baseline.configure_runtime(runtime) &&
                    tapped.configure_runtime(runtime) &&
                    !tapped.set_delay_tap_tempo_bpm(19.0F) &&
                    tapped.set_project_tap_tempo_bpm(120.0F),
                "prepare standard Delay and queue a shared Project Tempo")) return false;

    std::array<float, 256U> input{};
    std::array<float, 256U> baseline_output{};
    std::array<float, 256U> tapped_output{};
    input[0] = 0.5F;
    input[1] = 0.5F;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
    WasapiLiveEffectProcessor::process_callback(
        &tapped, input.data(), 2U, tapped_output.data(), 2U, 128U);
    input.fill(0.0F);
    double difference_energy = 0.0;
    for (std::size_t callback = 0U; callback < 220U; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &tapped, input.data(), 2U, tapped_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < tapped_output.size(); ++sample) {
            if (!std::isfinite(tapped_output[sample]) ||
                !std::isfinite(baseline_output[sample])) {
                return expect(false, "standard Delay tap output remains finite");
            }
            const double delta = static_cast<double>(tapped_output[sample]) -
                                 baseline_output[sample];
            difference_energy += delta * delta;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(difference_energy > 1.0e-5 &&
                      allocations_before == allocations_after &&
                      !tapped.callback_failed(),
                  "Windows tap tempo retargets standard Delay without callback allocation");
}

bool test_multi_delay_live_callback() {
    using tabletfx::MultiDelayParameters;
    using tabletfx::MultiDelayTopology;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    MultiDelayParameters baseline_parameters;
    baseline_parameters.topology = MultiDelayTopology::quad_tap;
    baseline_parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    baseline_parameters.pan = {0.5F, 0.5F, 0.5F, 0.5F};
    baseline_parameters.low_cut_hz = 700.0F;
    baseline_parameters.high_cut_hz = 3000.0F;
    baseline_parameters.mix = 1.0F;
    MultiDelayParameters steep_low_parameters = baseline_parameters;
    steep_low_parameters.low_cut_slope_db_per_octave = 36U;
    MultiDelayParameters steep_high_parameters = baseline_parameters;
    steep_high_parameters.high_cut_slope_db_per_octave = 36U;
    MultiDelayParameters full_diffusor_parameters = baseline_parameters;
    full_diffusor_parameters.topology = MultiDelayTopology::quad_diffusor;
    full_diffusor_parameters.time_ms.fill(2000.0F);

    WasapiLiveEffectProcessor baseline(
        WasapiLiveEffectId::multi_delay, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, baseline_parameters);
    WasapiLiveEffectProcessor steep_low(
        WasapiLiveEffectId::multi_delay, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, steep_low_parameters);
    WasapiLiveEffectProcessor steep_high(
        WasapiLiveEffectId::multi_delay, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, steep_high_parameters);
    WasapiLiveEffectProcessor full_diffusor(
        WasapiLiveEffectId::multi_delay, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, full_diffusor_parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(baseline.supported() && steep_low.supported() &&
                    steep_high.supported() && full_diffusor.supported() &&
                    baseline.configure_runtime(runtime) &&
                    steep_low.configure_runtime(runtime) &&
                    steep_high.configure_runtime(runtime) &&
                    full_diffusor.configure_runtime(runtime),
                "prepare Windows Multi-Delay processors at 48 kHz stereo")) {
        return false;
    }

    tabletfx::MultiDelay expected_full_diffusor(
        48000.0F, 2000.0F, full_diffusor_parameters);
    if (!expect(full_diffusor.ready() &&
                    full_diffusor.multi_delay_memory_bytes() ==
                        expected_full_diffusor.memory_bytes() &&
                    full_diffusor.multi_delay_memory_bytes() >= 1'500'000U,
                "Windows Multi-Delay live host reserves four full two-second Diffusor lines")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> baseline_output{};
    std::array<float, 256U> steep_low_output{};
    std::array<float, 256U> steep_high_output{};
    double low_slope_difference_energy = 0.0;
    double high_slope_difference_energy = 0.0;
    constexpr std::size_t kCallbacks = 96U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float phase = 6.28318530717958647692F *
                static_cast<float>(absolute_frame) / 48000.0F;
            const float sample = 0.24F * std::sin(phase * 220.0F) +
                                 0.17F * std::sin(phase * 1100.0F) +
                                 0.12F * std::sin(phase * 7200.0F) +
                                 0.08F * std::sin(phase * 13000.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &steep_low, input.data(), 2U, steep_low_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &steep_high, input.data(), 2U, steep_high_output.data(), 2U, 128U);
        if (callback >= 8U) {
            for (std::size_t sample = 0U; sample < baseline_output.size();
                 ++sample) {
                if (!std::isfinite(baseline_output[sample]) ||
                    !std::isfinite(steep_low_output[sample]) ||
                    !std::isfinite(steep_high_output[sample])) {
                    return expect(false,
                                  "Windows Multi-Delay output remains finite");
                }
                const double low_delta =
                    static_cast<double>(steep_low_output[sample]) -
                    baseline_output[sample];
                const double high_delta =
                    static_cast<double>(steep_high_output[sample]) -
                    baseline_output[sample];
                low_slope_difference_energy += low_delta * low_delta;
                high_slope_difference_energy += high_delta * high_delta;
            }
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::array<float, 256U> diffusor_input{};
    std::array<float, 256U> diffusor_output{};
    diffusor_input.fill(0.25F);
    const std::size_t diffusor_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &full_diffusor, diffusor_input.data(), 2U,
        diffusor_output.data(), 2U, 128U);
    const std::size_t diffusor_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const bool diffusor_output_finite = std::all_of(
        diffusor_output.begin(), diffusor_output.end(), [](float sample) {
            return std::isfinite(sample);
        });
    MultiDelayParameters echo_drive_parameters = baseline_parameters;
    echo_drive_parameters.time_ms = {1.0F, 2.0F, 3.0F, 4.0F};
    echo_drive_parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    echo_drive_parameters.low_cut_hz = 0.0F;
    echo_drive_parameters.high_cut_hz = 20000.0F;
    echo_drive_parameters.mix = 1.0F;
    echo_drive_parameters.echo_drive_db = 24.0F;
    MultiDelayParameters echo_drive_on_parameters = echo_drive_parameters;
    echo_drive_on_parameters.echo_drive_enabled = true;
    WasapiLiveEffectProcessor echo_drive_off(
        WasapiLiveEffectId::multi_delay, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, echo_drive_parameters);
    WasapiLiveEffectProcessor echo_drive_on(
        WasapiLiveEffectId::multi_delay, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, echo_drive_on_parameters);
    if (!expect(echo_drive_off.configure_runtime(runtime) &&
                    echo_drive_on.configure_runtime(runtime),
                "prepare Windows Echo Drive on/off at 48 kHz stereo")) {
        return false;
    }
    std::array<float, 256U> drive_input{};
    std::array<float, 256U> drive_off_output{};
    std::array<float, 256U> drive_on_output{};
    double drive_difference_energy = 0.0;
    std::size_t drive_measured_samples = 0U;
    const std::size_t drive_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 96U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float sample = 0.45F * std::sin(
                6.28318530717958647692F * 440.0F *
                static_cast<float>(absolute_frame) / 48000.0F);
            drive_input[frame * 2U] = sample;
            drive_input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &echo_drive_off, drive_input.data(), 2U,
            drive_off_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &echo_drive_on, drive_input.data(), 2U,
            drive_on_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < drive_on_output.size(); ++sample) {
            if (!std::isfinite(drive_off_output[sample]) ||
                !std::isfinite(drive_on_output[sample])) {
                return expect(false, "Windows Echo Drive output remains finite");
            }
            if (callback >= 8U) {
                const double delta =
                    static_cast<double>(drive_on_output[sample]) -
                    drive_off_output[sample];
                drive_difference_energy += delta * delta;
                ++drive_measured_samples;
            }
        }
    }
    const std::size_t drive_allocations_after =
        allocation_count.load(std::memory_order_relaxed);

    MultiDelayParameters kill_dry_off_parameters = baseline_parameters;
    kill_dry_off_parameters.time_ms = {20.0F, 40.0F, 60.0F, 80.0F};
    kill_dry_off_parameters.feedback.fill(0.0F);
    kill_dry_off_parameters.cross_feedback.fill(0.0F);
    kill_dry_off_parameters.level = {1.0F, 0.0F, 0.0F, 0.0F};
    kill_dry_off_parameters.low_cut_hz = 0.0F;
    kill_dry_off_parameters.high_cut_hz = 20'000.0F;
    kill_dry_off_parameters.mix = 0.5F;
    MultiDelayParameters kill_dry_on_parameters = kill_dry_off_parameters;
    kill_dry_on_parameters.kill_dry = true;
    WasapiLiveEffectProcessor kill_dry_off(
        WasapiLiveEffectId::multi_delay, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, kill_dry_off_parameters);
    WasapiLiveEffectProcessor kill_dry_on(
        WasapiLiveEffectId::multi_delay, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, kill_dry_on_parameters);
    if (!expect(kill_dry_off.configure_runtime(runtime) &&
                    kill_dry_on.configure_runtime(runtime) &&
                    kill_dry_off.multi_delay_memory_bytes() ==
                        kill_dry_on.multi_delay_memory_bytes(),
                "prepare Windows Multi-Delay Kill Dry without added delay storage")) {
        return false;
    }
    std::array<float, 256U> kill_dry_input{};
    std::array<float, 256U> kill_dry_off_output{};
    std::array<float, 256U> kill_dry_on_output{};
    double kill_dry_off_pre_echo_energy = 0.0;
    double kill_dry_on_pre_echo_energy = 0.0;
    double kill_dry_wet_energy = 0.0;
    std::size_t kill_dry_pre_echo_samples = 0U;
    std::size_t kill_dry_wet_samples = 0U;
    const std::size_t kill_dry_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 32U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float sample = 0.4F * std::sin(
                6.28318530717958647692F * 440.0F *
                static_cast<float>(absolute_frame) / 48000.0F);
            kill_dry_input[frame * 2U] = sample;
            kill_dry_input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &kill_dry_off, kill_dry_input.data(), 2U,
            kill_dry_off_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &kill_dry_on, kill_dry_input.data(), 2U,
            kill_dry_on_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < kill_dry_on_output.size();
             ++sample) {
            if (!std::isfinite(kill_dry_off_output[sample]) ||
                !std::isfinite(kill_dry_on_output[sample])) {
                return expect(false, "Windows Kill Dry output remains finite");
            }
            if (callback < 7U) {
                const double off_sample = kill_dry_off_output[sample];
                const double on_sample = kill_dry_on_output[sample];
                kill_dry_off_pre_echo_energy += off_sample * off_sample;
                kill_dry_on_pre_echo_energy += on_sample * on_sample;
                ++kill_dry_pre_echo_samples;
            } else if (callback >= 10U) {
                const double wet_sample = kill_dry_on_output[sample];
                kill_dry_wet_energy += wet_sample * wet_sample;
                ++kill_dry_wet_samples;
            }
        }
    }
    const std::size_t kill_dry_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double kill_dry_off_pre_echo_rms = std::sqrt(
        kill_dry_off_pre_echo_energy /
        static_cast<double>(kill_dry_pre_echo_samples));
    const double kill_dry_on_pre_echo_rms = std::sqrt(
        kill_dry_on_pre_echo_energy /
        static_cast<double>(kill_dry_pre_echo_samples));
    const double kill_dry_wet_rms = std::sqrt(
        kill_dry_wet_energy / static_cast<double>(kill_dry_wet_samples));
    return expect(baseline.ready() && steep_low.ready() && steep_high.ready() &&
                      low_slope_difference_energy > 1.0e-5 &&
                      high_slope_difference_energy > 1.0e-5 &&
                      allocations_before == allocations_after &&
                      diffusor_output_finite &&
                      diffusor_allocations_before == diffusor_allocations_after &&
                      drive_difference_energy /
                              static_cast<double>(drive_measured_samples) > 1.0e-5 &&
                      drive_allocations_before == drive_allocations_after &&
                      echo_drive_off.ready() && echo_drive_on.ready() &&
                      !echo_drive_off.callback_failed() &&
                      !echo_drive_on.callback_failed() &&
                      kill_dry_off.ready() && kill_dry_on.ready() &&
                      kill_dry_off_pre_echo_rms > 0.05 &&
                      kill_dry_on_pre_echo_rms < 1.0e-8 &&
                      kill_dry_wet_rms > 1.0e-4 &&
                      kill_dry_allocations_before == kill_dry_allocations_after &&
                      !kill_dry_off.callback_failed() &&
                      !kill_dry_on.callback_failed() &&
                      !baseline.callback_failed() &&
                      !steep_low.callback_failed() &&
                      !steep_high.callback_failed() &&
                      !full_diffusor.callback_failed(),
                  "Windows Multi-Delay Echo Drive and Kill Dry remain finite, wet-audible, memory-stable, and allocation-free");
}

bool test_plex_delay_live_callback() {
    using tabletfx::PlexDelayParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    PlexDelayParameters baseline_parameters;
    baseline_parameters.active_lines = 1U;
    baseline_parameters.time_ms[0] = 8.0F;
    baseline_parameters.line_pan[0] = 0.0F;
    baseline_parameters.mix = 1.0F;
    baseline_parameters.diffusion = 0.0F;
    baseline_parameters.low_cut_hz = 0.0F;
    baseline_parameters.high_cut_hz = 20000.0F;
    PlexDelayParameters modulated_parameters = baseline_parameters;
    modulated_parameters.delay_lfo_enabled = true;
    modulated_parameters.delay_lfo_rate_hz = 5.0F;
    modulated_parameters.delay_lfo_depth_ms = 4.0F;

    WasapiLiveEffectProcessor baseline(
        WasapiLiveEffectId::plex_delay, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, {}, {}, baseline_parameters);
    WasapiLiveEffectProcessor modulated(
        WasapiLiveEffectId::plex_delay, {}, {}, {}, {}, {}, {}, {}, {}, {},
        {}, {}, {}, {}, modulated_parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(baseline.supported() && modulated.supported() &&
                    baseline.configure_runtime(runtime) &&
                    modulated.configure_runtime(runtime),
                "prepare Windows Plex Delay processors at 48 kHz stereo")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> baseline_output{};
    std::array<float, 256U> modulated_output{};
    double difference_energy = 0.0;
    constexpr std::size_t kCallbacks = 300U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float phase = 6.28318530717958647692F * 330.0F *
                static_cast<float>(absolute_frame) / 48000.0F;
            const float sample = 0.35F * std::sin(phase);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &modulated, input.data(), 2U, modulated_output.data(), 2U, 128U);
        if (callback >= 16U) {
            for (std::size_t sample = 0U; sample < baseline_output.size();
                 ++sample) {
                if (!std::isfinite(baseline_output[sample]) ||
                    !std::isfinite(modulated_output[sample])) {
                    return expect(false,
                                  "Windows Plex Delay output remains finite");
                }
                const double delta =
                    static_cast<double>(modulated_output[sample]) -
                    baseline_output[sample];
                difference_energy += delta * delta;
            }
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(baseline.ready() && modulated.ready() &&
                      difference_energy > 1.0e-5 &&
                      allocations_before == allocations_after &&
                      !baseline.callback_failed() &&
                      !modulated.callback_failed(),
                  "Windows Plex Delay LFO changes output without callback allocation");
}

bool test_plate_reverb_live_callback() {
    using tabletfx::PlateReverbParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    PlateReverbParameters neutral_parameters;
    neutral_parameters.low_tone_db = 0.0F;
    neutral_parameters.high_tone_db = 0.0F;
    PlateReverbParameters colored_parameters = neutral_parameters;
    colored_parameters.low_tone_db = -12.0F;
    colored_parameters.high_tone_db = 12.0F;
    PlateReverbParameters damped_parameters = neutral_parameters;
    damped_parameters.low_damp_db = -12.0F;

    WasapiLiveEffectProcessor default_plate(
        WasapiLiveEffectId::plate_reverb);
    WasapiLiveEffectProcessor neutral_plate(
        WasapiLiveEffectId::plate_reverb, {}, {}, {}, {}, {}, {}, {}, {}, {},
        neutral_parameters);
    WasapiLiveEffectProcessor colored_plate(
        WasapiLiveEffectId::plate_reverb, {}, {}, {}, {}, {}, {}, {}, {}, {},
        colored_parameters);
    WasapiLiveEffectProcessor damped_plate(
        WasapiLiveEffectId::plate_reverb, {}, {}, {}, {}, {}, {}, {}, {}, {},
        damped_parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(default_plate.supported() && neutral_plate.supported() &&
                    colored_plate.supported() && damped_plate.supported() &&
                    default_plate.configure_runtime(runtime) &&
                    neutral_plate.configure_runtime(runtime) &&
                    colored_plate.configure_runtime(runtime) &&
                    damped_plate.configure_runtime(runtime),
                "prepare Plate Reverb live processors at 48 kHz stereo")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> default_output{};
    std::array<float, 256U> neutral_output{};
    std::array<float, 256U> colored_output{};
    std::array<float, 256U> damped_output{};
    double neutral_difference_energy = 0.0;
    double tone_difference_energy = 0.0;
    double damp_difference_energy = 0.0;
    constexpr std::size_t kCallbacks = 192U;
    const auto allocations_before = allocation_count.load(
        std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float phase = 6.28318530717958647692F *
                static_cast<float>(absolute_frame) / 48000.0F;
            const float sample = 0.24F * std::sin(phase * 110.0F) +
                                 0.13F * std::sin(phase * 440.0F) +
                                 0.11F * std::sin(phase * 2000.0F) +
                                 0.10F * std::sin(phase * 7000.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }

        WasapiLiveEffectProcessor::process_callback(
            &default_plate, input.data(), 2U, default_output.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            &neutral_plate, input.data(), 2U, neutral_output.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            &colored_plate, input.data(), 2U, colored_output.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            &damped_plate, input.data(), 2U, damped_output.data(), 2U,
            128U);

        if (callback >= 24U) {
            for (std::size_t sample = 0U; sample < default_output.size();
                 ++sample) {
                if (!std::isfinite(default_output[sample]) ||
                    !std::isfinite(neutral_output[sample]) ||
                    !std::isfinite(colored_output[sample]) ||
                    !std::isfinite(damped_output[sample])) {
                    return expect(false,
                                  "Plate Reverb live output remains finite");
                }
                const double neutral_delta =
                    static_cast<double>(neutral_output[sample]) -
                    default_output[sample];
                const double tone_delta =
                    static_cast<double>(colored_output[sample]) -
                    default_output[sample];
                const double damp_delta =
                    static_cast<double>(damped_output[sample]) -
                    default_output[sample];
                neutral_difference_energy += neutral_delta * neutral_delta;
                tone_difference_energy += tone_delta * tone_delta;
                damp_difference_energy += damp_delta * damp_delta;
            }
        }
    }
    const auto allocations_after = allocation_count.load(
        std::memory_order_relaxed);
    return expect(default_plate.ready() && neutral_plate.ready() &&
                      colored_plate.ready() &&
                      neutral_difference_energy == 0.0 &&
                      tone_difference_energy > 1.0e-5 &&
                      damp_difference_energy > 1.0e-5 &&
                      allocations_before == allocations_after &&
                      !default_plate.callback_failed() &&
                      !neutral_plate.callback_failed() &&
                      !colored_plate.callback_failed() &&
                      !damped_plate.callback_failed(),
                  "neutral Plate Reverb is output-identical; Low Damp and tone controls are audible without callback allocation");
}

bool test_room_reverb_live_callback() {
    using tabletfx::RoomReverbParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    constexpr std::array<std::string_view, 2U> default_args{
        "--effect", "room-reverb"};
    constexpr std::array<std::string_view, 4U> explicit_default_args{
        "--effect", "room-reverb",
        "--room-reverb-diffuse-percent", "68"};
    constexpr std::array<std::string_view, 4U> no_diffusion_args{
        "--effect", "room-reverb",
        "--room-reverb-diffuse-percent", "0"};
    constexpr std::array<std::string_view, 4U> maximum_diffusion_args{
        "--effect", "room-reverb",
        "--room-reverb-diffuse-percent", "90"};
    constexpr std::array<std::string_view, 6U> room_reverb_eq_args{
        "--effect", "room-reverb",
        "--room-reverb-low-eq-db", "-12",
        "--room-reverb-high-eq-db", "12"};
    constexpr std::array<std::string_view, 10U> room_reverb_frequency_decay_args{
        "--effect", "room-reverb",
        "--room-reverb-frequency-decay", "on",
        "--room-reverb-crossover-hz", "500",
        "--room-reverb-low-freq-time-seconds", "3",
        "--room-reverb-high-freq-time-seconds", "0.18"};
    constexpr std::array<std::string_view, 4U> room_reverb_dispersion_args{
        "--effect", "room-reverb", "--room-reverb-dispersion", "on"};

    WasapiLiveHostOptions default_options;
    WasapiLiveHostOptions explicit_default_options;
    WasapiLiveHostOptions no_diffusion_options;
    WasapiLiveHostOptions maximum_diffusion_options;
    WasapiLiveHostOptions room_reverb_eq_options;
    WasapiLiveHostOptions room_reverb_frequency_decay_options;
    WasapiLiveHostOptions room_reverb_dispersion_options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(
                    default_args, default_options, error) &&
                    parse_wasapi_live_host_options(
                        explicit_default_args, explicit_default_options, error) &&
                    parse_wasapi_live_host_options(
                        no_diffusion_args, no_diffusion_options, error) &&
                    parse_wasapi_live_host_options(
                        maximum_diffusion_args, maximum_diffusion_options, error) &&
                    parse_wasapi_live_host_options(
                        room_reverb_eq_args, room_reverb_eq_options, error) &&
                    parse_wasapi_live_host_options(
                        room_reverb_frequency_decay_args,
                        room_reverb_frequency_decay_options, error) &&
                    parse_wasapi_live_host_options(
                        room_reverb_dispersion_args,
                        room_reverb_dispersion_options, error),
                "parse default and endpoint Room Reverb live-host options")) {
        return false;
    }

    const auto prepare = [&](const WasapiLiveHostOptions& options) {
        auto processor = std::make_unique<WasapiLiveEffectProcessor>(
            options.selected_effect,
            options.mono_guitar_synth,
            options.guitar_graphic_eq,
            options.greer_lightspeed,
            options.gate_expander,
            options.adaptive_noise_reducer,
            options.fractal_chromatic_pitch,
            options.five_band_parametric_eq,
            options.manual_thru_zero_flanger,
            options.prime_drum_machine,
            options.plate_reverb,
            options.four_band_resonator,
            options.multi_delay,
            options.room_reverb);
        if (!processor->supported() ||
            !processor->configure_global_output_eq(options.output_eq) ||
            !processor->configure_runtime(runtime)) {
            return std::unique_ptr<WasapiLiveEffectProcessor>{};
        }
        return processor;
    };

    auto default_room = prepare(default_options);
    auto explicit_default_room = prepare(explicit_default_options);
    auto no_diffusion_room = prepare(no_diffusion_options);
    auto maximum_diffusion_room = prepare(maximum_diffusion_options);
    auto equalized_room = prepare(room_reverb_eq_options);
    auto frequency_decayed_room = prepare(room_reverb_frequency_decay_options);
    auto dispersed_room = prepare(room_reverb_dispersion_options);
    RoomReverbParameters dry_parameters = default_options.room_reverb;
    dry_parameters.mix = 0.0F;
    WasapiLiveHostOptions dry_options = default_options;
    dry_options.room_reverb = dry_parameters;
    auto dry_room = prepare(dry_options);

    if (!expect(default_room && explicit_default_room && no_diffusion_room &&
                    maximum_diffusion_room && dry_room && equalized_room &&
                    frequency_decayed_room && dispersed_room,
                "prepare Room Reverb variants before WASAPI callbacks")) {
        return false;
    }

    WasapiLiveEffectProcessor baseline;
    if (!expect(baseline.supported() &&
                    baseline.configure_global_output_eq(default_options.output_eq) &&
                    baseline.configure_runtime(runtime),
                "prepare the bypass-comparison WASAPI callback")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> baseline_output{};
    std::array<float, 256U> default_output{};
    std::array<float, 256U> explicit_default_output{};
    std::array<float, 256U> dry_output{};
    std::array<float, 256U> no_diffusion_output{};
    std::array<float, 256U> maximum_diffusion_output{};
    std::array<float, 256U> equalized_output{};
    std::array<float, 256U> frequency_decayed_output{};
    std::array<float, 256U> dispersed_output{};
    double wet_difference_energy = 0.0;
    double diffusion_difference_energy = 0.0;
    double eq_difference_energy = 0.0;
    double frequency_decay_difference_energy = 0.0;
    double dispersion_difference_energy = 0.0;
    double default_identity_difference = 0.0;
    constexpr std::size_t kCallbacks = 192U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float phase = 6.28318530717958647692F *
                static_cast<float>(absolute_frame) / 48000.0F;
            const float sample = 0.23F * std::sin(phase * 110.0F) +
                                 0.11F * std::sin(phase * 880.0F) +
                                 0.06F * std::sin(phase * 4400.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }

        WasapiLiveEffectProcessor::process_callback(
            &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            default_room.get(), input.data(), 2U, default_output.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            explicit_default_room.get(), input.data(), 2U,
            explicit_default_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            dry_room.get(), input.data(), 2U, dry_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            no_diffusion_room.get(), input.data(), 2U,
            no_diffusion_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            maximum_diffusion_room.get(), input.data(), 2U,
            maximum_diffusion_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            equalized_room.get(), input.data(), 2U, equalized_output.data(),
            2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            frequency_decayed_room.get(), input.data(), 2U,
            frequency_decayed_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            dispersed_room.get(), input.data(), 2U, dispersed_output.data(),
            2U, 128U);

        for (std::size_t sample = 0U; sample < default_output.size(); ++sample) {
            if (!std::isfinite(baseline_output[sample]) ||
                !std::isfinite(default_output[sample]) ||
                !std::isfinite(explicit_default_output[sample]) ||
                !std::isfinite(dry_output[sample]) ||
                !std::isfinite(no_diffusion_output[sample]) ||
                !std::isfinite(maximum_diffusion_output[sample]) ||
                !std::isfinite(equalized_output[sample]) ||
                !std::isfinite(frequency_decayed_output[sample]) ||
                !std::isfinite(dispersed_output[sample])) {
                return expect(false,
                              "Room Reverb WASAPI callback output remains finite");
            }
            if (callback >= 24U) {
                const double wet_delta =
                    static_cast<double>(default_output[sample]) -
                    static_cast<double>(dry_output[sample]);
                const double diffuse_delta =
                    static_cast<double>(maximum_diffusion_output[sample]) -
                    static_cast<double>(no_diffusion_output[sample]);
                const double identity_delta =
                    static_cast<double>(default_output[sample]) -
                    static_cast<double>(explicit_default_output[sample]);
                const double eq_delta =
                    static_cast<double>(equalized_output[sample]) -
                    static_cast<double>(default_output[sample]);
                const double frequency_decay_delta =
                    static_cast<double>(frequency_decayed_output[sample]) -
                    static_cast<double>(default_output[sample]);
                const double dispersion_delta =
                    static_cast<double>(dispersed_output[sample]) -
                    static_cast<double>(default_output[sample]);
                wet_difference_energy += wet_delta * wet_delta;
                diffusion_difference_energy += diffuse_delta * diffuse_delta;
                default_identity_difference += identity_delta * identity_delta;
                eq_difference_energy += eq_delta * eq_delta;
                frequency_decay_difference_energy +=
                    frequency_decay_delta * frequency_decay_delta;
                dispersion_difference_energy +=
                    dispersion_delta * dispersion_delta;
            }
        }
    }

    constexpr std::size_t kBatchCount = 48U;
    constexpr std::size_t kCallsPerBatch = 64U;
    std::array<double, kBatchCount> callback_batch_us{};
    for (std::size_t batch = 0U; batch < kBatchCount; ++batch) {
        const auto start = std::chrono::steady_clock::now();
        for (std::size_t call = 0U; call < kCallsPerBatch; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                default_room.get(), input.data(), 2U, default_output.data(),
                2U, 128U);
        }
        const auto elapsed = std::chrono::steady_clock::now() - start;
        callback_batch_us[batch] =
            std::chrono::duration<double, std::micro>(elapsed).count() /
            static_cast<double>(kCallsPerBatch);
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_batch_us.begin(), callback_batch_us.end());
    const double callback_deadline_us =
        static_cast<double>(runtime.max_block_frames) * 1000000.0 /
        static_cast<double>(runtime.sample_rate_hz);
    const double p50_percent =
        100.0 * callback_batch_us[kBatchCount / 2U] / callback_deadline_us;
    const double p95_percent =
        100.0 * callback_batch_us[(kBatchCount * 95U + 99U) / 100U - 1U] /
        callback_deadline_us;
    const double maximum_percent =
        100.0 * callback_batch_us.back() / callback_deadline_us;
    std::printf(
        "WASAPI_LIVE_ROOM_REVERB_BENCH frames=%u sample_rate=%u "
        "deadline_us=%.3f processor_object_bytes=%zu "
        "callback_batchavg_p50_p95_max_percent=%.4f/%.4f/%.4f\n",
        runtime.max_block_frames, runtime.sample_rate_hz,
        callback_deadline_us, sizeof(*default_room), p50_percent, p95_percent,
        maximum_percent);

    const bool callbacks_ok =
        default_room->ready() && explicit_default_room->ready() &&
        no_diffusion_room->ready() && maximum_diffusion_room->ready() &&
        dry_room->ready() && equalized_room->ready() &&
        frequency_decayed_room->ready() &&
        dispersed_room->ready() &&
        !baseline.callback_failed() &&
        !default_room->callback_failed() &&
        !explicit_default_room->callback_failed() &&
        !no_diffusion_room->callback_failed() &&
        !maximum_diffusion_room->callback_failed() &&
        !equalized_room->callback_failed() &&
        !frequency_decayed_room->callback_failed() &&
        !dispersed_room->callback_failed() &&
        !dry_room->callback_failed();
    return expect(callbacks_ok && wet_difference_energy > 1.0e-5 &&
                      diffusion_difference_energy > 1.0e-5 &&
                      eq_difference_energy > 1.0e-5 &&
                      frequency_decay_difference_energy > 1.0e-5 &&
                      dispersion_difference_energy > 1.0e-5 &&
                      default_identity_difference == 0.0 &&
                      allocations_before == allocations_after &&
                      p95_percent < 80.0 && maximum_percent < 100.0,
                  "Room Reverb preserves neutral defaults, varies with Diffuse, EQ, band decay, and dispersion, and fits the WASAPI callback budget without allocation");
}

bool test_hall_reverb_live_callback() {
    using tabletfx::HallReverbParameters;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    constexpr std::array<std::string_view, 2U> default_args{
        "--effect", "hall-reverb"};
    constexpr std::array<std::string_view, 4U> explicit_default_args{
        "--effect", "hall-reverb",
        "--hall-reverb-diffuse-percent", "72"};
    constexpr std::array<std::string_view, 4U> no_diffusion_args{
        "--effect", "hall-reverb",
        "--hall-reverb-diffuse-percent", "0"};
    constexpr std::array<std::string_view, 4U> maximum_diffusion_args{
        "--effect", "hall-reverb",
        "--hall-reverb-diffuse-percent", "90"};
    constexpr std::array<std::string_view, 4U> too_high_args{
        "--effect", "hall-reverb",
        "--hall-reverb-diffuse-percent", "90.1"};
    constexpr std::array<std::string_view, 4U> non_finite_args{
        "--effect", "hall-reverb",
        "--hall-reverb-diffuse-percent", "nan"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "plate-reverb",
        "--hall-reverb-diffuse-percent", "72"};
    constexpr std::array<std::string_view, 4U> hall_size_default_args{
        "--effect", "hall-reverb", "--hall-reverb-size-percent", "100"};
    constexpr std::array<std::string_view, 4U> hall_size_minimum_args{
        "--effect", "hall-reverb", "--hall-reverb-size-percent", "50"};
    constexpr std::array<std::string_view, 4U> hall_size_maximum_args{
        "--effect", "hall-reverb", "--hall-reverb-size-percent", "150"};
    constexpr std::array<std::string_view, 4U> hall_size_too_low_args{
        "--effect", "hall-reverb", "--hall-reverb-size-percent", "49.9"};
    constexpr std::array<std::string_view, 4U> hall_size_too_high_args{
        "--effect", "hall-reverb", "--hall-reverb-size-percent", "150.1"};
    constexpr std::array<std::string_view, 4U> hall_size_non_finite_args{
        "--effect", "hall-reverb", "--hall-reverb-size-percent", "nan"};
    constexpr std::array<std::string_view, 4U> hall_size_wrong_effect_args{
        "--effect", "plate-reverb", "--hall-reverb-size-percent", "100"};
    constexpr std::array<std::string_view, 4U> hall_low_eq_minimum_args{
        "--effect", "hall-reverb", "--hall-reverb-low-eq-db", "-12"};
    constexpr std::array<std::string_view, 4U> hall_low_eq_maximum_args{
        "--effect", "hall-reverb", "--hall-reverb-low-eq-db", "12"};
    constexpr std::array<std::string_view, 4U> hall_high_eq_minimum_args{
        "--effect", "hall-reverb", "--hall-reverb-high-eq-db", "-12"};
    constexpr std::array<std::string_view, 4U> hall_high_eq_maximum_args{
        "--effect", "hall-reverb", "--hall-reverb-high-eq-db", "12"};
    constexpr std::array<std::string_view, 4U> hall_low_eq_too_low_args{
        "--effect", "hall-reverb", "--hall-reverb-low-eq-db", "-12.1"};
    constexpr std::array<std::string_view, 4U> hall_high_eq_too_high_args{
        "--effect", "hall-reverb", "--hall-reverb-high-eq-db", "12.1"};
    constexpr std::array<std::string_view, 4U> hall_high_eq_non_finite_args{
        "--effect", "hall-reverb", "--hall-reverb-high-eq-db", "nan"};
    constexpr std::array<std::string_view, 4U> hall_low_eq_wrong_effect_args{
        "--effect", "plate-reverb", "--hall-reverb-low-eq-db", "6"};

    WasapiLiveHostOptions defaults;
    WasapiLiveHostOptions explicit_default;
    WasapiLiveHostOptions no_diffusion;
    WasapiLiveHostOptions maximum_diffusion;
    WasapiLiveHostOptions hall_size_default;
    WasapiLiveHostOptions hall_size_minimum;
    WasapiLiveHostOptions hall_size_maximum;
    WasapiLiveHostOptions hall_low_eq_minimum;
    WasapiLiveHostOptions hall_low_eq_maximum;
    WasapiLiveHostOptions hall_high_eq_minimum;
    WasapiLiveHostOptions hall_high_eq_maximum;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(default_args, defaults, error) &&
                    parse_wasapi_live_host_options(
                        explicit_default_args, explicit_default, error) &&
                    parse_wasapi_live_host_options(
                        no_diffusion_args, no_diffusion, error) &&
                    parse_wasapi_live_host_options(
                        maximum_diffusion_args, maximum_diffusion, error) &&
                    parse_wasapi_live_host_options(
                        hall_size_default_args, hall_size_default, error) &&
                    parse_wasapi_live_host_options(
                        hall_size_minimum_args, hall_size_minimum, error) &&
                    parse_wasapi_live_host_options(
                        hall_size_maximum_args, hall_size_maximum, error) &&
                    parse_wasapi_live_host_options(
                        hall_low_eq_minimum_args, hall_low_eq_minimum, error) &&
                    parse_wasapi_live_host_options(
                        hall_low_eq_maximum_args, hall_low_eq_maximum, error) &&
                    parse_wasapi_live_host_options(
                        hall_high_eq_minimum_args, hall_high_eq_minimum, error) &&
                    parse_wasapi_live_host_options(
                        hall_high_eq_maximum_args, hall_high_eq_maximum, error),
                "parse Hall Reverb defaults and bounded Diffuse/Size/EQ values")) {
        return false;
    }
    if (!expect(!parse_wasapi_live_host_options(too_high_args, defaults, error) &&
                    !parse_wasapi_live_host_options(
                        non_finite_args, defaults, error) &&
                    !parse_wasapi_live_host_options(
                        wrong_effect_args, defaults, error) &&
                    !parse_wasapi_live_host_options(
                        hall_size_too_low_args, defaults, error) &&
                    !parse_wasapi_live_host_options(
                        hall_size_too_high_args, defaults, error) &&
                    !parse_wasapi_live_host_options(
                        hall_size_non_finite_args, defaults, error) &&
                    !parse_wasapi_live_host_options(
                            hall_size_wrong_effect_args, defaults, error) &&
                        !parse_wasapi_live_host_options(
                            hall_low_eq_too_low_args, defaults, error) &&
                        !parse_wasapi_live_host_options(
                            hall_high_eq_too_high_args, defaults, error) &&
                        !parse_wasapi_live_host_options(
                            hall_high_eq_non_finite_args, defaults, error) &&
                        !parse_wasapi_live_host_options(
                            hall_low_eq_wrong_effect_args, defaults, error),
                "reject invalid Hall Diffuse/Size/EQ and unrelated-effect options")) {
        return false;
    }
    defaults.hall_reverb.mix = 0.75F;
    explicit_default.hall_reverb.mix = 0.75F;
    no_diffusion.hall_reverb.mix = 0.75F;
    maximum_diffusion.hall_reverb.mix = 0.75F;
    hall_size_default.hall_reverb.mix = 0.75F;
    hall_size_minimum.hall_reverb.mix = 0.75F;
    hall_size_maximum.hall_reverb.mix = 0.75F;
    hall_low_eq_minimum.hall_reverb.mix = 0.75F;
    hall_low_eq_maximum.hall_reverb.mix = 0.75F;
    hall_high_eq_minimum.hall_reverb.mix = 0.75F;
    hall_high_eq_maximum.hall_reverb.mix = 0.75F;

    const auto prepare = [&](const WasapiLiveHostOptions& options) {
        auto processor = std::make_unique<WasapiLiveEffectProcessor>(
            options.selected_effect, options.mono_guitar_synth,
            options.guitar_graphic_eq, options.greer_lightspeed,
            options.gate_expander, options.adaptive_noise_reducer,
            options.fractal_chromatic_pitch,
            options.five_band_parametric_eq,
            options.manual_thru_zero_flanger, options.prime_drum_machine,
            options.plate_reverb, options.four_band_resonator,
            options.multi_delay, options.room_reverb, options.plex_delay,
            options.four_band_resonator_enabled, options.rhythm_tap_delay,
            options.chorus, options.standard_delay, options.hall_reverb);
        if (!processor->supported() ||
            !processor->configure_global_output_eq(options.output_eq) ||
            !processor->configure_runtime(runtime)) {
            return std::unique_ptr<WasapiLiveEffectProcessor>{};
        }
        return processor;
    };
    auto default_hall = prepare(defaults);
    auto explicit_default_hall = prepare(explicit_default);
    auto shallow_hall = prepare(no_diffusion);
    auto dense_hall = prepare(maximum_diffusion);
    auto default_size_hall = prepare(hall_size_default);
    auto minimum_size_hall = prepare(hall_size_minimum);
    auto maximum_size_hall = prepare(hall_size_maximum);
    auto minimum_low_eq_hall = prepare(hall_low_eq_minimum);
    auto maximum_low_eq_hall = prepare(hall_low_eq_maximum);
    auto minimum_high_eq_hall = prepare(hall_high_eq_minimum);
    auto maximum_high_eq_hall = prepare(hall_high_eq_maximum);
    if (!expect(default_hall && explicit_default_hall && shallow_hall && dense_hall &&
                    default_size_hall && minimum_size_hall && maximum_size_hall &&
                    minimum_low_eq_hall && maximum_low_eq_hall &&
                    minimum_high_eq_hall && maximum_high_eq_hall,
                "prepare Hall Reverb variants for the WASAPI callback")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> default_output{};
    std::array<float, 256U> explicit_default_output{};
    std::array<float, 256U> shallow_output{};
    std::array<float, 256U> dense_output{};
    std::array<float, 256U> default_size_output{};
    std::array<float, 256U> minimum_size_output{};
    std::array<float, 256U> maximum_size_output{};
    std::array<float, 256U> minimum_low_eq_output{};
    std::array<float, 256U> maximum_low_eq_output{};
    std::array<float, 256U> minimum_high_eq_output{};
    std::array<float, 256U> maximum_high_eq_output{};
    double diffusion_difference_energy = 0.0;
    double size_difference_energy = 0.0;
    double low_eq_difference_energy = 0.0;
    double high_eq_difference_energy = 0.0;
    double default_identity_difference = 0.0;
    constexpr std::size_t callback_count = 192U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < callback_count; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float phase = 6.28318530717958647692F *
                static_cast<float>(absolute_frame) / 48000.0F;
            const float sample = 0.23F * std::sin(phase * 110.0F) +
                                 0.11F * std::sin(phase * 880.0F) +
                                 0.06F * std::sin(phase * 4400.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            default_hall.get(), input.data(), 2U, default_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            explicit_default_hall.get(), input.data(), 2U,
            explicit_default_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            shallow_hall.get(), input.data(), 2U, shallow_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            dense_hall.get(), input.data(), 2U, dense_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            default_size_hall.get(), input.data(), 2U,
            default_size_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            minimum_size_hall.get(), input.data(), 2U,
            minimum_size_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            maximum_size_hall.get(), input.data(), 2U,
            maximum_size_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            minimum_low_eq_hall.get(), input.data(), 2U,
            minimum_low_eq_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            maximum_low_eq_hall.get(), input.data(), 2U,
            maximum_low_eq_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            minimum_high_eq_hall.get(), input.data(), 2U,
            minimum_high_eq_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            maximum_high_eq_hall.get(), input.data(), 2U,
            maximum_high_eq_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < default_output.size(); ++sample) {
            if (!std::isfinite(default_output[sample]) ||
                !std::isfinite(explicit_default_output[sample]) ||
                !std::isfinite(shallow_output[sample]) ||
                !std::isfinite(dense_output[sample]) ||
                !std::isfinite(default_size_output[sample]) ||
                !std::isfinite(minimum_size_output[sample]) ||
                !std::isfinite(maximum_size_output[sample]) ||
                !std::isfinite(minimum_low_eq_output[sample]) ||
                !std::isfinite(maximum_low_eq_output[sample]) ||
                !std::isfinite(minimum_high_eq_output[sample]) ||
                !std::isfinite(maximum_high_eq_output[sample])) {
                return expect(false, "Hall Reverb WASAPI output remains finite");
            }
            if (callback >= 24U) {
                const double identity_delta =
                    static_cast<double>(default_output[sample]) -
                    static_cast<double>(explicit_default_output[sample]);
                const double diffusion_delta =
                    static_cast<double>(dense_output[sample]) -
                    static_cast<double>(shallow_output[sample]);
                default_identity_difference += identity_delta * identity_delta;
                diffusion_difference_energy += diffusion_delta * diffusion_delta;
                const double size_delta =
                    static_cast<double>(maximum_size_output[sample]) -
                    static_cast<double>(minimum_size_output[sample]);
                size_difference_energy += size_delta * size_delta;
                const double low_eq_delta =
                    static_cast<double>(maximum_low_eq_output[sample]) -
                    static_cast<double>(minimum_low_eq_output[sample]);
                low_eq_difference_energy += low_eq_delta * low_eq_delta;
                const double high_eq_delta =
                    static_cast<double>(maximum_high_eq_output[sample]) -
                    static_cast<double>(minimum_high_eq_output[sample]);
                high_eq_difference_energy += high_eq_delta * high_eq_delta;
            }
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(default_hall->ready() && explicit_default_hall->ready() &&
                      shallow_hall->ready() && dense_hall->ready() &&
                      default_size_hall->ready() && minimum_size_hall->ready() &&
                      maximum_size_hall->ready() && minimum_low_eq_hall->ready() &&
                      maximum_low_eq_hall->ready() && minimum_high_eq_hall->ready() &&
                      maximum_high_eq_hall->ready() &&
                      !default_hall->callback_failed() &&
                      !explicit_default_hall->callback_failed() &&
                      !shallow_hall->callback_failed() &&
                      !dense_hall->callback_failed() &&
                      !default_size_hall->callback_failed() &&
                      !minimum_size_hall->callback_failed() &&
                      !maximum_size_hall->callback_failed() &&
                      !minimum_low_eq_hall->callback_failed() &&
                      !maximum_low_eq_hall->callback_failed() &&
                      !minimum_high_eq_hall->callback_failed() &&
                      !maximum_high_eq_hall->callback_failed() &&
                      diffusion_difference_energy > 1.0e-5 &&
                      size_difference_energy > 1.0e-5 &&
                      low_eq_difference_energy > 1.0e-5 &&
                      high_eq_difference_energy > 1.0e-5 &&
                      default_identity_difference == 0.0 &&
                      allocations_before == allocations_after,
                  "Windows live Hall Reverb parses bounded Diffuse/Size/EQ, preserves neutral defaults, changes each wet response, and allocates nothing in callbacks");
}

bool test_spring_reverb_live_wet_tone_callback() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    WasapiLiveHostOptions defaults;
    defaults.selected_effect = WasapiLiveEffectId::spring_reverb;
    defaults.spring_reverb.mix = 1.0F;
    WasapiLiveHostOptions neutral = defaults;
    WasapiLiveHostOptions dark = defaults;
    WasapiLiveHostOptions bright = defaults;
    neutral.spring_reverb.wet_tone_db = 0.0F;
    dark.spring_reverb.wet_tone_db = -12.0F;
    bright.spring_reverb.wet_tone_db = 12.0F;

    const auto prepare = [&](const WasapiLiveHostOptions& options) {
        auto processor = std::make_unique<WasapiLiveEffectProcessor>(
            options.selected_effect, options.mono_guitar_synth,
            options.guitar_graphic_eq, options.greer_lightspeed,
            options.gate_expander, options.adaptive_noise_reducer,
            options.fractal_chromatic_pitch,
            options.five_band_parametric_eq,
            options.manual_thru_zero_flanger, options.prime_drum_machine,
            options.plate_reverb, options.four_band_resonator,
            options.multi_delay, options.room_reverb, options.plex_delay,
            options.four_band_resonator_enabled, options.rhythm_tap_delay,
            options.chorus, options.standard_delay, options.hall_reverb,
            options.prime_bbd_delay, options.spring_reverb);
        if (!processor->supported() ||
            !processor->configure_global_output_eq(options.output_eq) ||
            !processor->configure_runtime(runtime)) {
            return std::unique_ptr<WasapiLiveEffectProcessor>{};
        }
        return processor;
    };
    auto default_spring = prepare(defaults);
    auto neutral_spring = prepare(neutral);
    auto dark_spring = prepare(dark);
    auto bright_spring = prepare(bright);
    if (!expect(default_spring && neutral_spring && dark_spring && bright_spring &&
                    default_spring->spring_reverb_memory_bytes() > 0U,
                "prepare Windows Spring Reverb tone variants")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> default_output{};
    std::array<float, 256U> neutral_output{};
    std::array<float, 256U> dark_output{};
    std::array<float, 256U> bright_output{};
    double neutral_difference_energy = 0.0;
    double tone_difference_energy = 0.0;
    constexpr std::size_t callback_count = 192U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < callback_count; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float phase = 6.28318530717958647692F *
                static_cast<float>(absolute_frame) / 48000.0F;
            const float sample = 0.22F * std::sin(phase * 110.0F) +
                                 0.12F * std::sin(phase * 880.0F) +
                                 0.08F * std::sin(phase * 4400.0F) +
                                 0.08F * std::sin(phase * 7000.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            default_spring.get(), input.data(), 2U, default_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            neutral_spring.get(), input.data(), 2U, neutral_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            dark_spring.get(), input.data(), 2U, dark_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            bright_spring.get(), input.data(), 2U, bright_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < default_output.size(); ++sample) {
            if (!std::isfinite(default_output[sample]) ||
                !std::isfinite(neutral_output[sample]) ||
                !std::isfinite(dark_output[sample]) ||
                !std::isfinite(bright_output[sample])) {
                return expect(false,
                              "Spring Reverb WASAPI output remains finite");
            }
            if (callback >= 24U) {
                const double neutral_delta =
                    static_cast<double>(neutral_output[sample]) -
                    default_output[sample];
                const double tone_delta =
                    static_cast<double>(bright_output[sample]) -
                    dark_output[sample];
                neutral_difference_energy += neutral_delta * neutral_delta;
                tone_difference_energy += tone_delta * tone_delta;
            }
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(default_spring->ready() && neutral_spring->ready() &&
                      dark_spring->ready() && bright_spring->ready() &&
                      !default_spring->callback_failed() &&
                      !neutral_spring->callback_failed() &&
                      !dark_spring->callback_failed() &&
                      !bright_spring->callback_failed() &&
                      neutral_difference_energy == 0.0 &&
                      tone_difference_energy > 1.0e-5 &&
                      allocations_before == allocations_after,
                  "Windows live Spring Reverb preserves the neutral default, changes wet tone, reports memory, and allocates nothing in callbacks");
}

bool test_four_band_resonator_mix_page_live_callback() {
    using tabletfx::FourBandResonatorParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    FourBandResonatorParameters neutral_parameters;
    FourBandResonatorParameters output_parameters = neutral_parameters;
    output_parameters.output_level_db = 6.0205999F;
    output_parameters.balance_percent = 100.0F;

    FourBandResonatorParameters offset_disabled = neutral_parameters;
    offset_disabled.mix = 0.25F;
    offset_disabled.global_mix_offset_percentage_points = 25.0F;
    FourBandResonatorParameters base_mix = offset_disabled;
    base_mix.global_mix_offset_percentage_points = 0.0F;

    FourBandResonatorParameters global_mix = offset_disabled;
    global_mix.global_mix_enabled = true;
    FourBandResonatorParameters equivalent_mix = base_mix;
    equivalent_mix.mix = 0.5F;

    FourBandResonatorParameters mute_bypass_parameters = neutral_parameters;
    mute_bypass_parameters.bypass_mode =
        tabletfx::FourBandResonatorBypassMode::Mute;

    WasapiLiveEffectProcessor default_resonator(
        WasapiLiveEffectId::four_band_resonator);
    WasapiLiveEffectProcessor neutral_resonator(
        WasapiLiveEffectId::four_band_resonator,
        {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, neutral_parameters);
    WasapiLiveEffectProcessor output_resonator(
        WasapiLiveEffectId::four_band_resonator,
        {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, output_parameters);
    WasapiLiveEffectProcessor disabled_offset_resonator(
        WasapiLiveEffectId::four_band_resonator,
        {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, offset_disabled);
    WasapiLiveEffectProcessor base_mix_resonator(
        WasapiLiveEffectId::four_band_resonator,
        {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, base_mix);
    WasapiLiveEffectProcessor global_mix_resonator(
        WasapiLiveEffectId::four_band_resonator,
        {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, global_mix);
    WasapiLiveEffectProcessor equivalent_mix_resonator(
        WasapiLiveEffectId::four_band_resonator,
        {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, equivalent_mix);
    WasapiLiveEffectProcessor thru_bypassed_resonator(
        WasapiLiveEffectId::four_band_resonator,
        {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, neutral_parameters,
        {}, {}, {}, false);
    WasapiLiveEffectProcessor mute_bypassed_resonator(
        WasapiLiveEffectId::four_band_resonator,
        {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, mute_bypass_parameters,
        {}, {}, {}, false);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(default_resonator.supported() &&
                    neutral_resonator.supported() &&
                    output_resonator.supported() &&
                    disabled_offset_resonator.supported() &&
                    base_mix_resonator.supported() &&
                    global_mix_resonator.supported() &&
                    equivalent_mix_resonator.supported() &&
                    thru_bypassed_resonator.supported() &&
                    mute_bypassed_resonator.supported() &&
                    default_resonator.configure_runtime(runtime) &&
                    neutral_resonator.configure_runtime(runtime) &&
                    output_resonator.configure_runtime(runtime) &&
                    disabled_offset_resonator.configure_runtime(runtime) &&
                    base_mix_resonator.configure_runtime(runtime) &&
                    global_mix_resonator.configure_runtime(runtime) &&
                    equivalent_mix_resonator.configure_runtime(runtime) &&
                    thru_bypassed_resonator.configure_runtime(runtime) &&
                    mute_bypassed_resonator.configure_runtime(runtime),
                "prepare Four-band Resonator Mix-page live processors at 48 kHz stereo")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> default_output{};
    std::array<float, 256U> neutral_output{};
    std::array<float, 256U> output_level_balance{};
    std::array<float, 256U> disabled_offset_output{};
    std::array<float, 256U> base_mix_output{};
    std::array<float, 256U> global_mix_output{};
    std::array<float, 256U> equivalent_mix_output{};
    std::array<float, 256U> thru_bypassed_output{};
    std::array<float, 256U> mute_bypassed_output{};
    double neutral_difference_energy = 0.0;
    double right_level_error_energy = 0.0;
    double right_reference_energy = 0.0;
    double disabled_offset_difference_energy = 0.0;
    double global_mix_difference_energy = 0.0;
    double global_mix_reference_energy = 0.0;
    float left_peak = 0.0F;
    constexpr std::size_t kCallbacks = 96U;
    const auto allocations_before = allocation_count.load(
        std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float phase = 6.28318530717958647692F *
                static_cast<float>(absolute_frame) / 48000.0F;
            const float sample = 0.22F * std::sin(phase * 110.0F) +
                                 0.08F * std::sin(phase * 440.0F) +
                                 0.04F * std::sin(phase * 2000.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }

        WasapiLiveEffectProcessor::process_callback(
            &default_resonator, input.data(), 2U, default_output.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            &neutral_resonator, input.data(), 2U, neutral_output.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            &output_resonator, input.data(), 2U,
            output_level_balance.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &disabled_offset_resonator, input.data(), 2U,
            disabled_offset_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &base_mix_resonator, input.data(), 2U, base_mix_output.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            &global_mix_resonator, input.data(), 2U,
            global_mix_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &equivalent_mix_resonator, input.data(), 2U,
            equivalent_mix_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &thru_bypassed_resonator, input.data(), 2U,
            thru_bypassed_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &mute_bypassed_resonator, input.data(), 2U,
            mute_bypassed_output.data(), 2U, 128U);

        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (!std::isfinite(default_output[sample]) ||
                !std::isfinite(neutral_output[sample]) ||
                !std::isfinite(output_level_balance[sample]) ||
                !std::isfinite(disabled_offset_output[sample]) ||
                !std::isfinite(base_mix_output[sample]) ||
                !std::isfinite(global_mix_output[sample]) ||
                !std::isfinite(equivalent_mix_output[sample]) ||
                !std::isfinite(thru_bypassed_output[sample]) ||
                !std::isfinite(mute_bypassed_output[sample])) {
                return expect(false,
                              "Four-band Resonator Mix-page callback output remains finite");
            }
            const double neutral_delta =
                static_cast<double>(neutral_output[sample]) -
                default_output[sample];
            neutral_difference_energy += neutral_delta * neutral_delta;
            const std::size_t channel = sample % 2U;
            if (channel == 0U) {
                left_peak = std::max(left_peak,
                    std::abs(output_level_balance[sample]));
            } else {
                const double expected =
                    2.0 * static_cast<double>(neutral_output[sample]);
                const double error =
                    static_cast<double>(output_level_balance[sample]) - expected;
                right_level_error_energy += error * error;
                right_reference_energy += expected * expected;
            }
            const double disabled_delta =
                static_cast<double>(disabled_offset_output[sample]) -
                base_mix_output[sample];
            disabled_offset_difference_energy += disabled_delta * disabled_delta;
            const double global_delta =
                static_cast<double>(global_mix_output[sample]) -
                equivalent_mix_output[sample];
            global_mix_difference_energy += global_delta * global_delta;
            global_mix_reference_energy +=
                static_cast<double>(equivalent_mix_output[sample]) *
                equivalent_mix_output[sample];
        }
    }

    double bypass_thru_error_energy = 0.0;
    double bypass_mute_energy = 0.0;
    for (std::size_t sample = 0U; sample < input.size(); ++sample) {
        const double thru_error = static_cast<double>(
            thru_bypassed_output[sample] - input[sample]);
        bypass_thru_error_energy += thru_error * thru_error;
        bypass_mute_energy += static_cast<double>(
            mute_bypassed_output[sample]) * mute_bypassed_output[sample];
    }
    if (!expect(bypass_thru_error_energy == 0.0 &&
                    bypass_mute_energy == 0.0 &&
                    !thru_bypassed_resonator.callback_failed() &&
                    !mute_bypassed_resonator.callback_failed(),
                "Windows live host Resonator bypass preserves dry or mutes output according to the project mode")) return false;
    const auto allocations_after = allocation_count.load(
        std::memory_order_relaxed);
    const double disabled_offset_rms = std::sqrt(
        disabled_offset_difference_energy / static_cast<double>(input.size() * kCallbacks));
    const double global_mix_relative_error = std::sqrt(
        global_mix_difference_energy /
        std::max(1.0e-30, global_mix_reference_energy));
    const double output_level_relative_error = std::sqrt(
        right_level_error_energy /
        std::max(1.0e-30, right_reference_energy));
    const auto callback_p95_us = [&](WasapiLiveEffectProcessor& processor) {
        constexpr std::size_t kWarmupCallbacks = 128U;
        constexpr std::size_t kMeasuredCallbacks = 2000U;
        std::array<float, 256U> output{};
        std::vector<double> durations_us;
        durations_us.reserve(kMeasuredCallbacks);
        for (std::size_t callback = 0U;
             callback < kWarmupCallbacks; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        for (std::size_t callback = 0U;
             callback < kMeasuredCallbacks; ++callback) {
            const auto start = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            const auto stop = std::chrono::steady_clock::now();
            durations_us.push_back(
                std::chrono::duration<double, std::micro>(stop - start)
                    .count());
        }
        std::sort(durations_us.begin(), durations_us.end());
        return durations_us[(durations_us.size() - 1U) * 95U / 100U];
    };
    const double active_p95_us = callback_p95_us(neutral_resonator);
    const double thru_bypass_p95_us =
        callback_p95_us(thru_bypassed_resonator);
    const double mute_bypass_p95_us =
        callback_p95_us(mute_bypassed_resonator);
    constexpr double kCallbackDeadlineUs = 128.0 * 1.0e6 / 48000.0;
    tabletfx::FourBandResonator resonator_memory_probe(48000.0F);
    std::printf(
        "WASAPI_LIVE_RESONATOR_BYPASS_BENCH frames=128 sample_rate=48000 "
        "deadline_us=%.3f processor_object_bytes=%zu "
        "resonator_state_bytes=%zu active_p95_pct=%.4f "
        "thru_bypass_p95_pct=%.4f mute_bypass_p95_pct=%.4f\n",
        kCallbackDeadlineUs, sizeof(WasapiLiveEffectProcessor),
        resonator_memory_probe.memory_bytes(),
        100.0 * active_p95_us / kCallbackDeadlineUs,
        100.0 * thru_bypass_p95_us / kCallbackDeadlineUs,
        100.0 * mute_bypass_p95_us / kCallbackDeadlineUs);
    return expect(default_resonator.ready() && neutral_resonator.ready() &&
                      output_resonator.ready() && global_mix_resonator.ready() &&
                      neutral_difference_energy == 0.0 && left_peak == 0.0F &&
                      output_level_relative_error < 1.0e-5 &&
                      disabled_offset_rms == 0.0 &&
                      global_mix_relative_error < 1.0e-5 &&
                      allocations_before == allocations_after &&
                      !default_resonator.callback_failed() &&
                      !neutral_resonator.callback_failed() &&
                      !thru_bypassed_resonator.callback_failed() &&
                      !mute_bypassed_resonator.callback_failed() &&
                      !output_resonator.callback_failed() &&
                      !disabled_offset_resonator.callback_failed() &&
                      !global_mix_resonator.callback_failed() &&
                      !equivalent_mix_resonator.callback_failed(),
                  "Four-band Resonator Mix-page controls preserve neutral output, apply Level/Balance and additive opt-in Global Mix, and allocate nothing in the callback");
}

bool test_mono_guitar_synth_callback() {
    using tabletfx::effects::MonoGuitarSynthConfig;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    MonoGuitarSynthConfig plain_config;
    MonoGuitarSynthConfig arpeggiator_config = plain_config;
    arpeggiator_config.arpeggiator_enabled = true;
    MonoGuitarSynthConfig pwm_config = plain_config;
    pwm_config.waveform =
        tabletfx::effects::MonoGuitarSynthWaveform::PulseWidthModulated;
    MonoGuitarSynthConfig organ_config = plain_config;
    organ_config.waveform =
        tabletfx::effects::MonoGuitarSynthWaveform::AdditiveOrgan;
    WasapiLiveEffectProcessor plain(
        WasapiLiveEffectId::mono_guitar_synth, plain_config);
    WasapiLiveEffectProcessor arpeggiated(
        WasapiLiveEffectId::mono_guitar_synth, arpeggiator_config);
    WasapiLiveEffectProcessor pwm(
        WasapiLiveEffectId::mono_guitar_synth, pwm_config);
    WasapiLiveEffectProcessor organ(
        WasapiLiveEffectId::mono_guitar_synth, organ_config);
    constexpr WasapiRuntimeInfo runtime{44100U, 128U, 2U, 2U};
    if (!expect(plain.supported() && arpeggiated.supported() && pwm.supported() &&
                    organ.supported() &&
                    plain.configure_runtime(runtime) &&
                    arpeggiated.configure_runtime(runtime) &&
                    pwm.configure_runtime(runtime) &&
                    organ.configure_runtime(runtime),
                "prepare mono guitar synth processors at negotiated 44.1 kHz")) return false;

    std::array<float, 256U> input{};
    std::array<float, 256U> plain_output{};
    std::array<float, 256U> arpeggiated_output{};
    std::array<float, 256U> pwm_output{};
    std::array<float, 256U> organ_output{};
    constexpr std::size_t kCallbacks = 220U;
    double plain_processed_energy = 0.0;
    double arpeggiated_processed_energy = 0.0;
    double arpeggiator_difference_energy = 0.0;
    double pwm_difference_energy = 0.0;
    double organ_difference_energy = 0.0;
    const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const std::size_t absolute_frame = callback * 128U + frame;
            const float sample = 0.25F * std::sin(
                6.28318530717958647692F * 220.0F *
                static_cast<float>(absolute_frame) / 44100.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &plain, input.data(), 2U, plain_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &arpeggiated, input.data(), 2U, arpeggiated_output.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            &pwm, input.data(), 2U, pwm_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &organ, input.data(), 2U, organ_output.data(), 2U, 128U);
        if (callback >= 80U) {
            for (std::size_t sample = 0U; sample < input.size(); ++sample) {
                const double plain_difference =
                    static_cast<double>(plain_output[sample]) - input[sample];
                const double arp_difference =
                    static_cast<double>(arpeggiated_output[sample]) - input[sample];
                const double arp_mode_difference =
                    static_cast<double>(arpeggiated_output[sample]) -
                    plain_output[sample];
                const double pwm_mode_difference =
                    static_cast<double>(pwm_output[sample]) -
                    plain_output[sample];
                const double organ_mode_difference =
                    static_cast<double>(organ_output[sample]) -
                    plain_output[sample];
                plain_processed_energy += plain_difference * plain_difference;
                arpeggiated_processed_energy += arp_difference * arp_difference;
                arpeggiator_difference_energy +=
                    arp_mode_difference * arp_mode_difference;
                pwm_difference_energy +=
                    pwm_mode_difference * pwm_mode_difference;
                organ_difference_energy +=
                    organ_mode_difference * organ_mode_difference;
            }
        }
    }
    const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
    return expect(plain.ready() && arpeggiated.ready() && pwm.ready() &&
                      organ.ready() &&
                      plain_processed_energy > 1.0e-4 &&
                      arpeggiated_processed_energy > 1.0e-4 &&
                      arpeggiator_difference_energy > 1.0e-4 &&
                      pwm_difference_energy > 1.0e-4 &&
                      organ_difference_energy > 1.0e-4 &&
                      allocations_before == allocations_after &&
                      !plain.callback_failed() && !arpeggiated.callback_failed() &&
                      !pwm.callback_failed() && !organ.callback_failed(),
                  "mono guitar synth PWM, additive organ, and arpeggiator change audio without callback allocation");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

bool test_step_tremolo_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(options.step_tremolo.rate_hz == 4.0F &&
                    options.step_tremolo.depth == 0.75F &&
                    options.step_tremolo.step_count == 8U &&
                    options.step_tremolo.levels[0] == 1.0F &&
                    options.step_tremolo.levels[1] == 0.75F &&
                    options.step_tremolo.transition_ms == 4.0F,
                "Windows Step Tremolo keeps the tested project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 13U> valid_args{
        "--effect", "step-tremolo",
        "--step-tremolo-rate-hz", "20",
        "--step-tremolo-depth", "1",
        "--step-tremolo-count", "1",
        "--step-tremolo-level", "1", "0.25",
        "--step-tremolo-transition-ms", "0"};
    if (!expect(parse_wasapi_live_host_options(valid_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::step_tremolo &&
                    options.step_tremolo.rate_hz == 20.0F &&
                    options.step_tremolo.depth == 1.0F &&
                    options.step_tremolo.step_count == 1U &&
                    options.step_tremolo.levels[0] == 0.25F &&
                    options.step_tremolo.transition_ms == 0.0F,
                "parse Windows Step Tremolo selection and project controls")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter", "--step-tremolo-depth", "0.5"};
    constexpr std::array<std::string_view, 4U> bad_rate_args{
        "--effect", "step-tremolo", "--step-tremolo-rate-hz", "20.01"};
    constexpr std::array<std::string_view, 5U> bad_level_args{
        "--effect", "step-tremolo", "--step-tremolo-level", "16", "1.1"};
    return expect(!parse_wasapi_live_host_options(wrong_effect_args,
                                                   options, error) &&
                      error.find("require --effect step-tremolo") !=
                          std::string::npos &&
                      !parse_wasapi_live_host_options(bad_rate_args,
                                                       options, error) &&
                      !parse_wasapi_live_host_options(bad_level_args,
                                                       options, error),
                  "reject Step Tremolo controls on another effect and bad bounds");
}

bool test_step_tremolo_wasapi_path() {
    using tabletfx::StepTremolo;
    using tabletfx::StepTremoloParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    StepTremoloParameters parameters;
    parameters.rate_hz = 20.0F;
    parameters.depth = 1.0F;
    parameters.step_count = 2U;
    parameters.levels[0] = 0.0F;
    parameters.levels[1] = 1.0F;
    parameters.transition_ms = 0.0F;
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::step_tremolo);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.supported() &&
                    processor.configure_step_tremolo(parameters) &&
                    !wrong_effect.configure_step_tremolo(parameters) &&
                    processor.configure_runtime(
                        WasapiRuntimeInfo{48000U, 128U, 2U, 2U}) &&
                    !processor.configure_step_tremolo(parameters),
                "prepare Step Tremolo once before the WASAPI callback starts")) {
        return false;
    }

    StepTremolo reference(48000.0F, parameters);
    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> actual{};
    input.fill(0.25F);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    bool audible_step = false;
    for (std::size_t callback = 0U; callback < 11U; ++callback) {
        expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        if (!expect(!processor.callback_failed(),
                    "Step Tremolo WASAPI callback stays valid")) {
            return false;
        }
        for (std::size_t sample = 0U; sample < actual.size(); ++sample) {
            if (std::fabs(actual[sample] - expected[sample]) > 1.0e-6F) {
                return expect(false,
                              "Windows Step Tremolo matches the shared DSP path");
            }
            audible_step = audible_step || actual[sample] != input[sample];
        }
    }
    return expect(audible_step &&
                      allocation_count.load(std::memory_order_relaxed) ==
                          allocations_before,
                  "Windows Step Tremolo processes the pattern without callback allocation");
}

bool test_stereo_harmonic_tremolo_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(options.stereo_harmonic_tremolo.rate_hz == 3.0F &&
                    options.stereo_harmonic_tremolo.depth == 0.55F &&
                    options.stereo_harmonic_tremolo.crossover_hz == 800.0F &&
                    options.stereo_harmonic_tremolo.stereo_width == 0.7F &&
                    options.stereo_harmonic_tremolo.mix == 0.65F &&
                    options.stereo_harmonic_tremolo.smoothing_ms == 10.0F,
                "Windows Stereo Harmonic Tremolo preserves project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> default_args{
        "--effect", "stereo-harmonic-tremolo"};
    if (!expect(parse_wasapi_live_host_options(default_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::stereo_harmonic_tremolo &&
                    options.stereo_harmonic_tremolo.rate_hz == 3.0F &&
                    options.stereo_harmonic_tremolo.depth == 0.55F &&
                    options.stereo_harmonic_tremolo.mix == 0.65F,
                "select Stereo Harmonic Tremolo with its audible project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 14U> valid_args{
        "--effect", "stereo-harmonic-tremolo",
        "--stereo-harmonic-tremolo-rate-hz", "15",
        "--stereo-harmonic-tremolo-depth", "1",
        "--stereo-harmonic-tremolo-crossover-hz", "6000",
        "--stereo-harmonic-tremolo-width", "0",
        "--stereo-harmonic-tremolo-mix", "1",
        "--stereo-harmonic-tremolo-smoothing-ms", "0"};
    if (!expect(parse_wasapi_live_host_options(valid_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::stereo_harmonic_tremolo &&
                    options.stereo_harmonic_tremolo.rate_hz == 15.0F &&
                    options.stereo_harmonic_tremolo.depth == 1.0F &&
                    options.stereo_harmonic_tremolo.crossover_hz == 6000.0F &&
                    options.stereo_harmonic_tremolo.stereo_width == 0.0F &&
                    options.stereo_harmonic_tremolo.mix == 1.0F &&
                    options.stereo_harmonic_tremolo.smoothing_ms == 0.0F,
                "parse bounded project Stereo Harmonic Tremolo controls")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--stereo-harmonic-tremolo-depth", "0.5"};
    constexpr std::array<std::string_view, 4U> bad_rate{
        "--effect", "stereo-harmonic-tremolo",
        "--stereo-harmonic-tremolo-rate-hz", "15.01"};
    constexpr std::array<std::string_view, 4U> bad_crossover{
        "--effect", "stereo-harmonic-tremolo",
        "--stereo-harmonic-tremolo-crossover-hz", "79.99"};
    constexpr std::array<std::string_view, 4U> bad_mix{
        "--effect", "stereo-harmonic-tremolo",
        "--stereo-harmonic-tremolo-mix", "1.01"};
    return expect(!parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      error.find("require --effect stereo-harmonic-tremolo") !=
                          std::string::npos &&
                      !parse_wasapi_live_host_options(bad_rate, options, error) &&
                      !parse_wasapi_live_host_options(bad_crossover, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_mix, options, error),
                  "reject Stereo Harmonic Tremolo controls on other effects and outside project bounds");
}

bool test_stereo_harmonic_tremolo_wasapi_path() {
    using tabletfx::StereoHarmonicTremolo;
    using tabletfx::StereoHarmonicTremoloParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    StereoHarmonicTremoloParameters parameters;
    parameters.rate_hz = 4.25F;
    parameters.depth = 0.8F;
    parameters.crossover_hz = 650.0F;
    parameters.stereo_width = 0.9F;
    parameters.mix = 0.75F;
    parameters.smoothing_ms = 2.0F;

    WasapiLiveEffectProcessor processor(
        WasapiLiveEffectId::stereo_harmonic_tremolo);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.supported() &&
                    processor.configure_stereo_harmonic_tremolo(parameters) &&
                    !wrong_effect.configure_stereo_harmonic_tremolo(parameters) &&
                    processor.configure_runtime(runtime) &&
                    !processor.configure_stereo_harmonic_tremolo(parameters),
                "configure Stereo Harmonic Tremolo before WASAPI callback startup only")) {
        return false;
    }

    StereoHarmonicTremolo reference(48000.0F, parameters);
    if (!expect(processor.stereo_harmonic_tremolo_memory_bytes() ==
                    reference.memory_bytes() &&
                    reference.memory_bytes() == sizeof(StereoHarmonicTremolo),
                "report exact fixed Stereo Harmonic Tremolo state")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> actual{};
    double changed_energy = 0.0;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 40U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const double phase =
                6.28318530717958647692 * absolute_frame /
                static_cast<double>(runtime.sample_rate_hz);
            input[frame * 2U] =
                static_cast<float>(0.17 * std::sin(phase * 173.0));
            input[frame * 2U + 1U] =
                static_cast<float>(0.13 * std::cos(phase * 311.0));
        }
        expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (!std::isfinite(actual[sample]) ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "Windows callback output matches shared Stereo Harmonic Tremolo DSP");
            }
            const double delta =
                static_cast<double>(actual[sample]) - input[sample];
            changed_energy += delta * delta;
        }
        if (!expect(!processor.callback_failed(),
                    "Stereo Harmonic Tremolo WASAPI callback remains valid")) {
            return false;
        }
    }
    if (!expect(changed_energy > 1.0e-3 &&
                    allocation_count.load(std::memory_order_relaxed) ==
                        allocations_before,
                "Stereo Harmonic Tremolo changes audio without callback allocation")) {
        return false;
    }

    constexpr std::size_t kTimedCallbacks = 1024U;
    constexpr double kDeadlineUs = 128.0 * 1000000.0 / 48000.0;
    std::array<double, kTimedCallbacks> callback_us{};
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < kTimedCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        const auto stop = std::chrono::steady_clock::now();
        callback_us[callback] =
            std::chrono::duration<double, std::micro>(stop - start).count();
        deadline_misses += callback_us[callback] > kDeadlineUs ? 1U : 0U;
    }
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_us.begin(), callback_us.end());
    const auto percentile_us = [&](std::size_t percentile) {
        return callback_us[(callback_us.size() * percentile + 99U) / 100U - 1U];
    };
    std::printf(
        "WASAPI_LIVE_STEREO_HARMONIC_TREMOLO_BENCH frames=128 "
        "sample_rate=48000 deadline_us=%.3f processor_object_bytes=%zu "
        "effect_state_bytes=%zu host_callback_p50_p95_p99_max_pct=%.4f/%.4f/%.4f/%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        kDeadlineUs, sizeof(processor),
        processor.stereo_harmonic_tremolo_memory_bytes(),
        100.0 * percentile_us(50U) / kDeadlineUs,
        100.0 * percentile_us(95U) / kDeadlineUs,
        100.0 * percentile_us(99U) / kDeadlineUs,
        100.0 * callback_us.back() / kDeadlineUs,
        deadline_misses, kTimedCallbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    if (!expect(benchmark_allocations_before == benchmark_allocations_after &&
                    !processor.callback_failed(),
                "measured Stereo Harmonic Tremolo host callbacks stay allocation-free")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false,
                      "decode the existing local Guitar-TECHS stereo DI fixture");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_STEREO_HARMONIC_TREMOLO_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }

    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::stereo_harmonic_tremolo);
    if (!expect(fixture_processor.configure_stereo_harmonic_tremolo(parameters) &&
                    fixture_processor.configure_runtime(runtime),
                "prepare the live-host route for local guitar DI playback")) {
        return false;
    }
    StereoHarmonicTremolo fixture_reference(48000.0F, parameters);
    double fixture_changed_energy = 0.0;
    double fixture_reference_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        expected = input;
        fixture_reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double dry_difference =
                static_cast<double>(actual[sample]) - input[sample];
            const double reference_error =
                static_cast<double>(actual[sample]) - expected[sample];
            fixture_changed_energy += dry_difference * dry_difference;
            fixture_reference_error_energy += reference_error * reference_error;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_samples_count =
        static_cast<double>(fixture_samples.size());
    const double fixture_difference_rms =
        std::sqrt(fixture_changed_energy / fixture_samples_count);
    const double fixture_reference_error_rms =
        std::sqrt(fixture_reference_error_energy / fixture_samples_count);
    std::printf(
        "WASAPI_LIVE_STEREO_HARMONIC_TREMOLO_GUITAR_FIXTURE frames=%zu "
        "difference_rms=%.8f shared_dsp_error_rms=%.8f callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_difference_rms,
        fixture_reference_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_difference_rms > 1.0e-5 &&
                      fixture_reference_error_rms < 1.0e-5 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "local guitar DI produces shared Stereo Harmonic Tremolo output through the WASAPI processor callback");
}

bool test_mice_distortion_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    const auto defaults = tabletfx::MiceDistortionParameters{};
    if (!expect(options.mice_distortion.distortion == defaults.distortion &&
                    options.mice_distortion.filter == defaults.filter &&
                    options.mice_distortion.volume_db == defaults.volume_db &&
                    options.mice_distortion.mix == defaults.mix &&
                    options.mice_distortion.smoothing_ms ==
                        defaults.smoothing_ms,
                "Windows Mice Distortion starts with project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> default_args{
        "--effect", "mice-distortion"};
    if (!expect(parse_wasapi_live_host_options(default_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::mice_distortion &&
                    options.mice_distortion.distortion == defaults.distortion &&
                    options.mice_distortion.filter == defaults.filter &&
                    options.mice_distortion.mix == defaults.mix,
                "select Mice Distortion using its project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 12U> valid_args{
        "--effect", "mice-distortion",
        "--mice-distortion-distortion", "1",
        "--mice-distortion-filter", "0",
        "--mice-distortion-volume-db", "12",
        "--mice-distortion-mix", "0",
        "--mice-distortion-smoothing-ms", "100"};
    if (!expect(parse_wasapi_live_host_options(valid_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::mice_distortion &&
                    options.mice_distortion.distortion == 1.0F &&
                    options.mice_distortion.filter == 0.0F &&
                    options.mice_distortion.volume_db == 12.0F &&
                    options.mice_distortion.mix == 0.0F &&
                    options.mice_distortion.smoothing_ms == 100.0F,
                "parse bounded project Mice Distortion controls")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--mice-distortion-filter", "0.5"};
    constexpr std::array<std::string_view, 4U> bad_distortion{
        "--effect", "mice-distortion", "--mice-distortion-distortion", "1.01"};
    constexpr std::array<std::string_view, 4U> bad_volume{
        "--effect", "mice-distortion", "--mice-distortion-volume-db", "-24.1"};
    constexpr std::array<std::string_view, 4U> bad_smoothing{
        "--effect", "mice-distortion", "--mice-distortion-smoothing-ms", "100.1"};
    return expect(!parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      error.find("require --effect mice-distortion") !=
                          std::string::npos &&
                      !parse_wasapi_live_host_options(bad_distortion, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_volume, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_smoothing, options,
                                                      error),
                  "reject Mice Distortion controls on other effects and outside project bounds");
}

bool test_mice_distortion_wasapi_path() {
    using tabletfx::MiceDistortion;
    using tabletfx::MiceDistortionParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    MiceDistortionParameters parameters;
    parameters.distortion = 0.8F;
    parameters.filter = 0.4F;
    parameters.volume_db = -12.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::mice_distortion);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.supported() &&
                    processor.configure_mice_distortion(parameters) &&
                    !wrong_effect.configure_mice_distortion(parameters) &&
                    processor.configure_runtime(runtime) &&
                    !processor.configure_mice_distortion(parameters),
                "configure Mice Distortion before WASAPI callback startup only")) {
        return false;
    }

    MiceDistortion reference(48000.0F, parameters);
    if (!expect(processor.mice_distortion_memory_bytes() ==
                    reference.memory_bytes() &&
                    reference.memory_bytes() == sizeof(MiceDistortion),
                "report exact fixed Mice Distortion state")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> actual{};
    double changed_energy = 0.0;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 40U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const double phase =
                6.28318530717958647692 * absolute_frame / 48000.0;
            input[frame * 2U] =
                static_cast<float>(0.17 * std::sin(phase * 173.0));
            input[frame * 2U + 1U] =
                static_cast<float>(0.13 * std::cos(phase * 311.0));
        }
        expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (!std::isfinite(actual[sample]) ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "Windows callback output matches shared Mice Distortion DSP");
            }
            const double delta =
                static_cast<double>(actual[sample]) - input[sample];
            changed_energy += delta * delta;
        }
        if (!expect(!processor.callback_failed(),
                    "Mice Distortion WASAPI callback remains valid")) {
            return false;
        }
    }
    if (!expect(changed_energy > 1.0e-3 &&
                    allocation_count.load(std::memory_order_relaxed) ==
                        allocations_before,
                "Mice Distortion changes audio without callback allocation")) {
        return false;
    }

    constexpr std::size_t kTimedCallbacks = 1024U;
    constexpr double kDeadlineUs = 128.0 * 1000000.0 / 48000.0;
    std::array<double, kTimedCallbacks> callback_us{};
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < kTimedCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        const auto stop = std::chrono::steady_clock::now();
        callback_us[callback] =
            std::chrono::duration<double, std::micro>(stop - start).count();
        deadline_misses += callback_us[callback] > kDeadlineUs ? 1U : 0U;
    }
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_us.begin(), callback_us.end());
    const auto percentile_us = [&](std::size_t percentile) {
        return callback_us[(callback_us.size() * percentile + 99U) / 100U - 1U];
    };
    std::printf(
        "WASAPI_LIVE_MICE_DISTORTION_BENCH frames=128 "
        "sample_rate=48000 deadline_us=%.3f processor_object_bytes=%zu "
        "effect_state_bytes=%zu host_callback_p50_p95_p99_max_pct=%.4f/%.4f/%.4f/%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        kDeadlineUs, sizeof(processor), processor.mice_distortion_memory_bytes(),
        100.0 * percentile_us(50U) / kDeadlineUs,
        100.0 * percentile_us(95U) / kDeadlineUs,
        100.0 * percentile_us(99U) / kDeadlineUs,
        100.0 * callback_us.back() / kDeadlineUs,
        deadline_misses, kTimedCallbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    if (!expect(benchmark_allocations_before == benchmark_allocations_after &&
                    !processor.callback_failed(),
                "measured Mice Distortion host callbacks stay allocation-free")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false,
                      "decode the existing local Guitar-TECHS stereo DI fixture");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_MICE_DISTORTION_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }

    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::mice_distortion);
    if (!expect(fixture_processor.configure_mice_distortion(parameters) &&
                    fixture_processor.configure_runtime(runtime),
                "prepare Mice Distortion host route for local guitar DI")) {
        return false;
    }
    MiceDistortion fixture_reference(48000.0F, parameters);
    double fixture_changed_energy = 0.0;
    double fixture_reference_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        expected = input;
        fixture_reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double dry_difference =
                static_cast<double>(actual[sample]) - input[sample];
            const double reference_error =
                static_cast<double>(actual[sample]) - expected[sample];
            fixture_changed_energy += dry_difference * dry_difference;
            fixture_reference_error_energy += reference_error * reference_error;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_sample_count =
        static_cast<double>(fixture_samples.size());
    const double fixture_difference_rms =
        std::sqrt(fixture_changed_energy / fixture_sample_count);
    const double fixture_reference_error_rms =
        std::sqrt(fixture_reference_error_energy / fixture_sample_count);
    std::printf(
        "WASAPI_LIVE_MICE_DISTORTION_GUITAR_FIXTURE frames=%zu "
        "difference_rms=%.8f shared_dsp_error_rms=%.8f callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_difference_rms,
        fixture_reference_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_difference_rms > 1.0e-5 &&
                      fixture_reference_error_rms < 1.0e-5 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "local guitar DI matches shared Mice Distortion output without callback allocation");
}

bool test_barber_pole_phaser_option_parser() {
    using tabletfx::BarberPolePhaserParameters;
    using tabletfx::BarberPoleSweepDirection;
    using tabletfx::DelayDivision;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveHostOptions options;
    std::string error;
    const BarberPolePhaserParameters defaults;
    if (!expect(options.barber_pole_phaser.rate_hz == defaults.rate_hz &&
                    !options.barber_pole_phaser.tempo_sync &&
                    options.barber_pole_phaser.tempo_bpm == defaults.tempo_bpm &&
                    options.barber_pole_phaser.tap_division ==
                        defaults.tap_division &&
                    options.barber_pole_phaser.depth == defaults.depth &&
                    options.barber_pole_phaser.feedback == defaults.feedback &&
                    options.barber_pole_phaser.manual == defaults.manual &&
                    options.barber_pole_phaser.filter_q == defaults.filter_q &&
                    options.barber_pole_phaser.sweep_direction ==
                        defaults.sweep_direction,
                "Windows Barber Pole Phaser starts with project defaults")) {
        return false;
    }
    constexpr std::array<std::string_view, 2U> args{
        "--effect", "barber-pole-phaser"};
    if (!expect(parse_wasapi_live_host_options(args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::barber_pole_phaser &&
                    wasapi_live_effect_id(options.selected_effect) ==
                        "barber-pole-phaser" &&
                    options.barber_pole_phaser.rate_hz == defaults.rate_hz &&
                    options.barber_pole_phaser.depth == defaults.depth,
                "select the existing Barber Pole Phaser by stable effect ID")) {
        return false;
    }

    constexpr std::array<std::string_view, 20U> valid_args{
        "--effect", "barber-pole-phaser",
        "--barber-pole-phaser-rate-hz", "8",
        "--barber-pole-phaser-tempo-sync", "on",
        "--barber-pole-phaser-tempo-bpm", "300",
        "--barber-pole-phaser-tap-division", "sixteenth",
        "--barber-pole-phaser-depth", "1",
        "--barber-pole-phaser-feedback", "0.7",
        "--barber-pole-phaser-manual", "0",
        "--barber-pole-phaser-filter-q", "6",
        "--barber-pole-phaser-direction", "down"};
    if (!expect(parse_wasapi_live_host_options(valid_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::barber_pole_phaser &&
                    options.barber_pole_phaser.rate_hz == 8.0F &&
                    options.barber_pole_phaser.tempo_sync &&
                    options.barber_pole_phaser.tempo_bpm == 300.0F &&
                    options.barber_pole_phaser.tap_division ==
                        DelayDivision::sixteenth &&
                    options.barber_pole_phaser.depth == 1.0F &&
                    options.barber_pole_phaser.feedback == 0.7F &&
                    options.barber_pole_phaser.manual == 0.0F &&
                    options.barber_pole_phaser.filter_q == 6.0F &&
                    options.barber_pole_phaser.sweep_direction ==
                        BarberPoleSweepDirection::Down,
                "parse bounded project Barber Pole Phaser settings")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--barber-pole-phaser-depth", "0.5"};
    constexpr std::array<std::string_view, 4U> bad_rate{
        "--effect", "barber-pole-phaser", "--barber-pole-phaser-rate-hz", "8.1"};
    constexpr std::array<std::string_view, 4U> bad_sync{
        "--effect", "barber-pole-phaser", "--barber-pole-phaser-tempo-sync", "yes"};
    constexpr std::array<std::string_view, 4U> bad_division{
        "--effect", "barber-pole-phaser", "--barber-pole-phaser-tap-division", "quarterish"};
    constexpr std::array<std::string_view, 4U> bad_feedback{
        "--effect", "barber-pole-phaser", "--barber-pole-phaser-feedback", "0.71"};
    constexpr std::array<std::string_view, 4U> bad_q{
        "--effect", "barber-pole-phaser", "--barber-pole-phaser-filter-q", "0.24"};
    constexpr std::array<std::string_view, 4U> bad_direction{
        "--effect", "barber-pole-phaser", "--barber-pole-phaser-direction", "ascending"};
    return expect(!parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      error.find("require --effect barber-pole-phaser") !=
                          std::string::npos &&
                      !parse_wasapi_live_host_options(bad_rate, options, error) &&
                      !parse_wasapi_live_host_options(bad_sync, options, error) &&
                      !parse_wasapi_live_host_options(bad_division, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_feedback, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_q, options, error) &&
                      !parse_wasapi_live_host_options(bad_direction, options,
                                                      error),
                  "reject Barber Pole Phaser controls on other effects and invalid values");
}

bool test_barber_pole_phaser_wasapi_path() {
    using tabletfx::BarberPolePhaser;
    using tabletfx::BarberPolePhaserParameters;
    using tabletfx::BarberPoleSweepDirection;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    BarberPolePhaserParameters parameters;
    parameters.rate_hz = 0.8F;
    parameters.depth = 0.9F;
    parameters.feedback = 0.4F;
    parameters.manual = 0.24F;
    parameters.filter_q = 2.1F;
    parameters.sweep_direction = BarberPoleSweepDirection::Down;

    WasapiLiveEffectProcessor processor(
        WasapiLiveEffectId::barber_pole_phaser);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.supported() &&
                    processor.configure_barber_pole_phaser(parameters) &&
                    !wrong_effect.configure_barber_pole_phaser(parameters) &&
                    processor.configure_runtime(runtime) &&
                    !processor.configure_barber_pole_phaser(parameters),
                "configure Barber Pole Phaser before WASAPI callback startup only")) {
        return false;
    }

    BarberPolePhaser reference(48000.0F, 2U, parameters);
    if (!expect(processor.barber_pole_phaser_memory_bytes() ==
                    reference.memory_bytes() &&
                    reference.memory_bytes() == sizeof(BarberPolePhaser),
                "report exact fixed Barber Pole Phaser state")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> actual{};
    double changed_energy = 0.0;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 40U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(
                0.35 * std::sin(6.28318530717958647692 * 233.0 *
                                absolute_frame / 48000.0) +
                0.2 * std::sin(6.28318530717958647692 * 1471.0 *
                              absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (!std::isfinite(actual[sample]) ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "Windows callback output matches shared Barber Pole Phaser DSP");
            }
            const double delta =
                static_cast<double>(actual[sample]) - input[sample];
            changed_energy += delta * delta;
        }
        if (!expect(!processor.callback_failed(),
                    "Barber Pole Phaser WASAPI callback remains valid")) {
            return false;
        }
    }
    if (!expect(changed_energy > 1.0e-4 &&
                    allocation_count.load(std::memory_order_relaxed) ==
                        allocations_before,
                "Barber Pole Phaser changes audio without callback allocation")) {
        return false;
    }

    constexpr std::size_t kTimedCallbacks = 1024U;
    constexpr double kDeadlineUs = 128.0 * 1000000.0 / 48000.0;
    std::array<double, kTimedCallbacks> callback_us{};
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < kTimedCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        const auto stop = std::chrono::steady_clock::now();
        callback_us[callback] =
            std::chrono::duration<double, std::micro>(stop - start).count();
        deadline_misses += callback_us[callback] > kDeadlineUs ? 1U : 0U;
    }
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_us.begin(), callback_us.end());
    const auto percentile_us = [&](std::size_t percentile) {
        return callback_us[(callback_us.size() * percentile + 99U) / 100U - 1U];
    };
    std::printf(
        "WASAPI_LIVE_BARBER_POLE_PHASER_BENCH frames=128 sample_rate=48000 "
        "deadline_us=%.3f processor_object_bytes=%zu effect_state_bytes=%zu "
        "host_callback_p50_p95_p99_max_pct=%.4f/%.4f/%.4f/%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        kDeadlineUs, sizeof(processor), processor.barber_pole_phaser_memory_bytes(),
        100.0 * percentile_us(50U) / kDeadlineUs,
        100.0 * percentile_us(95U) / kDeadlineUs,
        100.0 * percentile_us(99U) / kDeadlineUs,
        100.0 * callback_us.back() / kDeadlineUs, deadline_misses,
        kTimedCallbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    if (!expect(benchmark_allocations_before == benchmark_allocations_after &&
                    !processor.callback_failed(),
                "measured Barber Pole Phaser callbacks stay allocation-free")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false,
                      "decode the existing local Guitar-TECHS stereo DI fixture");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_BARBER_POLE_PHASER_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }

    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::barber_pole_phaser);
    if (!expect(fixture_processor.configure_barber_pole_phaser(parameters) &&
                    fixture_processor.configure_runtime(runtime),
                "prepare Barber Pole Phaser route for local guitar DI")) {
        return false;
    }
    BarberPolePhaser fixture_reference(48000.0F, 2U, parameters);
    double fixture_changed_energy = 0.0;
    double fixture_reference_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        expected = input;
        fixture_reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double dry_difference =
                static_cast<double>(actual[sample]) - input[sample];
            const double reference_error =
                static_cast<double>(actual[sample]) - expected[sample];
            fixture_changed_energy += dry_difference * dry_difference;
            fixture_reference_error_energy += reference_error * reference_error;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_sample_count =
        static_cast<double>(fixture_samples.size());
    const double fixture_difference_rms =
        std::sqrt(fixture_changed_energy / fixture_sample_count);
    const double fixture_reference_error_rms =
        std::sqrt(fixture_reference_error_energy / fixture_sample_count);
    std::printf(
        "WASAPI_LIVE_BARBER_POLE_PHASER_GUITAR_FIXTURE frames=%zu "
        "difference_rms=%.8f shared_dsp_error_rms=%.8f callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_difference_rms,
        fixture_reference_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_difference_rms > 1.0e-5 &&
                      fixture_reference_error_rms < 1.0e-5 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "local guitar DI matches shared Barber Pole Phaser output without callback allocation");
}

bool test_xr1_wow_flutter_option_parser() {
    using tabletfx::Xr1WowFlutterParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveHostOptions options;
    std::string error;
    const Xr1WowFlutterParameters defaults;
    if (!expect(options.xr1_wow_flutter.wow_rate_hz == defaults.wow_rate_hz &&
                    options.xr1_wow_flutter.wow_depth_ms == defaults.wow_depth_ms &&
                    options.xr1_wow_flutter.flutter_rate_hz ==
                        defaults.flutter_rate_hz &&
                    options.xr1_wow_flutter.flutter_depth_ms ==
                        defaults.flutter_depth_ms &&
                    options.xr1_wow_flutter.mix == defaults.mix &&
                    options.xr1_wow_flutter.smoothing_ms ==
                        defaults.smoothing_ms,
                "Windows Wow Flutter starts at its safe project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> select_args{
        "--effect", "xr1-wow-flutter"};
    if (!expect(parse_wasapi_live_host_options(select_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::xr1_wow_flutter &&
                    wasapi_live_effect_id(options.selected_effect) ==
                        "xr1-wow-flutter" &&
                    options.xr1_wow_flutter.mix == defaults.mix,
                "select existing Wow Flutter ID 150 by its stable ID")) {
        return false;
    }

    constexpr std::array<std::string_view, 14U> bounded_args{
        "--effect", "xr1-wow-flutter",
        "--wow-flutter-wow-rate-hz", "2",
        "--wow-flutter-wow-depth-ms", "1",
        "--wow-flutter-flutter-rate-hz", "12",
        "--wow-flutter-flutter-depth-ms", "0.5",
        "--wow-flutter-mix", "1",
        "--wow-flutter-smoothing-ms", "0"};
    if (!expect(parse_wasapi_live_host_options(bounded_args, options, error) &&
                    options.xr1_wow_flutter.wow_rate_hz == 2.0F &&
                    options.xr1_wow_flutter.wow_depth_ms == 1.0F &&
                    options.xr1_wow_flutter.flutter_rate_hz == 12.0F &&
                    options.xr1_wow_flutter.flutter_depth_ms == 0.5F &&
                    options.xr1_wow_flutter.mix == 1.0F &&
                    options.xr1_wow_flutter.smoothing_ms == 0.0F,
                "parse bounded project Wow Flutter controls")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--wow-flutter-mix", "0.5"};
    constexpr std::array<std::string_view, 4U> bad_rate{
        "--effect", "xr1-wow-flutter", "--wow-flutter-wow-rate-hz", "2.01"};
    constexpr std::array<std::string_view, 4U> bad_depth{
        "--effect", "xr1-wow-flutter", "--wow-flutter-flutter-depth-ms", "-0.01"};
    constexpr std::array<std::string_view, 4U> bad_mix{
        "--effect", "xr1-wow-flutter", "--wow-flutter-mix", "1.01"};
    constexpr std::array<std::string_view, 4U> bad_smoothing{
        "--effect", "xr1-wow-flutter", "--wow-flutter-smoothing-ms", "1000.1"};
    return expect(!parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      error.find("require --effect xr1-wow-flutter") !=
                          std::string::npos &&
                      !parse_wasapi_live_host_options(bad_rate, options, error) &&
                      !parse_wasapi_live_host_options(bad_depth, options, error) &&
                      !parse_wasapi_live_host_options(bad_mix, options, error) &&
                      !parse_wasapi_live_host_options(bad_smoothing, options,
                                                      error),
                  "reject Wow Flutter controls on other effects and invalid bounds");
}

bool test_xr1_wow_flutter_wasapi_path() {
    using tabletfx::Xr1WowFlutter;
    using tabletfx::Xr1WowFlutterParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    Xr1WowFlutterParameters parameters;
    parameters.wow_rate_hz = 0.8F;
    parameters.wow_depth_ms = 0.7F;
    parameters.flutter_rate_hz = 8.0F;
    parameters.flutter_depth_ms = 0.3F;
    parameters.mix = 0.65F;

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::xr1_wow_flutter);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.supported() &&
                    processor.configure_xr1_wow_flutter(parameters) &&
                    !wrong_effect.configure_xr1_wow_flutter(parameters) &&
                    processor.configure_runtime(runtime) &&
                    !processor.configure_xr1_wow_flutter(parameters),
                "configure Wow Flutter before WASAPI startup only")) {
        return false;
    }

    Xr1WowFlutter reference(48000.0F, 2U, parameters);
    if (!expect(processor.xr1_wow_flutter_memory_bytes() ==
                    reference.memory_bytes() &&
                    reference.memory_bytes() == 1736U,
                "report the preallocated 48 kHz stereo Wow Flutter state")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> actual{};
    double changed_energy = 0.0;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 40U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(
                0.12 * std::sin(6.28318530717958647692 * 233.0 *
                                absolute_frame / 48000.0) +
                0.08 * std::sin(6.28318530717958647692 * 1471.0 *
                               absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (!std::isfinite(actual[sample]) ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "Windows callback output matches shared Wow Flutter DSP");
            }
            const double delta =
                static_cast<double>(actual[sample]) - input[sample];
            changed_energy += delta * delta;
        }
        if (!expect(!processor.callback_failed(),
                    "Wow Flutter WASAPI callback remains valid")) {
            return false;
        }
    }
    if (!expect(changed_energy > 1.0e-5 &&
                    allocation_count.load(std::memory_order_relaxed) ==
                        allocations_before,
                "Wow Flutter changes audio without callback allocation")) {
        return false;
    }

    constexpr std::size_t kWarmupCallbacks = 512U;
    constexpr std::size_t kTimedCallbacks = 20000U;
    constexpr double kDeadlineUs = 128.0 * 1000000.0 / 48000.0;
    std::array<double, kTimedCallbacks> callback_us{};
    std::array<double, kTimedCallbacks> baseline_callback_us{};
    std::array<double, kTimedCallbacks> incremental_callback_us{};
    std::array<float, 256U> steady_input{};
    steady_input.fill(0.1F);
    WasapiLiveEffectProcessor baseline_processor(
        WasapiLiveEffectId::peak_limiter);
    if (!expect(baseline_processor.configure_runtime(runtime),
                "prepare the matched bypass baseline for Wow Flutter CPU measurement")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, steady_input.data(), 2U, actual.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &baseline_processor, steady_input.data(), 2U, actual.data(), 2U,
            128U);
    }
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < kTimedCallbacks; ++callback) {
        const auto measure = [&](WasapiLiveEffectProcessor& target) {
            const auto start = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &target, steady_input.data(), 2U, actual.data(), 2U, 128U);
            const auto stop = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::micro>(stop - start)
                .count();
        };
        if ((callback & 1U) == 0U) {
            baseline_callback_us[callback] = measure(baseline_processor);
            callback_us[callback] = measure(processor);
        } else {
            callback_us[callback] = measure(processor);
            baseline_callback_us[callback] = measure(baseline_processor);
        }
        incremental_callback_us[callback] =
            callback_us[callback] - baseline_callback_us[callback];
        deadline_misses += callback_us[callback] > kDeadlineUs ? 1U : 0U;
    }
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_us.begin(), callback_us.end());
    const auto percentile_us = [&](std::size_t percentile) {
        return callback_us[(callback_us.size() * percentile + 99U) / 100U - 1U];
    };
    const double route_p95_us = percentile_us(95U);
    const double route_p50_us = percentile_us(50U);
    const double route_p99_us = percentile_us(99U);
    const double route_p999_us =
        callback_us[(callback_us.size() * 999U + 999U) / 1000U - 1U];
    const double route_max_us = callback_us.back();
    std::sort(baseline_callback_us.begin(), baseline_callback_us.end());
    std::sort(incremental_callback_us.begin(), incremental_callback_us.end());
    const auto array_percentile_us = [&](const auto& sorted_values,
                                         std::size_t percentile) {
        return sorted_values[(sorted_values.size() * percentile + 99U) /
                             100U - 1U];
    };
    std::printf(
        "WASAPI_LIVE_XR1_WOW_FLUTTER_BENCH frames=128 sample_rate=48000 "
        "wow_rate_hz=%.2f wow_depth_ms=%.2f flutter_rate_hz=%.2f "
        "flutter_depth_ms=%.2f mix=%.2f smoothing_ms=%.2f "
        "warmup_callbacks=%zu measured_callbacks=%zu "
        "deadline_us=%.3f processor_object_bytes=%zu effect_state_bytes=%zu "
        "host_callback_p50_p95_p99_p999_max_pct=%.4f/%.4f/%.4f/%.4f/%.4f "
        "baseline_p95_pct=%.4f paired_increment_p95_pct=%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        parameters.wow_rate_hz, parameters.wow_depth_ms,
        parameters.flutter_rate_hz, parameters.flutter_depth_ms,
        parameters.mix, parameters.smoothing_ms, kWarmupCallbacks,
        kTimedCallbacks,
        kDeadlineUs, sizeof(processor), processor.xr1_wow_flutter_memory_bytes(),
        100.0 * route_p50_us / kDeadlineUs,
        100.0 * route_p95_us / kDeadlineUs,
        100.0 * route_p99_us / kDeadlineUs,
        100.0 * route_p999_us / kDeadlineUs,
        100.0 * route_max_us / kDeadlineUs,
        100.0 * array_percentile_us(baseline_callback_us, 95U) / kDeadlineUs,
        100.0 * array_percentile_us(incremental_callback_us, 95U) / kDeadlineUs,
        deadline_misses,
        kTimedCallbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    if (!expect(benchmark_allocations_before == benchmark_allocations_after &&
                    !processor.callback_failed(),
                "measured Wow Flutter callbacks stay allocation-free")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false,
                      "decode the existing local Guitar-TECHS stereo DI fixture");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_XR1_WOW_FLUTTER_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }

    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::xr1_wow_flutter);
    if (!expect(fixture_processor.configure_xr1_wow_flutter(parameters) &&
                    fixture_processor.configure_runtime(runtime),
                "prepare Wow Flutter route for local guitar DI")) {
        return false;
    }
    Xr1WowFlutter fixture_reference(48000.0F, 2U, parameters);
    double fixture_changed_energy = 0.0;
    double fixture_reference_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        for (float& sample : input) sample *= 0.2F;
        expected = input;
        fixture_reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double dry_difference =
                static_cast<double>(actual[sample]) - input[sample];
            const double reference_error =
                static_cast<double>(actual[sample]) - expected[sample];
            fixture_changed_energy += dry_difference * dry_difference;
            fixture_reference_error_energy += reference_error * reference_error;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_sample_count =
        static_cast<double>(fixture_samples.size());
    const double fixture_difference_rms =
        std::sqrt(fixture_changed_energy / fixture_sample_count);
    const double fixture_reference_error_rms =
        std::sqrt(fixture_reference_error_energy / fixture_sample_count);
    std::printf(
        "WASAPI_LIVE_XR1_WOW_FLUTTER_GUITAR_FIXTURE frames=%zu "
        "difference_rms=%.8f shared_dsp_error_rms=%.8f callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_difference_rms,
        fixture_reference_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_difference_rms > 1.0e-5 &&
                      fixture_reference_error_rms < 1.0e-5 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "local guitar DI matches shared Wow Flutter output without callback allocation");
}

bool test_tesselator_wasapi_option_parser() {
    using tabletfx::TesselatorDirection;
    using tabletfx::TesselatorOperation;
    using tabletfx::TesselatorParameters;
    using tabletfx::TesselatorRamp;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveHostOptions options;
    std::string error;
    const TesselatorParameters defaults;
    if (!expect(options.tesselator_delay.first_ms == defaults.first_ms &&
                    options.tesselator_delay.last_ms == defaults.last_ms &&
                    options.tesselator_delay.steps == defaults.steps &&
                    options.tesselator_delay.direction == defaults.direction &&
                    !options.tesselator_delay.boomerang &&
                    options.tesselator_delay.ramp == defaults.ramp &&
                    options.tesselator_delay.operation == defaults.operation &&
                    options.tesselator_delay.transition_ms ==
                        defaults.transition_ms,
                "Windows Tesselator starts with the existing project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> select_args{
        "--effect", "tesselator-delay"};
    if (!expect(parse_wasapi_live_host_options(select_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::tesselator_delay &&
                    wasapi_live_effect_id(options.selected_effect) ==
                        "tesselator-delay",
                "select existing Tesselator Delay ID 140 by its stable ID")) {
        return false;
    }

    constexpr std::array<std::string_view, 30U> bounded_args{
        "--effect", "tesselator-delay",
        "--tesselator-first-ms", "2000",
        "--tesselator-last-ms", "20",
        "--tesselator-steps", "50",
        "--tesselator-direction", "forward-reverse",
        "--tesselator-boomerang", "on",
        "--tesselator-ramp", "pitch",
        "--tesselator-speed-percent", "0",
        "--tesselator-pitch-semitones", "-12",
        "--tesselator-hp-filter-hz", "20",
        "--tesselator-lp-filter-hz", "20000",
        "--tesselator-fx-level-db", "-60",
        "--tesselator-level-db", "12",
        "--tesselator-operation", "mute-all",
        "--tesselator-transition-ms", "20"};
    if (!expect(parse_wasapi_live_host_options(bounded_args, options, error) &&
                    options.tesselator_delay.first_ms == 2000.0F &&
                    options.tesselator_delay.last_ms == 20.0F &&
                    options.tesselator_delay.steps == 50U &&
                    options.tesselator_delay.direction ==
                        TesselatorDirection::forward_reverse &&
                    options.tesselator_delay.boomerang &&
                    options.tesselator_delay.ramp == TesselatorRamp::pitch &&
                    options.tesselator_delay.speed_percent == 0.0F &&
                    options.tesselator_delay.pitch_semitones == -12.0F &&
                    options.tesselator_delay.hp_filter_hz == 20.0F &&
                    options.tesselator_delay.lp_filter_hz == 20000.0F &&
                    options.tesselator_delay.fx_level_db == -60.0F &&
                    options.tesselator_delay.level_db == 12.0F &&
                    options.tesselator_delay.operation ==
                        TesselatorOperation::mute_all &&
                    options.tesselator_delay.transition_ms == 20.0F,
                "parse all bounded project Tesselator controls")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--tesselator-steps", "4"};
    constexpr std::array<std::string_view, 4U> bad_first{
        "--effect", "tesselator-delay", "--tesselator-first-ms", "19.9"};
    constexpr std::array<std::string_view, 4U> bad_steps{
        "--effect", "tesselator-delay", "--tesselator-steps", "0"};
    constexpr std::array<std::string_view, 4U> bad_direction{
        "--effect", "tesselator-delay", "--tesselator-direction", "sideways"};
    constexpr std::array<std::string_view, 4U> bad_ramp{
        "--effect", "tesselator-delay", "--tesselator-ramp", "pitch-preserving"};
    constexpr std::array<std::string_view, 4U> bad_operation{
        "--effect", "tesselator-delay", "--tesselator-operation", "spill"};
    constexpr std::array<std::string_view, 4U> bad_filter{
        "--effect", "tesselator-delay", "--tesselator-hp-filter-hz", "19"};
    return expect(!parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      error.find("require --effect tesselator-delay") !=
                          std::string::npos &&
                      !parse_wasapi_live_host_options(bad_first, options, error) &&
                      !parse_wasapi_live_host_options(bad_steps, options, error) &&
                      !parse_wasapi_live_host_options(bad_direction, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_ramp, options, error) &&
                      !parse_wasapi_live_host_options(bad_operation, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_filter, options,
                                                      error),
                  "reject Tesselator controls on other effects and invalid values");
}

bool test_tesselator_wasapi_path_and_performance() {
    using tabletfx::TesselatorDelay;
    using tabletfx::TesselatorOperation;
    using tabletfx::TesselatorParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    TesselatorParameters parameters;
    parameters.first_ms = 20.0F;
    parameters.last_ms = 20.0F;
    parameters.steps = 1U;
    parameters.operation = TesselatorOperation::dry_kill;
    parameters.transition_ms = 0.0F;

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::tesselator_delay);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.supported() &&
                    processor.configure_tesselator_delay(parameters) &&
                    !wrong_effect.configure_tesselator_delay(parameters) &&
                    !processor.set_tesselator_delay_enabled(false) &&
                    processor.configure_runtime(runtime) &&
                    !processor.configure_tesselator_delay(parameters) &&
                    processor.set_tesselator_delay_enabled(false),
                "configure Tesselator before startup and gate its live trigger")) {
        return false;
    }

    TesselatorDelay reference(48000.0F, parameters);
    if (!expect(processor.tesselator_delay_memory_bytes() ==
                    reference.memory_bytes() &&
                    reference.memory_bytes() == 768200U,
                "report the preallocated 48 kHz stereo Tesselator history")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> actual{};
    for (std::size_t callback = 0U; callback < 32U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(
                0.12 * std::sin(6.28318530717958647692 * 233.0 *
                                absolute_frame / 48000.0) +
                0.08 * std::sin(6.28318530717958647692 * 1471.0 *
                               absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (std::fabs(actual[sample] - input[sample]) > 1.0e-5F ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "bypassed Tesselator preserves live audio and captures history");
            }
        }
    }

    if (!expect(processor.set_tesselator_delay_enabled(true),
                "trigger the captured Tesselator sequence after pre-roll")) {
        return false;
    }
    reference.set_enabled(true);
    input.fill(0.0F);
    double captured_energy = 0.0;
    for (std::size_t callback = 0U; callback < 16U; ++callback) {
        expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (!std::isfinite(actual[sample]) ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "Tesselator callback output matches shared captured-sequence DSP");
            }
            captured_energy += static_cast<double>(actual[sample]) * actual[sample];
        }
    }
    if (!expect(captured_energy > 1.0e-4 &&
                    !processor.callback_failed() &&
                    processor.set_tesselator_delay_enabled(false),
                "Space release requests a clean Tesselator return to dry input")) {
        return false;
    }
    reference.set_enabled(false);
    expected.fill(0.0F);
    WasapiLiveEffectProcessor::process_callback(
        &processor, expected.data(), 2U, actual.data(), 2U, 128U);
    reference.process(expected, 2U);
    if (!expect(expected == actual && !processor.callback_failed(),
                "Tesselator bypass release returns the live input without errors")) {
        return false;
    }

    constexpr std::size_t kWarmupCallbacks = 512U;
    constexpr std::size_t kTimedCallbacks = 20000U;
    constexpr double kDeadlineUs = 128.0 * 1000000.0 / 48000.0;
    std::array<double, kTimedCallbacks> callback_us{};
    std::array<double, kTimedCallbacks> baseline_callback_us{};
    std::array<double, kTimedCallbacks> incremental_callback_us{};
    std::array<float, 256U> steady_input{};
    steady_input.fill(0.1F);
    WasapiLiveEffectProcessor benchmark_processor(
        WasapiLiveEffectId::tesselator_delay);
    WasapiLiveEffectProcessor baseline_processor(
        WasapiLiveEffectId::peak_limiter);
    const TesselatorParameters benchmark_parameters{};
    if (!expect(benchmark_processor.supported() &&
                    benchmark_processor.configure_tesselator_delay(
                        benchmark_parameters) &&
                    benchmark_processor.configure_runtime(runtime) &&
                    baseline_processor.configure_runtime(runtime),
                "prepare matched baseline for Tesselator CPU measurement")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &benchmark_processor, steady_input.data(), 2U, actual.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            &baseline_processor, steady_input.data(), 2U, actual.data(), 2U,
            128U);
    }
    if (!expect(benchmark_processor.set_tesselator_delay_enabled(true),
                "enable captured-sequence processing for CPU profile")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &benchmark_processor, steady_input.data(), 2U, actual.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            &baseline_processor, steady_input.data(), 2U, actual.data(), 2U,
            128U);
    }
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < kTimedCallbacks; ++callback) {
        const auto measure = [&](WasapiLiveEffectProcessor& target) {
            const auto start = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &target, steady_input.data(), 2U, actual.data(), 2U, 128U);
            const auto stop = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::micro>(stop - start)
                .count();
        };
        if ((callback & 1U) == 0U) {
            baseline_callback_us[callback] = measure(baseline_processor);
            callback_us[callback] = measure(benchmark_processor);
        } else {
            callback_us[callback] = measure(benchmark_processor);
            baseline_callback_us[callback] = measure(baseline_processor);
        }
        incremental_callback_us[callback] =
            callback_us[callback] - baseline_callback_us[callback];
        deadline_misses += callback_us[callback] > kDeadlineUs ? 1U : 0U;
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_us.begin(), callback_us.end());
    std::sort(baseline_callback_us.begin(), baseline_callback_us.end());
    std::sort(incremental_callback_us.begin(), incremental_callback_us.end());
    const auto percentile = [](const auto& values, std::size_t percent) {
        return values[(values.size() * percent + 99U) / 100U - 1U];
    };
    const double route_p50_us = percentile(callback_us, 50U);
    const double route_p95_us = percentile(callback_us, 95U);
    const double route_p99_us = percentile(callback_us, 99U);
    const double route_p999_us =
        callback_us[(callback_us.size() * 999U + 999U) / 1000U - 1U];
    const double route_max_us = callback_us.back();
    std::printf(
        "WASAPI_LIVE_TESSELATOR_BENCH frames=128 sample_rate=48000 "
        "warmup_callbacks=%zu measured_callbacks=%zu deadline_us=%.3f "
        "processor_object_bytes=%zu effect_state_bytes=%zu "
        "host_callback_p50_p95_p99_p999_max_pct=%.4f/%.4f/%.4f/%.4f/%.4f "
        "baseline_p95_pct=%.4f paired_increment_p95_pct=%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        kWarmupCallbacks, kTimedCallbacks, kDeadlineUs,
        sizeof(benchmark_processor),
        benchmark_processor.tesselator_delay_memory_bytes(),
        100.0 * route_p50_us / kDeadlineUs,
        100.0 * route_p95_us / kDeadlineUs,
        100.0 * route_p99_us / kDeadlineUs,
        100.0 * route_p999_us / kDeadlineUs,
        100.0 * route_max_us / kDeadlineUs,
        100.0 * percentile(baseline_callback_us, 95U) / kDeadlineUs,
        100.0 * percentile(incremental_callback_us, 95U) / kDeadlineUs,
        deadline_misses, kTimedCallbacks, allocations_after - allocations_before);
    if (!expect(allocations_before == allocations_after &&
                    deadline_misses == 0U &&
                    !benchmark_processor.callback_failed(),
                "active Tesselator WASAPI callbacks meet deadline without allocation")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false,
                      "decode the existing local Guitar-TECHS stereo DI fixture");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_TESSELATOR_GUITAR_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }

    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::tesselator_delay);
    TesselatorDelay fixture_reference(48000.0F, parameters);
    if (!expect(fixture_processor.supported() &&
                    fixture_processor.configure_tesselator_delay(parameters) &&
                    fixture_processor.configure_runtime(runtime),
                "prepare Tesselator WASAPI route for local guitar DI")) {
        return false;
    }
    double fixture_playback_energy = 0.0;
    double fixture_reference_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        expected = input;
        fixture_reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (std::fabs(actual[sample] - input[sample]) > 1.0e-5F ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "bypassed Tesselator preserves prerecorded guitar while capturing history");
            }
        }
    }

    if (!expect(fixture_processor.set_tesselator_delay_enabled(true),
                "trigger Tesselator playback of the prerecorded guitar capture")) {
        return false;
    }
    fixture_reference.set_enabled(true);
    input.fill(0.0F);
    for (std::size_t callback = 0U; callback < 16U; ++callback) {
        expected = input;
        fixture_reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double value = actual[sample];
            const double error = value - expected[sample];
            fixture_playback_energy += value * value;
            fixture_reference_error_energy += error * error;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_samples_checked =
        static_cast<double>(16U * input.size());
    const double fixture_difference_rms =
        std::sqrt(fixture_playback_energy / fixture_samples_checked);
    const double fixture_reference_error_rms =
        std::sqrt(fixture_reference_error_energy / fixture_samples_checked);
    std::printf(
        "WASAPI_LIVE_TESSELATOR_GUITAR_FIXTURE frames=%zu "
        "captured_playback_rms=%.8f shared_dsp_error_rms=%.8f "
        "callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_difference_rms,
        fixture_reference_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_difference_rms > 1.0e-5 &&
                      fixture_reference_error_rms < 1.0e-5 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "prerecorded guitar capture plays through the WASAPI Tesselator route without callback allocation");
}

bool test_poly_sustain_wasapi_option_parser() {
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;
    using tabletfx::effects::PolySustainOperation;
    using tabletfx::effects::PolySustainParameters;

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 2U> select_args{
        "--effect", "poly-sustain"};
    if (!expect(parse_wasapi_live_host_options(select_args, options, error) &&
                    wasapi_live_effect_id(options.selected_effect) ==
                        "poly-sustain",
                "select existing Poly Sustain ID 91 in the WASAPI host")) {
        return false;
    }
    const PolySustainParameters defaults{};
    if (!expect(options.poly_sustain.interval_semitones ==
                        defaults.interval_semitones &&
                    options.poly_sustain.attack_ms == defaults.attack_ms &&
                    options.poly_sustain.decay_ms == defaults.decay_ms &&
                    options.poly_sustain.fx_level == defaults.fx_level &&
                    options.poly_sustain.level_db == defaults.level_db &&
                    options.poly_sustain.operation == defaults.operation,
                "preserve the existing Poly Sustain parameter defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 14U> bounded_args{
        "--effect", "poly-sustain",
        "--poly-sustain-interval-semitones", "-12",
        "--poly-sustain-attack-ms", "0",
        "--poly-sustain-decay-ms", "10000",
        "--poly-sustain-fx-level", "0",
        "--poly-sustain-level-db", "12",
        "--poly-sustain-operation", "mute-all"};
    if (!expect(parse_wasapi_live_host_options(bounded_args, options, error) &&
                    options.poly_sustain.interval_semitones == -12.0F &&
                    options.poly_sustain.attack_ms == 0.0F &&
                    options.poly_sustain.decay_ms == 10000.0F &&
                    options.poly_sustain.fx_level == 0.0F &&
                    options.poly_sustain.level_db == 12.0F &&
                    options.poly_sustain.operation ==
                        PolySustainOperation::MuteAll,
                "parse bounded Poly Sustain controls without changing their semantics")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--poly-sustain-attack-ms", "250"};
    constexpr std::array<std::string_view, 4U> bad_decay{
        "--effect", "poly-sustain", "--poly-sustain-decay-ms", "10000.1"};
    constexpr std::array<std::string_view, 4U> bad_operation{
        "--effect", "poly-sustain", "--poly-sustain-operation", "spill"};
    return expect(!parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      error.find("require --effect poly-sustain") !=
                          std::string::npos &&
                      !parse_wasapi_live_host_options(bad_decay, options, error) &&
                      !parse_wasapi_live_host_options(
                          bad_operation, options, error),
                  "reject misplaced Poly Sustain controls and out-of-range values");
}

bool test_poly_sustain_wasapi_path_and_performance(
    bool include_performance = true) {
    using tabletfx::PeakLimiter;
    using tabletfx::audio::RealtimeEffectChain;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::effects::PolySustain;
    using tabletfx::effects::PolySustainParameters;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    constexpr double pi = 3.14159265358979323846;
    constexpr double deadline_us = 128.0 * 1000000.0 / 48000.0;
    const PolySustainParameters parameters{};

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::poly_sustain);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.supported() &&
                    processor.configure_poly_sustain(parameters) &&
                    !wrong_effect.configure_poly_sustain(parameters) &&
                    !processor.set_poly_sustain_enabled(false) &&
                    processor.configure_runtime(runtime) &&
                    !processor.configure_poly_sustain(parameters) &&
                    processor.set_poly_sustain_enabled(false),
                "configure Poly Sustain before startup and gate the hold request")) {
        return false;
    }

    PolySustain reference(48000.0F, 2U, parameters);
    if (!expect(processor.poly_sustain_memory_bytes() ==
                    reference.memory_bytes() &&
                    reference.memory_bytes() < 1024U * 1024U,
                "report the existing bounded stereo Poly Sustain state")) {
        return false;
    }
    WasapiLiveEffectProcessor too_high_rate(WasapiLiveEffectId::poly_sustain);
    if (!expect(too_high_rate.supported() &&
                    !too_high_rate.configure_runtime(
                        WasapiRuntimeInfo{96001U, 128U, 2U, 2U}),
                "reject Poly Sustain runtimes above its supported 96 kHz ceiling")) {
        return false;
    }

    RealtimeEffectChain reference_chain;
    PeakLimiter reference_limiter(48000.0F, -1.0F, 80.0F);
    if (!expect(reference_chain.add(reference, false) &&
                    reference_chain.add(reference_limiter, true),
                "prepare a matched dry, Poly Sustain, and safety-limiter reference")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> actual{};
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 48U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(
                0.12 * std::sin(2.0 * pi * 233.0 * absolute_frame / 48000.0) +
                0.08 * std::sin(2.0 * pi * 1471.0 * absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        expected = input;
        if (!reference_chain.process(expected, 2U)) return false;
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (std::fabs(actual[sample] - input[sample]) > 1.0e-5F ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "bypassed Poly Sustain preserves dry input while pre-rolling history");
            }
        }
    }

    if (!expect(processor.set_poly_sustain_enabled(true) &&
                    reference_chain.set_enabled(0U, true),
                "queue a Space hold request for Poly Sustain")) {
        return false;
    }
    if (include_performance) input.fill(0.0F);
    double held_energy = 0.0;
    double first_held_callback_energy = 0.0;
    for (std::size_t callback = 0U; callback < 192U; ++callback) {
        double callback_energy = 0.0;
        expected = input;
        if (!reference_chain.process(expected, 2U)) return false;
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (!std::isfinite(actual[sample]) ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "Poly Sustain hold output matches the shared DSP callback path");
            }
            const double sample_energy =
                static_cast<double>(actual[sample]) * actual[sample];
            held_energy += sample_energy;
            callback_energy += sample_energy;
        }
        if (callback == 0U) {
            first_held_callback_energy = callback_energy;
        }
    }
    if (!expect(held_energy > 1.0e-5 &&
                    (include_performance || first_held_callback_energy > 1.0e-12) &&
                    processor.set_poly_sustain_enabled(false) &&
                    reference_chain.set_enabled(0U, false),
                "Poly Sustain keeps the input continuous when enabled and accepts Space release")) {
        return false;
    }
    input.fill(0.0F);
    expected.fill(0.0F);
    if (!reference_chain.process(expected, 2U)) return false;
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, actual.data(), 2U, 128U);
    double released_energy = 0.0;
    double release_error_energy = 0.0;
    for (std::size_t sample = 0U; sample < input.size(); ++sample) {
        const double value = actual[sample];
        const double error = value - expected[sample];
        released_energy += value * value;
        release_error_energy += error * error;
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(released_energy > 1.0e-8 &&
                    release_error_energy < 1.0e-10 &&
                    allocations_before == allocations_after &&
                    !processor.callback_failed(),
                "Space release emits the existing decay tail with no callback allocation")) {
        return false;
    }

    if (!include_performance) return true;

    constexpr std::size_t warmup_callbacks = 512U;
    constexpr std::size_t measured_callbacks = 20000U;
    std::array<double, measured_callbacks> route_us{};
    std::array<double, measured_callbacks> baseline_us{};
    std::array<double, measured_callbacks> increment_us{};
    std::array<float, 256U> steady_input{};
    steady_input.fill(0.05F);
    WasapiLiveEffectProcessor benchmark(WasapiLiveEffectId::poly_sustain);
    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::peak_limiter);
    if (!expect(benchmark.supported() &&
                    benchmark.configure_poly_sustain(parameters) &&
                    benchmark.configure_runtime(runtime) &&
                    baseline.configure_runtime(runtime),
                "prepare matched baseline and active Poly Sustain callback profiles")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < warmup_callbacks; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &benchmark, steady_input.data(), 2U, actual.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &baseline, steady_input.data(), 2U, actual.data(), 2U, 128U);
    }
    if (!expect(benchmark.set_poly_sustain_enabled(true),
                "enable Poly Sustain after its history ring is pre-filled")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < warmup_callbacks; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &benchmark, steady_input.data(), 2U, actual.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &baseline, steady_input.data(), 2U, actual.data(), 2U, 128U);
    }
    const std::size_t bench_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
        const auto measure = [&](WasapiLiveEffectProcessor& target) {
            const auto start = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &target, steady_input.data(), 2U, actual.data(), 2U, 128U);
            const auto stop = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::micro>(stop - start).count();
        };
        if ((callback & 1U) == 0U) {
            baseline_us[callback] = measure(baseline);
            route_us[callback] = measure(benchmark);
        } else {
            route_us[callback] = measure(benchmark);
            baseline_us[callback] = measure(baseline);
        }
        increment_us[callback] = route_us[callback] - baseline_us[callback];
        deadline_misses += route_us[callback] > deadline_us ? 1U : 0U;
    }
    const std::size_t bench_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(route_us.begin(), route_us.end());
    std::sort(baseline_us.begin(), baseline_us.end());
    std::sort(increment_us.begin(), increment_us.end());
    const auto percentile = [](const auto& values, std::size_t percent) {
        return values[(values.size() * percent + 99U) / 100U - 1U];
    };
    const double route_p50_us = percentile(route_us, 50U);
    const double route_p95_us = percentile(route_us, 95U);
    const double route_p99_us = percentile(route_us, 99U);
    const double route_p999_us =
        route_us[(route_us.size() * 999U + 999U) / 1000U - 1U];
    const double route_max_us = route_us.back();
    std::printf(
        "WASAPI_LIVE_POLY_SUSTAIN_BENCH frames=128 sample_rate=48000 "
        "warmup_callbacks=%zu measured_callbacks=%zu deadline_us=%.3f "
        "processor_object_bytes=%zu effect_state_bytes=%zu "
        "host_callback_p50_p95_p99_p999_max_pct=%.4f/%.4f/%.4f/%.4f/%.4f "
        "baseline_p95_pct=%.4f paired_increment_p95_pct=%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        warmup_callbacks, measured_callbacks, deadline_us, sizeof(benchmark),
        benchmark.poly_sustain_memory_bytes(),
        100.0 * route_p50_us / deadline_us,
        100.0 * route_p95_us / deadline_us,
        100.0 * route_p99_us / deadline_us,
        100.0 * route_p999_us / deadline_us,
        100.0 * route_max_us / deadline_us,
        100.0 * percentile(baseline_us, 95U) / deadline_us,
        100.0 * percentile(increment_us, 95U) / deadline_us,
        deadline_misses, measured_callbacks,
        bench_allocations_after - bench_allocations_before);
    if (!expect(bench_allocations_before == bench_allocations_after &&
                    deadline_misses == 0U && !benchmark.callback_failed(),
                "active Poly Sustain callbacks meet the deadline without allocation")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false,
                      "decode the existing local Guitar-TECHS stereo DI fixture for Poly Sustain");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_POLY_SUSTAIN_GUITAR_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }

    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::poly_sustain);
    PolySustain fixture_reference(48000.0F, 2U, parameters);
    RealtimeEffectChain fixture_reference_chain;
    PeakLimiter fixture_limiter(48000.0F, -1.0F, 80.0F);
    if (!expect(fixture_processor.supported() &&
                    fixture_processor.configure_poly_sustain(parameters) &&
                    fixture_processor.configure_runtime(runtime) &&
                    fixture_reference_chain.add(fixture_reference, false) &&
                    fixture_reference_chain.add(fixture_limiter, true),
                "prepare the Poly Sustain callback for local prerecorded guitar")) {
        return false;
    }
    double fixture_hold_energy = 0.0;
    double fixture_shared_dsp_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        expected = input;
        if (!fixture_reference_chain.process(expected, 2U)) return false;
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (std::fabs(actual[sample] - input[sample]) > 1.0e-5F ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "Poly Sustain WASAPI bypass preserves the prerecorded DI while capturing it");
            }
        }
    }
    if (!expect(fixture_processor.set_poly_sustain_enabled(true) &&
                    fixture_reference_chain.set_enabled(0U, true),
                "trigger Poly Sustain from the captured prerecorded guitar")) {
        return false;
    }
    input.fill(0.0F);
    for (std::size_t callback = 0U; callback < 192U; ++callback) {
        expected = input;
        if (!fixture_reference_chain.process(expected, 2U)) return false;
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double value = actual[sample];
            const double error = value - expected[sample];
            fixture_hold_energy += value * value;
            fixture_shared_dsp_error_energy += error * error;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_samples_checked =
        static_cast<double>(192U * input.size());
    const double fixture_hold_rms =
        std::sqrt(fixture_hold_energy / fixture_samples_checked);
    const double fixture_shared_dsp_error_rms =
        std::sqrt(fixture_shared_dsp_error_energy / fixture_samples_checked);
    std::printf(
        "WASAPI_LIVE_POLY_SUSTAIN_GUITAR_FIXTURE frames=%zu "
        "held_playback_rms=%.8f shared_dsp_error_rms=%.8f "
        "callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_hold_rms,
        fixture_shared_dsp_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_hold_rms > 1.0e-5 &&
                      fixture_shared_dsp_error_rms < 1.0e-5 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "prerecorded guitar produces the shared Poly Sustain output without callback allocation");
}

bool test_prime_bbd_wasapi_option_parser() {
    using tabletfx::PrimeBbdDelayMode;
    using tabletfx::PrimeBbdDelayParameters;
    tabletfx::audio::WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 2U> defaults_arguments{
        "--effect", "prime-bbd-delay"};
    if (!tabletfx::audio::parse_wasapi_live_host_options(
            defaults_arguments, options, error)) {
        return expect(false, "select existing Prime BBD Delay ID 147");
    }
    const PrimeBbdDelayParameters defaults{};
    if (!expect(options.selected_effect ==
                        tabletfx::audio::WasapiLiveEffectId::prime_bbd_delay &&
                    tabletfx::audio::wasapi_live_effect_id(
                        options.selected_effect) == "prime-bbd-delay" &&
                    options.prime_bbd_delay.mode == defaults.mode &&
                    options.prime_bbd_delay.delay_ms == defaults.delay_ms &&
                    options.prime_bbd_delay.feedback == defaults.feedback &&
                    options.prime_bbd_delay.mix == defaults.mix,
                "Prime BBD selection preserves Classic/350 ms/0.35/0.25 defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 10U> bounded_arguments{
        "--effect", "prime-bbd-delay", "--prime-bbd-mode", "mod",
        "--prime-bbd-delay-ms", "1", "--prime-bbd-feedback", "1",
        "--prime-bbd-mix", "0"};
    if (!expect(tabletfx::audio::parse_wasapi_live_host_options(
                    bounded_arguments, options, error) &&
                    options.prime_bbd_delay.mode == PrimeBbdDelayMode::mod &&
                    options.prime_bbd_delay.delay_ms == 1.0F &&
                    options.prime_bbd_delay.feedback == 1.0F &&
                    options.prime_bbd_delay.mix == 0.0F,
                "parse the project Prime BBD bounds and both operating modes")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--prime-bbd-mix", "0.5"};
    constexpr std::array<std::string_view, 4U> bad_delay{
        "--effect", "prime-bbd-delay", "--prime-bbd-delay-ms", "0"};
    constexpr std::array<std::string_view, 4U> bad_feedback{
        "--effect", "prime-bbd-delay", "--prime-bbd-feedback", "1.01"};
    constexpr std::array<std::string_view, 4U> bad_mode{
        "--effect", "prime-bbd-delay", "--prime-bbd-mode", "tape"};
    return expect(!tabletfx::audio::parse_wasapi_live_host_options(
                      wrong_effect, options, error) &&
                      !tabletfx::audio::parse_wasapi_live_host_options(
                          bad_delay, options, error) &&
                      !tabletfx::audio::parse_wasapi_live_host_options(
                          bad_feedback, options, error) &&
                      !tabletfx::audio::parse_wasapi_live_host_options(
                          bad_mode, options, error),
                  "reject misplaced Prime BBD controls and invalid bounds/modes");
}

bool test_prime_bbd_wasapi_path_and_performance() {
    using tabletfx::PeakLimiter;
    using tabletfx::PrimeBbdDelay;
    using tabletfx::PrimeBbdDelayParameters;
    using tabletfx::audio::RealtimeEffectChain;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    constexpr double pi = 3.14159265358979323846;
    constexpr double deadline_us = 128.0 * 1000000.0 / 48000.0;
    const PrimeBbdDelayParameters parameters{};

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::prime_bbd_delay);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.supported() &&
                    processor.configure_prime_bbd_delay(parameters) &&
                    !wrong_effect.configure_prime_bbd_delay(parameters) &&
                    processor.configure_runtime(runtime) &&
                    !processor.configure_prime_bbd_delay(parameters),
                "configure Prime BBD Delay before startup only")) {
        return false;
    }

    PrimeBbdDelay reference(48000.0F, parameters);
    if (!expect(processor.prime_bbd_delay_memory_bytes() ==
                    reference.memory_bytes() &&
                    reference.memory_bytes() >= 700U * 1024U &&
                    reference.memory_bytes() < 1024U * 1024U,
                "report the existing preallocated two-second stereo delay ring")) {
        return false;
    }
    RealtimeEffectChain reference_chain;
    PeakLimiter reference_limiter(48000.0F, -1.0F, 80.0F);
    if (!expect(reference_chain.add(reference, true) &&
                    reference_chain.add(reference_limiter, true),
                "prepare the shared Prime BBD and output-limiter reference")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> actual{};
    double active_difference_energy = 0.0;
    double shared_dsp_error_energy = 0.0;
    std::size_t compared_samples = 0U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 400U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(
                0.08 * std::sin(2.0 * pi * 196.0 * absolute_frame / 48000.0) +
                0.035 * std::sin(2.0 * pi * 1319.0 * absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        expected = input;
        if (!reference_chain.process(expected, 2U)) return false;
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double error = actual[sample] - expected[sample];
            shared_dsp_error_energy += error * error;
            if (callback >= 200U) {
                const double effect_delta = actual[sample] - input[sample];
                active_difference_energy += effect_delta * effect_delta;
                ++compared_samples;
            }
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double effect_delta_rms =
        std::sqrt(active_difference_energy / static_cast<double>(compared_samples));
    const double shared_dsp_error_rms = std::sqrt(
        shared_dsp_error_energy / static_cast<double>(400U * input.size()));
    if (!expect(effect_delta_rms > 1.0e-4 &&
                    shared_dsp_error_rms < 1.0e-6 &&
                    allocations_before == allocations_after &&
                    !processor.callback_failed(),
                "Prime BBD route renders wet delay and matches shared DSP without allocations")) {
        return false;
    }

    constexpr std::size_t warmup_callbacks = 512U;
    constexpr std::size_t measured_callbacks = 20000U;
    std::array<double, measured_callbacks> route_us{};
    std::array<double, measured_callbacks> baseline_us{};
    std::array<double, measured_callbacks> increment_us{};
    std::array<float, 256U> steady_input{};
    steady_input.fill(0.05F);
    WasapiLiveEffectProcessor benchmark(WasapiLiveEffectId::prime_bbd_delay);
    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::peak_limiter);
    if (!expect(benchmark.supported() &&
                    benchmark.configure_prime_bbd_delay(parameters) &&
                    benchmark.configure_runtime(runtime) &&
                    baseline.configure_runtime(runtime),
                "prepare matched limiter baseline and Prime BBD callback profiles")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < warmup_callbacks; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &benchmark, steady_input.data(), 2U, actual.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &baseline, steady_input.data(), 2U, actual.data(), 2U, 128U);
    }
    const std::size_t bench_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
        const auto measure = [&](WasapiLiveEffectProcessor& target) {
            const auto start = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &target, steady_input.data(), 2U, actual.data(), 2U, 128U);
            const auto stop = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::micro>(stop - start).count();
        };
        if ((callback & 1U) == 0U) {
            baseline_us[callback] = measure(baseline);
            route_us[callback] = measure(benchmark);
        } else {
            route_us[callback] = measure(benchmark);
            baseline_us[callback] = measure(baseline);
        }
        increment_us[callback] = route_us[callback] - baseline_us[callback];
        deadline_misses += route_us[callback] > deadline_us ? 1U : 0U;
    }
    const std::size_t bench_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(route_us.begin(), route_us.end());
    std::sort(baseline_us.begin(), baseline_us.end());
    std::sort(increment_us.begin(), increment_us.end());
    const auto percentile = [](const auto& values, std::size_t percent) {
        return values[(values.size() * percent + 99U) / 100U - 1U];
    };
    const double route_p50_us = percentile(route_us, 50U);
    const double route_p95_us = percentile(route_us, 95U);
    const double route_p99_us = percentile(route_us, 99U);
    const double route_p999_us =
        route_us[(route_us.size() * 999U + 999U) / 1000U - 1U];
    std::printf(
        "WASAPI_LIVE_PRIME_BBD_DELAY_BENCH frames=128 sample_rate=48000 "
        "warmup_callbacks=%zu measured_callbacks=%zu deadline_us=%.3f "
        "processor_object_bytes=%zu effect_state_bytes=%zu "
        "host_callback_p50_p95_p99_p999_max_pct=%.4f/%.4f/%.4f/%.4f/%.4f "
        "baseline_p95_pct=%.4f paired_increment_p95_pct=%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        warmup_callbacks, measured_callbacks, deadline_us, sizeof(benchmark),
        benchmark.prime_bbd_delay_memory_bytes(),
        100.0 * route_p50_us / deadline_us,
        100.0 * route_p95_us / deadline_us,
        100.0 * route_p99_us / deadline_us,
        100.0 * route_p999_us / deadline_us,
        100.0 * route_us.back() / deadline_us,
        100.0 * percentile(baseline_us, 95U) / deadline_us,
        100.0 * percentile(increment_us, 95U) / deadline_us,
        deadline_misses, measured_callbacks,
        bench_allocations_after - bench_allocations_before);
    if (!expect(bench_allocations_before == bench_allocations_after &&
                    deadline_misses == 0U && !benchmark.callback_failed(),
                "Prime BBD callbacks meet deadline without allocation")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false, "decode local Guitar-TECHS DI fixture for Prime BBD Delay");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_PRIME_BBD_DELAY_GUITAR_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }
    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::prime_bbd_delay);
    PrimeBbdDelay fixture_reference(48000.0F, parameters);
    RealtimeEffectChain fixture_chain;
    PeakLimiter fixture_limiter(48000.0F, -1.0F, 80.0F);
    if (!expect(fixture_processor.configure_prime_bbd_delay(parameters) &&
                    fixture_processor.configure_runtime(runtime) &&
                    fixture_chain.add(fixture_reference, true) &&
                    fixture_chain.add(fixture_limiter, true),
                "prepare WASAPI and shared DSP for local guitar DI")) {
        return false;
    }
    double fixture_wet_energy = 0.0;
    double fixture_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        expected = input;
        if (!fixture_chain.process(expected, 2U)) return false;
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double error = actual[sample] - expected[sample];
            fixture_error_energy += error * error;
            const double wet = actual[sample] - input[sample];
            fixture_wet_energy += wet * wet;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_samples_count =
        static_cast<double>(fixture_samples.size());
    const double fixture_wet_rms =
        std::sqrt(fixture_wet_energy / fixture_samples_count);
    const double fixture_shared_dsp_error_rms =
        std::sqrt(fixture_error_energy / fixture_samples_count);
    std::printf(
        "WASAPI_LIVE_PRIME_BBD_DELAY_GUITAR_FIXTURE frames=%zu "
        "wet_difference_rms=%.8f shared_dsp_error_rms=%.8f "
        "callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_wet_rms,
        fixture_shared_dsp_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_wet_rms > 1.0e-4 &&
                      fixture_shared_dsp_error_rms < 1.0e-6 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "prerecorded guitar produces the shared Prime BBD output without allocation");
}

bool test_studio_pan_delay_wasapi_option_parser() {
    using tabletfx::StudioDelayModMode;
    using tabletfx::StudioDelayPanMode;
    using tabletfx::StudioDelayTapDivision;
    using tabletfx::StudioPanDelayParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 2U> default_arguments{
        "--effect", "studio-pan-delay"};
    const StudioPanDelayParameters defaults{};
    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("studio-pan-delay", effect) &&
                    effect == WasapiLiveEffectId::studio_pan_delay &&
                    wasapi_live_effect_id(effect) == "studio-pan-delay" &&
                    parse_wasapi_live_host_options(
                        default_arguments, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::studio_pan_delay &&
                    options.studio_pan_delay.delay_time_ms ==
                        defaults.delay_time_ms &&
                    options.studio_pan_delay.feedback == defaults.feedback &&
                    options.studio_pan_delay.mix == defaults.mix &&
                    options.studio_pan_delay.pan_rate_hz ==
                        defaults.pan_rate_hz &&
                    options.studio_pan_delay.mod_rate_hz ==
                        defaults.mod_rate_hz &&
                    !options.studio_pan_delay.tempo_sync &&
                    !options.studio_pan_delay.bypass &&
                    !options.studio_pan_delay.spillover,
                "select Studio Pan Delay ID 123 with existing project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 22U> configured_arguments{
        "--effect", "studio-pan-delay",
        "--studio-pan-delay-time-ms", "2000",
        "--studio-pan-delay-tempo-sync", "on",
        "--studio-pan-delay-tempo-bpm", "240",
        "--studio-pan-delay-tap-division", "dotted-sixty-fourth",
        "--studio-pan-delay-feedback", "0.9",
        "--studio-pan-delay-mix", "0",
        "--studio-pan-delay-mod-mode", "triggered",
        "--studio-pan-delay-pan-mode", "envelope",
        "--studio-pan-delay-spillover", "on",
        "--studio-pan-delay-bypass", "bypassed"};
    if (!expect(parse_wasapi_live_host_options(
                    configured_arguments, options, error) &&
                    options.studio_pan_delay.delay_time_ms == 2000.0F &&
                    options.studio_pan_delay.tempo_sync &&
                    options.studio_pan_delay.tempo_bpm == 240.0F &&
                    options.studio_pan_delay.tap_division ==
                        StudioDelayTapDivision::DottedSixtyFourth &&
                    options.studio_pan_delay.feedback == 0.9F &&
                    options.studio_pan_delay.mix == 0.0F &&
                    options.studio_pan_delay.mod_mode ==
                        StudioDelayModMode::Triggered &&
                    options.studio_pan_delay.pan_mode ==
                        StudioDelayPanMode::Envelope &&
                    options.studio_pan_delay.spillover &&
                    options.studio_pan_delay.bypass,
                "parse Studio Pan Delay beat, modulation, pan, and bypass controls")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--studio-pan-delay-mix", "0.5"};
    constexpr std::array<std::string_view, 4U> bad_time{
        "--effect", "studio-pan-delay", "--studio-pan-delay-time-ms", "2001"};
    constexpr std::array<std::string_view, 4U> bad_division{
        "--effect", "studio-pan-delay", "--studio-pan-delay-tap-division", "free"};
    constexpr std::array<std::string_view, 4U> bad_bypass{
        "--effect", "studio-pan-delay", "--studio-pan-delay-bypass", "on"};
    return expect(!parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      !parse_wasapi_live_host_options(bad_time, options, error) &&
                      !parse_wasapi_live_host_options(bad_division, options, error) &&
                      !parse_wasapi_live_host_options(bad_bypass, options, error),
                  "reject misplaced Studio Pan Delay options and invalid values");
}

bool test_studio_pan_delay_wasapi_path_and_performance() {
    using tabletfx::PeakLimiter;
    using tabletfx::StudioPanDelay;
    using tabletfx::StudioPanDelayParameters;
    using tabletfx::audio::RealtimeEffectChain;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    constexpr double deadline_us = 128.0 * 1000000.0 / 48000.0;
    const StudioPanDelayParameters parameters{};
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::studio_pan_delay);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.supported() &&
                    processor.configure_studio_pan_delay(parameters) &&
                    !wrong_effect.configure_studio_pan_delay(parameters) &&
                    processor.configure_runtime(runtime) &&
                    !processor.configure_studio_pan_delay(parameters),
                "configure Studio Pan Delay before WASAPI startup only")) {
        return false;
    }

    StudioPanDelay reference(48000.0F, parameters);
    if (!expect(processor.studio_pan_delay_memory_bytes() ==
                    reference.memory_bytes() &&
                    processor.studio_pan_delay_memory_bytes() >=
                        700U * 1024U &&
                    processor.studio_pan_delay_memory_bytes() <
                        1024U * 1024U &&
                    reference.fixed_latency_frames() == 0U,
                "report preallocated two-second stereo ring and zero dry-path latency")) {
        return false;
    }

    RealtimeEffectChain reference_chain;
    PeakLimiter reference_limiter(48000.0F, -1.0F, 80.0F);
    if (!expect(reference_chain.add(reference, true) &&
                    reference_chain.add(reference_limiter, true),
                "prepare matching Studio Pan Delay reference chain")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> actual{};
    constexpr double pi = 3.14159265358979323846;
    double difference_energy = 0.0;
    double shared_dsp_error_energy = 0.0;
    std::size_t compared_samples = 0U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 400U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(
                0.08 * std::sin(2.0 * pi * 196.0 * absolute_frame / 48000.0) +
                0.035 * std::sin(2.0 * pi * 659.0 * absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        expected = input;
        if (!reference_chain.process(expected, 2U)) return false;
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double error = actual[sample] - expected[sample];
            shared_dsp_error_energy += error * error;
            if (callback >= 200U) {
                const double effect_delta = actual[sample] - input[sample];
                difference_energy += effect_delta * effect_delta;
                ++compared_samples;
            }
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double wet_difference_rms =
        std::sqrt(difference_energy / static_cast<double>(compared_samples));
    const double shared_dsp_error_rms = std::sqrt(
        shared_dsp_error_energy / static_cast<double>(400U * input.size()));
    if (!expect(wet_difference_rms > 1.0e-4 &&
                    shared_dsp_error_rms < 1.0e-6 &&
                    allocations_before == allocations_after &&
                    !processor.callback_failed(),
                "Studio Pan Delay renders wet output and matches shared DSP without allocation")) {
        return false;
    }

    StudioPanDelayParameters bypass_parameters = parameters;
    bypass_parameters.bypass = true;
    WasapiLiveEffectProcessor bypass_processor(
        WasapiLiveEffectId::studio_pan_delay);
    if (!expect(bypass_processor.configure_studio_pan_delay(bypass_parameters) &&
                    bypass_processor.configure_runtime(runtime),
                "prepare project Studio Pan Delay bypass path")) {
        return false;
    }
    input.fill(0.025F);
    const std::size_t bypass_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &bypass_processor, input.data(), 2U, actual.data(), 2U, 128U);
    const std::size_t bypass_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(std::all_of(actual.begin(), actual.end(), [](float sample) {
                    return std::fabs(sample - 0.025F) < 1.0e-6F;
                }) &&
                    bypass_allocations_before == bypass_allocations_after &&
                    !bypass_processor.callback_failed(),
                "WASAPI Studio Pan Delay hard bypass passes dry input without allocation")) {
        return false;
    }

    tabletfx::audio::TapTempoEstimator tap_estimator;
    unsigned tapped_bpm = 0U;
    if (!expect(tap_estimator.tap(10000U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::first_tap &&
                    tap_estimator.tap(10500U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::accepted &&
                    tapped_bpm == 120U &&
                    tap_estimator.tap(10970U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::accepted &&
                    tapped_bpm == 124U &&
                    tap_estimator.tap(11460U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::accepted &&
                    tapped_bpm == 122U &&
                    tap_estimator.tap(11960U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::accepted &&
                    tapped_bpm == 121U &&
                    tap_estimator.tap(12430U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::accepted &&
                    tapped_bpm == 125U,
                "Windows tap tempo uses 200–3,000 ms bounds and rolling median of four intervals")) {
        return false;
    }
    tabletfx::audio::TapTempoEstimator interval_bounds;
    if (!expect(interval_bounds.tap(0U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::first_tap &&
                    interval_bounds.tap(199U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::too_fast &&
                    interval_bounds.tap(399U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::accepted &&
                    tapped_bpm == 300U &&
                    interval_bounds.tap(3400U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::too_slow,
                "tap tempo accepts exact 300 BPM boundary and rejects slow taps")) {
        return false;
    }
    interval_bounds.reset();
    if (!expect(interval_bounds.tap(0U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::first_tap &&
                    interval_bounds.tap(3000U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::accepted &&
                    tapped_bpm == 20U &&
                    interval_bounds.tap(6201U, tapped_bpm) ==
                        tabletfx::audio::TapTempoResult::too_slow,
                "tap tempo accepts exact 20 BPM boundary and rejects stale taps")) {
        return false;
    }

    StudioPanDelayParameters tap_parameters = parameters;
    tap_parameters.tempo_sync = true;
    tap_parameters.tempo_bpm = 100.0F;
    WasapiLiveEffectProcessor tap_processor(
        WasapiLiveEffectId::studio_pan_delay);
    WasapiLiveEffectProcessor tap_wrong_effect(
        WasapiLiveEffectId::peak_limiter);
    if (!expect(tap_processor.configure_studio_pan_delay(tap_parameters) &&
                    tap_processor.configure_runtime(runtime) &&
                    !tap_wrong_effect.set_studio_pan_delay_tap_tempo_bpm(120.0F) &&
                    !tap_wrong_effect.set_project_tap_tempo_bpm(120.0F) &&
                    !tap_processor.set_studio_pan_delay_tap_tempo_bpm(19.0F) &&
                    !tap_processor.set_studio_pan_delay_tap_tempo_bpm(301.0F) &&
                    !tap_processor.set_project_tap_tempo_bpm(19.0F) &&
                    !tap_processor.set_project_tap_tempo_bpm(301.0F) &&
                    tap_processor.set_project_tap_tempo_bpm(120.0F),
                "queue bounded shared Studio Pan Delay Project Tempo without blocking")) {
        return false;
    }
    StudioPanDelayParameters tapped_reference_parameters = parameters;
    tapped_reference_parameters.tempo_sync = true;
    tapped_reference_parameters.tempo_bpm = 120.0F;
    StudioPanDelay tapped_reference(48000.0F, tapped_reference_parameters);
    RealtimeEffectChain tapped_reference_chain;
    PeakLimiter tapped_reference_limiter(48000.0F, -1.0F, 80.0F);
    if (!expect(tapped_reference_chain.add(tapped_reference, true) &&
                    tapped_reference_chain.add(tapped_reference_limiter, true),
                "prepare 120 BPM Studio Pan Delay tap reference")) {
        return false;
    }
    input.fill(0.0F);
    for (std::size_t callback = 0U; callback < 12U; ++callback) {
        expected = input;
        if (!tapped_reference_chain.process(expected, 2U)) return false;
        WasapiLiveEffectProcessor::process_callback(
            &tap_processor, input.data(), 2U, actual.data(), 2U, 128U);
    }
    double tapped_error_energy = 0.0;
    double tapped_wet_energy = 0.0;
    const std::size_t tapped_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 400U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(
                0.08 * std::sin(2.0 * pi * 220.0 * absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        expected = input;
        if (!tapped_reference_chain.process(expected, 2U)) return false;
        WasapiLiveEffectProcessor::process_callback(
            &tap_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double error = actual[sample] - expected[sample];
            tapped_error_energy += error * error;
            const double wet = actual[sample] - input[sample];
            tapped_wet_energy += wet * wet;
        }
    }
    const std::size_t tapped_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double tapped_error_rms = std::sqrt(
        tapped_error_energy / static_cast<double>(400U * input.size()));
    const double tapped_wet_rms = std::sqrt(
        tapped_wet_energy / static_cast<double>(400U * input.size()));
    if (!expect(tapped_error_rms < 1.0e-6 && tapped_wet_rms > 1.0e-4 &&
                    tapped_allocations_before == tapped_allocations_after &&
                    !tap_processor.callback_failed(),
                "queued tap tempo retargets the active delay and callback stays allocation-free")) {
        return false;
    }

    constexpr std::size_t warmup_callbacks = 256U;
    constexpr std::size_t measured_callbacks = 10000U;
    std::array<double, measured_callbacks> route_us{};
    std::array<double, measured_callbacks> baseline_us{};
    std::array<float, 256U> steady_input{};
    steady_input.fill(0.05F);
    WasapiLiveEffectProcessor benchmark(WasapiLiveEffectId::studio_pan_delay);
    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::peak_limiter);
    if (!expect(benchmark.configure_studio_pan_delay(parameters) &&
                    benchmark.configure_runtime(runtime) &&
                    baseline.configure_runtime(runtime),
                "prepare paired Studio Pan Delay and limiter benchmark routes")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < warmup_callbacks; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &benchmark, steady_input.data(), 2U, actual.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &baseline, steady_input.data(), 2U, actual.data(), 2U, 128U);
    }
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
        const auto measure = [&](WasapiLiveEffectProcessor& target) {
            const auto start = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &target, steady_input.data(), 2U, actual.data(), 2U, 128U);
            const auto stop = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::micro>(stop - start).count();
        };
        if ((callback & 1U) == 0U) {
            baseline_us[callback] = measure(baseline);
            route_us[callback] = measure(benchmark);
        } else {
            route_us[callback] = measure(benchmark);
            baseline_us[callback] = measure(baseline);
        }
        deadline_misses += route_us[callback] > deadline_us ? 1U : 0U;
    }
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(route_us.begin(), route_us.end());
    std::sort(baseline_us.begin(), baseline_us.end());
    const auto percentile = [](const auto& values, std::size_t percent) {
        return values[(values.size() * percent + 99U) / 100U - 1U];
    };
    const double route_p95_pct = 100.0 * percentile(route_us, 95U) / deadline_us;
    const double route_p99_pct = 100.0 * percentile(route_us, 99U) / deadline_us;
    const double baseline_p95_pct =
        100.0 * percentile(baseline_us, 95U) / deadline_us;
    std::printf(
        "WASAPI_LIVE_STUDIO_PAN_DELAY_BENCH frames=128 sample_rate=48000 "
        "measured_callbacks=%zu deadline_us=%.3f effect_state_bytes=%zu "
        "callback_p95_p99_max_pct=%.4f/%.4f/%.4f baseline_p95_pct=%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        measured_callbacks, deadline_us,
        benchmark.studio_pan_delay_memory_bytes(), route_p95_pct,
        route_p99_pct, 100.0 * route_us.back() / deadline_us,
        baseline_p95_pct, deadline_misses, measured_callbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    if (!expect(route_p95_pct < 10.0 &&
                    benchmark_allocations_before == benchmark_allocations_after &&
                    !benchmark.callback_failed() && !baseline.callback_failed(),
                "Studio Pan Delay stays under 10% p95 callback budget with no callback allocations")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false,
                      "decode local Guitar-TECHS stereo DI for Studio Pan Delay");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_STUDIO_PAN_DELAY_GUITAR_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }
    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::studio_pan_delay);
    StudioPanDelay fixture_reference(48000.0F, parameters);
    RealtimeEffectChain fixture_reference_chain;
    PeakLimiter fixture_limiter(48000.0F, -1.0F, 80.0F);
    if (!expect(fixture_processor.configure_studio_pan_delay(parameters) &&
                    fixture_processor.configure_runtime(runtime) &&
                    fixture_reference_chain.add(fixture_reference, true) &&
                    fixture_reference_chain.add(fixture_limiter, true),
                "prepare Studio Pan Delay for local prerecorded guitar")) {
        return false;
    }
    double fixture_wet_energy = 0.0;
    double fixture_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        expected = input;
        if (!fixture_reference_chain.process(expected, 2U)) return false;
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double error = actual[sample] - expected[sample];
            fixture_error_energy += error * error;
            const double wet = actual[sample] - input[sample];
            fixture_wet_energy += wet * wet;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_sample_count =
        static_cast<double>(fixture_samples.size());
    const double fixture_wet_rms =
        std::sqrt(fixture_wet_energy / fixture_sample_count);
    const double fixture_error_rms =
        std::sqrt(fixture_error_energy / fixture_sample_count);
    std::printf(
        "WASAPI_LIVE_STUDIO_PAN_DELAY_GUITAR_FIXTURE frames=%zu "
        "wet_difference_rms=%.8f shared_dsp_error_rms=%.8f "
        "callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_wet_rms, fixture_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_wet_rms > 1.0e-4 && fixture_error_rms < 1.0e-6 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "prerecorded guitar produces shared Studio Pan Delay output without allocation");
}

bool test_stadium_feedbacker_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;
    using tabletfx::effects::FeedbackerDryKill;
    using tabletfx::effects::FeedbackerParameters;
    using tabletfx::effects::FeedbackerType;

    WasapiLiveHostOptions options;
    std::string error;
    const FeedbackerParameters defaults;
    if (!expect(!options.stadium_feedbacker_enabled &&
                    options.stadium_feedbacker.type == defaults.type &&
                    options.stadium_feedbacker.feedback_gain ==
                        defaults.feedback_gain &&
                    options.stadium_feedbacker.dry_kill == defaults.dry_kill,
                "Windows Feedbacker starts bypassed with project defaults")) {
        return false;
    }
    constexpr std::array<std::string_view, 2U> args{
        "--effect", "stadium-feedbacker"};
    return expect(parse_wasapi_live_host_options(args, options, error) &&
                      options.selected_effect ==
                          WasapiLiveEffectId::stadium_feedbacker &&
                      !options.stadium_feedbacker_enabled &&
                      wasapi_live_effect_id(options.selected_effect) ==
                          "stadium-feedbacker",
                  "select the project Feedbacker route by stable effect ID");
}

bool test_stadium_feedbacker_controls() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::effects::FeedbackerDryKill;
    using tabletfx::effects::FeedbackerType;

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 22U> valid_args{
        "--effect", "stadium-feedbacker",
        "--feedbacker-enabled", "on",
        "--feedbacker-type", "octave-up",
        "--feedbacker-feedback-gain", "1",
        "--feedbacker-attack-ms", "2000",
        "--feedbacker-release-ms", "5000",
        "--feedbacker-dry-kill", "always",
        "--feedbacker-dry-level", "0",
        "--feedbacker-silence-threshold-db", "0",
        "--feedbacker-onset-threshold-db", "-6",
        "--feedbacker-offset-threshold-db", "36"};
    if (!expect(parse_wasapi_live_host_options(valid_args, options, error) &&
                    options.stadium_feedbacker_enabled &&
                    options.stadium_feedbacker.type == FeedbackerType::OctaveUp &&
                    options.stadium_feedbacker.feedback_gain == 1.0F &&
                    options.stadium_feedbacker.attack_ms == 2000.0F &&
                    options.stadium_feedbacker.release_ms == 5000.0F &&
                    options.stadium_feedbacker.dry_kill == FeedbackerDryKill::Always &&
                    options.stadium_feedbacker.dry_level == 0.0F &&
                    options.stadium_feedbacker.silence_threshold_db == 0.0F &&
                    options.stadium_feedbacker.onset_threshold_db == -6.0F &&
                    options.stadium_feedbacker.offset_threshold_db == 36.0F,
                "parse bounded project Feedbacker controls")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--feedbacker-enabled", "on"};
    constexpr std::array<std::string_view, 4U> unsupported_retrigger_mode{
        "--effect", "stadium-feedbacker", "--feedbacker-type", "random-trigger"};
    constexpr std::array<std::string_view, 4U> bad_gain{
        "--effect", "stadium-feedbacker", "--feedbacker-feedback-gain", "1.01"};
    constexpr std::array<std::string_view, 4U> bad_release{
        "--effect", "stadium-feedbacker", "--feedbacker-release-ms", "5000.1"};
    constexpr std::array<std::string_view, 4U> bad_onset{
        "--effect", "stadium-feedbacker", "--feedbacker-onset-threshold-db", "-72.1"};
    return expect(!parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      error.find("require --effect stadium-feedbacker") !=
                          std::string::npos &&
                      !parse_wasapi_live_host_options(unsupported_retrigger_mode,
                                                      options, error) &&
                      !parse_wasapi_live_host_options(bad_gain, options, error) &&
                      !parse_wasapi_live_host_options(bad_release, options, error) &&
                      !parse_wasapi_live_host_options(bad_onset, options, error),
                  "reject Feedbacker controls on other effects, unavailable retrigger mode, and out-of-range values");
}

bool test_stadium_feedbacker_wasapi_path() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::effects::Feedbacker;
    using tabletfx::effects::FeedbackerDryKill;
    using tabletfx::effects::FeedbackerParameters;
    using tabletfx::effects::FeedbackerType;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    FeedbackerParameters parameters;
    parameters.type = FeedbackerType::Unison;
    parameters.feedback_gain = 0.32F;
    parameters.attack_ms = 0.0F;
    parameters.release_ms = 250.0F;
    parameters.dry_kill = FeedbackerDryKill::On;
    parameters.onset_threshold_db = -48.0F;

    WasapiLiveEffectProcessor bypassed(WasapiLiveEffectId::stadium_feedbacker);
    if (!expect(bypassed.supported() &&
                    bypassed.configure_stadium_feedbacker(
                        FeedbackerParameters{}, false) &&
                    bypassed.configure_runtime(runtime) &&
                    bypassed.stadium_feedbacker_memory_bytes() ==
                        sizeof(Feedbacker),
                "prepare safe-default bypassed Feedbacker route and report exact state")) {
        return false;
    }
    std::array<float, 256U> input{};
    std::array<float, 256U> actual{};
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        input[frame * 2U] = 0.1F;
        input[frame * 2U + 1U] = -0.1F;
    }
    WasapiLiveEffectProcessor::process_callback(
        &bypassed, input.data(), 2U, actual.data(), 2U, 128U);
    if (!expect(actual == input && !bypassed.callback_failed(),
                "default-disabled Feedbacker route is transparent")) {
        return false;
    }

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::stadium_feedbacker);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.configure_stadium_feedbacker(parameters, true) &&
                    !wrong_effect.configure_stadium_feedbacker(parameters, true) &&
                    processor.configure_runtime(runtime) &&
                    !processor.configure_stadium_feedbacker(parameters, true),
                "configure active Feedbacker only before WASAPI startup")) {
        return false;
    }

    Feedbacker reference(48000.0F, 2U, parameters);
    if (!expect(processor.stadium_feedbacker_memory_bytes() ==
                    reference.memory_bytes() &&
                    reference.memory_bytes() == sizeof(Feedbacker),
                "report exact fixed Feedbacker state")) {
        return false;
    }

    std::array<float, 256U> expected{};
    double changed_energy = 0.0;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 40U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(
                0.16 * std::sin(6.28318530717958647692 * 220.0 *
                                absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (!std::isfinite(actual[sample]) ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "Windows Feedbacker callback matches shared DSP");
            }
            const double delta =
                static_cast<double>(actual[sample]) - input[sample];
            changed_energy += delta * delta;
        }
        if (!expect(!processor.callback_failed(),
                    "Feedbacker WASAPI callback remains valid")) {
            return false;
        }
    }
    if (!expect(changed_energy > 1.0e-3 &&
                    allocation_count.load(std::memory_order_relaxed) ==
                        allocations_before,
                "active Feedbacker generates a voice without callback allocation")) {
        return false;
    }

    constexpr std::size_t kTimedCallbacks = 1024U;
    constexpr double kDeadlineUs = 128.0 * 1000000.0 / 48000.0;
    std::array<double, kTimedCallbacks> callback_us{};
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < kTimedCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        const auto stop = std::chrono::steady_clock::now();
        callback_us[callback] =
            std::chrono::duration<double, std::micro>(stop - start).count();
        deadline_misses += callback_us[callback] > kDeadlineUs ? 1U : 0U;
    }
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_us.begin(), callback_us.end());
    const auto percentile_us = [&](std::size_t percentile) {
        return callback_us[(callback_us.size() * percentile + 99U) / 100U - 1U];
    };
    std::printf(
        "WASAPI_LIVE_FEEDBACKER_BENCH frames=128 sample_rate=48000 "
        "deadline_us=%.3f processor_object_bytes=%zu effect_state_bytes=%zu "
        "host_callback_p50_p95_p99_max_pct=%.4f/%.4f/%.4f/%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        kDeadlineUs, sizeof(processor), processor.stadium_feedbacker_memory_bytes(),
        100.0 * percentile_us(50U) / kDeadlineUs,
        100.0 * percentile_us(95U) / kDeadlineUs,
        100.0 * percentile_us(99U) / kDeadlineUs,
        100.0 * callback_us.back() / kDeadlineUs, deadline_misses,
        kTimedCallbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    if (!expect(benchmark_allocations_before == benchmark_allocations_after &&
                    !processor.callback_failed(),
                "measured Feedbacker host callbacks stay allocation-free")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false,
                      "decode the existing local Guitar-TECHS stereo DI fixture");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_FEEDBACKER_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }

    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::stadium_feedbacker);
    if (!expect(fixture_processor.configure_stadium_feedbacker(parameters, true) &&
                    fixture_processor.configure_runtime(runtime),
                "prepare active Feedbacker route for local guitar DI")) {
        return false;
    }
    Feedbacker fixture_reference(48000.0F, 2U, parameters);
    double fixture_changed_energy = 0.0;
    double fixture_reference_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        expected = input;
        fixture_reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double dry_difference =
                static_cast<double>(actual[sample]) - input[sample];
            const double reference_error =
                static_cast<double>(actual[sample]) - expected[sample];
            fixture_changed_energy += dry_difference * dry_difference;
            fixture_reference_error_energy += reference_error * reference_error;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_samples_count =
        static_cast<double>(fixture_samples.size());
    const double fixture_difference_rms =
        std::sqrt(fixture_changed_energy / fixture_samples_count);
    const double fixture_reference_error_rms =
        std::sqrt(fixture_reference_error_energy / fixture_samples_count);
    std::printf(
        "WASAPI_LIVE_FEEDBACKER_GUITAR_FIXTURE frames=%zu "
        "difference_rms=%.8f shared_dsp_error_rms=%.8f callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_difference_rms,
        fixture_reference_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_difference_rms > 1.0e-5 &&
                      fixture_reference_error_rms < 1.0e-5 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "local guitar DI matches shared Feedbacker output without callback allocation");
}

bool test_tube_bias_tremolo_option_parser() {
    using tabletfx::DelayDivision;
    using tabletfx::ToneMasterTubeBiasTremoloParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    const auto defaults = ToneMasterTubeBiasTremoloParameters{};
    if (!expect(options.tone_master_tube_bias_tremolo.speed_hz ==
                        defaults.speed_hz &&
                    options.tone_master_tube_bias_tremolo.tap_division ==
                        defaults.tap_division &&
                    !options.tone_master_tube_bias_tremolo.tempo_sync &&
                    options.tone_master_tube_bias_tremolo.tempo_bpm ==
                        defaults.tempo_bpm &&
                    options.tone_master_tube_bias_tremolo.intensity ==
                        defaults.intensity &&
                    options.tone_master_tube_bias_tremolo.level_db ==
                        defaults.level_db,
                "Windows Tube Bias Tremolo starts with project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> default_args{
        "--effect", "tone-master-tube-bias-tremolo"};
    if (!expect(parse_wasapi_live_host_options(default_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::tone_master_tube_bias_tremolo &&
                    options.tone_master_tube_bias_tremolo.speed_hz == 4.0F &&
                    !options.tone_master_tube_bias_tremolo.tempo_sync &&
                    options.tone_master_tube_bias_tremolo.intensity == 0.55F &&
                    options.tone_master_tube_bias_tremolo.level_db == 0.0F,
                "select Tube Bias Tremolo using its project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 14U> valid_args{
        "--effect", "tone-master-tube-bias-tremolo",
        "--tube-bias-speed-hz", "20",
        "--tube-bias-tempo-sync", "on",
        "--tube-bias-tempo-bpm", "300",
        "--tube-bias-tap-division", "eighth-triplet",
        "--tube-bias-intensity", "1",
        "--tube-bias-level-db", "12"};
    if (!expect(parse_wasapi_live_host_options(valid_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::tone_master_tube_bias_tremolo &&
                    options.tone_master_tube_bias_tremolo.speed_hz == 20.0F &&
                    options.tone_master_tube_bias_tremolo.tempo_sync &&
                    options.tone_master_tube_bias_tremolo.tempo_bpm == 300.0F &&
                    options.tone_master_tube_bias_tremolo.tap_division ==
                        DelayDivision::eighth_triplet &&
                    options.tone_master_tube_bias_tremolo.intensity == 1.0F &&
                    options.tone_master_tube_bias_tremolo.level_db == 12.0F,
                "parse bounded project Tube Bias Tremolo controls")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--tube-bias-intensity", "0.5"};
    constexpr std::array<std::string_view, 4U> bad_speed{
        "--effect", "tone-master-tube-bias-tremolo",
        "--tube-bias-speed-hz", "20.1"};
    constexpr std::array<std::string_view, 4U> bad_sync{
        "--effect", "tone-master-tube-bias-tremolo",
        "--tube-bias-tempo-sync", "sometimes"};
    constexpr std::array<std::string_view, 4U> bad_division{
        "--effect", "tone-master-tube-bias-tremolo",
        "--tube-bias-tap-division", "quarterish"};
    constexpr std::array<std::string_view, 4U> bad_intensity{
        "--effect", "tone-master-tube-bias-tremolo",
        "--tube-bias-intensity", "1.01"};
    constexpr std::array<std::string_view, 4U> bad_level{
        "--effect", "tone-master-tube-bias-tremolo",
        "--tube-bias-level-db", "-24.1"};
    return expect(!parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      error.find("require --effect tone-master-tube-bias-tremolo") !=
                          std::string::npos &&
                      !parse_wasapi_live_host_options(bad_speed, options, error) &&
                      !parse_wasapi_live_host_options(bad_sync, options, error) &&
                      !parse_wasapi_live_host_options(bad_division, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_intensity, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_level, options, error),
                  "reject Tube Bias Tremolo controls on other effects and outside project bounds");
}

bool test_tube_bias_tremolo_wasapi_path() {
    using tabletfx::ToneMasterTubeBiasTremolo;
    using tabletfx::ToneMasterTubeBiasTremoloParameters;
    using tabletfx::DelayDivision;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    ToneMasterTubeBiasTremoloParameters parameters;
    parameters.speed_hz = 5.5F;
    parameters.tap_division = DelayDivision::eighth;
    parameters.tempo_sync = true;
    parameters.tempo_bpm = 96.0F;
    parameters.intensity = 0.7F;
    parameters.level_db = -12.0F;

    WasapiLiveEffectProcessor processor(
        WasapiLiveEffectId::tone_master_tube_bias_tremolo);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(processor.supported() &&
                    processor.configure_tone_master_tube_bias_tremolo(parameters) &&
                    !wrong_effect.configure_tone_master_tube_bias_tremolo(
                        parameters) &&
                    processor.configure_runtime(runtime) &&
                    !processor.configure_tone_master_tube_bias_tremolo(parameters),
                "configure Tube Bias Tremolo before WASAPI callback startup only")) {
        return false;
    }

    ToneMasterTubeBiasTremolo reference(48000.0F, parameters);
    if (!expect(processor.tone_master_tube_bias_tremolo_memory_bytes() ==
                    reference.memory_bytes() &&
                    reference.memory_bytes() == sizeof(ToneMasterTubeBiasTremolo),
                "report exact fixed Tube Bias Tremolo state")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> actual{};
    double changed_energy = 0.0;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 40U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const double phase =
                6.28318530717958647692 * absolute_frame / 48000.0;
            input[frame * 2U] =
                static_cast<float>(0.17 * std::sin(phase * 173.0));
            input[frame * 2U + 1U] =
                static_cast<float>(0.13 * std::cos(phase * 311.0));
        }
        expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (!std::isfinite(actual[sample]) ||
                std::fabs(actual[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "Windows callback output matches shared Tube Bias Tremolo DSP");
            }
            const double delta =
                static_cast<double>(actual[sample]) - input[sample];
            changed_energy += delta * delta;
        }
        if (!expect(!processor.callback_failed(),
                    "Tube Bias Tremolo WASAPI callback remains valid")) {
            return false;
        }
    }
    if (!expect(changed_energy > 1.0e-4 &&
                    allocation_count.load(std::memory_order_relaxed) ==
                        allocations_before,
                "Tube Bias Tremolo changes audio without callback allocation")) {
        return false;
    }

    constexpr std::size_t kTimedCallbacks = 1024U;
    constexpr double kDeadlineUs = 128.0 * 1000000.0 / 48000.0;
    std::array<double, kTimedCallbacks> callback_us{};
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::size_t deadline_misses = 0U;
    for (std::size_t callback = 0U; callback < kTimedCallbacks; ++callback) {
        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, actual.data(), 2U, 128U);
        const auto stop = std::chrono::steady_clock::now();
        callback_us[callback] =
            std::chrono::duration<double, std::micro>(stop - start).count();
        deadline_misses += callback_us[callback] > kDeadlineUs ? 1U : 0U;
    }
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(callback_us.begin(), callback_us.end());
    const auto percentile_us = [&](std::size_t percentile) {
        return callback_us[(callback_us.size() * percentile + 99U) / 100U - 1U];
    };
    std::printf(
        "WASAPI_LIVE_TUBE_BIAS_TREMOLO_BENCH frames=128 "
        "sample_rate=48000 deadline_us=%.3f processor_object_bytes=%zu "
        "effect_state_bytes=%zu host_callback_p50_p95_p99_max_pct=%.4f/%.4f/%.4f/%.4f "
        "deadline_misses=%zu/%zu callback_allocations=%zu\n",
        kDeadlineUs, sizeof(processor),
        processor.tone_master_tube_bias_tremolo_memory_bytes(),
        100.0 * percentile_us(50U) / kDeadlineUs,
        100.0 * percentile_us(95U) / kDeadlineUs,
        100.0 * percentile_us(99U) / kDeadlineUs,
        100.0 * callback_us.back() / kDeadlineUs,
        deadline_misses, kTimedCallbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    if (!expect(benchmark_allocations_before == benchmark_allocations_after &&
                    !processor.callback_failed(),
                "measured Tube Bias Tremolo host callbacks stay allocation-free")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false,
                      "decode the existing local Guitar-TECHS stereo DI fixture");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_TUBE_BIAS_TREMOLO_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }

    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::tone_master_tube_bias_tremolo);
    if (!expect(fixture_processor.configure_tone_master_tube_bias_tremolo(
                    parameters) &&
                    fixture_processor.configure_runtime(runtime),
                "prepare Tube Bias Tremolo host route for local guitar DI")) {
        return false;
    }
    ToneMasterTubeBiasTremolo fixture_reference(48000.0F, parameters);
    double fixture_changed_energy = 0.0;
    double fixture_reference_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        expected = input;
        fixture_reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, actual.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double dry_difference =
                static_cast<double>(actual[sample]) - input[sample];
            const double reference_error =
                static_cast<double>(actual[sample]) - expected[sample];
            fixture_changed_energy += dry_difference * dry_difference;
            fixture_reference_error_energy += reference_error * reference_error;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_sample_count =
        static_cast<double>(fixture_samples.size());
    const double fixture_difference_rms =
        std::sqrt(fixture_changed_energy / fixture_sample_count);
    const double fixture_reference_error_rms =
        std::sqrt(fixture_reference_error_energy / fixture_sample_count);
    std::printf(
        "WASAPI_LIVE_TUBE_BIAS_TREMOLO_GUITAR_FIXTURE frames=%zu "
        "difference_rms=%.8f shared_dsp_error_rms=%.8f callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_difference_rms,
        fixture_reference_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_difference_rms > 1.0e-5 &&
                      fixture_reference_error_rms < 1.0e-5 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "local guitar DI matches shared Tube Bias Tremolo output without callback allocation");
}

bool test_pitch_sequence_option_parser() {
    using tabletfx::DelayDivision;
    using tabletfx::DelayTimeMode;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;
    using tabletfx::effects::PitchSequenceStepMode;

    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(!options.pitch_sequence.run &&
                    options.pitch_sequence.steps == 4U &&
                    options.pitch_sequence.semitones[0] == 0 &&
                    options.pitch_sequence.semitones[1] == 7 &&
                    options.pitch_sequence.semitones[2] == 12 &&
                    options.pitch_sequence.semitones[3] == 7 &&
                    options.pitch_sequence.time_mode ==
                        DelayTimeMode::milliseconds &&
                    options.pitch_sequence.division == DelayDivision::quarter &&
                    options.pitch_sequence.free_step_ms == 250.0F &&
                    options.pitch_sequence.tempo_bpm == 120.0F &&
                    options.pitch_sequence.glide_ms == 15.0F &&
                    options.pitch_sequence.glitch_depth_semitones == 7U &&
                    options.pitch_sequence.glitch_interval_ms == 40.0F &&
                    options.pitch_sequence.freeze_window_ms == 80.0F &&
                    options.pitch_sequence.mix == 1.0F &&
                    options.pitch_sequence.level == 1.0F,
                "Windows Pitch Sequence keeps the safe stopped project defaults")) {
        return false;
    }

    constexpr std::array<std::string_view, 38U> args{
        "--effect", "pitch-sequence",
        "--pitch-sequence-run", "on",
        "--pitch-sequence-steps", "3",
        "--pitch-sequence-step", "1", "-5", "pitch",
        "--pitch-sequence-step", "2", "7", "glitch",
        "--pitch-sequence-step", "3", "12", "freeze",
        "--pitch-sequence-time-mode", "sync",
        "--pitch-sequence-division", "eighth-triplet",
        "--pitch-sequence-free-step-ms", "180",
        "--pitch-sequence-tempo-bpm", "96",
        "--pitch-sequence-glide-ms", "40",
        "--pitch-sequence-glitch-depth-semitones", "4",
        "--pitch-sequence-glitch-interval-ms", "25",
        "--pitch-sequence-freeze-window-ms", "50",
        "--pitch-sequence-mix-percent", "60",
        "--pitch-sequence-level-percent", "80"};
    if (!expect(parse_wasapi_live_host_options(args, options, error) &&
                    wasapi_live_effect_id(options.selected_effect) ==
                        "pitch-sequence" &&
                    options.pitch_sequence.run &&
                    options.pitch_sequence.steps == 3U &&
                    options.pitch_sequence.semitones[0] == -5 &&
                    options.pitch_sequence.mode[0] ==
                        PitchSequenceStepMode::Pitch &&
                    options.pitch_sequence.semitones[1] == 7 &&
                    options.pitch_sequence.mode[1] ==
                        PitchSequenceStepMode::Glitch &&
                    options.pitch_sequence.semitones[2] == 12 &&
                    options.pitch_sequence.mode[2] ==
                        PitchSequenceStepMode::Freeze &&
                    options.pitch_sequence.time_mode ==
                        DelayTimeMode::tempo_sync &&
                    options.pitch_sequence.division ==
                        DelayDivision::eighth_triplet &&
                    options.pitch_sequence.free_step_ms == 180.0F &&
                    options.pitch_sequence.tempo_bpm == 96.0F &&
                    options.pitch_sequence.glide_ms == 40.0F &&
                    options.pitch_sequence.glitch_depth_semitones == 4U &&
                    options.pitch_sequence.glitch_interval_ms == 25.0F &&
                    options.pitch_sequence.freeze_window_ms == 50.0F &&
                    options.pitch_sequence.mix == 0.6F &&
                    options.pitch_sequence.level == 0.8F,
                "parse Windows Pitch Sequence selection and controls")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--pitch-sequence-run", "on"};
    constexpr std::array<std::string_view, 4U> bad_step_count{
        "--effect", "pitch-sequence", "--pitch-sequence-steps", "17"};
    constexpr std::array<std::string_view, 6U> bad_step_shift{
        "--effect", "pitch-sequence", "--pitch-sequence-step", "1", "13", "pitch"};
    constexpr std::array<std::string_view, 6U> bad_step_mode{
        "--effect", "pitch-sequence", "--pitch-sequence-step", "1", "0", "scale"};
    constexpr std::array<std::string_view, 4U> bad_glide{
        "--effect", "pitch-sequence", "--pitch-sequence-glide-ms", "251"};
    return expect(!parse_wasapi_live_host_options(wrong_effect, options, error) &&
                      error.find("require --effect pitch-sequence") !=
                          std::string::npos &&
                      !parse_wasapi_live_host_options(bad_step_count, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_step_shift, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_step_mode, options,
                                                      error) &&
                      !parse_wasapi_live_host_options(bad_glide, options, error),
                  "reject Pitch Sequence controls on other effects and out-of-range values");
}

bool test_pitch_sequence_wasapi_path() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::effects::PitchSequence;
    using tabletfx::effects::PitchSequenceParameters;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    PitchSequenceParameters parameters;
    parameters.run = true;
    parameters.steps = 1U;
    parameters.semitones[0] = 7;
    parameters.glide_ms = 0.0F;
    parameters.level = 0.25F;

    WasapiLiveEffectProcessor stopped(WasapiLiveEffectId::pitch_sequence);
    WasapiLiveEffectProcessor active(WasapiLiveEffectId::pitch_sequence);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(stopped.supported() && active.supported() &&
                    stopped.configure_pitch_sequence(
                        PitchSequenceParameters{}) &&
                    active.configure_pitch_sequence(parameters) &&
                    !wrong_effect.configure_pitch_sequence(parameters) &&
                    stopped.configure_runtime(runtime) &&
                    active.configure_runtime(runtime) &&
                    !active.configure_pitch_sequence(parameters),
                "prepare a stopped default and active Pitch Sequence before WASAPI startup")) {
        return false;
    }

    WasapiLiveEffectProcessor too_high(WasapiLiveEffectId::pitch_sequence);
    if (!expect(too_high.configure_pitch_sequence(parameters) &&
                    !too_high.configure_runtime(
                        WasapiRuntimeInfo{96001U, 128U, 2U, 2U}) &&
                    !too_high.ready(),
                "reject Pitch Sequence above its 96 kHz project limit")) {
        return false;
    }

    PitchSequence reference(48000.0F, 2U, parameters);
    const std::size_t state_bytes = active.pitch_sequence_memory_bytes();
    if (!expect(state_bytes > 0U &&
                    stopped.pitch_sequence_memory_bytes() == 0U &&
                    state_bytes == reference.memory_bytes() &&
                    std::abs(reference.pitch_shifter_latency_ms() -
                             5.3333335F) < 0.001F,
                "report Pitch Sequence state and its existing algorithmic latency")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> stopped_output{};
    std::array<float, 256U> active_output{};
    std::array<float, 256U> expected{};
    double changed_energy = 0.0;
    const std::size_t callback_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 24U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(0.12 * std::sin(
                6.28318530717958647692 * 220.0 * absolute_frame /
                static_cast<double>(runtime.sample_rate_hz)));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &stopped, input.data(), 2U, stopped_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &active, input.data(), 2U, active_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            if (stopped_output[sample] != input[sample] ||
                std::abs(active_output[sample] - expected[sample]) > 1.0e-5F) {
                return expect(false,
                              "Windows callback preserves stopped identity and matches shared Pitch Sequence DSP");
            }
            const double delta =
                static_cast<double>(active_output[sample]) - input[sample];
            changed_energy += delta * delta;
        }
    }
    const std::size_t callback_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(changed_energy > 1.0e-3 &&
                    callback_allocations_before == callback_allocations_after &&
                    !stopped.callback_failed() && !active.callback_failed(),
                "active Pitch Sequence changes callback audio without allocation")) {
        return false;
    }

    constexpr std::size_t kMeasuredCallbacks = 1536U;
    constexpr std::size_t kWarmupCallbacks = 128U;
    constexpr std::size_t kPairedBatches = 32U;
    constexpr std::size_t kCallbacksPerPairedBatch = 64U;
    std::array<double, kMeasuredCallbacks> stopped_us{};
    std::array<double, kMeasuredCallbacks> active_us{};
    std::array<double, kMeasuredCallbacks> core_us{};
    std::array<double, kPairedBatches> paired_core_us{};
    std::array<double, kPairedBatches> paired_host_us{};
    std::array<double, kPairedBatches> paired_wrapper_us{};
    PitchSequence core_benchmark(48000.0F, 2U, parameters);
    std::array<float, 256U> benchmark_input{};
    std::array<float, 256U> benchmark_stopped_output{};
    std::array<float, 256U> benchmark_active_output{};
    std::array<float, 256U> benchmark_core_audio{};
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        const float sample = 0.1F * std::sin(
            6.28318530717958647692F * 220.0F *
            static_cast<float>(frame) / 48000.0F);
        benchmark_input[frame * 2U] = sample;
        benchmark_input[frame * 2U + 1U] = sample;
    }
    for (std::size_t callback = 0U; callback < kWarmupCallbacks; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &stopped, benchmark_input.data(), 2U,
            benchmark_stopped_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &active, benchmark_input.data(), 2U,
            benchmark_active_output.data(), 2U, 128U);
        benchmark_core_audio = benchmark_input;
        core_benchmark.process(benchmark_core_audio, 2U);
    }
    std::size_t stopped_deadline_misses = 0U;
    std::size_t active_deadline_misses = 0U;
    std::size_t core_deadline_misses = 0U;
    const double deadline_us =
        static_cast<double>(runtime.max_block_frames) * 1000000.0 /
        static_cast<double>(runtime.sample_rate_hz);
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        auto measure = [&](WasapiLiveEffectProcessor& processor,
                           std::array<float, 256U>& output) {
            const auto start = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &processor, benchmark_input.data(), 2U, output.data(), 2U,
                128U);
            const auto stop = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::micro>(stop - start)
                .count();
        };
        auto measure_core = [&]() {
            benchmark_core_audio = benchmark_input;
            const auto start = std::chrono::steady_clock::now();
            core_benchmark.process(benchmark_core_audio, 2U);
            const auto stop = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::micro>(stop - start)
                .count();
        };
        if ((callback & 1U) == 0U) {
            stopped_us[callback] = measure(stopped, benchmark_stopped_output);
            core_us[callback] = measure_core();
            active_us[callback] = measure(active, benchmark_active_output);
        } else {
            active_us[callback] = measure(active, benchmark_active_output);
            core_us[callback] = measure_core();
            stopped_us[callback] = measure(stopped, benchmark_stopped_output);
        }
        stopped_deadline_misses += stopped_us[callback] > deadline_us ? 1U : 0U;
        active_deadline_misses += active_us[callback] > deadline_us ? 1U : 0U;
        core_deadline_misses += core_us[callback] > deadline_us ? 1U : 0U;
    }
    // Pair longer core and host batches to reduce timer noise in the wrapper
    // estimate. This still measures the processor callback wrapper, not the
    // operating-system WASAPI endpoint, COM, or device scheduling overhead.
    for (std::size_t batch = 0U; batch < kPairedBatches; ++batch) {
        const auto measure_core_batch = [&]() {
            const auto start = std::chrono::steady_clock::now();
            for (std::size_t callback = 0U;
                 callback < kCallbacksPerPairedBatch; ++callback) {
                benchmark_core_audio = benchmark_input;
                core_benchmark.process(benchmark_core_audio, 2U);
            }
            const auto stop = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::micro>(stop - start)
                       .count() /
                   static_cast<double>(kCallbacksPerPairedBatch);
        };
        const auto measure_host_batch = [&]() {
            const auto start = std::chrono::steady_clock::now();
            for (std::size_t callback = 0U;
                 callback < kCallbacksPerPairedBatch; ++callback) {
                WasapiLiveEffectProcessor::process_callback(
                    &active, benchmark_input.data(), 2U,
                    benchmark_active_output.data(), 2U, 128U);
            }
            const auto stop = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::micro>(stop - start)
                       .count() /
                   static_cast<double>(kCallbacksPerPairedBatch);
        };
        if ((batch & 1U) == 0U) {
            paired_core_us[batch] = measure_core_batch();
            paired_host_us[batch] = measure_host_batch();
        } else {
            paired_host_us[batch] = measure_host_batch();
            paired_core_us[batch] = measure_core_batch();
        }
        paired_wrapper_us[batch] =
            paired_host_us[batch] - paired_core_us[batch];
    }
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(stopped_us.begin(), stopped_us.end());
    std::sort(active_us.begin(), active_us.end());
    std::sort(core_us.begin(), core_us.end());
    std::sort(paired_core_us.begin(), paired_core_us.end());
    std::sort(paired_host_us.begin(), paired_host_us.end());
    std::sort(paired_wrapper_us.begin(), paired_wrapper_us.end());
    const auto p50 = [](const auto& values) {
        return values[values.size() / 2U];
    };
    const auto p95 = [](const auto& values) {
        return values[(values.size() * 95U + 99U) / 100U - 1U];
    };
    const auto p99 = [](const auto& values) {
        return values[(values.size() * 99U + 99U) / 100U - 1U];
    };
    std::printf(
        "WASAPI_LIVE_PITCH_SEQUENCE_BENCH frames=128 sample_rate=48000 "
        "deadline_us=%.3f processor_object_bytes=%zu pitch_sequence_state_bytes=%zu "
        "algorithmic_latency_ms=%.3f stopped_p50_p95_pct=%.4f/%.4f "
        "core_dsp_p50_p95_p99_max_pct=%.4f/%.4f/%.4f/%.4f "
        "active_p50_p95_p99_max_pct=%.4f/%.4f/%.4f/%.4f "
        "paired_batch_core_host_p50_us=%.4f/%.4f "
        "paired_wrapper_p50_p95_us=%.4f/%.4f "
        "paired_wrapper_p50_p95_pct=%.4f/%.4f "
        "deadline_misses_stopped_core_active=%zu/%zu/%zu callback_allocations=%zu\n",
        deadline_us, sizeof(active), state_bytes,
        reference.pitch_shifter_latency_ms(),
        100.0 * p50(stopped_us) / deadline_us,
        100.0 * p95(stopped_us) / deadline_us,
        100.0 * p50(core_us) / deadline_us,
        100.0 * p95(core_us) / deadline_us,
        100.0 * p99(core_us) / deadline_us,
        100.0 * core_us.back() / deadline_us,
        100.0 * p50(active_us) / deadline_us,
        100.0 * p95(active_us) / deadline_us,
        100.0 * p99(active_us) / deadline_us,
        100.0 * active_us.back() / deadline_us,
        p50(paired_core_us), p50(paired_host_us),
        p50(paired_wrapper_us), p95(paired_wrapper_us),
        100.0 * p50(paired_wrapper_us) / deadline_us,
        100.0 * p95(paired_wrapper_us) / deadline_us,
        stopped_deadline_misses, core_deadline_misses, active_deadline_misses,
        benchmark_allocations_after - benchmark_allocations_before);
    if (!expect(benchmark_allocations_before == benchmark_allocations_after &&
                    !stopped.callback_failed() && !active.callback_failed(),
                "measured stopped/active callbacks stay allocation-free")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found)) {
        return expect(false,
                      "decode the existing local Guitar-TECHS 24-bit stereo DI fixture");
    }
    if (!fixture_found) {
        std::puts("WASAPI_LIVE_PITCH_SEQUENCE_FIXTURE_SKIPPED reason=local Guitar-TECHS fixture unavailable");
        return true;
    }

    WasapiLiveEffectProcessor fixture_processor(
        WasapiLiveEffectId::pitch_sequence);
    PitchSequence fixture_reference(48000.0F, 2U, parameters);
    if (!expect(fixture_processor.configure_pitch_sequence(parameters) &&
                    fixture_processor.configure_runtime(runtime),
                "prepare the actual host callback with local Guitar-TECHS DI audio")) {
        return false;
    }
    double fixture_difference_energy = 0.0;
    double fixture_reference_error_energy = 0.0;
    const std::size_t fixture_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < fixture_samples.size();
         offset += input.size()) {
        std::copy_n(fixture_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        expected = input;
        fixture_reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &fixture_processor, input.data(), 2U, active_output.data(), 2U,
            128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double delta =
                static_cast<double>(active_output[sample]) - input[sample];
            const double reference_error =
                static_cast<double>(active_output[sample]) - expected[sample];
            fixture_difference_energy += delta * delta;
            fixture_reference_error_energy += reference_error * reference_error;
        }
    }
    const std::size_t fixture_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double fixture_sample_count =
        static_cast<double>(fixture_samples.size());
    const double fixture_difference_rms =
        std::sqrt(fixture_difference_energy / fixture_sample_count);
    const double fixture_reference_error_rms =
        std::sqrt(fixture_reference_error_energy / fixture_sample_count);
    std::printf(
        "WASAPI_LIVE_PITCH_SEQUENCE_GUITAR_FIXTURE frames=%zu "
        "difference_rms=%.8f shared_dsp_error_rms=%.8f callback_allocations=%zu\n",
        fixture_samples.size() / 2U, fixture_difference_rms,
        fixture_reference_error_rms,
        fixture_allocations_after - fixture_allocations_before);
    return expect(fixture_difference_rms > 1.0e-4 &&
                      fixture_reference_error_rms < 1.0e-5 &&
                      fixture_allocations_before == fixture_allocations_after &&
                      !fixture_processor.callback_failed(),
                  "local guitar DI produces the shared Pitch Sequence output in the WASAPI processor callback without allocation");
}

bool test_formant_filter_wasapi_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(!options.formant_filter.control_expression_enabled &&
                    options.formant_filter.control_expression_position == 0.0F,
                "Formant Filter Windows host keeps expression disabled at heel by default")) {
        return false;
    }

    constexpr std::array<std::string_view, 5U> expression_args{
        "--effect", "formant-filter",
        "--formant-filter-control-expression",
        "--formant-filter-expression-position", "0.75"};
    if (!expect(parse_wasapi_live_host_options(expression_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::formant_filter &&
                    options.formant_filter.control_expression_enabled &&
                    options.formant_filter.three_vowel_morph &&
                    options.formant_filter.control_expression_position == 0.75F,
                "parse the static software expression position for Formant Filter")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> out_of_range_args{
        "--effect", "formant-filter",
        "--formant-filter-expression-position", "1.01"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--formant-filter-expression-position", "0.5"};
    return expect(!parse_wasapi_live_host_options(out_of_range_args, options, error) &&
                      !parse_wasapi_live_host_options(wrong_effect_args, options, error),
                  "reject out-of-range Formant expression and use on another effect");
}

bool test_formant_filter_wasapi_path() {
    using tabletfx::FormantFilter;
    using tabletfx::FormantFilterParameters;
    using tabletfx::FormantVowel;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    FormantFilterParameters expression_parameters;
    expression_parameters.three_vowel_morph = true;
    expression_parameters.start_vowel = FormantVowel::aaa;
    expression_parameters.middle_vowel = FormantVowel::iii;
    expression_parameters.end_vowel = FormantVowel::ooo;
    expression_parameters.control_expression_enabled = true;
    expression_parameters.control_expression_position = 0.75F;
    FormantFilterParameters manual_parameters = expression_parameters;
    manual_parameters.control_expression_enabled = false;
    manual_parameters.control_percent = 75.0F;

    WasapiLiveEffectProcessor expression(WasapiLiveEffectId::formant_filter);
    WasapiLiveEffectProcessor manual(WasapiLiveEffectId::formant_filter);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(expression.configure_formant_filter(expression_parameters) &&
                    manual.configure_formant_filter(manual_parameters) &&
                    !wrong_effect.configure_formant_filter(expression_parameters) &&
                    expression.configure_runtime(runtime) &&
                    manual.configure_runtime(runtime) &&
                    expression.formant_filter_memory_bytes() ==
                        manual.formant_filter_memory_bytes() &&
                    expression.formant_filter_memory_bytes() ==
                        sizeof(FormantFilter),
                "prepare Formant Filter Windows callbacks with fixed effect state")) {
        return false;
    }

    std::vector<float> fixture_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(fixture_samples, fixture_found) ||
        !fixture_found) {
        return expect(false,
                      "load local prerecorded Guitar-TECHS DI for Formant Windows route");
    }

    FormantFilter reference(48000.0F, expression_parameters);
    std::array<float, 256U> input{};
    std::array<float, 256U> expression_output{};
    std::array<float, 256U> manual_output{};
    double difference_energy = 0.0;
    double shared_dsp_error_energy = 0.0;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset + input.size() <= fixture_samples.size();
         offset += input.size()) {
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            input[sample] = fixture_samples[offset + sample] * 0.1F;
        }
        auto expected = input;
        reference.process(expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &expression, input.data(), 2U, expression_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &manual, input.data(), 2U, manual_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double expression_manual_error =
                static_cast<double>(expression_output[sample]) - manual_output[sample];
            const double reference_error =
                static_cast<double>(expression_output[sample]) - expected[sample];
            const double effect_delta =
                static_cast<double>(expression_output[sample]) - input[sample];
            difference_energy += effect_delta * effect_delta;
            shared_dsp_error_energy += reference_error * reference_error;
            if (std::abs(expression_manual_error) > 1.0e-6) {
                return expect(false,
                              "software expression matches equivalent manual Control in Windows callback");
            }
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double sample_count = static_cast<double>(fixture_samples.size());
    const double effect_difference_rms = std::sqrt(difference_energy / sample_count);
    const double shared_dsp_error_rms =
        std::sqrt(shared_dsp_error_energy / sample_count);
    std::printf(
        "WASAPI_FORMANT_FILTER_GUITAR_FIXTURE frames=%zu "
        "effect_difference_rms=%.8f shared_dsp_error_rms=%.8f "
        "effect_state_bytes=%zu callback_allocations=%zu\n",
        fixture_samples.size() / 2U, effect_difference_rms,
        shared_dsp_error_rms, expression.formant_filter_memory_bytes(),
        allocations_after - allocations_before);
    return expect(effect_difference_rms > 1.0e-5 &&
                      shared_dsp_error_rms < 1.0e-6 &&
                      allocations_before == allocations_after &&
                      !expression.callback_failed() &&
                      !manual.callback_failed(),
                  "local guitar DI follows shared Formant DSP without callback allocations");
}

bool test_compressor_external_sidechain_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(!options.compressor_external_sidechain,
                "Compressor keeps block input as the Windows host default")) {
        return false;
    }
    constexpr std::array<std::string_view, 4U> external_args{
        "--effect", "compressor",
        "--compressor-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> block_args{
        "--effect", "compressor",
        "--compressor-sidechain-source", "block-input"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--compressor-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> invalid_source_args{
        "--effect", "compressor",
        "--compressor-sidechain-source", "instrument"};
    if (!expect(parse_wasapi_live_host_options(external_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::compressor &&
                    options.compressor_external_sidechain,
                "parse external right-channel detector selection") ||
        !expect(parse_wasapi_live_host_options(block_args, options, error) &&
                    !options.compressor_external_sidechain,
                "parse the default block-input detector selection") ||
        !expect(!parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_source_args, options, error),
                "reject external detector routing on another effect or unknown source")) {
        return false;
    }
    return true;
}

bool test_compressor_external_sidechain_wasapi_path() {
    using tabletfx::Compressor;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::compressor);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor mono_input(WasapiLiveEffectId::compressor);
    constexpr WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};
    if (!expect(processor.configure_compressor_external_sidechain(true) &&
                    !wrong_effect.configure_compressor_external_sidechain(true) &&
                    mono_input.configure_compressor_external_sidechain(true) &&
                    processor.configure_runtime(stereo_runtime) &&
                    !mono_input.configure_runtime(mono_runtime),
                "prepare same-device stereo sidechain and reject mono capture")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    std::array<float, 256U> expected{};
    std::array<float, 128U> detector{};
    for (std::size_t frame = 0U; frame < detector.size(); ++frame) {
        input[frame * 2U] = 0.1F;
        input[frame * 2U + 1U] = 0.7F;
        expected[frame * 2U] = 0.1F;
        expected[frame * 2U + 1U] = 0.1F;
        detector[frame] = 0.7F;
    }
    Compressor reference(48000.0F);
    reference.process_with_detector(expected, 2U, detector, 1U);

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, 128U);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    double difference_energy = 0.0;
    for (std::size_t sample = 0U; sample < output.size(); ++sample) {
        const double difference = static_cast<double>(output[sample]) -
                                  expected[sample];
        difference_energy += difference * difference;
    }
    const double difference_rms =
        std::sqrt(difference_energy / static_cast<double>(output.size()));
    std::printf(
        "WASAPI_COMPRESSOR_EXTERNAL_SIDECHAIN frames=128 "
        "difference_rms=%.9f fixed_detector_scratch_bytes=%zu "
        "callback_allocations=%zu\n",
        difference_rms, sizeof(float) * WasapiLiveEffectProcessor::kMaxCallbackFrames,
        allocations_after - allocations_before);
    return expect(difference_rms < 1.0e-6 && output.back() < input.back() &&
                      allocations_before == allocations_after &&
                      !processor.callback_failed(),
                  "WASAPI external detector matches shared Compressor DSP without allocations");
}

bool test_pedal_compressor_sidechain_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 0U> defaults{};
    constexpr std::array<std::string_view, 2U> default_pedal_args{
        "--effect", "pedal-compressor"};
    constexpr std::array<std::string_view, 4U> external_args{
        "--effect", "pedal-compressor",
        "--pedal-compressor-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> block_args{
        "--effect", "pedal-compressor",
        "--pedal-compressor-sidechain-source", "block-input"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--pedal-compressor-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> invalid_source_args{
        "--effect", "pedal-compressor",
        "--pedal-compressor-sidechain-source", "instrument"};
    if (!expect(parse_wasapi_live_host_options(defaults, options, error) &&
                    !options.pedal_compressor_external_sidechain,
                "Pedal Compressor keeps Block Input as its Windows default") ||
        !expect(parse_wasapi_live_host_options(default_pedal_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::pedal_compressor &&
                    !options.pedal_compressor_external_sidechain,
                "selecting Pedal Compressor without a route keeps Block Input") ||
        !expect(parse_wasapi_live_host_options(external_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::pedal_compressor &&
                    options.pedal_compressor_external_sidechain,
                "parse project Pedal Compressor External Right routing") ||
        !expect(parse_wasapi_live_host_options(block_args, options, error) &&
                    !options.pedal_compressor_external_sidechain,
                "parse Pedal Compressor Block Input routing") ||
        !expect(!parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_source_args, options, error),
                "reject Pedal Compressor routing on another effect or unknown source")) {
        return false;
    }
    return true;
}

bool test_pedal_compressor_external_sidechain_wasapi_path_and_performance() {
    using tabletfx::PedalCompressor;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    WasapiLiveEffectProcessor routed(WasapiLiveEffectId::pedal_compressor);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor mono_input(WasapiLiveEffectId::pedal_compressor);
    constexpr WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};
    if (!expect(routed.configure_pedal_compressor_external_sidechain(true) &&
                    !wrong_effect.configure_pedal_compressor_external_sidechain(true) &&
                    mono_input.configure_pedal_compressor_external_sidechain(true) &&
                    routed.configure_runtime(stereo_runtime) &&
                    !mono_input.configure_runtime(mono_runtime),
                "prepare Pedal Compressor External Right and reject mono capture")) {
        return false;
    }

    constexpr std::size_t frames = 128U;
    std::array<float, frames * 2U> input{};
    std::array<float, frames * 2U> expected{};
    std::array<float, frames * 2U> output{};
    std::array<float, frames> detector{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        input[frame * 2U] = 0.005F;
        input[frame * 2U + 1U] = 0.5F;
        expected[frame * 2U] = 0.005F;
        expected[frame * 2U + 1U] = 0.005F;
        detector[frame] = 0.5F;
    }
    PedalCompressor reference(48000.0F);
    reference.process_with_detector(expected, 2U, detector, 1U);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &routed, input.data(), 2U, output.data(), 2U,
        static_cast<std::uint32_t>(frames));
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);

    double difference_squares = 0.0;
    double stereo_error = 0.0;
    for (std::size_t sample = 0U; sample < output.size(); ++sample) {
        const double difference = static_cast<double>(output[sample]) - expected[sample];
        difference_squares += difference * difference;
    }
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        stereo_error = std::max(stereo_error, static_cast<double>(std::abs(
            output[frame * 2U] - output[frame * 2U + 1U])));
    }
    const double difference_rms = std::sqrt(
        difference_squares / static_cast<double>(output.size()));
    if (!expect(difference_rms < 1.0e-6 && stereo_error < 1.0e-6 &&
                    output.back() < input.back() * 0.5F &&
                    allocations_before == allocations_after &&
                    !routed.callback_failed(),
                "WASAPI Pedal Compressor follows the synchronized Right detector with linked stereo gain and no callback allocations")) {
        return false;
    }

    WasapiLiveEffectProcessor silent_external(
        WasapiLiveEffectId::pedal_compressor);
    WasapiLiveEffectProcessor block_input(
        WasapiLiveEffectId::pedal_compressor);
    std::array<float, frames * 2U> silent_input{};
    std::array<float, frames * 2U> silent_output{};
    std::array<float, frames * 2U> block_signal{};
    std::array<float, frames * 2U> block_expected{};
    std::array<float, frames * 2U> block_output{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        silent_input[frame * 2U] = 0.005F;
        block_signal[frame * 2U] = 0.01F;
        block_signal[frame * 2U + 1U] = 0.01F;
        block_expected[frame * 2U] = 0.01F;
        block_expected[frame * 2U + 1U] = 0.01F;
    }
    PedalCompressor block_reference(48000.0F);
    block_reference.process(block_expected, 2U);
    PedalCompressor silent_reference(48000.0F);
    std::array<float, frames * 2U> silent_expected{};
    std::array<float, frames> silent_detector{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        silent_expected[frame * 2U] = 0.005F;
        silent_expected[frame * 2U + 1U] = 0.005F;
    }
    silent_reference.process_with_detector(
        silent_expected, 2U, silent_detector, 1U);
    if (!expect(silent_external.configure_pedal_compressor_external_sidechain(true) &&
                    block_input.configure_pedal_compressor_external_sidechain(false) &&
                    silent_external.configure_runtime(stereo_runtime) &&
                    block_input.configure_runtime(stereo_runtime),
                "prepare silent external and default Block Input comparisons")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &silent_external, silent_input.data(), 2U, silent_output.data(), 2U,
        static_cast<std::uint32_t>(frames));
    WasapiLiveEffectProcessor::process_callback(
        &block_input, block_signal.data(), 2U, block_output.data(), 2U,
        static_cast<std::uint32_t>(frames));
    double silent_error = 0.0;
    double block_error = 0.0;
    for (std::size_t sample = 0U; sample < block_output.size(); ++sample) {
        const double silent_delta = static_cast<double>(silent_output[sample]) -
                                    silent_expected[sample];
        const double block_delta = static_cast<double>(block_output[sample]) -
                                   block_expected[sample];
        silent_error += silent_delta * silent_delta;
        block_error += block_delta * block_delta;
    }
    silent_error = std::sqrt(silent_error / static_cast<double>(block_output.size()));
    block_error = std::sqrt(block_error / static_cast<double>(block_output.size()));
    if (!expect(silent_error < 1.0e-6 && block_error < 1.0e-6 &&
                    !silent_external.callback_failed() &&
                    !block_input.callback_failed(),
                "silent external detector is transparent and Block Input matches the original in-block DSP")) {
        return false;
    }

    WasapiLiveEffectProcessor benchmark_block(
        WasapiLiveEffectId::pedal_compressor);
    WasapiLiveEffectProcessor benchmark_external(
        WasapiLiveEffectId::pedal_compressor);
    if (!expect(benchmark_block.configure_pedal_compressor_external_sidechain(false) &&
                    benchmark_external.configure_pedal_compressor_external_sidechain(true) &&
                    benchmark_block.configure_runtime(stereo_runtime) &&
                    benchmark_external.configure_runtime(stereo_runtime),
                "prepare Pedal Compressor callback-budget comparators")) {
        return false;
    }
    constexpr std::size_t measured_callbacks = 16000U;
    std::vector<double> block_callback_us;
    std::vector<double> external_callback_us;
    block_callback_us.reserve(measured_callbacks);
    external_callback_us.reserve(measured_callbacks);
    const auto run_callback = [&](WasapiLiveEffectProcessor& processor) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(frames));
    };
    for (std::size_t warmup = 0U; warmup < 100U; ++warmup) {
        run_callback(benchmark_block);
        run_callback(benchmark_external);
    }
    const auto benchmark = [&](WasapiLiveEffectProcessor& processor,
                               std::vector<double>& durations) {
        for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
            const auto started = std::chrono::steady_clock::now();
            run_callback(processor);
            const auto stopped = std::chrono::steady_clock::now();
            durations.push_back(std::chrono::duration<double, std::micro>(
                stopped - started).count());
        }
    };
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    benchmark(benchmark_block, block_callback_us);
    benchmark(benchmark_external, external_callback_us);
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(block_callback_us.begin(), block_callback_us.end());
    std::sort(external_callback_us.begin(), external_callback_us.end());
    const auto percentile = [](const std::vector<double>& values,
                               std::size_t percentile_per_mille) {
        const std::size_t index =
            (values.size() * percentile_per_mille + 999U) / 1000U - 1U;
        return values[index];
    };
    const auto misses_deadline = [](const std::vector<double>& values,
                                    double deadline_us) {
        return static_cast<std::size_t>(std::count_if(
            values.begin(), values.end(),
            [deadline_us](double value) { return value > deadline_us; }));
    };
    constexpr double deadline_us = 128.0 * 1'000'000.0 / 48000.0;
    const double block_p95 = percentile(block_callback_us, 950U);
    const double external_p95 = percentile(external_callback_us, 950U);
    const std::size_t block_deadline_misses =
        misses_deadline(block_callback_us, deadline_us);
    const std::size_t external_deadline_misses =
        misses_deadline(external_callback_us, deadline_us);
    std::printf(
        "WASAPI_PEDAL_COMPRESSOR_SIDECHAIN callbacks=%zu frames=%zu sample_rate=48000 "
        "deadline_us=%.3f effect_state_bytes=%zu processor_bytes=%zu "
        "reused_detector_scratch_bytes=%zu block_p50_p95_p99_p99_9_max_us="
        "%.3f/%.3f/%.3f/%.3f/%.3f external_p50_p95_p99_p99_9_max_us="
        "%.3f/%.3f/%.3f/%.3f/%.3f block_p95_budget_pct=%.5f "
        "external_p95_budget_pct=%.5f block_deadline_misses=%zu/%zu "
        "external_deadline_misses=%zu/%zu callback_allocations=%zu\n",
        measured_callbacks, frames, deadline_us, sizeof(PedalCompressor),
        sizeof(benchmark_external),
        sizeof(float) * WasapiLiveEffectProcessor::kMaxCallbackFrames,
        percentile(block_callback_us, 500U), block_p95,
        percentile(block_callback_us, 990U),
        percentile(block_callback_us, 999U), block_callback_us.back(),
        percentile(external_callback_us, 500U), external_p95,
        percentile(external_callback_us, 990U),
        percentile(external_callback_us, 999U), external_callback_us.back(),
        100.0 * block_p95 / deadline_us,
        100.0 * external_p95 / deadline_us,
        block_deadline_misses, measured_callbacks,
        external_deadline_misses, measured_callbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    return expect(benchmark_allocations_before == benchmark_allocations_after &&
                      !benchmark_block.callback_failed() &&
                      !benchmark_external.callback_failed(),
                  "Pedal Compressor callback-budget checks complete without allocations");
}

bool test_auto_swell_sidechain_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 4U> external_args{
        "--effect", "auto-swell",
        "--auto-swell-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> block_args{
        "--effect", "auto-swell",
        "--auto-swell-sidechain-source", "block-input"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--auto-swell-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> invalid_source_args{
        "--effect", "auto-swell",
        "--auto-swell-sidechain-source", "instrument"};
    if (!expect(parse_wasapi_live_host_options(external_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::auto_swell &&
                    options.auto_swell_external_sidechain,
                "parse project Auto Swell External Right routing") ||
        !expect(parse_wasapi_live_host_options(block_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::auto_swell &&
                    !options.auto_swell_external_sidechain,
                "parse Auto Swell Block Input routing") ||
        !expect(!parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_source_args, options, error),
                "reject Auto Swell routing on another effect or unknown source")) {
        return false;
    }
    return true;
}

bool test_auto_swell_external_sidechain_wasapi_path_and_performance() {
    using tabletfx::AutoSwell;
    using tabletfx::AutoSwellParameters;
    using tabletfx::AutoSwellTaper;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    AutoSwellParameters parameters;
    parameters.threshold_db = -36.0F;
    parameters.attack_ms = 50.0F;
    parameters.release_ms = 50.0F;
    parameters.hysteresis_db = 6.0F;
    parameters.taper = AutoSwellTaper::Linear;
    parameters.volume = 1.0F;
    WasapiLiveEffectProcessor external(WasapiLiveEffectId::auto_swell);
    WasapiLiveEffectProcessor block(WasapiLiveEffectId::auto_swell);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor mono(WasapiLiveEffectId::auto_swell);
    constexpr WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};
    if (!expect(external.configure_auto_swell(parameters, true) &&
                    block.configure_auto_swell(parameters, false) &&
                    !wrong_effect.configure_auto_swell(parameters, true) &&
                    mono.configure_auto_swell(parameters, true) &&
                    external.configure_runtime(stereo_runtime) &&
                    block.configure_runtime(stereo_runtime) &&
                    !mono.configure_runtime(mono_runtime),
                "prepare Auto Swell External Right and reject mono capture")) {
        return false;
    }

    constexpr std::size_t frames = 128U;
    std::array<float, frames * 2U> input{};
    std::array<float, frames * 2U> expected{};
    std::array<float, frames * 2U> output{};
    std::array<float, frames> detector{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        input[frame * 2U] = 0.01F;
        input[frame * 2U + 1U] = 0.5F;
        expected[frame * 2U] = 0.01F;
        expected[frame * 2U + 1U] = 0.01F;
        detector[frame] = 0.5F;
    }
    AutoSwell reference(48000.0F, parameters);
    reference.process_with_detector(expected, 2U, detector, 1U);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &external, input.data(), 2U, output.data(), 2U,
        static_cast<std::uint32_t>(frames));
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    double difference_squares = 0.0;
    double channel_difference_squares = 0.0;
    for (std::size_t sample = 0U; sample < output.size(); ++sample) {
        const double difference = static_cast<double>(output[sample]) - expected[sample];
        difference_squares += difference * difference;
    }
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const double difference = static_cast<double>(
            output[frame * 2U] - output[frame * 2U + 1U]);
        channel_difference_squares += difference * difference;
    }
    const double difference_rms = std::sqrt(
        difference_squares / static_cast<double>(output.size()));
    const double channel_difference_rms = std::sqrt(
        channel_difference_squares / static_cast<double>(frames));
    if (!expect(difference_rms < 1.0e-6 && channel_difference_rms < 1.0e-6 &&
                    output.back() > 0.0F && allocations_before == allocations_after &&
                    !external.callback_failed(),
                "WASAPI Auto Swell follows synchronized Right detector with linked stereo program and no callback allocations")) {
        return false;
    }

    std::array<float, frames * 2U> block_input{};
    std::array<float, frames * 2U> block_output{};
    std::array<float, frames * 2U> block_expected{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        block_input[frame * 2U] = 0.01F;
        block_input[frame * 2U + 1U] = 0.01F;
        block_expected[frame * 2U] = 0.01F;
        block_expected[frame * 2U + 1U] = 0.01F;
    }
    AutoSwell block_reference(48000.0F, parameters);
    block_reference.process(block_expected, 2U);
    WasapiLiveEffectProcessor::process_callback(
        &block, block_input.data(), 2U, block_output.data(), 2U,
        static_cast<std::uint32_t>(frames));
    double block_error = 0.0;
    double block_output_energy = 0.0;
    for (std::size_t sample = 0U; sample < block_output.size(); ++sample) {
        block_error = std::max(block_error, static_cast<double>(std::abs(
            block_output[sample] - block_expected[sample])));
        block_output_energy += static_cast<double>(block_output[sample]) *
                               block_output[sample];
    }
    return expect(block_error < 1.0e-6 && block_output_energy == 0.0 &&
                      !block.callback_failed(),
                  "Auto Swell Block Input remains default and does not follow an external key");
}

bool test_optical_compressor_sidechain_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 0U> defaults{};
    constexpr std::array<std::string_view, 2U> default_effect_args{
        "--effect", "optical-compressor"};
    constexpr std::array<std::string_view, 4U> external_args{
        "--effect", "optical-compressor",
        "--optical-compressor-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> block_args{
        "--effect", "optical-compressor",
        "--optical-compressor-sidechain-source", "block-input"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--optical-compressor-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> invalid_source_args{
        "--effect", "optical-compressor",
        "--optical-compressor-sidechain-source", "instrument"};
    return expect(parse_wasapi_live_host_options(defaults, options, error) &&
                      !options.optical_compressor_external_sidechain,
                  "Optical Compressor External Right defaults off") &&
           expect(parse_wasapi_live_host_options(default_effect_args, options, error) &&
                      options.selected_effect == WasapiLiveEffectId::optical_compressor &&
                      !options.optical_compressor_external_sidechain,
                  "Optical Compressor without a route keeps Block Input") &&
           expect(parse_wasapi_live_host_options(external_args, options, error) &&
                      options.optical_compressor_external_sidechain,
                  "parse Optical Compressor External Right routing") &&
           expect(parse_wasapi_live_host_options(block_args, options, error) &&
                      !options.optical_compressor_external_sidechain,
                  "parse Optical Compressor Block Input routing") &&
           expect(!parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                      !parse_wasapi_live_host_options(invalid_source_args, options, error),
                  "reject Optical Compressor routing on another effect or unknown source");
}

bool test_optical_compressor_external_sidechain_wasapi_path_and_performance() {
    using tabletfx::OpticalCompressor;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    WasapiLiveEffectProcessor routed(WasapiLiveEffectId::optical_compressor);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor mono_input(WasapiLiveEffectId::optical_compressor);
    constexpr WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};
    if (!expect(routed.configure_optical_compressor_external_sidechain(true) &&
                    !wrong_effect.configure_optical_compressor_external_sidechain(true) &&
                    mono_input.configure_optical_compressor_external_sidechain(true) &&
                    routed.configure_runtime(stereo_runtime) &&
                    !mono_input.configure_runtime(mono_runtime),
                "prepare Optical Compressor External Right and reject mono capture")) {
        return false;
    }

    constexpr std::size_t frames = 128U;
    std::array<float, frames * 2U> input{};
    std::array<float, frames * 2U> expected{};
    std::array<float, frames * 2U> output{};
    std::array<float, frames> detector{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        input[frame * 2U] = 0.02F;
        input[frame * 2U + 1U] = 0.7F;
        expected[frame * 2U] = 0.02F;
        expected[frame * 2U + 1U] = 0.02F;
        detector[frame] = 0.7F;
    }
    OpticalCompressor reference(48000.0F);
    reference.process_with_detector(expected, 2U, detector, 1U);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &routed, input.data(), 2U, output.data(), 2U,
        static_cast<std::uint32_t>(frames));
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    double difference_squares = 0.0;
    double stereo_error = 0.0;
    for (std::size_t sample = 0U; sample < output.size(); ++sample) {
        const double difference = static_cast<double>(output[sample]) - expected[sample];
        difference_squares += difference * difference;
    }
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        stereo_error = std::max(stereo_error, static_cast<double>(std::abs(
            output[frame * 2U] - output[frame * 2U + 1U])));
    }
    const double difference_rms = std::sqrt(
        difference_squares / static_cast<double>(output.size()));
    if (!expect(difference_rms < 1.0e-6 && stereo_error < 1.0e-6 &&
                    output.back() < input[0] &&
                    allocations_before == allocations_after &&
                    !routed.callback_failed(),
                "WASAPI Optical Compressor follows the synchronized Right RMS detector with linked output and no allocations")) {
        return false;
    }

    WasapiLiveEffectProcessor benchmark_block(WasapiLiveEffectId::optical_compressor);
    WasapiLiveEffectProcessor benchmark_external(WasapiLiveEffectId::optical_compressor);
    if (!expect(benchmark_block.configure_optical_compressor_external_sidechain(false) &&
                    benchmark_external.configure_optical_compressor_external_sidechain(true) &&
                    benchmark_block.configure_runtime(stereo_runtime) &&
                    benchmark_external.configure_runtime(stereo_runtime),
                "prepare Optical Compressor callback-budget comparators")) {
        return false;
    }
    constexpr std::size_t measured_callbacks = 16000U;
    std::vector<double> block_us;
    std::vector<double> external_us;
    block_us.reserve(measured_callbacks);
    external_us.reserve(measured_callbacks);
    const auto run_callback = [&](WasapiLiveEffectProcessor& processor) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(frames));
    };
    for (std::size_t warmup = 0U; warmup < 100U; ++warmup) {
        run_callback(benchmark_block);
        run_callback(benchmark_external);
    }
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    const auto benchmark = [&](WasapiLiveEffectProcessor& processor,
                               std::vector<double>& durations) {
        for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
            const auto started = std::chrono::steady_clock::now();
            run_callback(processor);
            const auto stopped = std::chrono::steady_clock::now();
            durations.push_back(std::chrono::duration<double, std::micro>(
                stopped - started).count());
        }
    };
    benchmark(benchmark_block, block_us);
    benchmark(benchmark_external, external_us);
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(block_us.begin(), block_us.end());
    std::sort(external_us.begin(), external_us.end());
    const auto percentile = [](const std::vector<double>& values,
                               std::size_t per_mille) {
        const std::size_t index = (values.size() * per_mille + 999U) / 1000U - 1U;
        return values[index];
    };
    const auto misses = [](const std::vector<double>& values, double deadline_us) {
        return static_cast<std::size_t>(std::count_if(
            values.begin(), values.end(), [deadline_us](double value) {
                return value > deadline_us;
            }));
    };
    constexpr double deadline_us = 128.0 * 1'000'000.0 / 48000.0;
    const double block_p95 = percentile(block_us, 950U);
    const double external_p95 = percentile(external_us, 950U);
    std::printf(
        "WASAPI_OPTICAL_COMPRESSOR_SIDECHAIN callbacks=%zu frames=%zu "
        "deadline_us=%.3f effect_state_bytes=%zu processor_bytes=%zu "
        "reused_detector_scratch_bytes=%zu block_p95_us=%.3f external_p95_us=%.3f "
        "block_p95_budget_pct=%.5f external_p95_budget_pct=%.5f "
        "block_deadline_misses=%zu/%zu external_deadline_misses=%zu/%zu "
        "callback_allocations=%zu\n",
        measured_callbacks, frames, deadline_us, sizeof(OpticalCompressor),
        sizeof(benchmark_external),
        sizeof(float) * WasapiLiveEffectProcessor::kMaxCallbackFrames,
        block_p95, external_p95, 100.0 * block_p95 / deadline_us,
        100.0 * external_p95 / deadline_us, misses(block_us, deadline_us),
        measured_callbacks, misses(external_us, deadline_us), measured_callbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    return expect(benchmark_allocations_before == benchmark_allocations_after &&
                      misses(block_us, deadline_us) == 0U &&
                      misses(external_us, deadline_us) == 0U &&
                      !benchmark_block.callback_failed() &&
                      !benchmark_external.callback_failed(),
                  "Optical Compressor callback routes meet the callback allocation/deadline check");
}

bool test_fet_compressor_sidechain_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 0U> defaults{};
    constexpr std::array<std::string_view, 2U> default_effect_args{
        "--effect", "fet-compressor"};
    constexpr std::array<std::string_view, 4U> external_args{
        "--effect", "fet-compressor",
        "--fet-compressor-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> block_args{
        "--effect", "fet-compressor",
        "--fet-compressor-sidechain-source", "block-input"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--fet-compressor-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> invalid_source_args{
        "--effect", "fet-compressor",
        "--fet-compressor-sidechain-source", "instrument"};
    return expect(parse_wasapi_live_host_options(defaults, options, error) &&
                      !options.fet_compressor_external_sidechain,
                  "FET Compressor External Right defaults off") &&
           expect(parse_wasapi_live_host_options(default_effect_args, options, error) &&
                      options.selected_effect == WasapiLiveEffectId::fet_compressor &&
                      !options.fet_compressor_external_sidechain,
                  "FET Compressor without a route keeps Block Input") &&
           expect(parse_wasapi_live_host_options(external_args, options, error) &&
                      options.fet_compressor_external_sidechain,
                  "parse FET Compressor External Right routing") &&
           expect(parse_wasapi_live_host_options(block_args, options, error) &&
                      !options.fet_compressor_external_sidechain,
                  "parse FET Compressor Block Input routing") &&
           expect(!parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                      !parse_wasapi_live_host_options(invalid_source_args, options, error),
                  "reject FET Compressor routing on another effect or unknown source");
}

bool test_fet_compressor_external_sidechain_wasapi_path_and_performance() {
    using tabletfx::FetCompressor;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    WasapiLiveEffectProcessor routed(WasapiLiveEffectId::fet_compressor);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor mono_input(WasapiLiveEffectId::fet_compressor);
    constexpr WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};
    if (!expect(routed.configure_fet_compressor_external_sidechain(true) &&
                    !wrong_effect.configure_fet_compressor_external_sidechain(true) &&
                    mono_input.configure_fet_compressor_external_sidechain(true) &&
                    routed.configure_runtime(stereo_runtime) &&
                    !mono_input.configure_runtime(mono_runtime),
                "prepare FET Compressor External Right and reject mono capture")) {
        return false;
    }

    constexpr std::size_t frames = 128U;
    std::array<float, frames * 2U> input{};
    std::array<float, frames * 2U> expected{};
    std::array<float, frames * 2U> output{};
    std::array<float, frames> detector{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        input[frame * 2U] = 0.005F;
        input[frame * 2U + 1U] = 0.5F;
        expected[frame * 2U] = 0.005F;
        expected[frame * 2U + 1U] = 0.005F;
        detector[frame] = 0.5F;
    }
    FetCompressor reference(48000.0F);
    reference.process_with_detector(expected, 2U, detector, 1U);
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &routed, input.data(), 2U, output.data(), 2U,
        static_cast<std::uint32_t>(frames));
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    double difference_energy = 0.0;
    double stereo_error = 0.0;
    for (std::size_t sample = 0U; sample < output.size(); ++sample) {
        const double difference = static_cast<double>(output[sample]) - expected[sample];
        difference_energy += difference * difference;
    }
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        stereo_error = std::max(stereo_error, static_cast<double>(std::abs(
            output[frame * 2U] - output[frame * 2U + 1U])));
    }
    const double difference_rms = std::sqrt(
        difference_energy / static_cast<double>(output.size()));
    if (!expect(difference_rms < 1.0e-6 && stereo_error < 1.0e-6 &&
                    output.back() < input[0] &&
                    allocations_before == allocations_after &&
                    !routed.callback_failed(),
                "WASAPI FET Compressor follows the synchronized Right peak detector with linked output and no allocations")) {
        return false;
    }

    WasapiLiveEffectProcessor block_input(WasapiLiveEffectId::fet_compressor);
    std::array<float, frames * 2U> block_signal{};
    std::array<float, frames * 2U> block_expected{};
    std::array<float, frames * 2U> block_output{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        block_signal[frame * 2U] = 0.1F;
        block_signal[frame * 2U + 1U] = 0.08F;
        block_expected[frame * 2U] = 0.1F;
        block_expected[frame * 2U + 1U] = 0.08F;
    }
    FetCompressor block_reference(48000.0F);
    block_reference.process(block_expected, 2U);
    if (!expect(block_input.configure_fet_compressor_external_sidechain(false) &&
                    block_input.configure_runtime(stereo_runtime),
                "prepare FET Compressor Block Input comparison")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &block_input, block_signal.data(), 2U, block_output.data(), 2U,
        static_cast<std::uint32_t>(frames));
    double block_error = 0.0;
    for (std::size_t sample = 0U; sample < block_output.size(); ++sample) {
        const double difference = static_cast<double>(block_output[sample]) -
                                  block_expected[sample];
        block_error += difference * difference;
    }
    block_error = std::sqrt(block_error / static_cast<double>(block_output.size()));
    if (!expect(block_error < 1.0e-6 && !block_input.callback_failed(),
                "FET Compressor Block Input preserves its original linked-peak path")) {
        return false;
    }

    WasapiLiveEffectProcessor benchmark_block(WasapiLiveEffectId::fet_compressor);
    WasapiLiveEffectProcessor benchmark_external(WasapiLiveEffectId::fet_compressor);
    if (!expect(benchmark_block.configure_fet_compressor_external_sidechain(false) &&
                    benchmark_external.configure_fet_compressor_external_sidechain(true) &&
                    benchmark_block.configure_runtime(stereo_runtime) &&
                    benchmark_external.configure_runtime(stereo_runtime),
                "prepare FET Compressor callback-budget comparators")) {
        return false;
    }
    constexpr std::size_t measured_callbacks = 16000U;
    std::vector<double> block_us;
    std::vector<double> external_us;
    block_us.reserve(measured_callbacks);
    external_us.reserve(measured_callbacks);
    const auto run_callback = [&](WasapiLiveEffectProcessor& processor) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(frames));
    };
    for (std::size_t warmup = 0U; warmup < 100U; ++warmup) {
        run_callback(benchmark_block);
        run_callback(benchmark_external);
    }
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    const auto benchmark = [&](WasapiLiveEffectProcessor& processor,
                               std::vector<double>& durations) {
        for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
            const auto started = std::chrono::steady_clock::now();
            run_callback(processor);
            const auto stopped = std::chrono::steady_clock::now();
            durations.push_back(std::chrono::duration<double, std::micro>(
                stopped - started).count());
        }
    };
    benchmark(benchmark_block, block_us);
    benchmark(benchmark_external, external_us);
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(block_us.begin(), block_us.end());
    std::sort(external_us.begin(), external_us.end());
    const auto percentile = [](const std::vector<double>& values,
                               std::size_t per_mille) {
        const std::size_t index =
            (values.size() * per_mille + 999U) / 1000U - 1U;
        return values[index];
    };
    const auto misses = [](const std::vector<double>& values, double deadline_us) {
        return static_cast<std::size_t>(std::count_if(
            values.begin(), values.end(), [deadline_us](double value) {
                return value > deadline_us;
            }));
    };
    constexpr double deadline_us = 128.0 * 1'000'000.0 / 48000.0;
    std::printf(
        "WASAPI_FET_COMPRESSOR_SIDECHAIN effect_bytes=%zu processor_bytes=%zu "
        "scratch_bytes=%zu block_p50_p95_p99_p999_max_us=%.3f/%.3f/%.3f/%.3f/%.3f "
        "external=%.3f/%.3f/%.3f/%.3f/%.3f "
        "block_deadline_share_p95=%.5f%% external_p95=%.5f%% "
        "misses=%zu/%zu allocations=%zu\n",
        sizeof(FetCompressor), sizeof(benchmark_block),
        sizeof(float) * WasapiLiveEffectProcessor::kMaxCallbackFrames,
        percentile(block_us, 500U), percentile(block_us, 950U),
        percentile(block_us, 990U), percentile(block_us, 999U), block_us.back(),
        percentile(external_us, 500U), percentile(external_us, 950U),
        percentile(external_us, 990U), percentile(external_us, 999U),
        external_us.back(), 100.0 * percentile(block_us, 950U) / deadline_us,
        100.0 * percentile(external_us, 950U) / deadline_us,
        misses(block_us, deadline_us), misses(external_us, deadline_us),
        benchmark_allocations_after - benchmark_allocations_before);
    return expect(benchmark_allocations_before == benchmark_allocations_after &&
                      !benchmark_block.callback_failed() &&
                      !benchmark_external.callback_failed(),
                  "FET Compressor Windows callback paths remain allocation-free");
}

bool test_multiband_compressor_sidechain_option_parser() {
    using tabletfx::MultibandHarmonicMode;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 0U> defaults{};
    constexpr std::array<std::string_view, 14U> external_args{
        "--effect", "multiband-compressor",
        "--multiband-compressor-sidechain-source", "external-right",
        "--multiband-cross-band-link-percent", "65",
        "--multiband-low-threshold-db", "-36",
        "--multiband-low-ratio", "8",
        "--multiband-mid-threshold-db", "-42",
        "--multiband-mid-ratio", "6"};
    constexpr std::array<std::string_view, 4U> block_args{
        "--effect", "multiband-compressor",
        "--multiband-compressor-sidechain-source", "block-input"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--multiband-compressor-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> invalid_source_args{
        "--effect", "multiband-compressor",
        "--multiband-compressor-sidechain-source", "instrument"};
    constexpr std::array<std::string_view, 4U> invalid_ratio_args{
        "--effect", "multiband-compressor",
        "--multiband-low-ratio", "21"};
    constexpr std::array<std::string_view, 4U> invalid_link_args{
        "--effect", "multiband-compressor",
        "--multiband-cross-band-link-percent", "101"};
    constexpr std::array<std::string_view, 3U> low_band_high_pass_args{
        "--effect", "multiband-compressor",
        "--multiband-low-band-audio-high-pass"};
    constexpr std::array<std::string_view, 3U> wrong_effect_high_pass_args{
        "--effect", "peak-limiter",
        "--multiband-low-band-audio-high-pass"};
    constexpr std::array<std::string_view, 3U> peak_maximize_args{
        "--effect", "multiband-compressor",
        "--multiband-peak-maximize"};
    constexpr std::array<std::string_view, 3U> wrong_effect_peak_maximize_args{
        "--effect", "peak-limiter",
        "--multiband-peak-maximize"};
    constexpr std::array<std::string_view, 8U> harmonic_mode_args{
        "--effect", "multiband-compressor",
        "--multiband-low-harmonic-mode", "dist2",
        "--multiband-mid-harmonic-mode", "dist3",
        "--multiband-high-harmonic-mode", "clean"};
    constexpr std::array<std::string_view, 4U> invalid_harmonic_mode_args{
        "--effect", "multiband-compressor",
        "--multiband-mid-harmonic-mode", "tape"};
    constexpr std::array<std::string_view, 4U> wrong_effect_harmonic_mode_args{
        "--effect", "peak-limiter",
        "--multiband-low-harmonic-mode", "dist2"};
    constexpr std::array<std::string_view, 3U> missing_harmonic_mode_args{
        "--effect", "multiband-compressor",
        "--multiband-low-harmonic-mode"};
    return expect(parse_wasapi_live_host_options(defaults, options, error) &&
                      !options.multiband_compressor_external_sidechain &&
                      !options.multiband_compressor.low_band_audio_high_pass &&
                      !options.multiband_compressor.peak_maximize &&
                      options.multiband_compressor.bands[0].harmonic_mode ==
                          MultibandHarmonicMode::Clean &&
                      options.multiband_compressor.bands[0].ratio == 1.0F,
                  "Multiband Compressor defaults to Block Input, disabled optional controls, and neutral band ratios") &&
           expect(parse_wasapi_live_host_options(external_args, options, error) &&
                      options.selected_effect == WasapiLiveEffectId::multiband_compressor &&
                      options.multiband_compressor_external_sidechain &&
                      options.multiband_compressor.bands[0].threshold_db == -36.0F &&
                      options.multiband_compressor.bands[0].ratio == 8.0F &&
                      options.multiband_compressor.bands[1].threshold_db == -42.0F &&
                      options.multiband_compressor.bands[1].ratio == 6.0F &&
                      options.multiband_compressor.cross_band_link == 0.65F,
                  "parse multiband External Right, per-band thresholds, and ratios") &&
           expect(parse_wasapi_live_host_options(
                      low_band_high_pass_args, options, error) &&
                      options.selected_effect == WasapiLiveEffectId::multiband_compressor &&
                      options.multiband_compressor.low_band_audio_high_pass,
                  "parse the explicit project low-band audio high-pass option") &&
           expect(parse_wasapi_live_host_options(
                      peak_maximize_args, options, error) &&
                      options.selected_effect == WasapiLiveEffectId::multiband_compressor &&
                      options.multiband_compressor.peak_maximize,
                  "parse the project peak-maximizer option") &&
           expect(parse_wasapi_live_host_options(
                      harmonic_mode_args, options, error) &&
                      options.multiband_compressor.bands[0].harmonic_mode ==
                          MultibandHarmonicMode::Dist2 &&
                      options.multiband_compressor.bands[1].harmonic_mode ==
                          MultibandHarmonicMode::Dist3 &&
                      options.multiband_compressor.bands[2].harmonic_mode ==
                          MultibandHarmonicMode::Clean,
                  "parse the three independently selectable Windows harmonic modes") &&
           expect(parse_wasapi_live_host_options(block_args, options, error) &&
                      !options.multiband_compressor_external_sidechain,
                  "parse Multiband Compressor Block Input routing") &&
           expect(!parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                      !parse_wasapi_live_host_options(
                          wrong_effect_high_pass_args, options, error) &&
                      !parse_wasapi_live_host_options(
                          wrong_effect_peak_maximize_args, options, error) &&
                      !parse_wasapi_live_host_options(invalid_source_args, options, error) &&
                      !parse_wasapi_live_host_options(invalid_ratio_args, options, error) &&
                      !parse_wasapi_live_host_options(invalid_link_args, options, error) &&
                      !parse_wasapi_live_host_options(invalid_harmonic_mode_args,
                                                      options, error) &&
                      !parse_wasapi_live_host_options(wrong_effect_harmonic_mode_args,
                                                      options, error) &&
                      !parse_wasapi_live_host_options(missing_harmonic_mode_args,
                                                      options, error),
                  "reject Multiband Compressor routing on another effect, invalid mode, missing mode, or out-of-range controls");
}

bool test_multiband_compressor_external_sidechain_wasapi_path_and_performance() {
    using tabletfx::MultibandCompressor;
    using tabletfx::MultibandCompressorParameters;
    using tabletfx::MultibandDetector;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};
    constexpr std::size_t frames = 128U;
    MultibandCompressorParameters parameters;
    parameters.low_mid_crossover_hz = 200.0F;
    parameters.mid_high_crossover_hz = 4000.0F;
    for (auto& band : parameters.bands) {
        band.threshold_db = -36.0F;
        band.ratio = 8.0F;
        band.knee_db = 0.0F;
        band.attack_ms = 0.1F;
        band.release_ms = 50.0F;
        band.detector = MultibandDetector::Peak;
    }

    WasapiLiveEffectProcessor routed(WasapiLiveEffectId::multiband_compressor);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor mono_input(WasapiLiveEffectId::multiband_compressor);
    if (!expect(routed.configure_multiband_compressor(parameters) &&
                    routed.configure_multiband_compressor_external_sidechain(true) &&
                    !wrong_effect.configure_multiband_compressor_external_sidechain(true) &&
                    mono_input.configure_multiband_compressor_external_sidechain(true) &&
                    routed.configure_runtime(stereo_runtime) &&
                    !mono_input.configure_runtime(mono_runtime),
                "prepare Multiband Compressor External Right and reject mono capture")) {
        return false;
    }

    constexpr float two_pi = 6.28318530717958647692F;
    std::array<float, frames * 2U> input{};
    std::array<float, frames * 2U> expected{};
    std::array<float, frames * 2U> no_key_expected{};
    std::array<float, frames * 2U> output{};
    std::array<float, frames> detector{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float phase = two_pi * 80.0F * static_cast<float>(frame) / 48000.0F;
        const float program = 0.005F * std::sin(phase);
        const float key = 0.5F * std::sin(phase);
        input[frame * 2U] = program;
        input[frame * 2U + 1U] = key;
        expected[frame * 2U] = program;
        expected[frame * 2U + 1U] = program;
        no_key_expected[frame * 2U] = program;
        no_key_expected[frame * 2U + 1U] = program;
        detector[frame] = key;
    }
    MultibandCompressor external_reference(48000.0F, 2U, parameters);
    external_reference.process_with_detector(expected, 2U, detector, 1U);
    MultibandCompressor no_key_reference(48000.0F, 2U, parameters);
    no_key_reference.process(no_key_expected, 2U);

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &routed, input.data(), 2U, output.data(), 2U,
        static_cast<std::uint32_t>(frames));
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    double difference_energy = 0.0;
    double stereo_error = 0.0;
    double keyed_energy = 0.0;
    double no_key_energy = 0.0;
    for (std::size_t sample = 0U; sample < output.size(); ++sample) {
        const double difference = static_cast<double>(output[sample]) - expected[sample];
        difference_energy += difference * difference;
        keyed_energy += static_cast<double>(output[sample]) * output[sample];
        no_key_energy += static_cast<double>(no_key_expected[sample]) *
                         no_key_expected[sample];
    }
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        stereo_error = std::max(stereo_error, static_cast<double>(std::abs(
            output[frame * 2U] - output[frame * 2U + 1U])));
    }
    const double difference_rms = std::sqrt(
        difference_energy / static_cast<double>(output.size()));
    const double keyed_rms = std::sqrt(keyed_energy / output.size());
    const double no_key_rms = std::sqrt(no_key_energy / output.size());
    if (!expect(difference_rms < 1.0e-6 && stereo_error < 1.0e-6 &&
                    keyed_rms < no_key_rms * 0.8 &&
                    allocations_before == allocations_after &&
                    !routed.callback_failed(),
                "WASAPI Multiband Compressor routes synchronized Right into matching bands without allocation or program leakage")) {
        return false;
    }

    WasapiLiveEffectProcessor block_input(WasapiLiveEffectId::multiband_compressor);
    if (!expect(block_input.configure_multiband_compressor(parameters) &&
                    block_input.configure_multiband_compressor_external_sidechain(false) &&
                    block_input.configure_runtime(stereo_runtime),
                "prepare Multiband Compressor Block Input comparison")) {
        return false;
    }
    std::array<float, frames * 2U> block_expected = input;
    std::array<float, frames * 2U> block_output{};
    MultibandCompressor block_reference(48000.0F, 2U, parameters);
    block_reference.process(block_expected, 2U);
    WasapiLiveEffectProcessor::process_callback(
        &block_input, input.data(), 2U, block_output.data(), 2U,
        static_cast<std::uint32_t>(frames));
    double block_error_energy = 0.0;
    for (std::size_t sample = 0U; sample < block_output.size(); ++sample) {
        const double difference = static_cast<double>(block_output[sample]) -
                                  block_expected[sample];
        block_error_energy += difference * difference;
    }
    if (!expect(std::sqrt(block_error_energy / block_output.size()) < 1.0e-6 &&
                    !block_input.callback_failed(),
                "Multiband Compressor Block Input retains its internal per-band detector")) {
        return false;
    }

    auto high_pass_off_parameters = parameters;
    for (auto& band : high_pass_off_parameters.bands) {
        band.threshold_db = -60.0F;
        band.ratio = 1.0F;
    }
    auto high_pass_on_parameters = high_pass_off_parameters;
    high_pass_on_parameters.low_band_audio_high_pass = true;
    WasapiLiveEffectProcessor high_pass_off(
        WasapiLiveEffectId::multiband_compressor);
    WasapiLiveEffectProcessor high_pass_on(
        WasapiLiveEffectId::multiband_compressor);
    if (!expect(
            high_pass_off.configure_multiband_compressor(
                high_pass_off_parameters) &&
                high_pass_on.configure_multiband_compressor(
                    high_pass_on_parameters) &&
                high_pass_off.configure_runtime(stereo_runtime) &&
                high_pass_on.configure_runtime(stereo_runtime),
            "prepare WASAPI Multiband Compressor audio high-pass comparison")) {
        return false;
    }
    std::array<float, frames * 2U> high_pass_input_off{};
    std::array<float, frames * 2U> high_pass_input_on{};
    std::array<float, frames * 2U> high_pass_output_off{};
    std::array<float, frames * 2U> high_pass_output_on{};
    double high_pass_off_energy = 0.0;
    double high_pass_on_energy = 0.0;
    std::size_t high_pass_samples = 0U;
    const std::size_t high_pass_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    constexpr std::size_t high_pass_callbacks = 384U;
    constexpr std::size_t high_pass_warmup_frames = 24000U;
    for (std::size_t callback = 0U; callback < high_pass_callbacks; ++callback) {
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const std::size_t absolute_frame = callback * frames + frame;
            const float sample = 0.25F * std::sin(
                two_pi * 80.0F * static_cast<float>(absolute_frame) /
                48000.0F);
            high_pass_input_off[frame * 2U] = sample;
            high_pass_input_off[frame * 2U + 1U] = sample;
            high_pass_input_on[frame * 2U] = sample;
            high_pass_input_on[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &high_pass_off, high_pass_input_off.data(), 2U,
            high_pass_output_off.data(), 2U,
            static_cast<std::uint32_t>(frames));
        WasapiLiveEffectProcessor::process_callback(
            &high_pass_on, high_pass_input_on.data(), 2U,
            high_pass_output_on.data(), 2U,
            static_cast<std::uint32_t>(frames));
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            if (callback * frames + frame < high_pass_warmup_frames) continue;
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                const float off = high_pass_output_off[frame * 2U + channel];
                const float on = high_pass_output_on[frame * 2U + channel];
                high_pass_off_energy += static_cast<double>(off) * off;
                high_pass_on_energy += static_cast<double>(on) * on;
                ++high_pass_samples;
            }
        }
    }
    const std::size_t high_pass_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double high_pass_ratio = std::sqrt(
        high_pass_on_energy / std::max(high_pass_off_energy, 1.0e-12));
    if (!expect(high_pass_ratio > 0.55 && high_pass_ratio < 0.85 &&
                    high_pass_samples > 0U &&
                    high_pass_allocations_before == high_pass_allocations_after &&
                    !high_pass_off.callback_failed() &&
                    !high_pass_on.callback_failed(),
                "WASAPI low-band 80 Hz audio high-pass changes only its processed audio path without callback allocations")) {
        return false;
    }

    WasapiLiveEffectProcessor benchmark_block(WasapiLiveEffectId::multiband_compressor);
    WasapiLiveEffectProcessor benchmark_external(WasapiLiveEffectId::multiband_compressor);
    if (!expect(benchmark_block.configure_multiband_compressor(parameters) &&
                    benchmark_block.configure_multiband_compressor_external_sidechain(false) &&
                    benchmark_external.configure_multiband_compressor(parameters) &&
                    benchmark_external.configure_multiband_compressor_external_sidechain(true) &&
                    benchmark_block.configure_runtime(stereo_runtime) &&
                    benchmark_external.configure_runtime(stereo_runtime),
                "prepare Multiband Compressor callback-budget comparators")) {
        return false;
    }
    constexpr std::size_t measured_callbacks = 12000U;
    std::vector<double> block_us;
    std::vector<double> external_us;
    block_us.reserve(measured_callbacks);
    external_us.reserve(measured_callbacks);
    const auto run_callback = [&](WasapiLiveEffectProcessor& processor) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(frames));
    };
    for (std::size_t warmup = 0U; warmup < 100U; ++warmup) {
        run_callback(benchmark_block);
        run_callback(benchmark_external);
    }
    const std::size_t benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    const auto benchmark = [&](WasapiLiveEffectProcessor& processor,
                               std::vector<double>& durations) {
        for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
            const auto started = std::chrono::steady_clock::now();
            run_callback(processor);
            const auto stopped = std::chrono::steady_clock::now();
            durations.push_back(std::chrono::duration<double, std::micro>(
                stopped - started).count());
        }
    };
    benchmark(benchmark_block, block_us);
    benchmark(benchmark_external, external_us);
    const std::size_t benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(block_us.begin(), block_us.end());
    std::sort(external_us.begin(), external_us.end());
    const auto percentile = [](const std::vector<double>& values,
                               std::size_t per_mille) {
        const std::size_t index =
            (values.size() * per_mille + 999U) / 1000U - 1U;
        return values[index];
    };
    const auto misses = [](const std::vector<double>& values, double deadline_us) {
        return static_cast<std::size_t>(std::count_if(
            values.begin(), values.end(), [deadline_us](double value) {
                return value > deadline_us;
            }));
    };
    constexpr double deadline_us = 128.0 * 1'000'000.0 / 48000.0;
    std::printf(
        "WASAPI_MULTIBAND_COMPRESSOR_SIDECHAIN effect_bytes=%zu processor_bytes=%zu "
        "detector_scratch_bytes=%zu block_p95_us=%.3f external_p95_us=%.3f "
        "block_p95_budget_pct=%.5f external_p95_budget_pct=%.5f "
        "block_misses=%zu external_misses=%zu callback_allocations=%zu\n",
        sizeof(MultibandCompressor), sizeof(benchmark_external),
        sizeof(float) * WasapiLiveEffectProcessor::kMaxCallbackFrames,
        percentile(block_us, 950U), percentile(external_us, 950U),
        100.0 * percentile(block_us, 950U) / deadline_us,
        100.0 * percentile(external_us, 950U) / deadline_us,
        misses(block_us, deadline_us), misses(external_us, deadline_us),
        benchmark_allocations_after - benchmark_allocations_before);
    return expect(benchmark_allocations_before == benchmark_allocations_after &&
                      !benchmark_block.callback_failed() &&
                      !benchmark_external.callback_failed(),
                  "Multiband Compressor Windows block and external detector callbacks remain allocation-free");
}

bool test_wasapi_multiband_peak_maximizer() {
    using tabletfx::MultibandCompressorParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    constexpr std::size_t frames = 128U;
    constexpr std::size_t callbacks = 375U;
    MultibandCompressorParameters parameters;
    parameters.peak_maximize = true;
    for (auto& band : parameters.bands) {
        band.threshold_db = -60.0F;
        band.ratio = 1.0F;
        band.knee_db = 0.0F;
    }

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::multiband_compressor);
    if (!expect(processor.configure_multiband_compressor(parameters) &&
                    processor.configure_runtime(runtime),
                "prepare the WASAPI peak maximizer")) {
        return false;
    }

    std::array<float, frames * 2U> input{};
    std::array<float, frames * 2U> output{};
    float maximized_peak = 0.0F;
    bool finite_and_bounded = true;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < callbacks; ++callback) {
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const std::size_t absolute_frame = callback * frames + frame;
            const float sample = 0.1F * std::sin(
                6.28318530717958647692F * 440.0F *
                static_cast<float>(absolute_frame) / 48000.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U,
            static_cast<std::uint32_t>(frames));
        for (const float sample : output) {
            finite_and_bounded = finite_and_bounded && std::isfinite(sample) &&
                                 std::abs(sample) <= 1.0F;
            maximized_peak = std::max(maximized_peak, std::abs(sample));
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(finite_and_bounded && maximized_peak > 0.88F &&
                    maximized_peak <= 0.90F &&
                    allocations_before == allocations_after &&
                    !processor.callback_failed(),
                "WASAPI peak maximizer reaches the app's -1 dBFS output ceiling without clipping or callback allocation")) {
        return false;
    }

    return true;
}

bool test_gate_expander_sidechain_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 0U> defaults{};
    constexpr std::array<std::string_view, 4U> external_args{
        "--effect", "gate-expander",
        "--gate-expander-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> block_args{
        "--effect", "gate-expander",
        "--gate-expander-sidechain-source", "block-input"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--gate-expander-sidechain-source", "external-right"};
    constexpr std::array<std::string_view, 4U> invalid_source_args{
        "--effect", "gate-expander",
        "--gate-expander-sidechain-source", "instrument"};
    if (!expect(parse_wasapi_live_host_options(defaults, options, error) &&
                    !options.gate_expander_external_sidechain,
                "Gate/Expander keeps block input as its Windows host default") ||
        !expect(parse_wasapi_live_host_options(external_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::gate_expander &&
                    options.gate_expander_external_sidechain,
                "parse external-right Gate/Expander detector selection") ||
        !expect(parse_wasapi_live_host_options(block_args, options, error) &&
                    !options.gate_expander_external_sidechain,
                "parse Gate/Expander block-input detector selection") ||
        !expect(!parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_source_args, options, error),
                "reject Gate/Expander routing on another effect or unknown source")) {
        return false;
    }
    return true;
}

bool test_gate_expander_external_sidechain_wasapi_path_and_performance() {
    using tabletfx::GateExpander;
    using tabletfx::GateExpanderDetector;
    using tabletfx::GateExpanderMode;
    using tabletfx::GateExpanderParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    GateExpanderParameters parameters;
    parameters.mode = GateExpanderMode::ClassicGate;
    parameters.threshold_db = -20.0F;
    parameters.attenuation_db = -72.0F;
    parameters.attack_ms = 0.05F;
    parameters.release_ms = 1.0F;
    parameters.hold_ms = 0.0F;
    parameters.detector = GateExpanderDetector::Peak;
    parameters.low_cut_hz = 1000.0F;
    parameters.high_cut_hz = 16000.0F;

    WasapiLiveEffectProcessor routed(
        WasapiLiveEffectId::gate_expander, {}, {}, {}, parameters);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor mono_input(
        WasapiLiveEffectId::gate_expander, {}, {}, {}, parameters);
    constexpr WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};
    if (!expect(routed.configure_gate_expander_external_sidechain(true) &&
                    !wrong_effect.configure_gate_expander_external_sidechain(true) &&
                    mono_input.configure_gate_expander_external_sidechain(true) &&
                    routed.configure_runtime(stereo_runtime) &&
                    !mono_input.configure_runtime(mono_runtime),
                "prepare external-right Gate/Expander and reject mono capture")) {
        return false;
    }

    constexpr std::size_t frames = 512U;
    std::array<float, frames * 2U> input{};
    std::array<float, frames * 2U> expected{};
    std::array<float, frames * 2U> output{};
    std::array<float, frames> detector{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float program = 0.01F;
        const float key = frame < frames / 2U
                              ? ((frame & 1U) == 0U ? 0.5F : -0.5F)
                              : 0.0F;
        input[frame * 2U] = program;
        input[frame * 2U + 1U] = key;
        expected[frame * 2U] = program;
        expected[frame * 2U + 1U] = program;
        detector[frame] = key;
    }
    GateExpander reference(48000.0F, parameters);
    reference.process_with_detector(expected, 2U, detector, 1U);
    const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < frames; offset += 128U) {
        WasapiLiveEffectProcessor::process_callback(
            &routed, input.data() + offset * 2U, 2U,
            output.data() + offset * 2U, 2U, 128U);
    }
    const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
    double difference_squares = 0.0;
    double stereo_error = 0.0;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const double difference = static_cast<double>(output[frame * 2U]) -
                                  expected[frame * 2U];
        difference_squares += difference * difference;
        stereo_error = std::max(stereo_error, static_cast<double>(std::abs(
            output[frame * 2U] - output[frame * 2U + 1U])));
    }
    const double difference_rms = std::sqrt(
        difference_squares / static_cast<double>(frames));
    std::printf(
        "WASAPI_GATE_EXPANDER_EXTERNAL_CHECK difference_rms=%.9f "
        "stereo_error=%.9f early=%.8f sustain=%.8f tail=%.8f "
        "callback_allocations=%zu callback_failed=%d\n",
        difference_rms, stereo_error, output[0], output[400],
        output[(frames - 1U) * 2U], allocations_after - allocations_before,
        routed.callback_failed() ? 1 : 0);
    if (!expect(difference_rms < 1.0e-6 && stereo_error < 1.0e-6 &&
                    output[400] > 0.009F &&
                    output[(frames - 1U) * 2U] < 0.001F &&
                    allocations_before == allocations_after &&
                    !routed.callback_failed(),
                "WASAPI Gate/Expander follows the synchronized Right detector without allocations")) {
        return false;
    }

    WasapiLiveEffectProcessor block_input(
        WasapiLiveEffectId::gate_expander, {}, {}, {}, parameters);
    GateExpander block_reference(48000.0F, parameters);
    std::array<float, 256U> block_signal{};
    auto block_expected = block_signal;
    std::array<float, 256U> block_output{};
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        const float key = (frame & 1U) == 0U ? 0.5F : -0.5F;
        block_signal[frame * 2U] = key;
        block_signal[frame * 2U + 1U] = key;
    }
    block_expected = block_signal;
    block_reference.process(block_expected, 2U);
    if (!expect(block_input.configure_gate_expander_external_sidechain(false) &&
                    block_input.configure_runtime(stereo_runtime),
                "prepare default Gate/Expander block-input path")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &block_input, block_signal.data(), 2U,
        block_output.data(), 2U, 128U);
    double block_difference_squares = 0.0;
    for (std::size_t sample = 0U; sample < block_output.size(); ++sample) {
        const double difference = static_cast<double>(block_output[sample]) -
                                  block_expected[sample];
        block_difference_squares += difference * difference;
    }
    const double block_difference_rms = std::sqrt(
        block_difference_squares / static_cast<double>(block_output.size()));
    if (!expect(block_difference_rms < 1.0e-6 &&
                    !block_input.callback_failed(),
                "default Gate/Expander route matches its original in-block detector")) {
        return false;
    }

    WasapiLiveEffectProcessor benchmark_block(
        WasapiLiveEffectId::gate_expander, {}, {}, {}, parameters);
    WasapiLiveEffectProcessor benchmark_external(
        WasapiLiveEffectId::gate_expander, {}, {}, {}, parameters);
    if (!expect(benchmark_block.configure_gate_expander_external_sidechain(false) &&
                    benchmark_external.configure_gate_expander_external_sidechain(true) &&
                    benchmark_block.configure_runtime(stereo_runtime) &&
                    benchmark_external.configure_runtime(stereo_runtime),
                "prepare Gate/Expander route benchmark comparators")) {
        return false;
    }
    constexpr std::size_t kBatches = 2000U;
    constexpr std::size_t kCallbacksPerBatch = 8U;
    constexpr std::size_t kMeasuredCallbacks = kBatches * kCallbacksPerBatch;
    std::vector<double> block_callback_us;
    std::vector<double> external_callback_us;
    block_callback_us.reserve(kMeasuredCallbacks);
    external_callback_us.reserve(kMeasuredCallbacks);
    const auto run_callback = [&](WasapiLiveEffectProcessor& processor) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
    };
    for (std::size_t warmup = 0U; warmup < 100U; ++warmup) {
        run_callback(benchmark_block);
        run_callback(benchmark_external);
    }
    const auto bench = [&](WasapiLiveEffectProcessor& processor,
                           std::vector<double>& durations) {
        for (std::size_t batch = 0U; batch < kBatches; ++batch) {
            for (std::size_t callback = 0U;
                 callback < kCallbacksPerBatch; ++callback) {
                const auto started = std::chrono::steady_clock::now();
                run_callback(processor);
                const auto stopped = std::chrono::steady_clock::now();
                durations.push_back(std::chrono::duration<double, std::micro>(
                    stopped - started).count());
            }
        }
    };
    const auto benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    bench(benchmark_block, block_callback_us);
    bench(benchmark_external, external_callback_us);
    const auto benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(block_callback_us.begin(), block_callback_us.end());
    std::sort(external_callback_us.begin(), external_callback_us.end());
    const auto percentile_us = [](const std::vector<double>& values,
                                  std::size_t percentile_per_mille) {
        return values[(values.size() * percentile_per_mille + 999U) / 1000U - 1U];
    };
    constexpr double callback_deadline_us = 128.0 * 1'000'000.0 / 48000.0;
    const double block_p95 = percentile_us(block_callback_us, 95U);
    const double external_p95 = percentile_us(external_callback_us, 95U);
    const auto count_deadline_misses = [&](const std::vector<double>& values) {
        return static_cast<std::size_t>(std::count_if(
            values.begin(), values.end(),
            [&](double value) { return value > callback_deadline_us; }));
    };
    std::printf(
        "WASAPI_GATE_EXPANDER_SIDECHAIN callbacks=%zu frames=128 sample_rate=48000 "
        "deadline_us=%.3f effect_state_bytes=%zu processor_bytes=%zu "
        "reused_detector_scratch_bytes=%zu "
        "block_p50_p95_p99_p99_9_max_us=%.3f/%.3f/%.3f/%.3f/%.3f "
        "external_p50_p95_p99_p99_9_max_us=%.3f/%.3f/%.3f/%.3f/%.3f "
        "block_p95_budget_pct=%.5f external_p95_budget_pct=%.5f "
        "block_deadline_misses=%zu/%zu external_deadline_misses=%zu/%zu "
        "callback_allocations=%zu\n",
        kMeasuredCallbacks, callback_deadline_us, sizeof(GateExpander),
        sizeof(benchmark_external),
        sizeof(float) * WasapiLiveEffectProcessor::kMaxCallbackFrames,
        percentile_us(block_callback_us, 50U), block_p95,
        percentile_us(block_callback_us, 990U),
        percentile_us(block_callback_us, 999U), block_callback_us.back(),
        percentile_us(external_callback_us, 50U), external_p95,
        percentile_us(external_callback_us, 990U),
        percentile_us(external_callback_us, 999U), external_callback_us.back(),
        100.0 * block_p95 / callback_deadline_us,
        100.0 * external_p95 / callback_deadline_us,
        count_deadline_misses(block_callback_us), kMeasuredCallbacks,
        count_deadline_misses(external_callback_us), kMeasuredCallbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    return expect(benchmark_allocations_before == benchmark_allocations_after &&
                      !benchmark_block.callback_failed() &&
                      !benchmark_external.callback_failed(),
                  "Gate/Expander route benchmark completes without callback allocations");
}

bool test_fast_hard_gate_sidechain_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId selected = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("fast-hard-gate", selected) &&
                    selected == WasapiLiveEffectId::fast_hard_gate &&
                    wasapi_live_effect_id(selected) == "fast-hard-gate",
                "register the Fast Hard Gate Windows effect ID")) {
        return false;
    }

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 0U> defaults{};
    constexpr std::array<std::string_view, 8U> external_args{
        "--effect", "fast-hard-gate",
        "--fast-hard-gate-sidechain-source", "external-right",
        "--fast-hard-gate-threshold-db", "-20",
        "--fast-hard-gate-floor-db", "-68",
    };
    constexpr std::array<std::string_view, 4U> block_args{
        "--effect", "fast-hard-gate",
        "--fast-hard-gate-sidechain-source", "block-input",
    };
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--fast-hard-gate-sidechain-source", "external-right",
    };
    constexpr std::array<std::string_view, 4U> invalid_source_args{
        "--effect", "fast-hard-gate",
        "--fast-hard-gate-sidechain-source", "second-device",
    };
    constexpr std::array<std::string_view, 4U> invalid_attack_args{
        "--effect", "fast-hard-gate",
        "--fast-hard-gate-attack-ms", "0.01",
    };
    constexpr std::array<std::string_view, 6U> invalid_floor_args{
        "--effect", "fast-hard-gate",
        "--fast-hard-gate-threshold-db", "-20",
        "--fast-hard-gate-floor-db", "-10",
    };
    if (!expect(parse_wasapi_live_host_options(defaults, options, error) &&
                    !options.fast_hard_gate_external_sidechain &&
                    options.fast_hard_gate.threshold_db == -55.0F &&
                    options.fast_hard_gate.floor_db == -96.0F,
                "keep Fast Hard Gate block-input and project defaults") ||
        !expect(parse_wasapi_live_host_options(external_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::fast_hard_gate &&
                    options.fast_hard_gate_external_sidechain &&
                    options.fast_hard_gate.threshold_db == -20.0F &&
                    options.fast_hard_gate.floor_db == -68.0F,
                "parse Fast Hard Gate detector source and bounded controls") ||
        !expect(parse_wasapi_live_host_options(block_args, options, error) &&
                    !options.fast_hard_gate_external_sidechain,
                "parse the default Fast Hard Gate detector route") ||
        !expect(!parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_source_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_attack_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_floor_args, options, error),
                "reject wrong-effect, unknown, out-of-range, and inconsistent gate options")) {
        return false;
    }
    return true;
}

bool test_fast_hard_gate_external_sidechain_wasapi_path_and_performance() {
    using tabletfx::FastHardGate;
    using tabletfx::FastHardGateParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    FastHardGateParameters parameters;
    parameters.threshold_db = -20.0F;
    parameters.floor_db = -68.0F;
    parameters.hysteresis_db = 0.0F;
    parameters.attack_ms = 0.05F;
    parameters.hold_ms = 0.0F;
    parameters.release_ms = 0.5F;
    WasapiLiveEffectProcessor routed(WasapiLiveEffectId::fast_hard_gate);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor mono_input(WasapiLiveEffectId::fast_hard_gate);
    constexpr WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};
    if (!expect(routed.configure_fast_hard_gate(parameters, true) &&
                    !wrong_effect.configure_fast_hard_gate(parameters, true) &&
                    mono_input.configure_fast_hard_gate(parameters, true) &&
                    routed.configure_runtime(stereo_runtime) &&
                    !mono_input.configure_runtime(mono_runtime) &&
                    routed.fast_hard_gate_memory_bytes() == sizeof(FastHardGate),
                "prepare external-right Fast Hard Gate and reject mono input")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> output{};
    std::array<float, 128U> detector{};
    for (std::size_t frame = 0U; frame < detector.size(); ++frame) {
        const float program = 0.01F;
        const float sidechain = frame < 64U ? 0.5F : 0.0F;
        input[frame * 2U] = program;
        input[frame * 2U + 1U] = sidechain;
        expected[frame * 2U] = program;
        expected[frame * 2U + 1U] = program;
        detector[frame] = sidechain;
    }
    FastHardGate reference(48000.0F, parameters);
    reference.process_with_detector(expected, 2U, detector, 1U);
    const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &routed, input.data(), 2U, output.data(), 2U, 128U);
    const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
    double difference_squares = 0.0;
    for (std::size_t sample = 0U; sample < output.size(); ++sample) {
        const double difference = static_cast<double>(output[sample]) -
                                  static_cast<double>(expected[sample]);
        difference_squares += difference * difference;
    }
    const double difference_rms = std::sqrt(
        difference_squares / static_cast<double>(output.size()));
    if (!expect(difference_rms < 1.0e-6 &&
                    output[62] > 0.009F && output[254] < 0.001F &&
                    allocations_before == allocations_after &&
                    !routed.callback_failed(),
                "WASAPI gate output follows the synchronized Right detector without allocations")) {
        return false;
    }

    WasapiLiveEffectProcessor block_input(WasapiLiveEffectId::fast_hard_gate);
    WasapiLiveEffectProcessor external_right(WasapiLiveEffectId::fast_hard_gate);
    if (!expect(block_input.configure_fast_hard_gate(parameters, false) &&
                    external_right.configure_fast_hard_gate(parameters, true) &&
                    block_input.configure_runtime(stereo_runtime) &&
                    external_right.configure_runtime(stereo_runtime),
                "prepare block-input and external-right performance comparators")) {
        return false;
    }
    constexpr std::size_t kBatches = 2000U;
    constexpr std::size_t kCallbacksPerBatch = 8U;
    constexpr std::size_t kMeasuredCallbacks = kBatches * kCallbacksPerBatch;
    std::vector<double> block_callback_us;
    std::vector<double> external_callback_us;
    block_callback_us.reserve(kMeasuredCallbacks);
    external_callback_us.reserve(kMeasuredCallbacks);
    const auto run_callback = [&](WasapiLiveEffectProcessor& processor) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
    };
    for (std::size_t warmup = 0U; warmup < 100U; ++warmup) {
        run_callback(block_input);
        run_callback(external_right);
    }
    const auto bench = [&](WasapiLiveEffectProcessor& processor,
                           std::vector<double>& durations) {
        for (std::size_t batch = 0U; batch < kBatches; ++batch) {
            for (std::size_t callback = 0U;
                 callback < kCallbacksPerBatch; ++callback) {
                const auto started = std::chrono::steady_clock::now();
                run_callback(processor);
                const auto stopped = std::chrono::steady_clock::now();
                durations.push_back(std::chrono::duration<double, std::micro>(
                    stopped - started).count());
            }
        }
    };
    const auto benchmark_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    bench(block_input, block_callback_us);
    bench(external_right, external_callback_us);
    const auto benchmark_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(block_callback_us.begin(), block_callback_us.end());
    std::sort(external_callback_us.begin(), external_callback_us.end());
    const auto percentile_us = [](const std::vector<double>& values,
                                  std::size_t percentile_per_mille) {
        return values[(values.size() * percentile_per_mille + 999U) / 1000U - 1U];
    };
    constexpr double callback_deadline_us = 128.0 * 1'000'000.0 / 48000.0;
    const double block_p95 = percentile_us(block_callback_us, 95U);
    const double external_p95 = percentile_us(external_callback_us, 95U);
    const auto count_deadline_misses = [&](const std::vector<double>& values) {
        return static_cast<std::size_t>(std::count_if(
            values.begin(), values.end(),
            [&](double value) { return value > callback_deadline_us; }));
    };
    std::printf(
        "WASAPI_FAST_HARD_GATE_SIDECHAIN frames=128 sample_rate=48000 "
        "deadline_us=%.3f gate_state_bytes=%zu processor_bytes=%zu "
        "reused_detector_scratch_bytes=%zu "
        "block_p50_p95_p99_p99_9_max_us=%.3f/%.3f/%.3f/%.3f/%.3f "
        "external_p50_p95_p99_p99_9_max_us=%.3f/%.3f/%.3f/%.3f/%.3f "
        "block_p95_budget_pct=%.5f external_p95_budget_pct=%.5f "
        "block_deadline_misses=%zu/%zu external_deadline_misses=%zu/%zu "
        "callback_allocations=%zu\n",
        callback_deadline_us, routed.fast_hard_gate_memory_bytes(),
        sizeof(routed), sizeof(float) * WasapiLiveEffectProcessor::kMaxCallbackFrames,
        percentile_us(block_callback_us, 50U), block_p95,
        percentile_us(block_callback_us, 990U),
        percentile_us(block_callback_us, 999U), block_callback_us.back(),
        percentile_us(external_callback_us, 50U), external_p95,
        percentile_us(external_callback_us, 990U),
        percentile_us(external_callback_us, 999U), external_callback_us.back(),
        100.0 * block_p95 / callback_deadline_us,
        100.0 * external_p95 / callback_deadline_us,
        count_deadline_misses(block_callback_us), kMeasuredCallbacks,
        count_deadline_misses(external_callback_us), kMeasuredCallbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    return expect(benchmark_allocations_before == benchmark_allocations_after &&
                      !block_input.callback_failed() &&
                      !external_right.callback_failed(),
                  "WASAPI gate benchmark completes within the callback path without allocations");
}

bool test_noise_gate_sidechain_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId selected = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("noise-gate", selected) &&
                    selected == WasapiLiveEffectId::noise_gate &&
                    wasapi_live_effect_id(selected) == "noise-gate",
                "register the Noise Gate Windows effect ID")) {
        return false;
    }
    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 0U> defaults{};
    constexpr std::array<std::string_view, 14U> external_args{
        "--effect", "noise-gate",
        "--noise-gate-sidechain-source", "external-right",
        "--noise-gate-threshold-db", "-20",
        "--noise-gate-attenuation-db", "-72",
        "--noise-gate-hysteresis-db", "2",
        "--noise-gate-attack-ms", "3",
        "--noise-gate-hold-ms", "40",
    };
    constexpr std::array<std::string_view, 4U> block_args{
        "--effect", "noise-gate",
        "--noise-gate-sidechain-source", "block-input",
    };
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--noise-gate-sidechain-source", "external-right",
    };
    constexpr std::array<std::string_view, 4U> invalid_source_args{
        "--effect", "noise-gate",
        "--noise-gate-sidechain-source", "second-device",
    };
    constexpr std::array<std::string_view, 4U> invalid_attack_args{
        "--effect", "noise-gate",
        "--noise-gate-attack-ms", "-1",
    };
    if (!expect(parse_wasapi_live_host_options(defaults, options, error) &&
                    !options.noise_gate_external_sidechain &&
                    options.noise_gate.threshold_db == -60.0F &&
                    options.noise_gate.attenuation_db == -72.0F,
                "keep Noise Gate Block Input and project defaults") ||
        !expect(parse_wasapi_live_host_options(external_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::noise_gate &&
                    options.noise_gate_external_sidechain &&
                    options.noise_gate.threshold_db == -20.0F &&
                    options.noise_gate.attenuation_db == -72.0F &&
                    options.noise_gate.hysteresis_db == 2.0F &&
                    options.noise_gate.attack_ms == 3.0F &&
                    options.noise_gate.hold_ms == 40.0F,
                "parse Noise Gate external detector and parameter settings") ||
        !expect(parse_wasapi_live_host_options(block_args, options, error) &&
                    !options.noise_gate_external_sidechain,
                "parse the default Noise Gate input detector route") ||
        !expect(!parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_source_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_attack_args, options, error),
                "reject wrong-effect, unknown, and out-of-range Noise Gate options")) {
        return false;
    }
    return true;
}

bool test_noise_gate_external_sidechain_wasapi_path_and_performance() {
    using tabletfx::NoiseGate;
    using tabletfx::NoiseGateParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    NoiseGateParameters parameters;
    parameters.threshold_db = -20.0F;
    parameters.attenuation_db = -72.0F;
    parameters.hysteresis_db = 0.0F;
    parameters.attack_ms = 0.0F;
    parameters.hold_ms = 0.0F;
    parameters.release_ms = 0.0F;
    WasapiLiveEffectProcessor routed(WasapiLiveEffectId::noise_gate);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor mono_input(WasapiLiveEffectId::noise_gate);
    constexpr WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};
    if (!expect(routed.configure_noise_gate(parameters, true) &&
                    !wrong_effect.configure_noise_gate(parameters, true) &&
                    mono_input.configure_noise_gate(parameters, true) &&
                    routed.configure_runtime(stereo_runtime) &&
                    !mono_input.configure_runtime(mono_runtime) &&
                    routed.noise_gate_memory_bytes() >=
                        sizeof(NoiseGate) + sizeof(NoiseGateParameters),
                "prepare external-right Noise Gate and reject mono input")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> output{};
    std::array<float, 128U> detector{};
    for (std::size_t frame = 0U; frame < detector.size(); ++frame) {
        const float program = 0.01F;
        const float sidechain = frame < 64U ? 0.5F : 0.0F;
        input[frame * 2U] = program;
        input[frame * 2U + 1U] = sidechain;
        expected[frame * 2U] = program;
        expected[frame * 2U + 1U] = program;
        detector[frame] = sidechain;
    }
    NoiseGate reference(48000.0F, parameters);
    reference.process_with_detector(expected, 2U, detector, 1U);
    const auto allocations_before = allocation_count.load(
        std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &routed, input.data(), 2U, output.data(), 2U, 128U);
    const auto allocations_after = allocation_count.load(
        std::memory_order_relaxed);
    double difference_squares = 0.0;
    double stereo_error = 0.0;
    for (std::size_t frame = 0U; frame < detector.size(); ++frame) {
        const double difference = static_cast<double>(output[frame * 2U]) -
                                  static_cast<double>(expected[frame * 2U]);
        difference_squares += difference * difference;
        stereo_error = std::max(stereo_error, static_cast<double>(
            std::abs(output[frame * 2U] - output[frame * 2U + 1U])));
    }
    const double difference_rms = std::sqrt(
        difference_squares / static_cast<double>(detector.size()));
    if (!expect(difference_rms < 1.0e-6 && stereo_error < 1.0e-6 &&
                    output[0] > 0.009F && output[254] < 0.001F &&
                    allocations_before == allocations_after &&
                    !routed.callback_failed(),
                "WASAPI Noise Gate matches external Right detector reference without allocations")) {
        return false;
    }

    WasapiLiveEffectProcessor block_input(WasapiLiveEffectId::noise_gate);
    WasapiLiveEffectProcessor external_right(WasapiLiveEffectId::noise_gate);
    if (!expect(block_input.configure_noise_gate(parameters, false) &&
                    external_right.configure_noise_gate(parameters, true) &&
                    block_input.configure_runtime(stereo_runtime) &&
                    external_right.configure_runtime(stereo_runtime),
                "prepare Noise Gate block-input and external-right performance comparators")) {
        return false;
    }
    constexpr std::size_t kBatches = 2000U;
    constexpr std::size_t kCallbacksPerBatch = 8U;
    constexpr std::size_t kMeasuredCallbacks = kBatches * kCallbacksPerBatch;
    std::vector<double> block_callback_us;
    std::vector<double> external_callback_us;
    block_callback_us.reserve(kMeasuredCallbacks);
    external_callback_us.reserve(kMeasuredCallbacks);
    const auto run_callback = [&](WasapiLiveEffectProcessor& processor) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
    };
    for (std::size_t warmup = 0U; warmup < 100U; ++warmup) {
        run_callback(block_input);
        run_callback(external_right);
    }
    const auto bench = [&](WasapiLiveEffectProcessor& processor,
                           std::vector<double>& durations) {
        for (std::size_t batch = 0U; batch < kBatches; ++batch) {
            for (std::size_t callback = 0U;
                 callback < kCallbacksPerBatch; ++callback) {
                const auto started = std::chrono::steady_clock::now();
                run_callback(processor);
                const auto stopped = std::chrono::steady_clock::now();
                durations.push_back(std::chrono::duration<double, std::micro>(
                    stopped - started).count());
            }
        }
    };
    const auto benchmark_allocations_before = allocation_count.load(
        std::memory_order_relaxed);
    bench(block_input, block_callback_us);
    bench(external_right, external_callback_us);
    const auto benchmark_allocations_after = allocation_count.load(
        std::memory_order_relaxed);
    std::sort(block_callback_us.begin(), block_callback_us.end());
    std::sort(external_callback_us.begin(), external_callback_us.end());
    const auto percentile_us = [](const std::vector<double>& values,
                                  std::size_t percentile_per_mille) {
        return values[(values.size() * percentile_per_mille + 999U) / 1000U - 1U];
    };
    constexpr double callback_deadline_us = 128.0 * 1'000'000.0 / 48000.0;
    const double block_p95 = percentile_us(block_callback_us, 95U);
    const double external_p95 = percentile_us(external_callback_us, 95U);
    const auto count_deadline_misses = [&](const std::vector<double>& values) {
        return static_cast<std::size_t>(std::count_if(
            values.begin(), values.end(),
            [&](double value) { return value > callback_deadline_us; }));
    };
    std::printf(
        "WASAPI_NOISE_GATE_SIDECHAIN frames=128 sample_rate=48000 "
        "deadline_us=%.3f gate_state_bytes=%zu processor_bytes=%zu "
        "reused_detector_scratch_bytes=%zu "
        "block_p50_p95_p99_p99_9_max_us=%.3f/%.3f/%.3f/%.3f/%.3f "
        "external_p50_p95_p99_p99_9_max_us=%.3f/%.3f/%.3f/%.3f/%.3f "
        "block_p95_budget_pct=%.5f external_p95_budget_pct=%.5f "
        "block_deadline_misses=%zu/%zu external_deadline_misses=%zu/%zu "
        "callback_allocations=%zu\n",
        callback_deadline_us, routed.noise_gate_memory_bytes(),
        sizeof(routed), sizeof(float) * WasapiLiveEffectProcessor::kMaxCallbackFrames,
        percentile_us(block_callback_us, 50U), block_p95,
        percentile_us(block_callback_us, 990U),
        percentile_us(block_callback_us, 999U), block_callback_us.back(),
        percentile_us(external_callback_us, 50U), external_p95,
        percentile_us(external_callback_us, 990U),
        percentile_us(external_callback_us, 999U), external_callback_us.back(),
        100.0 * block_p95 / callback_deadline_us,
        100.0 * external_p95 / callback_deadline_us,
        count_deadline_misses(block_callback_us), kMeasuredCallbacks,
        count_deadline_misses(external_callback_us), kMeasuredCallbacks,
        benchmark_allocations_after - benchmark_allocations_before);
    return expect(benchmark_allocations_before == benchmark_allocations_after &&
                      !block_input.callback_failed() &&
                      !external_right.callback_failed(),
                  "WASAPI Noise Gate benchmark completes without callback allocations");
}

bool test_fractal_diatonic_guide_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId selected = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id(
                    "fractal-diatonic-harmonizer", selected) &&
                    selected == WasapiLiveEffectId::fractal_diatonic_harmonizer &&
                    wasapi_live_effect_id(selected) ==
                        "fractal-diatonic-harmonizer",
                "register the Windows Fractal Diatonic Harmonizer ID")) {
        return false;
    }

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 0U> defaults{};
    constexpr std::array<std::string_view, 2U> selected_effect{
        "--effect", "fractal-diatonic-harmonizer"};
    constexpr std::array<std::string_view, 4U> internal_args{
        "--effect", "fractal-diatonic-harmonizer",
        "--fractal-diatonic-guide-source", "internal"};
    constexpr std::array<std::string_view, 4U> external_args{
        "--effect", "fractal-diatonic-harmonizer",
        "--fractal-diatonic-guide-source", "external-right"};
    constexpr std::array<std::string_view, 6U> learned_external_args{
        "--effect", "fractal-diatonic-harmonizer",
        "--fractal-diatonic-guide-source", "external-right",
        "--fractal-diatonic-learn", "on"};
    constexpr std::array<std::string_view, 6U> external_learn_off_args{
        "--effect", "fractal-diatonic-harmonizer",
        "--fractal-diatonic-guide-source", "external-right",
        "--fractal-diatonic-learn", "off"};
    constexpr std::array<std::string_view, 4U> stepped_quantize_args{
        "--effect", "fractal-diatonic-harmonizer",
        "--fractal-diatonic-quantize", "stepped"};
    constexpr std::array<std::string_view, 4U> smooth_quantize_args{
        "--effect", "fractal-diatonic-harmonizer",
        "--fractal-diatonic-quantize", "smooth"};
    constexpr std::array<std::string_view, 4U> invalid_quantize_args{
        "--effect", "fractal-diatonic-harmonizer",
        "--fractal-diatonic-quantize", "polyphonic"};
    constexpr std::array<std::string_view, 4U> invalid_source_args{
        "--effect", "fractal-diatonic-harmonizer",
        "--fractal-diatonic-guide-source", "second-device"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--fractal-diatonic-guide-source", "external-right"};
    constexpr std::array<std::string_view, 4U> wrong_learn_effect_args{
        "--effect", "peak-limiter",
        "--fractal-diatonic-learn", "on"};
    constexpr std::array<std::string_view, 4U> wrong_quantize_effect_args{
        "--effect", "peak-limiter",
        "--fractal-diatonic-quantize", "stepped"};
    constexpr std::array<std::string_view, 3U> missing_source_args{
        "--effect", "fractal-diatonic-harmonizer",
        "--fractal-diatonic-guide-source"};
    if (!expect(parse_wasapi_live_host_options(defaults, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::peak_limiter &&
                    !options.fractal_diatonic_external_guide &&
                    !options.fractal_diatonic_harmonizer.learn &&
                    options.fractal_diatonic_harmonizer.pitch_quantize_mode ==
                        tabletfx::effects::FractalDiatonicPitchQuantizeMode::Smooth,
                "keep external guide and Learn disabled and Smooth selected by default") ||
        !expect(parse_wasapi_live_host_options(
                    selected_effect, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::fractal_diatonic_harmonizer &&
                    !options.fractal_diatonic_external_guide,
                "select the Windows harmonizer with internal tracking") ||
        !expect(parse_wasapi_live_host_options(internal_args, options, error) &&
                    !options.fractal_diatonic_external_guide,
                "parse internal vocal tracking") ||
        !expect(parse_wasapi_live_host_options(external_args, options, error) &&
                    options.fractal_diatonic_external_guide &&
                    options.fractal_diatonic_harmonizer.learn,
                "external guide enables root-note Learn by default") ||
        !expect(parse_wasapi_live_host_options(
                    learned_external_args, options, error) &&
                    options.fractal_diatonic_external_guide &&
                    options.fractal_diatonic_harmonizer.learn,
                "allow explicit root-note Learn on for the external guide") ||
        !expect(parse_wasapi_live_host_options(
                    external_learn_off_args, options, error) &&
                    options.fractal_diatonic_external_guide &&
                    !options.fractal_diatonic_harmonizer.learn,
                "allow explicit Learn off to retain the manual key") ||
        !expect(parse_wasapi_live_host_options(
                    stepped_quantize_args, options, error) &&
                    options.fractal_diatonic_harmonizer.pitch_quantize_mode ==
                        tabletfx::effects::FractalDiatonicPitchQuantizeMode::Stepped,
                "parse stepped Diatonic pitch quantization") ||
        !expect(parse_wasapi_live_host_options(
                    smooth_quantize_args, options, error) &&
                    options.fractal_diatonic_harmonizer.pitch_quantize_mode ==
                        tabletfx::effects::FractalDiatonicPitchQuantizeMode::Smooth,
                "parse smooth Diatonic pitch quantization") ||
        !expect(!parse_wasapi_live_host_options(invalid_source_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_quantize_args, options, error) &&
                    !parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        wrong_learn_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        wrong_quantize_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(missing_source_args, options, error),
                "reject invalid, missing, or wrong-effect guide routes")) {
        return false;
    }
    return true;
}

bool test_fractal_diatonic_external_guide_wasapi_path() {
    using tabletfx::PeakLimiter;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::effects::FractalDiatonicHarmonizer;
    using tabletfx::effects::FractalDiatonicHarmonizerConfig;

    WasapiLiveEffectProcessor processor(
        WasapiLiveEffectId::fractal_diatonic_harmonizer);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor external_mono(
        WasapiLiveEffectId::fractal_diatonic_harmonizer);
    WasapiLiveEffectProcessor internal_mono(
        WasapiLiveEffectId::fractal_diatonic_harmonizer);
    constexpr WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};

    FractalDiatonicHarmonizerConfig config;
    config.learn = true;
    config.pitch_quantize_mode =
        tabletfx::effects::FractalDiatonicPitchQuantizeMode::Stepped;
    if (!expect(processor.configure_fractal_diatonic_harmonizer(config) &&
                    processor.configure_fractal_diatonic_external_guide(true) &&
                    !wrong_effect.configure_fractal_diatonic_external_guide(true) &&
                    !wrong_effect.configure_fractal_diatonic_harmonizer(config) &&
                    external_mono.configure_fractal_diatonic_external_guide(true) &&
                    internal_mono.configure_fractal_diatonic_harmonizer(config) &&
                    processor.configure_runtime(stereo_runtime) &&
                    !external_mono.configure_runtime(mono_runtime) &&
                    internal_mono.configure_runtime(mono_runtime),
                "require one stereo capture endpoint only for external guidance")) {
        return false;
    }

    FractalDiatonicHarmonizer reference(48000.0F, 2U);
    reference.configure(config);
    PeakLimiter reference_limiter;
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    std::array<float, 256U> expected{};
    std::array<float, 128U> guide{};
    constexpr std::size_t kCallbacks = 188U;
    std::array<double, kCallbacks> callback_us{};
    constexpr double kPi = 3.14159265358979323846;
    double vocal_phase = 0.0;
    double guide_phase = 0.0;
    constexpr double vocal_hz = 293.664768;
    constexpr double guide_hz = 261.625565;
    double difference_energy = 0.0;
    const std::size_t state_bytes =
        processor.fractal_diatonic_harmonizer_memory_bytes();
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);

    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        for (std::size_t frame = 0U; frame < guide.size(); ++frame) {
            const float vocal = static_cast<float>(
                0.12 * std::sin(vocal_phase) +
                0.035 * std::sin(2.0 * vocal_phase + 0.2) +
                0.015 * std::sin(3.0 * vocal_phase + 0.1));
            const float guitar = static_cast<float>(
                0.18 * std::sin(guide_phase) +
                0.035 * std::sin(2.0 * guide_phase + 0.15));
            vocal_phase += 2.0 * kPi * vocal_hz / 48000.0;
            guide_phase += 2.0 * kPi * guide_hz / 48000.0;
            if (vocal_phase >= 2.0 * kPi) vocal_phase -= 2.0 * kPi;
            if (guide_phase >= 2.0 * kPi) guide_phase -= 2.0 * kPi;
            input[frame * 2U] = vocal;
            input[frame * 2U + 1U] = guitar;
            expected[frame * 2U] = vocal;
            expected[frame * 2U + 1U] = vocal;
            guide[frame] = guitar;
        }
        reference.process_with_guide(expected, 2U, guide, 1U);
        reference_limiter.process(expected, 2U);

        const auto start = std::chrono::steady_clock::now();
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        const auto end = std::chrono::steady_clock::now();
        callback_us[callback] =
            std::chrono::duration<double, std::micro>(end - start).count();
        for (std::size_t sample = 0U; sample < output.size(); ++sample) {
            if (!std::isfinite(output[sample]) || !std::isfinite(expected[sample])) {
                return expect(false, "WASAPI harmonizer output remains finite");
            }
            const double delta = static_cast<double>(output[sample]) -
                                 static_cast<double>(expected[sample]);
            difference_energy += delta * delta;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double difference_rms = std::sqrt(
        difference_energy / static_cast<double>(kCallbacks * output.size()));
    std::sort(callback_us.begin(), callback_us.end());
    double total_callback_us = 0.0;
    for (const double elapsed : callback_us) total_callback_us += elapsed;
    const double mean_callback_us =
        total_callback_us / static_cast<double>(kCallbacks);
    const std::size_t p95_index = (kCallbacks * 95U + 99U) / 100U - 1U;
    const double p95_callback_us = callback_us[p95_index];
    constexpr double kCallbackBudgetUs = 128.0 * 1.0e6 / 48000.0;
    std::printf(
        "WASAPI_FRACTAL_DIATONIC_GUIDE callbacks=%zu difference_rms=%.9f "
        "mean_callback_us=%.3f p95_callback_us=%.3f callback_budget_us=%.3f "
        "mean_budget_percent=%.2f p95_budget_percent=%.2f "
        "processor_object_bytes=%zu effect_state_bytes=%zu "
        "reused_guide_scratch_bytes=%zu callback_allocations=%zu "
        "reference_detected_hz=%.2f reference_learned_key=%d\n",
        kCallbacks, difference_rms, mean_callback_us, p95_callback_us,
        kCallbackBudgetUs, 100.0 * mean_callback_us / kCallbackBudgetUs,
        100.0 * p95_callback_us / kCallbackBudgetUs, sizeof(processor),
        state_bytes, sizeof(float) * WasapiLiveEffectProcessor::kMaxCallbackFrames,
        allocations_after - allocations_before,
        reference.detected_input_frequency_hz(), reference.config().key);
    return expect(state_bytes == reference.memory_bytes() &&
                      state_bytes > sizeof(reference) &&
                      difference_rms < 1.0e-6 &&
                      std::abs(reference.detected_input_frequency_hz() -
                               static_cast<float>(vocal_hz)) < 3.0F &&
                      reference.config().key == 0 &&
                      allocations_before == allocations_after &&
                      !processor.callback_failed(),
                  "WASAPI external guide matches shared harmonizer DSP without allocation");
}

bool test_shuffling_looper_windows_route() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::WasapiShufflingLooperCommand;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;
    using tabletfx::effects::ShufflingLooper;
    using tabletfx::effects::ShufflingLooperParameters;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 2U> defaults{
        "--effect", "shuffling-looper"};
    constexpr std::array<std::string_view, 32U> configured{
        "--effect", "shuffling-looper",
        "--shuffling-looper-slices", "12",
        "--shuffling-looper-sequence-length", "16",
        "--shuffling-looper-shuffle", "0.25",
        "--shuffling-looper-pitch-probability", "0.1",
        "--shuffling-looper-reverse-probability", "0.2",
        "--shuffling-looper-repeat-probability", "0.3",
        "--shuffling-looper-smoothing", "0.4",
        "--shuffling-looper-sequence-drift", "0.5",
        "--shuffling-looper-playback", "0.6",
        "--shuffling-looper-low-cut-hz", "80",
        "--shuffling-looper-high-cut-hz", "9000",
        "--shuffling-looper-interval1-semitones", "-7",
        "--shuffling-looper-interval2-semitones", "5",
        "--shuffling-looper-quantize", "on",
        "--shuffling-looper-tempo-bpm", "95"};
    constexpr std::array<std::string_view, 4U> invalid_slice_count{
        "--effect", "shuffling-looper", "--shuffling-looper-slices", "1"};
    constexpr std::array<std::string_view, 4U> invalid_cutoff{
        "--effect", "shuffling-looper", "--shuffling-looper-low-cut-hz", "19"};
    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "clean-boost", "--shuffling-looper-playback", "0.5"};
    constexpr std::array<std::string_view, 4U> non_finite_playback{
        "--effect", "shuffling-looper", "--shuffling-looper-playback", "nan"};
    if (!expect(parse_wasapi_live_effect_id("shuffling-looper", effect) &&
                    wasapi_live_effect_id(effect) == "shuffling-looper" &&
                    parse_wasapi_live_host_options(defaults, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::shuffling_looper &&
                    options.shuffling_looper.slices == 8U &&
                    options.shuffling_looper.sequence_length == 8U &&
                    options.shuffling_looper.playback == 0.7F &&
                    !options.shuffling_looper.quantize_recording &&
                    parse_wasapi_live_host_options(configured, options, error) &&
                    options.shuffling_looper.slices == 12U &&
                    options.shuffling_looper.sequence_length == 16U &&
                    options.shuffling_looper.shuffle == 0.25F &&
                    options.shuffling_looper.pitch_probability == 0.1F &&
                    options.shuffling_looper.reverse_probability == 0.2F &&
                    options.shuffling_looper.repeat_probability == 0.3F &&
                    options.shuffling_looper.smoothing == 0.4F &&
                    options.shuffling_looper.sequence_drift == 0.5F &&
                    options.shuffling_looper.playback == 0.6F &&
                    options.shuffling_looper.low_cut_hz == 80.0F &&
                    options.shuffling_looper.high_cut_hz == 9000.0F &&
                    options.shuffling_looper.interval1_semitones == -7 &&
                    options.shuffling_looper.interval2_semitones == 5 &&
                    options.shuffling_looper.quantize_recording &&
                    options.shuffling_looper.tempo_bpm == 95.0F &&
                    !parse_wasapi_live_host_options(
                        invalid_slice_count, options, error) &&
                    !parse_wasapi_live_host_options(
                        invalid_cutoff, options, error) &&
                    !parse_wasapi_live_host_options(wrong_effect, options, error) &&
                    !parse_wasapi_live_host_options(
                        non_finite_playback, options, error),
                "parse default and bounded Shuffling Looper controls and reject invalid routes")) {
        return false;
    }

    WasapiLiveEffectProcessor wrong_route(WasapiLiveEffectId::clean_boost);
    if (!expect(!wrong_route.configure_shuffling_looper(
                        ShufflingLooperParameters{}) &&
                    !wrong_route.request_shuffling_looper_command(
                        WasapiShufflingLooperCommand::record),
                "reject Shuffling Looper configuration and transport on another route")) {
        return false;
    }
    WasapiLiveEffectProcessor over_rate(WasapiLiveEffectId::shuffling_looper);
    if (!expect(!over_rate.configure_runtime(
                    WasapiRuntimeInfo{96001U, 128U, 2U, 2U}) &&
                    !over_rate.ready(),
                "reject Shuffling Looper runtime above its 96 kHz limit")) {
        return false;
    }

    std::vector<float> guitar_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(guitar_samples, fixture_found) ||
        !fixture_found || guitar_samples.size() < 48000U * 2U) {
        return expect(false,
            "load one second of local Guitar-TECHS DI for the Windows Shuffling Looper");
    }
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::shuffling_looper);
    ShufflingLooperParameters parameters;
    if (!expect(processor.supported() &&
                    processor.configure_shuffling_looper(parameters) &&
                    processor.configure_runtime(runtime),
                "prepare the default four-second Windows Shuffling Looper before audio starts")) {
        return false;
    }
    const std::size_t expected_memory = sizeof(ShufflingLooper) +
        ShufflingLooper::kDefaultCapacityFramesAt48k * 2U * sizeof(float);
    if (!expect(processor.shuffling_looper_memory_bytes() == expected_memory &&
                    !processor.request_shuffling_looper_command(
                        WasapiShufflingLooperCommand::none) &&
                    processor.request_shuffling_looper_command(
                        WasapiShufflingLooperCommand::record) &&
                    !processor.request_shuffling_looper_command(
                        WasapiShufflingLooperCommand::stop_recording),
                "report fixed stereo state and reject invalid or overlapping transport requests")) {
        return false;
    }

    std::array<float, 256U> block_output{};
    std::array<float, 256U> silence{};
    constexpr std::size_t kCaptureFrames = 48000U;
    allocation_count.store(0U, std::memory_order_relaxed);
    const std::size_t allocations_before = allocation_count.load(
        std::memory_order_relaxed);
    for (std::size_t offset = 0U; offset < kCaptureFrames; offset += 128U) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, guitar_samples.data() + offset * 2U, 2U,
            block_output.data(), 2U, 128U);
    }
    if (!expect(processor.request_shuffling_looper_command(
                    WasapiShufflingLooperCommand::stop_recording),
                "queue end of Shuffling Looper recording")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &processor, silence.data(), 2U, block_output.data(), 2U, 128U);
    const std::array<float, 256U> first_playback = block_output;
    double playback_energy = 0.0;
    for (const float sample : block_output) {
        playback_energy += static_cast<double>(sample) * sample;
    }
    if (!expect(processor.request_shuffling_looper_command(
                    WasapiShufflingLooperCommand::randomize),
                "queue Shuffling Looper sequence randomization")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &processor, silence.data(), 2U, block_output.data(), 2U, 128U);
    double randomized_energy = 0.0;
    for (const float sample : block_output) {
        randomized_energy += static_cast<double>(sample) * sample;
    }
    double randomize_difference_energy = 0.0;
    for (std::size_t sample = 0U; sample < block_output.size(); ++sample) {
        const double difference = static_cast<double>(block_output[sample]) -
            first_playback[sample];
        randomize_difference_energy += difference * difference;
    }
    const std::size_t transport_callback_allocations = allocation_count.load(
        std::memory_order_relaxed);

    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::peak_limiter);
    if (!expect(baseline.configure_runtime(runtime),
                "prepare the equivalent peak-limiter callback baseline")) {
        return false;
    }
    constexpr std::size_t kMeasuredCallbacks = 2000U;
    std::vector<double> callback_us;
    callback_us.reserve(kMeasuredCallbacks);
    const auto measure = [&](WasapiLiveEffectProcessor& measured) {
        callback_us.clear();
        for (std::size_t call = 0U; call < 64U; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                &measured, guitar_samples.data(), 2U,
                block_output.data(), 2U, 128U);
        }
        for (std::size_t call = 0U; call < kMeasuredCallbacks; ++call) {
            const auto start = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &measured, guitar_samples.data(), 2U,
                block_output.data(), 2U, 128U);
            callback_us.push_back(std::chrono::duration<double, std::micro>(
                std::chrono::steady_clock::now() - start).count());
        }
        std::sort(callback_us.begin(), callback_us.end());
        return callback_us[(callback_us.size() * 95U) / 100U];
    };
    allocation_count.store(0U, std::memory_order_relaxed);
    const double baseline_p95_us = measure(baseline);
    const double active_p95_us = measure(processor);
    const std::size_t allocations_after = allocation_count.load(
        std::memory_order_relaxed);
    const double callback_budget_us = 128.0 * 1000000.0 / 48000.0;
    std::printf(
        "WASAPI_SHUFFLING_LOOPER fixture=local-guitar-techs frames=%zu "
        "state_bytes=%zu baseline_p95_us=%.3f active_p95_us=%.3f "
        "baseline_p95_budget_percent=%.4f active_p95_budget_percent=%.4f "
        "incremental_p95_budget_percent=%.4f algorithmic_latency_frames=0 "
        "callback_allocations=%zu\n",
        kCaptureFrames, processor.shuffling_looper_memory_bytes(),
        baseline_p95_us, active_p95_us,
        100.0 * baseline_p95_us / callback_budget_us,
        100.0 * active_p95_us / callback_budget_us,
        100.0 * std::max(0.0, active_p95_us - baseline_p95_us) /
            callback_budget_us,
        allocations_after - allocations_before);

    if (!expect(processor.request_shuffling_looper_command(
                    WasapiShufflingLooperCommand::stop),
                "queue Shuffling Looper stop")) {
        return false;
    }
    for (std::size_t call = 0U; call < 16U; ++call) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, silence.data(), 2U, block_output.data(), 2U, 128U);
    }
    if (!expect(processor.request_shuffling_looper_command(
                    WasapiShufflingLooperCommand::play),
                "queue Shuffling Looper replay")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &processor, silence.data(), 2U, block_output.data(), 2U, 128U);
    double replay_energy = 0.0;
    for (const float sample : block_output) {
        replay_energy += static_cast<double>(sample) * sample;
    }
    if (!expect(processor.request_shuffling_looper_command(
                    WasapiShufflingLooperCommand::clear),
                "queue Shuffling Looper clear")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &processor, silence.data(), 2U, block_output.data(), 2U, 128U);
    const bool clear_output_is_silent = std::all_of(
        block_output.begin(), block_output.end(),
        [](const float sample) { return sample == 0.0F; });
    const std::size_t final_allocations = allocation_count.load(
        std::memory_order_relaxed);
    return expect(playback_energy > 1.0e-5 && randomized_energy > 1.0e-5 &&
                      randomize_difference_energy > 1.0e-6 &&
                      replay_energy > 1.0e-5 && clear_output_is_silent &&
                      transport_callback_allocations == 0U &&
                      allocations_before == allocations_after &&
                      allocations_before == final_allocations &&
                      processor.shuffling_looper_memory_bytes() == expected_memory &&
                      processor.ready() && !processor.callback_failed() &&
                      !baseline.callback_failed(),
                  "Windows Shuffling Looper records, slices, randomizes, stops, replays, clears, and allocates nothing in callbacks");
}

bool test_glooper_windows_route() {
    using tabletfx::audio::WasapiGlooperCommand;
    using tabletfx::audio::WasapiGlooperConfig;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 2U> default_arguments{
        "--effect", "glooper"};
    constexpr std::array<std::string_view, 4U> shifted_arguments{
        "--effect", "glooper", "--glooper-pitch-shift-semitones", "12"};
    constexpr std::array<std::string_view, 4U> negative_shift_arguments{
        "--effect", "glooper", "--glooper-pitch-shift-semitones", "-12"};
    constexpr std::array<std::string_view, 4U> invalid_shift_arguments{
        "--effect", "glooper", "--glooper-pitch-shift-semitones", "12.1"};
    constexpr std::array<std::string_view, 4U> wrong_route_arguments{
        "--effect", "clean-boost", "--glooper-pitch-shift-semitones", "5"};
    if (!expect(parse_wasapi_live_effect_id("glooper", effect) &&
                    wasapi_live_effect_id(effect) == "glooper" &&
                    parse_wasapi_live_host_options(
                        default_arguments, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::glooper &&
                    options.glooper.pitch_shift_semitones == 0.0F &&
                    parse_wasapi_live_host_options(
                        shifted_arguments, options, error) &&
                    options.glooper.pitch_shift_semitones == 12.0F &&
                    parse_wasapi_live_host_options(
                        negative_shift_arguments, options, error) &&
                    options.glooper.pitch_shift_semitones == -12.0F &&
                    !parse_wasapi_live_host_options(
                        invalid_shift_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        wrong_route_arguments, options, error),
                "parse bounded Windows Glooper pitch options and reject invalid routes")) {
        return false;
    }

    WasapiLiveEffectProcessor wrong_route(WasapiLiveEffectId::clean_boost);
    if (!expect(!wrong_route.configure_glooper(WasapiGlooperConfig{}) &&
                    !wrong_route.request_glooper_command(
                        0U, WasapiGlooperCommand::record),
                "reject Glooper setup and transport on another Windows effect")) {
        return false;
    }

    std::vector<float> guitar_samples;
    bool guitar_fixture_found = false;
    if (!load_guitar_techs_fixture(guitar_samples, guitar_fixture_found)) {
        return expect(false, "decode the local Guitar-TECHS DI fixture for Glooper");
    }
    if (!guitar_fixture_found) {
        constexpr double kTwoPi = 6.28318530717958647692;
        guitar_samples.resize(48000U * 2U);
        for (std::size_t frame = 0U; frame < 48000U; ++frame) {
            const float sample = static_cast<float>(0.1 * std::sin(
                kTwoPi * 220.0 * static_cast<double>(frame) / 48000.0));
            guitar_samples[frame * 2U] = sample;
            guitar_samples[frame * 2U + 1U] = sample;
        }
    }
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    const std::size_t frames = guitar_samples.size() / 2U;
    std::vector<float> neutral_output(guitar_samples.size(), 0.0F);
    std::vector<float> shifted_output(guitar_samples.size(), 0.0F);
    std::size_t neutral_memory_bytes = 0U;
    std::size_t shifted_memory_bytes = 0U;

    const auto render = [&](const float semitones,
                            std::vector<float>& captured) -> bool {
        WasapiLiveEffectProcessor processor(WasapiLiveEffectId::glooper);
        const WasapiGlooperConfig config{semitones};
        if (!processor.supported() ||
            !processor.configure_glooper(config) ||
            !processor.configure_runtime(runtime)) {
            return expect(false, "prepare the Windows Glooper route before callbacks");
        }
        const std::size_t state_bytes = processor.glooper_memory_bytes();
        const std::uint32_t latency_frames =
            processor.glooper_algorithmic_latency_frames();
        (semitones == 0.0F ? neutral_memory_bytes : shifted_memory_bytes) =
            state_bytes;
        if (!expect(state_bytes > 1536000U &&
                        latency_frames == (semitones == 0.0F ? 0U : 128U),
                    "report prepared Glooper state and selected pitch latency")) {
            return false;
        }
        if (!expect(!processor.request_glooper_command(
                        tabletfx::effects::Glooper::kLaneCount,
                        WasapiGlooperCommand::record),
                    "reject an out-of-range Glooper lane command")) {
            return false;
        }

        std::array<float, 256U> block_output{};
        std::array<float, 256U> silence{};
        if (!expect(processor.request_glooper_command(
                        0U, WasapiGlooperCommand::record),
                    "queue Glooper lane 1 recording")) {
            return false;
        }
        allocation_count.store(0U, std::memory_order_relaxed);
        const auto allocations_before = allocation_count.load(
            std::memory_order_relaxed);
        for (std::size_t offset = 0U; offset < frames; offset += 128U) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, guitar_samples.data() + offset * 2U, 2U,
                block_output.data(), 2U, 128U);
        }
        if (!expect(processor.request_glooper_command(
                        0U, WasapiGlooperCommand::stop),
                    "queue Glooper lane 1 finalization")) {
            return false;
        }
        WasapiLiveEffectProcessor::process_callback(
            &processor, silence.data(), 2U, block_output.data(), 2U, 128U);
        if (!expect(processor.request_glooper_command(
                        0U, WasapiGlooperCommand::play),
                    "queue Glooper lane 1 playback")) {
            return false;
        }
        for (std::size_t offset = 0U; offset < frames; offset += 128U) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, silence.data(), 2U,
                captured.data() + offset * 2U, 2U, 128U);
        }
        const auto allocations_after = allocation_count.load(
            std::memory_order_relaxed);
        double output_energy = 0.0;
        for (const float sample : captured) {
            output_energy += static_cast<double>(sample) * sample;
        }
        if (!expect(processor.ready() && !processor.callback_failed() &&
                        allocations_before == allocations_after &&
                        output_energy > 1.0e-4,
                    "Windows Glooper records and plays guitar with zero callback allocations")) {
            return false;
        }
        return true;
    };

    if (!render(0.0F, neutral_output) ||
        !render(12.0F, shifted_output)) {
        return false;
    }
    double shift_difference_energy = 0.0;
    for (std::size_t sample = 0U; sample < neutral_output.size(); ++sample) {
        const double difference =
            static_cast<double>(shifted_output[sample]) - neutral_output[sample];
        shift_difference_energy += difference * difference;
    }
    const double shift_difference_rms = std::sqrt(
        shift_difference_energy / static_cast<double>(neutral_output.size()));
    std::printf("WASAPI_LIVE_GLOOPER fixture=%s frames=%zu neutral_bytes=%zu shifted_bytes=%zu neutral_latency_frames=0 shifted_latency_frames=128 shifted_difference_rms=%.8f\n",
                guitar_fixture_found ? "Guitar-TECHS-DI" : "generated-fallback",
                frames, neutral_memory_bytes, shifted_memory_bytes,
                shift_difference_rms);
    return expect(std::isfinite(shift_difference_rms) &&
                      shift_difference_rms > 1.0e-4,
                  "Windows Glooper shared +12-semitone shift changes the summed loop return");
}

bool test_phrase_looper_windows_route() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiPhraseLooperCommand;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 8U> valid_arguments{
        "--effect", "phrase-looper",
        "--phrase-looper-high-pass-hz", "1000",
        "--phrase-looper-low-pass-hz", "5000",
        "--phrase-looper-doubler-level-db", "-6.0206"};
    constexpr std::array<std::string_view, 4U> invalid_doubler_level_arguments{
        "--effect", "phrase-looper",
        "--phrase-looper-doubler-level-db", "-50.1"};
    constexpr std::array<std::string_view, 4U> wrong_doubler_route_arguments{
        "--effect", "clean-boost",
        "--phrase-looper-doubler-level-db", "-6"};
    constexpr std::array<std::string_view, 4U> invalid_cutoff_arguments{
        "--effect", "phrase-looper", "--phrase-looper-high-pass-hz", "20001"};
    constexpr std::array<std::string_view, 4U> wrong_route_arguments{
        "--effect", "clean-boost", "--phrase-looper-low-pass-hz", "1000"};
    constexpr std::array<std::string_view, 7U> quantized_speed_arguments{
        "--effect", "phrase-looper", "--phrase-looper-tempo-sync",
        "--phrase-looper-quantize-changes", "--phrase-looper-tempo-bpm", "300",
        "--phrase-looper-half-speed"};
    constexpr std::array<std::string_view, 3U> double_speed_arguments{
        "--effect", "phrase-looper", "--phrase-looper-double-speed"};
    constexpr std::array<std::string_view, 4U> conflicting_speed_arguments{
        "--effect", "phrase-looper", "--phrase-looper-half-speed",
        "--phrase-looper-double-speed"};
    constexpr std::array<std::string_view, 6U> invalid_tempo_arguments{
        "--effect", "phrase-looper", "--phrase-looper-tempo-bpm", "301",
        "--phrase-looper-tempo-sync", "--phrase-looper-quantize-changes"};
    WasapiLiveHostOptions default_options;
    constexpr std::array<std::string_view, 2U> default_arguments{
        "--effect", "phrase-looper"};
    constexpr std::array<std::string_view, 8U> slot_arguments{
        "--effect", "phrase-looper", "--phrase-looper-load-slot", "8",
        "--phrase-looper-save-slot", "2",
        "--phrase-looper-slot-directory", "test-loop-slots"};
    constexpr std::array<std::string_view, 10U> layer_slot_arguments{
        "--effect", "phrase-looper",
        "--phrase-looper-layer-slot", "1",
        "--phrase-looper-layer-slot", "7",
        "--phrase-looper-slot-directory", "test-loop-slots",
        "--phrase-looper-load-slot", "3"};
    constexpr std::array<std::string_view, 6U> duplicate_layer_slot_arguments{
        "--effect", "phrase-looper",
        "--phrase-looper-layer-slot", "4",
        "--phrase-looper-layer-slot", "4"};
    constexpr std::array<std::string_view, 12U> too_many_layer_slots_arguments{
        "--effect", "phrase-looper",
        "--phrase-looper-layer-slot", "1",
        "--phrase-looper-layer-slot", "2",
        "--phrase-looper-layer-slot", "3",
        "--phrase-looper-layer-slot", "4",
        "--phrase-looper-layer-slot", "5"};
    constexpr std::array<std::string_view, 4U> invalid_layer_slot_arguments{
        "--effect", "phrase-looper", "--phrase-looper-layer-slot", "0"};
    constexpr std::array<std::string_view, 4U> wrong_layer_route_arguments{
        "--effect", "clean-boost", "--phrase-looper-layer-slot", "1"};
    constexpr std::array<std::string_view, 4U> invalid_slot_arguments{
        "--effect", "phrase-looper", "--phrase-looper-save-slot", "9"};
    constexpr std::array<std::string_view, 4U> wrong_slot_route_arguments{
        "--effect", "clean-boost", "--phrase-looper-load-slot", "1"};
    constexpr std::array<std::string_view, 4U> directory_without_slot_arguments{
        "--effect", "phrase-looper", "--phrase-looper-slot-directory",
        "test-loop-slots"};
    if (!expect(parse_wasapi_live_host_options(
                        default_arguments, default_options, error) &&
                    default_options.phrase_looper.high_pass_hz == 0.0F &&
                    default_options.phrase_looper.low_pass_hz == 0.0F &&
                    default_options.phrase_looper.tempo_bpm == 120.0F &&
                    default_options.phrase_looper.doubler_level_db == 0.0F &&
                    !default_options.phrase_looper.speed_change_tempo_sync &&
                    !default_options.phrase_looper.quantize_speed_changes &&
                    !default_options.phrase_looper.half_speed &&
                    !default_options.phrase_looper.double_speed,
                "Windows Phrase Looper filter defaults are Off") ||
        !expect(parse_wasapi_live_host_options(valid_arguments, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::phrase_looper &&
                    options.phrase_looper.high_pass_hz == 1000.0F &&
                    options.phrase_looper.low_pass_hz == 5000.0F &&
                    std::abs(options.phrase_looper.doubler_level_db +
                             6.0206F) < 1.0e-5F,
                "parse Windows Phrase Looper cutoffs") ||
        !expect(parse_wasapi_live_host_options(
                    quantized_speed_arguments, options, error) &&
                    options.phrase_looper.tempo_bpm == 300.0F &&
                    options.phrase_looper.speed_change_tempo_sync &&
                    options.phrase_looper.quantize_speed_changes &&
                    options.phrase_looper.half_speed,
                "parse Windows project-tempo speed-change controls") ||
        !expect(parse_wasapi_live_host_options(
                    double_speed_arguments, options, error) &&
                    options.phrase_looper.double_speed &&
                    !options.phrase_looper.half_speed,
                "parse Windows Phrase Looper 2x playback option") ||
        !expect(!parse_wasapi_live_host_options(
                    invalid_cutoff_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        conflicting_speed_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        invalid_doubler_level_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        wrong_doubler_route_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        wrong_route_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        invalid_tempo_arguments, options, error) &&
                    parse_wasapi_live_host_options(
                        slot_arguments, options, error) &&
                    options.phrase_looper_load_slot == 8U &&
                    options.phrase_looper_save_slot == 2U &&
                    options.phrase_looper_slot_directory == "test-loop-slots" &&
                    parse_wasapi_live_host_options(
                        layer_slot_arguments, options, error) &&
                    options.phrase_looper_load_slot == 3U &&
                    options.phrase_looper_layer_slot_count == 2U &&
                    options.phrase_looper_layer_slots[0] == 1U &&
                    options.phrase_looper_layer_slots[1] == 7U &&
                    options.phrase_looper_slot_directory == "test-loop-slots" &&
                    !parse_wasapi_live_host_options(
                        invalid_slot_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        wrong_slot_route_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        duplicate_layer_slot_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        too_many_layer_slots_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        invalid_layer_slot_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        wrong_layer_route_arguments, options, error) &&
                    !parse_wasapi_live_host_options(
                        directory_without_slot_arguments, options, error),
                "parse bounded Windows Phrase Looper layers and reject invalid options")) {
        return false;
    }

    WasapiLiveEffectProcessor restored(WasapiLiveEffectId::phrase_looper);
    const std::vector<float> saved_loop{
        0.25F, -0.5F, 0.75F, -1.0F, 1.25F, -1.5F, 1.75F, -2.0F};
    if (!expect(restored.supported() &&
                    restored.configure_phrase_looper_initial_loop(
                        std::vector<float>(saved_loop), 2U, 48000U) &&
                    restored.configure_runtime(
                        WasapiRuntimeInfo{48000U, 128U, 2U, 2U}),
                "prepare a preloaded Windows Phrase Looper before callbacks")) {
        return false;
    }
    std::vector<float> restored_loop;
    std::uint16_t restored_channels = 0U;
    const std::size_t restored_count =
        restored.copy_phrase_looper_samples(restored_loop, restored_channels);
    if (!expect(restored_count == saved_loop.size() &&
                    restored_channels == 2U && restored_loop == saved_loop,
                "Windows Phrase Looper preload preserves exact stereo samples")) {
        return false;
    }

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::phrase_looper);
    const tabletfx::audio::WasapiPhraseLooperConfig parameters{
        1000.0F, 5000.0F, 300.0F, true, true, false, -6.0206F};
    WasapiLiveEffectProcessor reference(WasapiLiveEffectId::phrase_looper);
    const tabletfx::audio::WasapiPhraseLooperConfig no_filters{};
    const WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(processor.supported() &&
                    processor.configure_phrase_looper(parameters) &&
                    processor.configure_runtime(runtime) &&
                    reference.supported() &&
                    reference.configure_phrase_looper(no_filters) &&
                    reference.configure_runtime(runtime) &&
                    processor.phrase_looper_memory_bytes() > 3'000'000U,
                "prepare the Windows Phrase Looper route and fixed buffers")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    std::array<float, 256U> reference_output{};
    if (!expect(!processor.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::none) &&
                    processor.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::record) &&
                    reference.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::record) &&
                    !processor.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::play),
                "queue one Windows Phrase Looper command without blocking")) {
        return false;
    }

    const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 32U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const float sample = 0.5F * std::sin(
                6.2831853071795864769F * 200.0F *
                static_cast<float>(callback * 128U + frame) / 48000.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &reference, input.data(), 2U, reference_output.data(), 2U, 128U);
    }
    if (!expect(processor.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::stop) &&
                    reference.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::stop),
                "queue Windows Phrase Looper stop after recording")) {
        return false;
    }
    input.fill(0.0F);
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, 128U);
    WasapiLiveEffectProcessor::process_callback(
        &reference, input.data(), 2U, reference_output.data(), 2U, 128U);
    if (!expect(processor.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::play) &&
                    reference.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::play),
                "queue Windows Phrase Looper playback")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, 128U);
    WasapiLiveEffectProcessor::process_callback(
        &reference, input.data(), 2U, reference_output.data(), 2U, 128U);
    double output_energy = 0.0;
    for (const float sample : output) {
        output_energy += static_cast<double>(sample) * sample;
    }
    if (!expect(output_energy > 1.0e-5 && !processor.callback_failed() &&
                    !reference.callback_failed(),
                "Windows Phrase Looper plays its filtered loop return")) {
        return false;
    }

    if (!expect(processor.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::half_speed_on),
                "queue Windows Phrase Looper Half Time change")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, 128U);

    constexpr std::size_t kMeasuredCallbacks = 5000U;
    constexpr double kDeadlineMs = 1000.0 * 128.0 / 48000.0;
    std::array<double, kMeasuredCallbacks> callback_ms{};
    std::array<double, kMeasuredCallbacks> reference_callback_ms{};
    std::size_t deadline_misses = 0U;
    std::size_t reference_deadline_misses = 0U;
    double filtered_output_energy = 0.0;
    double reference_output_energy = 0.0;
    for (std::size_t callback = 0U; callback < kMeasuredCallbacks; ++callback) {
        const auto measure = [&input](WasapiLiveEffectProcessor& target,
                                      std::array<float, 256U>& target_output) {
            const auto begin = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &target, input.data(), 2U, target_output.data(), 2U, 128U);
            const auto end = std::chrono::steady_clock::now();
            return std::chrono::duration<double, std::milli>(end - begin)
                .count();
        };
        if ((callback & 1U) == 0U) {
            callback_ms[callback] = measure(processor, output);
            reference_callback_ms[callback] = measure(reference, reference_output);
        } else {
            reference_callback_ms[callback] = measure(reference, reference_output);
            callback_ms[callback] = measure(processor, output);
        }
        deadline_misses += callback_ms[callback] > kDeadlineMs ? 1U : 0U;
        reference_deadline_misses +=
            reference_callback_ms[callback] > kDeadlineMs ? 1U : 0U;
        for (const float sample : output) {
            filtered_output_energy += static_cast<double>(sample) * sample;
        }
        for (const float sample : reference_output) {
            reference_output_energy += static_cast<double>(sample) * sample;
        }
    }
    std::sort(callback_ms.begin(), callback_ms.end());
    std::sort(reference_callback_ms.begin(), reference_callback_ms.end());
    const auto budget_percent = [](const double time_ms) {
        return 100.0 * time_ms / kDeadlineMs;
    };
    const bool no_allocations =
        allocations_before == allocation_count.load(std::memory_order_relaxed);
    const double filtered_output_rms = std::sqrt(
        filtered_output_energy /
        static_cast<double>(kMeasuredCallbacks * output.size()));
    const double reference_output_rms = std::sqrt(
        reference_output_energy /
        static_cast<double>(kMeasuredCallbacks * reference_output.size()));
    std::printf(
        "WASAPI Phrase Looper route diagnostic callbacks=%zu frames=128 "
        "state_bytes=%zu filtered_rms=%.8f reference_rms=%.8f "
        "callback_budget_ms=%.6f active_budget_p95_pct=%.6f "
        "off_budget_p95_pct=%.6f incremental_p95_pct=%.6f "
        "active_max_pct=%.6f off_max_pct=%.6f "
        "deadline_misses_active/off=%zu/%zu allocations=0\n",
        kMeasuredCallbacks, processor.phrase_looper_memory_bytes(),
        filtered_output_rms, reference_output_rms, kDeadlineMs,
        budget_percent(callback_ms[(kMeasuredCallbacks * 95U) / 100U]),
        budget_percent(reference_callback_ms[(kMeasuredCallbacks * 95U) / 100U]),
        budget_percent(callback_ms[(kMeasuredCallbacks * 95U) / 100U]) -
            budget_percent(reference_callback_ms[(kMeasuredCallbacks * 95U) / 100U]),
        budget_percent(callback_ms.back()),
        budget_percent(reference_callback_ms.back()), deadline_misses,
        reference_deadline_misses);
    std::vector<float> rejected_active_snapshot;
    std::uint16_t active_channels = 0U;
    if (!expect(processor.copy_phrase_looper_samples(
                        rejected_active_snapshot, active_channels) == 0U &&
                    rejected_active_snapshot.empty(),
                "Windows Phrase Looper refuses snapshots during playback")) {
        return false;
    }
    const std::size_t memory_before_snapshot =
        processor.phrase_looper_memory_bytes();
    std::vector<float> saved_loop_snapshot;
    std::uint16_t saved_loop_channels = 0U;
    if (!expect(processor.stop_phrase_looper_after_backend_stops() &&
                    processor.copy_phrase_looper_samples(
                        saved_loop_snapshot, saved_loop_channels) ==
                        8192U &&
                    saved_loop_channels == 2U &&
                    processor.phrase_looper_memory_bytes() ==
                        memory_before_snapshot,
                "Windows Phrase Looper can stop and snapshot with fixed DSP memory")) {
        return false;
    }
    if (!expect(reference.stop_phrase_looper_after_backend_stops() &&
                    processor.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::half_speed_off),
                "stop comparison playback and restore full-speed overdub mode")) {
        return false;
    }
    input.fill(0.0F);
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 2U, output.data(), 2U, 128U);
    if (!expect(processor.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::overdub) &&
                    reference.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::overdub),
                "queue Windows Phrase Looper Doubler Level overdubs")) {
        return false;
    }
    const auto overdub_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 32U; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &reference, input.data(), 2U, reference_output.data(), 2U, 128U);
    }
    const auto overdub_allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(processor.stop_phrase_looper_after_backend_stops() &&
                    reference.stop_phrase_looper_after_backend_stops(),
                "finish Windows Phrase Looper Doubler Level overdubs")) {
        return false;
    }
    std::vector<float> attenuated_loop;
    std::vector<float> unattenuated_loop;
    std::uint16_t attenuated_channels = 0U;
    std::uint16_t unattenuated_channels = 0U;
    if (!expect(processor.copy_phrase_looper_samples(
                        attenuated_loop, attenuated_channels) ==
                        saved_loop_snapshot.size() &&
                    reference.copy_phrase_looper_samples(
                        unattenuated_loop, unattenuated_channels) ==
                        saved_loop_snapshot.size() &&
                    attenuated_channels == 2U && unattenuated_channels == 2U,
                "copy Windows Phrase Looper Doubler Level comparison samples")) {
        return false;
    }
    const float expected_earlier_gain = std::pow(10.0F, -6.0206F / 20.0F);
    bool attenuated_earlier_layers = true;
    for (std::size_t index = 0U; index < saved_loop_snapshot.size(); ++index) {
        if (std::abs(unattenuated_loop[index] - saved_loop_snapshot[index]) >
                1.0e-6F ||
            std::abs(attenuated_loop[index] -
                     saved_loop_snapshot[index] * expected_earlier_gain) >
                1.0e-6F) {
            attenuated_earlier_layers = false;
            break;
        }
    }
    return expect(filtered_output_rms > 0.001 &&
                       filtered_output_rms < reference_output_rms * 0.2 &&
                       deadline_misses == 0U && no_allocations &&
                       reference_deadline_misses == 0U &&
                       overdub_allocations_before == overdub_allocations_after &&
                       attenuated_earlier_layers &&
                       !processor.callback_failed(),
                   "Windows Phrase Looper filters and Doubler Level pass audio, CPU, and allocation checks");
}

bool test_phrase_looper_simultaneous_windows_layers() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiPhraseLooperCommand;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    constexpr std::size_t maximum_samples =
        tabletfx::Looper::kMaximumFrames * 2U;
    constexpr std::size_t measured_callbacks = 5000U;
    constexpr double callback_budget_ms = 1000.0 * 128.0 / 48000.0;
    constexpr std::array<std::size_t,
                         tabletfx::Looper::kMaximumSavedLoopFileLayers>
        slots{1U, 3U, 5U, 8U};
    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::phrase_looper);
    WasapiLiveEffectProcessor layered(WasapiLiveEffectId::phrase_looper);
    if (!expect(baseline.configure_runtime(runtime),
                "prepare the Windows Phrase Looper baseline")) {
        return false;
    }

    if (!expect(!layered.configure_phrase_looper_initial_layer(
                    0U, std::vector<float>{0.01F, 0.01F}, 2U, 48000U) &&
                    !layered.configure_phrase_looper_initial_layer(
                        9U, std::vector<float>{0.01F, 0.01F}, 2U, 48000U),
                "reject invalid Windows Phrase Looper layer slot ids")) {
        return false;
    }
    WasapiLiveEffectProcessor mismatched_rate(
        WasapiLiveEffectId::phrase_looper);
    WasapiLiveEffectProcessor mismatched_channels(
        WasapiLiveEffectId::phrase_looper);
    if (!expect(mismatched_rate.configure_phrase_looper_initial_layer(
                    2U, std::vector<float>{0.01F, 0.01F}, 2U, 44100U) &&
                    !mismatched_rate.configure_runtime(runtime) &&
                    mismatched_channels.configure_phrase_looper_initial_layer(
                        2U, std::vector<float>{0.01F}, 1U, 48000U) &&
                    !mismatched_channels.configure_runtime(runtime),
                "reject layer WAVs whose rate or channel layout differs from WASAPI")) {
        return false;
    }

    for (std::size_t layer = 0U;
         layer < tabletfx::Looper::kMaximumSavedLoopFileLayers; ++layer) {
        const float value = 0.01F * static_cast<float>(layer + 1U);
        std::vector<float> samples(maximum_samples, value);
        if (!expect(layered.configure_phrase_looper_initial_layer(
                        slots[layer], std::move(samples), 2U, 48000U),
                    "pre-stage each bounded Windows Phrase Looper layer")) {
            return false;
        }
    }
    if (!expect(!layered.configure_phrase_looper_initial_layer(
                    1U, std::vector<float>{0.01F, 0.01F}, 2U, 48000U) &&
                    !layered.configure_phrase_looper_initial_layer(
                        2U, std::vector<float>{0.01F, 0.01F}, 2U, 48000U),
                "reject duplicate and fifth Windows Phrase Looper layers") ||
        !expect(layered.configure_runtime(runtime),
                "move all prepared layers into the Windows looper before ready")) {
        return false;
    }

    const std::size_t base_memory = baseline.phrase_looper_memory_bytes();
    const std::size_t layered_memory = layered.phrase_looper_memory_bytes();
    const std::size_t expected_sample_storage =
        tabletfx::Looper::kMaximumSavedLoopFileLayers * maximum_samples *
        sizeof(float);
    if (!expect(layered_memory >= base_memory + expected_sample_storage &&
                    layered.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::play),
                "account for four maximum stereo layers and start them together")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    WasapiLiveEffectProcessor::process_callback(
        &layered, input.data(), 2U, output.data(), 2U, 128U);
    constexpr float expected_mix = 0.05F;
    if (!expect(std::abs(output[0] - expected_mix) < 1.0e-5F &&
                    std::abs(output[1] - expected_mix) < 1.0e-5F &&
                    !layered.callback_failed(),
                "Windows playback mixes all four layers with normalized gain")) {
        return false;
    }

    std::array<double, measured_callbacks> baseline_ms{};
    std::array<double, measured_callbacks> layered_ms{};
    std::size_t baseline_misses = 0U;
    std::size_t layered_misses = 0U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < measured_callbacks; ++callback) {
        auto measure = [&input, &output](WasapiLiveEffectProcessor& processor) {
            const auto start = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            return std::chrono::duration<double, std::milli>(
                       std::chrono::steady_clock::now() - start)
                .count();
        };
        if ((callback & 1U) == 0U) {
            baseline_ms[callback] = measure(baseline);
            layered_ms[callback] = measure(layered);
        } else {
            layered_ms[callback] = measure(layered);
            baseline_ms[callback] = measure(baseline);
        }
        baseline_misses += baseline_ms[callback] > callback_budget_ms ? 1U : 0U;
        layered_misses += layered_ms[callback] > callback_budget_ms ? 1U : 0U;
    }
    const std::size_t callback_allocations =
        allocation_count.load(std::memory_order_relaxed) - allocations_before;
    std::sort(baseline_ms.begin(), baseline_ms.end());
    std::sort(layered_ms.begin(), layered_ms.end());
    const auto budget_percent = [callback_budget_ms](const double duration) {
        return 100.0 * duration / callback_budget_ms;
    };
    std::printf(
        "WASAPI Phrase Looper layer diagnostic layers=%zu frames_per_layer=%zu "
        "memory_bytes_base/active/added=%zu/%zu/%zu callbacks=%zu "
        "callback_budget_ms=%.6f baseline_budget_p95_pct=%.4f "
        "layered_budget_p95_pct=%.4f layered_max_pct=%.4f "
        "deadline_misses_baseline/layered=%zu/%zu allocations=%zu\n",
        tabletfx::Looper::kMaximumSavedLoopFileLayers,
        tabletfx::Looper::kMaximumFrames, base_memory, layered_memory,
        layered_memory - base_memory, measured_callbacks, callback_budget_ms,
        budget_percent(baseline_ms[(measured_callbacks * 95U) / 100U]),
        budget_percent(layered_ms[(measured_callbacks * 95U) / 100U]),
        budget_percent(layered_ms.back()), baseline_misses, layered_misses,
        callback_allocations);
    return expect(callback_allocations == 0U &&
                      !baseline.callback_failed() &&
                      !layered.callback_failed(),
                  "maximum Windows Phrase Looper layer playback has no callback allocations");
}

bool test_phrase_looper_windows_double_and_cut_commands() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiPhraseLooperCommand;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr std::array<float, 4U> speed_source{0.1F, 0.2F, 0.3F, 0.4F};
    WasapiLiveEffectProcessor speed_player(WasapiLiveEffectId::phrase_looper);
    if (!expect(speed_player.configure_phrase_looper_initial_loop(
                    std::vector<float>(speed_source.begin(), speed_source.end()),
                    1U, 48000U) &&
                    speed_player.configure_runtime(
                        WasapiRuntimeInfo{48000U, 128U, 1U, 1U}),
                "prepare a Windows Phrase Looper for 2x speed playback")) {
        return false;
    }
    std::array<float, 128U> speed_input{};
    std::array<float, 128U> speed_output{};
    if (!expect(speed_player.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::double_speed_on),
                "queue Windows Phrase Looper 2x playback speed")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &speed_player, speed_input.data(), 1U, speed_output.data(), 1U, 1U);
    if (!expect(speed_player.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::play),
                "queue Windows Phrase Looper 2x playback")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &speed_player, speed_input.data(), 1U, speed_output.data(), 1U, 4U);
    constexpr std::array<float, 4U> expected_speed{0.1F, 0.3F, 0.1F, 0.3F};
    for (std::size_t frame = 0U; frame < expected_speed.size(); ++frame) {
        if (!expect(std::abs(speed_output[frame] - expected_speed[frame]) <
                        1.0e-6F,
                    "Windows Phrase Looper 2x command advances two loop frames")) {
            return false;
        }
    }
    if (!expect(speed_player.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::normal_speed),
                "queue Windows Phrase Looper return to normal speed")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &speed_player, speed_input.data(), 1U, speed_output.data(), 1U, 1U);
    if (!expect(std::abs(speed_output[0] - 0.1F) < 1.0e-6F &&
                    !speed_player.callback_failed(),
                "Windows Phrase Looper normal-speed command restores 1x stepping")) {
        return false;
    }

    constexpr WasapiRuntimeInfo mono_runtime{48000U, 128U, 1U, 1U};
    constexpr std::size_t source_frames = 1024U;
    std::vector<float> original(source_frames, 0.0F);
    for (std::size_t sample = 0U; sample < original.size(); ++sample) {
        original[sample] = 0.02F + 0.00001F * static_cast<float>(sample);
    }
    WasapiLiveEffectProcessor doubled(WasapiLiveEffectId::phrase_looper);
    if (!expect(doubled.configure_phrase_looper_initial_loop(
                    std::vector<float>(original), 1U, 48000U) &&
                    doubled.configure_runtime(mono_runtime),
                "prepare a mono Windows Phrase Looper for playback Double")) {
        return false;
    }

    std::array<float, 128U> input{};
    std::array<float, 128U> output{};
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(doubled.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::play),
                "queue playback through the Windows Phrase Looper command API")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &doubled, input.data(), 1U, output.data(), 1U, 128U);
    if (!expect(doubled.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::double_loop),
                "queue playback-time Double through the Windows command API")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &doubled, input.data(), 1U, output.data(), 1U, 128U);
    const bool remains_pending = doubled.phrase_looper_double_pending();
    if (!expect(remains_pending &&
                    std::abs(output[0] - original[128U]) < 1.0e-5F,
                "playback Double stays pending while the original loop continues")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &doubled, input.data(), 1U, output.data(), 1U, 128U);
    if (!expect(!doubled.phrase_looper_double_pending() &&
                    std::abs(output[0] - original[256U]) < 1.0e-5F &&
                    doubled.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::stop),
                "playback Double completes before the queued Stop")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &doubled, input.data(), 1U, output.data(), 1U, 128U);
    const std::size_t callback_allocations =
        allocation_count.load(std::memory_order_relaxed) - allocations_before;
    std::vector<float> doubled_samples;
    std::uint16_t doubled_channels = 0U;
    if (!expect(callback_allocations == 0U &&
                    doubled.copy_phrase_looper_samples(
                        doubled_samples, doubled_channels) ==
                        original.size() * 2U &&
                    doubled_channels == 1U,
                "Windows playback Double leaves two serialized loop passes without callback allocation")) {
        return false;
    }
    for (std::size_t sample = 0U; sample < doubled_samples.size(); ++sample) {
        if (!expect(std::abs(doubled_samples[sample] -
                             original[sample % original.size()]) < 1.0e-7F,
                    "Windows playback Double preserves both exact sample passes")) {
            return false;
        }
    }

    constexpr std::size_t stopped_source_frames = 8193U;
    std::vector<float> stopped_source(stopped_source_frames);
    for (std::size_t frame = 0U; frame < stopped_source_frames; ++frame) {
        stopped_source[frame] = 0.03F +
            0.000001F * static_cast<float>(frame % 1000U);
    }
    WasapiLiveEffectProcessor stopped_double(
        WasapiLiveEffectId::phrase_looper);
    if (!expect(stopped_double.configure_phrase_looper_initial_loop(
                    std::move(stopped_source), 1U, 48000U) &&
                    stopped_double.configure_runtime(mono_runtime),
                "prepare a mono Windows Phrase Looper for stopped Double")) {
        return false;
    }
    const std::size_t stopped_double_memory =
        stopped_double.phrase_looper_memory_bytes();
    input.fill(0.0F);
    output.fill(0.0F);
    std::vector<float> unavailable_snapshot(stopped_source_frames);
    const std::size_t stopped_double_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(stopped_double.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::double_loop),
                "queue stopped Double through the Windows command API")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &stopped_double, input.data(), 1U, output.data(), 1U, 128U);
    const bool first_copy_callback_pending =
        stopped_double.phrase_looper_double_pending();
    std::uint16_t unavailable_channels = 0U;
    const std::size_t copied_while_pending =
        stopped_double.copy_phrase_looper_samples(
            unavailable_snapshot, unavailable_channels);
    WasapiLiveEffectProcessor::process_callback(
        &stopped_double, input.data(), 1U, output.data(), 1U, 128U);
    const std::size_t stopped_double_callback_allocations =
        allocation_count.load(std::memory_order_relaxed) -
        stopped_double_allocations_before;
    std::vector<float> stopped_doubled_samples;
    std::uint16_t stopped_doubled_channels = 0U;
    const std::size_t stopped_doubled_sample_count =
        stopped_double.copy_phrase_looper_samples(
            stopped_doubled_samples, stopped_doubled_channels);
    if (!expect(first_copy_callback_pending && copied_while_pending == 0U &&
                    !stopped_double.phrase_looper_double_pending() &&
                    stopped_double_callback_allocations == 0U &&
                    stopped_double.phrase_looper_memory_bytes() ==
                        stopped_double_memory &&
                    !stopped_double.callback_failed() &&
                    output == input && stopped_doubled_channels == 1U &&
                    stopped_doubled_sample_count ==
                        stopped_source_frames * 2U,
                "Windows stopped Double copies in bounded callbacks without allocation or sample-memory growth")) {
        return false;
    }
    for (std::size_t sample = 0U; sample < stopped_doubled_sample_count;
         ++sample) {
        if (!expect(std::abs(stopped_doubled_samples[sample] -
                             0.03F - 0.000001F *
                                 static_cast<float>((sample %
                                                     stopped_source_frames) %
                                                    1000U)) < 1.0e-6F,
                    "Windows stopped Double repeats the exact source samples")) {
            return false;
        }
    }

    constexpr std::array<float, 2U> overdub_original{0.1F, 0.2F};
    const WasapiRuntimeInfo one_frame_runtime{48000U, 1U, 1U, 1U};
    WasapiLiveEffectProcessor first_pass_double(
        WasapiLiveEffectId::phrase_looper);
    if (!expect(first_pass_double.configure_runtime(one_frame_runtime),
                "prepare a mono Windows Phrase Looper for first-pass Double")) {
        return false;
    }
    std::array<float, 1U> first_pass_input{};
    std::array<float, 1U> first_pass_output{};
    const std::size_t first_pass_memory =
        first_pass_double.phrase_looper_memory_bytes();
    if (!expect(first_pass_double.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::record),
                "queue first-pass recording through the Windows command API")) {
        return false;
    }
    first_pass_input[0] = 0.1F;
    WasapiLiveEffectProcessor::process_callback(
        &first_pass_double, first_pass_input.data(), 1U,
        first_pass_output.data(), 1U, 1U);
    first_pass_input[0] = 0.2F;
    WasapiLiveEffectProcessor::process_callback(
        &first_pass_double, first_pass_input.data(), 1U,
        first_pass_output.data(), 1U, 1U);
    const std::size_t first_pass_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(first_pass_double.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::double_loop),
                "queue first-pass Double through the Windows command API")) {
        return false;
    }
    first_pass_input[0] = 0.01F;
    WasapiLiveEffectProcessor::process_callback(
        &first_pass_double, first_pass_input.data(), 1U,
        first_pass_output.data(), 1U, 1U);
    const std::size_t first_pass_callback_allocations =
        allocation_count.load(std::memory_order_relaxed) -
        first_pass_allocations_before;
    if (!expect(first_pass_callback_allocations == 0U &&
                    !first_pass_double.phrase_looper_double_pending() &&
                    first_pass_double.phrase_looper_memory_bytes() ==
                        first_pass_memory &&
                    !first_pass_double.callback_failed() &&
                    std::abs(first_pass_output[0] - 0.11F) < 1.0e-6F,
                "Windows first-pass Double starts its undoable overdub without callback allocation or added memory")) {
        return false;
    }
    if (!expect(first_pass_double.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::stop),
                "queue stop after Windows first-pass Double")) {
        return false;
    }
    first_pass_input[0] = 0.0F;
    WasapiLiveEffectProcessor::process_callback(
        &first_pass_double, first_pass_input.data(), 1U,
        first_pass_output.data(), 1U, 1U);
    std::vector<float> first_pass_samples;
    std::uint16_t first_pass_channels = 0U;
    if (!expect(first_pass_double.copy_phrase_looper_samples(
                    first_pass_samples, first_pass_channels) == 2U &&
                    first_pass_channels == 1U &&
                    std::abs(first_pass_samples[0] - 0.11F) < 1.0e-6F &&
                    std::abs(first_pass_samples[1] - 0.2F) < 1.0e-6F,
                "Windows first-pass Double should retain captured loop content and its first overdub")) {
        return false;
    }

    WasapiLiveEffectProcessor overdub_double(
        WasapiLiveEffectId::phrase_looper);
    if (!expect(overdub_double.configure_phrase_looper_initial_loop(
                    std::vector<float>(overdub_original.begin(),
                                       overdub_original.end()),
                    1U, 48000U) &&
                    overdub_double.configure_runtime(one_frame_runtime),
                "prepare a mono Windows Phrase Looper for overdub Double")) {
        return false;
    }
    std::array<float, 1U> overdub_input{};
    std::array<float, 1U> overdub_output{};
    const std::size_t overdub_allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(overdub_double.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::overdub),
                "queue overdub through the Windows command API")) {
        return false;
    }
    overdub_input[0] = 0.3F;
    WasapiLiveEffectProcessor::process_callback(
        &overdub_double, overdub_input.data(), 1U, overdub_output.data(), 1U,
        1U);
    if (!expect(overdub_double.request_phrase_looper_command(
                    WasapiPhraseLooperCommand::double_loop),
                "queue long-overdub Double through the Windows command API")) {
        return false;
    }
    overdub_input[0] = 0.4F;
    WasapiLiveEffectProcessor::process_callback(
        &overdub_double, overdub_input.data(), 1U, overdub_output.data(), 1U,
        1U);
    overdub_input[0] = 0.5F;
    WasapiLiveEffectProcessor::process_callback(
        &overdub_double, overdub_input.data(), 1U, overdub_output.data(), 1U,
        1U);
    overdub_input[0] = 0.6F;
    WasapiLiveEffectProcessor::process_callback(
        &overdub_double, overdub_input.data(), 1U, overdub_output.data(), 1U,
        1U);
    const bool stop_accepted = overdub_double.request_phrase_looper_command(
        WasapiPhraseLooperCommand::stop);
    WasapiLiveEffectProcessor::process_callback(
        &overdub_double, overdub_input.data(), 1U, overdub_output.data(), 1U,
        1U);
    const std::size_t overdub_callback_allocations =
        allocation_count.load(std::memory_order_relaxed) -
        overdub_allocations_before;
    std::vector<float> overdub_samples;
    std::uint16_t overdub_channels = 0U;
    if (!expect(stop_accepted && overdub_callback_allocations == 0U &&
                    overdub_double.copy_phrase_looper_samples(
                        overdub_samples, overdub_channels) == 4U &&
                    overdub_channels == 1U &&
                    !overdub_double.callback_failed(),
                "Windows overdub Double extends through repeated passes without callback allocation")) {
        return false;
    }
    constexpr std::array<float, 4U> overdub_expected{
        0.4F, 0.6F, 0.6F, 0.8F};
    for (std::size_t sample = 0U; sample < overdub_expected.size(); ++sample) {
        if (!expect(std::abs(overdub_samples[sample] -
                             overdub_expected[sample]) < 1.0e-6F,
                    "Windows overdub Double repeats the original and captures the appended audio")) {
            return false;
        }
    }

    constexpr std::array<float, 4U> cut_source{
        0.125F, 0.25F, 0.375F, 0.5F};
    WasapiLiveEffectProcessor cut(WasapiLiveEffectId::phrase_looper);
    if (!expect(cut.configure_phrase_looper_initial_loop(
                    std::vector<float>(cut_source.begin(), cut_source.end()),
                    1U, 48000U) &&
                    cut.configure_runtime(one_frame_runtime) &&
                    cut.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::play),
                "prepare forward playback for Cut-at-Playhead")) {
        return false;
    }
    std::array<float, 1U> one_frame_input{};
    std::array<float, 1U> one_frame_output{};
    WasapiLiveEffectProcessor::process_callback(
        &cut, one_frame_input.data(), 1U, one_frame_output.data(), 1U, 1U);
    if (!expect(std::abs(one_frame_output[0] - cut_source[0]) < 1.0e-5F &&
                    cut.request_phrase_looper_command(
                        WasapiPhraseLooperCommand::cut_at_playhead),
                "queue Cut-at-Playhead after advancing the processor cursor")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &cut, one_frame_input.data(), 1U, one_frame_output.data(), 1U, 1U);
    std::vector<float> cut_samples;
    std::uint16_t cut_channels = 0U;
    return expect(cut.copy_phrase_looper_samples(cut_samples, cut_channels) == 1U &&
                      cut_channels == 1U && cut_samples[0] == cut_source[0] &&
                      !cut.callback_failed(),
                  "Windows Cut-at-Playhead keeps the forward prefix and stops playback");
}

bool test_manual_thru_zero_lfo1_wasapi_path() {
    using tabletfx::ManualThruZeroFlangerParameters;
    using tabletfx::ThruZeroLfoWaveform;
    using tabletfx::ThruZeroMode;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    ManualThruZeroFlangerParameters local_parameters;
    local_parameters.mode = ThruZeroMode::Auto;
    local_parameters.lfo_waveform = ThruZeroLfoWaveform::Triangle;
    local_parameters.lfo_depth = 10.0F;
    local_parameters.lfo_rate_hz = 0.25F;
    local_parameters.lfo_high_cut_hz = 50.0F;
    local_parameters.mix = 0.8F;
    auto routed_parameters = local_parameters;
    routed_parameters.lfo1_sync = true;

    WasapiLiveEffectProcessor legacy_slow(
        WasapiLiveEffectId::manual_thru_zero_flanger, {}, {}, {}, {}, {}, {},
        {}, local_parameters);
    WasapiLiveEffectProcessor legacy_fast(
        WasapiLiveEffectId::manual_thru_zero_flanger, {}, {}, {}, {}, {}, {},
        {}, local_parameters);
    WasapiLiveEffectProcessor routed_slow(
        WasapiLiveEffectId::manual_thru_zero_flanger, {}, {}, {}, {}, {}, {},
        {}, routed_parameters);
    WasapiLiveEffectProcessor routed_fast(
        WasapiLiveEffectId::manual_thru_zero_flanger, {}, {}, {}, {}, {}, {},
        {}, routed_parameters);
    if (!expect(legacy_slow.supported() && legacy_fast.supported() &&
                    routed_slow.supported() && routed_fast.supported() &&
                    legacy_slow.configure_lfo1_rate_hz(0.05F) &&
                    legacy_fast.configure_lfo1_rate_hz(8.0F) &&
                    routed_slow.configure_lfo1_rate_hz(0.05F) &&
                    routed_fast.configure_lfo1_rate_hz(8.0F) &&
                    legacy_slow.configure_runtime(runtime) &&
                    legacy_fast.configure_runtime(runtime) &&
                    routed_slow.configure_runtime(runtime) &&
                    routed_fast.configure_runtime(runtime),
                "prepare routed and legacy Manual TZF processors at LFO1 rate bounds")) {
        return false;
    }

    constexpr std::size_t kFramesPerCallback = 128U;
    constexpr std::size_t kCallbacks = 256U;
    constexpr float kTwoPi = 6.28318530717958647692F;
    std::array<float, kFramesPerCallback * 2U> input{};
    std::array<float, kFramesPerCallback * 2U> legacy_slow_output{};
    std::array<float, kFramesPerCallback * 2U> legacy_fast_output{};
    std::array<float, kFramesPerCallback * 2U> routed_slow_output{};
    std::array<float, kFramesPerCallback * 2U> routed_fast_output{};
    double legacy_rate_difference_energy = 0.0;
    double routed_rate_difference_energy = 0.0;
    double route_difference_energy = 0.0;
    bool all_outputs_finite = true;

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < kCallbacks; ++callback) {
        for (std::size_t frame = 0U; frame < kFramesPerCallback; ++frame) {
            const std::size_t absolute_frame =
                callback * kFramesPerCallback + frame;
            const float phase = kTwoPi * 110.0F *
                static_cast<float>(absolute_frame) / 48000.0F;
            input[frame * 2U] = 0.18F * std::sin(phase) +
                0.11F * std::sin(phase * 2.7F) +
                0.07F * std::sin(phase * 4.2F);
            input[frame * 2U + 1U] = 0.16F * std::sin(phase + 0.17F) +
                0.09F * std::sin(phase * 2.3F + 0.31F) +
                0.06F * std::sin(phase * 3.8F + 0.53F);
        }
        WasapiLiveEffectProcessor::process_callback(
            &legacy_slow, input.data(), 2U, legacy_slow_output.data(), 2U,
            static_cast<std::uint32_t>(kFramesPerCallback));
        WasapiLiveEffectProcessor::process_callback(
            &legacy_fast, input.data(), 2U, legacy_fast_output.data(), 2U,
            static_cast<std::uint32_t>(kFramesPerCallback));
        WasapiLiveEffectProcessor::process_callback(
            &routed_slow, input.data(), 2U, routed_slow_output.data(), 2U,
            static_cast<std::uint32_t>(kFramesPerCallback));
        WasapiLiveEffectProcessor::process_callback(
            &routed_fast, input.data(), 2U, routed_fast_output.data(), 2U,
            static_cast<std::uint32_t>(kFramesPerCallback));

        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            all_outputs_finite = all_outputs_finite &&
                std::isfinite(legacy_slow_output[sample]) &&
                std::isfinite(legacy_fast_output[sample]) &&
                std::isfinite(routed_slow_output[sample]) &&
                std::isfinite(routed_fast_output[sample]);
            const double legacy_delta =
                static_cast<double>(legacy_slow_output[sample]) -
                legacy_fast_output[sample];
            const double routed_delta =
                static_cast<double>(routed_slow_output[sample]) -
                routed_fast_output[sample];
            const double route_delta =
                static_cast<double>(legacy_fast_output[sample]) -
                routed_fast_output[sample];
            legacy_rate_difference_energy += legacy_delta * legacy_delta;
            routed_rate_difference_energy += routed_delta * routed_delta;
            route_difference_energy += route_delta * route_delta;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double sample_count =
        static_cast<double>(kCallbacks * input.size());
    const double legacy_rate_difference_rms = std::sqrt(
        legacy_rate_difference_energy / sample_count);
    const double routed_rate_difference_rms = std::sqrt(
        routed_rate_difference_energy / sample_count);
    const double route_difference_rms = std::sqrt(
        route_difference_energy / sample_count);
    const bool no_allocations = allocations_before == allocations_after;
    std::printf(
        "WASAPI_MANUAL_TZF_LFO1_ROUTE callbacks=%zu frames=128 "
        "legacy_global_rate_delta_rms=%.9f routed_rate_delta_rms=%.9f "
        "route_delta_rms=%.9f callback_allocations=%zu\n",
        kCallbacks, legacy_rate_difference_rms,
        routed_rate_difference_rms, route_difference_rms,
        allocations_after - allocations_before);
    return expect(all_outputs_finite &&
                      legacy_rate_difference_rms == 0.0 &&
                      routed_rate_difference_rms > 1.0e-5 &&
                      route_difference_rms > 1.0e-5 && no_allocations &&
                      !legacy_slow.callback_failed() &&
                      !legacy_fast.callback_failed() &&
                      !routed_slow.callback_failed() &&
                      !routed_fast.callback_failed(),
                  "WASAPI Manual TZF LFO1 routing changes output only when enabled, using configured rate without callback allocations");
}

bool test_fractal_flanger_lfo_waveforms_wasapi_path() {
    using tabletfx::FlangerParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr std::array<std::string_view, 4U> valid_args{
        "--effect", "flanger", "--flanger-lfo-quantize-steps", "8"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(valid_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::flanger &&
                    options.flanger.lfo_quantize_steps == 8U,
                "parse project Flanger quantizer for the Windows host")) {
        return false;
    }
    constexpr std::array<std::string_view, 4U> valid_high_cut_args{
        "--effect", "flanger", "--flanger-lfo-high-cut-hz", "2"};
    if (!expect(parse_wasapi_live_host_options(valid_high_cut_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::flanger &&
                    options.flanger.lfo_high_cut_hz == 2.0F,
                "parse project Flanger LFO High Cut for the Windows host")) {
        return false;
    }
    constexpr std::array<std::string_view, 4U> valid_square_waveform_args{
        "--effect", "flanger", "--flanger-lfo-waveform", "square"};
    if (!expect(parse_wasapi_live_host_options(
                    valid_square_waveform_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::flanger &&
                    options.flanger.lfo_waveform ==
                        tabletfx::FlangerLfoWaveform::Square,
                "parse project Square Flanger LFO for the Windows host")) {
        return false;
    }
    constexpr std::array<std::string_view, 4U> valid_triangle_waveform_args{
        "--effect", "flanger", "--flanger-lfo-waveform", "triangle"};
    if (!expect(parse_wasapi_live_host_options(
                    valid_triangle_waveform_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::flanger &&
                    options.flanger.lfo_waveform ==
                        tabletfx::FlangerLfoWaveform::Triangle,
                "parse project Triangle Flanger LFO for the Windows host")) {
        return false;
    }
    constexpr std::array<std::string_view, 4U> valid_saw_up_waveform_args{
        "--effect", "flanger", "--flanger-lfo-waveform", "saw-up"};
    constexpr std::array<std::string_view, 4U> valid_saw_down_waveform_args{
        "--effect", "flanger", "--flanger-lfo-waveform", "saw-down"};
    constexpr std::array<std::string_view, 4U> valid_random_waveform_args{
        "--effect", "flanger", "--flanger-lfo-waveform", "random"};
    if (!expect(parse_wasapi_live_host_options(
                    valid_saw_up_waveform_args, options, error) &&
                    options.flanger.lfo_waveform ==
                        tabletfx::FlangerLfoWaveform::SawUp &&
                    parse_wasapi_live_host_options(
                        valid_saw_down_waveform_args, options, error) &&
                    options.flanger.lfo_waveform ==
                        tabletfx::FlangerLfoWaveform::SawDown &&
                    parse_wasapi_live_host_options(
                        valid_random_waveform_args, options, error) &&
                    options.flanger.lfo_waveform ==
                        tabletfx::FlangerLfoWaveform::Random,
                "parse project Saw Up/Down and Random Flanger LFOs for the Windows host")) {
        return false;
    }
    constexpr std::array<std::string_view, 4U> one_step_args{
        "--effect", "flanger", "--flanger-lfo-quantize-steps", "1"};
    constexpr std::array<std::string_view, 4U> too_many_args{
        "--effect", "flanger", "--flanger-lfo-quantize-steps", "17"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "chorus", "--flanger-lfo-quantize-steps", "8"};
    constexpr std::array<std::string_view, 4U> below_high_cut_args{
        "--effect", "flanger", "--flanger-lfo-high-cut-hz", "0.9"};
    constexpr std::array<std::string_view, 4U> above_high_cut_args{
        "--effect", "flanger", "--flanger-lfo-high-cut-hz", "50.1"};
    constexpr std::array<std::string_view, 4U> wrong_high_cut_effect_args{
        "--effect", "chorus", "--flanger-lfo-high-cut-hz", "2"};
    constexpr std::array<std::string_view, 4U> invalid_waveform_args{
        "--effect", "flanger", "--flanger-lfo-waveform", "pulse"};
    constexpr std::array<std::string_view, 4U> wrong_waveform_effect_args{
        "--effect", "chorus", "--flanger-lfo-waveform", "square"};
    if (!expect(!parse_wasapi_live_host_options(one_step_args, options, error) &&
                    !parse_wasapi_live_host_options(too_many_args, options, error) &&
                    !parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(below_high_cut_args, options, error) &&
                    !parse_wasapi_live_host_options(above_high_cut_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        wrong_high_cut_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        invalid_waveform_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        wrong_waveform_effect_args, options, error),
                "reject invalid or mismatched Windows Flanger LFO arguments")) {
        return false;
    }

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    FlangerParameters smooth_parameters = options.flanger;
    smooth_parameters.lfo_waveform = tabletfx::FlangerLfoWaveform::Sine;
    smooth_parameters.lfo_quantize_steps = 0U;
    smooth_parameters.rate_hz = 4.0F;
    smooth_parameters.base_delay_ms = 3.0F;
    smooth_parameters.depth_ms = 1.2F;
    smooth_parameters.feedback = 0.0F;
    smooth_parameters.mix = 0.65F;
    smooth_parameters.smoothing_ms = 0.0F;
    smooth_parameters.lfo_high_cut_hz = 50.0F;
    FlangerParameters quantized_parameters = smooth_parameters;
    quantized_parameters.lfo_quantize_steps = 8U;
    FlangerParameters high_cut_parameters = smooth_parameters;
    high_cut_parameters.lfo_high_cut_hz = 2.0F;
    FlangerParameters square_parameters = high_cut_parameters;
    square_parameters.lfo_waveform = tabletfx::FlangerLfoWaveform::Square;
    FlangerParameters triangle_parameters = high_cut_parameters;
    triangle_parameters.lfo_waveform = tabletfx::FlangerLfoWaveform::Triangle;
    FlangerParameters quantized_triangle_parameters = triangle_parameters;
    quantized_triangle_parameters.lfo_quantize_steps = 8U;
    FlangerParameters saw_up_parameters = high_cut_parameters;
    saw_up_parameters.lfo_waveform = tabletfx::FlangerLfoWaveform::SawUp;
    FlangerParameters saw_down_parameters = high_cut_parameters;
    saw_down_parameters.lfo_waveform = tabletfx::FlangerLfoWaveform::SawDown;
    FlangerParameters quantized_saw_parameters = saw_up_parameters;
    quantized_saw_parameters.lfo_quantize_steps = 8U;
    FlangerParameters random_parameters = high_cut_parameters;
    random_parameters.lfo_waveform = tabletfx::FlangerLfoWaveform::Random;
    FlangerParameters random_phase_parameters = random_parameters;
    random_phase_parameters.right_channel_phase_degrees = 0.0F;
    WasapiLiveEffectProcessor smooth(WasapiLiveEffectId::flanger);
    WasapiLiveEffectProcessor quantized(WasapiLiveEffectId::flanger);
    WasapiLiveEffectProcessor high_cut(WasapiLiveEffectId::flanger);
    WasapiLiveEffectProcessor square(WasapiLiveEffectId::flanger);
    WasapiLiveEffectProcessor triangle(WasapiLiveEffectId::flanger);
    WasapiLiveEffectProcessor quantized_triangle(WasapiLiveEffectId::flanger);
    WasapiLiveEffectProcessor saw_up(WasapiLiveEffectId::flanger);
    WasapiLiveEffectProcessor saw_down(WasapiLiveEffectId::flanger);
    WasapiLiveEffectProcessor quantized_saw(WasapiLiveEffectId::flanger);
    WasapiLiveEffectProcessor random_lfo(WasapiLiveEffectId::flanger);
    WasapiLiveEffectProcessor random_phase(WasapiLiveEffectId::flanger);
    if (!expect(smooth.supported() && quantized.supported() && high_cut.supported() &&
                    square.supported() && triangle.supported() &&
                    quantized_triangle.supported() && saw_up.supported() &&
                    saw_down.supported() && quantized_saw.supported() &&
                    random_lfo.supported() && random_phase.supported() &&
                    smooth.configure_flanger(smooth_parameters) &&
                    quantized.configure_flanger(quantized_parameters) &&
                    high_cut.configure_flanger(high_cut_parameters) &&
                    square.configure_flanger(square_parameters) &&
                    triangle.configure_flanger(triangle_parameters) &&
                    quantized_triangle.configure_flanger(quantized_triangle_parameters) &&
                    saw_up.configure_flanger(saw_up_parameters) &&
                    saw_down.configure_flanger(saw_down_parameters) &&
                    quantized_saw.configure_flanger(quantized_saw_parameters) &&
                    random_lfo.configure_flanger(random_parameters) &&
                    random_phase.configure_flanger(random_phase_parameters) &&
                    smooth.configure_runtime(runtime) &&
                    quantized.configure_runtime(runtime) &&
                    high_cut.configure_runtime(runtime) &&
                    square.configure_runtime(runtime) &&
                    triangle.configure_runtime(runtime) &&
                    quantized_triangle.configure_runtime(runtime) &&
                    saw_up.configure_runtime(runtime) &&
                    saw_down.configure_runtime(runtime) &&
                    quantized_saw.configure_runtime(runtime) &&
                    random_lfo.configure_runtime(runtime) &&
                    random_phase.configure_runtime(runtime),
                "prepare smooth, quantized, high-cut, Square, Triangle, saw, and Random generic Flanger for WASAPI")) {
        return false;
    }

    constexpr std::size_t frames = 128U;
    constexpr std::size_t callbacks = 256U;
    constexpr float two_pi = 6.28318530717958647692F;
    std::array<float, frames * 2U> input{};
    std::array<float, frames * 2U> smooth_output{};
    std::array<float, frames * 2U> quantized_output{};
    std::array<float, frames * 2U> high_cut_output{};
    std::array<float, frames * 2U> square_output{};
    std::array<float, frames * 2U> triangle_output{};
    std::array<float, frames * 2U> quantized_triangle_output{};
    std::array<float, frames * 2U> saw_up_output{};
    std::array<float, frames * 2U> saw_down_output{};
    std::array<float, frames * 2U> quantized_saw_output{};
    std::array<float, frames * 2U> random_output{};
    std::array<float, frames * 2U> random_phase_output{};
    double difference_energy = 0.0;
    double high_cut_difference_energy = 0.0;
    double square_difference_energy = 0.0;
    double triangle_difference_energy = 0.0;
    double triangle_quantize_difference_energy = 0.0;
    double saw_up_difference_energy = 0.0;
    double saw_direction_difference_energy = 0.0;
    double saw_quantize_difference_energy = 0.0;
    double random_difference_energy = 0.0;
    double random_phase_difference_energy = 0.0;
    std::size_t sample_count = 0U;
    bool finite = true;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < callbacks; ++callback) {
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const std::size_t absolute_frame = callback * frames + frame;
            const float phase = two_pi * 110.0F *
                static_cast<float>(absolute_frame) / 48000.0F;
            input[frame * 2U] = 0.2F * std::sin(phase) +
                                0.08F * std::sin(phase * 2.7F);
            input[frame * 2U + 1U] = 0.19F * std::sin(phase + 0.13F) +
                                     0.07F * std::sin(phase * 2.3F + 0.2F);
        }
        WasapiLiveEffectProcessor::process_callback(
            &smooth, input.data(), 2U, smooth_output.data(), 2U, frames);
        WasapiLiveEffectProcessor::process_callback(
            &quantized, input.data(), 2U, quantized_output.data(), 2U, frames);
        WasapiLiveEffectProcessor::process_callback(
            &high_cut, input.data(), 2U, high_cut_output.data(), 2U, frames);
        WasapiLiveEffectProcessor::process_callback(
            &square, input.data(), 2U, square_output.data(), 2U, frames);
        WasapiLiveEffectProcessor::process_callback(
            &triangle, input.data(), 2U, triangle_output.data(), 2U, frames);
        WasapiLiveEffectProcessor::process_callback(
            &quantized_triangle, input.data(), 2U,
            quantized_triangle_output.data(), 2U, frames);
        WasapiLiveEffectProcessor::process_callback(
            &saw_up, input.data(), 2U, saw_up_output.data(), 2U, frames);
        WasapiLiveEffectProcessor::process_callback(
            &saw_down, input.data(), 2U, saw_down_output.data(), 2U, frames);
        WasapiLiveEffectProcessor::process_callback(
            &quantized_saw, input.data(), 2U,
            quantized_saw_output.data(), 2U, frames);
        WasapiLiveEffectProcessor::process_callback(
            &random_lfo, input.data(), 2U, random_output.data(), 2U, frames);
        WasapiLiveEffectProcessor::process_callback(
            &random_phase, input.data(), 2U,
            random_phase_output.data(), 2U, frames);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            finite = finite && std::isfinite(smooth_output[sample]) &&
                     std::isfinite(quantized_output[sample]) &&
                     std::isfinite(high_cut_output[sample]) &&
                     std::isfinite(square_output[sample]) &&
                     std::isfinite(triangle_output[sample]) &&
                     std::isfinite(quantized_triangle_output[sample]) &&
                     std::isfinite(saw_up_output[sample]) &&
                     std::isfinite(saw_down_output[sample]) &&
                     std::isfinite(quantized_saw_output[sample]) &&
                     std::isfinite(random_output[sample]) &&
                     std::isfinite(random_phase_output[sample]);
            const double difference =
                static_cast<double>(smooth_output[sample]) -
                quantized_output[sample];
            difference_energy += difference * difference;
            const double high_cut_difference =
                static_cast<double>(smooth_output[sample]) - high_cut_output[sample];
            high_cut_difference_energy += high_cut_difference * high_cut_difference;
            const double square_difference =
                static_cast<double>(high_cut_output[sample]) - square_output[sample];
            square_difference_energy += square_difference * square_difference;
            const double triangle_difference =
                static_cast<double>(high_cut_output[sample]) - triangle_output[sample];
            triangle_difference_energy += triangle_difference * triangle_difference;
            const double triangle_quantize_difference =
                static_cast<double>(triangle_output[sample]) -
                quantized_triangle_output[sample];
            triangle_quantize_difference_energy +=
                triangle_quantize_difference * triangle_quantize_difference;
            const double saw_up_difference =
                static_cast<double>(high_cut_output[sample]) - saw_up_output[sample];
            saw_up_difference_energy += saw_up_difference * saw_up_difference;
            const double saw_direction_difference =
                static_cast<double>(saw_up_output[sample]) - saw_down_output[sample];
            saw_direction_difference_energy +=
                saw_direction_difference * saw_direction_difference;
            const double saw_quantize_difference =
                static_cast<double>(saw_up_output[sample]) -
                quantized_saw_output[sample];
            saw_quantize_difference_energy +=
                saw_quantize_difference * saw_quantize_difference;
            const double random_difference =
                static_cast<double>(smooth_output[sample]) - random_output[sample];
            random_difference_energy += random_difference * random_difference;
            const double random_phase_difference =
                static_cast<double>(random_output[sample]) - random_phase_output[sample];
            random_phase_difference_energy +=
                random_phase_difference * random_phase_difference;
            ++sample_count;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double difference_rms = std::sqrt(
        difference_energy / static_cast<double>(sample_count));
    const double high_cut_difference_rms = std::sqrt(
        high_cut_difference_energy / static_cast<double>(sample_count));
    const double square_difference_rms = std::sqrt(
        square_difference_energy / static_cast<double>(sample_count));
    const double triangle_difference_rms = std::sqrt(
        triangle_difference_energy / static_cast<double>(sample_count));
    const double triangle_quantize_difference_rms = std::sqrt(
        triangle_quantize_difference_energy / static_cast<double>(sample_count));
    const double saw_up_difference_rms = std::sqrt(
        saw_up_difference_energy / static_cast<double>(sample_count));
    const double saw_direction_difference_rms = std::sqrt(
        saw_direction_difference_energy / static_cast<double>(sample_count));
    const double saw_quantize_difference_rms = std::sqrt(
        saw_quantize_difference_energy / static_cast<double>(sample_count));
    const double random_difference_rms = std::sqrt(
        random_difference_energy / static_cast<double>(sample_count));
    const double random_phase_difference_rms = std::sqrt(
        random_phase_difference_energy / static_cast<double>(sample_count));
    return expect(finite && difference_rms > 1.0e-5 &&
                      high_cut_difference_rms > 1.0e-5 &&
                      square_difference_rms > 1.0e-4 &&
                      triangle_difference_rms > 1.0e-4 &&
                      triangle_quantize_difference_rms > 1.0e-5 &&
                      saw_up_difference_rms > 1.0e-4 &&
                      saw_direction_difference_rms > 1.0e-5 &&
                      saw_quantize_difference_rms > 1.0e-5 &&
                      random_difference_rms > 1.0e-5 &&
                      random_phase_difference_rms == 0.0 &&
                      allocations_before == allocations_after &&
                      !smooth.callback_failed() && !quantized.callback_failed() &&
                      !high_cut.callback_failed() && !square.callback_failed() &&
                      !triangle.callback_failed() &&
                      !quantized_triangle.callback_failed() &&
                      !saw_up.callback_failed() && !saw_down.callback_failed() &&
                      !quantized_saw.callback_failed() &&
                      !random_lfo.callback_failed() &&
                      !random_phase.callback_failed(),
                  "WASAPI generic Flanger LFO Quantize, High Cut, Square, Triangle, Saw Up/Down, and Random change finite stereo audio without callback allocation");
}

bool test_block_mix_wasapi_route_and_performance() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::clean_boost);
    WasapiLiveEffectProcessor mixed(WasapiLiveEffectId::clean_boost);
    if (!expect(baseline.supported() && mixed.supported() &&
                    baseline.configure_block_mix_percent(100U) &&
                    mixed.configure_block_mix_percent(50U) &&
                    !mixed.configure_block_mix_percent(101U) &&
                    baseline.configure_runtime(runtime) &&
                    mixed.configure_runtime(runtime) &&
                    !mixed.configure_block_mix_percent(25U),
                "configure the selected Windows block before callback startup")) {
        return false;
    }

    WasapiLiveEffectProcessor output_limiter(WasapiLiveEffectId::peak_limiter);
    if (!expect(!output_limiter.configure_block_mix_percent(50U),
                "reject block mix on the separate final master limiter")) {
        return false;
    }

    constexpr std::size_t kSamplesPerCallback = 256U;
    constexpr std::size_t kBatchCount = 24U;
    constexpr std::size_t kCallbacksPerBatch = 512U;
    std::array<float, kSamplesPerCallback> input{};
    std::array<float, kSamplesPerCallback> baseline_output{};
    std::array<float, kSamplesPerCallback> mixed_output{};
    input.fill(0.05F);
    for (std::size_t call = 0U; call < 256U; ++call) {
        WasapiLiveEffectProcessor::process_callback(
            &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &mixed, input.data(), 2U, mixed_output.data(), 2U, 128U);
    }

    std::array<double, kBatchCount> baseline_us{};
    std::array<double, kBatchCount> mixed_us{};
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t batch = 0U; batch < kBatchCount; ++batch) {
        auto started = std::chrono::steady_clock::now();
        for (std::size_t call = 0U; call < kCallbacksPerBatch; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
        }
        baseline_us[batch] = std::chrono::duration<double, std::micro>(
            std::chrono::steady_clock::now() - started).count() /
            static_cast<double>(kCallbacksPerBatch);

        started = std::chrono::steady_clock::now();
        for (std::size_t call = 0U; call < kCallbacksPerBatch; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                &mixed, input.data(), 2U, mixed_output.data(), 2U, 128U);
        }
        mixed_us[batch] = std::chrono::duration<double, std::micro>(
            std::chrono::steady_clock::now() - started).count() /
            static_cast<double>(kCallbacksPerBatch);
    }
    const auto allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(baseline_us.begin(), baseline_us.end());
    std::sort(mixed_us.begin(), mixed_us.end());
    const std::size_t p95_index =
        (kBatchCount * 95U + 99U) / 100U - 1U;
    const double baseline_p95_us = baseline_us[p95_index];
    const double mixed_p95_us = mixed_us[p95_index];
    const double incremental_p95_us = mixed_p95_us - baseline_p95_us;
    const double callback_budget_us = 128000000.0 / 48000.0;
    const double incremental_budget_percent =
        std::max(0.0, incremental_p95_us) / callback_budget_us * 100.0;
    std::printf(
        "WASAPI_BLOCK_MIX frames=128 channels=2 sample_rate=48000 "
        "baseline_p95_us=%.5f mix50_p95_us=%.5f incremental_p95_us=%.5f "
        "incremental_callback_budget_percent=%.5f scratch_bytes=%zu "
        "callback_allocations=%zu\n",
        baseline_p95_us, mixed_p95_us, incremental_p95_us,
        incremental_budget_percent,
        sizeof(float) * WasapiLiveEffectProcessor::kMaxCallbackFrames * 2U,
        allocations_after - allocations_before);

    return expect(allocations_before == allocations_after &&
                      !baseline.callback_failed() && !mixed.callback_failed() &&
                      std::all_of(mixed_output.begin(), mixed_output.end(),
                                  [](float sample) { return std::isfinite(sample); }),
                  "Windows reduced Block Mix adds no callback allocation or invalid audio");
}

bool test_stereo_filter_wasapi_option_parser() {
    using tabletfx::StereoFilterType;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("stereo-filter", effect) &&
                    effect == WasapiLiveEffectId::stereo_filter &&
                    wasapi_live_effect_id(effect) == "stereo-filter",
                "Windows exposes the stable Stereo Filter route ID")) {
        return false;
    }

    constexpr std::array<std::string_view, 16U> valid_args{
        "--effect", "stereo-filter",
        "--stereo-filter-allpass-stages", "12",
        "--stereo-filter-allpass-feedback", "0.65",
        "--stereo-filter-allpass-lfo", "on",
        "--stereo-filter-allpass-lfo-quantize-steps", "32",
        "--stereo-filter-allpass-lfo-rate-hz", "1.5",
        "--stereo-filter-allpass-frequency-hz", "250",
        "--stereo-filter-allpass-mod-frequency-hz", "5000"};
    constexpr std::array<std::string_view, 4U> lower_bound_args{
        "--effect", "stereo-filter",
        "--stereo-filter-allpass-stages", "0"};
    constexpr std::array<std::string_view, 4U> upper_bound_args{
        "--effect", "stereo-filter",
        "--stereo-filter-allpass-stages", "13"};
    constexpr std::array<std::string_view, 4U> wrong_effect_args{
        "--effect", "peak-limiter",
        "--stereo-filter-allpass-stages", "4"};
    constexpr std::array<std::string_view, 4U> invalid_lfo_rate_args{
        "--effect", "stereo-filter",
        "--stereo-filter-allpass-lfo-rate-hz", "20.01"};
    constexpr std::array<std::string_view, 4U> invalid_allpass_feedback_args{
        "--effect", "stereo-filter",
        "--stereo-filter-allpass-feedback", "0.96"};
    constexpr std::array<std::string_view, 4U> invalid_lfo_quantize_args{
        "--effect", "stereo-filter",
        "--stereo-filter-allpass-lfo-quantize-steps", "33"};
    constexpr std::array<std::string_view, 4U> invalid_lfo_quantize_one_args{
        "--effect", "stereo-filter",
        "--stereo-filter-allpass-lfo-quantize-steps", "1"};

    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(valid_args, options, error) &&
                    options.selected_effect == WasapiLiveEffectId::stereo_filter &&
                    options.stereo_filter.type == StereoFilterType::AllpassCascade &&
                    options.stereo_filter.allpass_stages == 12U &&
                    options.stereo_filter.allpass_feedback == 0.65F &&
                    options.stereo_filter.lfo_enabled &&
                    options.stereo_filter.lfo_quantize_steps == 32U &&
                    options.stereo_filter.lfo_rate_hz == 1.5F &&
                    options.stereo_filter.frequency_hz == 250.0F &&
                    options.stereo_filter.mod_frequency_hz == 5000.0F,
                "parse Windows All-Pass stage count and bounded LFO controls")) {
        return false;
    }

    if (!expect(!parse_wasapi_live_host_options(lower_bound_args, options, error) &&
                    !parse_wasapi_live_host_options(upper_bound_args, options, error) &&
                    !parse_wasapi_live_host_options(wrong_effect_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_lfo_rate_args, options, error) &&
                    !parse_wasapi_live_host_options(invalid_allpass_feedback_args,
                                                    options, error) &&
                    !parse_wasapi_live_host_options(invalid_lfo_quantize_args,
                                                    options, error) &&
                    !parse_wasapi_live_host_options(invalid_lfo_quantize_one_args,
                                                    options, error),
                "reject out-of-range or mismatched Windows All-Pass options")) {
        return false;
    }

    constexpr std::array<std::string_view, 2U> default_args{
        "--effect", "stereo-filter"};
    return expect(parse_wasapi_live_host_options(default_args, options, error) &&
                      options.stereo_filter.type == StereoFilterType::Lowpass &&
                      options.stereo_filter.allpass_stages == 1U &&
                      options.stereo_filter.allpass_feedback == 0.0F &&
                      !options.stereo_filter.lfo_enabled &&
                      options.stereo_filter.lfo_quantize_steps == 0U &&
                      options.stereo_filter.lfo_rate_hz == 0.5F,
                  "Windows Stereo Filter defaults to low-pass and keeps its All-Pass LFO disabled");
}

bool test_stereo_filter_wasapi_route_and_performance() {
    using tabletfx::StereoFilter;
    using tabletfx::StereoFilterParameters;
    using tabletfx::StereoFilterType;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    StereoFilterParameters one_stage_parameters;
    one_stage_parameters.type = StereoFilterType::AllpassCascade;
    one_stage_parameters.frequency_hz = 1200.0F;
    one_stage_parameters.allpass_stages = 1U;
    StereoFilterParameters twelve_stage_parameters = one_stage_parameters;
    twelve_stage_parameters.allpass_stages = 12U;
    StereoFilterParameters allpass_lfo_parameters = one_stage_parameters;
    allpass_lfo_parameters.frequency_hz = 250.0F;
    allpass_lfo_parameters.mod_frequency_hz = 5000.0F;
    allpass_lfo_parameters.lfo_enabled = true;
    allpass_lfo_parameters.lfo_rate_hz = 1.0F;
    allpass_lfo_parameters.allpass_feedback = 0.65F;
    StereoFilterParameters allpass_static_parameters = allpass_lfo_parameters;
    allpass_static_parameters.lfo_enabled = false;
    StereoFilterParameters allpass_zero_feedback_parameters =
        allpass_static_parameters;
    allpass_zero_feedback_parameters.allpass_feedback = 0.0F;

    WasapiLiveEffectProcessor one_stage(WasapiLiveEffectId::stereo_filter);
    WasapiLiveEffectProcessor twelve_stages(WasapiLiveEffectId::stereo_filter);
    WasapiLiveEffectProcessor allpass_static(WasapiLiveEffectId::stereo_filter);
    WasapiLiveEffectProcessor allpass_lfo(WasapiLiveEffectId::stereo_filter);
    WasapiLiveEffectProcessor allpass_zero_feedback(
        WasapiLiveEffectId::stereo_filter);
    WasapiLiveEffectProcessor wrong_effect(WasapiLiveEffectId::peak_limiter);
    if (!expect(one_stage.supported() && twelve_stages.supported() &&
                    allpass_static.supported() && allpass_lfo.supported() &&
                    allpass_zero_feedback.supported() &&
                    one_stage.configure_stereo_filter(one_stage_parameters) &&
                    twelve_stages.configure_stereo_filter(twelve_stage_parameters) &&
                    allpass_static.configure_stereo_filter(allpass_static_parameters) &&
                    allpass_lfo.configure_stereo_filter(allpass_lfo_parameters) &&
                    allpass_zero_feedback.configure_stereo_filter(
                        allpass_zero_feedback_parameters) &&
                    !wrong_effect.configure_stereo_filter(one_stage_parameters) &&
                    one_stage.configure_runtime(runtime) &&
                    twelve_stages.configure_runtime(runtime) &&
                    allpass_static.configure_runtime(runtime) &&
                    allpass_lfo.configure_runtime(runtime) &&
                    allpass_zero_feedback.configure_runtime(runtime) &&
                    one_stage.stereo_filter_memory_bytes() > 0U &&
                    one_stage.stereo_filter_memory_bytes() ==
                        twelve_stages.stereo_filter_memory_bytes() &&
                    allpass_static.stereo_filter_memory_bytes() ==
                        allpass_lfo.stereo_filter_memory_bytes() &&
                    allpass_static.stereo_filter_memory_bytes() ==
                        allpass_zero_feedback.stereo_filter_memory_bytes() &&
                    !one_stage.configure_stereo_filter(twelve_stage_parameters),
                "prepare fixed-memory Stereo Filter state before WASAPI starts")) {
        return false;
    }

    StereoFilter reference(48000.0F, twelve_stage_parameters);
    std::array<float, 256U> input{};
    std::array<float, 256U> one_output{};
    std::array<float, 256U> twelve_output{};
    std::array<float, 256U> expected_output{};
    double difference_energy = 0.0;
    double reference_error_energy = 0.0;
    double allpass_lfo_difference_energy = 0.0;
    double allpass_feedback_difference_energy = 0.0;
    double allpass_static_reference_error_energy = 0.0;
    double allpass_lfo_reference_error_energy = 0.0;
    double allpass_zero_feedback_reference_error_energy = 0.0;
    StereoFilter allpass_static_reference(48000.0F, allpass_static_parameters);
    StereoFilter allpass_lfo_reference(48000.0F, allpass_lfo_parameters);
    StereoFilter allpass_zero_feedback_reference(
        48000.0F, allpass_zero_feedback_parameters);
    std::array<float, 256U> allpass_static_output{};
    std::array<float, 256U> allpass_lfo_output{};
    std::array<float, 256U> allpass_zero_feedback_output{};
    constexpr std::size_t callback_count = 128U;

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < callback_count; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(0.25 * std::sin(
                6.28318530717958647692 * 440.0 * absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = -0.7F * sample;
        }
        auto expected = input;
        reference.process(expected, 2U);
        auto lfo_static_expected = input;
        auto lfo_expected = input;
        auto zero_feedback_expected = input;
        allpass_static_reference.process(lfo_static_expected, 2U);
        allpass_lfo_reference.process(lfo_expected, 2U);
        allpass_zero_feedback_reference.process(zero_feedback_expected, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &one_stage, input.data(), 2U, one_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &twelve_stages, input.data(), 2U, twelve_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &allpass_static, input.data(), 2U, allpass_static_output.data(), 2U,
            128U);
        WasapiLiveEffectProcessor::process_callback(
            &allpass_lfo, input.data(), 2U, allpass_lfo_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &allpass_zero_feedback, input.data(), 2U,
            allpass_zero_feedback_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double delta =
                static_cast<double>(one_output[sample]) - twelve_output[sample];
            const double reference_error =
                static_cast<double>(twelve_output[sample]) - expected[sample];
            difference_energy += delta * delta;
            reference_error_energy += reference_error * reference_error;
            const double lfo_delta =
                static_cast<double>(allpass_lfo_output[sample]) -
                allpass_static_output[sample];
            const double lfo_reference_error =
                static_cast<double>(allpass_lfo_output[sample]) -
                lfo_expected[sample];
            const double static_reference_error =
                static_cast<double>(allpass_static_output[sample]) -
                lfo_static_expected[sample];
            const double zero_feedback_reference_error =
                static_cast<double>(allpass_zero_feedback_output[sample]) -
                zero_feedback_expected[sample];
            allpass_lfo_difference_energy += lfo_delta * lfo_delta;
            const double feedback_delta =
                static_cast<double>(allpass_static_output[sample]) -
                allpass_zero_feedback_output[sample];
            allpass_feedback_difference_energy +=
                feedback_delta * feedback_delta;
            allpass_static_reference_error_energy +=
                static_reference_error * static_reference_error;
            allpass_lfo_reference_error_energy +=
                lfo_reference_error * lfo_reference_error;
            allpass_zero_feedback_reference_error_energy +=
                zero_feedback_reference_error * zero_feedback_reference_error;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double total_samples =
        static_cast<double>(callback_count * input.size());
    const double difference_rms = std::sqrt(difference_energy / total_samples);
    const double reference_error_rms =
        std::sqrt(reference_error_energy / total_samples);
    const double allpass_lfo_difference_rms =
        std::sqrt(allpass_lfo_difference_energy / total_samples);
    const double allpass_feedback_difference_rms =
        std::sqrt(allpass_feedback_difference_energy / total_samples);
    const double allpass_static_reference_error_rms =
        std::sqrt(allpass_static_reference_error_energy / total_samples);
    const double allpass_lfo_reference_error_rms =
        std::sqrt(allpass_lfo_reference_error_energy / total_samples);
    const double allpass_zero_feedback_reference_error_rms = std::sqrt(
        allpass_zero_feedback_reference_error_energy / total_samples);

    std::printf(
        "WASAPI_STEREO_FILTER stages=1/12 frames=128 channels=2 sample_rate=48000 "
        "one_stage_bytes=%zu twelve_stage_bytes=%zu "
        "phase_difference_rms=%.8f shared_dsp_error_rms=%.8f "
        "allpass_lfo_static_difference_rms=%.8f "
        "allpass_feedback_zero_difference_rms=%.8f "
        "allpass_static_dsp_error_rms=%.8f allpass_lfo_dsp_error_rms=%.8f "
        "allpass_zero_feedback_dsp_error_rms=%.8f "
        "callback_allocations=%zu\n",
        one_stage.stereo_filter_memory_bytes(),
        twelve_stages.stereo_filter_memory_bytes(), difference_rms,
        reference_error_rms, allpass_lfo_difference_rms,
        allpass_feedback_difference_rms,
        allpass_static_reference_error_rms, allpass_lfo_reference_error_rms,
        allpass_zero_feedback_reference_error_rms,
        allocations_after - allocations_before);

    return expect(difference_rms > 0.01 && reference_error_rms < 1.0e-5 &&
                      allpass_lfo_difference_rms > 1.0e-4 &&
                      allpass_feedback_difference_rms > 1.0e-4 &&
                      allpass_static_reference_error_rms < 1.0e-5 &&
                      allpass_lfo_reference_error_rms < 1.0e-5 &&
                      allpass_zero_feedback_reference_error_rms < 1.0e-5 &&
                      allocations_before == allocations_after &&
                      !one_stage.callback_failed() &&
                      !twelve_stages.callback_failed() &&
                      !allpass_static.callback_failed() &&
                      !allpass_lfo.callback_failed() &&
                      !allpass_zero_feedback.callback_failed(),
                  "Windows callbacks render All-Pass feedback and LFO with no allocation and shared-core parity");
}

bool test_stereo_filter_wasapi_lfo_quantize_parity() {
    using tabletfx::StereoFilter;
    using tabletfx::StereoFilterParameters;
    using tabletfx::StereoFilterType;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    StereoFilterParameters smooth_parameters;
    smooth_parameters.type = StereoFilterType::AllpassCascade;
    smooth_parameters.frequency_hz = 250.0F;
    smooth_parameters.mod_frequency_hz = 5000.0F;
    smooth_parameters.allpass_stages = 4U;
    smooth_parameters.lfo_enabled = true;
    smooth_parameters.lfo_rate_hz = 1.0F;
    smooth_parameters.lfo_quantize_steps = 0U;
    auto quantized_parameters = smooth_parameters;
    quantized_parameters.lfo_quantize_steps = 32U;

    WasapiLiveEffectProcessor smooth(WasapiLiveEffectId::stereo_filter);
    WasapiLiveEffectProcessor quantized(WasapiLiveEffectId::stereo_filter);
    if (!expect(smooth.configure_stereo_filter(smooth_parameters) &&
                    quantized.configure_stereo_filter(quantized_parameters) &&
                    smooth.configure_runtime(runtime) &&
                    quantized.configure_runtime(runtime) &&
                    smooth.stereo_filter_memory_bytes() ==
                        quantized.stereo_filter_memory_bytes(),
                "prepare smooth and 32-step All-Pass LFO routes with equal fixed memory")) {
        return false;
    }

    StereoFilter smooth_reference(48000.0F, smooth_parameters);
    StereoFilter quantized_reference(48000.0F, quantized_parameters);
    std::array<float, 256U> input{};
    std::array<float, 256U> smooth_output{};
    std::array<float, 256U> quantized_output{};
    double reference_error_energy = 0.0;
    double mode_difference_energy = 0.0;
    constexpr std::size_t callback_count = 128U;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < callback_count; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(0.25 * std::sin(
                6.28318530717958647692 * 440.0 * absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = -0.7F * sample;
        }
        auto expected_smooth = input;
        auto expected_quantized = input;
        smooth_reference.process(expected_smooth, 2U);
        quantized_reference.process(expected_quantized, 2U);
        WasapiLiveEffectProcessor::process_callback(
            &smooth, input.data(), 2U, smooth_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &quantized, input.data(), 2U, quantized_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            const double smooth_error =
                static_cast<double>(smooth_output[sample]) - expected_smooth[sample];
            const double quantized_error =
                static_cast<double>(quantized_output[sample]) - expected_quantized[sample];
            const double mode_difference =
                static_cast<double>(smooth_output[sample]) - quantized_output[sample];
            reference_error_energy += smooth_error * smooth_error +
                                      quantized_error * quantized_error;
            mode_difference_energy += mode_difference * mode_difference;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    const double total_samples =
        static_cast<double>(callback_count * input.size());
    const double reference_error_rms =
        std::sqrt(reference_error_energy / (2.0 * total_samples));
    const double mode_difference_rms =
        std::sqrt(mode_difference_energy / total_samples);
    std::printf(
        "WASAPI_STEREO_FILTER_LFO_QUANTIZE steps=0/32 memory_bytes=%zu "
        "shared_core_error_rms=%.9f mode_difference_rms=%.9f "
        "callback_allocations=%zu\n",
        quantized.stereo_filter_memory_bytes(), reference_error_rms,
        mode_difference_rms, allocations_after - allocations_before);
    return expect(reference_error_rms < 1.0e-5 && mode_difference_rms > 1.0e-5 &&
                      allocations_before == allocations_after &&
                      !smooth.callback_failed() && !quantized.callback_failed(),
                  "Windows Stereo Filter LFO Quantize matches shared core with no callback allocation");
}

bool test_poly_pitch_shifter_wasapi_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId effect = WasapiLiveEffectId::peak_limiter;
    if (!expect(parse_wasapi_live_effect_id("poly-pitch-shifter", effect) &&
                    effect == WasapiLiveEffectId::poly_pitch_shifter &&
                    wasapi_live_effect_id(effect) == "poly-pitch-shifter",
                "Windows exposes the stable Poly Pitch Shifter route ID")) {
        return false;
    }
    constexpr std::array<std::string_view, 10U> valid_args{
        "--effect", "poly-pitch-shifter",
        "--poly-pitch-target-semitones", "-24",
        "--poly-pitch-position", "0.5",
        "--poly-pitch-mix", "0.75",
        "--poly-pitch-level-db", "-6"};
    constexpr std::array<std::string_view, 4U> out_of_range_args{
        "--effect", "poly-pitch-shifter",
        "--poly-pitch-position", "1.01"};
    constexpr std::array<std::string_view, 4U> mismatched_effect_args{
        "--effect", "peak-limiter",
        "--poly-pitch-target-semitones", "12"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(valid_args, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::poly_pitch_shifter &&
                    options.poly_pitch_shifter.target_semitones == -24.0F &&
                    options.poly_pitch_shifter.expression_position == 0.5F &&
                    options.poly_pitch_shifter.mix == 0.75F &&
                    options.poly_pitch_shifter.level_db == -6.0F,
                "parse bounded Poly Pitch Shifter startup options")) {
        return false;
    }
    if (!expect(!parse_wasapi_live_host_options(
                        out_of_range_args, options, error) &&
                    !parse_wasapi_live_host_options(
                        mismatched_effect_args, options, error),
                "reject out-of-range and mismatched Poly Pitch controls")) {
        return false;
    }
    constexpr std::array<std::string_view, 2U> default_args{
        "--effect", "poly-pitch-shifter"};
    return expect(parse_wasapi_live_host_options(default_args, options, error) &&
                      options.poly_pitch_shifter.target_semitones == 12.0F &&
                      options.poly_pitch_shifter.expression_position == 0.0F &&
                      options.poly_pitch_shifter.mix == 1.0F &&
                      options.poly_pitch_shifter.level_db == 0.0F,
                  "Poly Pitch Shifter starts at a safe, documented heel default");
}

bool test_poly_pitch_shifter_wasapi_route_and_performance() {
    using tabletfx::PolyPitchShifter;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiPolyPitchShifterConfig;
    using tabletfx::audio::WasapiRuntimeInfo;

    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    WasapiLiveEffectProcessor processor(
        WasapiLiveEffectId::poly_pitch_shifter);
    WasapiPolyPitchShifterConfig config;
    if (!expect(processor.supported() &&
                    !processor.set_poly_pitch_shifter_position(0.5F) &&
                    processor.configure_poly_pitch_shifter(config) &&
                    !processor.configure_poly_pitch_shifter(
                        WasapiPolyPitchShifterConfig{25.0F, 0.0F, 1.0F, 0.0F}) &&
                    processor.configure_runtime(runtime),
                "prepare Poly Pitch Shifter controls before WASAPI starts")) {
        return false;
    }
    const std::size_t effect_bytes =
        processor.poly_pitch_shifter_memory_bytes();
    const float latency_ms = processor.poly_pitch_shifter_latency_ms();
    if (!expect(effect_bytes > 0U && latency_ms > 5.0F && latency_ms < 6.0F &&
                    !processor.configure_poly_pitch_shifter(config) &&
                    processor.set_poly_pitch_shifter_position(0.0F) &&
                    !processor.set_poly_pitch_shifter_position(1.01F),
                "report shifter memory/latency and bound lock-free position requests")) {
        return false;
    }

    std::vector<float> guitar_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(guitar_samples, fixture_found) ||
        !fixture_found || guitar_samples.empty()) {
        return expect(false,
                      "load the local prerecorded Guitar-TECHS DI chord sweep fixture");
    }

    PolyPitchShifter reference(runtime.sample_rate_hz, runtime.output_channels,
                               24.0F);
    reference.set_expression_position(config.target_semitones, 0.0F);
    reference.set_mix(config.mix);
    reference.set_level_db(config.level_db);
    std::array<float, 256U> input{};
    std::array<float, 256U> expected{};
    std::array<float, 256U> output{};
    const std::size_t frames = guitar_samples.size() / 2U;
    const std::size_t callbacks = (frames + 127U) / 128U;
    double squared_error = 0.0;
    double shifted_energy = 0.0;
    std::size_t compared_samples = 0U;
    for (std::size_t callback = 0U; callback < callbacks; ++callback) {
        const float position = callbacks > 1U
            ? static_cast<float>(callback) /
                  static_cast<float>(callbacks - 1U)
            : 0.0F;
        if (!processor.set_poly_pitch_shifter_position(position)) {
            return expect(false, "queue each continuous WASAPI pedal position");
        }
        reference.set_expression_position(config.target_semitones, position);
        input.fill(0.0F);
        expected.fill(0.0F);
        const std::size_t block_frames = std::min<std::size_t>(
            128U, frames - callback * 128U);
        for (std::size_t frame = 0U; frame < block_frames; ++frame) {
            const std::size_t sample = (callback * 128U + frame) * 2U;
            input[frame * 2U] = guitar_samples[sample] * 0.05F;
            input[frame * 2U + 1U] = guitar_samples[sample + 1U] * 0.05F;
            expected[frame * 2U] = input[frame * 2U];
            expected[frame * 2U + 1U] = input[frame * 2U + 1U];
        }
        reference.process(std::span<float>(expected.data(), block_frames * 2U),
                          runtime.output_channels);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), runtime.input_channels,
            output.data(), runtime.output_channels,
            static_cast<std::uint32_t>(block_frames));
        for (std::size_t sample = 0U; sample < block_frames * 2U; ++sample) {
            if (!std::isfinite(output[sample])) {
                return expect(false,
                              "continuous Windows guitar sweep remains finite");
            }
            const double error = static_cast<double>(output[sample]) -
                                 expected[sample];
            squared_error += error * error;
            const double shifted = static_cast<double>(expected[sample]) -
                                   input[sample];
            shifted_energy += shifted * shifted;
            ++compared_samples;
        }
    }
    const double rms_error = std::sqrt(
        squared_error / static_cast<double>(compared_samples));
    const double shifted_rms = std::sqrt(
        shifted_energy / static_cast<double>(compared_samples));
    if (!expect(rms_error < 2.0e-5 && shifted_rms > 1.0e-5 &&
                    !processor.callback_failed(),
                "live WASAPI position sweep matches the polyphonic DSP reference on prerecorded guitar")) {
        return false;
    }

    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::clean_boost);
    if (!expect(baseline.configure_runtime(runtime) &&
                    processor.set_poly_pitch_shifter_position(1.0F),
                "prepare baseline and maximum-shift performance route")) {
        return false;
    }
    input.fill(0.05F);
    for (std::size_t warmup = 0U; warmup < 300U; ++warmup) {
        WasapiLiveEffectProcessor::process_callback(
            &baseline, input.data(), 2U, expected.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
    }
    constexpr std::size_t kBatchCount = 20U;
    constexpr std::size_t kCallbacksPerBatch = 256U;
    constexpr std::size_t kMeasuredCallbacks = kBatchCount * kCallbacksPerBatch;
    std::array<double, kMeasuredCallbacks> baseline_us{};
    std::array<double, kMeasuredCallbacks> pitch_us{};
    std::size_t baseline_deadline_misses = 0U;
    std::size_t pitch_deadline_misses = 0U;
    const double callback_budget_us = 1000000.0 * runtime.max_block_frames /
                                     runtime.sample_rate_hz;
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t batch = 0U; batch < kBatchCount; ++batch) {
        for (std::size_t call = 0U; call < kCallbacksPerBatch; ++call) {
            const std::size_t measured = batch * kCallbacksPerBatch + call;
            auto started = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &baseline, input.data(), 2U, expected.data(), 2U, 128U);
            baseline_us[measured] = std::chrono::duration<double, std::micro>(
                std::chrono::steady_clock::now() - started).count();
            baseline_deadline_misses +=
                baseline_us[measured] > callback_budget_us ? 1U : 0U;

            started = std::chrono::steady_clock::now();
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            pitch_us[measured] = std::chrono::duration<double, std::micro>(
                std::chrono::steady_clock::now() - started).count();
            pitch_deadline_misses +=
                pitch_us[measured] > callback_budget_us ? 1U : 0U;
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    std::sort(baseline_us.begin(), baseline_us.end());
    std::sort(pitch_us.begin(), pitch_us.end());
    const auto percentile_callback_budget = [&](const auto& durations,
                                                 std::size_t numerator,
                                                 std::size_t denominator) {
        const std::size_t index = std::min<std::size_t>(
            kMeasuredCallbacks - 1U,
            (numerator * kMeasuredCallbacks + denominator - 1U) /
                    denominator - 1U);
        return durations[index] / callback_budget_us * 100.0;
    };
    const double baseline_p50_percent = percentile_callback_budget(
        baseline_us, 50U, 100U);
    const double baseline_p95_percent = percentile_callback_budget(
        baseline_us, 95U, 100U);
    const double baseline_p99_percent = percentile_callback_budget(
        baseline_us, 99U, 100U);
    const double baseline_p999_percent = percentile_callback_budget(
        baseline_us, 999U, 1000U);
    const double baseline_max_percent = baseline_us.back() /
                                        callback_budget_us * 100.0;
    const double pitch_p50_percent = percentile_callback_budget(
        pitch_us, 50U, 100U);
    const double pitch_p95_percent = percentile_callback_budget(
        pitch_us, 95U, 100U);
    const double pitch_p99_percent = percentile_callback_budget(
        pitch_us, 99U, 100U);
    const double pitch_p999_percent = percentile_callback_budget(
        pitch_us, 999U, 1000U);
    const double pitch_max_percent = pitch_us.back() /
                                     callback_budget_us * 100.0;
    std::printf(
        "WASAPI_POLY_PITCH frames=%u sample_rate=%u fixture_frames=%zu "
        "latency_ms=%.4f effect_state_bytes=%zu processor_bytes=%zu "
        "baseline_p50/p95/p99/p99.9/max_callback_budget_pct=%.3f/%.3f/%.3f/%.3f/%.3f "
        "pitch_p50/p95/p99/p99.9/max_callback_budget_pct=%.3f/%.3f/%.3f/%.3f/%.3f "
        "deadline_misses_baseline=%zu pitch=%zu "
        "callback_allocations=%zu rms_reference_error=%.9f sweep_rms=%.8f\n",
        runtime.max_block_frames, runtime.sample_rate_hz, frames, latency_ms,
        effect_bytes, sizeof(processor), baseline_p50_percent,
        baseline_p95_percent, baseline_p99_percent, baseline_p999_percent,
        baseline_max_percent, pitch_p50_percent, pitch_p95_percent,
        pitch_p99_percent, pitch_p999_percent, pitch_max_percent,
        baseline_deadline_misses, pitch_deadline_misses,
        allocations_after - allocations_before,
        rms_error, shifted_rms);
    return expect(allocations_before == allocations_after &&
                      pitch_p95_percent < 100.0 &&
                      !processor.callback_failed() &&
                      !baseline.callback_failed(),
                  "Poly Pitch Shifter meets the measured 128-frame callback budget without allocation");
}

bool test_grunt_boost_wasapi_effect_id() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId selected = WasapiLiveEffectId::clean_boost;
    return expect(
        parse_wasapi_live_effect_id("grunt-boost-project-authored", selected) &&
            wasapi_live_effect_id(selected) == "grunt-boost-project-authored",
        "stable Windows Grunt Boost effect ID");
}

bool test_grunt_boost_wasapi_options_and_route() {
    using tabletfx::GruntBoostParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr std::array<std::string_view, 2U> defaults{
        "--effect", "grunt-boost-project-authored"};
    constexpr std::array<std::string_view, 4U> minimum{
        "--effect", "grunt-boost-project-authored", "--grunt-boost-db", "0"};
    constexpr std::array<std::string_view, 4U> maximum{
        "--effect", "grunt-boost-project-authored", "--grunt-boost-db", "20"};
    constexpr std::array<std::string_view, 4U> below_minimum{
        "--effect", "grunt-boost-project-authored", "--grunt-boost-db", "-0.01"};
    constexpr std::array<std::string_view, 4U> above_maximum{
        "--effect", "grunt-boost-project-authored", "--grunt-boost-db", "20.01"};
    constexpr std::array<std::string_view, 4U> non_finite{
        "--effect", "grunt-boost-project-authored", "--grunt-boost-db", "nan"};
    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--grunt-boost-db", "6"};

    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(defaults, options, error) &&
                    options.selected_effect ==
                        WasapiLiveEffectId::grunt_boost_project_authored &&
                    options.grunt_boost.gain_db == 0.0F,
                "Windows Grunt Boost defaults to 0 dB")) {
        return false;
    }
    if (!expect(parse_wasapi_live_host_options(minimum, options, error) &&
                    options.grunt_boost.gain_db == 0.0F &&
                    parse_wasapi_live_host_options(maximum, options, error) &&
                    options.grunt_boost.gain_db == 20.0F,
                "Windows Grunt Boost accepts its inclusive 0..20 dB bounds")) {
        return false;
    }
    if (!expect(!parse_wasapi_live_host_options(below_minimum, options, error) &&
                    !parse_wasapi_live_host_options(above_maximum, options, error) &&
                    !parse_wasapi_live_host_options(non_finite, options, error) &&
                    !parse_wasapi_live_host_options(wrong_effect, options, error),
                "Windows Grunt Boost rejects out-of-range and mismatched options")) {
        return false;
    }

    WasapiLiveEffectProcessor wrong_processor(WasapiLiveEffectId::peak_limiter);
    GruntBoostParameters parameters{};
    parameters.gain_db = 12.0F;
    if (!expect(!wrong_processor.configure_grunt_boost(parameters),
                "reject Grunt Boost configuration for another Windows effect")) {
        return false;
    }
    WasapiLiveEffectProcessor invalid_processor(
        WasapiLiveEffectId::grunt_boost_project_authored);
    parameters.gain_db = 20.01F;
    if (!expect(!invalid_processor.configure_grunt_boost(parameters),
                "reject invalid Grunt Boost processor gain")) {
        return false;
    }

    parameters.gain_db = 12.0F;
    WasapiLiveEffectProcessor boosted(
        WasapiLiveEffectId::grunt_boost_project_authored);
    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::peak_limiter);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(boosted.supported() &&
                    boosted.configure_grunt_boost(parameters) &&
                    boosted.configure_runtime(runtime) &&
                    baseline.configure_runtime(runtime),
                "prepare the Grunt Boost Windows callback route")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> boosted_output{};
    std::array<float, 256U> baseline_output{};
    double boosted_energy = 0.0;
    double baseline_energy = 0.0;
    allocation_count.store(0U, std::memory_order_relaxed);
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 48U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(0.05 * std::sin(
                6.28318530717958647692 * 440.0 * absolute_frame /
                static_cast<double>(runtime.sample_rate_hz)));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &boosted, input.data(), 2U, boosted_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < boosted_output.size(); ++sample) {
            boosted_energy += static_cast<double>(boosted_output[sample]) *
                              static_cast<double>(boosted_output[sample]);
            baseline_energy += static_cast<double>(baseline_output[sample]) *
                               static_cast<double>(baseline_output[sample]);
        }
    }
    const auto allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(boosted_energy > baseline_energy * 3.0 &&
                      allocations_before == allocations_after &&
                      !boosted.callback_failed() && !baseline.callback_failed(),
                  "Grunt Boost is audible with zero WASAPI callback allocations");
}

bool test_fractal_pitch_balance_wasapi_path() {
    using tabletfx::FractalChromaticPitchParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr std::array<std::string_view, 4U> balance_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-balance-percent", "-65"};
    WasapiLiveHostOptions parsed;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(balance_args, parsed, error) &&
                    parsed.selected_effect ==
                        WasapiLiveEffectId::fractal_chromatic_pitch &&
                    parsed.fractal_chromatic_pitch.balance_percent == -65.0F,
                "parse Fractal Pitch Balance before Windows processing")) {
        return false;
    }

    constexpr std::array<std::string_view, 4U> block_level_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-block-level-db", "-6"};
    WasapiLiveHostOptions block_level_options;
    if (!expect(parse_wasapi_live_host_options(
                    block_level_args, block_level_options, error) &&
                    block_level_options.fractal_chromatic_pitch.block_level_db ==
                        -6.0F,
                "parse Fractal Pitch Block Level before Windows processing")) {
        return false;
    }

    FractalChromaticPitchParameters center_parameters;
    center_parameters.mix = 0.0F;
    auto left_parameters = center_parameters;
    left_parameters.balance_percent = -100.0F;
    auto right_parameters = center_parameters;
    right_parameters.balance_percent = 100.0F;
    auto block_level_parameters = block_level_options.fractal_chromatic_pitch;
    block_level_parameters.mix = 0.0F;
    WasapiLiveEffectProcessor center(
        WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
        center_parameters);
    WasapiLiveEffectProcessor left(
        WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
        left_parameters);
    WasapiLiveEffectProcessor right(
        WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
        right_parameters);
    WasapiLiveEffectProcessor block_level(
        WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
        block_level_parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(center.configure_runtime(runtime) &&
                    left.configure_runtime(runtime) &&
                    right.configure_runtime(runtime) &&
                    block_level.configure_runtime(runtime),
                "prepare Fractal Pitch Balance Windows callback profiles")) {
        return false;
    }
    std::array<float, 256U> input{};
    std::array<float, 256U> center_output{};
    std::array<float, 256U> left_output{};
    std::array<float, 256U> right_output{};
    std::array<float, 256U> block_level_output{};
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        input[frame * 2U] = 0.25F;
        input[frame * 2U + 1U] = -0.15F;
    }
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 64U; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &center, input.data(), 2U, center_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &left, input.data(), 2U, left_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &right, input.data(), 2U, right_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &block_level, input.data(), 2U, block_level_output.data(), 2U,
            128U);
    }
    const auto allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    bool endpoint_routing = true;
    bool block_level_gain = true;
    constexpr float kExpectedMinusSixDbGain = 0.5011872336F;
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        const auto offset = frame * 2U;
        endpoint_routing = endpoint_routing &&
            center_output[offset] == input[offset] &&
            center_output[offset + 1U] == input[offset + 1U] &&
            left_output[offset] == input[offset] &&
            left_output[offset + 1U] == 0.0F &&
            right_output[offset] == 0.0F &&
            right_output[offset + 1U] == input[offset + 1U];
        block_level_gain = block_level_gain &&
            std::abs(block_level_output[offset] -
                     input[offset] * kExpectedMinusSixDbGain) < 1.0e-5F &&
            std::abs(block_level_output[offset + 1U] -
                     input[offset + 1U] * kExpectedMinusSixDbGain) < 1.0e-5F;
    }
    return expect(endpoint_routing && block_level_gain &&
                      allocations_before == allocations_after &&
                      center.ready() && left.ready() && right.ready() &&
                      block_level.ready() &&
                      !center.callback_failed() && !left.callback_failed() &&
                      !right.callback_failed() &&
                      !block_level.callback_failed(),
                  "Windows Fractal Pitch Balance and Block Level control stereo output without callback allocations");
}

bool test_fractal_pitch_global_mix_wasapi_path() {
    using tabletfx::FractalChromaticPitchParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions global_mix_options;
    std::string option_error;
    constexpr std::array<std::string_view, 6U> global_mix_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-global-mix", "on",
        "--fractal-chromatic-global-mix-offset-pp", "20"};
    if (!expect(parse_wasapi_live_host_options(
                    global_mix_args, global_mix_options, option_error),
                "parse Pitch Global Mix before Windows callback setup")) {
        return false;
    }
    auto global_mix_parameters =
        global_mix_options.fractal_chromatic_pitch;
    global_mix_parameters.mix = 0.35F;
    auto explicit_mix_parameters = global_mix_parameters;
    explicit_mix_parameters.mix = 0.55F;
    explicit_mix_parameters.global_mix_enabled = false;
    explicit_mix_parameters.global_mix_offset_percentage_points = 0.0F;
    WasapiLiveEffectProcessor global_mix(
        global_mix_options.selected_effect, {}, {}, {}, {}, {},
        global_mix_parameters);
    WasapiLiveEffectProcessor explicit_mix(
        WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
        explicit_mix_parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(global_mix.configure_runtime(runtime) &&
                    explicit_mix.configure_runtime(runtime),
                "prepare equivalent Global Mix and direct Mix Windows processors")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> global_output{};
    std::array<float, 256U> explicit_output{};
    double difference_energy = 0.0;
    bool finite_output = true;
    const auto allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 256U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(0.2 * std::sin(
                6.28318530717958647692 * 220.0 * absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &global_mix, input.data(), 2U, global_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &explicit_mix, input.data(), 2U, explicit_output.data(), 2U, 128U);
        if (callback >= 32U) {
            for (std::size_t index = 0U; index < global_output.size(); ++index) {
                finite_output = finite_output &&
                    std::isfinite(global_output[index]) &&
                    std::isfinite(explicit_output[index]);
                const double difference =
                    static_cast<double>(global_output[index]) -
                    explicit_output[index];
                difference_energy += difference * difference;
            }
        }
    }
    const auto allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    return expect(finite_output && difference_energy < 1.0e-7 &&
                      allocations_before == allocations_after &&
                      global_mix.ready() && explicit_mix.ready() &&
                      !global_mix.callback_failed() &&
                      !explicit_mix.callback_failed(),
                  "Windows Pitch Global Mix reaches the shared effect and matches explicit Mix without allocations");
}

bool test_fractal_pitch_bypass_wasapi_path() {
    using tabletfx::FractalChromaticPitchBypassMode;
    using tabletfx::FractalChromaticPitchParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    WasapiLiveHostOptions mute_options;
    std::string error;
    constexpr std::array<std::string_view, 6U> mute_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-bypass-mode", "mute-fx-in",
        "--fractal-chromatic-pitch-bypassed", "on"};
    constexpr std::array<std::string_view, 4U> thru_args{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-bypass-mode", "thru"};
    constexpr std::array<std::string_view, 2U> bypass_without_effect{
        "--fractal-chromatic-pitch-bypassed", "on"};
    constexpr std::array<std::string_view, 4U> invalid_mode{
        "--effect", "fractal-chromatic-pitch",
        "--fractal-chromatic-bypass-mode", "mute-input"};
    if (!expect(parse_wasapi_live_host_options(mute_args, mute_options, error) &&
                    mute_options.fractal_chromatic_pitch.bypass_mode ==
                        FractalChromaticPitchBypassMode::MuteFxIn &&
                    mute_options.fractal_chromatic_pitch_bypassed &&
                    !parse_wasapi_live_host_options(
                        bypass_without_effect, mute_options, error) &&
                    error.find("require --effect fractal-chromatic-pitch") !=
                        std::string::npos &&
                    !parse_wasapi_live_host_options(invalid_mode, mute_options, error) &&
                    parse_wasapi_live_host_options(thru_args, mute_options, error) &&
                    mute_options.fractal_chromatic_pitch.bypass_mode ==
                        FractalChromaticPitchBypassMode::Thru &&
                    !mute_options.fractal_chromatic_pitch_bypassed,
                "parse Fractal Pitch THRU/MUTE FX IN modes and startup bypass in Windows CLI")) {
        return false;
    }

    FractalChromaticPitchParameters thru_parameters;
    thru_parameters.mix = 1.0F;
    thru_parameters.block_level_db = -12.0F;
    thru_parameters.balance_percent = 100.0F;
    thru_parameters.bypass_mode = FractalChromaticPitchBypassMode::Thru;
    FractalChromaticPitchParameters mute_parameters;
    mute_parameters.mix = 0.35F;
    mute_parameters.input_gain_db = 12.0F;
    mute_parameters.bypass_mode = FractalChromaticPitchBypassMode::MuteFxIn;
    WasapiLiveEffectProcessor thru(
        WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
        thru_parameters);
    WasapiLiveEffectProcessor mute(
        WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
        mute_parameters);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(thru.configure_fractal_chromatic_pitch_bypassed(true) &&
                    mute.configure_fractal_chromatic_pitch_bypassed(true) &&
                    thru.configure_runtime(runtime) &&
                    mute.configure_runtime(runtime),
                "prepare bypassed Fractal Pitch processors for Windows callback route")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> thru_output{};
    std::array<float, 256U> mute_output{};
    double thru_error_energy = 0.0;
    double mute_error_energy = 0.0;
    bool finite = true;
    const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 256U; ++callback) {
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const double absolute_frame =
                static_cast<double>(callback * 128U + frame);
            const float sample = static_cast<float>(0.1 * std::sin(
                6.28318530717958647692 * 220.0 * absolute_frame / 48000.0));
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }
        WasapiLiveEffectProcessor::process_callback(
            &thru, input.data(), 2U, thru_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &mute, input.data(), 2U, mute_output.data(), 2U, 128U);
        for (std::size_t index = 0U; index < input.size(); ++index) {
            finite = finite && std::isfinite(thru_output[index]) &&
                     std::isfinite(mute_output[index]);
            if (callback >= 32U) {
                const double thru_error =
                    static_cast<double>(thru_output[index]) - input[index];
                const double mute_error =
                    static_cast<double>(mute_output[index]) -
                    0.65 * input[index];
                thru_error_energy += thru_error * thru_error;
                mute_error_energy += mute_error * mute_error;
            }
        }
    }
    const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
    return expect(finite && thru_error_energy < 1.0e-8 &&
                      mute_error_energy < 1.0e-8 &&
                      allocations_before == allocations_after &&
                      thru.ready() && mute.ready() &&
                      !thru.callback_failed() && !mute.callback_failed(),
                  "Windows THRU is identity; MUTE FX IN preserves dry Mix, ignores pitch Input Gain, and allocates nothing");
}

bool test_rhythm_tap_bypass_continuity() {
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_host_options;

    constexpr std::array<std::string_view, 13U> args{
        "--effect", "rhythm-tap-delay",
        "--rhythm-tap-repeat-count", "1",
        "--rhythm-tap-time", "1", "10",
        "--rhythm-tap-feedback-percent", "0",
        "--rhythm-tap-mix", "50",
        "--rhythm-tap-bypass-mode", "mute-fx-in"};
    WasapiLiveHostOptions options;
    std::string error;
    if (!expect(parse_wasapi_live_host_options(args, options, error),
                "prepare the Rhythm Tap live bypass fixture")) {
        return false;
    }

    WasapiLiveEffectProcessor processor(
        options.selected_effect,
        {}, {}, {}, {}, {}, {}, {},
        {}, {}, {}, {}, {}, {}, {}, true, options.rhythm_tap_delay);
    constexpr WasapiRuntimeInfo runtime{8000U, 64U, 1U, 1U};
    if (!expect(!processor.set_rhythm_tap_delay_enabled(false) &&
                    processor.configure_runtime(runtime),
                "prepare the Rhythm Tap callback and gate live control until ready")) {
        return false;
    }

    std::array<float, 64U> input{};
    std::array<float, 64U> output{};
    input[0] = 0.2F;
    allocation_count.store(0U, std::memory_order_relaxed);
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 1U, output.data(), 1U, 64U);

    if (!expect(processor.set_rhythm_tap_delay_enabled(false),
                "queue a live Rhythm Tap bypass request")) {
        return false;
    }
    input.fill(0.25F);
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 1U, output.data(), 1U, 64U);
    if (!expect(std::fabs(output[0] - 0.25F) < 1.0e-4F &&
                    std::fabs(output[16]) > 0.2F,
                "Rhythm Tap bypass keeps dry audio immediate and preserves its tail")) {
        return false;
    }

    if (!expect(processor.set_rhythm_tap_delay_enabled(true),
                "queue a live Rhythm Tap re-enable request")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &processor, input.data(), 1U, output.data(), 1U, 64U);
    double reenabled_output_energy = 0.0;
    bool reenabled_output_finite = true;
    for (const float sample : output) {
        reenabled_output_energy += static_cast<double>(sample) * sample;
        reenabled_output_finite = reenabled_output_finite &&
                                  std::isfinite(sample);
    }
    return expect(reenabled_output_finite && reenabled_output_energy > 1.0e-2 &&
                      allocation_count.load(std::memory_order_relaxed) == 0U &&
                      !processor.callback_failed(),
                  "Rhythm Tap re-enable keeps the output continuous without allocation");
}

bool test_bass_attack_softener_windows_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;
    WasapiLiveEffectId id = WasapiLiveEffectId::peak_limiter;
    WasapiLiveHostOptions options;
    std::string error;
    constexpr std::array<std::string_view, 0U> defaults{};
    if (!expect(parse_wasapi_live_effect_id("bass-attack-softener", id) &&
                    wasapi_live_effect_id(id) == "bass-attack-softener" &&
                    parse_wasapi_live_host_options(defaults, options, error) &&
                    !options.bass_attack_softener_enabled &&
                    options.bass_attack_softener.sensitivity == 1.5F &&
                    options.bass_attack_softener.softening == 0.45F &&
                    options.bass_attack_softener.tone_hz == 4500.0F &&
                    options.bass_attack_softener.mix == 0.5F &&
                    options.bass_attack_softener.level_db == 0.0F &&
                    options.bass_attack_softener.smoothing_ms == 10.0F,
                "Bass Attack Softener ID and disabled defaults match native controls")) {
        return false;
    }
    constexpr std::array<std::string_view, 16U> minimum{
        "--effect", "bass-attack-softener",
        "--bass-attack-softener-enabled", "off",
        "--bass-attack-softener-sensitivity", "0.25",
        "--bass-attack-softener-softening", "0",
        "--bass-attack-softener-tone-hz", "800",
        "--bass-attack-softener-mix", "0",
        "--bass-attack-softener-level-db", "-24",
        "--bass-attack-softener-smoothing-ms", "0"};
    constexpr std::array<std::string_view, 16U> maximum{
        "--effect", "bass-attack-softener",
        "--bass-attack-softener-enabled", "on",
        "--bass-attack-softener-sensitivity", "4",
        "--bass-attack-softener-softening", "1",
        "--bass-attack-softener-tone-hz", "18000",
        "--bass-attack-softener-mix", "1",
        "--bass-attack-softener-level-db", "12",
        "--bass-attack-softener-smoothing-ms", "100"};
    WasapiLiveHostOptions low;
    WasapiLiveHostOptions high;
    if (!expect(parse_wasapi_live_host_options(minimum, low, error) &&
                    parse_wasapi_live_host_options(maximum, high, error) &&
                    !low.bass_attack_softener_enabled &&
                    high.bass_attack_softener_enabled &&
                    low.bass_attack_softener.sensitivity == 0.25F &&
                    low.bass_attack_softener.softening == 0.0F &&
                    low.bass_attack_softener.tone_hz == 800.0F &&
                    low.bass_attack_softener.mix == 0.0F &&
                    low.bass_attack_softener.level_db == -24.0F &&
                    low.bass_attack_softener.smoothing_ms == 0.0F &&
                    high.bass_attack_softener.sensitivity == 4.0F &&
                    high.bass_attack_softener.softening == 1.0F &&
                    high.bass_attack_softener.tone_hz == 18000.0F &&
                    high.bass_attack_softener.mix == 1.0F &&
                    high.bass_attack_softener.level_db == 12.0F &&
                    high.bass_attack_softener.smoothing_ms == 100.0F,
                "Windows host accepts all six inclusive Bass Attack Softener limits")) {
        return false;
    }
    constexpr std::array<std::array<std::string_view, 4U>, 6U> invalid{{
        {{"--effect", "bass-attack-softener", "--bass-attack-softener-sensitivity", "0.24"}},
        {{"--effect", "bass-attack-softener", "--bass-attack-softener-softening", "1.01"}},
        {{"--effect", "bass-attack-softener", "--bass-attack-softener-tone-hz", "18000.1"}},
        {{"--effect", "bass-attack-softener", "--bass-attack-softener-mix", "-0.01"}},
        {{"--effect", "bass-attack-softener", "--bass-attack-softener-level-db", "12.01"}},
        {{"--effect", "bass-attack-softener", "--bass-attack-softener-smoothing-ms", "100.1"}},
    }};
    for (const auto& args : invalid) {
        if (parse_wasapi_live_host_options(args, high, error)) {
            return expect(false, "reject each out-of-range Bass Attack Softener control");
        }
    }
    constexpr std::array<std::string_view, 4U> non_finite{
        "--effect", "bass-attack-softener", "--bass-attack-softener-mix", "nan"};
    constexpr std::array<std::string_view, 4U> invalid_toggle{
        "--effect", "bass-attack-softener", "--bass-attack-softener-enabled", "maybe"};
    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--bass-attack-softener-mix", "0.5"};
    constexpr std::array<std::string_view, 3U> missing_value{
        "--effect", "bass-attack-softener",
        "--bass-attack-softener-mix"};
    return expect(!parse_wasapi_live_host_options(non_finite, high, error) &&
                      !parse_wasapi_live_host_options(invalid_toggle, high, error) &&
                      !parse_wasapi_live_host_options(wrong_effect, high, error) &&
                      !parse_wasapi_live_host_options(missing_value, high, error),
                  "reject non-finite values, invalid toggles, wrong effect, and missing values");
}

bool test_bass_attack_softener_windows_route_with_local_di() {
    using tabletfx::BassAttackSoftener;
    using tabletfx::BassAttackSoftenerParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    std::vector<float> guitar_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(guitar_samples, fixture_found) ||
        !fixture_found || guitar_samples.size() < 256U) {
        return expect(false,
                      "load the existing local Guitar-TECHS stereo DI fixture for the WASAPI route");
    }

    BassAttackSoftenerParameters parameters;
    parameters.sensitivity = 4.0F;
    parameters.softening = 1.0F;
    parameters.tone_hz = 18000.0F;
    parameters.mix = 1.0F;
    parameters.level_db = 0.0F;
    parameters.smoothing_ms = 0.0F;
    WasapiLiveEffectProcessor wrong_route(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor low_rate(
        WasapiLiveEffectId::bass_attack_softener);
    auto rate_limited = parameters;
    rate_limited.tone_hz = 4000.0F;
    constexpr WasapiRuntimeInfo low_runtime{8000U, 64U, 1U, 1U};
    if (!expect(!wrong_route.configure_bass_attack_softener(parameters) &&
                    low_rate.configure_bass_attack_softener(rate_limited) &&
                    !low_rate.configure_runtime(low_runtime),
                "reject effect configuration on another route and Tone above the active sample-rate ceiling")) {
        return false;
    }

    WasapiLiveEffectProcessor processor(
        WasapiLiveEffectId::bass_attack_softener);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(!processor.set_bass_attack_softener_enabled(true) &&
                    processor.configure_bass_attack_softener(parameters) &&
                    processor.configure_runtime(runtime) &&
                    processor.ready() &&
                    processor.bass_attack_softener_memory_bytes() ==
                        sizeof(BassAttackSoftener) &&
                    processor.bass_attack_softener_fixed_latency_frames() == 0U,
                "prepare disabled effect state with bounded memory and zero added latency")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    bool bypass_identity = true;
    for (std::size_t offset = 0U;
         offset + input.size() <= guitar_samples.size();
         offset += input.size()) {
        std::copy_n(guitar_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            bypass_identity = bypass_identity && output[sample] == input[sample];
        }
    }
    if (!expect(bypass_identity && !processor.callback_failed(),
                "default-off live route preserves local guitar DI exactly")) {
        return false;
    }

    std::array<float, 256U> continuity_input{};
    double loudest_energy = 0.0;
    for (std::size_t offset = 0U;
         offset + continuity_input.size() <= guitar_samples.size();
         offset += continuity_input.size()) {
        double energy = 0.0;
        for (std::size_t sample = 0U; sample < continuity_input.size(); ++sample) {
            const double value = guitar_samples[offset + sample];
            energy += value * value;
        }
        if (energy > loudest_energy) {
            loudest_energy = energy;
            std::copy_n(guitar_samples.begin() +
                            static_cast<std::ptrdiff_t>(offset),
                        continuity_input.size(), continuity_input.begin());
        }
    }
    const double input_rms = std::sqrt(
        loudest_energy / static_cast<double>(continuity_input.size()));
    if (!expect(input_rms > 1.0e-4,
                "local guitar DI has an audible block for transition checks")) {
        return false;
    }

    bool finite_output = true;
    double changed_energy = 0.0;
    auto process_continuity_block = [&]() {
        std::copy(continuity_input.begin(), continuity_input.end(), input.begin());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        double energy = 0.0;
        for (const float sample : output) {
            finite_output = finite_output && std::isfinite(sample);
            energy += static_cast<double>(sample) * sample;
        }
        return energy;
    };
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(processor.set_bass_attack_softener_enabled(true),
                "queue live effect enable after preparation")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < 4U; ++callback) {
        if (process_continuity_block() <= input_rms * input_rms * 2.56) {
            return expect(false, "enable transition has no silent callback block");
        }
    }
    for (std::size_t offset = 0U;
         offset + input.size() <= guitar_samples.size();
         offset += input.size()) {
        std::copy_n(guitar_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < output.size(); ++sample) {
            finite_output = finite_output && std::isfinite(output[sample]);
            const double difference =
                static_cast<double>(output[sample]) - input[sample];
            changed_energy += difference * difference;
        }
    }

    if (!expect(processor.set_bass_attack_softener_enabled(false),
                "queue live effect bypass")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < 4U; ++callback) {
        if (process_continuity_block() <= input_rms * input_rms * 2.56) {
            return expect(false, "bypass transition has no silent callback block");
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(finite_output && changed_energy > 1.0e-8 &&
                    allocations_before == allocations_after &&
                    !processor.callback_failed(),
                "finite local-DI processing is audible and callback allocation-free")) {
        return false;
    }

    if (!processor.set_bass_attack_softener_enabled(true)) return false;
    for (std::size_t callback = 0U; callback < 4U; ++callback) {
        (void)process_continuity_block();
    }
    const auto started = std::chrono::steady_clock::now();
    for (std::size_t callback = 0U; callback < 256U; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, continuity_input.data(), 2U,
            output.data(), 2U, 128U);
    }
    const double mean_callback_us =
        std::chrono::duration<double, std::micro>(
            std::chrono::steady_clock::now() - started).count() / 256.0;
    constexpr double callback_budget_us = 128.0 * 1000000.0 / 48000.0;
    std::printf(
        "WASAPI_BASS_ATTACK_SOFTENER_PERF block_frames=128 state_bytes=%zu fixed_latency_frames=0 mean_callback_us=%.3f callback_budget_percent=%.5f\n",
        processor.bass_attack_softener_memory_bytes(), mean_callback_us,
        100.0 * mean_callback_us / callback_budget_us);
    return expect(!processor.callback_failed(),
                  "live Bass Attack Softener callback remains healthy after timing");
}

bool test_pick_burst_windows_option_parser() {
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;
    using tabletfx::audio::wasapi_live_effect_id;

    WasapiLiveEffectId id = WasapiLiveEffectId::peak_limiter;
    WasapiLiveHostOptions defaults;
    std::string error;
    constexpr std::array<std::string_view, 0U> no_arguments{};
    if (!expect(parse_wasapi_live_effect_id("pick-burst", id) &&
                    wasapi_live_effect_id(id) == "pick-burst" &&
                    parse_wasapi_live_host_options(
                        no_arguments, defaults, error) &&
                    !defaults.pick_burst_enabled &&
                    defaults.pick_burst.threshold_db == -24.0F &&
                    defaults.pick_burst.decay_ms == 260.0F &&
                    defaults.pick_burst.power == 0.35F &&
                    defaults.pick_burst.tone_hz == 3000.0F &&
                    defaults.pick_burst.mix == 0.2F &&
                    defaults.pick_burst.level_db == -6.0F,
                "Pick Burst stable ID and disabled defaults match effect controls")) {
        return false;
    }

    constexpr std::array<std::string_view, 16U> minimum{
        "--effect", "pick-burst", "--pick-burst-enabled", "off",
        "--pick-burst-threshold-db", "-48", "--pick-burst-decay-ms", "80",
        "--pick-burst-power", "0", "--pick-burst-tone-hz", "300",
        "--pick-burst-mix", "0", "--pick-burst-level-db", "-24"};
    constexpr std::array<std::string_view, 16U> maximum{
        "--effect", "pick-burst", "--pick-burst-enabled", "on",
        "--pick-burst-threshold-db", "-6", "--pick-burst-decay-ms", "1200",
        "--pick-burst-power", "1", "--pick-burst-tone-hz", "12000",
        "--pick-burst-mix", "1", "--pick-burst-level-db", "12"};
    WasapiLiveHostOptions low;
    WasapiLiveHostOptions high;
    if (!expect(parse_wasapi_live_host_options(minimum, low, error) &&
                    parse_wasapi_live_host_options(maximum, high, error) &&
                    !low.pick_burst_enabled && high.pick_burst_enabled &&
                    low.pick_burst.threshold_db == -48.0F &&
                    low.pick_burst.decay_ms == 80.0F &&
                    low.pick_burst.power == 0.0F &&
                    low.pick_burst.tone_hz == 300.0F &&
                    low.pick_burst.mix == 0.0F &&
                    low.pick_burst.level_db == -24.0F &&
                    high.pick_burst.threshold_db == -6.0F &&
                    high.pick_burst.decay_ms == 1200.0F &&
                    high.pick_burst.power == 1.0F &&
                    high.pick_burst.tone_hz == 12000.0F &&
                    high.pick_burst.mix == 1.0F &&
                    high.pick_burst.level_db == 12.0F,
                "Windows host accepts all six inclusive Pick Burst bounds")) {
        return false;
    }

    constexpr std::array<std::array<std::string_view, 4U>, 6U> invalid{{
        {{"--effect", "pick-burst", "--pick-burst-threshold-db", "-48.1"}},
        {{"--effect", "pick-burst", "--pick-burst-decay-ms", "79.9"}},
        {{"--effect", "pick-burst", "--pick-burst-power", "1.01"}},
        {{"--effect", "pick-burst", "--pick-burst-tone-hz", "12000.1"}},
        {{"--effect", "pick-burst", "--pick-burst-mix", "-0.01"}},
        {{"--effect", "pick-burst", "--pick-burst-level-db", "12.1"}},
    }};
    for (const auto& arguments : invalid) {
        if (parse_wasapi_live_host_options(arguments, high, error)) {
            return expect(false,
                          "reject each out-of-range Pick Burst control");
        }
    }
    constexpr std::array<std::string_view, 4U> non_finite{
        "--effect", "pick-burst", "--pick-burst-mix", "nan"};
    constexpr std::array<std::string_view, 4U> invalid_toggle{
        "--effect", "pick-burst", "--pick-burst-enabled", "maybe"};
    constexpr std::array<std::string_view, 4U> wrong_effect{
        "--effect", "peak-limiter", "--pick-burst-power", "0.5"};
    constexpr std::array<std::string_view, 3U> missing_value{
        "--effect", "pick-burst", "--pick-burst-tone-hz"};
    return expect(!parse_wasapi_live_host_options(non_finite, high, error) &&
                      !parse_wasapi_live_host_options(invalid_toggle, high, error) &&
                      !parse_wasapi_live_host_options(wrong_effect, high, error) &&
                      !parse_wasapi_live_host_options(missing_value, high, error),
                  "reject non-finite, invalid enable, mismatched, and missing values");
}

bool test_pick_burst_windows_route_with_local_di() {
    using tabletfx::PickBurst;
    using tabletfx::PickBurstParameters;
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiRuntimeInfo;

    std::vector<float> guitar_samples;
    bool fixture_found = false;
    if (!load_guitar_techs_fixture(guitar_samples, fixture_found) ||
        !fixture_found || guitar_samples.size() < 256U) {
        return expect(false,
                      "load existing local Guitar-TECHS stereo DI for Pick Burst WASAPI test");
    }

    PickBurstParameters parameters;
    parameters.threshold_db = -48.0F;
    parameters.decay_ms = 1200.0F;
    parameters.power = 1.0F;
    parameters.tone_hz = 3000.0F;
    parameters.mix = 1.0F;
    parameters.level_db = 0.0F;

    WasapiLiveEffectProcessor wrong_route(WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor low_rate(WasapiLiveEffectId::pick_burst);
    PickBurstParameters too_high_tone = parameters;
    too_high_tone.tone_hz = 4000.0F;
    constexpr WasapiRuntimeInfo low_runtime{8000U, 64U, 1U, 1U};
    if (!expect(!wrong_route.configure_pick_burst(parameters) &&
                    low_rate.configure_pick_burst(too_high_tone) &&
                    !low_rate.configure_runtime(low_runtime),
                "reject wrong effect and tone above sample-rate ceiling")) {
        return false;
    }

    WasapiLiveEffectProcessor processor(WasapiLiveEffectId::pick_burst);
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    if (!expect(!processor.set_pick_burst_enabled(true) &&
                    processor.configure_pick_burst(parameters) &&
                    processor.configure_runtime(runtime) &&
                    processor.ready() &&
                    processor.pick_burst_memory_bytes() == sizeof(PickBurst) &&
                    processor.pick_burst_fixed_latency_frames() == 0U,
                "prepare default-bypassed Pick Burst with bounded state and zero algorithmic latency")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    bool bypass_identity = true;
    for (std::size_t offset = 0U;
         offset + input.size() <= guitar_samples.size();
         offset += input.size()) {
        std::copy_n(guitar_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < input.size(); ++sample) {
            bypass_identity = bypass_identity && output[sample] == input[sample];
        }
    }
    if (!expect(bypass_identity && !processor.callback_failed(),
                "default-off Pick Burst preserves prerecorded stereo DI exactly")) {
        return false;
    }

    std::array<float, 256U> continuity_input{};
    double loudest_energy = 0.0;
    for (std::size_t offset = 0U;
         offset + continuity_input.size() <= guitar_samples.size();
         offset += continuity_input.size()) {
        double energy = 0.0;
        for (std::size_t sample = 0U; sample < continuity_input.size(); ++sample) {
            const double value = guitar_samples[offset + sample];
            energy += value * value;
        }
        if (energy > loudest_energy) {
            loudest_energy = energy;
            std::copy_n(guitar_samples.begin() +
                            static_cast<std::ptrdiff_t>(offset),
                        continuity_input.size(), continuity_input.begin());
        }
    }
    const double input_rms = std::sqrt(
        loudest_energy / static_cast<double>(continuity_input.size()));
    if (!expect(input_rms > 1.0e-4,
                "local guitar DI contains an audible block for transition checks")) {
        return false;
    }

    bool finite_output = true;
    double changed_energy = 0.0;
    auto process_continuity_block = [&]() {
        std::copy(continuity_input.begin(), continuity_input.end(), input.begin());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        double energy = 0.0;
        for (const float sample : output) {
            finite_output = finite_output && std::isfinite(sample);
            energy += static_cast<double>(sample) * sample;
        }
        return energy;
    };
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(processor.set_pick_burst_enabled(true),
                "queue Pick Burst enable after runtime preparation")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < 4U; ++callback) {
        if (process_continuity_block() <= input_rms * input_rms * 2.56) {
            return expect(false, "Pick Burst enable transition has no silent block");
        }
    }
    for (std::size_t offset = 0U;
         offset + input.size() <= guitar_samples.size();
         offset += input.size()) {
        std::copy_n(guitar_samples.begin() +
                        static_cast<std::ptrdiff_t>(offset),
                    input.size(), input.begin());
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        for (std::size_t sample = 0U; sample < output.size(); ++sample) {
            finite_output = finite_output && std::isfinite(output[sample]);
            const double difference =
                static_cast<double>(output[sample]) - input[sample];
            changed_energy += difference * difference;
        }
    }
    if (!expect(processor.set_pick_burst_enabled(false),
                "queue Pick Burst bypass")) {
        return false;
    }
    for (std::size_t callback = 0U; callback < 4U; ++callback) {
        if (process_continuity_block() <= input_rms * input_rms * 2.56) {
            return expect(false, "Pick Burst bypass transition has no silent block");
        }
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    if (!expect(finite_output && changed_energy > 1.0e-8 &&
                    allocations_before == allocations_after &&
                    !processor.callback_failed(),
                "Pick Burst processes finite local DI audibly without callback allocations")) {
        return false;
    }

    if (!processor.set_pick_burst_enabled(true)) return false;
    for (std::size_t callback = 0U; callback < 4U; ++callback) {
        (void)process_continuity_block();
    }
    const auto started = std::chrono::steady_clock::now();
    for (std::size_t callback = 0U; callback < 256U; ++callback) {
        WasapiLiveEffectProcessor::process_callback(
            &processor, continuity_input.data(), 2U,
            output.data(), 2U, 128U);
    }
    const double mean_callback_us =
        std::chrono::duration<double, std::micro>(
            std::chrono::steady_clock::now() - started).count() / 256.0;
    constexpr double callback_budget_us = 128.0 * 1000000.0 / 48000.0;
    std::printf(
        "WASAPI_PICK_BURST_PERF block_frames=128 state_bytes=%zu fixed_latency_frames=0 mean_callback_us=%.3f callback_budget_percent=%.5f\n",
        processor.pick_burst_memory_bytes(), mean_callback_us,
        100.0 * mean_callback_us / callback_budget_us);
    return expect(!processor.callback_failed(),
                  "Pick Burst callback remains healthy after timing");
}

int main(int argc, char** argv) {
    if (argc == 2 && std::string_view(argv[1]) == "--pick-burst-only") {
        if (!test_pick_burst_windows_option_parser() ||
            !test_pick_burst_windows_route_with_local_di()) {
            return 1;
        }
        std::puts("PICK_BURST_WINDOWS_TEST_PASS");
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--bass-attack-softener-only") {
        if (!test_bass_attack_softener_windows_option_parser() ||
            !test_bass_attack_softener_windows_route_with_local_di()) {
            return 1;
        }
        std::puts("BASS_ATTACK_SOFTENER_WINDOWS_TEST_PASS");
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--shuffling-looper-only") {
        return test_shuffling_looper_windows_route() ? 0 : 1;
    }
    if (argc == 2 && std::string_view(argv[1]) == "--glooper-only") {
        return test_glooper_windows_route() ? 0 : 1;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--flanger-lfo-waveforms-only") {
        return test_fractal_flanger_lfo_waveforms_wasapi_path() ? 0 : 1;
    }
    if (argc == 2 && std::string_view(argv[1]) == "--grunt-boost-only") {
        return test_grunt_boost_wasapi_effect_id() &&
                       test_grunt_boost_wasapi_options_and_route()
                   ? 0
                   : 1;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--convolution-reverb-only") {
        if (!test_convolution_effect_id_parser()) return 1;
        return test_convolution_reverb_live_wasapi_route() ? 0 : 1;
    }
    if (argc == 2 && std::string_view(argv[1]) == "--block-mix-only") {
        if (!test_live_host_option_parser()) return 1;
        return test_block_mix_wasapi_route_and_performance() ? 0 : 1;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--poly-pitch-shifter-only") {
        return test_poly_pitch_shifter_wasapi_option_parser() &&
                       test_poly_pitch_shifter_wasapi_route_and_performance()
                   ? 0
                   : 1;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--switch-continuity-only") {
        if (!test_rhythm_tap_bypass_continuity() ||
            !test_poly_sustain_wasapi_option_parser()) {
            return 1;
        }
        return test_poly_sustain_wasapi_path_and_performance(false) ? 0 : 1;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--multi-delay-echo-drive-only") {
        if (!test_live_host_option_parser()) return 1;
        return test_multi_delay_live_callback() ? 0 : 1;
    }
    if (argc == 2 && std::string_view(argv[1]) == "--stereo-filter-only") {
        return test_stereo_filter_wasapi_option_parser() &&
                       test_stereo_filter_wasapi_route_and_performance() &&
                       test_stereo_filter_wasapi_lfo_quantize_parity()
                   ? 0
                   : 1;
    }
    using tabletfx::audio::WasapiLiveEffectId;
    using tabletfx::audio::WasapiLiveEffectProcessor;
    using tabletfx::audio::WasapiLiveHostOptions;
    using tabletfx::audio::WasapiRuntimeInfo;
    using tabletfx::audio::parse_wasapi_live_effect_id;
    using tabletfx::audio::parse_wasapi_live_host_options;

    if (!test_grunt_boost_wasapi_effect_id() ||
        !test_grunt_boost_wasapi_options_and_route()) return 1;

    if (argc == 2 && std::string_view(argv[1]) == "--phrase-looper-only") {
        if (!test_phrase_looper_windows_route()) return 1;
        if (!test_phrase_looper_simultaneous_windows_layers()) return 1;
        return test_phrase_looper_windows_double_and_cut_commands() ? 0 : 1;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--phrase-looper-double-only") {
        return test_phrase_looper_windows_double_and_cut_commands() ? 0 : 1;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--standard-delay-range-only") {
        if (!test_standard_delay_option_parser()) return 1;
        if (!test_standard_delay_sixteen_second_windows_configuration()) return 1;
        if (!test_standard_delay_stereo_wet_width_callback()) return 1;
        return 0;
    }
    if (argc == 2 && std::string_view(argv[1]) == "--compressor-sidechain-only") {
        if (!test_compressor_external_sidechain_option_parser()) return 1;
        if (!test_compressor_external_sidechain_wasapi_path()) return 1;
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--pedal-compressor-sidechain-only") {
        if (!test_pedal_compressor_sidechain_option_parser()) return 1;
        if (!test_pedal_compressor_external_sidechain_wasapi_path_and_performance()) return 1;
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--optical-compressor-sidechain-only") {
        if (!test_optical_compressor_sidechain_option_parser()) return 1;
        if (!test_optical_compressor_external_sidechain_wasapi_path_and_performance()) return 1;
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--fet-compressor-sidechain-only") {
        if (!test_fet_compressor_sidechain_option_parser()) return 1;
        if (!test_fet_compressor_external_sidechain_wasapi_path_and_performance()) return 1;
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--multiband-compressor-sidechain-only") {
        if (!test_multiband_compressor_sidechain_option_parser()) return 1;
        if (!test_multiband_compressor_external_sidechain_wasapi_path_and_performance()) return 1;
        if (!test_wasapi_multiband_peak_maximizer()) return 1;
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--fast-hard-gate-sidechain-only") {
        if (!test_fast_hard_gate_sidechain_option_parser()) return 1;
        if (!test_fast_hard_gate_external_sidechain_wasapi_path_and_performance()) return 1;
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--noise-gate-sidechain-only") {
        if (!test_noise_gate_sidechain_option_parser()) return 1;
        if (!test_noise_gate_external_sidechain_wasapi_path_and_performance()) return 1;
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--auto-swell-sidechain-only") {
        if (!test_auto_swell_sidechain_option_parser()) return 1;
        if (!test_auto_swell_external_sidechain_wasapi_path_and_performance()) return 1;
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--gate-expander-sidechain-only") {
        if (!test_gate_expander_sidechain_option_parser()) return 1;
        if (!test_gate_expander_external_sidechain_wasapi_path_and_performance()) return 1;
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--fractal-diatonic-guide-only") {
        if (!test_fractal_diatonic_guide_option_parser()) return 1;
        if (!test_fractal_diatonic_external_guide_wasapi_path()) return 1;
        return 0;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--fractal-pitch-balance-only") {
        return test_fractal_pitch_balance_wasapi_path() ? 0 : 1;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--fractal-pitch-global-mix-only") {
        return test_fractal_pitch_global_mix_wasapi_path() ? 0 : 1;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--fractal-pitch-bypass-only") {
        return test_fractal_pitch_bypass_wasapi_path() ? 0 : 1;
    }
    if (argc == 2 &&
        std::string_view(argv[1]) == "--fractal-pitch-global-mix-parser-only") {
        return test_live_host_option_parser() ? 0 : 1;
    }
    using tabletfx::audio::wasapi_live_effect_id;

    if (!test_live_host_option_parser()) return 1;
    if (!test_bass_attack_softener_windows_option_parser()) return 1;
    if (!test_bass_attack_softener_windows_route_with_local_di()) return 1;
    if (!test_fractal_pitch_global_mix_wasapi_path()) return 1;
    if (!test_fractal_pitch_bypass_wasapi_path()) return 1;
    if (!test_block_mix_wasapi_route_and_performance()) return 1;
    if (!test_manual_thru_zero_lfo1_wasapi_path()) return 1;
    if (!test_fractal_flanger_lfo_waveforms_wasapi_path()) return 1;
    if (!test_stereo_harmonic_tremolo_option_parser()) return 1;
    if (!test_stereo_harmonic_tremolo_wasapi_path()) return 1;
    if (!test_mice_distortion_option_parser()) return 1;
    if (!test_mice_distortion_wasapi_path()) return 1;
    if (!test_barber_pole_phaser_option_parser()) return 1;
    if (!test_barber_pole_phaser_wasapi_path()) return 1;
    if (!test_xr1_wow_flutter_option_parser()) return 1;
    if (!test_xr1_wow_flutter_wasapi_path()) return 1;
    if (!test_tesselator_wasapi_option_parser()) return 1;
    if (!test_tesselator_wasapi_path_and_performance()) return 1;
    if (!test_poly_sustain_wasapi_option_parser()) return 1;
    if (!test_poly_sustain_wasapi_path_and_performance()) return 1;
    if (!test_prime_bbd_wasapi_option_parser()) return 1;
    if (!test_prime_bbd_wasapi_path_and_performance()) return 1;
    if (!test_studio_pan_delay_wasapi_option_parser()) return 1;
    if (!test_studio_pan_delay_wasapi_path_and_performance()) return 1;
    if (!test_stadium_feedbacker_option_parser()) return 1;
    if (!test_stadium_feedbacker_controls()) return 1;
    if (!test_stadium_feedbacker_wasapi_path()) return 1;
    if (!test_tube_bias_tremolo_option_parser()) return 1;
    if (!test_tube_bias_tremolo_wasapi_path()) return 1;
    if (!test_pitch_sequence_option_parser()) return 1;
    if (!test_pitch_sequence_wasapi_path()) return 1;
    if (!test_formant_filter_wasapi_option_parser()) return 1;
    if (!test_formant_filter_wasapi_path()) return 1;
    if (!test_stereo_filter_wasapi_option_parser()) return 1;
    if (!test_stereo_filter_wasapi_route_and_performance()) return 1;
    if (!test_stereo_filter_wasapi_lfo_quantize_parity()) return 1;
    if (!test_compressor_external_sidechain_option_parser()) return 1;
    if (!test_compressor_external_sidechain_wasapi_path()) return 1;
    if (!test_pedal_compressor_sidechain_option_parser()) return 1;
    if (!test_pedal_compressor_external_sidechain_wasapi_path_and_performance()) return 1;
    if (!test_optical_compressor_sidechain_option_parser()) return 1;
    if (!test_optical_compressor_external_sidechain_wasapi_path_and_performance()) return 1;
    if (!test_fet_compressor_sidechain_option_parser()) return 1;
    if (!test_fet_compressor_external_sidechain_wasapi_path_and_performance()) return 1;
    if (!test_multiband_compressor_sidechain_option_parser()) return 1;
    if (!test_multiband_compressor_external_sidechain_wasapi_path_and_performance()) return 1;
    if (!test_wasapi_multiband_peak_maximizer()) return 1;
    if (!test_gate_expander_sidechain_option_parser()) return 1;
    if (!test_gate_expander_external_sidechain_wasapi_path_and_performance()) return 1;
    if (!test_auto_swell_sidechain_option_parser()) return 1;
    if (!test_auto_swell_external_sidechain_wasapi_path_and_performance()) return 1;
    if (!test_fast_hard_gate_sidechain_option_parser()) return 1;
    if (!test_fast_hard_gate_external_sidechain_wasapi_path_and_performance()) return 1;
    if (!test_fractal_diatonic_guide_option_parser()) return 1;
    if (!test_fractal_diatonic_external_guide_wasapi_path()) return 1;
    if (!test_step_tremolo_option_parser()) return 1;
    if (!test_step_tremolo_wasapi_path()) return 1;
    if (!test_standard_delay_option_parser()) return 1;
    if (!test_standard_delay_sixteen_second_windows_configuration()) return 1;
    if (!test_standard_delay_stereo_wet_width_callback()) return 1;
    if (!test_standard_delay_repeat_filter_callback()) return 1;
    if (!test_tap_tempo_estimator()) return 1;
    if (!test_standard_delay_live_tap_tempo()) return 1;

    WasapiLiveEffectId selected = WasapiLiveEffectId::clean_boost;
    if (!expect(parse_wasapi_live_effect_id("peak-limiter", selected) &&
                    selected == WasapiLiveEffectId::peak_limiter,
                "stable peak-limiter ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("step-tremolo", selected) &&
                    wasapi_live_effect_id(selected) == "step-tremolo",
                "stable Windows Step Tremolo ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("stereo-harmonic-tremolo", selected) &&
                    wasapi_live_effect_id(selected) == "stereo-harmonic-tremolo",
                "stable Windows Stereo Harmonic Tremolo ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("mice-distortion", selected) &&
                    wasapi_live_effect_id(selected) == "mice-distortion",
                "stable Windows Mice Distortion ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id(
                    "tone-master-tube-bias-tremolo", selected) &&
                    wasapi_live_effect_id(selected) ==
                        "tone-master-tube-bias-tremolo",
                "stable Windows Tone Master Tube Bias Tremolo ID")) return 1;
    constexpr std::array<std::pair<std::string_view, WasapiLiveEffectId>, 5U>
        compressor_effects{{
            {"pedal-compressor", WasapiLiveEffectId::pedal_compressor},
            {"compressor", WasapiLiveEffectId::compressor},
            {"optical-compressor", WasapiLiveEffectId::optical_compressor},
            {"fet-compressor", WasapiLiveEffectId::fet_compressor},
            {"multiband-compressor", WasapiLiveEffectId::multiband_compressor},
        }};
    for (const auto& [name, expected] : compressor_effects) {
        if (!expect(parse_wasapi_live_effect_id(name, selected) &&
                        selected == expected &&
                        wasapi_live_effect_id(selected) == name,
                    "stable Windows compressor effect ID")) return 1;
    }
    if (!expect(parse_wasapi_live_effect_id("clean-boost", selected) &&
                    wasapi_live_effect_id(selected) == "clean-boost",
                "stable clean-boost ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("audio-driven-synth", selected) &&
                    selected == WasapiLiveEffectId::audio_driven_synth &&
                    wasapi_live_effect_id(selected) == "audio-driven-synth",
                "stable Audio-Driven Synth ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("prime-drum-machine", selected) &&
                    selected == WasapiLiveEffectId::prime_drum_machine &&
                    wasapi_live_effect_id(selected) == "prime-drum-machine",
                "stable Prime-inspired Drum Machine ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id(
                    "prime-drum-machine-count-in", selected) &&
                    selected == WasapiLiveEffectId::prime_drum_machine_count_in &&
                    wasapi_live_effect_id(selected) == "prime-drum-machine-count-in",
                "stable Drum Machine Count-In ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("mono-guitar-synth", selected) &&
                    selected == WasapiLiveEffectId::mono_guitar_synth &&
                    wasapi_live_effect_id(selected) == "mono-guitar-synth",
                "stable mono guitar synth ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("guitar-graphic-eq", selected) &&
                    selected == WasapiLiveEffectId::guitar_graphic_eq &&
                    wasapi_live_effect_id(selected) == "guitar-graphic-eq",
                "stable Guitar Graphic EQ ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("greer-lightspeed", selected) &&
                    selected == WasapiLiveEffectId::greer_lightspeed &&
                    wasapi_live_effect_id(selected) == "greer-lightspeed",
                "stable Greer Lightspeed project-authored ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("gate-expander", selected) &&
                    selected == WasapiLiveEffectId::gate_expander &&
                    wasapi_live_effect_id(selected) == "gate-expander",
                "stable Gate/Expander project-authored ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("adaptive-noise-reducer", selected) &&
                    selected == WasapiLiveEffectId::adaptive_noise_reducer &&
                    wasapi_live_effect_id(selected) == "adaptive-noise-reducer",
                "stable Adaptive Mains Hum Reducer project-authored ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("fractal-chromatic-pitch", selected) &&
                    selected == WasapiLiveEffectId::fractal_chromatic_pitch &&
                    wasapi_live_effect_id(selected) == "fractal-chromatic-pitch",
                "stable Fractal Chromatic Pitch project-authored ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("five-band-parametric-eq", selected) &&
                    selected == WasapiLiveEffectId::five_band_parametric_eq &&
                    wasapi_live_effect_id(selected) == "five-band-parametric-eq",
                "stable project-authored Five-band Parametric EQ ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("manual-thru-zero-flanger", selected) &&
                    selected == WasapiLiveEffectId::manual_thru_zero_flanger &&
                    wasapi_live_effect_id(selected) == "manual-thru-zero-flanger",
                "stable project-authored Fractal through-zero flanger ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("plate-reverb", selected) &&
                    selected == WasapiLiveEffectId::plate_reverb &&
                    wasapi_live_effect_id(selected) == "plate-reverb",
                "stable project-authored Plate Reverb ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("four-band-resonator", selected) &&
                    selected == WasapiLiveEffectId::four_band_resonator &&
                    wasapi_live_effect_id(selected) == "four-band-resonator",
                "stable project-authored Four-band Resonator ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("multi-delay", selected) &&
                    selected == WasapiLiveEffectId::multi_delay &&
                    wasapi_live_effect_id(selected) == "multi-delay",
                "stable project-authored Multi-Delay ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("room-reverb", selected) &&
                    selected == WasapiLiveEffectId::room_reverb &&
                    wasapi_live_effect_id(selected) == "room-reverb",
                "stable project-authored Room Reverb ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("hall-reverb", selected) &&
                    selected == WasapiLiveEffectId::hall_reverb &&
                    wasapi_live_effect_id(selected) == "hall-reverb",
                "stable project-authored Hall Reverb ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("spring-reverb", selected) &&
                    selected == WasapiLiveEffectId::spring_reverb &&
                    wasapi_live_effect_id(selected) == "spring-reverb",
                "stable project-authored Spring Reverb ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("plex-delay", selected) &&
                    selected == WasapiLiveEffectId::plex_delay &&
                    wasapi_live_effect_id(selected) == "plex-delay",
                "stable project-authored Plex Delay ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("rhythm-tap-delay", selected) &&
                    selected == WasapiLiveEffectId::rhythm_tap_delay &&
                    wasapi_live_effect_id(selected) == "rhythm-tap-delay",
                "stable project-authored Rhythm Tap Delay ID")) return 1;
    if (!expect(parse_wasapi_live_effect_id("chorus", selected) &&
                    selected == WasapiLiveEffectId::chorus &&
                    wasapi_live_effect_id(selected) == "chorus",
                "stable project-authored Chorus ID")) return 1;
    if (!expect(!parse_wasapi_live_effect_id("unknown-effect", selected),
                "reject unknown effect ID")) return 1;

    {
        constexpr std::array<std::string_view, 4U> chorus_none_args{
            "--effect", "chorus", "--chorus-phase-reverse", "none"};
        constexpr std::array<std::string_view, 4U> chorus_left_args{
            "--effect", "chorus", "--chorus-phase-reverse", "left"};
        constexpr std::array<std::string_view, 4U> chorus_right_args{
            "--effect", "chorus", "--chorus-phase-reverse", "right"};
        constexpr std::array<std::string_view, 4U> chorus_both_args{
            "--effect", "chorus", "--chorus-phase-reverse", "both"};
        constexpr std::array<std::string_view, 4U> chorus_invalid_args{
            "--effect", "chorus", "--chorus-phase-reverse", "stereo"};
        constexpr std::array<std::string_view, 4U> chorus_wrong_effect_args{
            "--effect", "peak-limiter", "--chorus-phase-reverse", "left"};
        WasapiLiveHostOptions chorus_options;
        std::string chorus_error;
        if (!expect(parse_wasapi_live_host_options(
                        chorus_none_args, chorus_options, chorus_error) &&
                        chorus_options.chorus.phase_reverse ==
                            tabletfx::ChorusPhaseReverse::None &&
                        parse_wasapi_live_host_options(
                            chorus_left_args, chorus_options, chorus_error) &&
                        chorus_options.selected_effect == WasapiLiveEffectId::chorus &&
                        chorus_options.chorus.phase_reverse ==
                            tabletfx::ChorusPhaseReverse::Left &&
                        parse_wasapi_live_host_options(
                            chorus_right_args, chorus_options, chorus_error) &&
                        chorus_options.chorus.phase_reverse ==
                            tabletfx::ChorusPhaseReverse::Right &&
                        parse_wasapi_live_host_options(
                            chorus_both_args, chorus_options, chorus_error) &&
                        chorus_options.chorus.phase_reverse ==
                            tabletfx::ChorusPhaseReverse::Both &&
                        !parse_wasapi_live_host_options(
                            chorus_invalid_args, chorus_options, chorus_error) &&
                        !parse_wasapi_live_host_options(
                            chorus_wrong_effect_args, chorus_options, chorus_error),
                    "parse Windows Chorus Phase Reverse modes and reject invalid use")) return 1;
    }

    {
        constexpr std::array<std::string_view, 4U> chorus_phase_zero_args{
            "--effect", "chorus", "--chorus-lfo-phase-degrees", "0"};
        constexpr std::array<std::string_view, 4U> chorus_phase_mid_args{
            "--effect", "chorus", "--chorus-lfo-phase-degrees", "90"};
        constexpr std::array<std::string_view, 4U> chorus_phase_max_args{
            "--effect", "chorus", "--chorus-lfo-phase-degrees", "180"};
        constexpr std::array<std::string_view, 4U> chorus_phase_invalid_args{
            "--effect", "chorus", "--chorus-lfo-phase-degrees", "181"};
        constexpr std::array<std::string_view, 4U> chorus_phase_nan_args{
            "--effect", "chorus", "--chorus-lfo-phase-degrees", "nan"};
        constexpr std::array<std::string_view, 4U> chorus_phase_wrong_effect_args{
            "--effect", "peak-limiter", "--chorus-lfo-phase-degrees", "90"};
        WasapiLiveHostOptions options;
        std::string error;
        if (!expect(parse_wasapi_live_host_options(
                        chorus_phase_zero_args, options, error) &&
                        options.chorus.lfo_phase_degrees == 0.0F &&
                        parse_wasapi_live_host_options(
                            chorus_phase_mid_args, options, error) &&
                        options.chorus.lfo_phase_degrees == 90.0F &&
                        parse_wasapi_live_host_options(
                            chorus_phase_max_args, options, error) &&
                        options.chorus.lfo_phase_degrees == 180.0F &&
                        !parse_wasapi_live_host_options(
                            chorus_phase_invalid_args, options, error) &&
                        !parse_wasapi_live_host_options(
                            chorus_phase_nan_args, options, error) &&
                        !parse_wasapi_live_host_options(
                            chorus_phase_wrong_effect_args, options, error),
                    "parse bounded Windows Chorus LFO phase and reject invalid use")) return 1;
    }

    {
        WasapiLiveHostOptions opposite_options;
        WasapiLiveHostOptions aligned_options;
        std::string error;
        constexpr std::array<std::string_view, 2U> default_args{
            "--effect", "chorus"};
        constexpr std::array<std::string_view, 4U> aligned_args{
            "--effect", "chorus", "--chorus-lfo-phase-degrees", "0"};
        if (!expect(parse_wasapi_live_host_options(default_args,
                                                   opposite_options, error) &&
                        parse_wasapi_live_host_options(aligned_args,
                                                       aligned_options, error),
                    "prepare default and aligned Windows Chorus LFO phases")) return 1;
        WasapiLiveEffectProcessor opposite_processor(
            opposite_options.selected_effect,
            {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, true,
            {}, opposite_options.chorus);
        WasapiLiveEffectProcessor aligned_processor(
            aligned_options.selected_effect,
            {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, true,
            {}, aligned_options.chorus);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(opposite_processor.configure_runtime(runtime) &&
                        aligned_processor.configure_runtime(runtime),
                    "prepare Windows Chorus phase processors")) return 1;
        std::array<float, 256U> input{};
        std::array<float, 256U> opposite_output{};
        std::array<float, 256U> aligned_output{};
        double opposite_side_energy = 0.0;
        double aligned_side_energy = 0.0;
        allocation_count.store(0U, std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 24U; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                const float sample = static_cast<float>(0.1 * std::sin(
                    6.28318530717958647692 * 220.0 * absolute_frame / 48000.0));
                input[frame * 2U] = sample;
                input[frame * 2U + 1U] = sample;
            }
            WasapiLiveEffectProcessor::process_callback(
                &opposite_processor, input.data(), 2U, opposite_output.data(), 2U,
                128U);
            WasapiLiveEffectProcessor::process_callback(
                &aligned_processor, input.data(), 2U, aligned_output.data(), 2U,
                128U);
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double opposite_side =
                    static_cast<double>(opposite_output[frame * 2U]) -
                    opposite_output[frame * 2U + 1U];
                const double aligned_side =
                    static_cast<double>(aligned_output[frame * 2U]) -
                    aligned_output[frame * 2U + 1U];
                opposite_side_energy += opposite_side * opposite_side;
                aligned_side_energy += aligned_side * aligned_side;
            }
        }
        if (!expect(opposite_side_energy > 1.0e-8 &&
                        aligned_side_energy < 1.0e-16 &&
                        allocation_count.load(std::memory_order_relaxed) == 0U &&
                        !opposite_processor.callback_failed() &&
                        !aligned_processor.callback_failed(),
                    "Windows Chorus LFO phase changes stereo motion without callback allocation")) return 1;
    }

    {
        WasapiLiveHostOptions none_options;
        WasapiLiveHostOptions left_options;
        std::string error;
        constexpr std::array<std::string_view, 2U> none_args{
            "--effect", "chorus"};
        constexpr std::array<std::string_view, 4U> left_args{
            "--effect", "chorus", "--chorus-phase-reverse", "left"};
        if (!expect(parse_wasapi_live_host_options(none_args, none_options, error) &&
                        parse_wasapi_live_host_options(left_args, left_options, error),
                    "prepare default and Left Phase Reverse Windows configurations")) return 1;
        WasapiLiveEffectProcessor none_processor(
            none_options.selected_effect,
            {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, true,
            {}, none_options.chorus);
        WasapiLiveEffectProcessor left_processor(
            left_options.selected_effect,
            {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, true,
            {}, left_options.chorus);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(none_processor.supported() && left_processor.supported() &&
                        none_processor.configure_runtime(runtime) &&
                        left_processor.configure_runtime(runtime),
                    "prepare Windows live Chorus processors")) return 1;
        std::array<float, 256U> input{};
        std::array<float, 256U> none_output{};
        std::array<float, 256U> left_output{};
        double left_difference_energy = 0.0;
        double right_difference_energy = 0.0;
        const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 48U; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                input[frame * 2U] = static_cast<float>(0.1 * std::sin(
                    6.28318530717958647692 * 220.0 * absolute_frame / 48000.0));
                input[frame * 2U + 1U] = static_cast<float>(0.07 * std::sin(
                    6.28318530717958647692 * 331.0 * absolute_frame / 48000.0));
            }
            WasapiLiveEffectProcessor::process_callback(
                &none_processor, input.data(), 2U, none_output.data(), 2U, 128U);
            WasapiLiveEffectProcessor::process_callback(
                &left_processor, input.data(), 2U, left_output.data(), 2U, 128U);
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double left_difference =
                    static_cast<double>(left_output[frame * 2U]) -
                    none_output[frame * 2U];
                const double right_difference =
                    static_cast<double>(left_output[frame * 2U + 1U]) -
                    none_output[frame * 2U + 1U];
                left_difference_energy += left_difference * left_difference;
                right_difference_energy += right_difference * right_difference;
            }
        }
        if (!expect(left_difference_energy > 1.0e-4 &&
                        right_difference_energy < 1.0e-16 &&
                        allocations_before ==
                            allocation_count.load(std::memory_order_relaxed) &&
                        !none_processor.callback_failed() &&
                        !left_processor.callback_failed(),
                    "Windows Chorus Left phase affects only the selected wet channel without callback allocation")) return 1;
    }

    {
        constexpr std::array<std::string_view, 30U> rhythm_args{
            "--effect", "rhythm-tap-delay",
            "--rhythm-tap-repeat-count", "2",
            "--rhythm-tap-time", "1", "1",
            "--rhythm-tap-time", "2", "1",
            "--rhythm-tap-feedback-percent", "0",
            "--rhythm-tap-input-gain-db", "6.0206",
            "--rhythm-tap-mix", "50",
            "--rhythm-tap-global-mix", "on",
            "--rhythm-tap-global-mix-offset-pp", "50",
            "--rhythm-tap-bypass-mode", "mute-fx-in",
            "--rhythm-tap-balance-percent", "100",
            "--rhythm-tap-mono", "on",
            "--rhythm-tap-quantize", "free",
            "--rhythm-tap-tempo-bpm", "120"};
        WasapiLiveHostOptions rhythm_options;
        std::string rhythm_error;
        if (!expect(parse_wasapi_live_host_options(
                        rhythm_args, rhythm_options, rhythm_error),
                    "parse Windows Rhythm Tap callback configuration") ||
            !expect(rhythm_options.rhythm_tap_delay.bypass_mode ==
                        tabletfx::RhythmTapBypassMode::mute_fx_in,
                    "parse the Windows Rhythm Tap MUTE FX IN choice")) return 1;
        WasapiLiveEffectProcessor processor(
            rhythm_options.selected_effect,
            {}, {}, {}, {}, {}, {}, {},
            {}, {}, {}, {}, {}, {}, {}, true, rhythm_options.rhythm_tap_delay);
        constexpr WasapiRuntimeInfo runtime{8000U, 64U, 1U, 1U};
        if (!expect(processor.supported() && processor.configure_runtime(runtime),
                    "prepare Windows live Rhythm Tap effect")) return 1;
        std::array<float, 64U> input{};
        std::array<float, 64U> output{};
        input[0] = 0.2F;
        allocation_count.store(0U, std::memory_order_relaxed);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 1U, output.data(), 1U, 64U);
        if (!expect(output[8] > 0.35F && output[16] > 0.15F &&
                        allocation_count.load(std::memory_order_relaxed) == 0U &&
                        !processor.callback_failed(),
                    "Windows Rhythm Tap renders configured echoes without callback allocation")) return 1;
    }

    {
        constexpr std::array<std::string_view, 13U> rhythm_bypass_args{
            "--effect", "rhythm-tap-delay",
            "--rhythm-tap-repeat-count", "1",
            "--rhythm-tap-time", "1", "10",
            "--rhythm-tap-feedback-percent", "0",
            "--rhythm-tap-mix", "50",
            "--rhythm-tap-bypass-mode", "mute-fx-in"};
        WasapiLiveHostOptions options;
        std::string error;
        if (!expect(parse_wasapi_live_host_options(
                        rhythm_bypass_args, options, error),
                    "parse Windows Rhythm Tap bypass-tails mode")) return 1;
        WasapiLiveEffectProcessor processor(
            options.selected_effect,
            {}, {}, {}, {}, {}, {}, {},
            {}, {}, {}, {}, {}, {}, {}, true, options.rhythm_tap_delay);
        constexpr WasapiRuntimeInfo runtime{8000U, 64U, 1U, 1U};
        if (!expect(!processor.set_rhythm_tap_delay_enabled(false) &&
                        processor.configure_runtime(runtime),
                    "prepare the Windows Rhythm Tap bypass control")) return 1;

        std::array<float, 64U> input{};
        std::array<float, 64U> output{};
        input[0] = 0.2F;
        allocation_count.store(0U, std::memory_order_relaxed);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 1U, output.data(), 1U, 64U);
        if (!expect(processor.set_rhythm_tap_delay_enabled(false),
                    "queue a live Windows Rhythm Tap bypass request")) return 1;
        input.fill(0.25F);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 1U, output.data(), 1U, 64U);
        if (!expect(std::abs(output[0] - 0.25F) < 1.0e-4F &&
                        std::abs(output[16]) > 0.2F &&
                        allocation_count.load(std::memory_order_relaxed) == 0U &&
                        !processor.callback_failed(),
                    "Windows MUTE FX IN preserves dry audio and the prior delay tail without allocation")) return 1;
    }

    {
        constexpr std::array<std::string_view, 13U> rhythm_stereo_args{
            "--effect", "rhythm-tap-delay",
            "--rhythm-tap-repeat-count", "1",
            "--rhythm-tap-time", "1", "1",
            "--rhythm-tap-feedback-percent", "0",
            "--rhythm-tap-mix", "50",
            "--rhythm-tap-balance-percent", "100"};
        WasapiLiveHostOptions rhythm_options;
        std::string rhythm_error;
        if (!expect(parse_wasapi_live_host_options(
                        rhythm_stereo_args, rhythm_options, rhythm_error),
                    "parse Windows stereo Rhythm Tap Balance configuration")) return 1;
        WasapiLiveEffectProcessor processor(
            rhythm_options.selected_effect,
            {}, {}, {}, {}, {}, {}, {},
            {}, {}, {}, {}, {}, {}, {}, true, rhythm_options.rhythm_tap_delay);
        constexpr WasapiRuntimeInfo runtime{8000U, 64U, 2U, 2U};
        if (!expect(processor.supported() && processor.configure_runtime(runtime),
                    "prepare Windows stereo Rhythm Tap Balance")) return 1;
        std::array<float, 128U> input{};
        std::array<float, 128U> output{};
        input[0] = 0.2F;
        input[1] = 0.1F;
        allocation_count.store(0U, std::memory_order_relaxed);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 64U);
        if (!expect(output[0] == 0.0F && output[1] > 0.04F &&
                        output[16] == 0.0F && output[17] > 0.01F &&
                        allocation_count.load(std::memory_order_relaxed) == 0U &&
                        !processor.callback_failed(),
                    "Windows Rhythm Tap Balance attenuates opposite stereo output for dry and wet without callback allocation")) return 1;
    }

    {
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        input.fill(0.5F);
        for (const auto& compressor_effect : compressor_effects) {
            const WasapiLiveEffectId effect = compressor_effect.second;
            WasapiLiveEffectProcessor processor(effect);
            if (!expect(processor.supported() &&
                            processor.configure_runtime(runtime) &&
                            processor.compressor_gain_reduction_db() == 0.0F,
                        "prepare a Windows compressor with a zero initial meter")) return 1;
            const auto allocations_before =
                allocation_count.load(std::memory_order_relaxed);
            for (std::size_t callback = 0U; callback < 300U; ++callback) {
                WasapiLiveEffectProcessor::process_callback(
                    &processor, input.data(), 2U, output.data(), 2U, 128U);
            }
            const auto allocations_after =
                allocation_count.load(std::memory_order_relaxed);
            const float reduction = processor.compressor_gain_reduction_db();
            const bool multiband =
                effect == WasapiLiveEffectId::multiband_compressor;
            if (!expect(std::isfinite(reduction) && reduction >= 0.0F &&
                            (multiband || reduction > 0.1F) &&
                            allocations_before == allocations_after &&
                            !processor.callback_failed(),
                        "Windows compressor callback publishes finite live gain reduction without allocating")) return 1;
            for (float sample : output) {
                if (!expect(std::isfinite(sample),
                            "Windows compressor output remains finite")) return 1;
            }
        }
        WasapiLiveEffectProcessor non_compressor;
        if (!expect(non_compressor.configure_runtime(runtime),
                    "prepare non-compressor meter isolation check")) return 1;
        WasapiLiveEffectProcessor::process_callback(
            &non_compressor, input.data(), 2U, output.data(), 2U, 128U);
        if (!expect(non_compressor.compressor_gain_reduction_db() == 0.0F,
                    "non-compressor Windows path reports no compressor reduction")) return 1;
    }

    {
        using tabletfx::audio::WasapiLiveHostOptions;
        using tabletfx::audio::parse_wasapi_live_host_options;

        constexpr std::array<std::string_view, 14U> args{
            "--effect", "manual-thru-zero-flanger",
            "--manual-thru-zero-flanger-mode", "auto",
            "--manual-thru-zero-flanger-lfo-waveform", "square",
            "--manual-thru-zero-flanger-lfo-high-cut-hz", "2",
            "--manual-thru-zero-flanger-tempo-sync", "on",
            "--manual-thru-zero-flanger-tempo-bpm", "120",
            "--manual-thru-zero-flanger-tap-division", "quarter"};
        WasapiLiveHostOptions options;
        std::string error;
        if (!expect(parse_wasapi_live_host_options(args, options, error),
                    "parse Windows live-host through-zero flanger config")) return 1;
        if (!expect(options.manual_thru_zero_flanger.lfo_waveform ==
                        tabletfx::ThruZeroLfoWaveform::Square &&
                        options.manual_thru_zero_flanger.lfo_high_cut_hz == 2.0F,
                    "parse damped Square LFO selection for the Windows host")) return 1;
        WasapiLiveEffectProcessor processor(
            options.selected_effect, options.mono_guitar_synth,
            options.guitar_graphic_eq, options.greer_lightspeed,
            options.gate_expander, options.adaptive_noise_reducer,
            options.fractal_chromatic_pitch,
            options.five_band_parametric_eq,
            options.manual_thru_zero_flanger);
        if (!expect(processor.supported() &&
                        processor.configure_runtime(
                            WasapiRuntimeInfo{48000U, 128U, 2U, 2U}),
                    "prepare tempo-synced through-zero flanger for WASAPI")) return 1;
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const float phase = static_cast<float>(frame) *
                2.0F * 3.14159265358979323846F * 110.0F / 48000.0F;
            input[frame * 2U] = 0.25F * std::sin(phase);
            input[frame * 2U + 1U] = 0.2F * std::sin(phase + 0.1F);
        }
        const std::size_t allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        const std::size_t allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        bool changed_audio = false;
        for (std::size_t sample = 0U; sample < output.size(); ++sample) {
            if (!std::isfinite(output[sample])) {
                (void)expect(false,
                             "WASAPI through-zero flanger output is finite");
                return 1;
            }
            changed_audio = changed_audio ||
                std::abs(output[sample] - input[sample]) > 1.0e-5F;
        }
        if (!expect(changed_audio && !processor.callback_failed() &&
                        allocations_before == allocations_after,
                    "WASAPI through-zero flanger processes tempo-synced audio without callback allocations")) return 1;
    }

    {
        using tabletfx::GuitarGraphicEQBandwidthMode;
        using tabletfx::GuitarGraphicEQLayout;
        using tabletfx::GuitarGraphicEQOuterBandMode;
        using tabletfx::audio::WasapiLiveHostOptions;
        using tabletfx::audio::parse_wasapi_live_host_options;

        constexpr std::array<std::string_view, 16U> guitar_eq_args{
            "--effect", "guitar-graphic-eq",
            "--guitar-eq-layout", "10",
            "--guitar-eq-q-mode", "variable",
            "--guitar-eq-outer-bands", "shelf",
            "--guitar-eq-master-q", "1.25",
            "--guitar-eq-band", "1", "3",
            "--guitar-eq-band", "5", "6"};
        WasapiLiveHostOptions options;
        std::string error;
        if (!expect(parse_wasapi_live_host_options(guitar_eq_args, options, error),
                    "parse runtime Guitar Graphic EQ configuration")) return 1;

        WasapiLiveEffectProcessor processor(options.selected_effect, {},
                                            options.guitar_graphic_eq);
        if (!expect(processor.supported() &&
                        processor.configure_runtime(
                            WasapiRuntimeInfo{48000U, 128U, 2U, 2U}),
                    "prepare ten-band Variable-Q EQ before callback readiness")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        double difference_energy = 0.0;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 500U; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                const float sample = static_cast<float>(0.2 * std::sin(
                    6.28318530717958647692 * 500.0 * absolute_frame / 48000.0));
                input[frame * 2U] = sample;
                input[frame * 2U + 1U] = sample;
            }
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            for (std::size_t index = 0U; index < output.size(); ++index) {
                const double difference =
                    static_cast<double>(output[index]) - input[index];
                difference_energy += difference * difference;
            }
        }
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        if (!expect(difference_energy > 1.0 &&
                        allocations_before == allocations_after &&
                        !processor.callback_failed() &&
                        options.guitar_graphic_eq.layout ==
                            GuitarGraphicEQLayout::TenBand &&
                        options.guitar_graphic_eq.bandwidth_mode ==
                            GuitarGraphicEQBandwidthMode::VariableQ &&
                        options.guitar_graphic_eq.outer_band_mode ==
                            GuitarGraphicEQOuterBandMode::Shelving,
                    "ten-band Variable-Q shelving EQ changes audio with zero callback allocations")) return 1;
    }

    {
        using tabletfx::audio::WasapiFiveBandParametricEQConfig;

        WasapiFiveBandParametricEQConfig config;
        config.bands[2U].frequency_hz = 375.0F;
        config.bands[2U].gain_db = 12.0F;
        config.bands[2U].q = 0.707F;
        WasapiLiveEffectProcessor processor(
            WasapiLiveEffectId::five_band_parametric_eq, {}, {}, {}, {}, {},
            {}, config);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.supported() &&
                        !processor.set_five_band_eq_band_enabled(2U, false) &&
                        processor.configure_runtime(runtime) &&
                        processor.ready() &&
                        !processor.set_five_band_eq_band_enabled(5U, false),
                    "prepare Windows Five-band EQ and guard live band indices")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const float sample = 0.1F * std::sin(
                6.28318530717958647692F *
                static_cast<float>(frame) / 128.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = sample;
        }

        double active_difference_energy = 0.0;
        double bypass_difference_energy = 0.0;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 24U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        for (std::size_t index = 0U; index < output.size(); ++index) {
            const double difference =
                static_cast<double>(output[index]) - input[index];
            active_difference_energy += difference * difference;
        }

        if (!expect(processor.set_five_band_eq_band_enabled(2U, false),
                    "queue one live Five-band EQ bypass transition")) return 1;
        for (std::size_t callback = 0U; callback < 4U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        for (std::size_t index = 0U; index < output.size(); ++index) {
            const double difference =
                static_cast<double>(output[index]) - input[index];
            bypass_difference_energy += difference * difference;
        }
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        if (!expect(active_difference_energy > 0.1 &&
                        bypass_difference_energy < 1.0e-7 &&
                        allocations_before == allocations_after &&
                        !processor.callback_failed(),
                    "Windows live band toggle reaches the 5 ms callback setter without allocation")) return 1;
    }

    {
        tabletfx::GreerLightspeedParameters parameters;
        parameters.drive = 0.8F;
        parameters.freq = 0.7F;
        parameters.loudness_db = -1.0F;
        parameters.smoothing_ms = 0.0F;
        WasapiLiveEffectProcessor processor(
            WasapiLiveEffectId::greer_lightspeed, {}, {}, parameters);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.supported() && processor.configure_runtime(runtime),
                    "configure project-authored Greer Lightspeed WASAPI stage")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const float sample = 0.2F * std::sin(
                6.28318530717958647692F * 440.0F *
                static_cast<float>(frame) / 48000.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = -0.7F * sample;
        }
        double difference_energy = 0.0;
        bool finite_output = true;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 512U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            if (callback >= 16U) {
                for (std::size_t index = 0U; index < output.size(); ++index) {
                    finite_output = finite_output && std::isfinite(output[index]);
                    const double difference =
                        static_cast<double>(output[index]) - input[index];
                    difference_energy += difference * difference;
                }
            }
        }
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        if (!expect(finite_output && difference_energy > 1.0e-4 &&
                        allocations_before == allocations_after &&
                        processor.ready() && !processor.callback_failed(),
                    "Greer Lightspeed changes stereo callback audio without allocation")) return 1;
    }

    {
        tabletfx::GateExpanderParameters parameters;
        parameters.mode = tabletfx::GateExpanderMode::ClassicGate;
        parameters.threshold_db = -30.0F;
        parameters.attenuation_db = -72.0F;
        parameters.attack_ms = 0.05F;
        parameters.release_ms = 1.0F;
        parameters.hold_ms = 0.0F;
        parameters.detector = tabletfx::GateExpanderDetector::Peak;
        WasapiLiveEffectProcessor processor(
            WasapiLiveEffectId::gate_expander, {}, {}, {}, parameters);
        WasapiLiveEffectProcessor reference(WasapiLiveEffectId::peak_limiter);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.supported() && processor.configure_runtime(runtime) &&
                        reference.supported() && reference.configure_runtime(runtime),
                    "configure Gate/Expander and reference WASAPI processors")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        std::array<float, 256U> reference_output{};
        input.fill(0.001F);
        double difference_energy = 0.0;
        float output_peak = 0.0F;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 512U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            WasapiLiveEffectProcessor::process_callback(
                &reference, input.data(), 2U, reference_output.data(), 2U, 128U);
            for (std::size_t index = 0U; index < output.size(); ++index) {
                output_peak = std::max(output_peak, std::abs(output[index]));
                const double difference =
                    static_cast<double>(output[index]) - reference_output[index];
                difference_energy += difference * difference;
            }
        }
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        if (!expect(output_peak < 1.0e-5F && difference_energy > 1.0e-5 &&
                        allocations_before == allocations_after &&
                        processor.ready() && !processor.callback_failed(),
                    "Gate/Expander closes quiet stereo input without callback allocation")) return 1;
    }

    {
        tabletfx::AdaptiveNoiseReducerParameters parameters;
        parameters.strength_percent = 100.0F;
        parameters.learn_below_dbfs = -36.0F;
        parameters.quiet_hold_ms = 50.0F;
        WasapiLiveEffectProcessor processor(
            WasapiLiveEffectId::adaptive_noise_reducer, {}, {}, {}, {}, parameters);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.supported() && processor.configure_runtime(runtime),
                    "configure the adaptive noise reducer WASAPI processor")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        double input_energy = 0.0;
        double output_energy = 0.0;
        bool finite_output = true;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        constexpr std::size_t callbacks = 512U;
        for (std::size_t callback = 0U; callback < callbacks; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const std::size_t absolute_frame = callback * 128U + frame;
                const float hum = 0.01F * std::sin(
                    6.28318530717958647692F * 50.0F *
                    static_cast<float>(absolute_frame) / 48000.0F);
                input[frame * 2U] = hum;
                input[frame * 2U + 1U] = hum;
            }
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            if (callback >= callbacks - 4U) {
                for (float sample : input) input_energy += sample * sample;
                for (float sample : output) {
                    finite_output = finite_output && std::isfinite(sample);
                    output_energy += sample * sample;
                }
            }
        }
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        const double rms_ratio = std::sqrt(output_energy / input_energy);
        if (!expect(finite_output && rms_ratio < 0.2 &&
                        allocations_before == allocations_after &&
                        processor.ready() && !processor.callback_failed(),
                    "WASAPI callback learns and reduces 50 Hz hum without allocations")) return 1;
    }

    {
        using tabletfx::audio::WasapiLiveHostOptions;
        using tabletfx::audio::parse_wasapi_live_host_options;

        tabletfx::FractalChromaticPitchParameters unfiltered_parameters;
        unfiltered_parameters.mix = 1.0F;
        WasapiLiveHostOptions filtered_options;
        std::string option_error;
        constexpr std::array<std::string_view, 6U> filtered_args{
            "--effect", "fractal-chromatic-pitch",
            "--fractal-chromatic-low-cut-hz", "85",
            "--fractal-chromatic-high-cut-hz", "9000"};
        if (!expect(parse_wasapi_live_host_options(
                        filtered_args, filtered_options, option_error),
                    "parse Fractal cutoffs before live processor setup")) return 1;
        auto filtered_parameters = filtered_options.fractal_chromatic_pitch;
        filtered_parameters.mix = 1.0F;
        WasapiLiveEffectProcessor unfiltered(
            WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
            unfiltered_parameters);
        WasapiLiveEffectProcessor filtered(
            filtered_options.selected_effect, {}, {}, {}, {}, {}, filtered_parameters);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(unfiltered.supported() &&
                        unfiltered.configure_runtime(runtime) &&
                        filtered.supported() && filtered.configure_runtime(runtime),
                    "prepare Fractal Chromatic Pitch on the Windows WASAPI path")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> unfiltered_output{};
        std::array<float, 256U> filtered_output{};
        double difference_energy = 0.0;
        bool finite_output = true;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 256U; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                const float sample = static_cast<float>(0.2 * std::sin(
                    6.28318530717958647692 * 440.0 * absolute_frame / 48000.0));
                input[frame * 2U] = sample;
                input[frame * 2U + 1U] = sample;
            }
            WasapiLiveEffectProcessor::process_callback(
                &unfiltered, input.data(), 2U, unfiltered_output.data(), 2U,
                128U);
            WasapiLiveEffectProcessor::process_callback(
                &filtered, input.data(), 2U, filtered_output.data(), 2U, 128U);
            if (callback >= 32U) {
                for (std::size_t index = 0U; index < filtered_output.size(); ++index) {
                    finite_output = finite_output &&
                        std::isfinite(filtered_output[index]);
                    const double difference =
                        static_cast<double>(filtered_output[index]) -
                        unfiltered_output[index];
                    difference_energy += difference * difference;
                }
            }
        }
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        if (!expect(finite_output && difference_energy > 1.0e-4 &&
                        allocations_before == allocations_after &&
                        unfiltered.ready() && filtered.ready() &&
                        !unfiltered.callback_failed() &&
                        !filtered.callback_failed(),
                    "Windows Fractal wet High Cut changes stereo audio without callback allocations")) return 1;
    }

    {
        using tabletfx::audio::WasapiLiveHostOptions;
        using tabletfx::audio::parse_wasapi_live_host_options;

        WasapiLiveHostOptions voice_mix_options;
        std::string option_error;
        constexpr std::array<std::string_view, 5U> voice_mix_args{
            "--effect", "fractal-chromatic-pitch",
            "--fractal-chromatic-voice-mix", "1", "0.5"};
        if (!expect(parse_wasapi_live_host_options(
                        voice_mix_args, voice_mix_options, option_error) &&
                        voice_mix_options.fractal_chromatic_pitch.voices[0].mix ==
                            0.5F &&
                        voice_mix_options.fractal_chromatic_pitch.voices[1].mix ==
                            1.0F,
                    "parse a Windows per-voice Mix while preserving other full-wet defaults")) return 1;
        constexpr std::array<std::string_view, 5U> bad_voice_mix_args{
            "--effect", "fractal-chromatic-pitch",
            "--fractal-chromatic-voice-mix", "5", "0.5"};
        constexpr std::array<std::string_view, 5U> bad_voice_mix_value_args{
            "--effect", "fractal-chromatic-pitch",
            "--fractal-chromatic-voice-mix", "2", "1.1"};
        constexpr std::array<std::string_view, 4U> missing_voice_mix_value_args{
            "--effect", "fractal-chromatic-pitch",
            "--fractal-chromatic-voice-mix", "2"};
        if (!expect(!parse_wasapi_live_host_options(
                        bad_voice_mix_args, voice_mix_options, option_error) &&
                        !parse_wasapi_live_host_options(
                            bad_voice_mix_value_args, voice_mix_options,
                            option_error) &&
                        !parse_wasapi_live_host_options(
                            missing_voice_mix_value_args, voice_mix_options,
                            option_error),
                    "reject out-of-range or incomplete Windows per-voice Mix arguments")) return 1;

        tabletfx::FractalChromaticPitchParameters full_wet_parameters;
        full_wet_parameters.mix = 1.0F;
        auto half_voice_parameters = voice_mix_options.fractal_chromatic_pitch;
        half_voice_parameters.mix = 1.0F;
        WasapiLiveEffectProcessor full_wet(
            WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
            full_wet_parameters);
        WasapiLiveEffectProcessor half_voice(
            voice_mix_options.selected_effect, {}, {}, {}, {}, {},
            half_voice_parameters);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(full_wet.configure_runtime(runtime) &&
                        half_voice.configure_runtime(runtime),
                    "prepare Windows Fractal Chromatic per-voice Mix processors")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> full_output{};
        std::array<float, 256U> half_output{};
        double difference_energy = 0.0;
        bool finite_output = true;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 256U; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                const float sample = static_cast<float>(
                    0.12 * std::sin(6.28318530717958647692 * 220.0 *
                                    absolute_frame / 48000.0) +
                    0.06 * std::sin(6.28318530717958647692 * 440.0 *
                                    absolute_frame / 48000.0));
                input[frame * 2U] = sample;
                input[frame * 2U + 1U] = sample;
            }
            WasapiLiveEffectProcessor::process_callback(
                &full_wet, input.data(), 2U, full_output.data(), 2U, 128U);
            WasapiLiveEffectProcessor::process_callback(
                &half_voice, input.data(), 2U, half_output.data(), 2U, 128U);
            if (callback >= 32U) {
                for (std::size_t index = 0U; index < half_output.size(); ++index) {
                    finite_output = finite_output &&
                        std::isfinite(full_output[index]) &&
                        std::isfinite(half_output[index]);
                    const double difference =
                        static_cast<double>(half_output[index]) -
                        full_output[index];
                    difference_energy += difference * difference;
                }
            }
        }
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        if (!expect(finite_output && difference_energy > 1.0e-4 &&
                        allocations_before == allocations_after &&
                        full_wet.ready() && half_voice.ready() &&
                        !full_wet.callback_failed() &&
                        !half_voice.callback_failed(),
                    "Windows per-voice Mix changes stereo audio without callback allocations")) return 1;
    }

    {
        using tabletfx::audio::WasapiLiveHostOptions;
        using tabletfx::audio::parse_wasapi_live_host_options;

        WasapiLiveHostOptions input_gain_options;
        std::string option_error;
        constexpr std::array<std::string_view, 4U> input_gain_args{
            "--effect", "fractal-chromatic-pitch",
            "--fractal-chromatic-input-gain-db", "6.0206"};
        if (!expect(parse_wasapi_live_host_options(
                        input_gain_args, input_gain_options, option_error),
                    "parse Fractal Input Gain before the Windows callback")) return 1;

        tabletfx::FractalChromaticPitchParameters neutral_parameters;
        neutral_parameters.mix = 1.0F;
        auto boosted_parameters = input_gain_options.fractal_chromatic_pitch;
        boosted_parameters.mix = 1.0F;
        WasapiLiveEffectProcessor neutral(
            WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
            neutral_parameters);
        WasapiLiveEffectProcessor boosted(
            input_gain_options.selected_effect, {}, {}, {}, {}, {},
            boosted_parameters);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(neutral.configure_runtime(runtime) &&
                        boosted.configure_runtime(runtime),
                    "prepare Fractal Input Gain processors for Windows callbacks")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> neutral_output{};
        std::array<float, 256U> boosted_output{};
        double difference_energy = 0.0;
        bool finite_output = true;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 256U; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                const double phase =
                    6.28318530717958647692 * absolute_frame / 48000.0;
                const float sample = static_cast<float>(
                    0.12 * std::sin(220.0 * phase) +
                    0.06 * std::sin(440.0 * phase));
                input[frame * 2U] = sample;
                input[frame * 2U + 1U] = sample;
            }
            WasapiLiveEffectProcessor::process_callback(
                &neutral, input.data(), 2U, neutral_output.data(), 2U, 128U);
            WasapiLiveEffectProcessor::process_callback(
                &boosted, input.data(), 2U, boosted_output.data(), 2U, 128U);
            if (callback >= 32U) {
                for (std::size_t index = 0U; index < boosted_output.size(); ++index) {
                    finite_output = finite_output &&
                        std::isfinite(neutral_output[index]) &&
                        std::isfinite(boosted_output[index]);
                    const double difference =
                        static_cast<double>(boosted_output[index]) -
                        neutral_output[index];
                    difference_energy += difference * difference;
                }
            }
        }
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        if (!expect(finite_output && difference_energy > 1.0e-4 &&
                        allocations_before == allocations_after &&
                        neutral.ready() && boosted.ready() &&
                        !neutral.callback_failed() && !boosted.callback_failed(),
                    "Windows Fractal Input Gain changes wet audio without callback allocations")) return 1;
    }

    {
        using tabletfx::audio::WasapiLiveHostOptions;
        using tabletfx::audio::parse_wasapi_live_host_options;

        tabletfx::FractalChromaticPitchParameters normal_parameters;
        normal_parameters.mix = 0.4F;
        WasapiLiveHostOptions kill_dry_options;
        std::string option_error;
        constexpr std::array<std::string_view, 4U> kill_dry_args{
            "--effect", "fractal-chromatic-pitch",
            "--fractal-chromatic-kill-dry", "on"};
        if (!expect(parse_wasapi_live_host_options(
                        kill_dry_args, kill_dry_options, option_error),
                    "parse Kill Dry before the Windows live callback")) return 1;
        auto kill_dry_parameters = kill_dry_options.fractal_chromatic_pitch;
        kill_dry_parameters.mix = normal_parameters.mix;
        WasapiLiveEffectProcessor normal(
            WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
            normal_parameters);
        WasapiLiveEffectProcessor kill_dry(
            kill_dry_options.selected_effect, {}, {}, {}, {}, {},
            kill_dry_parameters);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(normal.configure_runtime(runtime) &&
                        kill_dry.configure_runtime(runtime),
                    "prepare Fractal Chromatic Kill Dry before WASAPI callbacks")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> normal_output{};
        std::array<float, 256U> kill_dry_output{};
        double difference_energy = 0.0;
        double kill_dry_energy = 0.0;
        bool finite_output = true;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 256U; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                const float sample = static_cast<float>(0.2 * std::sin(
                    6.28318530717958647692 * 220.0 * absolute_frame / 48000.0));
                input[frame * 2U] = sample;
                input[frame * 2U + 1U] = sample;
            }
            WasapiLiveEffectProcessor::process_callback(
                &normal, input.data(), 2U, normal_output.data(), 2U, 128U);
            WasapiLiveEffectProcessor::process_callback(
                &kill_dry, input.data(), 2U,
                kill_dry_output.data(), 2U, 128U);
            if (callback >= 32U) {
                for (std::size_t index = 0U; index < kill_dry_output.size(); ++index) {
                    finite_output = finite_output &&
                        std::isfinite(normal_output[index]) &&
                        std::isfinite(kill_dry_output[index]);
                    const double difference =
                        static_cast<double>(normal_output[index]) -
                        kill_dry_output[index];
                    difference_energy += difference * difference;
                    kill_dry_energy +=
                        static_cast<double>(kill_dry_output[index]) *
                        kill_dry_output[index];
                }
            }
        }
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        if (!expect(finite_output && difference_energy > 1.0e-4 &&
                        kill_dry_energy > 1.0e-4 &&
                        allocations_before == allocations_after &&
                        normal.ready() && kill_dry.ready() &&
                        !normal.callback_failed() && !kill_dry.callback_failed(),
                    "Windows Fractal Kill Dry removes direct signal and preserves wet output without allocations")) return 1;
    }

    {
        using tabletfx::audio::WasapiLiveHostOptions;
        using tabletfx::audio::parse_wasapi_live_host_options;

        tabletfx::FractalChromaticPitchParameters correction_off_parameters;
        correction_off_parameters.mix = 1.0F;
        WasapiLiveHostOptions correction_options;
        std::string option_error;
        constexpr std::array<std::string_view, 6U> correction_args{
            "--effect", "fractal-chromatic-pitch",
            "--fractal-chromatic-formant-correction", "on",
            "--fractal-chromatic-formant-shift-semitones", "9"};
        if (!expect(parse_wasapi_live_host_options(
                        correction_args, correction_options, option_error),
                    "parse Fractal formant controls before live processor setup")) return 1;
        auto correction_on_parameters = correction_options.fractal_chromatic_pitch;
        correction_on_parameters.mix = 1.0F;
        WasapiLiveEffectProcessor correction_off(
            WasapiLiveEffectId::fractal_chromatic_pitch, {}, {}, {}, {}, {},
            correction_off_parameters);
        WasapiLiveEffectProcessor correction_on(
            correction_options.selected_effect, {}, {}, {}, {}, {},
            correction_on_parameters);
        constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
        if (!expect(correction_off.configure_runtime(runtime) &&
                        correction_on.configure_runtime(runtime),
                    "prepare Fractal formant processors before WASAPI callbacks")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> correction_off_output{};
        std::array<float, 256U> correction_on_output{};
        double difference_energy = 0.0;
        bool finite_output = true;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 256U; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                const double phase =
                    6.28318530717958647692 * absolute_frame / 48000.0;
                const float sample = static_cast<float>(
                    0.1 * std::sin(440.0 * phase) +
                    0.05 * std::sin(880.0 * phase) +
                    0.025 * std::sin(1760.0 * phase));
                input[frame * 2U] = sample;
                input[frame * 2U + 1U] = sample;
            }
            WasapiLiveEffectProcessor::process_callback(
                &correction_off, input.data(), 2U,
                correction_off_output.data(), 2U, 128U);
            WasapiLiveEffectProcessor::process_callback(
                &correction_on, input.data(), 2U,
                correction_on_output.data(), 2U, 128U);
            if (callback >= 32U) {
                for (std::size_t index = 0U; index < correction_on_output.size(); ++index) {
                    finite_output = finite_output &&
                        std::isfinite(correction_off_output[index]) &&
                        std::isfinite(correction_on_output[index]);
                    const double difference =
                        static_cast<double>(correction_on_output[index]) -
                        correction_off_output[index];
                    difference_energy += difference * difference;
                }
            }
        }
        const auto allocations_after =
            allocation_count.load(std::memory_order_relaxed);
        if (!expect(finite_output && difference_energy > 1.0e-4 &&
                        allocations_before == allocations_after &&
                        correction_off.ready() && correction_on.ready() &&
                        !correction_off.callback_failed() &&
                        !correction_on.callback_failed(),
                    "Windows Fractal Formant Correction/Shift changes stereo guitar-like audio without callback allocations")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        std::array<float, 2U> input{0.25F, -0.25F};
        std::array<float, 2U> output{9.0F, 9.0F};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 1U);
        if (!expect(output == std::array<float, 2U>{0.0F, 0.0F} &&
                        !processor.callback_failed(),
                    "startup remains silent until runtime is configured")) return 1;

        const WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.global_output_eq_memory_bytes() == 0U,
                    "output EQ storage is prepared outside the constructor")) return 1;
        if (!expect(processor.configure_runtime(stereo_runtime),
                    "configure default stereo runtime")) return 1;
        if (!expect(processor.global_output_eq_memory_bytes() > 0U,
                    "runtime prepares fixed output EQ storage")) return 1;
        if (!expect(processor.global_output_eq_memory_bytes() ==
                        sizeof(tabletfx::XR1GlobalEQ),
                    "output EQ memory reports the fixed processor size")) return 1;
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 1U);
        if (!expect(output == input, "default limiter leaves safe signal unchanged")) return 1;
        if (!expect(!processor.configure_global_output_eq(
                        tabletfx::XR1GlobalEQParameters{}),
                    "reject output EQ edits after runtime publication")) return 1;

        input = {1.0F, -1.0F};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 1U);
        if (!expect(std::abs(output[0]) <= 0.891251F &&
                        std::abs(output[1]) <= 0.891251F,
                    "default limiter clamps to its -1 dBFS ceiling")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor(WasapiLiveEffectId::clean_boost);
        const WasapiRuntimeInfo mono_to_stereo{44100U, 64U, 1U, 2U};
        if (!expect(processor.configure_runtime(mono_to_stereo),
                    "configure mono-in stereo-out runtime")) return 1;
        const std::array<float, 2U> input{0.2F, -0.4F};
        std::array<float, 4U> output{};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 1U, output.data(), 2U, 2U);
        if (!expect(output == std::array<float, 4U>{0.2F, 0.2F, -0.4F, -0.4F},
                    "mono capture duplicates to stereo without allocation")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor(WasapiLiveEffectId::audio_driven_synth);
        const WasapiRuntimeInfo stereo_runtime{44100U, 128U, 2U, 2U};
        if (!expect(processor.supported() && processor.configure_runtime(stereo_runtime),
                    "configure 44.1 kHz stereo synth runtime")) return 1;
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            const float sample = 0.3F * std::sin(
                6.28318530717958647692F * 440.0F *
                static_cast<float>(frame) / 44100.0F);
            input[frame * 2U] = sample;
            input[frame * 2U + 1U] = -0.8F * sample;
        }
        const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        double difference_energy = 0.0;
        for (std::size_t index = 0U; index < output.size(); ++index) {
            const double difference = static_cast<double>(output[index]) - input[index];
            difference_energy += difference * difference;
        }
        for (std::size_t call = 0U; call < 500U; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
        if (!expect(difference_energy > 1.0e-5 &&
                        allocations_before == allocations_after &&
                        !processor.callback_failed(),
                    "synth produces processed audio without callback allocation")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor(
            WasapiLiveEffectId::prime_drum_machine_count_in);
        const WasapiRuntimeInfo mono_to_stereo{44100U, 128U, 1U, 2U};
        if (!expect(processor.supported() && processor.configure_runtime(mono_to_stereo),
                    "configure 44.1 kHz Drum Machine Count-In runtime")) return 1;

        std::array<float, 128U> input{};
        std::array<float, 256U> output{};
        const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 690U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 1U, output.data(), 2U, 128U);
        }
        const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
        double pattern_energy = 0.0;
        for (std::size_t index = 16U; index < output.size(); ++index) {
            pattern_energy += static_cast<double>(output[index]) * output[index];
        }
        if (!expect(pattern_energy > 1.0e-5 &&
                        allocations_before == allocations_after &&
                        !processor.callback_failed(),
                    "WASAPI Count-In enters the pattern at 44.1 kHz without callback allocation")) return 1;
    }

    {
        tabletfx::effects::DrumMachineParameters accent_parameters;
        accent_parameters.mix = 1.0F;
        accent_parameters.intensity = 1.0F;
        accent_parameters.reverb = 0.0F;
        accent_parameters.kick_mix = 0.0F;
        accent_parameters.snare_mix = 0.0F;
        accent_parameters.cymbal_mix = 0.0F;
        accent_parameters.tom_mix = 0.0F;
        accent_parameters.accent_select =
            tabletfx::effects::DrumMachineAccent::kick;
        accent_parameters.accent_one_shot = false;
        WasapiLiveEffectProcessor processor(
            WasapiLiveEffectId::prime_drum_machine, {}, {}, {}, {}, {}, {}, {},
            {}, accent_parameters);
        const WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.supported() &&
                        processor.configure_runtime(stereo_runtime),
                    "configure Windows Prime Drum Machine accent path")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        if (!expect(processor.set_prime_drum_machine_accent_pressed(true),
                    "queue Prime accent press from Windows host thread")) return 1;
        const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        const auto allocations_after_press =
            allocation_count.load(std::memory_order_relaxed);
        double pressed_energy = 0.0;
        for (const float sample : output) {
            pressed_energy += static_cast<double>(sample) * sample;
        }
        if (!expect(pressed_energy > 1.0e-5 &&
                        allocations_before == allocations_after_press &&
                        !processor.callback_failed(),
                    "Windows Prime accent press renders without callback allocation")) return 1;

        if (!expect(processor.set_prime_drum_machine_accent_pressed(false),
                    "queue Prime accent release from Windows host thread")) return 1;
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        double released_energy = 0.0;
        for (const float sample : output) {
            released_energy += static_cast<double>(sample) * sample;
        }
        double release_tail_energy = 0.0;
        for (std::size_t sample = 96U * 2U; sample < output.size(); ++sample) {
            release_tail_energy += static_cast<double>(output[sample]) * output[sample];
        }
        if (!expect(released_energy > 0.0 && release_tail_energy == 0.0 &&
                        allocations_before ==
                            allocation_count.load(std::memory_order_relaxed),
                    "Windows One-Shot-off release fades smoothly and stops within one callback")) return 1;
    }

    {
        tabletfx::effects::DrumMachineParameters fill_parameters;
        WasapiLiveHostOptions fill_options;
        std::string fill_option_error;
        constexpr std::array<std::string_view, 8U> windows_fill_integration_args{
            "--effect", "prime-drum-machine",
            "--prime-drum-fill-mode", "fixed",
            "--prime-drum-fill-mask", "1",
            "--prime-drum-fixed-fill", "3"};
        if (!expect(parse_wasapi_live_host_options(
                        windows_fill_integration_args, fill_options,
                        fill_option_error),
                    "parse Windows fixed Fill Select before processor setup")) return 1;
        fill_parameters = fill_options.prime_drum_machine;
        fill_parameters.mix = 1.0F;
        fill_parameters.intensity = 1.0F;
        fill_parameters.reverb = 0.0F;
        fill_parameters.kick_mix = 0.0F;
        fill_parameters.snare_mix = 0.0F;
        fill_parameters.cymbal_mix = 0.0F;
        fill_parameters.tom_mix = 1.0F;
        WasapiLiveEffectProcessor processor(
            fill_options.selected_effect, {}, {}, {}, {}, {}, {}, {},
            {}, fill_parameters);
        WasapiLiveEffectProcessor reference(
            fill_options.selected_effect, {}, {}, {}, {}, {}, {}, {},
            {}, fill_parameters);
        const WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.supported() &&
                        processor.configure_runtime(stereo_runtime) &&
                        reference.supported() &&
                        reference.configure_runtime(stereo_runtime) &&
                        processor.request_prime_drum_machine_fill(),
                    "configure Windows Prime Fill Select and queue F-key request")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        std::array<float, 256U> reference_output{};
        double fill_difference_energy = 0.0;
        const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 750U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            WasapiLiveEffectProcessor::process_callback(
                &reference, input.data(), 2U, reference_output.data(), 2U, 128U);
            for (std::size_t sample = 0U; sample < output.size(); ++sample) {
                const double difference =
                    static_cast<double>(output[sample]) - reference_output[sample];
                fill_difference_energy += difference * difference;
            }
        }
        if (!expect(fill_difference_energy > 1.0e-5 &&
                        allocations_before == allocation_count.load(std::memory_order_relaxed) &&
                        !processor.callback_failed() &&
                        !reference.callback_failed(),
                    "Windows F-key Fill request changes output without callback allocation")) return 1;
    }

    {
        tabletfx::effects::DrumMachineParameters mute_parameters;
        mute_parameters.mix = 1.0F;
        mute_parameters.intensity = 1.0F;
        mute_parameters.reverb = 0.0F;
        WasapiLiveEffectProcessor processor(
            WasapiLiveEffectId::prime_drum_machine, {}, {}, {}, {}, {}, {}, {},
            {}, mute_parameters);
        const WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.supported() &&
                        processor.configure_runtime(stereo_runtime) &&
                        processor.set_prime_drum_machine_muted(true),
                    "configure Windows Drum Machine hold-to-mute route")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        input.fill(0.125F);
        allocation_count.store(0U, std::memory_order_relaxed);
        double muted_input_error = 0.0;
        for (std::size_t callback = 0U; callback < 1050U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            for (std::size_t sample = 0U; sample < output.size(); ++sample) {
                const double difference =
                    static_cast<double>(output[sample]) - input[sample];
                muted_input_error += difference * difference;
            }
        }
        if (!expect(muted_input_error < 1.0e-8 &&
                        !processor.callback_failed(),
                    "Windows Drum Machine mute suppresses generated voices while preserving stereo input")) return 1;

        if (!expect(processor.set_prime_drum_machine_muted(false),
                    "queue Windows Drum Machine unmute from host thread")) return 1;
        double resumed_drum_energy = 0.0;
        for (std::size_t callback = 0U; callback < 128U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            for (const float sample : output) {
                const double drum = static_cast<double>(sample) - 0.125;
                resumed_drum_energy += drum * drum;
            }
        }
        if (!expect(resumed_drum_energy > 0.01 &&
                        allocation_count.load(std::memory_order_relaxed) == 0U &&
                        !processor.callback_failed(),
                    "Windows Drum Machine resumes pattern audio after release without callback allocations")) return 1;
    }

    {
        tabletfx::effects::DrumMachineParameters next_pattern_parameters;
        next_pattern_parameters.mix = 1.0F;
        next_pattern_parameters.intensity = 1.0F;
        next_pattern_parameters.reverb = 0.0F;
        next_pattern_parameters.next_pattern_mode =
            tabletfx::effects::DrumMachineNextPatternMode::fill;
        WasapiLiveEffectProcessor processor(
            WasapiLiveEffectId::prime_drum_machine, {}, {}, {}, {}, {}, {}, {},
            {}, next_pattern_parameters);
        WasapiLiveEffectProcessor reference(
            WasapiLiveEffectId::prime_drum_machine, {}, {}, {}, {}, {}, {}, {},
            {}, next_pattern_parameters);
        const WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.supported() &&
                        processor.configure_runtime(stereo_runtime) &&
                        reference.supported() &&
                        reference.configure_runtime(stereo_runtime) &&
                        processor.set_prime_drum_machine_next_pattern_pressed(
                            true),
                    "configure Windows project Next Pattern and queue press")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        std::array<float, 256U> reference_output{};
        double next_pattern_difference_energy = 0.0;
        allocation_count.store(0U, std::memory_order_relaxed);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &reference, input.data(), 2U, reference_output.data(), 2U, 128U);
        if (!expect(processor.set_prime_drum_machine_next_pattern_pressed(
                        false),
                    "queue Windows project Next Pattern release")) return 1;
        for (std::size_t callback = 1U; callback < 1500U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            WasapiLiveEffectProcessor::process_callback(
                &reference, input.data(), 2U, reference_output.data(), 2U, 128U);
            if (callback >= 750U) {
                for (std::size_t sample = 0U; sample < output.size(); ++sample) {
                    const double difference =
                        static_cast<double>(output[sample]) - reference_output[sample];
                    next_pattern_difference_energy += difference * difference;
                }
            }
        }
        if (!expect(next_pattern_difference_energy > 1.0e-5 &&
                        allocation_count.load(std::memory_order_relaxed) == 0U &&
                        !processor.callback_failed() &&
                        !reference.callback_failed() &&
                        processor.request_prime_drum_machine_outro(),
                    "Windows Next Pattern changes the following Part without callback allocation")) return 1;
        for (std::size_t callback = 0U; callback < 1500U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        if (!expect(!processor.callback_failed(),
                    "Windows project Outro request remains callback-safe")) return 1;
    }

    {
        using tabletfx::XR1GlobalEQAssign;
        using tabletfx::XR1GlobalEQParameters;
        using tabletfx::XR1GlobalEQType;

        WasapiLiveEffectProcessor processor;
        XR1GlobalEQParameters parameters;
        parameters.bypass = false;
        for (auto& band : parameters.bands) band.bypass = true;
        parameters.bands[0].assign = XR1GlobalEQAssign::Left;
        parameters.bands[0].type = XR1GlobalEQType::HighPass;
        parameters.bands[0].frequency_hz = 1000.0F;
        parameters.bands[0].bypass = false;
        if (!expect(processor.configure_global_output_eq(parameters),
                    "configure pre-runtime output EQ")) return 1;
        const WasapiRuntimeInfo stereo_runtime{44100U, 128U, 2U, 2U};
        if (!expect(processor.configure_runtime(stereo_runtime),
                    "configure active output EQ runtime")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            input[frame * 2U] = 0.25F;
            input[frame * 2U + 1U] = 0.4F;
        }
        const auto allocations_before = allocation_count.load(std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 16U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        const auto allocations_after = allocation_count.load(std::memory_order_relaxed);
        double left_energy = 0.0;
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            left_energy += static_cast<double>(output[frame * 2U]) *
                           output[frame * 2U];
        }
        if (!expect(left_energy / 128.0 < 0.0025 &&
                        std::abs(output[255] - 0.4F) < 1.0e-6F &&
                        allocations_before == allocations_after &&
                        !processor.callback_failed(),
                    "active output EQ filters only its assigned side without callback allocation")) return 1;
    }

    {
        using tabletfx::XR1GlobalEQParameters;
        using tabletfx::XR1GlobalEQType;

        WasapiLiveEffectProcessor processor;
        XR1GlobalEQParameters parameters;
        parameters.bypass = false;
        for (auto& band : parameters.bands) band.bypass = true;
        parameters.bands[2].type = XR1GlobalEQType::Peak;
        parameters.bands[2].frequency_hz = 1000.0F;
        parameters.bands[2].gain_db = 12.0F;
        parameters.bands[2].q = 0.707F;
        parameters.bands[2].bypass = false;
        if (!expect(processor.configure_global_output_eq(parameters),
                    "configure output EQ ahead of safety limiter")) return 1;
        const WasapiRuntimeInfo stereo_runtime{48000U, 128U, 2U, 2U};
        if (!expect(processor.configure_runtime(stereo_runtime),
                    "configure boosted output EQ runtime")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        double output_peak = 0.0;
        for (std::size_t callback = 0U; callback < 24U; ++callback) {
            for (std::size_t frame = 0U; frame < 128U; ++frame) {
                const double absolute_frame =
                    static_cast<double>(callback * 128U + frame);
                const float sample = static_cast<float>(0.5 * std::sin(
                    6.28318530717958647692 * 1000.0 * absolute_frame /
                    static_cast<double>(stereo_runtime.sample_rate_hz)));
                input[frame * 2U] = sample;
                input[frame * 2U + 1U] = sample;
            }
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
            for (float sample : output) {
                output_peak = std::max(output_peak,
                                       std::abs(static_cast<double>(sample)));
            }
        }
        if (!expect(output_peak > 0.7 && output_peak <= 0.8914 &&
                        !processor.callback_failed(),
                    "output EQ boost precedes the final -1 dBFS safety limiter")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        if (!expect(processor.configure_prime_rig_width(0.0F),
                    "configure Prime Rig Width before runtime")) return 1;
        if (!expect(processor.prime_rig_width_memory_bytes() ==
                        sizeof(tabletfx::PrimeRigWidth),
                    "Prime Rig Width reports its fixed scalar state")) return 1;
        if (!expect(processor.configure_runtime(
                        WasapiRuntimeInfo{48000U, 128U, 2U, 2U}),
                    "configure Prime Rig Width stereo runtime")) return 1;

        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            input[frame * 2U] = 0.2F;
            input[frame * 2U + 1U] = 0.4F;
        }
        const auto allocations_before = allocation_count.load(
            std::memory_order_relaxed);
        for (std::size_t callback = 0U; callback < 8U; ++callback) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        const auto allocations_after = allocation_count.load(
            std::memory_order_relaxed);
        bool mono = true;
        for (std::size_t frame = 0U; frame < 128U; ++frame) {
            mono = mono && output[frame * 2U] == output[frame * 2U + 1U];
        }
        if (!expect(mono && std::abs(output[254U] - 0.3F) < 1.0e-5F &&
                        allocations_before == allocations_after &&
                        !processor.callback_failed(),
                    "Windows 0% output sums stereo to mono without callback allocations")) return 1;
        if (!expect(!processor.configure_prime_rig_width(50.0F),
                    "reject Rig Width reconfiguration after runtime starts")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        if (!expect(processor.configure_prime_rig_width(50.0F) &&
                        processor.configure_runtime(
                            WasapiRuntimeInfo{48000U, 128U, 2U, 2U}),
                    "configure Windows intermediate Rig Width")) return 1;
        const std::array<float, 2U> input{0.2F, 0.4F};
        std::array<float, 2U> output{};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 1U);
        if (!expect(std::abs(output[0] - 0.25F) < 1.0e-5F &&
                        std::abs(output[1] - 0.35F) < 1.0e-5F &&
                        !processor.callback_failed(),
                    "Windows midpoint linearly scales the stereo side signal")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        const WasapiRuntimeInfo stereo_to_mono{48000U, 128U, 2U, 1U};
        if (!expect(processor.configure_runtime(stereo_to_mono),
                    "configure stereo-in mono-out runtime")) return 1;
        const std::array<float, 2U> input{0.2F, 0.4F};
        std::array<float, 1U> output{};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 1U, 1U);
        if (!expect(std::abs(output[0] - 0.3F) < 1.0e-6F,
                    "stereo capture averages to mono")) return 1;

        std::array<float, 2U> invalid_output{7.0F, 7.0F};
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, invalid_output.data(), 2U, 1U);
        if (!expect(processor.callback_failed() &&
                        invalid_output == std::array<float, 2U>{0.0F, 0.0F},
                    "runtime layout change silences output and raises status")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor;
        const WasapiRuntimeInfo unsupported_runtime{48000U, 128U, 6U, 2U};
        if (!expect(!processor.configure_runtime(unsupported_runtime),
                    "reject multichannel core layout")) return 1;
        if (!expect(!processor.configure_runtime(
                        WasapiRuntimeInfo{192001U, 128U, 2U, 2U}),
                    "reject unsupported sample rate")) return 1;
    }

    {
        WasapiLiveEffectProcessor processor(WasapiLiveEffectId::mono_guitar_synth);
        if (!expect(!processor.configure_runtime(
                        WasapiRuntimeInfo{192000U, 128U, 2U, 2U}) &&
                        !processor.ready(),
                    "reject mono guitar synth sample rate above its 96 kHz limit")) return 1;
    }


    {
        WasapiLiveEffectProcessor processor;
        if (!expect(processor.configure_runtime(
                        WasapiRuntimeInfo{48000U, 128U, 2U, 2U}),
                    "configure callback allocation test")) return 1;
        std::array<float, 256U> input{};
        std::array<float, 256U> output{};
        input.fill(0.1F);
        const auto before = allocation_count.load(std::memory_order_relaxed);
        for (std::size_t call = 0U; call < 500U; ++call) {
            WasapiLiveEffectProcessor::process_callback(
                &processor, input.data(), 2U, output.data(), 2U, 128U);
        }
        const auto after = allocation_count.load(std::memory_order_relaxed);
        if (!expect(before == after && !processor.callback_failed(),
                    "500 prepared callbacks allocate nothing")) return 1;
    }

    if (!expect(measure_output_eq_callback_budget(),
                "measure active output EQ callback budget")) return 1;
    if (!test_pick_burst_windows_option_parser()) return 1;
    if (!test_pick_burst_windows_route_with_local_di()) return 1;
    if (!test_multi_delay_live_callback()) return 1;
    if (!test_plex_delay_live_callback()) return 1;
    if (!test_room_reverb_live_callback()) return 1;
    if (!test_hall_reverb_live_callback()) return 1;
    if (!test_spring_reverb_live_wet_tone_callback()) return 1;
    if (!test_plate_reverb_live_callback()) return 1;
    if (!test_four_band_resonator_mix_page_live_callback()) return 1;
    if (!test_mono_guitar_synth_callback()) return 1;
    if (!test_glooper_windows_route()) return 1;
    if (!test_phrase_looper_windows_route()) return 1;
    if (!test_phrase_looper_simultaneous_windows_layers()) return 1;
    if (!test_phrase_looper_windows_double_and_cut_commands()) return 1;
    std::puts("WASAPI live host processor tests passed");
    return 0;
}
