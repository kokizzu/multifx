#include "tabletfx/effects/chorus.hpp"
#include "tabletfx/audio/lfo1_controller.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

std::vector<float> sine_tone(float frequency_hz, std::size_t frames,
                             std::uint16_t channels = 1U) {
    constexpr double sample_rate = 48000.0;
    constexpr double pi = 3.14159265358979323846;
    std::vector<float> result(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float sample = 0.5F * static_cast<float>(std::sin(
            2.0 * pi * static_cast<double>(frequency_hz) *
            static_cast<double>(frame) / sample_rate));
        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            result[frame * channels + channel] = sample;
        }
    }
    return result;
}

double rms_after(std::span<const float> samples, std::size_t first_frame,
                 std::uint16_t channels = 1U) {
    double sum = 0.0;
    const std::size_t frames = samples.size() / channels;
    std::size_t count = 0U;
    for (std::size_t frame = first_frame; frame < frames; ++frame) {
        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            const double value = samples[frame * channels + channel];
            sum += value * value;
            ++count;
        }
    }
    return count == 0U ? 0.0 : std::sqrt(sum / static_cast<double>(count));
}

void test_defaults_bounds_and_memory() {
    tabletfx::Chorus chorus;
    const auto parameters = chorus.parameters();
    require(chorus.id() == "chorus", "chorus stable ID changed");
    require(parameters.rate_hz == 0.8F && parameters.base_delay_ms == 15.0F &&
                parameters.depth_ms == 7.0F && parameters.mix == 0.3F &&
                parameters.smoothing_ms == 10.0F && !parameters.tempo_sync &&
                parameters.tempo_bpm == 120.0F && parameters.number_of_voices == 1U &&
                parameters.minimum_delay_ms == 8.0F &&
                parameters.delay_range_ms == 14.0F &&
                parameters.low_cut_hz == 0.0F &&
                parameters.high_cut_hz == 0.0F &&
                parameters.stereo_width == 1.0F &&
                parameters.phase_reverse == tabletfx::ChorusPhaseReverse::None &&
                !parameters.global_mix_enabled &&
                parameters.global_mix_offset == 0.0F &&
                parameters.lfo_phase_degrees == 180.0F &&
                chorus.effective_rate_hz() == 0.8F,
            "sane chorus defaults changed");
    require(chorus.memory_bytes() == sizeof(chorus) + 8644U * sizeof(float),
            "stereo chorus storage estimate is inaccurate at 48 kHz");
    auto global_enabled_parameters = parameters;
    global_enabled_parameters.global_mix_enabled = true;
    global_enabled_parameters.global_mix_offset = 0.25F;
    tabletfx::Chorus global_enabled(48000.0F, 2, global_enabled_parameters);
    require(global_enabled.memory_bytes() == chorus.memory_bytes(),
            "global chorus mix allocated additional audio storage");

    tabletfx::ChorusParameters bounded;
    bounded.rate_hz = 100.0F;
    bounded.base_delay_ms = 30.0F;
    bounded.depth_ms = 12.0F;
    bounded.mix = -1.0F;
    bounded.smoothing_ms = 2000.0F;
    bounded.low_cut_hz = -10.0F;
    bounded.high_cut_hz = 30000.0F;
    bounded.stereo_width = 5.0F;
    bounded.phase_reverse = static_cast<tabletfx::ChorusPhaseReverse>(99U);
    chorus.set_parameters(bounded);
    const auto limits = chorus.parameters();
    require(limits.rate_hz == 8.0F && limits.base_delay_ms == 30.0F &&
                limits.depth_ms == 0.0F && limits.mix == 0.0F &&
                limits.smoothing_ms == 1000.0F &&
                limits.low_cut_hz == 0.0F &&
                limits.high_cut_hz == 20000.0F &&
                limits.stereo_width == 2.0F &&
                limits.phase_reverse == tabletfx::ChorusPhaseReverse::None,
            "chorus parameter bounds were not enforced");

    tabletfx::ChorusParameters output_rate_parameters;
    output_rate_parameters.rate_hz = 9.5F;
    tabletfx::Chorus output_rate(48000.0F, 2, output_rate_parameters, true);
    require(output_rate.parameters().rate_hz == 9.5F,
            "explicit output chorus rate range was not retained");

    bounded.rate_hz = std::numeric_limits<float>::quiet_NaN();
    bounded.base_delay_ms = std::numeric_limits<float>::infinity();
    bounded.depth_ms = std::numeric_limits<float>::quiet_NaN();
    bounded.mix = std::numeric_limits<float>::infinity();
    bounded.smoothing_ms = std::numeric_limits<float>::quiet_NaN();
    bounded.tempo_bpm = std::numeric_limits<float>::quiet_NaN();
    bounded.low_cut_hz = std::numeric_limits<float>::quiet_NaN();
    bounded.high_cut_hz = std::numeric_limits<float>::infinity();
    bounded.stereo_width = std::numeric_limits<float>::quiet_NaN();
    chorus.set_parameters(bounded);
    const auto finite = chorus.parameters();
    require(finite.rate_hz == 0.8F && finite.base_delay_ms == 15.0F &&
                finite.depth_ms <= 7.0F && finite.mix == 0.3F &&
                finite.smoothing_ms == 10.0F && finite.tempo_bpm == 120.0F &&
                finite.low_cut_hz == 0.0F && finite.high_cut_hz == 0.0F &&
                finite.stereo_width == 1.0F,
            "non-finite chorus parameters did not use safe defaults");
}

void test_global_mix_offset_bounds_and_base_preservation() {
    tabletfx::ChorusParameters parameters;
    parameters.mix = 0.3F;
    parameters.smoothing_ms = 0.0F;
    parameters.global_mix_enabled = true;
    parameters.global_mix_offset = 0.2F;
    tabletfx::Chorus adjusted(48000.0F, 1U, parameters);
    require(adjusted.parameters().mix == 0.3F &&
                adjusted.parameters().global_mix_offset == 0.2F &&
                adjusted.current_mix() == 0.5F,
            "global mix offset was not added as percentage points to the base mix");

    parameters.mix = 0.8F;
    parameters.global_mix_offset = 4.0F;
    tabletfx::Chorus upper(48000.0F, 1U, parameters);
    require(upper.parameters().mix == 0.8F &&
                upper.parameters().global_mix_offset == 0.5F &&
                upper.current_mix() == 1.0F,
            "global mix did not clamp the offset to +0.5 and effective mix to 1");

    parameters.mix = 0.2F;
    parameters.global_mix_offset = -4.0F;
    tabletfx::Chorus lower(48000.0F, 1U, parameters);
    require(lower.parameters().mix == 0.2F &&
                lower.parameters().global_mix_offset == -0.5F &&
                lower.current_mix() == 0.0F,
            "global mix did not clamp the offset to -0.5 and effective mix to 0");

    parameters.global_mix_offset = std::numeric_limits<float>::quiet_NaN();
    tabletfx::Chorus non_finite(48000.0F, 1U, parameters);
    require(non_finite.parameters().mix == 0.2F &&
                non_finite.parameters().global_mix_offset == 0.0F &&
                non_finite.current_mix() == 0.2F,
            "non-finite global mix offset did not fall back to zero");

    parameters.global_mix_enabled = false;
    parameters.global_mix_offset = 0.5F;
    tabletfx::Chorus disabled(48000.0F, 1U, parameters);
    require(disabled.parameters().global_mix_offset == 0.5F &&
                disabled.parameters().mix == 0.2F &&
                disabled.current_mix() == 0.2F,
            "disabled global mix offset changed the stored or effective base mix");
}

