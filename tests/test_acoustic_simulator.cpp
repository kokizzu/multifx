#include "tabletfx/effects/acoustic_simulator.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <vector>

namespace {

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

float rms(std::span<const float> samples) {
    double sum = 0.0;
    for (const float sample : samples) {
        sum += static_cast<double>(sample) * static_cast<double>(sample);
    }
    return samples.empty()
               ? 0.0F
               : static_cast<float>(std::sqrt(sum /
                   static_cast<double>(samples.size())));
}

std::vector<float> render_tone(float frequency_hz,
                               tabletfx::AcousticSimulatorParameters parameters) {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frames = 4800U;
    constexpr float two_pi = 6.28318530717958647692F;
    std::vector<float> audio(frames);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        audio[frame] = 0.25F * std::sin(
            two_pi * frequency_hz * static_cast<float>(frame) / sample_rate);
    }
    tabletfx::AcousticSimulator effect(sample_rate, parameters);
    effect.process(audio, 1U);
    return audio;
}

} // namespace

void* operator new(std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

void test_defaults_bounds_and_fixed_storage() {
    tabletfx::AcousticSimulator effect;
    const auto defaults = effect.parameters();
    require(effect.id() == "acoustic-simulator",
            "stable Acoustic Simulator ID changed");
    require(effect.memory_bytes() == sizeof(effect),
            "effect must report its directly owned fixed state");
    require(effect.memory_bytes() <= 1024U,
            "effect state must remain below the project-authored 1 KiB bound");
    require(defaults.body_db == 2.0F && defaults.hollow_db == -3.0F &&
                defaults.attack_db == 2.0F && defaults.mix == 0.75F &&
                defaults.level_db == 0.0F && defaults.smoothing_ms == 10.0F &&
                defaults.character == tabletfx::AcousticCharacter::Natural,
            "project-authored default controls changed");

    auto invalid = defaults;
    invalid.character = static_cast<tabletfx::AcousticCharacter>(255U);
    invalid.body_db = std::numeric_limits<float>::quiet_NaN();
    invalid.hollow_db = 50.0F;
    invalid.attack_db = -50.0F;
    invalid.mix = std::numeric_limits<float>::infinity();
    invalid.level_db = -50.0F;
    invalid.smoothing_ms = -1.0F;
    effect.configure(std::numeric_limits<float>::infinity(), invalid);
    const auto bounded = effect.parameters();
    require(bounded.body_db == defaults.body_db && bounded.hollow_db == 12.0F &&
                bounded.attack_db == -12.0F && bounded.mix == defaults.mix &&
                bounded.level_db == -24.0F && bounded.smoothing_ms == 0.0F,
            "invalid effect controls were not sanitized to project bounds");
    require(bounded.character == tabletfx::AcousticCharacter::Natural,
            "invalid character profile must select the safe Natural default");

    std::array<float, 6U> stereo{0.1F, -0.2F, 0.3F, -0.4F, 0.5F, -0.6F};
    effect.process(stereo, 3U);
    require(stereo == std::array<float, 6U>{0.1F, -0.2F, 0.3F,
                                           -0.4F, 0.5F, -0.6F},
            "unsupported channel layouts must remain untouched");
}

void test_zero_mix_is_exact_dry_and_no_fixed_delay() {
    tabletfx::AcousticSimulatorParameters parameters;
    parameters.mix = 0.0F;
    parameters.level_db = 12.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::AcousticSimulator effect(48000.0F, parameters);
    std::array<float, 12U> audio{
        0.25F, -0.5F, 0.75F, -1.0F, 0.125F, -0.25F,
        0.5F, -0.75F, 1.0F, -0.125F, 0.0F, 0.375F};
    const auto original = audio;
    effect.process(audio, 2U);
    require(audio == original,
            "zero Mix must preserve input sample-for-sample with no added latency");

    std::array<float, 3U> partial{0.2F, 0.4F, 0.6F};
    effect.process(partial, 2U);
    require(partial[0] == 0.2F && partial[1] == 0.4F && partial[2] == 0.6F,
            "an incomplete final stereo frame must not be modified");
}

void test_neutral_full_wet_is_exact_identity() {
    tabletfx::AcousticSimulatorParameters parameters;
    parameters.body_db = 0.0F;
    parameters.hollow_db = 0.0F;
    parameters.attack_db = 0.0F;
    parameters.mix = 1.0F;
    parameters.level_db = 0.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::AcousticSimulator effect(48000.0F, parameters);
    std::array<float, 12U> audio{
        0.25F, -0.5F, 0.75F, -1.0F, 0.125F, -0.25F,
        0.5F, -0.75F, 1.0F, -0.125F, 0.0F, 0.375F};
    const auto original = audio;
    effect.process(audio, 2U);
    require(audio == original,
            "neutral bands at unity wet level must be exact identity");
}

void test_body_mid_and_attack_controls_shape_distinct_bands() {
    tabletfx::AcousticSimulatorParameters flat;
    flat.body_db = 0.0F;
    flat.hollow_db = 0.0F;
    flat.attack_db = 0.0F;
    flat.mix = 1.0F;
    flat.smoothing_ms = 0.0F;

    auto body = flat;
    body.body_db = 12.0F;
    auto hollow = flat;
    hollow.hollow_db = -12.0F;
    auto attack = flat;
    attack.attack_db = 12.0F;

    const auto flat_body_audio = render_tone(180.0F, flat);
    const auto shaped_body_audio = render_tone(180.0F, body);
    const auto flat_mid_audio = render_tone(650.0F, flat);
    const auto shaped_mid_audio = render_tone(650.0F, hollow);
    const auto flat_attack_audio = render_tone(6000.0F, flat);
    const auto shaped_attack_audio = render_tone(6000.0F, attack);
    const float flat_body = rms(flat_body_audio);
    const float shaped_body = rms(shaped_body_audio);
    const float flat_mid = rms(flat_mid_audio);
    const float shaped_mid = rms(shaped_mid_audio);
    const float flat_attack = rms(flat_attack_audio);
    const float shaped_attack = rms(shaped_attack_audio);

    require(shaped_body > flat_body * 2.5F,
            "Body control did not boost its project-selected low band");
    require(shaped_mid < flat_mid * 0.4F,
            "Hollow control did not reduce its project-selected low-mid band");
    require(shaped_attack > flat_attack * 2.0F,
            "Attack control did not boost its project-selected high shelf");
}

void test_character_profiles_shape_project_selected_regions() {
    tabletfx::AcousticSimulatorParameters natural;
    natural.body_db = 0.0F;
    natural.hollow_db = 0.0F;
    natural.attack_db = 0.0F;
    natural.mix = 1.0F;
    natural.smoothing_ms = 0.0F;

    auto full_body = natural;
    full_body.character = tabletfx::AcousticCharacter::FullBody;
    auto attack = natural;
    attack.character = tabletfx::AcousticCharacter::Attack;
    auto piezo_like = natural;
    piezo_like.character = tabletfx::AcousticCharacter::PiezoLike;

    const float natural_low = rms(render_tone(180.0F, natural));
    const float full_body_low = rms(render_tone(180.0F, full_body));
    const float attack_high = rms(render_tone(6000.0F, attack));
    const float natural_high = rms(render_tone(6000.0F, natural));
    const float piezo_low = rms(render_tone(180.0F, piezo_like));
    const float piezo_high = rms(render_tone(6000.0F, piezo_like));

    require(full_body_low > natural_low * 1.2F,
            "Full Body profile did not emphasize its project-selected low band");
    require(attack_high > natural_high * 1.2F,
            "Attack profile did not emphasize its project-selected high shelf");
    require(piezo_low < natural_low * 0.85F &&
                piezo_high > natural_high * 1.1F,
            "Piezo-like profile did not produce its distinct project EQ shape");
}

void test_stereo_channels_have_independent_filter_history() {
    tabletfx::AcousticSimulatorParameters parameters;
    parameters.smoothing_ms = 0.0F;
    tabletfx::AcousticSimulator stereo_effect(48000.0F, parameters);
    tabletfx::AcousticSimulator mono_effect(48000.0F, parameters);

    std::array<float, 160U> stereo{};
    std::array<float, 80U> left{};
    constexpr float two_pi = 6.28318530717958647692F;
    for (std::size_t frame = 0U; frame < left.size(); ++frame) {
        left[frame] = 0.2F * std::sin(two_pi * 180.0F *
                                      static_cast<float>(frame) / 48000.0F);
        stereo[frame * 2U] = left[frame];
        stereo[frame * 2U + 1U] = 0.15F * std::sin(
            two_pi * 650.0F * static_cast<float>(frame) / 48000.0F);
    }
    stereo_effect.process(stereo, 2U);
    mono_effect.process(left, 1U);
    for (std::size_t frame = 0U; frame < left.size(); ++frame) {
        require(stereo[frame * 2U] == left[frame],
                "left channel history must match independent mono processing");
    }
    require(stereo[stereo.size() - 2U] != stereo.back(),
            "different stereo inputs should remain independently filtered");
}

void test_parameter_ramps_are_partition_invariant_and_resettable() {
    tabletfx::AcousticSimulatorParameters initial;
    initial.body_db = 0.0F;
    initial.hollow_db = 0.0F;
    initial.attack_db = 0.0F;
    initial.mix = 1.0F;
    initial.smoothing_ms = 8.0F;
    tabletfx::AcousticSimulator one_block(48000.0F, initial);
    tabletfx::AcousticSimulator partitioned(48000.0F, initial);

    std::array<float, 512U> first_a{};
    std::array<float, 512U> first_b{};
    constexpr float two_pi = 6.28318530717958647692F;
    for (std::size_t frame = 0U; frame < first_a.size(); ++frame) {
        const float sample = 0.2F * std::sin(
            two_pi * 180.0F * static_cast<float>(frame) / 48000.0F);
        first_a[frame] = sample;
        first_b[frame] = sample;
    }
    one_block.process(first_a, 1U);
    partitioned.process(first_b, 1U);
    require(first_a == first_b, "initial outputs differed before a parameter ramp");

    auto changed = initial;
    changed.body_db = 10.0F;
    changed.hollow_db = -8.0F;
    changed.attack_db = 7.0F;
    one_block.set_parameters(changed);
    partitioned.set_parameters(changed);

    std::array<float, 4096U> raw_ramp{};
    for (std::size_t frame = 0U; frame < raw_ramp.size(); ++frame) {
        const float absolute_frame = static_cast<float>(512U + frame);
        const float sample = 0.2F * std::sin(
            two_pi * 180.0F * absolute_frame / 48000.0F);
        raw_ramp[frame] = sample;
    }
    auto ramp_a = raw_ramp;
    auto ramp_b = raw_ramp;
    one_block.process(ramp_a, 1U);
    partitioned.process(std::span<float>(ramp_b.data(), 700U), 1U);
    partitioned.process(std::span<float>(ramp_b.data() + 700U, 1300U), 1U);
    partitioned.process(std::span<float>(ramp_b.data() + 2000U, 2096U), 1U);
    require(ramp_a == ramp_b,
            "coefficient smoothing must be identical across block partitions");

    one_block.reset();
    std::array<float, 4096U> replay = raw_ramp;
    one_block.process(replay, 1U);
    tabletfx::AcousticSimulator fresh(48000.0F, changed);
    std::array<float, 4096U> fresh_replay = raw_ramp;
    fresh.process(fresh_replay, 1U);
    require(replay == fresh_replay,
            "reset must clear filter history and snap the active parameters");
}

void test_extreme_profile_retargeting_remains_finite_and_bounded() {
    constexpr float sample_rate = 48000.0F;
    constexpr float two_pi = 6.28318530717958647692F;
    tabletfx::AcousticSimulatorParameters parameters;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 1000.0F;
    tabletfx::AcousticSimulator effect(sample_rate, parameters);
    std::array<float, 128U> audio{};

    for (std::size_t block = 0U; block < 400U; ++block) {
        parameters.character = static_cast<tabletfx::AcousticCharacter>(block % 4U);
        parameters.body_db = block % 2U == 0U ? 12.0F : -12.0F;
        parameters.hollow_db = block % 3U == 0U ? 12.0F : -12.0F;
        parameters.attack_db = block % 2U == 0U ? -12.0F : 12.0F;
        parameters.level_db = block % 2U == 0U ? 12.0F : -24.0F;
        effect.set_parameters(parameters);

        for (std::size_t frame = 0U; frame < audio.size(); ++frame) {
            const float absolute_frame = static_cast<float>(
                block * audio.size() + frame);
            audio[frame] = 2.0F * std::sin(
                two_pi * 180.0F * absolute_frame / sample_rate);
        }
        effect.process(audio, 1U);
        require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                    return std::isfinite(sample) && std::abs(sample) <= 8.0F;
                }),
                "rapid extreme parameter retargeting must remain finite and bounded");
    }
}

