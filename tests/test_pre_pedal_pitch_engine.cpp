#include "tabletfx/effects/pre_pedal_pitch_engine.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};
constexpr float kSampleRate = 48000.0F;
constexpr std::size_t kBlockFrames = 128U;
constexpr double kPi = 3.14159265358979323846;

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

std::vector<float> render_tone(tabletfx::PrePedalPitchEngine& engine,
                               double input_frequency,
                               std::size_t total_frames = 96000U) {
    std::vector<float> output(total_frames);
    std::array<float, kBlockFrames> block{};
    std::size_t offset = 0U;
    while (offset < total_frames) {
        const std::size_t frames = std::min(kBlockFrames, total_frames - offset);
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const double phase = 2.0 * kPi * input_frequency *
                static_cast<double>(offset + frame) / kSampleRate;
            block[frame] = 0.25F * static_cast<float>(std::sin(phase));
        }
        auto samples = std::span<float>(block.data(), frames);
        engine.process(samples);
        std::copy_n(block.begin(), frames,
                    output.begin() + static_cast<std::ptrdiff_t>(offset));
        offset += frames;
    }
    return output;
}

double amplitude_near(const std::vector<float>& samples, double frequency) {
    const std::size_t length = 24000U;
    const std::size_t start = samples.size() - length;
    double cosine = 0.0;
    double sine = 0.0;
    double window_sum = 0.0;
    for (std::size_t index = 0U; index < length; ++index) {
        const double window = 0.5 - 0.5 * std::cos(
            2.0 * kPi * static_cast<double>(index) /
            static_cast<double>(length - 1U));
        const double angle = 2.0 * kPi * frequency *
            static_cast<double>(index) / kSampleRate;
        const double sample = samples[start + index] * window;
        cosine += sample * std::cos(angle);
        sine += sample * std::sin(angle);
        window_sum += window;
    }
    return 2.0 * std::hypot(cosine, sine) / window_sum;
}

double peak_frequency_near(const std::vector<float>& samples,
                           double expected_frequency) {
    double best_frequency = expected_frequency;
    double best_amplitude = 0.0;
    for (double frequency = expected_frequency * 0.95;
         frequency <= expected_frequency * 1.05; frequency += 0.5) {
        const double amplitude = amplitude_near(samples, frequency);
        if (amplitude > best_amplitude) {
            best_amplitude = amplitude;
            best_frequency = frequency;
        }
    }
    return best_frequency;
}

void test_defaults_and_bounded_parameters() {
    tabletfx::PrePedalPitchEngine engine(kSampleRate, kBlockFrames);
    const auto defaults = engine.parameters();
    require(defaults.mode == tabletfx::PrePedalPitchMode::Off &&
                defaults.semitones == 0 && defaults.dry_percent == 100.0F &&
                defaults.down_percent == 50.0F && defaults.up_percent == 0.0F,
            "ToneGrid-inspired pitch defaults changed");
    require(engine.latency_samples() == 128U,
            "active Eco pitch-path latency should be 128 samples at 48 kHz");
    require(engine.memory_bytes() < 1024U * 1024U,
            "prepared mono pitch stage exceeded the 1 MiB state budget");

    auto transpose = defaults;
    transpose.mode = tabletfx::PrePedalPitchMode::Transpose;
    transpose.semitones = 24;
    require(engine.set_parameters(transpose), "+24 semitones were rejected");
    transpose.semitones = -24;
    require(engine.set_parameters(transpose), "-24 semitones were rejected");
    transpose.semitones = 25;
    require(!engine.set_parameters(transpose), "out-of-range transpose was accepted");

    auto invalid = defaults;
    invalid.mode = static_cast<tabletfx::PrePedalPitchMode>(255U);
    require(!engine.set_parameters(invalid), "invalid mode was accepted");
}

void test_transpose_and_octaver_voices() {
    tabletfx::PrePedalPitchEngine engine(kSampleRate, kBlockFrames);
    auto parameters = engine.parameters();
    parameters.mode = tabletfx::PrePedalPitchMode::Transpose;
    parameters.semitones = 12;
    require(engine.set_parameters(parameters), "transpose setup failed");
    const auto transposed = render_tone(engine, 220.0);
    require(std::abs(peak_frequency_near(transposed, 440.0) - 440.0) < 6.0,
            "transpose mode did not shift a 220 Hz input by one octave");
    require(amplitude_near(transposed, 440.0) > 0.08,
            "transpose mode lost usable wet output");

    parameters.mode = tabletfx::PrePedalPitchMode::Octaver;
    parameters.dry_percent = 0.0F;
    parameters.down_percent = 100.0F;
    parameters.up_percent = 0.0F;
    require(engine.set_parameters(parameters), "down-octave setup failed");
    const auto down = render_tone(engine, 220.0);
    require(std::abs(peak_frequency_near(down, 110.0) - 110.0) < 5.0,
            "Octaver down voice did not shift 220 Hz to 110 Hz");

    parameters.down_percent = 0.0F;
    parameters.up_percent = 100.0F;
    require(engine.set_parameters(parameters), "up-octave setup failed");
    const auto up = render_tone(engine, 220.0);
    require(std::abs(peak_frequency_near(up, 440.0) - 440.0) < 6.0,
            "Octaver up voice did not shift 220 Hz to 440 Hz");
}

