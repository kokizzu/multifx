#include "tabletfx/effects/ten_tap_delay.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

bool near(float left, float right, float tolerance = 1.0e-4F) {
    return std::abs(left - right) <= tolerance;
}

bool audio_near(const std::array<float, 64>& left,
                const std::array<float, 64>& right,
                float tolerance = 1.0e-6F) {
    for (std::size_t index = 0; index < left.size(); ++index) {
        if (!near(left[index], right[index], tolerance)) return false;
    }
    return true;
}

tabletfx::TenTapDelayParameters impulse_parameters() {
    tabletfx::TenTapDelayParameters parameters;
    parameters.tap_count = 2;
    parameters.delay_time_ms = 1.0F;
    parameters.division = tabletfx::TenTapDivision::free;
    parameters.decay_percent = 0.0F;
    parameters.shuffle_percent = 0.0F;
    parameters.spread_percent = 0.0F;
    parameters.ratio_percent = 100.0F;
    parameters.pan_shape = tabletfx::TenTapPanShape::constant;
    parameters.pan_alpha_percent = 100.0F;
    parameters.low_cut_hz = 0.0F;
    parameters.high_cut_hz = 20000.0F;
    parameters.mix = 1.0F;
    return parameters;
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

void test_documented_tap_count_and_project_parameter_bounds() {
    auto parameters = impulse_parameters();
    parameters.tap_count = 255U;
    parameters.delay_time_ms = 9000.0F;
    parameters.tempo_bpm = 0.0F;
    parameters.decay_percent = 200.0F;
    parameters.shuffle_percent = -5.0F;
    parameters.spread_percent = 300.0F;
    parameters.ratio_percent = 500.0F;
    parameters.pan_alpha_percent = -1.0F;
    parameters.mix = 2.0F;
    parameters.level_db = 100.0F;
    parameters.tap_level_db[0] = 80.0F;
    tabletfx::TenTapDelay delay(8000.0F, 1, 100.0F, parameters);
    const auto bounded = delay.parameters();
    require(bounded.tap_count == 10U, "tap count must remain within 1–10");
    require(near(bounded.delay_time_ms, 2000.0F) &&
                near(bounded.tempo_bpm, 20.0F) &&
                near(bounded.decay_percent, 100.0F) &&
                near(bounded.shuffle_percent, 0.0F) &&
                near(bounded.spread_percent, 100.0F) &&
                near(bounded.ratio_percent, 200.0F) &&
                near(bounded.pan_alpha_percent, 0.0F) &&
                near(bounded.mix, 1.0F) && near(bounded.level_db, 12.0F),
            "project-authored parameter bounds must be enforced");
    require(near(bounded.tap_level_db[0], 20.0F),
            "per-tap level must preserve the guide's -80 to +20 dB bounds");

    auto invalid = delay.parameters();
    invalid.delay_time_ms = std::numeric_limits<float>::quiet_NaN();
    invalid.tap_level_db[0] = std::numeric_limits<float>::infinity();
    delay.set_parameters(invalid);
    require(std::isfinite(delay.parameters().delay_time_ms) &&
                std::isfinite(delay.parameters().tap_level_db[0]),
            "non-finite controls must fall back to finite values");
}

void test_project_global_mix_is_opt_in_and_preserves_base_mix() {
    auto parameters = impulse_parameters();
    parameters.tap_count = 1;
    parameters.mix = 0.5F;

    tabletfx::TenTapDelay baseline(8000.0F, 1, 100.0F, parameters);
    auto adjusted = parameters;
    adjusted.global_mix_offset = 20.0F;
    tabletfx::TenTapDelay disabled(8000.0F, 1, 100.0F, adjusted);
    require(disabled.parameters().mix == parameters.mix &&
                disabled.parameters().global_mix_offset == 20.0F &&
                !disabled.parameters().global_mix_enabled,
            "disabled offset must preserve its stored value and base Mix");

    std::array<float, 64> baseline_audio{};
    baseline_audio[0] = 1.0F;
    auto disabled_audio = baseline_audio;
    baseline.process(baseline_audio, 1);
    disabled.process(disabled_audio, 1);
    require(baseline_audio == disabled_audio,
            "disabled Global Mix must leave the output unchanged");

    adjusted.global_mix_enabled = true;
    tabletfx::TenTapDelay raised(8000.0F, 1, 100.0F, adjusted);
    auto static_mix = parameters;
    static_mix.mix = 0.7F;
    tabletfx::TenTapDelay equivalent(8000.0F, 1, 100.0F, static_mix);
    std::array<float, 64> raised_audio{};
    std::array<float, 64> equivalent_audio{};
    raised_audio[0] = 1.0F;
    equivalent_audio[0] = 1.0F;
    raised.process(raised_audio, 1);
    equivalent.process(equivalent_audio, 1);
    require(audio_near(raised_audio, equivalent_audio) &&
                raised.parameters().mix == parameters.mix &&
                raised.parameters().global_mix_offset == 20.0F &&
                raised.parameters().global_mix_enabled,
            "positive offset must match effective static Mix without changing base Mix");

    adjusted.global_mix_offset = -25.0F;
    raised.set_parameters(adjusted);
    static_mix.mix = 0.25F;
    equivalent.set_parameters(static_mix);
    raised.reset();
    equivalent.reset();
    raised_audio.fill(0.0F);
    equivalent_audio.fill(0.0F);
    raised_audio[0] = 1.0F;
    equivalent_audio[0] = 1.0F;
    raised.process(raised_audio, 1);
    equivalent.process(equivalent_audio, 1);
    require(audio_near(raised_audio, equivalent_audio) &&
                raised.parameters().mix == parameters.mix &&
                raised.parameters().global_mix_offset == -25.0F,
            "live parameter update must recalculate the cached effective Mix");

    adjusted.global_mix_offset = -20.0F;
    tabletfx::TenTapDelay lowered(8000.0F, 1, 100.0F, adjusted);
    static_mix.mix = 0.3F;
    tabletfx::TenTapDelay lower_equivalent(8000.0F, 1, 100.0F, static_mix);
    std::array<float, 64> lowered_audio{};
    std::array<float, 64> lower_equivalent_audio{};
    lowered_audio[0] = 1.0F;
    lower_equivalent_audio[0] = 1.0F;
    lowered.process(lowered_audio, 1);
    lower_equivalent.process(lower_equivalent_audio, 1);
    require(audio_near(lowered_audio, lower_equivalent_audio),
            "negative offset must match effective static Mix");

    adjusted.mix = 0.9F;
    adjusted.global_mix_offset = 50.0F;
    tabletfx::TenTapDelay upper_clamped(8000.0F, 1, 100.0F, adjusted);
    static_mix.mix = 1.0F;
    tabletfx::TenTapDelay full_wet(8000.0F, 1, 100.0F, static_mix);
    adjusted.mix = 0.1F;
    adjusted.global_mix_offset = -50.0F;
    tabletfx::TenTapDelay lower_clamped(8000.0F, 1, 100.0F, adjusted);
    static_mix.mix = 0.0F;
    tabletfx::TenTapDelay full_dry(8000.0F, 1, 100.0F, static_mix);
    std::array<float, 64> upper_audio{};
    std::array<float, 64> full_wet_audio{};
    std::array<float, 64> lower_audio{};
    std::array<float, 64> full_dry_audio{};
    upper_audio[0] = full_wet_audio[0] = 1.0F;
    lower_audio[0] = full_dry_audio[0] = 1.0F;
    upper_clamped.process(upper_audio, 1);
    full_wet.process(full_wet_audio, 1);
    lower_clamped.process(lower_audio, 1);
    full_dry.process(full_dry_audio, 1);
    require(audio_near(upper_audio, full_wet_audio) &&
                audio_near(lower_audio, full_dry_audio),
            "effective Mix must clamp to full wet/dry at its endpoints");

    adjusted.global_mix_offset = 75.0F;
    tabletfx::TenTapDelay bounded_offset(8000.0F, 1, 100.0F, adjusted);
    require(bounded_offset.parameters().global_mix_offset == 50.0F,
            "project offset must remain within the shared ±50% range");
    adjusted.global_mix_offset = std::numeric_limits<float>::infinity();
    tabletfx::TenTapDelay non_finite(8000.0F, 1, 100.0F, adjusted);
    require(non_finite.parameters().global_mix_offset == 0.0F,
            "non-finite offset must fall back to zero");
}

void test_ten_tap_spacing_decay_and_stereo_ratio() {
    auto parameters = impulse_parameters();
    parameters.tap_count = 4;
    parameters.delay_time_ms = 10.0F;
    parameters.shuffle_percent = 100.0F;
    parameters.ratio_percent = 150.0F;
    parameters.spread_percent = 100.0F;
    parameters.pan_shape = tabletfx::TenTapPanShape::increasing;
    parameters.decay_percent = 0.0F;
    tabletfx::TenTapDelay delay(8000.0F, 2, 500.0F, parameters);
    require(delay.tap_delay_samples(0, 1) == 80U &&
                delay.tap_delay_samples(0, 0) == 120U,
            "right delay and project-authored left/right ratio must be applied");
    require(delay.tap_delay_samples(1, 1) == 200U &&
                delay.tap_delay_samples(2, 1) == 240U &&
                delay.tap_delay_samples(3, 1) == 360U,
            "shuffle must offset alternating taps by at most half an interval");
    require(near(delay.effective_tap_pan(0), 0.0F) &&
                near(delay.effective_tap_pan(1), 1.0F / 3.0F) &&
                near(delay.effective_tap_pan(2), 2.0F / 3.0F) &&
                near(delay.effective_tap_pan(3), 1.0F),
            "increasing pan shape must span the selected stereo spread");

    parameters.tap_count = 2;
    parameters.shuffle_percent = 0.0F;
    parameters.ratio_percent = 100.0F;
    parameters.decay_percent = 50.0F;
    parameters.tap_level_db[1] = -6.0F;
    delay.set_parameters(parameters);
    require(delay.tap_delay_samples(0, 1) == 80U &&
                delay.tap_delay_samples(1, 1) == 160U,
            "unshuffled taps must use increasing multiples of the base interval");
    require(near(delay.parameters().decay_percent, 50.0F) &&
                near(delay.parameters().tap_level_db[1], -6.0F),
            "decay and individual tap level must be independently adjustable");
}

void test_tempo_division_and_tap_count_change() {
    auto parameters = impulse_parameters();
    parameters.tap_count = 1;
    parameters.tempo_bpm = 120.0F;
    parameters.division = tabletfx::TenTapDivision::quarter;
    tabletfx::TenTapDelay delay(48000.0F, 2, 1000.0F, parameters);
    require(delay.tap_delay_samples(0, 1) == 24000U,
            "quarter-note tempo sync at 120 BPM must resolve to 500 ms");

    parameters.tap_count = 10;
    parameters.division = tabletfx::TenTapDivision::eighth_triplet;
    parameters.shuffle_percent = 0.0F;
    tabletfx::TenTapDelay ten_taps(48000.0F, 2, 2000.0F, parameters);
    require(ten_taps.tap_delay_samples(0, 1) == 8000U &&
                ten_taps.tap_delay_samples(9, 1) == 80000U,
            "tempo subdivisions must set a stable ten-tap interval");
}

void test_impulse_output_filters_mono_and_reset() {
    auto parameters = impulse_parameters();
    parameters.tap_count = 1;
    parameters.spread_percent = 0.0F;
    tabletfx::TenTapDelay delay(8000.0F, 2, 100.0F, parameters);
    std::array<float, 32> audio{};
    audio[0] = 1.0F;
    audio[1] = 1.0F;
    delay.process(audio, 2);
    require(audio[16] > 0.5F && audio[17] > 0.5F,
            "the mono-compatible first tap must emerge at the configured delay");
    require(audio[0] == 0.0F && audio[1] == 0.0F,
            "fully wet mode must not leak dry input at time zero");

    delay.reset();
    std::array<float, 32> silence{};
    delay.process(silence, 2);
    require(std::all_of(silence.begin(), silence.end(),
                        [](float sample) { return sample == 0.0F; }),
            "reset must clear delay and filter state");

    parameters.mono = true;
    parameters.low_cut_hz = 500.0F;
    parameters.high_cut_hz = 3000.0F;
    delay.set_parameters(parameters);
    std::array<float, 16> stereo{};
    stereo[0] = 1.0F;
    stereo[1] = -1.0F;
    delay.process(stereo, 2);
    require(std::all_of(stereo.begin(), stereo.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "mono mode and wet tone filters must retain finite output");
}

void test_rhythm_tap_custom_spacing_quantize_and_bounds() {
    tabletfx::RhythmTapDelayParameters parameters;
    parameters.common = impulse_parameters();
    parameters.common.tap_count = 4;
    parameters.common.decay_percent = 0.0F;
    parameters.common.spread_percent = 0.0F;
    parameters.quantize = tabletfx::TenTapDivision::free;
    parameters.feedback_percent = 0.0F;
    parameters.tap_time_values = {10.0F, 30.0F, 20.0F, 40.0F, 220.0F,
                                  220.0F, 220.0F, 220.0F, 220.0F, 220.0F};
    tabletfx::RhythmTapDelay delay(8000.0F, 1, parameters);
    require(delay.tap_delay_samples(0, 0) == 80U &&
                delay.tap_delay_samples(1, 0) == 320U &&
                delay.tap_delay_samples(2, 0) == 480U &&
                delay.tap_delay_samples(3, 0) == 800U,
            "free rhythm intervals must accumulate from the preceding repeat");
    require(delay.id() == "rhythm-tap-delay" &&
                delay.parameters().common.shuffle_percent == 0.0F &&
                delay.parameters().common.ratio_percent == 100.0F,
            "Rhythm Tap must remain distinct from Ten-Tap shuffle and stereo ratio controls");

    parameters.common.tempo_bpm = 300.0F;
    parameters.common.tap_count = 3;
    parameters.quantize = tabletfx::TenTapDivision::quarter;
    parameters.tap_time_values = {1.0F, 2.0F, 3.0F, 1.0F, 1.0F,
                                  1.0F, 1.0F, 1.0F, 1.0F, 1.0F};
    delay.set_parameters(parameters);
    require(delay.tap_delay_samples(0, 0) == 1600U &&
                delay.tap_delay_samples(1, 0) == 4800U &&
                delay.tap_delay_samples(2, 0) == 9600U,
            "quantized rhythm intervals must accumulate at the selected tempo");

    parameters.feedback_percent = 120.0F;
    parameters.common.tap_count = 0;
    parameters.tap_time_values[0] = 0.0F;
    parameters.tap_time_values[1] = 9000.0F;
    delay.set_parameters(parameters);
    const auto bounded = delay.parameters();
    require(bounded.feedback_percent == 95.0F &&
                bounded.common.tap_count == 1U &&
                bounded.tap_time_values[0] == 1.0F &&
                bounded.tap_time_values[1] == 2000.0F,
            "project-defined feedback, repeat-count, and interval bounds must be enforced");
}

void test_rhythm_tap_project_global_mix_routing_and_bounds() {
    auto parameters = tabletfx::RhythmTapDelayParameters{};
    parameters.common = impulse_parameters();
    parameters.common.tap_count = 1U;
    parameters.common.mix = 0.25F;
    parameters.common.decay_percent = 0.0F;
    parameters.feedback_percent = 0.0F;
    parameters.tap_time_values.fill(1.0F);

    tabletfx::RhythmTapDelay defaults(8000.0F, 1U, parameters);
    require(!defaults.parameters().common.global_mix_enabled &&
                defaults.parameters().common.global_mix_offset == 0.0F,
            "Rhythm Tap Global Mix must default Off at 0 pp");

    const auto render = [](tabletfx::RhythmTapDelayParameters configured) {
        tabletfx::RhythmTapDelay delay(8000.0F, 1U, configured);
        std::array<float, 64U> audio{};
        audio[0] = 0.25F;
        delay.process(audio, 1U);
        return audio;
    };
    const auto baseline = render(parameters);
    auto disabled_offset = parameters;
    disabled_offset.common.global_mix_offset = 20.0F;
    require(render(disabled_offset) == baseline,
            "stored Rhythm Tap offset must be inert while Global Mix is Off");

    auto enabled_offset = disabled_offset;
    enabled_offset.common.global_mix_enabled = true;
    auto equivalent_mix = parameters;
    equivalent_mix.common.mix = 0.45F;
    require(audio_near(render(enabled_offset), render(equivalent_mix)) &&
                enabled_offset.common.mix == parameters.common.mix,
            "enabled Rhythm Tap offset must add percentage points without changing base Mix");

    auto upper_clamp = parameters;
    upper_clamp.common.mix = 0.75F;
    upper_clamp.common.global_mix_enabled = true;
    upper_clamp.common.global_mix_offset = 50.0F;
    auto full_wet = parameters;
    full_wet.common.mix = 1.0F;
    require(audio_near(render(upper_clamp), render(full_wet)),
            "Rhythm Tap Global Mix must clamp its upper effective Mix to 100%");

    auto lower_clamp = parameters;
    lower_clamp.common.global_mix_enabled = true;
    lower_clamp.common.global_mix_offset = -50.0F;
    auto full_dry = parameters;
    full_dry.common.mix = 0.0F;
    require(audio_near(render(lower_clamp), render(full_dry)),
            "Rhythm Tap Global Mix must clamp its lower effective Mix to 0%");

    upper_clamp.common.global_mix_offset = 51.0F;
    tabletfx::RhythmTapDelay bounded(8000.0F, 1U, upper_clamp);
    require(bounded.parameters().common.global_mix_offset == 50.0F,
            "Rhythm Tap project offset must stay within ±50 pp");
    upper_clamp.common.global_mix_offset =
        std::numeric_limits<float>::quiet_NaN();
    bounded.set_parameters(upper_clamp);
    require(bounded.parameters().common.global_mix_offset == 0.0F,
            "non-finite Rhythm Tap offset must safely fall back to 0 pp");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::array<float, 64U> allocation_probe{};
    allocation_probe[0] = 0.25F;
    for (unsigned iteration = 0U; iteration < 20U; ++iteration) {
        bounded.process(allocation_probe, 1U);
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    require(allocations_after == allocations_before,
            "Rhythm Tap Global Mix must not allocate during processing");
}

void test_rhythm_tap_project_balance_scales_wet_and_dry_stereo_only() {
    tabletfx::RhythmTapDelayParameters base;
    base.common = impulse_parameters();
    base.common.tap_count = 1U;
    base.common.mix = 0.5F;
    base.common.pan_shape = tabletfx::TenTapPanShape::constant;
    base.common.decay_percent = 0.0F;
    base.feedback_percent = 0.0F;
    base.tap_time_values.fill(220.0F);
    base.tap_time_values[0] = 1.0F;

    const auto render_stereo = [base](float balance_percent) {
        auto parameters = base;
        parameters.balance_percent = balance_percent;
        tabletfx::RhythmTapDelay delay(8000.0F, 2U, parameters);
        std::array<float, 128U> audio{};
        audio[0] = 0.25F;
        audio[1] = 0.125F;
        delay.process(audio, 2U);
        return audio;
    };
    const auto center = render_stereo(0.0F);
    const auto hard_left = render_stereo(-100.0F);
    const auto hard_right = render_stereo(100.0F);
    require(std::abs(center[0]) > 0.01F && std::abs(center[1]) > 0.01F &&
                std::abs(center[16]) > 0.01F && std::abs(center[17]) > 0.01F,
            "Rhythm Tap balance fixture must exercise dry and delayed wet stereo");
    for (std::size_t frame = 0U; frame < 64U; ++frame) {
        const std::size_t offset = frame * 2U;
        require(near(hard_left[offset], center[offset]) &&
                    near(hard_left[offset + 1U], 0.0F) &&
                    near(hard_right[offset], 0.0F) &&
                    near(hard_right[offset + 1U], center[offset + 1U]),
                "project Balance must attenuate only the opposite output channel for wet and dry");
    }

    auto bounded_parameters = base;
    bounded_parameters.balance_percent = 150.0F;
    tabletfx::RhythmTapDelay bounded(8000.0F, 2U, bounded_parameters);
    require(bounded.parameters().balance_percent == 100.0F,
            "project Rhythm Tap Balance must clamp to the declared ±100% range");
    bounded_parameters.balance_percent =
        std::numeric_limits<float>::quiet_NaN();
    bounded.set_parameters(bounded_parameters);
    require(bounded.parameters().balance_percent == 0.0F,
            "non-finite Rhythm Tap Balance must safely return to center");

    auto mono_parameters = base;
    mono_parameters.balance_percent = 100.0F;
    tabletfx::RhythmTapDelay mono_balanced(8000.0F, 1U, mono_parameters);
    mono_parameters.balance_percent = 0.0F;
    tabletfx::RhythmTapDelay mono_center(8000.0F, 1U, mono_parameters);
    std::array<float, 64U> mono_audio{};
    std::array<float, 64U> mono_reference{};
    mono_audio[0] = 0.25F;
    mono_reference[0] = 0.25F;
    mono_balanced.process(mono_audio, 1U);
    mono_center.process(mono_reference, 1U);
    require(mono_audio == mono_reference,
            "Balance must be identity when a mono stream has no opposite channel");

    const std::size_t allocations_before =
        allocation_count.load(std::memory_order_relaxed);
    std::array<float, 128U> allocation_probe{};
    allocation_probe[0] = 0.25F;
    allocation_probe[1] = 0.125F;
    for (unsigned iteration = 0U; iteration < 20U; ++iteration) {
        bounded.process(allocation_probe, 2U);
    }
    const std::size_t allocations_after =
        allocation_count.load(std::memory_order_relaxed);
    require(allocations_after == allocations_before,
            "Rhythm Tap Balance must not allocate during processing");
}

void test_rhythm_tap_effect_input_gain_preserves_dry_path() {
    tabletfx::RhythmTapDelayParameters unity_parameters;
    unity_parameters.common = impulse_parameters();
    unity_parameters.common.tap_count = 1;
    unity_parameters.common.decay_percent = 0.0F;
    unity_parameters.feedback_percent = 0.0F;
    unity_parameters.tap_time_values.fill(40.0F);

    tabletfx::RhythmTapDelay unity(8000.0F, 1, unity_parameters);
    auto boosted_parameters = unity_parameters;
    boosted_parameters.input_gain_db = 6.0206F;
    tabletfx::RhythmTapDelay boosted(8000.0F, 1, boosted_parameters);
    require(near(unity.parameters().input_gain_db, 0.0F) &&
                near(boosted.parameters().input_gain_db, 6.0206F),
            "Rhythm Tap input gain must default to unity and retain its configured dB value");

    std::array<float, 400> unity_audio{};
    std::array<float, 400> boosted_audio{};
    unity_audio[0] = 0.25F;
    boosted_audio[0] = 0.25F;
    unity.process(unity_audio, 1);
    boosted.process(boosted_audio, 1);
    require(unity_audio[320] > 0.0F &&
                near(boosted_audio[320], unity_audio[320] * 2.0F, 1.0e-5F),
            "6.0206 dB input gain must double the delayed wet signal");
    std::array<float, 64> repeated_wet{};
    repeated_wet.fill(0.125F);
    const std::size_t before_gain_allocations =
        allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        boosted.process(repeated_wet, 1);
    }
    const std::size_t after_gain_allocations =
        allocation_count.load(std::memory_order_relaxed);
    require(after_gain_allocations == before_gain_allocations,
            "non-unity Rhythm Tap input gain must not allocate while processing");

    unity_parameters.common.mix = 0.0F;
    boosted_parameters = unity_parameters;
    boosted_parameters.input_gain_db = 12.0F;
    tabletfx::RhythmTapDelay dry_unity(8000.0F, 1, unity_parameters);
    tabletfx::RhythmTapDelay dry_boosted(8000.0F, 1, boosted_parameters);
    std::array<float, 400> dry_unity_audio{};
    std::array<float, 400> dry_boosted_audio{};
    for (std::size_t index = 0; index < dry_unity_audio.size(); ++index) {
        dry_unity_audio[index] = static_cast<float>(index % 13U) / 20.0F;
    }
    dry_boosted_audio = dry_unity_audio;
    dry_unity.process(dry_unity_audio, 1);
    dry_boosted.process(dry_boosted_audio, 1);
    require(dry_unity_audio == dry_boosted_audio,
            "Rhythm Tap input gain must not change the dry-only Mix output");

    auto bounded_parameters = unity_parameters;
    bounded_parameters.input_gain_db = 100.0F;
    dry_unity.set_parameters(bounded_parameters);
    require(near(dry_unity.parameters().input_gain_db, 12.0F),
            "Rhythm Tap input gain must clamp to its project maximum");
    bounded_parameters.input_gain_db = -100.0F;
    dry_unity.set_parameters(bounded_parameters);
    require(near(dry_unity.parameters().input_gain_db, -24.0F),
            "Rhythm Tap input gain must clamp to its project minimum");
    bounded_parameters.input_gain_db = std::numeric_limits<float>::quiet_NaN();
    dry_unity.set_parameters(bounded_parameters);
    require(near(dry_unity.parameters().input_gain_db, -24.0F),
            "non-finite Rhythm Tap input gain must use the prior safe setting");
}

void test_rhythm_tap_feedback_repeats_pattern_and_processing_allocates_nothing() {
    tabletfx::RhythmTapDelayParameters parameters;
    parameters.common = impulse_parameters();
    parameters.common.tap_count = 2;
    parameters.common.decay_percent = 0.0F;
    parameters.common.low_cut_hz = 0.0F;
    parameters.common.high_cut_hz = 20000.0F;
    parameters.common.mix = 1.0F;
    parameters.feedback_percent = 50.0F;
    parameters.tap_time_values.fill(1.0F);
    tabletfx::RhythmTapDelay delay(8000.0F, 1, parameters);
    std::array<float, 64> audio{};
    audio[0] = 1.0F;
    delay.process(audio, 1);
    require(audio[8] > 0.5F && audio[16] > 0.5F,
            "the input must produce the configured first rhythm pattern");
    require(audio[24] > 0.2F && audio[24] < 0.8F &&
                audio[40] > 0.08F && audio[40] < 0.45F,
            "feedback from the final repeat must regenerate the pattern with decay");

    delay.reset();
    std::array<float, 256> repeated{};
    repeated.fill(0.125F);
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        delay.process(repeated, 1);
    }
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "Rhythm Tap processing must not allocate");
}