void test_global_mix_offset_smooth_retarget() {
    tabletfx::ChorusParameters parameters;
    parameters.mix = 0.3F;
    parameters.smoothing_ms = 10.0F;
    tabletfx::Chorus chorus(48000.0F, 1U, parameters);

    parameters.global_mix_enabled = true;
    parameters.global_mix_offset = 0.2F;
    chorus.set_parameters(parameters);
    require(chorus.parameters().mix == 0.3F &&
                std::abs(chorus.current_mix() - 0.3F) < 1.0e-7F,
            "global mix setting jumped instead of starting a smoothed ramp");
    std::array<float, 240U> silence{};
    chorus.process(silence, 1U);
    require(std::abs(chorus.current_mix() - 0.4F) < 2.0e-5F,
            "global mix offset did not ramp toward the effective target");

    parameters.global_mix_offset = 0.4F;
    chorus.set_parameters(parameters);
    require(std::abs(chorus.current_mix() - 0.4F) < 2.0e-5F,
            "retargeting a global mix ramp caused an immediate level jump");
    chorus.process(silence, 1U);
    require(std::abs(chorus.current_mix() - 0.55F) < 2.0e-5F,
            "mid-ramp global mix retarget did not ramp from its current value");
    chorus.process(silence, 1U);
    require(std::abs(chorus.current_mix() - 0.7F) < 2.0e-5F,
            "retargeted global mix did not reach base plus offset");

    parameters.global_mix_enabled = false;
    chorus.set_parameters(parameters);
    require(std::abs(chorus.current_mix() - 0.7F) < 2.0e-5F,
            "disabling global mix changed the level before its smoothing ramp");
    std::array<float, 480U> full_ramp{};
    chorus.process(full_ramp, 1U);
    require(std::abs(chorus.current_mix() - 0.3F) < 2.0e-5F,
            "disabling global mix did not smoothly return to the stored base mix");
}

void test_project_authored_tone_master_controls() {
    constexpr std::size_t frames = 48000U;
    constexpr std::size_t steady_start = 4800U;

    tabletfx::ChorusParameters low_cut_parameters;
    low_cut_parameters.mix = 0.0F;
    low_cut_parameters.smoothing_ms = 0.0F;
    low_cut_parameters.low_cut_hz = 200.0F;
    tabletfx::Chorus low_cut(48000.0F, 1U, low_cut_parameters);
    auto low_tone = sine_tone(40.0F, frames);
    auto mid_tone = sine_tone(1000.0F, frames);
    const double low_tone_input = rms_after(low_tone, steady_start);
    const double mid_tone_input = rms_after(mid_tone, steady_start);
    low_cut.process(low_tone, 1U);
    low_cut.reset();
    low_cut.process(mid_tone, 1U);
    require(rms_after(low_tone, steady_start) < low_tone_input * 0.4,
            "project low cut did not attenuate frequencies below its setting");
    require(rms_after(mid_tone, steady_start) > mid_tone_input * 0.9,
            "project low cut altered frequencies well above its setting");

    tabletfx::ChorusParameters high_cut_parameters;
    high_cut_parameters.mix = 0.0F;
    high_cut_parameters.smoothing_ms = 0.0F;
    high_cut_parameters.high_cut_hz = 2000.0F;
    tabletfx::Chorus high_cut(48000.0F, 1U, high_cut_parameters);
    auto high_tone = sine_tone(10000.0F, frames);
    auto low_mid_tone = sine_tone(200.0F, frames);
    const double high_tone_input = rms_after(high_tone, steady_start);
    const double low_mid_tone_input = rms_after(low_mid_tone, steady_start);
    high_cut.process(high_tone, 1U);
    high_cut.reset();
    high_cut.process(low_mid_tone, 1U);
    require(rms_after(high_tone, steady_start) < high_tone_input * 0.4,
            "project high cut did not attenuate frequencies above its setting");
    require(rms_after(low_mid_tone, steady_start) > low_mid_tone_input * 0.9,
            "project high cut altered frequencies well below its setting");

    tabletfx::ChorusParameters width_parameters;
    width_parameters.mix = 0.0F;
    width_parameters.smoothing_ms = 0.0F;
    width_parameters.stereo_width = 0.0F;
    tabletfx::Chorus mono_width(48000.0F, 2U, width_parameters);
    std::array<float, 2U> collapsed{0.8F, -0.2F};
    mono_width.process(collapsed, 2U);
    require(std::abs(collapsed[0] - 0.3F) < 1.0e-6F &&
                std::abs(collapsed[1] - 0.3F) < 1.0e-6F,
            "zero stereo width did not collapse the signal to its mid channel");

    width_parameters.stereo_width = 2.0F;
    tabletfx::Chorus widened(48000.0F, 2U, width_parameters);
    std::array<float, 2U> wide{0.8F, -0.2F};
    widened.process(wide, 2U);
    require(std::abs((wide[0] - wide[1]) - 2.0F) < 1.0e-6F &&
                std::abs((wide[0] + wide[1]) - 0.6F) < 1.0e-6F,
            "stereo width must scale only the side signal");
}

void test_minimum_delay_range_bounds_and_legacy_center_depth() {
    tabletfx::Chorus chorus;
    auto bounded = chorus.parameters();
    bounded.minimum_delay_ms = 0.0F;
    bounded.delay_range_ms = 0.0F;
    chorus.set_parameters(bounded);
    require(chorus.parameters().minimum_delay_ms == 0.1F &&
                chorus.parameters().delay_range_ms == 1.0F,
            "minimum delay/range lower bounds were not enforced");
    bounded = chorus.parameters();
    bounded.minimum_delay_ms = 100.0F;
    bounded.delay_range_ms = 100.0F;
    chorus.set_parameters(bounded);
    require(chorus.parameters().minimum_delay_ms == 50.0F &&
                chorus.parameters().delay_range_ms == 40.0F,
            "minimum delay/range upper bounds were not enforced");

    tabletfx::ChorusParameters legacy;
    legacy.rate_hz = 1.25F;
    legacy.base_delay_ms = 12.0F;
    legacy.depth_ms = 5.0F;
    legacy.mix = 0.65F;
    legacy.smoothing_ms = 0.0F;
    tabletfx::ChorusParameters canonical = legacy;
    canonical.minimum_delay_ms = 7.0F;
    canonical.delay_range_ms = 10.0F;
    canonical.base_delay_ms = 15.0F;
    canonical.depth_ms = 7.0F;
    tabletfx::Chorus legacy_chorus(48000.0F, 2, legacy);
    tabletfx::Chorus canonical_chorus(48000.0F, 2, canonical);
    require(legacy_chorus.parameters().minimum_delay_ms == 7.0F &&
                legacy_chorus.parameters().delay_range_ms == 10.0F &&
                legacy_chorus.parameters().base_delay_ms == 12.0F &&
                legacy_chorus.parameters().depth_ms == 5.0F,
            "legacy center/depth did not map to minimum/range");
    std::vector<float> source(4096U);
    for (std::size_t frame = 0; frame < source.size() / 2U; ++frame) {
        const float sample = 0.3F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 330.0 *
            static_cast<double>(frame) / 48000.0));
        source[frame * 2U] = sample;
        source[frame * 2U + 1U] = -sample * 0.4F;
    }
    auto legacy_output = source;
    auto canonical_output = source;
    legacy_chorus.process(legacy_output, 2);
    canonical_chorus.process(canonical_output, 2);
    require(legacy_output == canonical_output,
            "legacy center/depth and equivalent minimum/range audio differ");
}

