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
#include <string_view>
#include <vector>

namespace {

std::atomic<bool> g_track_allocations{false};
std::atomic<std::size_t> g_allocation_count{0U};

constexpr float kPi = 3.14159265358979323846F;

void require(bool condition, std::string_view message) {
    if (!condition) {
        throw std::runtime_error(std::string(message));
    }
}

[[nodiscard]] float sine(float frequency, std::size_t frame,
                         float sample_rate = 48000.0F) {
    const float time = static_cast<float>(frame) / sample_rate;
    return std::sin(2.0F * kPi * frequency * time);
}

[[nodiscard]] float crossing_frequency(const std::vector<float>& interleaved,
                                       std::size_t channel,
                                       std::uint16_t channels,
                                       std::size_t first_frame,
                                       std::size_t last_frame,
                                       float sample_rate) {
    std::size_t crossings = 0U;
    float previous = interleaved[first_frame * channels + channel];
    for (std::size_t frame = first_frame + 1U; frame < last_frame; ++frame) {
        const float current = interleaved[frame * channels + channel];
        if (previous <= 0.0F && current > 0.0F) {
            ++crossings;
        }
        previous = current;
    }
    const float duration = static_cast<float>(last_frame - first_frame) /
                           sample_rate;
    return duration > 0.0F ? static_cast<float>(crossings) / duration : 0.0F;
}

[[nodiscard]] float max_abs(const std::vector<float>& values) {
    float result = 0.0F;
    for (const float value : values) {
        result = std::max(result, std::abs(value));
    }
    return result;
}

[[nodiscard]] float squared_difference(const std::vector<float>& lhs,
                                       const std::vector<float>& rhs) {
    require(lhs.size() == rhs.size(), "audio vectors differ in size");
    float sum = 0.0F;
    for (std::size_t index = 0; index < lhs.size(); ++index) {
        const float difference = lhs[index] - rhs[index];
        sum += difference * difference;
    }
    return sum;
}

void fill_guitar_signal(std::vector<float>& audio, std::uint16_t channels,
                        std::size_t first_frame = 0U) {
    const std::size_t frames = audio.size() / channels;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const std::size_t absolute = first_frame + frame;
        const float sample = 0.24F * sine(220.0F, absolute) +
                             0.13F * sine(440.0F, absolute) +
                             0.08F * sine(997.0F, absolute);
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            audio[frame * channels + channel] = sample;
        }
    }
}

void fill_rising_ramp(std::vector<float>& audio, std::uint16_t channels,
                      float slope) {
    const std::size_t frames = audio.size() / channels;
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const float sample = slope * static_cast<float>(frame);
        for (std::uint16_t channel = 0; channel < channels; ++channel) {
            audio[frame * channels + channel] = sample;
        }
    }
}

void test_identity_dry_path_and_memory() {
    tabletfx::CrystalEchoesParameters parameters;
    parameters.mix = 0.0F;
    tabletfx::CrystalEchoes effect(48000.0F, parameters);

    std::vector<float> audio(512U * 2U);
    for (std::size_t frame = 0; frame < audio.size() / 2U; ++frame) {
        audio[frame * 2U] = 0.2F * sine(173.0F, frame);
        audio[frame * 2U + 1U] = -0.15F * sine(281.0F, frame);
    }
    const auto original = audio;
    effect.process(audio, 2U);
    require(audio == original, "mix=0 must preserve the immediate stereo dry path");
    require(effect.memory_bytes() > sizeof(effect),
            "memory_bytes must include preallocated histories");
    require(effect.input_history_capacity_frames() >= 48000U * 6U / 10U,
            "shared input history must cover worst-case reversed grains");
    require(effect.delay_history_capacity_frames() >= 96000U,
            "delay storage must cover the documented 2 s range at 48 kHz");
}