void test_rhythm_tap_mute_fx_in_bypass_passes_dry_and_spills_tail() {
    tabletfx::RhythmTapDelayParameters parameters;
    parameters.common = impulse_parameters();
    parameters.common.tap_count = 1U;
    parameters.common.mix = 0.5F;
    parameters.quantize = tabletfx::TenTapDivision::free;
    parameters.feedback_percent = 0.0F;
    parameters.tap_time_values.fill(1.0F);
    parameters.bypass_mode = tabletfx::RhythmTapBypassMode::mute_fx_in;
    tabletfx::RhythmTapDelay delay(8000.0F, 1U, parameters);

    std::array<float, 1U> impulse{1.0F};
    delay.process(impulse, 1U);
    std::array<float, 24U> bypassed{};
    bypassed.fill(0.25F);
    const auto before = allocation_count.load(std::memory_order_relaxed);
    delay.process_bypassed(bypassed, 1U);
    const auto after = allocation_count.load(std::memory_order_relaxed);

    require(near(bypassed[0], 0.125F),
            "MUTE FX IN must pass the configured dry Mix path while bypassed");
    require(std::any_of(bypassed.begin(), bypassed.end(),
                        [](float sample) { return sample > 0.125F; }),
            "MUTE FX IN must continue the existing Rhythm Tap tail");
    require(after == before,
            "Rhythm Tap MUTE FX IN processing must not allocate");

    parameters.bypass_mode = tabletfx::RhythmTapBypassMode::thru;
    tabletfx::RhythmTapDelay thru(8000.0F, 1U, parameters);
    std::array<float, 4U> unchanged{0.1F, -0.2F, 0.3F, -0.4F};
    const auto original = unchanged;
    thru.process_bypassed(unchanged, 1U);
    require(unchanged == original,
            "THRU must preserve the bypassed audio exactly");

    parameters.common.mix = 1.0F;
    parameters.tap_time_values.fill(1.0F);
    tabletfx::RhythmTapDelay cleared(8000.0F, 1U, parameters);
    std::array<float, 1U> pending_impulse{1.0F};
    cleared.process(pending_impulse, 1U);
    std::array<float, 1U> thru_audio{0.25F};
    cleared.process_bypassed(thru_audio, 1U);
    std::array<float, 24U> after_reenable{};
    cleared.process(after_reenable, 1U);
    require(std::all_of(after_reenable.begin(), after_reenable.end(),
                        [](float sample) { return sample == 0.0F; }),
            "THRU must clear the stored tail once when bypass starts");
}