void test_minimum_and_maximum_sweep_timing() {
    tabletfx::ChorusParameters minimum_parameters;
    minimum_parameters.rate_hz = 0.05F;
    minimum_parameters.minimum_delay_ms = 0.1F;
    minimum_parameters.delay_range_ms = 1.0F;
    minimum_parameters.mix = 1.0F;
    minimum_parameters.smoothing_ms = 0.0F;
    tabletfx::Chorus minimum(8000.0F, 1, minimum_parameters);
    std::vector<float> to_minimum(120000U, 0.0F);
    minimum.process(to_minimum, 1);
    std::array<float, 1> impulse{1.0F};
    minimum.process(impulse, 1);
    std::array<float, 4> minimum_response{};
    minimum.process(minimum_response, 1);
    require(std::abs(minimum_response[0] - 1.0F) < 1.0e-5F,
            "0.1 ms minimum-delay sweep did not reach the one-sample floor");

    tabletfx::ChorusParameters maximum_parameters;
    maximum_parameters.rate_hz = 0.05F;
    maximum_parameters.minimum_delay_ms = 50.0F;
    maximum_parameters.delay_range_ms = 40.0F;
    maximum_parameters.mix = 1.0F;
    maximum_parameters.smoothing_ms = 0.0F;
    tabletfx::Chorus maximum(8000.0F, 1, maximum_parameters);
    std::vector<float> to_maximum(40000U, 0.0F);
    maximum.process(to_maximum, 1);
    std::array<float, 1> maximum_impulse{1.0F};
    maximum.process(maximum_impulse, 1);
    std::array<float, 730> maximum_response{};
    maximum.process(maximum_response, 1);
    const auto peak = std::max_element(
        maximum_response.begin(), maximum_response.end(),
        [](float left, float right) { return std::abs(left) < std::abs(right); });
    const std::size_t peak_frame = static_cast<std::size_t>(
        peak - maximum_response.begin()) + 1U;
    require(peak_frame >= 718U && peak_frame <= 722U && *peak > 0.7F,
            "50 ms minimum plus 40 ms range peak was at frame " +
                std::to_string(peak_frame) + " with value " +
                std::to_string(*peak));
}

void test_project_right_delay_width_moves_toward_one_ms() {
    const auto first_nonzero_frame = [](float width_percent) {
        tabletfx::ChorusParameters parameters;
        parameters.rate_hz = 0.05F;
        parameters.minimum_delay_ms = 8.0F;
        parameters.delay_range_ms = 2.0F;
        parameters.mix = 1.0F;
        parameters.smoothing_ms = 0.0F;
        parameters.lfo_phase_degrees = 0.0F;
        parameters.right_delay_width_percent = width_percent;
        tabletfx::Chorus chorus(48000.0F, 2U, parameters);
        std::vector<float> audio(480U * 2U, 0.0F);
        audio[0U] = 1.0F;
        audio[1U] = 1.0F;
        chorus.process(audio, 2U);
        std::array<std::size_t, 2U> first{
            std::numeric_limits<std::size_t>::max(),
            std::numeric_limits<std::size_t>::max()};
        for (std::size_t frame = 0U; frame < audio.size() / 2U; ++frame) {
            for (std::size_t channel = 0U; channel < 2U; ++channel) {
                if (first[channel] == std::numeric_limits<std::size_t>::max() &&
                    std::abs(audio[frame * 2U + channel]) > 1.0e-4F) {
                    first[channel] = frame;
                }
            }
        }
        return first;
    };

    const auto zero = first_nonzero_frame(0.0F);
    const auto middle = first_nonzero_frame(50.0F);
    const auto full = first_nonzero_frame(100.0F);
    require(zero[0U] == 432U && zero[1U] == 432U,
            "zero right-delay Width changed the legacy stereo delay");
    require(middle[0U] == 432U && middle[1U] == 240U,
            "50% right-delay Width did not linearly scale the base delay toward 1 ms");
    require(full[0U] == 432U && full[1U] == 48U,
            "100% right-delay Width did not move the right base delay to 1 ms");

    tabletfx::Chorus chorus;
    auto parameters = chorus.parameters();
    parameters.right_delay_width_percent = 120.0F;
    chorus.set_parameters(parameters);
    require(chorus.parameters().right_delay_width_percent == 100.0F,
            "right-delay Width exceeded its project-authored 0–100% range");
    parameters.right_delay_width_percent =
        std::numeric_limits<float>::quiet_NaN();
    chorus.set_parameters(parameters);
    require(chorus.parameters().right_delay_width_percent == 0.0F,
            "non-finite right-delay Width did not use the safe default");

    tabletfx::ChorusParameters mono_default;
    mono_default.mix = 0.7F;
    tabletfx::ChorusParameters mono_wide = mono_default;
    mono_wide.right_delay_width_percent = 100.0F;
    tabletfx::Chorus default_mono(48000.0F, 1U, mono_default);
    tabletfx::Chorus wide_mono(48000.0F, 1U, mono_wide);
    std::array<float, 512U> default_mono_audio{};
    std::array<float, 512U> wide_mono_audio{};
    for (std::size_t frame = 0U; frame < default_mono_audio.size(); ++frame) {
        const float sample = 0.3F * std::sin(
            2.0F * 3.14159265358979323846F * 223.0F *
            static_cast<float>(frame) / 48000.0F);
        default_mono_audio[frame] = sample;
        wide_mono_audio[frame] = sample;
    }
    default_mono.process(default_mono_audio, 1U);
    wide_mono.process(wide_mono_audio, 1U);
    require(default_mono_audio == wide_mono_audio,
            "right-delay Width changed mono processing");
}

void test_right_delay_width_smoothing_partition_and_allocations() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::uint16_t channels = 2U;
    constexpr std::size_t frames = 4096U;
    tabletfx::ChorusParameters initial;
    initial.number_of_voices = 4U;
    initial.minimum_delay_ms = 8.0F;
    initial.delay_range_ms = 14.0F;
    initial.mix = 0.7F;
    initial.smoothing_ms = 10.0F;
    initial.lfo_phase_degrees = 73.0F;
    tabletfx::Chorus whole(sample_rate, channels, initial);
    tabletfx::Chorus partitioned(sample_rate, channels, initial);
    tabletfx::Chorus reference(sample_rate, channels, initial);

    std::vector<float> whole_audio(frames * channels);
    std::vector<float> partitioned_audio(frames * channels);
    std::vector<float> reference_audio(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const double time = static_cast<double>(frame) / sample_rate;
        const float left = 0.32F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 233.0 * time));
        const float right = 0.28F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 311.0 * time + 0.41));
        whole_audio[frame * 2U] = partitioned_audio[frame * 2U] =
            reference_audio[frame * 2U] = left;
        whole_audio[frame * 2U + 1U] = partitioned_audio[frame * 2U + 1U] =
            reference_audio[frame * 2U + 1U] = right;
    }

    constexpr std::size_t change_frame = 512U;
    const std::size_t change_sample = change_frame * channels;
    whole.process(std::span<float>(whole_audio.data(), change_sample), channels);
    partitioned.process(
        std::span<float>(partitioned_audio.data(), change_sample), channels);
    reference.process(
        std::span<float>(reference_audio.data(), change_sample), channels);
    auto changed = initial;
    changed.right_delay_width_percent = 100.0F;
    const std::size_t memory_before = whole.memory_bytes();
    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    whole.set_parameters(changed);
    partitioned.set_parameters(changed);
    whole.process(std::span<float>(whole_audio.data() + change_sample,
                                   whole_audio.size() - change_sample), channels);
    std::size_t offset = change_sample;
    for (const std::size_t block_frames : {1U, 17U, 128U, 257U, 64U, 511U}) {
        const std::size_t sample_count = std::min(
            block_frames * channels, partitioned_audio.size() - offset);
        partitioned.process(std::span<float>(partitioned_audio.data() + offset,
                                             sample_count), channels);
        offset += sample_count;
        if (offset == partitioned_audio.size()) break;
    }
    if (offset < partitioned_audio.size()) {
        partitioned.process(std::span<float>(partitioned_audio.data() + offset,
                                             partitioned_audio.size() - offset),
                            channels);
    }
    reference.process(std::span<float>(reference_audio.data() + change_sample,
                                       reference_audio.size() - change_sample),
                      channels);
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);

    require(allocations_before == allocations_after,
            "right-delay Width retarget or processing allocated memory");
    require(whole.memory_bytes() == memory_before,
            "right-delay Width retarget changed fixed effect memory");
    bool right_changed = false;
    float maximum_adjacent_step = 0.0F;
    for (std::size_t sample = 0U; sample < whole_audio.size(); ++sample) {
        require(std::isfinite(whole_audio[sample]),
                "right-delay Width transition produced non-finite output");
        require(std::abs(whole_audio[sample] - partitioned_audio[sample]) <
                    1.0e-6F,
                "right-delay Width transition depends on callback partitioning");
        if (sample % channels == 0U) {
            require(std::abs(whole_audio[sample] - reference_audio[sample]) <
                        1.0e-7F,
                    "right-delay Width changed the left channel");
        } else {
            right_changed = right_changed ||
                std::abs(whole_audio[sample] - reference_audio[sample]) > 1.0e-4F;
        }
        if (sample >= change_sample + channels) {
            maximum_adjacent_step = std::max(
                maximum_adjacent_step,
                std::abs(whole_audio[sample] - whole_audio[sample - channels]));
        }
    }
    require(right_changed,
            "right-delay Width transition did not change the right channel");
    require(maximum_adjacent_step < 0.25F,
            "right-delay Width transition introduced a sharp sample discontinuity");
    for (std::size_t start = change_frame; start + 128U <= frames;
         start += 128U) {
        double energy = 0.0;
        for (std::size_t frame = start; frame < start + 128U; ++frame) {
            const double sample = whole_audio[frame * channels + 1U];
            energy += sample * sample;
        }
        require(std::sqrt(energy / 128.0) > 1.0e-4,
                "right-delay Width transition inserted a silent callback-sized window");
    }
}