void test_sample_rate_bounds_keep_filter_coefficients_finite() {
    const std::array<float, 5U> sample_rates{
        8000.0F, 384000.0F, 7999.0F, 384001.0F,
        std::numeric_limits<float>::quiet_NaN()};
    for (const float sample_rate : sample_rates) {
        tabletfx::AcousticSimulatorParameters parameters;
        parameters.body_db = 12.0F;
        parameters.hollow_db = -12.0F;
        parameters.attack_db = 12.0F;
        parameters.mix = 1.0F;
        parameters.level_db = 12.0F;
        parameters.smoothing_ms = 0.0F;
        tabletfx::AcousticSimulator effect(sample_rate, parameters);
        std::array<float, 128U> audio{};
        for (std::size_t frame = 0U; frame < audio.size(); ++frame) {
            audio[frame] = frame % 2U == 0U ? 4.0F : -4.0F;
        }
        effect.process(audio, 1U);
        require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                    return std::isfinite(sample) && std::abs(sample) <= 8.0F;
                }),
                "sample-rate bounds must produce finite bounded filter output");
    }
}

void test_nonfinite_recovery_and_zero_processing_allocations() {
    tabletfx::AcousticSimulator effect;
    std::array<float, 1024U> audio{};
    audio[0] = std::numeric_limits<float>::quiet_NaN();
    audio[1] = std::numeric_limits<float>::infinity();
    for (std::size_t frame = 2U; frame < audio.size(); ++frame) {
        audio[frame] = 0.2F * std::sin(
            6.28318530717958647692F * 180.0F *
            static_cast<float>(frame) / 48000.0F);
    }

    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    effect.process(audio, 1U);
    watch_allocations.store(false, std::memory_order_relaxed);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);

    require(after == before,
            "real-time processing must not allocate memory");
    require(audio[0] == 0.0F && audio[1] == 0.0F,
            "non-finite input samples must be safely muted");
    require(std::all_of(audio.begin(), audio.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "filter recovery produced a non-finite output");

    std::array<float, 2U> invalid_channels{0.25F, 0.5F};
    effect.process(invalid_channels, 0U);
    require(invalid_channels[0] == 0.25F && invalid_channels[1] == 0.5F,
            "zero-channel input must remain unchanged");
}