void test_off_passthrough_switch_continuity_and_no_allocations() {
    tabletfx::PrePedalPitchEngine engine(kSampleRate, kBlockFrames);
    std::array<float, kBlockFrames> block{};
    for (std::size_t frame = 0U; frame < block.size(); ++frame) {
        block[frame] = 0.2F * static_cast<float>(std::sin(
            2.0 * kPi * 220.0 * static_cast<double>(frame) / kSampleRate));
    }
    const auto input = block;
    engine.process(block);
    require(block == input,
            "default-Off mode should preserve the immediate zero-latency dry path");

    tabletfx::PrePedalPitchEngine stereo_bypass_engine(kSampleRate, kBlockFrames);
    std::array<float, kBlockFrames * 2U> stereo{};
    std::array<float, kBlockFrames * 2U> stereo_input{};
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        stereo_input[frame * 2U] = 0.25F + 0.001F * static_cast<float>(frame);
        stereo_input[frame * 2U + 1U] = -0.5F - 0.001F * static_cast<float>(frame);
    }
    stereo = stereo_input;
    stereo_bypass_engine.process_interleaved(stereo, 2U);
    require(stereo == stereo_input,
            "Off should immediately preserve stereo channels with zero added latency");
    std::array<float, 6> unsupported{0.25F, -0.5F, 0.75F, -1.0F, 0.1F, -0.2F};
    const auto unsupported_input = unsupported;
    stereo_bypass_engine.process_interleaved(unsupported, 3U);
    require(unsupported == unsupported_input,
            "unsupported channel layouts should leave audio unchanged");

    tabletfx::PrePedalPitchEngine stereo_engine(kSampleRate, kBlockFrames);
    auto stereo_parameters = stereo_engine.parameters();
    stereo_parameters.mode = tabletfx::PrePedalPitchMode::Transpose;
    stereo_parameters.semitones = 12;
    require(stereo_engine.set_parameters(stereo_parameters),
            "stereo transpose setup failed");
    std::array<float, kBlockFrames * 2U> stereo_block{};
    for (std::size_t block_index = 0U; block_index < 64U; ++block_index) {
        for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
            const std::size_t sample = block_index * kBlockFrames + frame;
            stereo_block[frame * 2U] = 0.2F * static_cast<float>(std::sin(
                2.0 * kPi * 220.0 * static_cast<double>(sample) / kSampleRate));
            stereo_block[frame * 2U + 1U] = 0.0F;
        }
        stereo_engine.process_interleaved(stereo_block, 2U);
    }
    for (std::size_t frame = 0U; frame < kBlockFrames; ++frame) {
        require(stereo_block[frame * 2U] == stereo_block[frame * 2U + 1U],
                "active mono stage should return dual-mono stereo audio");
    }

    auto parameters = engine.parameters();
    parameters.mode = tabletfx::PrePedalPitchMode::Transpose;
    parameters.semitones = 7;
    require(engine.set_parameters(parameters), "continuity transpose setup failed");
    for (std::size_t block_index = 0U; block_index < 400U; ++block_index) {
        for (std::size_t frame = 0U; frame < block.size(); ++frame) {
            const std::size_t sample_index = block_index * block.size() + frame;
            block[frame] = 0.2F * static_cast<float>(std::sin(
                2.0 * kPi * 220.0 * static_cast<double>(sample_index) / kSampleRate));
        }
        engine.process(block);
        double rms = 0.0;
        for (const float sample : block) rms += sample * sample;
        rms = std::sqrt(rms / static_cast<double>(block.size()));
        require(rms > 0.06,
                "cold effect enable produced a silent or near-silent block");
    }
    parameters.mode = tabletfx::PrePedalPitchMode::Off;
    require(engine.set_parameters(parameters), "bypass setup failed");

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t block_index = 0U; block_index < 160U; ++block_index) {
        for (std::size_t frame = 0U; frame < block.size(); ++frame) {
            const std::size_t sample_index = (400U + block_index) * block.size() + frame;
            block[frame] = 0.2F * static_cast<float>(std::sin(
                2.0 * kPi * 220.0 * static_cast<double>(sample_index) / kSampleRate));
        }
        engine.process(block);
        double rms = 0.0;
        for (const float sample : block) rms += sample * sample;
        rms = std::sqrt(rms / static_cast<double>(block.size()));
        require(rms > 0.06, "effect switching introduced a silent or near-silent block");
    }
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "pitch process or bypass transition allocated memory");
}