void test_default_is_sample_identical_to_legacy_center_depth_path() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::uint16_t channels = 2U;
    constexpr std::size_t frames = 2048U;
    constexpr std::size_t legacy_capacity_frames = 1538U;
    constexpr float pi = 3.14159265358979323846F;
    constexpr float two_pi = 2.0F * pi;
    std::vector<float> source(frames * channels);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const float sample = 0.35F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 220.0 *
            static_cast<double>(frame) / sample_rate));
        source[frame * 2U] = sample;
        source[frame * 2U + 1U] = sample * -0.6F;
    }

    auto expected = source;
    std::vector<float> legacy_storage(legacy_capacity_frames * channels, 0.0F);
    float sine_increment = std::sin(two_pi * 0.8F / sample_rate);
    float cosine_increment = std::cos(two_pi * 0.8F / sample_rate);
    float sine_phase = 0.0F;
    float cosine_phase = 1.0F;
    std::size_t write_frame = 0U;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            const std::size_t index = frame * channels + channel;
            const float input = source[index];
            legacy_storage[write_frame * channels + channel] = input;
            const float modulation = channel == 0U ? sine_phase : -sine_phase;
            const float delay = std::clamp(
                15.0F * (sample_rate * 0.001F) +
                    7.0F * (sample_rate * 0.001F) * modulation,
                1.0F, static_cast<float>(legacy_capacity_frames - 2U));
            const std::size_t whole_delay = static_cast<std::size_t>(delay);
            const float fraction = delay - static_cast<float>(whole_delay);
            std::size_t read_frame = write_frame + legacy_capacity_frames - whole_delay;
            if (read_frame >= legacy_capacity_frames) read_frame -= legacy_capacity_frames;
            const std::size_t older_frame = read_frame == 0U
                ? legacy_capacity_frames - 1U : read_frame - 1U;
            const float newer = legacy_storage[read_frame * channels + channel];
            const float older = legacy_storage[older_frame * channels + channel];
            const float wet = newer * (1.0F - fraction) + older * fraction;
            expected[index] = input * 0.7F + wet * 0.3F;
        }
        ++write_frame;
        if (write_frame == legacy_capacity_frames) write_frame = 0U;
        const float old_sine = sine_phase;
        sine_phase = old_sine * cosine_increment +
                     cosine_phase * sine_increment;
        cosine_phase = cosine_phase * cosine_increment -
                       old_sine * sine_increment;
    }

    tabletfx::Chorus chorus(sample_rate, channels);
    auto actual = source;
    chorus.process(actual, channels);
    require(actual == expected,
            "default 8 ms minimum/14 ms range changed the legacy 15±7 ms output");
}

void test_number_of_voices_bounds_and_one_voice_identity() {
    tabletfx::ChorusParameters parameters;
    parameters.base_delay_ms = 12.0F;
    parameters.depth_ms = 5.0F;
    parameters.mix = 0.75F;
    parameters.smoothing_ms = 0.0F;

    tabletfx::Chorus one_voice_default(48000.0F, 2, parameters);
    parameters.number_of_voices = 1U;
    tabletfx::Chorus one_voice_explicit(48000.0F, 2, parameters);
    parameters.number_of_voices = 9U;
    tabletfx::Chorus eight_voice(48000.0F, 2, parameters);
    require(one_voice_default.parameters().number_of_voices == 1U &&
                one_voice_explicit.parameters().number_of_voices == 1U &&
                eight_voice.parameters().number_of_voices == 8U,
            "voice count did not default to one or clamp to the 1–8 project range");
    require(one_voice_default.memory_bytes() == eight_voice.memory_bytes(),
            "voice count allocated additional delay storage");

    parameters.number_of_voices = 0U;
    one_voice_default.set_parameters(parameters);
    require(one_voice_default.parameters().number_of_voices == 1U,
            "voice count did not clamp zero to the project minimum of one");
    parameters.number_of_voices = 255U;
    one_voice_default.set_parameters(parameters);
    require(one_voice_default.parameters().number_of_voices == 8U,
            "voice count did not clamp above eight to the project maximum");

    parameters.number_of_voices = 1U;
    one_voice_default.set_parameters(parameters);
    std::vector<float> source(8192U);
    for (std::size_t frame = 0; frame < source.size() / 2U; ++frame) {
        const float sample = 0.4F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 220.0 *
            static_cast<double>(frame) / 48000.0));
        source[frame * 2U] = sample;
        source[frame * 2U + 1U] = sample * -0.5F;
    }
    auto default_output = source;
    auto explicit_output = source;
    one_voice_default.process(default_output, 2);
    one_voice_explicit.process(explicit_output, 2);
    require(default_output == explicit_output,
            "explicit one voice changed the legacy single-voice sample path");
}

