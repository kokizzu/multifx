#include "tabletfx/effects/fractal_chromatic_pitch.hpp"
#include "tabletfx/effects/poly_pitch_shifter.hpp"

#include <algorithm>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <new>
#include <span>
#include <vector>

namespace {

std::atomic<bool> g_track_allocations{false};
std::atomic<std::size_t> g_tracked_allocations{0U};

} // namespace

void* operator new(std::size_t size) {
    if (g_track_allocations.load(std::memory_order_relaxed)) {
        g_tracked_allocations.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (g_track_allocations.load(std::memory_order_relaxed)) {
        g_tracked_allocations.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

using tabletfx::FractalChromaticPitch;
using tabletfx::FractalChromaticPitchBypassMode;
using tabletfx::FractalChromaticPitchMode;
using tabletfx::FractalChromaticPitchParameters;

constexpr float kSampleRate = 48000.0F;
constexpr float kPi = 3.14159265358979323846F;

FractalChromaticPitchParameters one_voice(float shift) {
    FractalChromaticPitchParameters parameters{};
    parameters.mode = FractalChromaticPitchMode::Dual;
    parameters.voices[0].enabled = true;
    parameters.voices[0].shift_semitones = shift;
    parameters.voices[0].detune_cents = 0.0F;
    parameters.voices[0].delay_ms = 0.0F;
    parameters.voices[0].level_db = 0.0F;
    parameters.voices[0].pan_percent = 0.0F;
    parameters.voices[1].enabled = false;
    parameters.mix = 1.0F;
    parameters.master_level_db = 0.0F;
    parameters.stereo_input = false;
    return parameters;
}

std::vector<float> sine(std::size_t frames, float frequency,
                        std::uint16_t channels = 1U) {
    std::vector<float> result(frames * channels, 0.0F);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const float sample = std::sin(2.0F * kPi * frequency *
                                      static_cast<float>(frame) / kSampleRate);
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            result[frame * channels + channel] = sample;
        }
    }
    return result;
}

float estimate_frequency(const std::vector<float>& samples,
                         std::size_t begin, std::size_t end,
                         std::uint16_t channels = 1U,
                         std::uint16_t channel = 0U) {
    std::size_t crossings = 0U;
    float previous = samples[begin * channels + channel];
    for (std::size_t frame = begin + 1U; frame < end; ++frame) {
        const float current = samples[frame * channels + channel];
        if (previous <= 0.0F && current > 0.0F) {
            ++crossings;
        }
        previous = current;
    }
    return static_cast<float>(crossings) * kSampleRate /
           static_cast<float>(end - begin);
}

float estimate_spectral_peak(const std::vector<float>& samples,
                             std::size_t begin, std::size_t end,
                             float minimum_hz, float maximum_hz,
                             std::uint16_t channels = 1U,
                             std::uint16_t channel = 0U) {
    double strongest_power = -1.0;
    float strongest_frequency = minimum_hz;
    constexpr float kResolutionHz = 0.25F;
    for (float frequency = minimum_hz; frequency <= maximum_hz;
         frequency += kResolutionHz) {
        const double omega = 2.0 * static_cast<double>(kPi) * frequency /
                             static_cast<double>(kSampleRate);
        const double coefficient = 2.0 * std::cos(omega);
        double previous = 0.0;
        double previous_previous = 0.0;
        for (std::size_t frame = begin; frame < end; ++frame) {
            const double input = samples[frame * channels + channel];
            const double current = input + coefficient * previous -
                                   previous_previous;
            previous_previous = previous;
            previous = current;
        }
        const double power = previous * previous +
                             previous_previous * previous_previous -
                             coefficient * previous * previous_previous;
        if (power > strongest_power) {
            strongest_power = power;
            strongest_frequency = frequency;
        }
    }
    return strongest_frequency;
}

float rms(const std::vector<float>& samples, std::size_t begin_frame,
          std::size_t end_frame, std::uint16_t channels = 1U) {
    double sum_squares = 0.0;
    const std::size_t begin = begin_frame * channels;
    const std::size_t end = end_frame * channels;
    for (std::size_t sample = begin; sample < end; ++sample) {
        const double value = samples[sample];
        sum_squares += value * value;
    }
    const std::size_t count = end - begin;
    return count == 0U
               ? 0.0F
               : static_cast<float>(std::sqrt(sum_squares / count));
}

double tone_amplitude_near(const std::vector<float>& samples,
                           double sample_rate, double target_hz,
                           std::size_t first_frame,
                           std::size_t end_frame) {
    constexpr double kTwoPi = 6.28318530717958647692;
    double best = 0.0;
    for (int offset_hz = -3; offset_hz <= 3; ++offset_hz) {
        const double frequency = target_hz + static_cast<double>(offset_hz);
        double real = 0.0;
        double imaginary = 0.0;
        for (std::size_t frame = first_frame; frame < end_frame; ++frame) {
            const double angle = kTwoPi * frequency *
                static_cast<double>(frame) / sample_rate;
            real += static_cast<double>(samples[frame]) * std::cos(angle);
            imaginary -= static_cast<double>(samples[frame]) * std::sin(angle);
        }
        const double count = static_cast<double>(end_frame - first_frame);
        best = std::max(best, 2.0 * std::hypot(real, imaginary) / count);
    }
    return best;
}

std::size_t first_nonzero_frame(const std::vector<float>& samples) {
    for (std::size_t frame = 0U; frame < samples.size(); ++frame) {
        if (std::abs(samples[frame]) > 1.0e-5F) return frame;
    }
    return samples.size();
}

std::vector<float> render_formant_test_signal(bool correction_enabled,
                                              float formant_shift_semitones) {
    constexpr std::size_t kFrames = 48000U;
    constexpr double kFundamentalHz = 220.0;
    constexpr double kTwoPi = 6.28318530717958647692;
    auto parameters = one_voice(12.0F);
    parameters.formant_correction_enabled = correction_enabled;
    parameters.formant_shift_semitones = formant_shift_semitones;
    FractalChromaticPitch effect(kSampleRate, parameters);

    std::vector<float> audio(kFrames, 0.0F);
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const double phase = kTwoPi * kFundamentalHz *
            static_cast<double>(frame) / static_cast<double>(kSampleRate);
        double input = 0.0;
        for (int harmonic = 1; harmonic <= 20; ++harmonic) {
            const double frequency = kFundamentalHz * harmonic;
            const double distance = (frequency - 850.0) / 180.0;
            const double amplitude = 0.03 / harmonic +
                0.20 * std::exp(-0.5 * distance * distance);
            input += amplitude * std::sin(phase * harmonic);
        }
        audio[frame] = static_cast<float>(input);
    }
    effect.process(audio, 1U);
    return audio;
}

void test_mix_zero_is_transparent() {
    FractalChromaticPitch effect(kSampleRate, one_voice(12.0F));
    auto parameters = one_voice(12.0F);
    parameters.mix = 0.0F;
    parameters.low_cut_hz = 1000.0F;
    parameters.high_cut_hz = 1000.0F;
    effect.set_parameters(parameters);
    std::vector<float> audio{0.25F, -0.5F, 0.75F, -0.125F};
    const auto original = audio;
    effect.process(audio, 1U);
    assert(audio == original);
}

void test_pitch_backend_and_fixed_profile_identity() {
    const auto profile = tabletfx::FractalChromaticPitch::profile_info();
    assert(profile.backend_id ==
           "tabletfx.stft-pitch-shift.rfft-phase-vocoder");
    assert(profile.backend_version ==
           "git-tree-9095a1f818252c327d74a69679e4bed3b367358c");
    assert(profile.profile_id == "stft-2048-window-128-block-64-hop-v1");
    assert(profile.analysis_window_samples == 2048U);
    assert(profile.processing_block_samples == 128U);
    assert(profile.analysis_hop_samples == 64U);
    assert(profile.algorithmic_latency_samples == 256U);
    const auto shifter_profile = tabletfx::PolyPitchShifter::profile_info();
    assert(profile.backend_id == shifter_profile.backend_id);
    assert(profile.backend_version == shifter_profile.backend_version);
    assert(profile.profile_id == shifter_profile.profile_id);
}

void test_selectable_pitch_profiles_rebuild_only_during_setup() {
    using Profile = tabletfx::PolyPitchShifterProfile;
    auto parameters = one_voice(12.0F);
    FractalChromaticPitch effect(kSampleRate, parameters, 2U, false);
    Profile configured_profile = Profile::BalancedV1;
    assert(effect.parameters().profile == configured_profile);
    const std::size_t balanced_memory = effect.memory_bytes();

    for (const auto profile : {Profile::EcoV1, Profile::HighQualityV1}) {
        auto realtime_parameters = effect.parameters();
        realtime_parameters.profile = profile;
        g_tracked_allocations.store(0U, std::memory_order_relaxed);
        g_track_allocations.store(true, std::memory_order_relaxed);
        const bool realtime_applied =
            effect.set_parameters_realtime(realtime_parameters);
        g_track_allocations.store(false, std::memory_order_relaxed);
        assert(!realtime_applied);
        assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
        assert(effect.parameters().profile == configured_profile);

        effect.set_parameters(realtime_parameters);
        assert(effect.parameters().profile == profile);
        configured_profile = profile;
        const auto info = FractalChromaticPitch::profile_info(profile);
        assert(info.profile_id ==
               tabletfx::PolyPitchShifter::profile_info(profile).profile_id);
        const std::size_t selected_memory = effect.memory_bytes();
        if (profile == Profile::EcoV1) {
            assert(selected_memory < balanced_memory);
        } else {
            assert(selected_memory > balanced_memory);
        }

        auto audio = sine(8192U, 110.0F);
        g_tracked_allocations.store(0U, std::memory_order_relaxed);
        g_track_allocations.store(true, std::memory_order_relaxed);
        effect.process(audio, 1U);
        g_track_allocations.store(false, std::memory_order_relaxed);
        assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
        for (const float sample : audio) assert(std::isfinite(sample));
    }

    auto invalid = effect.parameters();
    invalid.profile = static_cast<Profile>(255U);
    assert(FractalChromaticPitch::sanitize(invalid).profile ==
           Profile::BalancedV1);
}

