#include "tabletfx/effects/poly_pitch_shifter.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <cstdint>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0};
constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kBlockFrames = 128;
constexpr double kPi = 3.14159265358979323846;

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

std::vector<float> render_tones(tabletfx::PolyPitchShifter& shifter,
                                const std::vector<double>& frequencies,
                                std::uint16_t channels = 1,
                                double duration_seconds = 1.5) {
    const std::size_t total_frames = static_cast<std::size_t>(
        std::lround(static_cast<double>(kSampleRate) * duration_seconds));
    std::vector<float> output(total_frames * channels);
    std::vector<double> phases(frequencies.size(), 0.0);
    std::array<float, kBlockFrames * 2> block{};
    std::size_t offset = 0;
    while (offset < total_frames) {
        const std::size_t frames = std::min(kBlockFrames, total_frames - offset);
        for (std::size_t frame = 0; frame < frames; ++frame) {
            double sample = 0.0;
            for (std::size_t tone = 0; tone < frequencies.size(); ++tone) {
                sample += 0.16 * std::sin(phases[tone]);
                phases[tone] += 2.0 * kPi * frequencies[tone] /
                                static_cast<double>(kSampleRate);
                if (phases[tone] >= 2.0 * kPi) phases[tone] -= 2.0 * kPi;
            }
            for (std::uint16_t channel = 0; channel < channels; ++channel) {
                block[frame * channels + channel] = static_cast<float>(sample);
            }
        }
        auto span = std::span<float>(block.data(), frames * channels);
        shifter.process(span, channels);
        std::copy_n(block.begin(), frames * channels,
                    output.begin() + static_cast<std::ptrdiff_t>(offset * channels));
        offset += frames;
    }
    return output;
}

double amplitude_near(const std::vector<float>& samples, double frequency,
                      std::uint16_t channel = 0, std::uint16_t channels = 1) {
    constexpr std::size_t start_frame = 24000;
    constexpr std::size_t length = 24000;
    double cosine = 0.0;
    double sine = 0.0;
    double window_sum = 0.0;
    for (std::size_t i = 0; i < length; ++i) {
        const double window = 0.5 - 0.5 * std::cos(
            2.0 * kPi * static_cast<double>(i) / static_cast<double>(length - 1));
        const double angle = 2.0 * kPi * frequency * static_cast<double>(i) /
                             static_cast<double>(kSampleRate);
        const double value = static_cast<double>(
            samples[(start_frame + i) * channels + channel]) * window;
        cosine += value * std::cos(angle);
        sine += value * std::sin(angle);
        window_sum += window;
    }
    return 2.0 * std::hypot(cosine, sine) / window_sum;
}

double peak_frequency_near(const std::vector<float>& samples,
                           double expected_frequency) {
    double peak_frequency = expected_frequency;
    double peak_amplitude = 0.0;
    const double lower = expected_frequency * 0.92;
    const double upper = expected_frequency * 1.08;
    for (double frequency = lower; frequency <= upper; frequency += 0.5) {
        const double amplitude = amplitude_near(samples, frequency);
        if (amplitude > peak_amplitude) {
            peak_amplitude = amplitude;
            peak_frequency = frequency;
        }
    }
    return peak_frequency;
}

bool same_float_bits(float left, float right) {
    return std::bit_cast<std::uint32_t>(left) ==
           std::bit_cast<std::uint32_t>(right);
}

void test_post_mix_level_default_identity_and_sanitization() {
    tabletfx::PolyPitchShifter baseline(kSampleRate, 1);
    tabletfx::PolyPitchShifter level_control(kSampleRate, 1);
    require(level_control.level_db() == 0.0F,
            "project-authored post-mix Level must default to 0 dB");

    const auto baseline_samples = render_tones(baseline, {220.0}, 1, 0.5);
    level_control.set_level_db(0.0F);
    const auto neutral_samples = render_tones(level_control, {220.0}, 1, 0.5);
    require(baseline_samples.size() == neutral_samples.size(),
            "neutral Level comparison produced different output lengths");
    for (std::size_t sample = 0; sample < baseline_samples.size(); ++sample) {
        require(same_float_bits(baseline_samples[sample], neutral_samples[sample]),
                "0 dB Level must preserve the previous output bit-for-bit");
    }

    const float latency_before = level_control.algorithmic_latency_ms();
    const std::size_t memory_before = level_control.memory_bytes();
    level_control.set_level_db(100.0F);
    require(level_control.level_db() == 12.0F,
            "post-mix Level should clamp to its +12 dB project maximum");
    level_control.set_level_db(-100.0F);
    require(level_control.level_db() == -24.0F,
            "post-mix Level should clamp to its -24 dB project minimum");
    level_control.set_level_db(std::numeric_limits<float>::quiet_NaN());
    level_control.set_level_db(std::numeric_limits<float>::infinity());
    level_control.set_level_db(-std::numeric_limits<float>::infinity());
    require(level_control.level_db() == -24.0F,
            "non-finite Level updates must preserve the last valid setting");
    require(level_control.algorithmic_latency_ms() == latency_before,
            "post-mix Level must not change algorithmic latency");
    require(level_control.memory_bytes() == memory_before,
            "post-mix Level updates must not add processor storage");
}