void test_lfo_phase_range_and_stereo_behavior() {
    tabletfx::ChorusParameters parameters;
    parameters.minimum_delay_ms = 8.0F;
    parameters.delay_range_ms = 14.0F;
    parameters.number_of_voices = 1U;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    const auto input = sine_tone(220.0F, 8192U, 2U);
    const auto render = [&](float phase_degrees) {
        auto configured = parameters;
        configured.lfo_phase_degrees = phase_degrees;
        tabletfx::Chorus chorus(48000.0F, 2U, configured);
        auto output = input;
        chorus.process(output, 2U);
        return output;
    };
    const auto in_phase = render(0.0F);
    const auto quarter_phase = render(90.0F);
    const auto opposite_phase = render(180.0F);
    double quarter_difference_sum = 0.0;
    double opposite_difference_sum = 0.0;
    for (std::size_t frame = 0U; frame < input.size() / 2U; ++frame) {
        const float in_phase_left = in_phase[frame * 2U];
        const float in_phase_right = in_phase[frame * 2U + 1U];
        require(in_phase_left == in_phase_right,
                "0-degree LFO phase should align identical stereo inputs");
        const double quarter_difference =
            static_cast<double>(quarter_phase[frame * 2U]) -
            static_cast<double>(quarter_phase[frame * 2U + 1U]);
        const double opposite_difference =
            static_cast<double>(opposite_phase[frame * 2U]) -
            static_cast<double>(opposite_phase[frame * 2U + 1U]);
        quarter_difference_sum += quarter_difference * quarter_difference;
        opposite_difference_sum += opposite_difference * opposite_difference;
    }
    const double frames = static_cast<double>(input.size() / 2U);
    const double quarter_difference_rms =
        std::sqrt(quarter_difference_sum / frames);
    const double opposite_difference_rms =
        std::sqrt(opposite_difference_sum / frames);
    require(quarter_difference_rms > 1.0e-3 &&
                opposite_difference_rms > quarter_difference_rms * 0.5,
            "intermediate and opposite LFO phases should create stereo motion");

    tabletfx::Chorus bounded;
    auto bounded_parameters = bounded.parameters();
    bounded_parameters.lfo_phase_degrees = -1.0F;
    bounded.set_parameters(bounded_parameters);
    require(bounded.parameters().lfo_phase_degrees == 0.0F,
            "LFO phase should clamp to 0 degrees");
    bounded_parameters.lfo_phase_degrees = 181.0F;
    bounded.set_parameters(bounded_parameters);
    require(bounded.parameters().lfo_phase_degrees == 180.0F,
            "LFO phase should clamp to 180 degrees");
    bounded_parameters.lfo_phase_degrees =
        std::numeric_limits<float>::quiet_NaN();
    bounded.set_parameters(bounded_parameters);
    require(bounded.parameters().lfo_phase_degrees == 180.0F,
            "non-finite LFO phase should fall back to the legacy default");
}

void test_multi_voice_phase_and_smoothed_retarget() {
    tabletfx::ChorusParameters parameters;
    parameters.rate_hz = 1.3F;
    parameters.number_of_voices = 3U;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 10.0F;
    const auto input = sine_tone(220.0F, 12000U, 2U);

    const auto render = [&](float phase_degrees) {
        auto configured = parameters;
        configured.lfo_phase_degrees = phase_degrees;
        tabletfx::Chorus chorus(48000.0F, 2U, configured);
        auto output = input;
        chorus.process(output, 2U);
        return output;
    };
    const auto opposite = render(180.0F);
    const auto aligned = render(0.0F);
    double opposite_difference_sum = 0.0;
    for (std::size_t frame = 0U; frame < input.size() / 2U; ++frame) {
        require(aligned[frame * 2U] == aligned[frame * 2U + 1U],
                "0-degree multi-voice LFO phase should align identical inputs");
        const double difference =
            static_cast<double>(opposite[frame * 2U]) -
            static_cast<double>(opposite[frame * 2U + 1U]);
        opposite_difference_sum += difference * difference;
    }
    require(std::sqrt(opposite_difference_sum /
                      static_cast<double>(input.size() / 2U)) > 1.0e-3,
            "180-degree multi-voice phase should preserve opposite stereo motion");

    auto ramp_parameters = parameters;
    ramp_parameters.number_of_voices = 1U;
    tabletfx::Chorus ramped(48000.0F, 2U, ramp_parameters);
    tabletfx::Chorus unchanged(48000.0F, 2U, ramp_parameters);
    tabletfx::Chorus immediate(48000.0F, 2U, ramp_parameters);
    const auto warmup = sine_tone(220.0F, 12000U, 2U);
    auto ramped_warmup = warmup;
    auto unchanged_warmup = warmup;
    auto immediate_warmup = warmup;
    ramped.process(ramped_warmup, 2U);
    unchanged.process(unchanged_warmup, 2U);
    immediate.process(immediate_warmup, 2U);

    auto target = ramp_parameters;
    target.lfo_phase_degrees = 0.0F;
    ramped.set_parameters(target);
    unchanged.set_parameters(ramp_parameters);
    target.smoothing_ms = 0.0F;
    immediate.set_parameters(target);
    std::array<float, 2U> ramped_first{0.25F, 0.25F};
    std::array<float, 2U> unchanged_first{0.25F, 0.25F};
    std::array<float, 2U> immediate_first{0.25F, 0.25F};
    ramped.process(ramped_first, 2U);
    unchanged.process(unchanged_first, 2U);
    immediate.process(immediate_first, 2U);
    const float ramp_step = std::abs(ramped_first[1] - unchanged_first[1]);
    const float immediate_step = std::abs(immediate_first[1] - unchanged_first[1]);
    require(ramp_step < immediate_step,
            "smoothed LFO phase change should avoid an immediate stereo jump");

    std::array<float, 256U> allocation_probe{};
    allocation_probe.fill(0.2F);
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    ramped.process(allocation_probe, 2U);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(before == after,
            "smoothed LFO phase ramp allocated in Chorus::process()");
}

void test_multi_voice_output_and_partition_continuity() {
    tabletfx::ChorusParameters one_parameters;
    one_parameters.rate_hz = 1.3F;
    one_parameters.base_delay_ms = 11.0F;
    one_parameters.depth_ms = 5.0F;
    one_parameters.mix = 0.8F;
    one_parameters.smoothing_ms = 0.0F;
    tabletfx::ChorusParameters multi_parameters = one_parameters;
    multi_parameters.number_of_voices = 4U;

    std::vector<float> source(16000U);
    for (std::size_t frame = 0; frame < source.size() / 2U; ++frame) {
        const float sample = 0.35F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 220.0 *
            static_cast<double>(frame) / 48000.0));
        source[frame * 2U] = sample;
        source[frame * 2U + 1U] = sample * 0.7F;
    }
    auto single_output = source;
    auto multi_whole_output = source;
    tabletfx::Chorus single(48000.0F, 2, one_parameters);
    tabletfx::Chorus multi_whole(48000.0F, 2, multi_parameters);
    single.process(single_output, 2);
    multi_whole.process(multi_whole_output, 2);
    require(single_output != multi_whole_output,
            "four chorus voices did not change the processed output");
    require(std::all_of(multi_whole_output.begin(), multi_whole_output.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "multi-voice chorus emitted a non-finite sample");

    auto multi_partitioned_output = source;
    tabletfx::Chorus multi_partitioned(48000.0F, 2, multi_parameters);
    std::size_t offset = 0U;
    for (const std::size_t block_frames : {1U, 17U, 128U, 257U, 64U, 511U}) {
        const std::size_t remaining_frames =
            multi_partitioned_output.size() / 2U - offset;
        const std::size_t frames = std::min(block_frames, remaining_frames);
        multi_partitioned.process(
            std::span<float>(multi_partitioned_output.data() + offset * 2U,
                             frames * 2U),
            2);
        offset += frames;
        if (offset == multi_partitioned_output.size() / 2U) break;
    }
    if (offset < multi_partitioned_output.size() / 2U) {
        multi_partitioned.process(
            std::span<float>(multi_partitioned_output.data() + offset * 2U,
                             multi_partitioned_output.size() - offset * 2U),
            2);
    }
    require(multi_whole_output.size() == multi_partitioned_output.size(),
            "multi-voice partitioned audio buffer size changed");
    for (std::size_t i = 0; i < multi_whole_output.size(); ++i) {
        require(std::abs(multi_whole_output[i] - multi_partitioned_output[i]) < 1.0e-6F,
                "multi-voice output depends on callback partition boundaries");
    }
}