void report_rhythm_tap_bypass_callback_cost() {
    constexpr std::size_t frames = 128U;
    constexpr std::size_t callback_count = 10000U;
    constexpr double callback_budget_ns =
        1000000000.0 * static_cast<double>(frames) / 48000.0;
    const auto measure = [&](tabletfx::RhythmTapBypassMode mode,
                             const char* label) {
        tabletfx::RhythmTapDelayParameters parameters;
        parameters.common.tap_count = 10U;
        parameters.common.mix = 0.5F;
        parameters.bypass_mode = mode;
        tabletfx::RhythmTapDelay delay(48000.0F, 2U, parameters);
        std::array<float, frames * 2U> audio{};
        audio.fill(0.1F);
        std::vector<double> elapsed_ns;
        elapsed_ns.reserve(callback_count);
        std::size_t deadline_misses = 0U;
        const auto allocations_before =
            allocation_count.load(std::memory_order_relaxed);
        const auto first_start = std::chrono::steady_clock::now();
        delay.process_bypassed(audio, 2U);
        const double first_ns = std::chrono::duration<double, std::nano>(
            std::chrono::steady_clock::now() - first_start).count();
        if (first_ns > callback_budget_ns) ++deadline_misses;
        for (std::size_t callback = 0U; callback < callback_count; ++callback) {
            audio.fill(0.1F);
            const auto start = std::chrono::steady_clock::now();
            delay.process_bypassed(audio, 2U);
            const double ns = std::chrono::duration<double, std::nano>(
                std::chrono::steady_clock::now() - start).count();
            elapsed_ns.push_back(ns);
            if (ns > callback_budget_ns) ++deadline_misses;
        }
        std::sort(elapsed_ns.begin(), elapsed_ns.end());
        const auto percentile = [&](double fraction) {
            const auto index = static_cast<std::size_t>(
                fraction * static_cast<double>(elapsed_ns.size() - 1U));
            return elapsed_ns[index];
        };
        const double first_percent = 100.0 * first_ns / callback_budget_ns;
        const auto budget_percent = [&](double elapsed) {
            return 100.0 * elapsed / callback_budget_ns;
        };
        std::cout << "Rhythm Tap " << label
                  << " bypass CPU (48 kHz stereo, 128 frames, "
                  << callback_count << " callbacks): memory_bytes="
                  << delay.memory_bytes() << " first_callback_percent="
                  << first_percent << " steady_p50/p95/p99/p99.9/max_percent="
                  << budget_percent(percentile(0.50)) << "/"
                  << budget_percent(percentile(0.95)) << "/"
                  << budget_percent(percentile(0.99)) << "/"
                  << budget_percent(percentile(0.999)) << "/"
                  << budget_percent(elapsed_ns.back())
                  << " deadline_misses=" << deadline_misses
                  << " extra_heap_bytes="
                  << allocation_count.load(std::memory_order_relaxed) -
                         allocations_before
                  << " stack_tail_bytes=1024\n";
    };
    measure(tabletfx::RhythmTapBypassMode::thru, "THRU");
    measure(tabletfx::RhythmTapBypassMode::mute_fx_in, "MUTE FX IN");
}