void test_post_mix_level_positive_and_negative_gain() {
    tabletfx::PolyPitchShifter unity(kSampleRate, 1);
    tabletfx::PolyPitchShifter positive(kSampleRate, 1);
    tabletfx::PolyPitchShifter negative(kSampleRate, 1);
    unity.set_mix(0.0F);
    positive.set_mix(0.0F);
    negative.set_mix(0.0F);
    positive.set_level_db(6.0F);
    negative.set_level_db(-6.0F);

    const auto unity_samples = render_tones(unity, {220.0}, 1, 1.5);
    const auto positive_samples = render_tones(positive, {220.0}, 1, 1.5);
    const auto negative_samples = render_tones(negative, {220.0}, 1, 1.5);
    const double unity_amplitude = amplitude_near(unity_samples, 220.0);
    const double positive_ratio =
        amplitude_near(positive_samples, 220.0) / unity_amplitude;
    const double negative_ratio =
        amplitude_near(negative_samples, 220.0) / unity_amplitude;
    const double expected_positive = std::pow(10.0, 6.0 / 20.0);
    const double expected_negative = std::pow(10.0, -6.0 / 20.0);
    require(std::abs(positive_ratio / expected_positive - 1.0) < 1.0e-4,
            "positive post-mix Level should apply its dB gain");
    require(std::abs(negative_ratio / expected_negative - 1.0) < 1.0e-4,
            "negative post-mix Level should apply its dB attenuation");
}

void test_post_mix_level_partition_continuity() {
    constexpr std::size_t frames = 1024;
    constexpr std::uint16_t channels = 2;
    std::array<float, frames * channels> whole{};
    std::array<float, frames * channels> partitioned{};
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const float left = static_cast<float>(0.2 * std::sin(
            2.0 * kPi * 220.0 * static_cast<double>(frame) / kSampleRate));
        const float right = static_cast<float>(0.15 * std::sin(
            2.0 * kPi * 330.0 * static_cast<double>(frame) / kSampleRate));
        whole[frame * channels] = left;
        whole[frame * channels + 1] = right;
        partitioned[frame * channels] = left;
        partitioned[frame * channels + 1] = right;
    }

    tabletfx::PolyPitchShifter one_call(kSampleRate, channels);
    tabletfx::PolyPitchShifter many_calls(kSampleRate, channels);
    one_call.set_pitch_semitones(7.0F);
    one_call.set_mix(0.35F);
    one_call.set_level_db(-7.5F);
    many_calls.set_pitch_semitones(7.0F);
    many_calls.set_mix(0.35F);
    many_calls.set_level_db(-7.5F);
    one_call.process(whole, channels);

    constexpr std::array<std::size_t, 8> frame_counts{1, 7, 63, 2, 128, 31, 255, 5};
    std::size_t offset = 0;
    std::size_t partition = 0;
    while (offset < frames) {
        const std::size_t count = std::min(
            frame_counts[partition % frame_counts.size()], frames - offset);
        many_calls.process(
            std::span<float>(partitioned).subspan(offset * channels,
                                                   count * channels),
            channels);
        offset += count;
        ++partition;
    }
    for (std::size_t sample = 0; sample < whole.size(); ++sample) {
        require(same_float_bits(whole[sample], partitioned[sample]),
                "post-mix Level must be continuous across callback partitions");
    }
}

void test_neutral_default_latency_and_memory() {
    tabletfx::PolyPitchShifter shifter(kSampleRate, 1);
    require(shifter.id() == "poly-pitch-shifter", "effect ID is not stable");
    require(shifter.max_shift_semitones() == 12.0F,
            "existing pitch-shifter instances must retain the ±12 default");
    require(shifter.pitch_semitones() == 0.0F,
            "sane default must be neutral pitch");
    require(shifter.analysis_block_samples() == 2048,
            "analysis window does not match the balanced default profile");
    require(shifter.analysis_interval_samples() == 64,
            "48 kHz analysis interval does not match the selected profile");
    require(std::abs(shifter.algorithmic_latency_ms() -
                     (1000.0F * 256.0F / kSampleRate)) < 0.01F,
            "reported algorithmic and streaming-buffer latency is incorrect");
    require(shifter.memory_bytes() >= sizeof(shifter) &&
                shifter.memory_bytes() < 1024 * 1024,
            "pitch-shifter state exceeds its 1 MiB memory budget");

    const auto neutral = render_tones(shifter, {220.0});
    const double neutral_frequency = peak_frequency_near(neutral, 220.0);
    const double neutral_cents = 1200.0 * std::log2(neutral_frequency / 220.0);
    require(std::abs(neutral_cents) <= 30.0,
            "neutral setting should preserve steady-state pitch");
    require(amplitude_near(neutral, 220.0) > 0.1,
            "neutral setting should retain usable output level");

    shifter.set_pitch_semitones(100.0F);
    require(shifter.pitch_semitones() == 12.0F, "upper semitone bound failed");
    shifter.set_pitch_semitones(-100.0F);
    require(shifter.pitch_semitones() == -12.0F, "lower semitone bound failed");
    shifter.set_pitch_semitones(std::numeric_limits<float>::quiet_NaN());
    require(shifter.pitch_semitones() == -12.0F,
            "non-finite pitch should preserve the last valid setting");

    std::cout << "Pitch latency: " << shifter.algorithmic_latency_ms()
              << " ms; state: " << shifter.memory_bytes() << " bytes\n";
}