void test_per_voice_mix_defaults_bounds_and_uses_aligned_dry_signal() {
    auto parameters = one_voice(12.0F);
    assert(parameters.voices[0].mix == 1.0F);

    auto out_of_bounds = parameters;
    out_of_bounds.voices[0].mix = -0.5F;
    out_of_bounds.voices[1].mix = 1.5F;
    out_of_bounds.voices[2].mix = std::numeric_limits<float>::quiet_NaN();
    const auto bounded = FractalChromaticPitch::sanitize(out_of_bounds);
    assert(bounded.voices[0].mix == 0.0F);
    assert(bounded.voices[1].mix == 1.0F);
    assert(bounded.voices[2].mix == 1.0F);

    auto dry_parameters = parameters;
    dry_parameters.voices[0].mix = 0.0F;
    auto half_parameters = parameters;
    half_parameters.voices[0].mix = 0.5F;
    auto wet_parameters = parameters;
    wet_parameters.voices[0].mix = 1.0F;

    FractalChromaticPitch dry_effect(kSampleRate, dry_parameters);
    FractalChromaticPitch half_effect(kSampleRate, half_parameters);
    FractalChromaticPitch wet_effect(kSampleRate, wet_parameters);
    auto dry = sine(48000U, 220.0F);
    auto half = dry;
    auto wet = dry;
    dry_effect.process(dry, 1U);
    half_effect.process(half, 1U);
    wet_effect.process(wet, 1U);

    double squared_error = 0.0;
    double squared_signal = 0.0;
    for (std::size_t frame = 6000U; frame < 45000U; ++frame) {
        const float expected = 0.5F * (dry[frame] + wet[frame]);
        const double error = static_cast<double>(half[frame] - expected);
        squared_error += error * error;
        squared_signal += static_cast<double>(expected) * expected;
    }
    const double relative_rms_error = std::sqrt(
        squared_error / std::max(squared_signal, 1.0e-20));
    assert(relative_rms_error < 1.0e-5);
}

void test_per_voice_mix_updates_ramp_for_five_ms_without_allocations() {
    constexpr std::size_t kSplitFrame = 8192U;
    constexpr std::size_t kRampFrames = 240U;
    auto dry_parameters = one_voice(12.0F);
    dry_parameters.voices[0].mix = 0.0F;
    auto wet_parameters = dry_parameters;
    wet_parameters.voices[0].mix = 1.0F;

    FractalChromaticPitch transitioning(kSampleRate, dry_parameters);
    FractalChromaticPitch dry_reference(kSampleRate, dry_parameters);
    FractalChromaticPitch wet_reference(kSampleRate, wet_parameters);
    auto source = sine(2U * kSplitFrame, 220.0F);
    auto changed = source;
    auto dry = source;
    auto wet = source;
    const auto first_changed = std::span<float>(changed).first(kSplitFrame);
    const auto first_dry = std::span<float>(dry).first(kSplitFrame);
    const auto first_wet = std::span<float>(wet).first(kSplitFrame);
    transitioning.process(first_changed, 1U);
    dry_reference.process(first_dry, 1U);
    wet_reference.process(first_wet, 1U);

    auto target_parameters = dry_parameters;
    target_parameters.voices[0].mix = 1.0F;
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    const bool updated = transitioning.set_parameters_realtime(
        target_parameters);
    transitioning.process(
        std::span<float>(changed).subspan(kSplitFrame), 1U);
    g_track_allocations.store(false, std::memory_order_relaxed);
    dry_reference.process(
        std::span<float>(dry).subspan(kSplitFrame), 1U);
    wet_reference.process(
        std::span<float>(wet).subspan(kSplitFrame), 1U);
    assert(updated);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);

    double ramp_error = 0.0;
    double ramp_signal = 0.0;
    for (std::size_t frame = 0U; frame < kRampFrames; ++frame) {
        const std::size_t index = kSplitFrame + frame;
        const float mix = static_cast<float>(frame + 1U) /
                          static_cast<float>(kRampFrames);
        const float expected = dry[index] + mix * (wet[index] - dry[index]);
        const double error = static_cast<double>(changed[index] - expected);
        ramp_error += error * error;
        ramp_signal += static_cast<double>(expected) * expected;
    }
    assert(std::sqrt(ramp_error / std::max(ramp_signal, 1.0e-20)) < 1.0e-5);
    for (std::size_t frame = kRampFrames; frame < kRampFrames + 1024U;
         ++frame) {
        const std::size_t index = kSplitFrame + frame;
        assert(std::abs(changed[index] - wet[index]) < 1.0e-6F);
    }
}

void test_input_gain_changes_only_the_wet_signal() {
    auto neutral_parameters = one_voice(0.0F);
    neutral_parameters.mix = 0.5F;
    auto boosted_parameters = neutral_parameters;
    boosted_parameters.input_gain_db = 6.0206F;
    auto neutral_wet_parameters = neutral_parameters;
    neutral_wet_parameters.mix = 1.0F;
    auto boosted_wet_parameters = neutral_wet_parameters;
    boosted_wet_parameters.input_gain_db = boosted_parameters.input_gain_db;
    auto neutral_dry_parameters = neutral_parameters;
    neutral_dry_parameters.mix = 0.0F;
    auto boosted_dry_parameters = neutral_dry_parameters;
    boosted_dry_parameters.input_gain_db = boosted_parameters.input_gain_db;

    FractalChromaticPitch neutral(kSampleRate, neutral_parameters);
    FractalChromaticPitch boosted(kSampleRate, boosted_parameters);
    FractalChromaticPitch neutral_wet(kSampleRate, neutral_wet_parameters);
    FractalChromaticPitch boosted_wet(kSampleRate, boosted_wet_parameters);
    FractalChromaticPitch neutral_dry(kSampleRate, neutral_dry_parameters);
    FractalChromaticPitch boosted_dry(kSampleRate, boosted_dry_parameters);
    assert(neutral.parameters().input_gain_db == 0.0F);
    assert(std::abs(boosted.parameters().input_gain_db - 6.0206F) < 1.0e-5F);
    assert(neutral.memory_bytes() == boosted.memory_bytes());

    const auto input = sine(8192U, 220.0F);
    auto neutral_audio = input;
    auto boosted_audio = input;
    auto neutral_wet_audio = input;
    auto boosted_wet_audio = input;
    auto neutral_dry_audio = input;
    auto boosted_dry_audio = input;
    neutral.process(neutral_audio, 1U);
    boosted.process(boosted_audio, 1U);
    neutral_wet.process(neutral_wet_audio, 1U);
    boosted_wet.process(boosted_wet_audio, 1U);
    neutral_dry.process(neutral_dry_audio, 1U);
    boosted_dry.process(boosted_dry_audio, 1U);

    float maximum_mix_linearity_error = 0.0F;
    float maximum_input_gain_difference = 0.0F;
    for (std::size_t frame = 512U; frame < input.size(); ++frame) {
        const float half_mix_gain_delta = boosted_audio[frame] - neutral_audio[frame];
        const float full_mix_gain_delta =
            0.5F * (boosted_wet_audio[frame] - neutral_wet_audio[frame]);
        maximum_mix_linearity_error = std::max(
            maximum_mix_linearity_error,
            std::abs(half_mix_gain_delta - full_mix_gain_delta));
        maximum_input_gain_difference = std::max(
            maximum_input_gain_difference, std::abs(full_mix_gain_delta));
    }
    assert(maximum_input_gain_difference > 1.0e-3F);
    assert(maximum_mix_linearity_error < 2.0e-6F);
    assert(neutral_dry_audio == input);
    assert(boosted_dry_audio == input);

    auto bounded_parameters = neutral_parameters;
    bounded_parameters.input_gain_db = -100.0F;
    neutral.set_parameters(bounded_parameters);
    assert(neutral.parameters().input_gain_db == -24.0F);
    bounded_parameters.input_gain_db = 100.0F;
    neutral.set_parameters(bounded_parameters);
    assert(neutral.parameters().input_gain_db == 12.0F);
    bounded_parameters.input_gain_db =
        std::numeric_limits<float>::quiet_NaN();
    neutral.set_parameters(bounded_parameters);
    assert(neutral.parameters().input_gain_db == 0.0F);

    auto realtime_parameters = one_voice(0.0F);
    FractalChromaticPitch realtime(kSampleRate, realtime_parameters);
    realtime_parameters.input_gain_db = 6.0F;
    assert(realtime.set_parameters_realtime(realtime_parameters));
    auto allocation_probe = sine(128U, 220.0F);
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    realtime.process(allocation_probe, 1U);
    g_track_allocations.store(false, std::memory_order_relaxed);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
}

void test_kill_dry_removes_only_the_direct_signal() {
    auto normal_parameters = one_voice(0.0F);
    normal_parameters.mix = 0.4F;
    auto kill_dry_parameters = normal_parameters;
    kill_dry_parameters.kill_dry = true;

    FractalChromaticPitch normal(kSampleRate, normal_parameters);
    FractalChromaticPitch kill_dry(kSampleRate, kill_dry_parameters);
    assert(!normal.parameters().kill_dry);
    assert(kill_dry.parameters().kill_dry);
    const std::size_t normal_memory_bytes = normal.memory_bytes();
    const std::size_t kill_dry_memory_bytes = kill_dry.memory_bytes();
    assert(normal_memory_bytes == kill_dry_memory_bytes);

    const auto input = sine(4096U, 220.0F);
    auto normal_audio = input;
    auto kill_dry_audio = input;
    normal.process(normal_audio, 1U);
    kill_dry.process(kill_dry_audio, 1U);

    float maximum_direct_difference_error = 0.0F;
    float maximum_wet_output = 0.0F;
    for (std::size_t frame = 512U; frame < input.size(); ++frame) {
        const float expected_removed_dry =
            (1.0F - normal_parameters.mix) * input[frame];
        maximum_direct_difference_error = std::max(
            maximum_direct_difference_error,
            std::abs((normal_audio[frame] - kill_dry_audio[frame]) -
                     expected_removed_dry));
        maximum_wet_output = std::max(
            maximum_wet_output, std::abs(kill_dry_audio[frame]));
    }
    assert(maximum_direct_difference_error < 1.0e-5F);
    assert(maximum_wet_output > 1.0e-3F);
    assert(kill_dry.memory_bytes() == kill_dry_memory_bytes);
}