void test_memory_cap_channel_mismatch_and_no_process_allocations() {
    tabletfx::TenTapDelay capped(384000.0F, 2, 2000.0F);
    require(capped.memory_bytes() <= sizeof(capped) +
                tabletfx::ten_tap_delay_storage_limit_bytes,
            "delay storage must stay under its fixed one-MiB cap");
    require(capped.maximum_delay_ms() < 400.0F,
            "high-rate stereo buffer must report its memory-limited maximum");
    tabletfx::RhythmTapDelay rhythm_capped(384000.0F, 2);
    require(rhythm_capped.memory_bytes() <= sizeof(rhythm_capped) +
                tabletfx::ten_tap_delay_storage_limit_bytes &&
                rhythm_capped.maximum_delay_ms() < 400.0F,
            "Rhythm Tap must honor the same high-rate stereo storage cap");

    bool rejected_layout = false;
    try {
        tabletfx::TenTapDelay invalid(48000.0F, 3);
    } catch (const std::invalid_argument&) {
        rejected_layout = true;
    }
    require(rejected_layout, "constructor must reject non-mono/stereo layouts");

    auto parameters = impulse_parameters();
    tabletfx::TenTapDelay delay(48000.0F, 2, 500.0F, parameters);
    std::array<float, 512> audio{};
    audio.fill(0.125F);
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    for (int iteration = 0; iteration < 100; ++iteration) {
        delay.process(audio, 2);
    }
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "Ten-Tap processing must not allocate");

    std::array<float, 8> wrong_layout{1, 2, 3, 4, 5, 6, 7, 8};
    const auto before_mismatch = wrong_layout;
    delay.process(wrong_layout, 1);
    require(wrong_layout == before_mismatch,
            "channel mismatch must leave the buffer unchanged");
}

} // namespace

int main() {
    try {
        test_documented_tap_count_and_project_parameter_bounds();
        test_project_global_mix_is_opt_in_and_preserves_base_mix();
        test_ten_tap_spacing_decay_and_stereo_ratio();
        test_tempo_division_and_tap_count_change();
        test_impulse_output_filters_mono_and_reset();
        test_rhythm_tap_custom_spacing_quantize_and_bounds();
        test_rhythm_tap_project_global_mix_routing_and_bounds();
        test_rhythm_tap_project_balance_scales_wet_and_dry_stereo_only();
        test_rhythm_tap_effect_input_gain_preserves_dry_path();
        test_rhythm_tap_mute_fx_in_bypass_passes_dry_and_spills_tail();
        report_rhythm_tap_bypass_callback_cost();
        test_rhythm_tap_feedback_repeats_pattern_and_processing_allocates_nothing();
        test_memory_cap_channel_mismatch_and_no_process_allocations();
    } catch (const std::exception& error) {
        std::cerr << "FAIL: " << error.what() << '\n';
        return 1;
    }
    std::cout << "PASS: Fractal-family Ten-Tap and Rhythm Tap project-authored delay controls\n";
    return 0;
}