void test_quarter_note_tempo_rate() {
    tabletfx::Chorus chorus(48000.0F, 1);
    auto parameters = chorus.parameters();
    parameters.tempo_sync = true;
    parameters.rate_hz = 0.8F;
    parameters.tempo_bpm = 120.0F;
    chorus.set_parameters(parameters);
    require(chorus.effective_rate_hz() == 2.0F &&
                chorus.parameters().rate_hz == 0.8F,
            "quarter-note sync at 120 BPM should use 2 Hz and preserve manual rate");

    parameters.tempo_bpm = 60.0F;
    chorus.set_parameters(parameters);
    require(chorus.effective_rate_hz() == 1.0F,
            "quarter-note sync at 60 BPM should use 1 Hz");
    parameters.tempo_bpm = 20.0F;
    chorus.set_parameters(parameters);
    require(std::abs(chorus.effective_rate_hz() - (1.0F / 3.0F)) < 1.0e-6F,
            "quarter-note sync at 20 BPM should use one third Hz");
    parameters.tempo_bpm = 300.0F;
    chorus.set_parameters(parameters);
    require(chorus.effective_rate_hz() == 5.0F,
            "quarter-note sync at 300 BPM should use 5 Hz");
    parameters.tempo_bpm = 10.0F;
    chorus.set_parameters(parameters);
    require(chorus.parameters().tempo_bpm == 20.0F,
            "Chorus BPM should clamp to the project-authored 20 BPM minimum");
    parameters.tempo_bpm = 400.0F;
    chorus.set_parameters(parameters);
    require(chorus.parameters().tempo_bpm == 300.0F,
            "Chorus BPM should clamp to the project-authored 300 BPM maximum");
    parameters.tempo_bpm = std::numeric_limits<float>::quiet_NaN();
    chorus.set_parameters(parameters);
    require(chorus.parameters().tempo_bpm == 120.0F,
            "non-finite Chorus BPM should fall back to the project default");

    std::vector<float> source(48000);
    for (std::size_t i = 0; i < source.size(); ++i) {
        source[i] = 0.4F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 220.0 *
            static_cast<double>(i) / 48000.0));
    }
    parameters.tempo_bpm = 120.0F;
    parameters.depth_ms = 5.0F;
    parameters.mix = 0.7F;
    tabletfx::Chorus synced(48000.0F, 1, parameters);
    parameters.tempo_sync = false;
    tabletfx::Chorus manual(48000.0F, 1, parameters);
    require(manual.effective_rate_hz() == 0.8F,
            "Free Hz mode should restore the unchanged manual rate");
    auto synced_audio = source;
    auto manual_audio = source;
    synced.process(synced_audio, 1);
    manual.process(manual_audio, 1);
    require(synced_audio != manual_audio,
            "quarter-note sync should change the chorus modulation on local audio");
}

void test_integer_delay_and_mono_stereo_isolation() {
    tabletfx::ChorusParameters parameters;
    parameters.base_delay_ms = 8.0F;
    parameters.depth_ms = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::Chorus mono(8000.0F, 1, parameters);
    std::array<float, 80> impulse{};
    impulse[0] = 1.0F;
    mono.process(impulse, 1);
    require(std::abs(impulse[64] - 1.0F) < 1.0e-6F,
            "chorus wet impulse did not appear at the configured delay");
    require(std::all_of(impulse.begin(), impulse.begin() + 64,
                        [](float sample) { return std::abs(sample) < 1.0e-7F; }),
            "chorus produced wet output before its configured delay");

    parameters.base_delay_ms = 2.0F;
    tabletfx::Chorus stereo(8000.0F, 2, parameters);
    std::array<float, 64> stereo_impulse{};
    stereo_impulse[0] = 1.0F;
    stereo.process(stereo_impulse, 2);
    require(std::abs(stereo_impulse[32] - 1.0F) < 1.0e-6F,
            "stereo chorus left-channel delay is incorrect");
    for (std::size_t i = 1; i < stereo_impulse.size(); i += 2) {
        require(std::abs(stereo_impulse[i]) < 1.0e-7F,
                "stereo chorus leaked the left-channel impulse into the right channel");
    }

    std::array<float, 4> wrong_layout{0.1F, -0.2F, 0.3F, -0.4F};
    const auto before = wrong_layout;
    stereo.process(wrong_layout, 1);
    require(wrong_layout == before,
            "chorus should leave a mismatched channel layout untouched");
}

void test_modulation_and_mix() {
    tabletfx::ChorusParameters parameters;
    parameters.rate_hz = 1.0F;
    parameters.base_delay_ms = 8.0F;
    parameters.depth_ms = 4.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::Chorus chorus(8000.0F, 1, parameters);
    std::vector<float> input(8000);
    for (std::size_t i = 0; i < input.size(); ++i) {
        input[i] = 0.5F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 300.0 *
            static_cast<double>(i) / 8000.0));
    }
    const auto dry = input;
    chorus.process(input, 1);
    double squared_difference = 0.0;
    for (std::size_t i = 256; i < input.size(); ++i) {
        const double difference = static_cast<double>(input[i] - dry[i]);
        squared_difference += difference * difference;
        require(std::isfinite(input[i]), "chorus emitted non-finite output");
    }
    require(squared_difference / static_cast<double>(input.size() - 256) > 0.01,
            "modulated wet path did not alter a steady guitar-range tone");

    parameters.mix = 0.0F;
    tabletfx::Chorus dry_chorus(8000.0F, 1, parameters);
    std::array<float, 8> dry_block{0.1F, -0.2F, 0.3F, -0.4F,
                                   0.5F, -0.6F, 0.7F, -0.8F};
    const auto original = dry_block;
    dry_chorus.process(dry_block, 1);
    require(dry_block == original,
            "zero-mix chorus should be exact dry passthrough");
}

void test_parameter_ramp_block_invariance_and_reset() {
    tabletfx::ChorusParameters initial;
    initial.smoothing_ms = 10.0F;
    tabletfx::Chorus whole(48000.0F, 1, initial);
    tabletfx::Chorus chunked(48000.0F, 1, initial);
    std::vector<float> source(5000);
    for (std::size_t i = 0; i < source.size(); ++i) {
        source[i] = 0.4F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 220.0 *
            static_cast<double>(i) / 48000.0));
    }
    std::vector<float> a = source;
    std::vector<float> b = source;
    whole.process(std::span<float>(a.data(), 73), 1);
    chunked.process(std::span<float>(b.data(), 73), 1);

    tabletfx::ChorusParameters changed = initial;
    changed.rate_hz = 3.5F;
    changed.minimum_delay_ms = 9.0F;
    changed.delay_range_ms = 16.0F;
    changed.mix = 0.75F;
    changed.lfo_phase_degrees = 30.0F;
    whole.set_parameters(changed);
    chunked.set_parameters(changed);
    require(std::abs(whole.current_mix() - initial.mix) < 1.0e-7F,
            "chorus mix jumped instead of starting its smoothing ramp");
    whole.process(std::span<float>(a.data() + 73, a.size() - 73), 1);

    std::size_t offset = 73;
    for (const std::size_t block : {1U, 17U, 128U, 257U, 64U, 511U}) {
        const std::size_t count = std::min(block, b.size() - offset);
        chunked.process(std::span<float>(b.data() + offset, count), 1);
        offset += count;
        if (offset == b.size()) break;
    }
    if (offset < b.size()) {
        chunked.process(std::span<float>(b.data() + offset, b.size() - offset), 1);
    }
    require(a.size() == b.size(), "chorus block-invariance buffer size changed");
    for (std::size_t i = 0; i < a.size(); ++i) {
        require(std::abs(a[i] - b[i]) < 1.0e-6F,
                "chorus output depends on callback block boundaries");
    }
    require(std::abs(whole.current_mix() - changed.mix) < 1.0e-6F,
            "chorus parameter ramp did not reach its target");

    whole.reset();
    tabletfx::Chorus fresh(48000.0F, 1, changed);
    std::array<float, 256> after_reset{};
    std::array<float, 256> from_fresh{};
    for (std::size_t i = 0; i < after_reset.size(); ++i) {
        after_reset[i] = from_fresh[i] = source[i];
    }
    whole.process(after_reset, 1);
    fresh.process(from_fresh, 1);
    require(after_reset == from_fresh,
            "chorus reset did not match a freshly constructed processor");
}

