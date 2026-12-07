#include "tabletfx/effects/crystal_echoes.hpp"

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

tabletfx::CrystalEchoesParameters neutral_parameters() {
    tabletfx::CrystalEchoesParameters parameters;
    parameters.mix = 1.0F;
    parameters.output_level = 1.0F;
    parameters.diffusion = 0.0F;
    parameters.shift_semitones = {0.0F, 0.0F};
    parameters.detune_cents = {0.0F, 0.0F};
    parameters.delay_ms = {0.0F, 0.0F};
    parameters.feedback = {0.0F, 0.0F};
    parameters.splice_time_ms = {8.0F, 8.0F};
    parameters.splice_beats = {0.5F, 0.5F};
    parameters.splice_tempo_sync = {false, false};
    parameters.crossfade_time_ms = 8.0F;
    parameters.voice_level = {1.0F, 0.0F};
    parameters.pan = {0.0F, 0.0F};
    return parameters;
}

std::vector<float> render_direction(tabletfx::CrystalDirection direction) {
    auto parameters = neutral_parameters();
    parameters.direction = direction;
    tabletfx::CrystalEchoes effect(48000.0F, 1U, parameters);
    std::vector<float> samples(24000U);
    for (std::size_t i = 0; i < samples.size(); ++i) {
        const float phase = static_cast<float>(i) * 0.0314159F;
        samples[i] = 0.2F * std::sin(phase) +
                     0.1F * std::sin(phase * 0.37F);
    }
    effect.process(samples, 1U);
    return samples;
}

std::vector<float> render_feedback(tabletfx::CrystalFeedbackMode type) {
    auto parameters = neutral_parameters();
    parameters.feedback_mode = type;
    parameters.shift_semitones = {7.0F, -5.0F};
    parameters.delay_ms = {4.0F, 7.0F};
    parameters.feedback = {0.65F, 0.45F};
    parameters.voice_level = {0.7F, 0.6F};
    tabletfx::CrystalEchoes effect(48000.0F, 1U, parameters);
    std::vector<float> samples(48000U, 0.0F);
    samples[0] = 0.75F;
    effect.process(samples, 1U);
    return samples;
}

void test_defaults_bounds_and_memory() {
    tabletfx::CrystalEchoes effect;
    const auto defaults = effect.parameters();
    require(effect.id() == "crystal-echoes",
            "Crystal Echoes stable ID changed");
    require(effect.channels() == 2U && effect.sample_rate() == 48000.0F,
            "stereo 48 kHz defaults changed");
    require(defaults.shift_semitones == std::array<float, 2>{12.0F, 7.0F} &&
                defaults.detune_cents == std::array<float, 2>{0.0F, 0.0F} &&
                defaults.delay_ms == std::array<float, 2>{350.0F, 525.0F} &&
                defaults.delay_beats == std::array<float, 2>{1.0F, 1.5F} &&
                defaults.splice_time_ms == std::array<float, 2>{80.0F, 80.0F} &&
                defaults.splice_beats == std::array<float, 2>{0.5F, 0.5F} &&
                defaults.feedback == std::array<float, 2>{0.28F, 0.24F} &&
                defaults.delay_tempo_sync == std::array<bool, 2>{false, false} &&
                defaults.splice_tempo_sync == std::array<bool, 2>{false, false} &&
                defaults.voice_level == std::array<float, 2>{0.55F, 0.55F} &&
                defaults.pan == std::array<float, 2>{-0.65F, 0.65F} &&
                defaults.crossfade_time_ms == 8.0F && defaults.mix == 0.3F &&
                defaults.output_level == 1.0F && defaults.tempo_bpm == 120.0F &&
                defaults.diffusion == 0.0F && defaults.diffusion_time_ms == 20.0F,
            "project-authored Crystal Echoes defaults changed");
    require(effect.memory_bytes() > sizeof(effect) &&
                effect.memory_bytes() < 3U * 1024U * 1024U,
            "48 kHz stereo state is unexpectedly large or unreported");
    require(effect.fixed_latency_samples() == 0U &&
                effect.maximum_wet_read_lookback_samples() > 0U &&
                effect.maximum_wet_read_lookback_samples() < 5000U,
            "the granular pitch look-back estimate is outside its expected bound");

    auto extreme = defaults;
    extreme.feedback_mode = static_cast<tabletfx::CrystalFeedbackMode>(99U);
    extreme.direction = static_cast<tabletfx::CrystalDirection>(99U);
    extreme.shift_semitones[0] = 99.0F;
    extreme.detune_cents[0] = 200.0F;
    extreme.delay_ms[0] = 9000.0F;
    extreme.delay_beats[0] = 100.0F;
    extreme.feedback[0] = 1.0F;
    extreme.splice_time_ms[0] = 0.0F;
    extreme.splice_beats[0] = 100.0F;
    extreme.crossfade_time_ms = 0.0F;
    extreme.voice_level[0] = 4.0F;
    extreme.pan[0] = -4.0F;
    extreme.mix = -2.0F;
    extreme.output_level = 20.0F;
    extreme.tempo_bpm = 900.0F;
    extreme.diffusion = 2.0F;
    extreme.diffusion_time_ms = 1000.0F;
    effect.configure(extreme);
    const auto bounded = effect.parameters();
    require(bounded.feedback_mode == tabletfx::CrystalFeedbackMode::Dual &&
                bounded.direction == tabletfx::CrystalDirection::Forward &&
                bounded.shift_semitones[0] == 24.0F &&
                bounded.detune_cents[0] == 50.0F &&
                bounded.delay_ms[0] == 2000.0F &&
                bounded.delay_beats[0] == 16.0F &&
                bounded.feedback[0] == 0.85F &&
                bounded.splice_time_ms[0] == 5.0F &&
                bounded.splice_beats[0] == 1.0F &&
                bounded.crossfade_time_ms == 1.0F &&
                bounded.voice_level[0] == 1.0F &&
                bounded.pan[0] == -1.0F &&
                bounded.mix == 0.0F && bounded.output_level == 2.0F &&
                bounded.tempo_bpm == 300.0F && bounded.diffusion == 1.0F &&
                bounded.diffusion_time_ms == 20.0F,
            "project-authored controls did not clamp to safe bounds");

    auto invalid = bounded;
    invalid.shift_semitones[0] = std::numeric_limits<float>::quiet_NaN();
    invalid.delay_ms[0] = std::numeric_limits<float>::infinity();
    invalid.feedback[0] = -std::numeric_limits<float>::infinity();
    invalid.mix = std::numeric_limits<float>::quiet_NaN();
    invalid.tempo_bpm = std::numeric_limits<float>::quiet_NaN();
    effect.set_parameters(invalid);
    const auto safe = effect.parameters();
    require(safe.shift_semitones[0] == 12.0F &&
                safe.delay_ms[0] == 350.0F &&
                safe.feedback[0] == 0.28F &&
                safe.mix == 0.3F && safe.tempo_bpm == 120.0F,
            "non-finite controls did not fall back to safe defaults");
}