void test_independent_pitch_voices() {
    tabletfx::CrystalEchoesParameters parameters;
    parameters.shift_semitones = {12.0F, 0.0F};
    parameters.detune_cents = {0.0F, 0.0F};
    parameters.delay_ms = {0.0F, 0.0F};
    parameters.splice_time_ms = {80.0F, 80.0F};
    parameters.crossfade_time_ms = 20.0F;
    parameters.feedback = {0.0F, 0.0F};
    parameters.voice_level = {1.0F, 1.0F};
    parameters.pan = {-1.0F, 1.0F};
    parameters.mix = 1.0F;
    parameters.output_level = 1.0F;
    tabletfx::CrystalEchoes effect(48000.0F, parameters);

    constexpr std::size_t frames = 48000U;
    std::vector<float> audio(frames * 2U);
    for (std::size_t frame = 0; frame < frames; ++frame) {
        const float value = 0.2F * sine(220.0F, frame);
        audio[frame * 2U] = value;
        audio[frame * 2U + 1U] = value;
    }
    effect.process(audio, 2U);

    const float left_hz = crossing_frequency(audio, 0U, 2U,
                                              24000U, 46000U, 48000.0F);
    const float right_hz = crossing_frequency(audio, 1U, 2U,
                                               24000U, 46000U, 48000.0F);
    require(std::abs(left_hz - 440.0F) < 45.0F,
            "voice 1 should shift independently by one octave");
    require(std::abs(right_hz - 220.0F) < 35.0F,
            "voice 2 should retain its independent unshifted pitch");
}

void test_reverse_and_crossfade_change_splices() {
    tabletfx::CrystalEchoesParameters forward_parameters;
    forward_parameters.shift_semitones = {7.0F, -12.0F};
    forward_parameters.delay_ms = {0.0F, 0.0F};
    forward_parameters.splice_time_ms = {80.0F, 65.0F};
    forward_parameters.crossfade_time_ms = 12.0F;
    forward_parameters.feedback = {0.0F, 0.0F};
    forward_parameters.pan = {-0.5F, 0.5F};
    forward_parameters.mix = 1.0F;

    tabletfx::CrystalEchoesParameters reverse_parameters = forward_parameters;
    reverse_parameters.direction = tabletfx::CrystalDirection::Reverse;

    constexpr std::size_t frames = 24000U;
    std::vector<float> forward(frames * 2U);
    std::vector<float> reverse(frames * 2U);
    fill_guitar_signal(forward, 2U);
    reverse = forward;
    tabletfx::CrystalEchoes forward_effect(48000.0F, forward_parameters);
    tabletfx::CrystalEchoes reverse_effect(48000.0F, reverse_parameters);
    forward_effect.process(forward, 2U);
    reverse_effect.process(reverse, 2U);
    require(squared_difference(forward, reverse) > 1.0F,
            "reverse direction must change granule playback");

    auto short_crossfade_parameters = forward_parameters;
    auto long_crossfade_parameters = forward_parameters;
    short_crossfade_parameters.direction = tabletfx::CrystalDirection::Forward;
    long_crossfade_parameters.direction = tabletfx::CrystalDirection::Forward;
    short_crossfade_parameters.crossfade_time_ms = 2.0F;
    long_crossfade_parameters.crossfade_time_ms = 35.0F;
    std::vector<float> short_crossfade(frames * 2U);
    std::vector<float> long_crossfade(frames * 2U);
    fill_guitar_signal(short_crossfade, 2U);
    long_crossfade = short_crossfade;
    tabletfx::CrystalEchoes short_effect(48000.0F,
                                         short_crossfade_parameters);
    tabletfx::CrystalEchoes long_effect(48000.0F,
                                        long_crossfade_parameters);
    short_effect.process(short_crossfade, 2U);
    long_effect.process(long_crossfade, 2U);
    require(squared_difference(short_crossfade, long_crossfade) > 0.01F,
            "crossfade time must change splice transitions");
}