void test_kill_dry_toggle_is_smoothed_without_adding_latency_or_allocations() {
    auto parameters = one_voice(0.0F);
    parameters.mix = 0.0F;
    FractalChromaticPitch effect(kSampleRate, parameters);
    std::vector<float> before_toggle(128U, 1.0F);
    effect.process(before_toggle, 1U);
    for (float sample : before_toggle) assert(sample == 1.0F);

    parameters.kill_dry = true;
    const std::size_t memory_before_toggle = effect.memory_bytes();
    assert(effect.set_parameters_realtime(parameters));
    assert(effect.memory_bytes() == memory_before_toggle);

    std::vector<float> fade(512U, 1.0F);
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    effect.process(fade, 1U);
    effect.reset();
    g_track_allocations.store(false, std::memory_order_relaxed);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);

    assert(fade.front() < 1.0F && fade.front() > 0.99F);
    assert(std::abs(fade[239U]) < 1.0e-6F);
    assert(std::abs(fade[240U]) < 1.0e-6F);
    for (std::size_t frame = 1U; frame < 240U; ++frame) {
        assert(fade[frame] <= fade[frame - 1U]);
        assert(std::abs((fade[frame - 1U] - fade[frame]) -
                        (1.0F / 240.0F)) < 1.0e-5F);
    }
    std::vector<float> after_reset(64U, 1.0F);
    effect.process(after_reset, 1U);
    for (float sample : after_reset) assert(std::abs(sample) < 1.0e-6F);
    assert(effect.memory_bytes() == memory_before_toggle);
}

void test_wet_low_and_high_cut_attenuate_their_bands() {
    {
        auto dry_parameters = one_voice(0.0F);
        FractalChromaticPitch dry_effect(kSampleRate, dry_parameters);
        auto cut_parameters = dry_parameters;
        cut_parameters.low_cut_hz = 1000.0F;
        FractalChromaticPitch cut_effect(kSampleRate, cut_parameters);
        auto dry_audio = sine(48000U, 440.0F);
        auto cut_audio = dry_audio;
        dry_effect.process(dry_audio, 1U);
        cut_effect.process(cut_audio, 1U);
        const float dry_rms = rms(dry_audio, 12000U, 48000U);
        const float cut_rms = rms(cut_audio, 12000U, 48000U);
        assert(dry_rms > 0.1F);
        assert(cut_rms < dry_rms * 0.65F);
    }
    {
        auto dry_parameters = one_voice(0.0F);
        FractalChromaticPitch dry_effect(kSampleRate, dry_parameters);
        auto cut_parameters = dry_parameters;
        cut_parameters.high_cut_hz = 1000.0F;
        FractalChromaticPitch cut_effect(kSampleRate, cut_parameters);
        auto dry_audio = sine(48000U, 4000.0F);
        auto cut_audio = dry_audio;
        dry_effect.process(dry_audio, 1U);
        cut_effect.process(cut_audio, 1U);
        const float dry_rms = rms(dry_audio, 12000U, 48000U);
        const float cut_rms = rms(cut_audio, 12000U, 48000U);
        assert(dry_rms > 0.1F);
        assert(cut_rms < dry_rms * 0.55F);
    }
}

void test_wet_filter_state_is_independent_per_stereo_channel() {
    auto parameters = one_voice(0.0F);
    parameters.stereo_input = true;
    parameters.voices[0].pan_percent = -100.0F;
    parameters.low_cut_hz = 500.0F;
    parameters.high_cut_hz = 5000.0F;
    FractalChromaticPitch effect(kSampleRate, parameters);
    std::vector<float> audio(4096U * 2U, 0.0F);
    for (std::size_t frame = 0U; frame < 4096U; ++frame) {
        audio[frame * 2U] = std::sin(
            2.0F * kPi * 440.0F * static_cast<float>(frame) / kSampleRate);
    }
    effect.process(audio, 2U);
    for (std::size_t frame = 0U; frame < 4096U; ++frame) {
        assert(std::abs(audio[frame * 2U + 1U]) < 1.0e-7F);
    }
}

void test_modes_and_delays_reuse_preallocated_storage() {
    auto parameters = one_voice(0.0F);
    FractalChromaticPitch effect(kSampleRate, parameters);
    const std::size_t reserved_bytes = effect.memory_bytes();
    auto realtime_quad = parameters;
    realtime_quad.mode = FractalChromaticPitchMode::Quad;
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    assert(effect.set_parameters_realtime(realtime_quad));
    assert(effect.parameters().mode == FractalChromaticPitchMode::Quad);

    auto quad_delay = realtime_quad;
    quad_delay.mode = FractalChromaticPitchMode::QuadDelay;
    quad_delay.voices[0].enabled = true;
    quad_delay.voices[0].delay_ms = 2000.0F;
    assert(effect.set_parameters_realtime(quad_delay));
    effect.set_parameters(parameters);
    g_track_allocations.store(false, std::memory_order_relaxed);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
    assert(effect.memory_bytes() == reserved_bytes);
    assert(effect.parameters().mode == FractalChromaticPitchMode::Dual);
}

void test_zero_shift_uses_project_stft_latency() {
    FractalChromaticPitch effect(kSampleRate, one_voice(0.0F));
    std::vector<float> audio(1024U, 0.0F);
    audio[0] = 1.0F;
    effect.process(audio, 1U);
    std::size_t first_nonzero = audio.size();
    for (std::size_t frame = 0U; frame < audio.size(); ++frame) {
        if (std::abs(audio[frame]) > 1.0e-5F) {
            first_nonzero = frame;
            break;
        }
    }
    assert(first_nonzero >= 192U && first_nonzero <= 256U);
    for (std::size_t frame = 0U; frame < first_nonzero; ++frame) {
        assert(std::abs(audio[frame]) <= 1.0e-5F);
    }
}

void test_shifted_impulse_stays_within_stft_window() {
    constexpr std::size_t kStftWindowFrames = 2048U;
    for (const float shift : {12.0F, -12.0F}) {
        FractalChromaticPitch effect(kSampleRate, one_voice(shift));
        std::vector<float> audio(2048U, 0.0F);
        audio[0] = 1.0F;
        effect.process(audio, 1U);
        std::size_t first_nonzero = audio.size();
        std::size_t last_nonzero = 0U;
        for (std::size_t frame = 0U; frame < audio.size(); ++frame) {
            if (std::abs(audio[frame]) > 1.0e-5F) {
                first_nonzero = std::min(first_nonzero, frame);
                last_nonzero = frame;
            }
        }
        assert(first_nonzero >= 192U);
        assert(first_nonzero < audio.size());
        assert(last_nonzero < kStftWindowFrames);
    }
}

void test_up_and_down_octave_tracking() {
    {
        FractalChromaticPitch effect(kSampleRate, one_voice(12.0F));
        auto audio = sine(48000U, 220.0F);
        effect.process(audio, 1U);
        const float measured = estimate_spectral_peak(
            audio, 12000U, 47000U, 400.0F, 480.0F);
        assert(std::abs(measured - 440.0F) < 4.0F);
    }
    {
        FractalChromaticPitch effect(kSampleRate, one_voice(-12.0F));
        auto audio = sine(48000U, 220.0F);
        effect.process(audio, 1U);
        const float measured = estimate_spectral_peak(
            audio, 12000U, 47000U, 90.0F, 130.0F);
        assert(std::abs(measured - 110.0F) < 3.0F);
    }
}

void test_per_voice_delay_and_quad_slot() {
    auto parameters = one_voice(0.0F);
    parameters.voices[0].delay_ms = 7.0F;
    parameters.mode = FractalChromaticPitchMode::Quad;
    parameters.voices[2].enabled = true;
    parameters.voices[2].shift_semitones = 12.0F;
    parameters.voices[2].level_db = -6.0F;
    FractalChromaticPitch configured(kSampleRate, parameters);
    assert(configured.parameters().mode == FractalChromaticPitchMode::Quad);
    assert(configured.parameters().voices[2].enabled);
    assert(configured.parameters().voices[0].delay_ms == 7.0F);

    parameters.voices[2].enabled = false;
    FractalChromaticPitch effect(kSampleRate, parameters);

    auto no_delay_parameters = parameters;
    no_delay_parameters.voices[0].delay_ms = 0.0F;
    FractalChromaticPitch no_delay(kSampleRate, no_delay_parameters);

    std::vector<float> audio(48000U, 0.0F);
    audio[0] = 1.0F;
    auto no_delay_audio = audio;
    effect.process(audio, 1U);
    no_delay.process(no_delay_audio, 1U);
    constexpr std::size_t kDelayFrames = 336U;
    for (std::size_t frame = 0U; frame < kDelayFrames; ++frame) {
        assert(std::abs(audio[frame]) < 1.0e-6F);
    }
    for (std::size_t frame = kDelayFrames; frame < audio.size(); ++frame) {
        assert(std::abs(audio[frame] - no_delay_audio[frame - kDelayFrames]) <
               1.0e-5F);
    }
}