void test_versioned_profiles_report_latency_and_preserve_pitch_accuracy() {
    using Profile = tabletfx::PolyPitchShifterProfile;
    struct ProfileCase {
        Profile profile;
        const char* id;
        std::uint32_t window_frames;
        std::uint32_t block_frames;
        std::uint32_t hop_frames;
        std::uint32_t latency_frames;
    };
    constexpr std::array<ProfileCase, 3> profiles{{
        {Profile::EcoV1, "stft-1024-window-64-block-32-hop-v1",
         1024U, 64U, 32U, 128U},
        {Profile::BalancedV1, "stft-2048-window-128-block-64-hop-v1",
         2048U, 128U, 64U, 256U},
        {Profile::HighQualityV1, "stft-4096-window-256-block-128-hop-v1",
         4096U, 256U, 128U, 512U},
    }};

    for (const auto& item : profiles) {
        const auto info = tabletfx::PolyPitchShifter::profile_info(item.profile);
        require(info.profile_id == item.id,
                "profile ID is not versioned or does not match its settings");
        require(info.analysis_window_samples == item.window_frames &&
                    info.processing_block_samples == item.block_frames &&
                    info.analysis_hop_samples == item.hop_frames &&
                    info.algorithmic_latency_samples == item.latency_frames,
                "profile descriptor does not match its configured dimensions");

        tabletfx::PolyPitchShifter shifter(kSampleRate, 1, 12.0F, item.profile);
        require(shifter.profile() == item.profile,
                "constructor did not retain the selected profile");
        require(shifter.analysis_block_samples() == item.window_frames &&
                    shifter.analysis_interval_samples() == item.hop_frames,
                "processor does not use the selected analysis dimensions");
        require(std::abs(shifter.algorithmic_latency_ms() -
                         1000.0F * static_cast<float>(item.latency_frames) /
                             kSampleRate) < 0.001F,
                "processor latency does not match the selected profile");

        shifter.set_pitch_semitones(12.0F);
        constexpr double low_e_hz = 82.4069;
        constexpr double expected_hz = 164.8138;
        const auto output = render_tones(shifter, {low_e_hz}, 1, 1.5);
        const double measured_hz = peak_frequency_near(output, expected_hz);
        const double cents = 1200.0 * std::log2(measured_hz / expected_hz);
        require(std::abs(cents) <= 5.0,
                "profile pitch error exceeds the 5-cent steady-tone target");
        require(amplitude_near(output, expected_hz) > 0.025,
                "profile lost the low-E octave-up tone");

        std::array<float, kBlockFrames> block{};
        for (std::size_t frame = 0; frame < block.size(); ++frame) {
            block[frame] = static_cast<float>(0.2 * std::sin(
                2.0 * kPi * low_e_hz * static_cast<double>(frame) /
                kSampleRate));
        }
        allocation_count.store(0, std::memory_order_release);
        count_allocations.store(true, std::memory_order_release);
        for (std::size_t callback = 0; callback < 64; ++callback) {
            shifter.process(block, 1);
        }
        count_allocations.store(false, std::memory_order_release);
        require(allocation_count.load(std::memory_order_acquire) == 0,
                "profile processing allocated inside the audio callback");
        std::cout << "Pitch profile " << item.id << ": window="
                  << item.window_frames << " block=" << item.block_frames
                  << " latency_samples=" << item.latency_frames
                  << " state_bytes=" << shifter.memory_bytes()
                  << " steady_tone_error_cents=" << cents << '\n';
    }
}