void test_reverse_snippets_reverse_content_and_keep_input_order() {
    constexpr float sample_rate = 8000.0F;
    constexpr std::size_t splice_frames = 320U;
    constexpr std::size_t crossfade_frames = 16U;
    constexpr std::size_t hop_frames = splice_frames - crossfade_frames;
    constexpr std::size_t frames = 8192U;
    constexpr float ramp_slope = 0.0001F;

    tabletfx::CrystalEchoesParameters parameters;
    parameters.shift_semitones = {0.0F, 0.0F};
    parameters.detune_cents = {0.0F, 0.0F};
    parameters.delay_ms = {0.0F, 0.0F};
    parameters.splice_time_ms = {40.0F, 40.0F};
    parameters.crossfade_time_ms = 2.0F;
    parameters.feedback = {0.0F, 0.0F};
    parameters.voice_level = {1.0F, 0.0F};
    parameters.pan = {-1.0F, 1.0F};
    parameters.mix = 1.0F;
    parameters.direction = tabletfx::CrystalDirection::Reverse;

    std::vector<float> audio(frames * 2U);
    fill_rising_ramp(audio, 2U, ramp_slope);
    tabletfx::CrystalEchoes effect(sample_rate, parameters);
    effect.process(audio, 2U);

    // Away from the splice crossfade, the selected head should walk backwards
    // through each input segment: a rising input ramp becomes a falling output
    // ramp. At the same phase in later grains, the source should advance to the
    // next input segment, retaining the recorded order between snippets.
    const std::size_t phase = crossfade_frames + 8U;
    constexpr std::size_t first_cycle = 4U;
    constexpr std::size_t measured_cycles = 8U;
    float previous_grain_level = 0.0F;
    for (std::size_t cycle = first_cycle;
         cycle < first_cycle + measured_cycles; ++cycle) {
        const std::size_t first_frame = cycle * hop_frames + phase;
        const float first_sample = audio[first_frame * 2U];
        for (std::size_t offset = 1U; offset < 32U; ++offset) {
            const float current = audio[(first_frame + offset) * 2U];
            require(current < audio[(first_frame + offset - 1U) * 2U],
                    "reverse grain content must run backwards within a snippet");
        }
        if (cycle > first_cycle) {
            require(first_sample > previous_grain_level +
                        static_cast<float>(hop_frames) * ramp_slope * 0.8F,
                    "successive reverse snippets must retain input order");
        }
        previous_grain_level = first_sample;
    }
}

void test_splice_crossfade_reduces_boundary_steps() {
    constexpr float sample_rate = 8000.0F;
    constexpr std::size_t splice_frames = 320U;
    constexpr std::size_t frames = 8192U;
    constexpr float ramp_slope = 0.0001F;

    tabletfx::CrystalEchoesParameters short_parameters;
    short_parameters.shift_semitones = {0.0F, 0.0F};
    short_parameters.detune_cents = {0.0F, 0.0F};
    short_parameters.delay_ms = {0.0F, 0.0F};
    short_parameters.splice_time_ms = {40.0F, 40.0F};
    short_parameters.crossfade_time_ms = 1.0F;
    short_parameters.feedback = {0.0F, 0.0F};
    short_parameters.voice_level = {1.0F, 0.0F};
    short_parameters.pan = {-1.0F, 1.0F};
    short_parameters.mix = 1.0F;
    short_parameters.direction = tabletfx::CrystalDirection::Reverse;
    auto long_parameters = short_parameters;
    long_parameters.crossfade_time_ms = 10.0F;

    std::vector<float> short_audio(frames * 2U);
    fill_rising_ramp(short_audio, 2U, ramp_slope);
    auto long_audio = short_audio;
    tabletfx::CrystalEchoes short_effect(sample_rate, short_parameters);
    tabletfx::CrystalEchoes long_effect(sample_rate, long_parameters);
    short_effect.process(short_audio, 2U);
    long_effect.process(long_audio, 2U);

    const auto maximum_crossfade_step = [splice_frames](
                                           const std::vector<float>& audio,
                                           std::size_t crossfade_frames) {
        const std::size_t hop_frames = splice_frames - crossfade_frames;
        float maximum_step = 0.0F;
        // Skip startup; measure only the head-to-head overlap at each splice.
        for (std::size_t cycle = 4U; cycle < 20U; ++cycle) {
            const std::size_t start = cycle * hop_frames;
            for (std::size_t phase = 0U; phase < crossfade_frames; ++phase) {
                const std::size_t frame = start + phase;
                const float step = std::abs(
                    audio[(frame + 1U) * 2U] - audio[frame * 2U]);
                maximum_step = std::max(maximum_step, step);
            }
        }
        return maximum_step;
    };

    const float short_step = maximum_crossfade_step(short_audio, 8U);
    const float long_step = maximum_crossfade_step(long_audio, 80U);
    require(short_step > 0.0F && long_step > 0.0F,
            "crossfade seam measurement must observe nonzero transitions");
    require(long_step < short_step * 0.5F,
            "longer crossfade must reduce the maximum splice transition step");
}