void test_large_finite_input_stays_bounded_and_nonfinite_samples_are_muted() {
    tabletfx::AcousticSimulatorParameters parameters;
    parameters.body_db = 12.0F;
    parameters.hollow_db = -12.0F;
    parameters.attack_db = 12.0F;
    parameters.mix = 1.0F;
    parameters.level_db = 12.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::AcousticSimulator effect(48000.0F, parameters);
    std::array<float, 8U> audio{
        1.0e30F, -1.0e30F,
        std::numeric_limits<float>::max(),
        -std::numeric_limits<float>::max(),
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(), 0.25F};
    effect.process(audio, 1U);
    require(std::all_of(audio.begin(), audio.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "extreme input/control values must not produce non-finite output");
    require(std::all_of(audio.begin(), audio.begin() + 4,
                        [](float sample) { return std::abs(sample) <= 8.0F; }),
            "finite output must stay within the project-authored output bound");
    require(audio[4] == 0.0F && audio[5] == 0.0F && audio[6] == 0.0F,
            "non-finite input samples must be replaced with silence");
}

} // namespace

int main() {
    try {
        test_defaults_bounds_and_fixed_storage();
        test_zero_mix_is_exact_dry_and_no_fixed_delay();
        test_neutral_full_wet_is_exact_identity();
        test_body_mid_and_attack_controls_shape_distinct_bands();
        test_character_profiles_shape_project_selected_regions();
        test_stereo_channels_have_independent_filter_history();
        test_parameter_ramps_are_partition_invariant_and_resettable();
        test_extreme_profile_retargeting_remains_finite_and_bounded();
        test_sample_rate_bounds_keep_filter_coefficients_finite();
        test_nonfinite_recovery_and_zero_processing_allocations();
        test_large_finite_input_stays_bounded_and_nonfinite_samples_are_muted();
        std::cout << "All Acoustic Simulator tests passed\n";
        return EXIT_SUCCESS;
    } catch (const std::exception& error) {
        std::cerr << "Acoustic Simulator test failure: " << error.what() << '\n';
        return EXIT_FAILURE;
    }
}