void test_wider_pitch_range_is_opt_in_and_per_instance() {
    tabletfx::PolyPitchShifter default_range(kSampleRate, 1);
    tabletfx::PolyPitchShifter wide_range(kSampleRate, 1, 24.0F);
    tabletfx::PolyPitchShifter scale_degree_range(kSampleRate, 1, 60.0F);
    require(default_range.max_shift_semitones() == 12.0F &&
                wide_range.max_shift_semitones() == 24.0F &&
                scale_degree_range.max_shift_semitones() == 60.0F,
            "a wider range must be opt-in for that processor instance only");

    for (const float semitones : {-24.0F, 24.0F}) {
        wide_range.reset();
        wide_range.set_pitch_semitones(semitones);
        require(wide_range.pitch_semitones() == semitones,
                "the opt-in instance must accept both two-octave endpoints");
        const double input_frequency = 220.0;
        const double expected = input_frequency *
            std::exp2(static_cast<double>(semitones) / 12.0);
        const auto output = render_tones(wide_range, {input_frequency});
        const double actual = peak_frequency_near(output, expected);
        const double cents = 1200.0 * std::log2(actual / expected);
        require(std::abs(cents) <= 45.0,
                "±24-semitone output deviates more than 45 cents on a steady tone");
        require(amplitude_near(output, expected) > 0.025,
                "±24-semitone output level is too weak for the focused test tone");

        constexpr std::array<double, 3> chord{220.0, 277.18263, 329.62756};
        wide_range.reset();
        const auto chord_output = render_tones(wide_range, {chord[0], chord[1], chord[2]});
        for (const double input_frequency : chord) {
            const double target = input_frequency *
                std::exp2(static_cast<double>(semitones) / 12.0);
            require(amplitude_near(chord_output, target) > 0.005,
                    "a polyphonic chord component was lost at a ±24-semitone endpoint");
        }
    }

    default_range.set_pitch_semitones(24.0F);
    require(default_range.pitch_semitones() == 12.0F,
            "existing processor instances must remain clamped to ±12");
    wide_range.set_pitch_semitones(std::numeric_limits<float>::infinity());
    require(wide_range.pitch_semitones() == 24.0F,
            "non-finite updates must preserve the last valid wide-range pitch");

    scale_degree_range.set_pitch_semitones(60.0F);
    require(scale_degree_range.pitch_semitones() == 60.0F,
            "the scale-degree profile must accept its +60-semitone limit");
    const auto extended_output = render_tones(scale_degree_range, {220.0});
    require(amplitude_near(extended_output, 7040.0) > 0.015,
            "the scale-degree profile must render its +60-semitone limit");
    scale_degree_range.set_pitch_semitones(-60.0F);
    require(scale_degree_range.pitch_semitones() == -60.0F,
            "the scale-degree profile must accept its -60-semitone limit");

    bool rejected = false;
    try {
        tabletfx::PolyPitchShifter invalid(kSampleRate, 1, 18.0F);
    } catch (const std::invalid_argument&) {
        rejected = true;
    }
    require(rejected,
            "only the documented 12- and opt-in 24-semitone profiles are valid");
}

void test_expression_position_mapping() {
    tabletfx::PolyPitchShifter shifter(kSampleRate, 1);

    shifter.set_pitch_semitones(4.0F);
    shifter.set_expression_position(12.0F, 0.0F);
    require(shifter.pitch_semitones() == 0.0F,
            "expression heel must map to unison");
    shifter.set_expression_position(12.0F, 0.5F);
    require(shifter.pitch_semitones() == 6.0F,
            "expression midpoint must map halfway to the positive target");
    shifter.set_expression_position(12.0F, 1.0F);
    require(shifter.pitch_semitones() == 12.0F,
            "expression toe must reach the positive target");

    shifter.set_expression_position(-12.0F, 0.5F);
    require(shifter.pitch_semitones() == -6.0F,
            "expression midpoint must map halfway to a negative target");
    shifter.set_expression_position(-12.0F, 1.0F);
    require(shifter.pitch_semitones() == -12.0F,
            "expression toe must reach a negative target");

    shifter.set_expression_position(24.0F, 0.5F);
    require(shifter.pitch_semitones() == 6.0F,
            "target must clamp to this instance range before interpolation");
    shifter.set_expression_position(-24.0F, 1.0F);
    require(shifter.pitch_semitones() == -12.0F,
            "reverse target beyond the instance range must clamp safely");
    shifter.set_expression_position(12.0F, -0.5F);
    require(shifter.pitch_semitones() == 0.0F,
            "expression position below zero must clamp to unison");
    shifter.set_expression_position(12.0F, 1.5F);
    require(shifter.pitch_semitones() == 12.0F,
            "expression position above one must clamp to the target");

    shifter.set_pitch_semitones(4.0F);
    shifter.set_expression_position(std::numeric_limits<float>::quiet_NaN(),
                                    0.5F);
    require(shifter.pitch_semitones() == 4.0F,
            "NaN target must preserve the last valid pitch");
    shifter.set_expression_position(12.0F,
                                    std::numeric_limits<float>::quiet_NaN());
    require(shifter.pitch_semitones() == 4.0F,
            "NaN position must preserve the last valid pitch");
    shifter.set_expression_position(
        std::numeric_limits<float>::infinity(), 1.0F);
    require(shifter.pitch_semitones() == 12.0F,
            "infinite positive target must saturate at the supported limit");
    shifter.set_expression_position(
        -std::numeric_limits<float>::infinity(), 1.0F);
    require(shifter.pitch_semitones() == -12.0F,
            "infinite negative target must saturate at the supported limit");
}