void test_dual_and_quad_voice_delay_is_after_pitch_shifting() {
    constexpr std::size_t kDelayFrames = 336U;
    constexpr float kDelayMs = 7.0F;
    for (const auto mode : {FractalChromaticPitchMode::Dual,
                            FractalChromaticPitchMode::Quad}) {
        auto dry_parameters = one_voice(7.0F);
        dry_parameters.mode = mode;
        auto delayed_parameters = dry_parameters;
        delayed_parameters.voices[0].delay_ms = kDelayMs;

        FractalChromaticPitch dry(kSampleRate, dry_parameters);
        FractalChromaticPitch delayed(kSampleRate, delayed_parameters);
        if (delayed.memory_bytes() != dry.memory_bytes() ||
            dry.memory_bytes() < sizeof(dry) + 4U * 96002U * sizeof(float)) {
            std::fprintf(stderr,
                         "Preallocated maximum delay storage is not accounted consistently\n");
            std::abort();
        }
        auto dry_audio = sine(12000U, 220.0F);
        auto delayed_audio = dry_audio;
        dry.process(dry_audio, 1U);
        g_tracked_allocations.store(0U, std::memory_order_relaxed);
        g_track_allocations.store(true, std::memory_order_relaxed);
        delayed.process(delayed_audio, 1U);
        g_track_allocations.store(false, std::memory_order_relaxed);
        if (g_tracked_allocations.load(std::memory_order_relaxed) != 0U) {
            std::fprintf(stderr,
                         "Per-voice delay processing allocated memory\n");
            std::abort();
        }

        float maximum_error = 0.0F;
        for (std::size_t frame = kDelayFrames; frame < dry_audio.size(); ++frame) {
            maximum_error = std::max(
                maximum_error,
                std::abs(delayed_audio[frame] -
                         dry_audio[frame - kDelayFrames]));
        }
        if (maximum_error >= 1.0e-5F) {
            std::fprintf(stderr,
                         "Voice delay is not a post-shifter offset: mode=%u, max error=%g\n",
                         static_cast<unsigned>(mode), maximum_error);
            std::abort();
        }

        auto maximum_delay = delayed.parameters();
        maximum_delay.voices[0].delay_ms = 2000.0F;
        g_tracked_allocations.store(0U, std::memory_order_relaxed);
        g_track_allocations.store(true, std::memory_order_relaxed);
        const bool accepted_maximum =
            delayed.set_parameters_realtime(maximum_delay);
        g_track_allocations.store(false, std::memory_order_relaxed);
        if (!accepted_maximum ||
            g_tracked_allocations.load(std::memory_order_relaxed) != 0U) {
            std::fprintf(stderr,
                         "Realtime delay update failed at the preallocated maximum\n");
            std::abort();
        }

        auto within_capacity = delayed.parameters();
        within_capacity.voices[0].delay_ms = 1999.0F;
        g_tracked_allocations.store(0U, std::memory_order_relaxed);
        g_track_allocations.store(true, std::memory_order_relaxed);
        const bool accepted_reserved =
            delayed.set_parameters_realtime(within_capacity);
        g_track_allocations.store(false, std::memory_order_relaxed);
        if (!accepted_reserved ||
            g_tracked_allocations.load(std::memory_order_relaxed) != 0U) {
            std::fprintf(stderr,
                         "Realtime delay update failed below the preallocated maximum\n");
            std::abort();
        }
    }
}

void test_stereo_split_routes_dual_voices() {
    FractalChromaticPitchParameters parameters{};
    parameters.mode = FractalChromaticPitchMode::Dual;
    parameters.stereo_input = true;
    parameters.mix = 1.0F;
    for (std::size_t i = 0U; i < 2U; ++i) {
        parameters.voices[i].enabled = true;
        parameters.voices[i].shift_semitones = 0.0F;
        parameters.voices[i].level_db = 0.0F;
        parameters.voices[i].pan_percent = i == 0U ? -100.0F : 100.0F;
    }
    FractalChromaticPitch effect(kSampleRate, parameters);
    auto audio = sine(48000U, 220.0F, 2U);
    for (std::size_t frame = 0U; frame < 48000U; ++frame) {
        audio[frame * 2U + 1U] = std::sin(
            2.0F * kPi * 330.0F * static_cast<float>(frame) / kSampleRate);
    }
    effect.process(audio, 2U);
    const float left_hz = estimate_frequency(audio, 12000U, 47000U, 2U, 0U);
    const float right_hz = estimate_frequency(audio, 12000U, 47000U, 2U, 1U);
    assert(std::abs(left_hz - 220.0F) < 3.0F);
    assert(std::abs(right_hz - 330.0F) < 3.0F);
}

void test_stereo_split_routes_quad_voice_three_and_four() {
    FractalChromaticPitchParameters parameters{};
    parameters.mode = FractalChromaticPitchMode::Quad;
    parameters.stereo_input = true;
    parameters.mix = 1.0F;
    parameters.voices[2].enabled = true;
    parameters.voices[2].shift_semitones = 0.0F;
    parameters.voices[2].level_db = 0.0F;
    parameters.voices[2].pan_percent = -100.0F;
    parameters.voices[3].enabled = true;
    parameters.voices[3].shift_semitones = 0.0F;
    parameters.voices[3].level_db = 0.0F;
    parameters.voices[3].pan_percent = 100.0F;
    FractalChromaticPitch effect(kSampleRate, parameters);
    auto audio = sine(48000U, 220.0F, 2U);
    for (std::size_t frame = 0U; frame < 48000U; ++frame) {
        audio[frame * 2U + 1U] = std::sin(
            2.0F * kPi * 330.0F * static_cast<float>(frame) / kSampleRate);
    }
    effect.process(audio, 2U);
    assert(std::abs(estimate_frequency(audio, 12000U, 47000U, 2U, 0U) -
                    220.0F) < 3.0F);
    assert(std::abs(estimate_frequency(audio, 12000U, 47000U, 2U, 1U) -
                    330.0F) < 3.0F);
}

void test_processing_is_independent_of_callback_partitioning() {
    auto parameters = one_voice(7.0F);
    parameters.voices[1].enabled = true;
    parameters.voices[1].shift_semitones = -12.0F;
    parameters.voices[1].pan_percent = 45.0F;
    parameters.low_cut_hz = 250.0F;
    parameters.high_cut_hz = 8000.0F;
    FractalChromaticPitch whole_effect(kSampleRate, parameters);
    FractalChromaticPitch split_effect(kSampleRate, parameters);
    auto whole = sine(4096U, 147.0F);
    auto split = whole;
    whole_effect.process(whole, 1U);
    for (std::size_t begin = 0U; begin < split.size(); begin += 64U) {
        split_effect.process(std::span<float>(split).subspan(begin, 64U), 1U);
    }
    assert(whole == split);
}

void test_formant_controls_default_bounds_and_memory() {
    FractalChromaticPitch effect(kSampleRate, one_voice(12.0F));
    const auto defaults = effect.parameters();
    assert(!defaults.formant_correction_enabled);
    assert(defaults.formant_shift_semitones == 0.0F);
    const std::size_t memory_before = effect.memory_bytes();

    auto parameters = effect.parameters();
    parameters.formant_correction_enabled = true;
    parameters.formant_shift_semitones = 99.0F;
    assert(effect.set_parameters_realtime(parameters));
    assert(effect.parameters().formant_correction_enabled);
    assert(effect.parameters().formant_shift_semitones == 12.0F);

    parameters.formant_shift_semitones = -99.0F;
    assert(effect.set_parameters_realtime(parameters));
    assert(effect.parameters().formant_shift_semitones == -12.0F);

    parameters.formant_shift_semitones =
        std::numeric_limits<float>::quiet_NaN();
    assert(effect.set_parameters_realtime(parameters));
    assert(effect.parameters().formant_shift_semitones == 0.0F);
    assert(effect.memory_bytes() == memory_before);
}

void test_formant_shift_is_independent_of_pitch_shift() {
    const auto uncorrected = render_formant_test_signal(false, 0.0F);
    const auto uncorrected_with_formant_shift =
        render_formant_test_signal(false, 12.0F);
    const auto corrected = render_formant_test_signal(true, 0.0F);
    const auto corrected_and_shifted = render_formant_test_signal(true, 12.0F);
    assert(uncorrected == uncorrected_with_formant_shift);
    constexpr std::size_t kFirstFrame = 24000U;
    constexpr std::size_t kEndFrame = 48000U;
    for (const auto* output : {&uncorrected, &corrected,
                               &corrected_and_shifted}) {
        assert(std::abs(estimate_spectral_peak(
                            *output, kFirstFrame, kEndFrame, 400.0F, 500.0F) -
                        440.0F) < 3.0F);
    }

    const double uncorrected_at_880 = tone_amplitude_near(
        uncorrected, kSampleRate, 880.0, kFirstFrame, kEndFrame);
    const double uncorrected_at_1760 = tone_amplitude_near(
        uncorrected, kSampleRate, 1760.0, kFirstFrame, kEndFrame);
    const double corrected_at_880 = tone_amplitude_near(
        corrected, kSampleRate, 880.0, kFirstFrame, kEndFrame);
    const double corrected_at_1760 = tone_amplitude_near(
        corrected, kSampleRate, 1760.0, kFirstFrame, kEndFrame);
    const double moved_at_880 = tone_amplitude_near(
        corrected_and_shifted, kSampleRate, 880.0, kFirstFrame, kEndFrame);
    const double moved_at_1760 = tone_amplitude_near(
        corrected_and_shifted, kSampleRate, 1760.0, kFirstFrame, kEndFrame);
    assert(uncorrected_at_1760 > uncorrected_at_880 * 1.25);
    assert(corrected_at_880 > corrected_at_1760 * 1.25);
    assert(moved_at_1760 > moved_at_880 * 1.25);
}

void test_formant_controls_do_not_add_fixed_latency() {
    auto uncorrected_parameters = one_voice(12.0F);
    auto corrected_parameters = uncorrected_parameters;
    corrected_parameters.formant_correction_enabled = true;
    FractalChromaticPitch uncorrected(kSampleRate, uncorrected_parameters);
    FractalChromaticPitch corrected(kSampleRate, corrected_parameters);
    const std::size_t memory_before = corrected.memory_bytes();
    std::vector<float> uncorrected_impulse(2048U, 0.0F);
    std::vector<float> corrected_impulse(2048U, 0.0F);
    uncorrected_impulse[0] = 1.0F;
    corrected_impulse[0] = 1.0F;
    uncorrected.process(uncorrected_impulse, 1U);
    corrected.process(corrected_impulse, 1U);
    const std::size_t uncorrected_start =
        first_nonzero_frame(uncorrected_impulse);
    const std::size_t corrected_start = first_nonzero_frame(corrected_impulse);
    assert(uncorrected_start >= 192U && uncorrected_start <= 256U);
    assert(corrected_start == uncorrected_start);
    assert(corrected.memory_bytes() == memory_before);
}