void test_feedback_modes_and_bounds() {
    tabletfx::CrystalEchoesParameters parameters;
    parameters.shift_semitones = {12.0F, -12.0F};
    parameters.delay_ms = {24.0F, 37.0F};
    parameters.splice_time_ms = {40.0F, 55.0F};
    parameters.crossfade_time_ms = 15.0F;
    parameters.feedback = {0.84F, 0.79F};
    parameters.voice_level = {0.8F, 0.8F};
    parameters.mix = 1.0F;

    constexpr std::size_t frames = 48000U;
    std::vector<float> dual(frames * 2U, 0.0F);
    std::vector<float> both(frames * 2U, 0.0F);
    std::vector<float> ping_pong(frames * 2U, 0.0F);
    fill_guitar_signal(dual, 2U);
    both = dual;
    ping_pong = dual;
    auto dual_parameters = parameters;
    auto both_parameters = parameters;
    auto ping_pong_parameters = parameters;
    dual_parameters.feedback_mode = tabletfx::CrystalFeedbackMode::Dual;
    both_parameters.feedback_mode = tabletfx::CrystalFeedbackMode::Both;
    ping_pong_parameters.feedback_mode = tabletfx::CrystalFeedbackMode::PingPong;
    tabletfx::CrystalEchoes dual_effect(48000.0F, dual_parameters);
    tabletfx::CrystalEchoes both_effect(48000.0F, both_parameters);
    tabletfx::CrystalEchoes ping_pong_effect(48000.0F, ping_pong_parameters);
    dual_effect.process(dual, 2U);
    both_effect.process(both, 2U);
    ping_pong_effect.process(ping_pong, 2U);
    const float both_difference = squared_difference(dual, both);
    const float ping_pong_difference = squared_difference(dual, ping_pong);
    std::cout << "feedback routing differences: BOTH=" << both_difference
              << " PING-PONG=" << ping_pong_difference << '\n';
    require(both_difference > 1.0e-4F,
            "Both feedback must route the two crystal voices together");
    require(ping_pong_difference > 1.0e-4F,
            "Ping-Pong feedback must cross-route the crystal voices");
    require(std::all_of(both.begin(), both.end(),
                        [](float value) { return std::isfinite(value); }),
            "high feedback output must remain finite");
    require(max_abs(both) <= 4.0F,
            "high feedback output must remain bounded by the internal safety limit");

    auto worst_parameters = parameters;
    worst_parameters.feedback_mode = tabletfx::CrystalFeedbackMode::Both;
    worst_parameters.feedback = {0.90F, 0.90F};
    worst_parameters.delay_ms = {5.0F, 5.0F};
    worst_parameters.splice_time_ms = {35.0F, 35.0F};
    worst_parameters.shift_semitones = {24.0F, -24.0F};
    tabletfx::CrystalEchoes worst_effect(48000.0F, worst_parameters);
    std::vector<float> sustained(96000U * 2U);
    fill_guitar_signal(sustained, 2U);
    worst_effect.process(sustained, 2U);
    require(std::all_of(sustained.begin(), sustained.end(),
                        [](float value) { return std::isfinite(value); }),
            "maximum feedback and pitch settings must remain finite");
    require(max_abs(sustained) <= 4.0F,
            "maximum feedback and pitch settings must remain bounded");
}