void test_pedal_sweep_matches_static_pitch_without_extra_state() {
    tabletfx::PolyPitchShifter pedal_mode(kSampleRate, 1, 24.0F);
    tabletfx::PolyPitchShifter static_mode(kSampleRate, 1, 24.0F);
    require(pedal_mode.memory_bytes() == static_mode.memory_bytes(),
            "expression control must not add shifter state or another processing path");

    for (const float position : {0.0F, 0.5F, 1.0F}) {
        pedal_mode.reset();
        static_mode.reset();
        pedal_mode.set_expression_position(12.0F, position);
        static_mode.set_pitch_semitones(12.0F * position);
        const auto pedal_output = render_tones(pedal_mode, {110.0, 220.0}, 1, 0.3);
        const auto static_output = render_tones(static_mode, {110.0, 220.0}, 1, 0.3);
        require(pedal_output.size() == static_output.size(),
                "pedal sweep and static render lengths differ");
        for (std::size_t i = 0; i < pedal_output.size(); ++i) {
            require(std::abs(pedal_output[i] - static_output[i]) <= 1.0e-6F,
                    "expression sweep output must match the equivalent static pitch");
        }
    }
}

void test_six_semitone_pitch_accuracy() {
    for (const float semitones : {-6.0F, 6.0F}) {
        tabletfx::PolyPitchShifter shifter(kSampleRate, 1);
        shifter.set_pitch_semitones(semitones);
        const auto output = render_tones(shifter, {220.0});
        const double expected = 220.0 * std::exp2(static_cast<double>(semitones) / 12.0);
        const double actual = peak_frequency_near(output, expected);
        const double cents = 1200.0 * std::log2(actual / expected);
        std::cout << "Pitch " << semitones << " semitones: " << actual
                  << " Hz (" << cents << " cents), target-bin amplitude "
                  << amplitude_near(output, expected) << '\n';
        require(std::abs(cents) <= 35.0,
                "steady tone deviates by more than 35 cents after pitch shifting");
        require(amplitude_near(output, expected) > 0.03,
                "shifted fundamental is too weak in the output");
    }
}

void test_chord_components_and_stereo_independence() {
    constexpr std::array<double, 3> chord{110.0, 164.81378, 220.0};
    tabletfx::PolyPitchShifter mono(kSampleRate, 1);
    mono.set_pitch_semitones(5.0F);
    const auto output = render_tones(mono, {chord[0], chord[1], chord[2]});
    bool chord_preserved = true;
    for (const double input_frequency : chord) {
        const double shifted = input_frequency * std::exp2(5.0 / 12.0);
        const double component = amplitude_near(output, shifted);
        std::cout << "Chord component " << input_frequency << " -> " << shifted
                  << " Hz: " << component << '\n';
        chord_preserved = chord_preserved && component > 0.02;
    }
    require(chord_preserved, "a chord tone was lost at its expected shifted frequency");

    for (const float semitones : {-6.0F, 6.0F}) {
        tabletfx::PolyPitchShifter shifted_chord(kSampleRate, 1);
        shifted_chord.set_pitch_semitones(semitones);
        const auto shifted_output = render_tones(
            shifted_chord, {chord[0], chord[1], chord[2]});
        for (const double input_frequency : chord) {
            const double target = input_frequency *
                std::exp2(static_cast<double>(semitones) / 12.0);
            require(amplitude_near(shifted_output, target) > 0.015,
                    "a required -6/+6 semitone chord component was lost");
        }
    }

    tabletfx::PolyPitchShifter stereo(kSampleRate, 2);
    stereo.set_pitch_semitones(7.0F);
    std::vector<float> stereo_output(48000 * 2);
    std::array<float, kBlockFrames * 2> block{};
    double left_phase = 0.0;
    double right_phase = 0.0;
    std::size_t offset = 0;
    while (offset < 48000) {
        for (std::size_t i = 0; i < kBlockFrames; ++i) {
            block[2 * i] = static_cast<float>(0.2 * std::sin(left_phase));
            block[2 * i + 1] = static_cast<float>(0.2 * std::sin(right_phase));
            left_phase += 2.0 * kPi * 220.0 / kSampleRate;
            right_phase += 2.0 * kPi * 330.0 / kSampleRate;
        }
        stereo.process(block, 2);
        std::copy(block.begin(), block.end(), stereo_output.begin() +
                  static_cast<std::ptrdiff_t>(offset * 2));
        offset += kBlockFrames;
    }
    const double left_target = 220.0 * std::exp2(7.0 / 12.0);
    const double right_target = 330.0 * std::exp2(7.0 / 12.0);
    require(amplitude_near(stereo_output, left_target, 0, 2) > 0.04,
            "left stereo pitch component is missing");
    require(amplitude_near(stereo_output, right_target, 1, 2) > 0.04,
            "right stereo pitch component is missing");
}