void test_invalid_samples_and_zero_process_allocations() {
    tabletfx::Chorus mono(48000.0F, 1);
    std::array<float, 5> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), 0.25F, -0.5F};
    mono.process(invalid, 1);
    require(invalid[0] == 0.0F && invalid[1] == 0.0F && invalid[2] == 0.0F,
            "chorus did not replace non-finite input with finite silence");

    std::array<float, 4> untouched{0.1F, -0.2F, 0.3F, -0.4F};
    const auto before_zero_channels = untouched;
    mono.process(untouched, 0);
    require(untouched == before_zero_channels,
            "zero-channel chorus processing should leave data untouched");

    std::array<float, 512> block{};
    block.fill(0.25F);
    tabletfx::ChorusParameters synced_parameters;
    synced_parameters.tempo_sync = true;
    synced_parameters.tempo_bpm = 120.0F;
    synced_parameters.number_of_voices = 8U;
    synced_parameters.global_mix_enabled = true;
    synced_parameters.global_mix_offset = 0.2F;
    synced_parameters.phase_reverse = tabletfx::ChorusPhaseReverse::Both;
    tabletfx::Chorus stereo(48000.0F, 2, synced_parameters);
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        stereo.process(block, 2);
    }
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "chorus allocated memory during process()");
    require(std::all_of(block.begin(), block.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "chorus emitted a non-finite sample");
}

void test_project_phase_reverse_modes() {
    constexpr std::uint16_t channels = 2U;
    constexpr std::size_t frames = 2048U;
    constexpr float mix = 0.4F;
    auto parameters = tabletfx::ChorusParameters{};
    parameters.mix = mix;

    tabletfx::Chorus normal(48000.0F, channels, parameters);
    auto left_parameters = parameters;
    left_parameters.phase_reverse = tabletfx::ChorusPhaseReverse::Left;
    tabletfx::Chorus left(48000.0F, channels, left_parameters);
    auto right_parameters = parameters;
    right_parameters.phase_reverse = tabletfx::ChorusPhaseReverse::Right;
    tabletfx::Chorus right(48000.0F, channels, right_parameters);
    auto both_parameters = parameters;
    both_parameters.phase_reverse = tabletfx::ChorusPhaseReverse::Both;
    tabletfx::Chorus both(48000.0F, channels, both_parameters);
    auto dry_parameters = parameters;
    dry_parameters.mix = 0.0F;
    tabletfx::Chorus dry(48000.0F, channels, dry_parameters);

    std::vector<float> input(frames * channels);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float left_sample = 0.45F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 220.0 *
            static_cast<double>(frame) / 48000.0));
        const float right_sample = 0.31F * static_cast<float>(std::sin(
            2.0 * 3.14159265358979323846 * 331.0 *
            static_cast<double>(frame) / 48000.0));
        input[frame * channels] = left_sample;
        input[frame * channels + 1U] = right_sample;
    }

    auto normal_output = input;
    auto left_output = input;
    auto right_output = input;
    auto both_output = input;
    auto dry_output = input;
    normal.process(normal_output, channels);
    left.process(left_output, channels);
    right.process(right_output, channels);
    both.process(both_output, channels);
    dry.process(dry_output, channels);

    const auto close = [](float actual, float expected) {
        return std::abs(actual - expected) <= 2.0e-6F;
    };
    for (std::size_t index = 0U; index < input.size(); ++index) {
        const bool is_left = (index % channels) == 0U;
        const float dry_component = input[index] * (1.0F - mix);
        const float normal_wet = normal_output[index] - dry_component;
        const float expected_left = dry_component +
            ((is_left ? -normal_wet : normal_wet));
        const float expected_right = dry_component +
            ((!is_left ? -normal_wet : normal_wet));
        const float expected_both = dry_component - normal_wet;
        require(close(left_output[index], expected_left),
                "Left phase reverse must invert only the left chorus wet path");
        require(close(right_output[index], expected_right),
                "Right phase reverse must invert only the right chorus wet path");
        require(close(both_output[index], expected_both),
                "Both phase reverse must invert both chorus wet paths");
        require(dry_output[index] == input[index],
                "phase reverse must leave the dry-only path unchanged");
    }

    const auto memory_bytes = normal.memory_bytes();
    require(left.memory_bytes() == memory_bytes &&
                right.memory_bytes() == memory_bytes &&
                both.memory_bytes() == memory_bytes,
            "phase reverse modes must not allocate extra audio storage");

    auto mono_parameters = parameters;
    tabletfx::Chorus mono_normal(48000.0F, 1U, mono_parameters);
    mono_parameters.phase_reverse = tabletfx::ChorusPhaseReverse::Right;
    tabletfx::Chorus mono_right(48000.0F, 1U, mono_parameters);
    std::vector<float> mono_input(frames);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        mono_input[frame] = input[frame * channels];
    }
    auto mono_expected = mono_input;
    auto mono_actual = mono_input;
    mono_normal.process(mono_expected, 1U);
    mono_right.process(mono_actual, 1U);
    require(mono_actual == mono_expected,
            "Right phase reverse must not affect a mono chorus output");
}