void test_formant_controls_reach_every_active_voice() {
    auto parameters = FractalChromaticPitchParameters{};
    parameters.mode = FractalChromaticPitchMode::Quad;
    parameters.mix = 1.0F;
    parameters.formant_correction_enabled = true;
    parameters.formant_shift_semitones = 7.0F;
    constexpr std::array<float, 4U> shifts{7.0F, -5.0F, 12.0F, -12.0F};
    for (std::size_t voice = 0U; voice < parameters.voices.size(); ++voice) {
        parameters.voices[voice].enabled = true;
        parameters.voices[voice].shift_semitones = shifts[voice];
        parameters.voices[voice].delay_ms = 0.0F;
        parameters.voices[voice].feedback = 0.0F;
    }

    auto uncorrected_parameters = parameters;
    uncorrected_parameters.formant_correction_enabled = false;
    uncorrected_parameters.formant_shift_semitones = 0.0F;
    FractalChromaticPitch shared(kSampleRate, uncorrected_parameters);
    FractalChromaticPitch direct(kSampleRate, uncorrected_parameters);
    const std::size_t memory_before = shared.memory_bytes();
    auto shared_audio = sine(48000U, 220.0F);
    auto direct_audio = shared_audio;
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    assert(shared.set_parameters_realtime(parameters));
    for (std::size_t voice = 0U; voice < uncorrected_parameters.voices.size();
         ++voice) {
        assert(direct.set_voice_formant_controls_realtime(voice, true, 7.0F));
    }
    shared.process(shared_audio, 1U);
    direct.process(direct_audio, 1U);
    g_track_allocations.store(false, std::memory_order_relaxed);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
    assert(shared_audio == direct_audio);
    assert(shared.memory_bytes() == memory_before);
}

void test_parameter_bounds_and_nonfinite_audio() {
    FractalChromaticPitch effect(kSampleRate, one_voice(0.0F));
    auto parameters = one_voice(0.0F);
    parameters.voices[0].shift_semitones = 100.0F;
    parameters.voices[0].detune_cents = -300.0F;
    parameters.voices[0].delay_ms = 3000.0F;
    parameters.voices[0].level_db = 200.0F;
    parameters.voices[0].pan_percent = -200.0F;
    parameters.voices[0].feedback = 5.0F;
    parameters.lfo_rate_hz = 100.0F;
    parameters.lfo_tempo_bpm = 0.0F;
    parameters.lfo_tempo_beats = 100.0F;
    parameters.lfo_depth_cents = 100.0F;
    parameters.master_pan_scale = 5.0F;
    parameters.master_feedback_scale = -1.0F;
    parameters.master_pitch_scale = -5.0F;
    parameters.master_delay_scale = 4.0F;
    parameters.mix = std::numeric_limits<float>::quiet_NaN();
    parameters.low_cut_hz = -1.0F;
    parameters.high_cut_hz = 25000.0F;
    effect.set_parameters(parameters);
    const auto sanitized = effect.parameters();
    assert(sanitized.voices[0].shift_semitones == 24.0F);
    assert(sanitized.voices[0].detune_cents == -50.0F);
    assert(sanitized.voices[0].delay_ms == 2000.0F);
    assert(sanitized.voices[0].level_db == 12.0F);
    assert(sanitized.voices[0].pan_percent == -100.0F);
    assert(sanitized.voices[0].feedback == 0.9F);
    assert(sanitized.mix == 0.35F);
    assert(sanitized.lfo_rate_hz == 10.0F);
    assert(sanitized.lfo_tempo_bpm == 20.0F);
    assert(sanitized.lfo_tempo_beats == 16.0F);
    assert(sanitized.lfo_depth_cents == 50.0F);
    assert(sanitized.master_pan_scale == 2.0F);
    assert(sanitized.master_feedback_scale == 0.0F);
    assert(sanitized.master_pitch_scale == -2.0F);
    assert(sanitized.master_delay_scale == 2.0F);
    assert(sanitized.low_cut_hz == 0.0F);
    assert(sanitized.high_cut_hz == 20000.0F);

    std::vector<float> audio{std::numeric_limits<float>::quiet_NaN(),
                             std::numeric_limits<float>::infinity(),
                             100.0F, -100.0F};
    effect.process(audio, 1U);
    for (const float sample : audio) {
        assert(std::isfinite(sample));
        assert(std::abs(sample) <= 16.0F);
    }
}

void test_balance_defaults_bounds_and_stereo_dry_wet_without_latency() {
    FractalChromaticPitchParameters defaults{};
    assert(defaults.balance_percent == 0.0F);

    auto invalid = defaults;
    invalid.balance_percent = 150.0F;
    assert(FractalChromaticPitch::sanitize(invalid).balance_percent == 100.0F);
    invalid.balance_percent = -150.0F;
    assert(FractalChromaticPitch::sanitize(invalid).balance_percent == -100.0F);
    invalid.balance_percent = std::numeric_limits<float>::quiet_NaN();
    assert(FractalChromaticPitch::sanitize(invalid).balance_percent == 0.0F);

    constexpr std::size_t kFrames = 8192U;
    const auto render_stereo = [](float balance_percent, float mix) {
        auto parameters = one_voice(0.0F);
        parameters.mode = FractalChromaticPitchMode::Quad;
        parameters.stereo_input = true;
        parameters.voices[0].enabled = true;
        parameters.voices[0].level_db = 0.0F;
        parameters.voices[0].pan_percent = -100.0F;
        parameters.voices[1].enabled = true;
        parameters.voices[1].shift_semitones = 0.0F;
        parameters.voices[1].level_db = 0.0F;
        parameters.voices[1].pan_percent = 100.0F;
        parameters.mix = mix;
        parameters.balance_percent = balance_percent;
        FractalChromaticPitch effect(kSampleRate, parameters);
        std::vector<float> audio(kFrames * 2U);
        for (std::size_t frame = 0U; frame < kFrames; ++frame) {
            const float time = static_cast<float>(frame) / kSampleRate;
            audio[frame * 2U] = 0.2F * std::sin(2.0F * kPi * 220.0F * time);
            audio[frame * 2U + 1U] =
                0.2F * std::sin(2.0F * kPi * 330.0F * time);
        }
        effect.process(audio, 2U);
        return audio;
    };

    const auto dry_center = render_stereo(0.0F, 0.0F);
    const auto dry_left = render_stereo(-100.0F, 0.0F);
    const auto dry_right = render_stereo(100.0F, 0.0F);
    const auto wet_center = render_stereo(0.0F, 1.0F);
    const auto wet_left = render_stereo(-100.0F, 1.0F);
    const auto wet_right = render_stereo(100.0F, 1.0F);
    double wet_left_energy = 0.0;
    double wet_right_energy = 0.0;
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const auto offset = frame * 2U;
        assert(std::abs(dry_left[offset] - dry_center[offset]) < 1.0e-6F);
        assert(std::abs(dry_left[offset + 1U]) < 1.0e-6F);
        assert(std::abs(dry_right[offset]) < 1.0e-6F);
        assert(std::abs(dry_right[offset + 1U] - dry_center[offset + 1U]) <
               1.0e-6F);
        assert(std::abs(wet_left[offset] - wet_center[offset]) < 1.0e-6F);
        assert(std::abs(wet_left[offset + 1U]) < 1.0e-6F);
        assert(std::abs(wet_right[offset]) < 1.0e-6F);
        assert(std::abs(wet_right[offset + 1U] - wet_center[offset + 1U]) <
               1.0e-6F);
        if (frame >= 2048U) {
            wet_left_energy += static_cast<double>(wet_center[offset]) *
                               wet_center[offset];
            wet_right_energy += static_cast<double>(wet_center[offset + 1U]) *
                                wet_center[offset + 1U];
        }
    }
    assert(wet_left_energy > 1.0);
    assert(wet_right_energy > 1.0);

    auto mono_center_parameters = one_voice(0.0F);
    mono_center_parameters.mix = 0.0F;
    auto mono_balanced_parameters = mono_center_parameters;
    mono_balanced_parameters.balance_percent = 100.0F;
    FractalChromaticPitch mono_center(kSampleRate, mono_center_parameters);
    FractalChromaticPitch mono_balanced(kSampleRate, mono_balanced_parameters);
    auto mono_center_audio = sine(2048U, 220.0F);
    auto mono_balanced_audio = mono_center_audio;
    mono_center.process(mono_center_audio, 1U);
    mono_balanced.process(mono_balanced_audio, 1U);
    assert(mono_balanced_audio == mono_center_audio);

    auto immediate_parameters = one_voice(0.0F);
    immediate_parameters.mix = 0.0F;
    immediate_parameters.balance_percent = -100.0F;
    FractalChromaticPitch immediate(kSampleRate, immediate_parameters);
    std::array<float, 2U> impulse{1.0F, 0.5F};
    immediate.process(impulse, 2U);
    assert(impulse[0] == 1.0F && impulse[1] == 0.0F);
}