void test_process_does_not_allocate() {
    tabletfx::PolyPitchShifter shifter(kSampleRate, 2);
    shifter.set_pitch_semitones(-5.0F);
    shifter.set_level_db(-6.0F);
    std::array<float, kBlockFrames * 2> block{};
    for (std::size_t i = 0; i < block.size(); ++i) {
        block[i] = static_cast<float>(0.2 * std::sin(0.13 * static_cast<double>(i)));
    }
    for (int i = 0; i < 64; ++i) shifter.process(block, 2);

    allocation_count.store(0, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    constexpr std::array<std::size_t, 10> frame_counts{1, 7, 15, 31, 32, 33, 63, 64, 127, 128};
    for (int i = 0; i < 256; ++i) {
        const std::size_t frames = frame_counts[static_cast<std::size_t>(i) % frame_counts.size()];
        auto variable_block = std::span<float>(block.data(), frames * 2);
        shifter.set_expression_position(12.0F,
                                        static_cast<float>(i % 101) / 100.0F);
        shifter.process(variable_block, 2);
        for (float sample : variable_block) {
            if (!std::isfinite(sample)) {
                count_allocations.store(false, std::memory_order_release);
                throw std::runtime_error("irregular callback produced non-finite output");
            }
        }
    }
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0,
            "process() allocated after constructor warm-up");
}

void test_reset_matches_fresh_instance() {
    tabletfx::PolyPitchShifter reused(kSampleRate, 1);
    tabletfx::PolyPitchShifter fresh(kSampleRate, 1);
    reused.set_pitch_semitones(5.0F);
    fresh.set_pitch_semitones(5.0F);
    (void)render_tones(reused, {440.0}, 1, 0.25);
    reused.reset();

    const auto after_reset = render_tones(reused, {220.0}, 1, 0.75);
    const auto from_fresh = render_tones(fresh, {220.0}, 1, 0.75);
    require(after_reset.size() == from_fresh.size(),
            "reset comparison produced different output lengths");
    for (std::size_t i = 0; i < after_reset.size(); ++i) {
        if (std::abs(after_reset[i] - from_fresh[i]) > 1.0e-6F) {
            throw std::runtime_error("reset pitch state differs from a fresh instance");
        }
    }
}

void test_impulse_latency_is_bounded_by_reported_delay() {
    using Profile = tabletfx::PolyPitchShifterProfile;
    for (const auto profile : {Profile::EcoV1, Profile::BalancedV1,
                               Profile::HighQualityV1}) {
        tabletfx::PolyPitchShifter shifter(kSampleRate, 1, 12.0F, profile);
        const auto info = tabletfx::PolyPitchShifter::profile_info(profile);
        const std::size_t total_frames = info.analysis_window_samples +
            info.algorithmic_latency_samples + 4 * kBlockFrames;
        std::array<float, kBlockFrames> block{};
        std::vector<float> output(total_frames, 0.0F);
        for (std::size_t offset = 0; offset < total_frames;
             offset += kBlockFrames) {
            block.fill(0.0F);
            if (offset == 0) block[0] = 1.0F;
            shifter.process(block, 1);
            std::copy(block.begin(), block.end(),
                      output.begin() + static_cast<std::ptrdiff_t>(offset));
        }
        const auto first = std::find_if(output.begin(), output.end(), [](float value) {
            return std::abs(value) > 1.0e-7F;
        });
        const auto peak = std::max_element(output.begin(), output.end(), [](float lhs, float rhs) {
            return std::abs(lhs) < std::abs(rhs);
        });
        require(first != output.end(), "neutral pitch path lost the impulse");
        const auto first_sample =
            static_cast<std::size_t>(std::distance(output.begin(), first));
        const auto peak_sample =
            static_cast<std::size_t>(std::distance(output.begin(), peak));
        const auto reported_samples = info.algorithmic_latency_samples;
        require(first_sample >= info.processing_block_samples &&
                    first_sample <= reported_samples + info.processing_block_samples,
                "first pitch output fell outside the reported latency window");
        require(peak_sample >= reported_samples - info.processing_block_samples &&
                    peak_sample <= reported_samples +
                        2 * info.processing_block_samples,
                "neutral pitch impulse peak fell outside the reported latency window");
    }
}