void test_lfo1_sync_uses_shared_phase_and_rate_without_allocations() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frames = 4096U;
    constexpr float shared_rate_hz = 3.0F;
    tabletfx::ChorusParameters routed_parameters;
    routed_parameters.lfo1_sync = true;
    routed_parameters.rate_hz = 0.8F;
    routed_parameters.mix = 1.0F;
    routed_parameters.smoothing_ms = 0.0F;

    tabletfx::Chorus at_zero_phase(sample_rate, 1U, routed_parameters);
    tabletfx::Chorus at_quarter_phase(sample_rate, 1U, routed_parameters);
    const tabletfx::Lfo1Block zero_phase{
        0.0, static_cast<double>(shared_rate_hz) / sample_rate,
        shared_rate_hz, frames};
    const tabletfx::Lfo1Block quarter_phase{
        0.25, static_cast<double>(shared_rate_hz) / sample_rate,
        shared_rate_hz, frames};
    const auto input = sine_tone(440.0F, frames, 1U);
    auto zero_output = input;
    auto quarter_output = input;
    const std::size_t before_allocations =
        allocation_count.load(std::memory_order_relaxed);
    at_zero_phase.process_with_lfo1(zero_output, 1U, zero_phase);
    at_quarter_phase.process_with_lfo1(quarter_output, 1U, quarter_phase);
    const std::size_t after_allocations =
        allocation_count.load(std::memory_order_relaxed);
    require(before_allocations == after_allocations,
            "Chorus shared LFO1 processing allocated memory");

    float maximum_difference = 0.0F;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        maximum_difference = std::max(
            maximum_difference,
            std::abs(zero_output[frame] - quarter_output[frame]));
    }
    require(maximum_difference > 1.0e-4F,
            "Chorus ignored the shared LFO1 starting phase");

    auto local_parameters = routed_parameters;
    local_parameters.lfo1_sync = false;
    tabletfx::Chorus local(sample_rate, 1U, local_parameters);
    tabletfx::Chorus ignored_context(sample_rate, 1U, local_parameters);
    auto local_output = input;
    auto ignored_output = input;
    local.process(local_output, 1U);
    ignored_context.process_with_lfo1(ignored_output, 1U, quarter_phase);
    require(local_output == ignored_output,
            "Chorus used LFO1 while its routing switch was off");

    tabletfx::Chorus whole(sample_rate, 1U, routed_parameters);
    tabletfx::Chorus chunked(sample_rate, 1U, routed_parameters);
    tabletfx::audio::Lfo1Controller whole_clock(sample_rate, shared_rate_hz);
    tabletfx::audio::Lfo1Controller chunked_clock(sample_rate, shared_rate_hz);
    std::array<float, 512U> whole_audio{};
    for (std::size_t frame = 0U; frame < whole_audio.size(); ++frame) {
        whole_audio[frame] = 0.4F * std::sin(
            6.28318530717958647692F * 220.0F *
            static_cast<float>(frame) / sample_rate);
    }
    auto chunked_audio = whole_audio;
    whole.process_with_lfo1(whole_audio, 1U,
                            whole_clock.begin_block(whole_audio.size()));
    for (std::size_t offset = 0U; offset < chunked_audio.size(); offset += 128U) {
        const auto block = chunked_clock.begin_block(128U);
        chunked.process_with_lfo1(
            std::span<float>(chunked_audio).subspan(offset, 128U), 1U, block);
    }
    for (std::size_t frame = 0U; frame < whole_audio.size(); ++frame) {
        require(std::abs(whole_audio[frame] - chunked_audio[frame]) < 2.0e-5F,
                "Chorus LFO1 output changed across callback block boundaries");
    }
}

void test_phase_reset_restarts_local_lfo_without_clearing_effect_state() {
    constexpr float sample_rate = 48000.0F;
    constexpr std::uint16_t channels = 1U;
    tabletfx::ChorusParameters parameters;
    parameters.rate_hz = 1.25F;
    parameters.mix = 0.4F;
    parameters.smoothing_ms = 100.0F;
    parameters.low_cut_hz = 120.0F;
    parameters.high_cut_hz = 9000.0F;

    tabletfx::Chorus reset_a(sample_rate, channels, parameters);
    tabletfx::Chorus no_reset(sample_rate, channels, parameters);
    tabletfx::Chorus reset_b(sample_rate, channels, parameters);
    const std::size_t initial_memory = reset_a.memory_bytes();
    parameters.mix = 1.0F;
    reset_a.set_parameters(parameters);
    no_reset.set_parameters(parameters);
    reset_b.set_parameters(parameters);
    const auto history = sine_tone(277.0F, 4096U, channels);
    auto history_a = history;
    auto history_without_reset = history;
    auto history_b = history;
    reset_a.process(history_a, channels);
    no_reset.process(history_without_reset, channels);
    reset_b.process(history_b, channels);

    const auto parameters_before_reset = reset_a.parameters();
    const float mix_before_reset = reset_a.current_mix();
    const std::size_t before_allocations =
        allocation_count.load(std::memory_order_relaxed);
    reset_a.reset_modulation_phase();
    reset_b.reset_modulation_phase();
    const std::size_t after_allocations =
        allocation_count.load(std::memory_order_relaxed);
    require(before_allocations == after_allocations,
            "Chorus modulation phase reset allocated memory");
    require(reset_a.memory_bytes() == initial_memory &&
                reset_b.memory_bytes() == initial_memory,
            "Chorus modulation phase reset changed its fixed memory");
    require(reset_a.parameters().rate_hz == parameters_before_reset.rate_hz &&
                reset_a.parameters().mix == parameters_before_reset.mix &&
                reset_a.parameters().low_cut_hz ==
                    parameters_before_reset.low_cut_hz &&
                reset_a.parameters().high_cut_hz ==
                    parameters_before_reset.high_cut_hz,
            "Chorus modulation phase reset changed effect parameters");
    require(reset_a.current_mix() == mix_before_reset,
            "Chorus modulation phase reset changed an active mix ramp");

    std::vector<float> ramp_probe(128U * channels, 0.25F);
    auto ramp_probe_b = ramp_probe;
    auto ramp_probe_c = ramp_probe;
    reset_a.process(ramp_probe, channels);
    no_reset.process(ramp_probe_b, channels);
    reset_b.process(ramp_probe_c, channels);
    require(reset_a.current_mix() > mix_before_reset &&
                reset_a.current_mix() == no_reset.current_mix() &&
                reset_a.current_mix() == reset_b.current_mix(),
            "Chorus phase reset interrupted its active smoothing ramp");

    const auto probe = sine_tone(431.0F, 2048U, channels);
    auto output_a = probe;
    auto output_without_reset = probe;
    auto output_b = probe;
    reset_a.process(output_a, channels);
    no_reset.process(output_without_reset, channels);
    reset_b.process(output_b, channels);
    require(output_a == output_b,
            "Chorus phase reset did not restart the local LFO deterministically");
    double difference_square_sum = 0.0;
    for (std::size_t index = 0U; index < output_a.size(); ++index) {
        const double difference = static_cast<double>(output_a[index]) -
                                  output_without_reset[index];
        difference_square_sum += difference * difference;
    }
    const double phase_difference_rms = std::sqrt(
        difference_square_sum / static_cast<double>(output_a.size()));
    require(phase_difference_rms > 1.0e-5,
            "Chorus TAP phase reset did not change the local LFO phase");

    std::vector<float> tail(1024U * channels, 0.0F);
    reset_a.process(tail, channels);
    require(rms_after(tail, 0U, channels) > 1.0e-5,
            "Chorus phase reset cleared its buffered delay history");
}

void test_invalid_construction() {
    bool rejected_rate = false;
    try {
        tabletfx::Chorus invalid(100.0F, 1);
    } catch (const std::invalid_argument&) {
        rejected_rate = true;
    }
    require(rejected_rate, "chorus accepted an unsupported sample rate");

    bool rejected_channels = false;
    try {
        tabletfx::Chorus invalid(48000.0F, 3);
    } catch (const std::invalid_argument&) {
        rejected_channels = true;
    }
    require(rejected_channels, "chorus accepted an unsupported channel count");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_memory();
        test_global_mix_offset_bounds_and_base_preservation();
        test_global_mix_offset_smooth_retarget();
        test_project_authored_tone_master_controls();
        test_minimum_delay_range_bounds_and_legacy_center_depth();
        test_minimum_and_maximum_sweep_timing();
        test_project_right_delay_width_moves_toward_one_ms();
        test_right_delay_width_smoothing_partition_and_allocations();
        test_default_is_sample_identical_to_legacy_center_depth_path();
        test_number_of_voices_bounds_and_one_voice_identity();
        test_lfo_phase_range_and_stereo_behavior();
        test_multi_voice_phase_and_smoothed_retarget();
        test_multi_voice_output_and_partition_continuity();
        test_quarter_note_tempo_rate();
        test_integer_delay_and_mono_stereo_isolation();
        test_modulation_and_mix();
        test_parameter_ramp_block_invariance_and_reset();
        test_project_phase_reverse_modes();
        test_lfo1_sync_uses_shared_phase_and_rate_without_allocations();
        test_phase_reset_restarts_local_lfo_without_clearing_effect_state();
        test_invalid_samples_and_zero_process_allocations();
        test_invalid_construction();
        std::cout << "All TabletFX chorus tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "TEST FAILURE: " << error.what() << '\n';
        return 1;
    }
}