void test_block_level_is_neutral_bounded_smoothed_and_allocation_free() {
    FractalChromaticPitchParameters defaults{};
    assert(defaults.block_level_db == 0.0F);

    auto invalid = defaults;
    invalid.block_level_db = -30.0F;
    assert(FractalChromaticPitch::sanitize(invalid).block_level_db == -24.0F);
    invalid.block_level_db = 24.0F;
    assert(FractalChromaticPitch::sanitize(invalid).block_level_db == 12.0F);
    invalid.block_level_db = std::numeric_limits<float>::quiet_NaN();
    assert(FractalChromaticPitch::sanitize(invalid).block_level_db == 0.0F);

    auto parameters = one_voice(0.0F);
    parameters.mix = 0.0F;
    auto initial_level_parameters = parameters;
    initial_level_parameters.block_level_db = -6.0F;
    FractalChromaticPitch initial_level(kSampleRate,
                                        initial_level_parameters);
    std::array<float, 2U> initial_level_signal{0.25F, -0.125F};
    initial_level.process(initial_level_signal, 2U);
    constexpr float kMinusSixDbGain = 0.5011872336F;
    assert(std::abs(initial_level_signal[0] - 0.25F * kMinusSixDbGain) <
           1.0e-6F);
    assert(std::abs(initial_level_signal[1] + 0.125F * kMinusSixDbGain) <
           1.0e-6F);

    FractalChromaticPitch effect(kSampleRate, parameters);
    const std::size_t prepared_bytes = effect.memory_bytes();
    std::vector<float> unity(512U * 2U);
    for (std::size_t frame = 0U; frame < 512U; ++frame) {
        unity[frame * 2U] = 0.25F;
        unity[frame * 2U + 1U] = -0.125F;
    }
    const auto original = unity;
    effect.process(unity, 2U);
    assert(unity == original);

    parameters.block_level_db = -6.0F;
    std::vector<float> attenuated(512U * 2U);
    for (std::size_t frame = 0U; frame < 512U; ++frame) {
        attenuated[frame * 2U] = 0.25F;
        attenuated[frame * 2U + 1U] = -0.125F;
    }
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    assert(effect.set_parameters_realtime(parameters));
    effect.process(attenuated, 2U);
    g_track_allocations.store(false, std::memory_order_relaxed);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
    assert(effect.memory_bytes() == prepared_bytes);

    assert(attenuated[0] < 0.25F && attenuated[0] > 0.24F);
    assert(std::abs(attenuated[300U * 2U] - 0.25F * kMinusSixDbGain) <
           1.0e-6F);
    assert(std::abs(attenuated[300U * 2U + 1U] +
                    0.125F * kMinusSixDbGain) < 1.0e-6F);

    auto mono = std::vector<float>(512U, 0.25F);
    effect.reset();
    effect.process(mono, 1U);
    assert(std::abs(mono.back() - 0.25F * kMinusSixDbGain) < 1.0e-6F);
}

void test_global_mix_is_opt_in_bounded_and_preserves_base_mix() {
    FractalChromaticPitchParameters defaults{};
    assert(!defaults.global_mix_enabled);
    assert(defaults.global_mix_offset_percentage_points == 0.0F);

    auto invalid = defaults;
    invalid.global_mix_offset_percentage_points = 75.0F;
    assert(FractalChromaticPitch::sanitize(invalid)
               .global_mix_offset_percentage_points == 50.0F);
    invalid.global_mix_offset_percentage_points = -75.0F;
    assert(FractalChromaticPitch::sanitize(invalid)
               .global_mix_offset_percentage_points == -50.0F);
    invalid.global_mix_offset_percentage_points =
        std::numeric_limits<float>::quiet_NaN();
    assert(FractalChromaticPitch::sanitize(invalid)
               .global_mix_offset_percentage_points == 0.0F);

    auto offset_parameters = one_voice(0.0F);
    offset_parameters.mix = 0.35F;
    offset_parameters.global_mix_enabled = true;
    offset_parameters.global_mix_offset_percentage_points = 20.0F;
    auto explicit_parameters = offset_parameters;
    explicit_parameters.mix = 0.55F;
    explicit_parameters.global_mix_enabled = false;
    explicit_parameters.global_mix_offset_percentage_points = 0.0F;

    FractalChromaticPitch offset_effect(kSampleRate, offset_parameters);
    FractalChromaticPitch explicit_effect(kSampleRate, explicit_parameters);
    assert(offset_effect.parameters().mix == 0.35F);
    assert(offset_effect.parameters().global_mix_enabled);
    assert(offset_effect.parameters().global_mix_offset_percentage_points == 20.0F);
    assert(offset_effect.memory_bytes() == explicit_effect.memory_bytes());

    auto offset_audio = sine(48000U, 220.0F);
    auto explicit_audio = offset_audio;
    offset_effect.process(offset_audio, 1U);
    explicit_effect.process(explicit_audio, 1U);
    float maximum_equivalence_error = 0.0F;
    for (std::size_t sample = 0U; sample < offset_audio.size(); ++sample) {
        maximum_equivalence_error = std::max(
            maximum_equivalence_error,
            std::abs(offset_audio[sample] - explicit_audio[sample]));
    }
    assert(maximum_equivalence_error < 1.0e-6F);

    const auto verify_clamp_equivalence = [](float base_mix, float offset,
                                             float expected_mix) {
        auto offset_case = one_voice(0.0F);
        offset_case.mix = base_mix;
        offset_case.global_mix_enabled = true;
        offset_case.global_mix_offset_percentage_points = offset;
        auto explicit_case = offset_case;
        explicit_case.mix = expected_mix;
        explicit_case.global_mix_enabled = false;
        explicit_case.global_mix_offset_percentage_points = 0.0F;
        FractalChromaticPitch offset_processor(kSampleRate, offset_case);
        FractalChromaticPitch explicit_processor(kSampleRate, explicit_case);
        auto actual = sine(4096U, 220.0F);
        auto expected = actual;
        offset_processor.process(actual, 1U);
        explicit_processor.process(expected, 1U);
        assert(actual == expected);
    };
    verify_clamp_equivalence(0.8F, 50.0F, 1.0F);
    verify_clamp_equivalence(0.2F, -50.0F, 0.0F);

    auto changed_parameters = offset_parameters;
    changed_parameters.global_mix_offset_percentage_points = -50.0F;
    const std::size_t prepared_bytes = offset_effect.memory_bytes();
    auto allocation_probe = sine(512U, 220.0F, 2U);
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    assert(offset_effect.set_parameters_realtime(changed_parameters));
    offset_effect.process(allocation_probe, 2U);
    g_track_allocations.store(false, std::memory_order_relaxed);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
    assert(offset_effect.memory_bytes() == prepared_bytes);
}

void test_thru_bypass_is_exact_identity_and_allocation_free() {
    auto parameters = one_voice(12.0F);
    parameters.mix = 1.0F;
    parameters.block_level_db = -12.0F;
    parameters.balance_percent = 100.0F;
    parameters.bypass_mode = FractalChromaticPitchBypassMode::Thru;
    FractalChromaticPitch effect(kSampleRate, parameters);
    auto audio = sine(2048U, 220.0F, 2U);
    const auto input = audio;
    const std::size_t prepared_bytes = effect.memory_bytes();
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    effect.process_bypassed(audio, 2U);
    g_track_allocations.store(false, std::memory_order_relaxed);

    assert(audio == input);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
    assert(effect.memory_bytes() == prepared_bytes);

    auto invalid = parameters;
    invalid.bypass_mode = static_cast<FractalChromaticPitchBypassMode>(255U);
    assert(FractalChromaticPitch::sanitize(invalid).bypass_mode ==
           FractalChromaticPitchBypassMode::Thru);
}

void test_mute_fx_in_bypass_passes_dry_and_keeps_project_delay_tail() {
    auto parameters = one_voice(7.0F);
    parameters.mode = FractalChromaticPitchMode::QuadDelay;
    parameters.mix = 0.35F;
    parameters.input_gain_db = 12.0F;
    parameters.bypass_mode = FractalChromaticPitchBypassMode::MuteFxIn;
    parameters.voices[0].delay_ms = 100.0F;
    parameters.voices[0].feedback = 0.5F;
    FractalChromaticPitch warmed(kSampleRate, parameters);
    auto played = sine(24000U, 220.0F);
    warmed.process(played, 1U);

    auto dry_parameters = parameters;
    dry_parameters.voices[0].enabled = false;
    FractalChromaticPitch no_tail(kSampleRate, dry_parameters);
    auto input = sine(12000U, 330.0F);
    auto actual = input;
    auto expected = input;
    for (float& sample : expected) sample *= 0.65F;

    const std::size_t warmed_bytes = warmed.memory_bytes();
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    warmed.process_bypassed(actual, 1U);
    no_tail.process_bypassed(expected, 1U);
    g_track_allocations.store(false, std::memory_order_relaxed);

    double tail_energy = 0.0;
    for (std::size_t i = 0U; i < actual.size(); ++i) {
        assert(std::isfinite(actual[i]));
        const double difference =
            static_cast<double>(actual[i]) - expected[i];
        tail_energy += difference * difference;
    }
    assert(tail_energy > 1.0e-3);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
    assert(warmed.memory_bytes() == warmed_bytes);
}