void test_max_feedback_decays_without_sustained_clipping() {
    constexpr std::size_t delay_frames = 240U;
    constexpr std::size_t echo_period_frames = delay_frames + 1U;
    constexpr std::size_t frames = 8192U;

    tabletfx::CrystalEchoesParameters parameters;
    parameters.shift_semitones = {0.0F, 0.0F};
    parameters.detune_cents = {0.0F, 0.0F};
    parameters.delay_ms = {5.0F, 5.0F};
    parameters.splice_time_ms = {40.0F, 40.0F};
    parameters.crossfade_time_ms = 10.0F;
    parameters.feedback = {0.90F, 0.0F};
    parameters.voice_level = {1.0F, 0.0F};
    parameters.pan = {-1.0F, 1.0F};
    parameters.mix = 1.0F;
    parameters.output_level = 1.0F;

    std::vector<float> audio(frames * 2U, 0.0F);
    audio[0] = 0.5F;
    audio[1] = 0.5F;
    tabletfx::CrystalEchoes effect(48000.0F, parameters);
    effect.process(audio, 2U);

    std::array<float, 9> echo_peaks{};
    for (std::size_t repeat = 0; repeat < echo_peaks.size(); ++repeat) {
        const std::size_t center = delay_frames + 1U +
                                   repeat * echo_period_frames;
        for (std::size_t offset = 0U; offset <= 2U; ++offset) {
            const std::size_t frame = center + offset;
            echo_peaks[repeat] = std::max(
                echo_peaks[repeat], std::abs(audio[frame * 2U]));
            if (frame > 0U) {
                echo_peaks[repeat] = std::max(
                    echo_peaks[repeat], std::abs(audio[(frame - 1U) * 2U]));
            }
        }
    }
    require(echo_peaks[0] > 0.4F,
            "the impulse should produce a measurable first echo");
    for (std::size_t repeat = 1U; repeat < echo_peaks.size(); ++repeat) {
        require(echo_peaks[repeat] > echo_peaks[repeat - 1U] * 0.85F &&
                    echo_peaks[repeat] < echo_peaks[repeat - 1U] * 0.95F,
                "maximum feedback should produce a decaying repeat sequence");
    }

    const auto clipped_samples = std::count_if(
        audio.begin(), audio.end(), [](float value) {
            return std::abs(value) >= 3.99F;
        });
    require(clipped_samples == 0U && max_abs(audio) < 1.0F,
            "a sub-unity impulse at maximum feedback must decay without sustained clipping");
}

void test_stereo_panning_and_mono_processing() {
    tabletfx::CrystalEchoesParameters parameters;
    parameters.shift_semitones = {0.0F, 0.0F};
    parameters.delay_ms = {0.0F, 0.0F};
    parameters.splice_time_ms = {40.0F, 40.0F};
    parameters.crossfade_time_ms = 15.0F;
    parameters.feedback = {0.0F, 0.0F};
    parameters.voice_level = {1.0F, 0.0F};
    parameters.pan = {-1.0F, 1.0F};
    parameters.mix = 1.0F;
    tabletfx::CrystalEchoes effect(48000.0F, parameters);
    std::vector<float> stereo(4096U * 2U);
    for (std::size_t frame = 0; frame < stereo.size() / 2U; ++frame) {
        const float value = 0.2F * sine(330.0F, frame);
        stereo[frame * 2U] = value;
        stereo[frame * 2U + 1U] = value;
    }
    effect.process(stereo, 2U);
    float left_energy = 0.0F;
    float right_energy = 0.0F;
    for (std::size_t frame = 0; frame < stereo.size() / 2U; ++frame) {
        left_energy += stereo[frame * 2U] * stereo[frame * 2U];
        right_energy += stereo[frame * 2U + 1U] * stereo[frame * 2U + 1U];
    }
    require(left_energy > 1.0F,
            "left-panned first voice should be present in the left channel");
    require(right_energy < 1.0e-6F,
            "disabled second voice should not leak into the right channel");

    tabletfx::CrystalEchoes mono_effect(48000.0F, parameters);
    std::vector<float> mono(1024U);
    for (std::size_t frame = 0; frame < mono.size(); ++frame) {
        mono[frame] = 0.1F * sine(165.0F, frame);
    }
    mono_effect.process(mono, 1U);
    require(std::all_of(mono.begin(), mono.end(),
                        [](float value) { return std::isfinite(value); }),
            "mono input must process with finite output");
}