void test_mix_range_default_and_aligned_dry_path() {
    tabletfx::PolyPitchShifter full_wet(kSampleRate, 1);
    tabletfx::PolyPitchShifter selected_full_wet(kSampleRate, 1);
    require(full_wet.mix() == 1.0F,
            "project Mix must default to 100% shifted signal");
    require(std::abs(full_wet.algorithmic_latency_ms() -
                     (1000.0F * 256.0F / kSampleRate)) < 0.01F,
            "adding Mix must not change reported shifter latency");

    selected_full_wet.set_mix(1.0F);
    require(selected_full_wet.mix() == 1.0F,
            "100% Mix should select the fully shifted signal");
    selected_full_wet.set_mix(0.25F);
    require(selected_full_wet.mix() == 0.25F,
            "Mix should use project-authored 0–100 percent units");
    selected_full_wet.set_mix(-1.0F);
    require(selected_full_wet.mix() == 0.0F,
            "Mix should clamp below zero");
    selected_full_wet.set_mix(2.0F);
    require(selected_full_wet.mix() == 1.0F,
            "Mix should clamp above 100 percent");
    selected_full_wet.set_mix(std::numeric_limits<float>::quiet_NaN());
    require(selected_full_wet.mix() == 1.0F,
            "non-finite Mix updates must preserve the last valid setting");

    constexpr std::size_t frames = 1024;
    std::array<float, frames> source{};
    for (std::size_t frame = 0; frame < frames; ++frame) {
        source[frame] = static_cast<float>(0.2 * std::sin(
            2.0 * 3.14159265358979323846 * 330.0 * frame / kSampleRate));
    }
    auto wet_output = source;
    auto dry_output = source;
    full_wet.process(wet_output, 1);
    selected_full_wet.set_mix(0.0F);
    selected_full_wet.process(dry_output, 1);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const float expected = frame < 256 ? 0.0F : source[frame - 256];
        require(std::abs(dry_output[frame] - expected) < 1.0e-7F,
                "0% Mix must return the original signal delayed by exactly 256 samples");
    }
}

void test_mixed_output_matches_aligned_wet_and_dry_and_allocates_nothing() {
    tabletfx::PolyPitchShifter wet(kSampleRate, 2);
    tabletfx::PolyPitchShifter dry(kSampleRate, 2);
    tabletfx::PolyPitchShifter mixed(kSampleRate, 2);
    dry.set_mix(0.0F);
    mixed.set_mix(0.5F);

    constexpr std::size_t total_samples = 8192;
    std::vector<float> source(total_samples);
    for (std::size_t frame = 0; frame < total_samples / 2; ++frame) {
        source[frame * 2] = static_cast<float>(0.2 * std::sin(
            2.0 * 3.14159265358979323846 * 220.0 * frame / kSampleRate));
        source[frame * 2 + 1] = static_cast<float>(0.15 * std::sin(
            2.0 * 3.14159265358979323846 * 330.0 * frame / kSampleRate));
    }
    auto wet_output = source;
    auto dry_output = source;
    auto mixed_output = source;
    wet.set_pitch_semitones(7.0F);
    dry.set_pitch_semitones(7.0F);
    mixed.set_pitch_semitones(7.0F);

    for (std::size_t offset = 0; offset < total_samples; offset += 1028) {
        const std::size_t count = std::min<std::size_t>(1028, total_samples - offset);
        wet.process(std::span<float>(wet_output).subspan(offset, count), 2);
        dry.process(std::span<float>(dry_output).subspan(offset, count), 2);
        mixed.process(std::span<float>(mixed_output).subspan(offset, count), 2);
    }

    for (std::size_t sample = 0; sample < total_samples; ++sample) {
        const float expected = 0.5F * (wet_output[sample] + dry_output[sample]);
        require(std::abs(mixed_output[sample] - expected) < 2.0e-6F,
                "50% Mix must average the time-aligned wet and original signals");
    }

    wet.reset();
    wet.set_pitch_semitones(7.0F);
    wet.set_mix(0.5F);
    std::array<float, 256> block{};
    allocation_count.store(0, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    wet.process(block, 2);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0,
            "Mix processing must not allocate on the audio thread");
}

void test_global_mix_offset_preserves_base_and_defaults_off() {
    tabletfx::PolyPitchShifter shifter(kSampleRate, 1);
    require(shifter.mix() == 1.0F && shifter.effective_mix() == 1.0F,
            "default Global Mix must preserve the 100% base Mix");
    require(!shifter.global_mix_enabled() &&
                shifter.global_mix_offset_percentage_points() == 0.0F,
            "Global Mix must default disabled with a zero offset");

    shifter.set_mix(0.5F);
    shifter.set_global_mix_offset_percentage_points(25.0F);
    require(shifter.mix() == 0.5F && shifter.effective_mix() == 0.5F,
            "a stored Global Mix offset must not apply while disabled");

    shifter.set_global_mix_enabled(true);
    require(shifter.mix() == 0.5F && shifter.effective_mix() == 0.75F,
            "enabled Global Mix must add percentage points to base Mix");

    shifter.set_mix(0.25F);
    require(shifter.mix() == 0.25F && shifter.effective_mix() == 0.5F,
            "changing base Mix must preserve the enabled offset separately");

    shifter.set_global_mix_enabled(false);
    require(shifter.mix() == 0.25F && shifter.effective_mix() == 0.25F &&
                shifter.global_mix_offset_percentage_points() == 25.0F,
            "disabling Global Mix must restore base Mix and retain its offset");
}