void test_master_pitch_delay_pan_and_feedback_scaling() {
    {
        auto parameters = one_voice(12.0F);
        parameters.master_pitch_scale = 0.5F;
        FractalChromaticPitch effect(kSampleRate, parameters);
        auto audio = sine(48000U, 220.0F);
        effect.process(audio, 1U);
        const float measured = estimate_frequency(audio, 12000U, 47000U);
        assert(std::abs(measured - 311.127F) < 4.0F);
    }
    {
        auto parameters = one_voice(0.0F);
        parameters.voices[0].delay_ms = 4.0F;
        parameters.master_delay_scale = 2.0F;
        FractalChromaticPitch effect(kSampleRate, parameters);
        auto no_delay_parameters = parameters;
        no_delay_parameters.voices[0].delay_ms = 0.0F;
        FractalChromaticPitch no_delay(kSampleRate, no_delay_parameters);
        std::vector<float> audio(48000U, 0.0F);
        audio[0] = 1.0F;
        auto no_delay_audio = audio;
        effect.process(audio, 1U);
        no_delay.process(no_delay_audio, 1U);
        constexpr std::size_t kDelayFrames = 384U;
        for (std::size_t frame = 0U; frame < kDelayFrames; ++frame) {
            assert(std::abs(audio[frame]) < 1.0e-6F);
        }
        for (std::size_t frame = kDelayFrames; frame < audio.size(); ++frame) {
            assert(std::abs(audio[frame] - no_delay_audio[frame - kDelayFrames]) <
                   1.0e-5F);
        }
    }
    {
        FractalChromaticPitchParameters parameters{};
        parameters.mode = FractalChromaticPitchMode::Dual;
        parameters.mix = 1.0F;
        parameters.voices[0].enabled = true;
        parameters.voices[0].shift_semitones = 0.0F;
        parameters.voices[0].level_db = 0.0F;
        parameters.voices[0].pan_percent = 100.0F;
        parameters.voices[1].enabled = false;
        parameters.master_pan_scale = -1.0F;
        FractalChromaticPitch effect(kSampleRate, parameters);
        auto audio = sine(48000U, 220.0F, 2U);
        for (std::size_t frame = 0U; frame < 48000U; ++frame) {
            audio[frame * 2U + 1U] = audio[frame * 2U];
        }
        effect.process(audio, 2U);
        double left_square_sum = 0.0;
        double right_square_sum = 0.0;
        for (std::size_t frame = 12000U; frame < 47000U; ++frame) {
            left_square_sum += static_cast<double>(audio[frame * 2U]) *
                               static_cast<double>(audio[frame * 2U]);
            right_square_sum += static_cast<double>(audio[frame * 2U + 1U]) *
                                static_cast<double>(audio[frame * 2U + 1U]);
        }
        assert(left_square_sum > 0.1);
        assert(right_square_sum < left_square_sum * 1.0e-6);
    }
    {
        auto feedback_parameters = one_voice(0.0F);
        feedback_parameters.voices[1].enabled = true;
        feedback_parameters.voices[1].shift_semitones = 0.0F;
        feedback_parameters.voices[0].feedback = 0.8F;
        feedback_parameters.voices[1].feedback = 0.8F;
        feedback_parameters.master_feedback_scale = 0.0F;
        auto no_feedback_parameters = feedback_parameters;
        no_feedback_parameters.voices[0].feedback = 0.0F;
        no_feedback_parameters.voices[1].feedback = 0.0F;
        FractalChromaticPitch scaled_feedback(kSampleRate,
                                              feedback_parameters);
        FractalChromaticPitch no_feedback(kSampleRate,
                                          no_feedback_parameters);
        std::vector<float> scaled_audio(128U, 0.0F);
        std::vector<float> dry_audio(128U, 0.0F);
        scaled_audio[0] = dry_audio[0] = 1.0F;
        scaled_feedback.process(scaled_audio, 1U);
        no_feedback.process(dry_audio, 1U);
        assert(scaled_audio == dry_audio);
    }
}

void test_dual_feedback_crossfeeds_and_quad_ignores_it() {
    auto feedback_parameters = one_voice(0.0F);
    feedback_parameters.voices[1].enabled = true;
    feedback_parameters.voices[1].shift_semitones = 0.0F;
    feedback_parameters.voices[1].level_db = 0.0F;
    feedback_parameters.voices[0].feedback = 0.8F;
    feedback_parameters.voices[1].feedback = 0.8F;
    feedback_parameters.mix = 1.0F;

    auto dry_parameters = feedback_parameters;
    dry_parameters.voices[0].feedback = 0.0F;
    dry_parameters.voices[1].feedback = 0.0F;
    FractalChromaticPitch dual_with_feedback(kSampleRate,
                                              feedback_parameters);
    FractalChromaticPitch dual_without_feedback(kSampleRate, dry_parameters);
    std::vector<float> with_feedback(8192U, 0.0F);
    std::vector<float> without_feedback(8192U, 0.0F);
    with_feedback[0] = 1.0F;
    without_feedback[0] = 1.0F;
    dual_with_feedback.process(with_feedback, 1U);
    dual_without_feedback.process(without_feedback, 1U);
    float crossfeed_difference = 0.0F;
    for (std::size_t frame = 400U; frame < with_feedback.size(); ++frame) {
        crossfeed_difference = std::max(
            crossfeed_difference,
            std::abs(with_feedback[frame] - without_feedback[frame]));
    }
    assert(crossfeed_difference > 0.01F);

    feedback_parameters.mode = FractalChromaticPitchMode::Quad;
    dry_parameters.mode = FractalChromaticPitchMode::Quad;
    FractalChromaticPitch quad_with_ignored_feedback(kSampleRate,
                                                      feedback_parameters);
    FractalChromaticPitch quad_without_feedback(kSampleRate, dry_parameters);
    std::vector<float> quad_with(8192U, 0.0F);
    std::vector<float> quad_without(8192U, 0.0F);
    quad_with[0] = 1.0F;
    quad_without[0] = 1.0F;
    quad_with_ignored_feedback.process(quad_with, 1U);
    quad_without_feedback.process(quad_without, 1U);
    assert(quad_with == quad_without);
}

void test_dual_feedback_repeats_shifted_pitch_cumulatively_in_mono() {
    auto feedback_parameters = one_voice(12.0F);
    feedback_parameters.voices[1].enabled = true;
    feedback_parameters.voices[1].shift_semitones = 12.0F;
    feedback_parameters.voices[0].feedback = 0.8F;
    feedback_parameters.voices[1].feedback = 0.0F;
    feedback_parameters.voices[0].pan_percent = -100.0F;
    feedback_parameters.voices[1].pan_percent = 100.0F;
    feedback_parameters.stereo_input = false;
    feedback_parameters.mix = 1.0F;

    auto feedback_off_parameters = feedback_parameters;
    feedback_off_parameters.voices[0].feedback = 0.0F;
    FractalChromaticPitch with_feedback(kSampleRate, feedback_parameters);
    FractalChromaticPitch without_feedback(kSampleRate,
                                           feedback_off_parameters);
    auto repeated = sine(24000U, 110.0F, 2U);
    auto single_shift = repeated;
    with_feedback.process(repeated, 2U);
    without_feedback.process(single_shift, 2U);

    const auto tone_amplitude = [](const std::vector<float>& audio,
                                   std::size_t start, std::size_t end,
                                   float frequency_hz) {
        double real = 0.0;
        double imaginary = 0.0;
        const double angular_step = 2.0 * static_cast<double>(kPi) *
            static_cast<double>(frequency_hz) /
            static_cast<double>(kSampleRate);
        for (std::size_t frame = start; frame < end; ++frame) {
            const double phase = angular_step * static_cast<double>(frame);
            const double sample = static_cast<double>(audio[frame * 2U + 1U]);
            real += sample * std::cos(phase);
            imaginary -= sample * std::sin(phase);
        }
        return 2.0 * std::sqrt(real * real + imaginary * imaginary) /
               static_cast<double>(end - start);
    };

    constexpr std::size_t kMeasureStart = 4800U;
    constexpr std::size_t kMeasureEnd = 14400U;
    const double single_shift_440 = tone_amplitude(
        single_shift, kMeasureStart, kMeasureEnd, 440.0F);
    const double repeated_shift_440 = tone_amplitude(
        repeated, kMeasureStart, kMeasureEnd, 440.0F);
    if (!(repeated_shift_440 > 5.0e-6 &&
          repeated_shift_440 > single_shift_440 * 4.0)) {
        std::fprintf(stderr, "Dual feedback spectral amplitudes: 220=%g, 440 without=%g, 440 with=%g\n",
                     tone_amplitude(single_shift, kMeasureStart, kMeasureEnd,
                                    220.0F),
                     single_shift_440, repeated_shift_440);
        std::abort();
    }
}

void test_quad_chromatic_delay_feedback_repeats_post_shift_pitch() {
    auto feedback_parameters = one_voice(12.0F);
    feedback_parameters.mode = FractalChromaticPitchMode::QuadDelay;
    feedback_parameters.voices[0].delay_ms = 60.0F;
    feedback_parameters.voices[0].feedback = 0.5F;
    auto no_feedback_parameters = feedback_parameters;
    no_feedback_parameters.voices[0].feedback = 0.0F;

    FractalChromaticPitch with_feedback(kSampleRate, feedback_parameters);
    FractalChromaticPitch without_feedback(kSampleRate, no_feedback_parameters);
    constexpr std::size_t kFrames = 48000U;
    constexpr std::size_t kInputFrames = 12000U;
    auto input = sine(kInputFrames, 220.0F);
    input.resize(kFrames, 0.0F);
    auto repeated = input;
    auto single_pass = input;
    with_feedback.process(repeated, 1U);
    without_feedback.process(single_pass, 1U);

    float repeated_peak = 0.0F;
    float single_pass_tail_peak = 0.0F;
    for (std::size_t frame = 20000U; frame < 24000U; ++frame) {
        repeated_peak = std::max(repeated_peak, std::abs(repeated[frame]));
        single_pass_tail_peak = std::max(
            single_pass_tail_peak, std::abs(single_pass[frame]));
    }
    assert(repeated_peak > 1.0e-3F);
    assert(single_pass_tail_peak < 1.0e-6F);
    const float repeated_hz = estimate_frequency(repeated, 20000U, 24000U);
    assert(std::abs(repeated_hz - 440.0F) < 25.0F);
}

void test_quad_chromatic_delay_tempo_matches_manual_time() {
    auto manual_parameters = one_voice(7.0F);
    manual_parameters.mode = FractalChromaticPitchMode::QuadDelay;
    manual_parameters.voices[0].delay_ms = 500.0F;
    auto tempo_parameters = manual_parameters;
    tempo_parameters.voices[0].delay_ms = 0.0F;
    tempo_parameters.voices[0].delay_tempo_beats = 1.0F;
    tempo_parameters.lfo_tempo_bpm = 120.0F;

    FractalChromaticPitch manual(kSampleRate, manual_parameters);
    FractalChromaticPitch tempo(kSampleRate, tempo_parameters);
    auto manual_audio = sine(48000U, 147.0F);
    auto tempo_audio = manual_audio;
    manual.process(manual_audio, 1U);
    tempo.process(tempo_audio, 1U);
    assert(manual_audio == tempo_audio);
}