void test_block_size_invariance_and_reset() {
    tabletfx::CrystalEchoesParameters parameters;
    parameters.feedback = {0.35F, 0.30F};
    parameters.delay_ms = {34.0F, 57.0F};
    parameters.diffusion = 0.4F;
    parameters.direction = tabletfx::CrystalDirection::Reverse;
    constexpr std::size_t frames = 8192U;
    std::vector<float> whole(frames * 2U);
    fill_guitar_signal(whole, 2U);
    auto chunks = whole;
    tabletfx::CrystalEchoes whole_effect(48000.0F, parameters);
    tabletfx::CrystalEchoes chunk_effect(48000.0F, parameters);
    whole_effect.process(whole, 2U);
    constexpr std::size_t chunk_frames = 37U;
    for (std::size_t first = 0; first < frames; first += chunk_frames) {
        const std::size_t count = std::min(chunk_frames, frames - first);
        chunk_effect.process(
            std::span<float>(chunks).subspan(first * 2U, count * 2U), 2U);
    }
    require(squared_difference(whole, chunks) < 1.0e-8F,
            "render must not depend on process block boundaries");

    whole_effect.reset();
    std::vector<float> silence(2048U * 2U, 0.0F);
    whole_effect.process(silence, 2U);
    require(max_abs(silence) == 0.0F,
            "reset must clear grain, feedback, delay, and diffusion histories");
}

void test_nonfinite_input_and_allocation_free_process() {
    tabletfx::CrystalEchoes effect;
    std::vector<float> audio(128U * 2U, 0.1F);
    audio[4] = std::numeric_limits<float>::quiet_NaN();
    audio[10] = std::numeric_limits<float>::infinity();
    g_allocation_count.store(0U);
    g_track_allocations.store(true);
    effect.process(audio, 2U);
    g_track_allocations.store(false);
    require(g_allocation_count.load() == 0U,
            "process must not allocate memory");
    require(std::all_of(audio.begin(), audio.end(),
                        [](float value) { return std::isfinite(value); }),
            "non-finite input must be sanitized");
}

} // namespace

void* operator new(std::size_t size) {
    if (g_track_allocations.load(std::memory_order_relaxed)) {
        g_allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (g_track_allocations.load(std::memory_order_relaxed)) {
        g_allocation_count.fetch_add(1U, std::memory_order_relaxed);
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

int main() {
    try {
        test_identity_dry_path_and_memory();
        test_independent_pitch_voices();
        test_reverse_and_crossfade_change_splices();
        test_reverse_snippets_reverse_content_and_keep_input_order();
        test_splice_crossfade_reduces_boundary_steps();
        test_feedback_modes_and_bounds();
        test_max_feedback_decays_without_sustained_clipping();
        test_stereo_panning_and_mono_processing();
        test_block_size_invariance_and_reset();
        test_nonfinite_input_and_allocation_free_process();
        std::cout << "Crystal Echoes tests passed\n";
        return 0;
    } catch (const std::exception& exception) {
        std::cerr << "Crystal Echoes test failed: " << exception.what() << '\n';
        return 1;
    }
}