void test_tempo_splice_controls_are_bounded() {
    auto parameters = neutral_parameters();
    parameters.tempo_bpm = 120.0F;
    parameters.splice_tempo_sync[0] = true;
    parameters.splice_beats[0] = 0.25F;
    parameters.shift_semitones[0] = 12.0F;
    tabletfx::CrystalEchoes effect(48000.0F, 1U, parameters);
    require(effect.parameters().splice_tempo_sync[0],
            "tempo-synced splice mode was not retained");
    require(effect.maximum_wet_read_lookback_samples() == 5760U,
            "tempo-synced splice size did not affect wet grain look-back");

    parameters.splice_tempo_sync[0] = false;
    parameters.splice_time_ms[0] = 8.0F;
    tabletfx::CrystalEchoes free(48000.0F, 1U, parameters);
    require(free.maximum_wet_read_lookback_samples() == 384U,
            "free splice size did not retain its independent time setting");
}

void test_tempo_synced_delay_uses_shared_bpm() {
    auto parameters = neutral_parameters();
    parameters.delay_tempo_sync[0] = true;
    parameters.delay_beats[0] = 0.25F;
    parameters.tempo_bpm = 120.0F;
    tabletfx::CrystalEchoes effect(48000.0F, 1U, parameters);
    std::vector<float> samples(6004U, 0.0F);
    samples[0] = 1.0F;
    effect.process(samples, 1U);
    require(std::abs(samples[6000U] - 1.0F) < 1.0e-5F,
            "quarter-note BPM division did not set a 125 ms delay at 120 BPM");
    require(std::abs(samples[5999U]) < 1.0e-5F,
            "tempo-synced delay emitted the impulse before its selected beat");
}

void test_forward_reverse_and_finite_audio() {
    const auto forward = render_direction(tabletfx::CrystalDirection::Forward);
    const auto reverse = render_direction(tabletfx::CrystalDirection::Reverse);
    require(forward.size() == reverse.size(),
            "direction renders have inconsistent sizes");
    float maximum_difference = 0.0F;
    for (std::size_t i = 0; i < forward.size(); ++i) {
        require(std::isfinite(forward[i]) && std::isfinite(reverse[i]),
                "direction processing generated non-finite audio");
        maximum_difference = std::max(maximum_difference,
                                      std::abs(forward[i] - reverse[i]));
    }
    require(maximum_difference > 0.01F,
            "reverse granules did not differ from forward granules");

    auto parameters = neutral_parameters();
    parameters.diffusion = 1.0F;
    parameters.diffusion_time_ms = 20.0F;
    tabletfx::CrystalEchoes effect(48000.0F, 2U, parameters);
    std::array<float, 8192> samples{};
    samples[0] = 0.75F;
    samples[1] = -0.5F;
    samples[19] = std::numeric_limits<float>::quiet_NaN();
    samples[21] = std::numeric_limits<float>::infinity();
    effect.process(samples, 2U);
    for (const float sample : samples) {
        require(std::isfinite(sample),
                "non-finite input or diffusion generated invalid audio");
    }
}