void test_quad_chromatic_delay_is_bounded_and_process_is_allocation_free() {
    auto parameters = one_voice(12.0F);
    parameters.mode = FractalChromaticPitchMode::QuadDelay;
    parameters.voices[0].delay_ms = 250.0F;
    parameters.voices[0].feedback = 0.65F;
    parameters.voices[0].delay_tempo_beats = 100.0F;
    FractalChromaticPitch effect(kSampleRate, parameters);
    assert(effect.parameters().mode == FractalChromaticPitchMode::QuadDelay);
    assert(effect.parameters().voices[0].delay_tempo_beats == 16.0F);
    assert(effect.memory_bytes() >= sizeof(effect) + 48000U * sizeof(float));

    auto audio = sine(128U, 220.0F, 2U);
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    effect.process(audio, 2U);
    effect.reset();
    g_track_allocations.store(false, std::memory_order_relaxed);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
}

void test_shared_lfo_uses_quadrature_voice_offsets() {
    FractalChromaticPitchParameters parameters{};
    parameters.mode = FractalChromaticPitchMode::Quad;
    parameters.stereo_input = true;
    parameters.mix = 1.0F;
    parameters.lfo_rate_hz = 1.0F;
    parameters.lfo_depth_cents = 50.0F;
    parameters.voices[0].enabled = true;
    parameters.voices[0].shift_semitones = 0.0F;
    parameters.voices[0].level_db = 0.0F;
    parameters.voices[0].pan_percent = -100.0F;
    parameters.voices[1].enabled = true;
    parameters.voices[1].shift_semitones = 0.0F;
    parameters.voices[1].level_db = 0.0F;
    parameters.voices[1].pan_percent = 100.0F;
    parameters.voices[2].enabled = false;
    parameters.voices[3].enabled = false;

    FractalChromaticPitch effect(kSampleRate, parameters);
    auto audio = sine(4800U, 220.0F, 2U);
    for (std::size_t frame = 0U; frame < 4800U; ++frame) {
        audio[frame * 2U + 1U] = std::sin(
            2.0F * kPi * 330.0F * static_cast<float>(frame) / kSampleRate);
    }
    effect.process(audio, 2U);

    const float voice_zero_hz = estimate_frequency(audio, 1200U, 4500U, 2U, 0U);
    const float voice_one_hz = estimate_frequency(audio, 1200U, 4500U, 2U, 1U);
    const float normalized_voice_zero = voice_zero_hz / 220.0F;
    const float normalized_voice_one = voice_one_hz / 330.0F;
    // Voice 2 starts at 90 degrees and therefore has a larger positive
    // detune than voice 1 during this initial part of the shared LFO cycle.
    assert(normalized_voice_one > normalized_voice_zero + 0.01F);
}

void test_lfo_tempo_sync_and_reset_are_repeatable() {
    auto free_parameters = one_voice(0.0F);
    free_parameters.lfo_rate_hz = 0.5F;
    free_parameters.lfo_depth_cents = 45.0F;
    auto synced_parameters = free_parameters;
    synced_parameters.lfo_tempo_bpm = 120.0F;
    synced_parameters.lfo_tempo_beats = 1.0F;

    FractalChromaticPitch free_effect(kSampleRate, free_parameters);
    FractalChromaticPitch synced_effect(kSampleRate, synced_parameters);
    auto free_audio = sine(9600U, 220.0F);
    auto synced_audio = free_audio;
    free_effect.process(free_audio, 1U);
    synced_effect.process(synced_audio, 1U);
    float maximum_difference = 0.0F;
    for (std::size_t sample = 0U; sample < free_audio.size(); ++sample) {
        maximum_difference = std::max(
            maximum_difference,
            std::abs(free_audio[sample] - synced_audio[sample]));
    }
    assert(maximum_difference > 0.01F);

    synced_effect.reset();
    auto replay = sine(9600U, 220.0F);
    synced_effect.process(replay, 1U);
    assert(replay == synced_audio);
}

void test_returning_quad_voice_cannot_replay_old_delay() {
    auto parameters = one_voice(0.0F);
    parameters.mode = FractalChromaticPitchMode::Quad;
    for (auto& voice : parameters.voices) voice.enabled = false;
    parameters.voices[2].enabled = true;
    parameters.voices[2].delay_ms = 10.0F;
    FractalChromaticPitch effect(kSampleRate, parameters);
    auto warm = sine(8192U, 220.0F);
    effect.process(warm, 1U);
    assert(rms(warm, 6144U, 8192U) > 1.0e-5F);
    parameters.mode = FractalChromaticPitchMode::Dual;
    assert(effect.set_parameters_realtime(parameters));
    parameters.mode = FractalChromaticPitchMode::Quad;
    assert(effect.set_parameters_realtime(parameters));
    std::vector<float> silence(2048U, 0.0F);
    effect.process(silence, 1U);
    assert(rms(silence, 0U, silence.size()) == 0.0F);
}

void test_wet_only_mode_changes_keep_shared_pitch_history() {
    auto parameters = one_voice(7.0F);
    parameters.mix = 1.0F;
    parameters.mode = FractalChromaticPitchMode::Quad;
    FractalChromaticPitch effect(kSampleRate, parameters);
    auto warm = sine(8192U, 220.0F, 2U);
    effect.process(warm, 2U);
    const auto bytes = effect.memory_bytes();
    for (auto mode : {FractalChromaticPitchMode::Dual,
                      FractalChromaticPitchMode::Quad,
                      FractalChromaticPitchMode::QuadDelay}) {
        parameters.mode = mode;
        auto block = sine(128U, 220.0F, 2U);
        g_tracked_allocations.store(0U, std::memory_order_relaxed);
        g_track_allocations.store(true, std::memory_order_relaxed);
        const bool accepted = effect.set_parameters_realtime(parameters);
        effect.process(block, 2U);
        g_track_allocations.store(false, std::memory_order_relaxed);
        assert(accepted);
        assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
        assert(effect.memory_bytes() == bytes);
        assert(rms(block, 0U, 128U, 2U) > 1.0e-5F);
    }
}

void test_process_and_reset_do_not_allocate() {
    FractalChromaticPitchParameters parameters{};
    parameters.mode = FractalChromaticPitchMode::Quad;
    parameters.lfo_depth_cents = 25.0F;
    parameters.low_cut_hz = 120.0F;
    parameters.high_cut_hz = 10000.0F;
    FractalChromaticPitch effect(kSampleRate, parameters);
    auto audio = sine(128U, 220.0F, 2U);
    g_tracked_allocations.store(0U, std::memory_order_relaxed);
    g_track_allocations.store(true, std::memory_order_relaxed);
    effect.process(audio, 2U);
    effect.reset();
    g_track_allocations.store(false, std::memory_order_relaxed);
    assert(g_tracked_allocations.load(std::memory_order_relaxed) == 0U);
}

void test_reset_replays_identically_and_memory_is_bounded() {
    auto parameters = one_voice(7.0F);
    parameters.low_cut_hz = 120.0F;
    parameters.high_cut_hz = 10000.0F;
    FractalChromaticPitch effect(kSampleRate, parameters);
    assert(effect.memory_bytes() >= sizeof(effect));
    assert(effect.memory_bytes() < 4U * 1024U * 1024U);
    auto first = sine(4096U, 196.0F);
    effect.process(first, 1U);
    effect.reset();
    auto second = sine(4096U, 196.0F);
    effect.process(second, 1U);
    assert(first == second);
}

} // namespace

int main() {
    test_mix_zero_is_transparent();
    test_pitch_backend_and_fixed_profile_identity();
    test_selectable_pitch_profiles_rebuild_only_during_setup();
    test_per_voice_mix_defaults_bounds_and_uses_aligned_dry_signal();
    test_per_voice_mix_updates_ramp_for_five_ms_without_allocations();
    test_input_gain_changes_only_the_wet_signal();
    test_wet_low_and_high_cut_attenuate_their_bands();
    test_wet_filter_state_is_independent_per_stereo_channel();
    test_modes_and_delays_reuse_preallocated_storage();
    test_zero_shift_uses_project_stft_latency();
    test_shifted_impulse_stays_within_stft_window();
    test_up_and_down_octave_tracking();
    test_per_voice_delay_and_quad_slot();
    test_dual_and_quad_voice_delay_is_after_pitch_shifting();
    test_stereo_split_routes_dual_voices();
    test_stereo_split_routes_quad_voice_three_and_four();
    test_processing_is_independent_of_callback_partitioning();
    test_formant_controls_default_bounds_and_memory();
    test_formant_shift_is_independent_of_pitch_shift();
    test_formant_controls_do_not_add_fixed_latency();
    test_formant_controls_reach_every_active_voice();
    test_parameter_bounds_and_nonfinite_audio();
    test_balance_defaults_bounds_and_stereo_dry_wet_without_latency();
    test_block_level_is_neutral_bounded_smoothed_and_allocation_free();
    test_global_mix_is_opt_in_bounded_and_preserves_base_mix();
    test_thru_bypass_is_exact_identity_and_allocation_free();
    test_mute_fx_in_bypass_passes_dry_and_keeps_project_delay_tail();
    test_master_pitch_delay_pan_and_feedback_scaling();
    test_dual_feedback_crossfeeds_and_quad_ignores_it();
    test_dual_feedback_repeats_shifted_pitch_cumulatively_in_mono();
    test_quad_chromatic_delay_feedback_repeats_post_shift_pitch();
    test_quad_chromatic_delay_tempo_matches_manual_time();
    test_quad_chromatic_delay_is_bounded_and_process_is_allocation_free();
    test_shared_lfo_uses_quadrature_voice_offsets();
    test_lfo_tempo_sync_and_reset_are_repeatable();
    test_returning_quad_voice_cannot_replay_old_delay();
    test_wet_only_mode_changes_keep_shared_pitch_history();
    test_process_and_reset_do_not_allocate();
    test_reset_replays_identically_and_memory_is_bounded();
    return 0;
}