void test_global_mix_offset_bounds_and_non_finite_values() {
    tabletfx::PolyPitchShifter shifter(kSampleRate, 1);
    shifter.set_mix(0.75F);
    shifter.set_global_mix_enabled(true);

    shifter.set_global_mix_offset_percentage_points(100.0F);
    require(shifter.global_mix_offset_percentage_points() == 50.0F &&
                shifter.effective_mix() == 1.0F,
            "positive offset must clamp to +50 points and effective Mix to 100%");

    shifter.set_global_mix_offset_percentage_points(-100.0F);
    require(shifter.global_mix_offset_percentage_points() == -50.0F &&
                shifter.effective_mix() == 0.25F,
            "negative offset must clamp to -50 points");

    shifter.set_mix(0.25F);
    require(shifter.effective_mix() == 0.0F,
            "effective Mix must clamp the base-plus-offset result at zero");
    shifter.set_global_mix_offset_percentage_points(50.0F);
    require(shifter.effective_mix() == 0.75F,
            "positive offset must be added to the preserved base Mix");
    shifter.set_mix(0.75F);
    require(shifter.effective_mix() == 1.0F,
            "effective Mix must clamp the base-plus-offset result at one");

    shifter.set_global_mix_offset_percentage_points(
        std::numeric_limits<float>::quiet_NaN());
    require(shifter.global_mix_offset_percentage_points() == 50.0F &&
                shifter.effective_mix() == 1.0F,
            "NaN offset updates must preserve the previous valid value");
    shifter.set_global_mix_offset_percentage_points(
        std::numeric_limits<float>::infinity());
    require(shifter.global_mix_offset_percentage_points() == 50.0F &&
                shifter.effective_mix() == 1.0F,
            "infinite offset updates must preserve the previous valid value");
}

void test_global_mix_offset_matches_equivalent_static_mix() {
    tabletfx::PolyPitchShifter global(kSampleRate, 1);
    tabletfx::PolyPitchShifter static_mix(kSampleRate, 1);
    global.set_pitch_semitones(5.0F);
    static_mix.set_pitch_semitones(5.0F);
    global.set_mix(0.5F);
    global.set_global_mix_offset_percentage_points(25.0F);
    global.set_global_mix_enabled(true);
    static_mix.set_mix(0.75F);
    require(global.mix() == 0.5F && global.effective_mix() == 0.75F,
            "the Global Mix path must keep the base Mix while deriving effective Mix");

    std::array<float, 1024> global_output{};
    for (std::size_t i = 0; i < global_output.size(); ++i) {
        global_output[i] = static_cast<float>(0.2 * std::sin(
            2.0 * kPi * 220.0 * static_cast<double>(i) / kSampleRate));
    }
    auto static_output = global_output;
    global.process(global_output, 1);
    static_mix.process(static_output, 1);
    for (std::size_t i = 0; i < global_output.size(); ++i) {
        require(std::abs(global_output[i] - static_output[i]) <= 1.0e-6F,
                "Global Mix must render like the equivalent static base Mix");
    }
    require(std::abs(global.algorithmic_latency_ms() -
                     static_mix.algorithmic_latency_ms()) < 0.001F,
            "Global Mix must not change the pitch shifter latency path");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_neutral_default_latency_and_memory();
        test_versioned_profiles_report_latency_and_preserve_pitch_accuracy();
        test_post_mix_level_default_identity_and_sanitization();
        test_post_mix_level_positive_and_negative_gain();
        test_post_mix_level_partition_continuity();
        test_wider_pitch_range_is_opt_in_and_per_instance();
        test_expression_position_mapping();
        test_pedal_sweep_matches_static_pitch_without_extra_state();
        test_six_semitone_pitch_accuracy();
        test_chord_components_and_stereo_independence();
        test_process_does_not_allocate();
        test_reset_matches_fresh_instance();
        test_impulse_latency_is_bounded_by_reported_delay();
        test_mix_range_default_and_aligned_dry_path();
        test_mixed_output_matches_aligned_wet_and_dry_and_allocates_nothing();
        test_global_mix_offset_preserves_base_and_defaults_off();
        test_global_mix_offset_bounds_and_non_finite_values();
        test_global_mix_offset_matches_equivalent_static_mix();
        std::cout << "All polyphonic pitch-shifter tests passed\n";
        return 0;
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << "Polyphonic pitch-shifter test failed: " << error.what() << '\n';
        return 1;
    }
}