void test_feedback_modes_produce_distinct_recirculation() {
    const auto dual = render_feedback(tabletfx::CrystalFeedbackMode::Dual);
    const auto both = render_feedback(tabletfx::CrystalFeedbackMode::Both);
    const auto ping_pong = render_feedback(tabletfx::CrystalFeedbackMode::PingPong);
    const auto difference = [](const std::vector<float>& left,
                               const std::vector<float>& right) {
        float maximum = 0.0F;
        for (std::size_t i = 0; i < left.size(); ++i) {
            maximum = std::max(maximum, std::abs(left[i] - right[i]));
        }
        return maximum;
    };
    require(difference(dual, both) > 1.0e-4F,
            "Both feedback mode matched Dual for asymmetric voices");
    require(difference(dual, ping_pong) > 1.0e-4F,
            "Ping-Pong feedback mode matched Dual for asymmetric voices");
}

void test_bypass_tails_and_reset() {
    auto parameters = neutral_parameters();
    parameters.delay_ms[0] = 5.0F;
    parameters.feedback[0] = 0.55F;
    tabletfx::CrystalEchoes effect(48000.0F, 1U, parameters);
    std::vector<float> input(2048U, 0.0F);
    input[0] = 0.8F;
    effect.process(input, 1U);

    std::vector<float> bypassed(4096U, 0.0F);
    effect.process_bypassed(bypassed, 1U);
    const auto tail = std::max_element(
        bypassed.begin(), bypassed.end(),
        [](float a, float b) { return std::abs(a) < std::abs(b); });
    require(tail != bypassed.end() && std::abs(*tail) > 1.0e-4F,
            "bypass did not preserve a stored feedback tail");

    effect.reset();
    std::array<float, 8> dry{0.2F, -0.1F, 0.05F, -0.025F,
                             0.125F, 0.0F, -0.2F, 0.3F};
    const auto expected = dry;
    effect.process_bypassed(dry, 1U);
    require(dry == expected,
            "a reset effect changed bypassed dry input without stored tails");

    effect.reset();
    std::vector<float> first(4096U, 0.0F);
    first[0] = 0.5F;
    effect.process(first, 1U);
    effect.reset();
    std::vector<float> second(4096U, 0.0F);
    second[0] = 0.5F;
    effect.process(second, 1U);
    require(first == second,
            "reset did not reproduce a deterministic fresh render");
}

void test_chunk_partition_invariance_and_allocation_free_callback() {
    auto parameters = neutral_parameters();
    parameters.feedback_mode = tabletfx::CrystalFeedbackMode::PingPong;
    parameters.shift_semitones = {12.0F, -7.0F};
    parameters.feedback = {0.3F, 0.2F};
    parameters.diffusion = 0.35F;
    tabletfx::CrystalEchoes whole(48000.0F, 2U, parameters);
    tabletfx::CrystalEchoes chunked(48000.0F, 2U, parameters);

    std::vector<float> input(48000U * 2U);
    for (std::size_t frame = 0; frame < input.size() / 2U; ++frame) {
        const float value = 0.2F * std::sin(static_cast<float>(frame) * 0.013F);
        input[frame * 2U] = value;
        input[frame * 2U + 1U] = -0.7F * value;
    }
    auto whole_output = input;
    auto chunked_output = input;
    whole.process(whole_output, 2U);
    constexpr std::size_t chunk_frames = 127U;
    for (std::size_t frame = 0; frame < chunked_output.size() / 2U;
         frame += chunk_frames) {
        const std::size_t frames = std::min(
            chunk_frames, chunked_output.size() / 2U - frame);
        const std::size_t offset = frame * 2U;
        chunked.process(
            std::span<float>(chunked_output).subspan(offset, frames * 2U), 2U);
    }
    require(whole_output == chunked_output,
            "block partitioning changed the rendered sample stream");
    require(whole.fixed_latency_samples() == 0U,
            "the direct dry path unexpectedly gained fixed latency");

    std::array<float, 512> callback{};
    callback.fill(0.1F);
    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    whole.process(callback, 2U);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);
    require(before == after,
            "audio callback allocated memory");

    std::array<float, 5> odd_stereo{0.1F, -0.1F, 0.2F, -0.2F, 0.75F};
    const float trailing = odd_stereo.back();
    whole.process(odd_stereo, 2U);
    require(odd_stereo.back() == trailing,
            "incomplete trailing stereo frame was overwritten");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_bounds_and_memory();
        test_tempo_splice_controls_are_bounded();
        test_tempo_synced_delay_uses_shared_bpm();
        test_forward_reverse_and_finite_audio();
        test_feedback_modes_produce_distinct_recirculation();
        test_bypass_tails_and_reset();
        test_chunk_partition_invariance_and_allocation_free_callback();
    } catch (const std::exception& error) {
        std::cerr << "Crystal Echoes test failed: " << error.what() << '\n';
        return 1;
    }
    std::cout << "Crystal Echoes tests passed\n";
    return 0;
}