void test_mode_switches_have_no_silent_blocks_or_large_steps() {
    tabletfx::PrePedalPitchEngine engine(kSampleRate, kBlockFrames);
    auto parameters = engine.parameters();
    std::uint64_t sample_position = 0U;
    float previous_output = 0.0F;
    auto process_blocks = [&](std::size_t block_count, const char* label) {
        for (std::size_t block_index = 0U; block_index < block_count;
             ++block_index) {
            std::array<float, kBlockFrames> block{};
            double energy = 0.0;
            float maximum_step = 0.0F;
            for (std::size_t frame = 0U; frame < block.size(); ++frame) {
                const double phase = 2.0 * kPi * 220.0 *
                    static_cast<double>(sample_position + frame) / kSampleRate;
                block[frame] = 0.2F * static_cast<float>(std::sin(phase));
            }
            engine.process(block);
            for (const float sample : block) {
                energy += static_cast<double>(sample) * sample;
                maximum_step = std::max(maximum_step,
                                        std::abs(sample - previous_output));
                previous_output = sample;
            }
            sample_position += block.size();
            const double rms = std::sqrt(energy / block.size());
            require(rms > 0.005,
                    "pitch mode switching produced a silent or near-silent block");
            require(maximum_step < 0.12F,
                    "pitch mode switching introduced an excessive sample step");
        }
        (void)label;
    };

    for (std::size_t block_index = 0U; block_index < 2U; ++block_index) {
        std::array<float, kBlockFrames> block{};
        for (std::size_t frame = 0U; frame < block.size(); ++frame) {
            const double phase = 2.0 * kPi * 220.0 *
                static_cast<double>(sample_position + frame) / kSampleRate;
            block[frame] = 0.2F * static_cast<float>(std::sin(phase));
        }
        engine.process(block);
        sample_position += block.size();
        previous_output = block.back();
    }

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    parameters.mode = tabletfx::PrePedalPitchMode::Transpose;
    parameters.semitones = 7;
    require(engine.set_parameters(parameters), "transpose enable setup failed");
    process_blocks(64U, "cold transpose enable");

    parameters.semitones = -12;
    require(engine.set_parameters(parameters), "transpose retarget setup failed");
    process_blocks(64U, "wet transpose retarget");

    parameters.mode = tabletfx::PrePedalPitchMode::Off;
    require(engine.set_parameters(parameters), "transpose bypass setup failed");
    process_blocks(8U, "transpose bypass");

    parameters.mode = tabletfx::PrePedalPitchMode::Octaver;
    parameters.dry_percent = 100.0F;
    parameters.down_percent = 50.0F;
    parameters.up_percent = 0.0F;
    require(engine.set_parameters(parameters), "octaver enable setup failed");
    process_blocks(64U, "cold octaver enable");

    parameters.mode = tabletfx::PrePedalPitchMode::Transpose;
    parameters.semitones = 5;
    require(engine.set_parameters(parameters), "octaver to transpose setup failed");
    process_blocks(64U, "octaver to transpose switch");

    parameters.mode = tabletfx::PrePedalPitchMode::Off;
    require(engine.set_parameters(parameters), "octaver bypass setup failed");
    process_blocks(8U, "octaver bypass");
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "pitch mode transitions allocated memory");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* pointer = std::malloc(size == 0U ? 1U : size)) return pointer;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* pointer = std::malloc(size == 0U ? 1U : size)) return pointer;
    throw std::bad_alloc();
}

void operator delete(void* pointer) noexcept { std::free(pointer); }
void operator delete[](void* pointer) noexcept { std::free(pointer); }
void operator delete(void* pointer, std::size_t) noexcept { std::free(pointer); }
void operator delete[](void* pointer, std::size_t) noexcept { std::free(pointer); }

int main() {
    try {
        test_defaults_and_bounded_parameters();
        test_transpose_and_octaver_voices();
        test_off_passthrough_switch_continuity_and_no_allocations();
        test_mode_switches_have_no_silent_blocks_or_large_steps();
        std::cout << "Pre-pedal PitchEngine tests passed\n";
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_relaxed);
        std::cerr << "Pre-pedal PitchEngine test failure: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
