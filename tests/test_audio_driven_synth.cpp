#include "tabletfx/effects/audio_driven_synth.hpp"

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
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};
constexpr float kSampleRate = 48000.0F;
constexpr float kPi = 3.14159265358979323846F;

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

std::vector<float> render_sine(float frequency_hz, float amplitude,
                               std::size_t frames) {
    std::vector<float> signal(frames);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        signal[frame] = amplitude * std::sin(
            2.0F * kPi * frequency_hz * static_cast<float>(frame) / kSampleRate);
    }
    return signal;
}

float rms(const std::vector<float>& signal, std::size_t start) {
    double sum = 0.0;
    for (std::size_t index = start; index < signal.size(); ++index) {
        const double sample = signal[index];
        sum += sample * sample;
    }
    return static_cast<float>(std::sqrt(sum /
        static_cast<double>(signal.size() - start)));
}

float peak(const std::vector<float>& signal) {
    float value = 0.0F;
    for (const float sample : signal) value = std::max(value, std::abs(sample));
    return value;
}

void test_identity_defaults_bounds_and_zero_latency() {
    tabletfx::AudioDrivenSynth effect;
    const auto parameters = effect.parameters();
    require(effect.id() == "audio-driven-synth", "stable effect ID changed");
    require(parameters.sensitivity == 5.0F && parameters.attack_ms == 1.5F &&
                parameters.release_ms == 180.0F &&
                parameters.cutoff_min_hz == 180.0F &&
                parameters.cutoff_max_hz == 8000.0F &&
                parameters.resonance_q == 1.5F && parameters.drive_db == 9.0F &&
                parameters.mix == 0.25F && parameters.smoothing_ms == 10.0F,
            "project-authored defaults changed unexpectedly");
    require(effect.memory_bytes() == sizeof(effect),
            "inline DSP state memory report is not exact");
    require(effect.fixed_latency_ms() == 0.0F,
            "the input-driven filter must not add fixed path latency");
    const auto& descriptor = tabletfx::audio_driven_synth_descriptor();
    require(descriptor.stable_id == "audio-driven-synth" &&
                descriptor.category_key == "synth" &&
                descriptor.parameters.size() == 9U &&
                descriptor.state_bytes == effect.memory_bytes() &&
                descriptor.fixed_latency_frames == 0U &&
                !descriptor.process_allocates && !descriptor.process_uses_locks &&
                descriptor.channel_support ==
                    tabletfx::EffectChannelSupport::mono_and_stereo,
            "static descriptor does not match the live DSP contract");

    tabletfx::AudioDrivenSynthParameters invalid;
    invalid.sensitivity = std::numeric_limits<float>::quiet_NaN();
    invalid.attack_ms = std::numeric_limits<float>::infinity();
    invalid.release_ms = -1.0F;
    invalid.cutoff_min_hz = 9000.0F;
    invalid.cutoff_max_hz = 100.0F;
    invalid.resonance_q = std::numeric_limits<float>::quiet_NaN();
    invalid.drive_db = 100.0F;
    invalid.mix = -1.0F;
    invalid.smoothing_ms = 1000.0F;
    effect.set_parameters(invalid);
    const auto bounded = effect.parameters();
    require(bounded.sensitivity == 5.0F && bounded.attack_ms == 1.5F &&
                bounded.release_ms == 5.0F &&
                bounded.cutoff_min_hz == 9000.0F &&
                bounded.cutoff_max_hz == 9000.0F &&
                bounded.resonance_q == 1.5F && bounded.drive_db == 18.0F &&
                bounded.mix == 0.0F && bounded.smoothing_ms == 100.0F,
            "parameter sanitization did not preserve defaults and bounds");
}

void test_zero_mix_is_transparent_and_impulse_responds_immediately() {
    tabletfx::AudioDrivenSynth effect;
    auto parameters = effect.parameters();
    parameters.mix = 0.0F;
    parameters.smoothing_ms = 0.0F;
    effect.set_parameters(parameters);
    std::array<float, 8U> dry{1.0F, -0.5F, 0.25F, -1.0F,
                              0.75F, -0.25F, 0.1F, -0.1F};
    const auto original = dry;
    effect.process(dry, 1U);
    require(dry == original, "Mix 0 was not bit-transparent");

    parameters.cutoff_min_hz = 6000.0F;
    parameters.cutoff_max_hz = 6000.0F;
    parameters.drive_db = 0.0F;
    parameters.mix = 1.0F;
    parameters.attack_ms = 0.1F;
    effect.set_parameters(parameters);
    effect.reset();
    std::array<float, 1U> impulse{0.75F};
    effect.process(impulse, 1U);
    require(std::isfinite(impulse[0]) && std::abs(impulse[0]) > 1.0e-5F,
            "the filtered path did not respond on the first input sample");
}

void test_input_envelope_opens_filter_without_pitch_tracking() {
    tabletfx::AudioDrivenSynthParameters parameters;
    parameters.sensitivity = 10.0F;
    parameters.attack_ms = 0.1F;
    parameters.release_ms = 30.0F;
    parameters.cutoff_min_hz = 180.0F;
    parameters.cutoff_max_hz = 10000.0F;
    parameters.resonance_q = 0.8F;
    parameters.drive_db = 0.0F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::AudioDrivenSynth quiet(kSampleRate, parameters);
    tabletfx::AudioDrivenSynth loud(kSampleRate, parameters);

    auto quiet_tone = render_sine(4000.0F, 0.02F, 12000U);
    auto loud_tone = render_sine(4000.0F, 0.35F, 12000U);
    quiet.process(quiet_tone, 1U);
    loud.process(loud_tone, 1U);
    const float quiet_rms = rms(quiet_tone, 3000U);
    const float loud_rms = rms(loud_tone, 3000U);
    require(loud_rms > quiet_rms * 3.0F,
            "a stronger input envelope did not open the filter sweep");
    require(std::isfinite(loud_rms) && peak(loud_tone) < 1.0F,
            "the envelope filter generated unstable or clipped output");
}

void test_drive_adds_harmonic_saturation() {
    tabletfx::AudioDrivenSynthParameters parameters;
    parameters.sensitivity = 10.0F;
    parameters.cutoff_min_hz = 10000.0F;
    parameters.cutoff_max_hz = 10000.0F;
    parameters.resonance_q = 0.7F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    parameters.drive_db = 0.0F;
    tabletfx::AudioDrivenSynth clean(kSampleRate, parameters);
    parameters.drive_db = 18.0F;
    tabletfx::AudioDrivenSynth driven(kSampleRate, parameters);
    auto clean_tone = render_sine(330.0F, 0.6F, 24000U);
    auto driven_tone = clean_tone;
    clean.process(clean_tone, 1U);
    driven.process(driven_tone, 1U);
    require(std::abs(rms(driven_tone, 3000U) - rms(clean_tone, 3000U)) > 0.01F,
            "Drive control did not change the project waveshaper output");
    require(peak(driven_tone) < 1.0F,
            "the project waveshaper exceeded its bounded output range");
}

void test_stereo_channels_are_independent_and_invalid_inputs_are_safe() {
    tabletfx::AudioDrivenSynthParameters parameters;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    parameters.sensitivity = 8.0F;
    constexpr std::size_t frames = 512U;
    std::array<float, frames> left{};
    std::array<float, frames> right{};
    std::array<float, frames * 2U> stereo{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        left[frame] = 0.2F * std::sin(2.0F * kPi * 220.0F *
                                      static_cast<float>(frame) / kSampleRate);
        right[frame] = 0.35F * std::sin(2.0F * kPi * 5000.0F *
                                        static_cast<float>(frame) / kSampleRate);
        stereo[frame * 2U] = left[frame];
        stereo[frame * 2U + 1U] = right[frame];
    }
    tabletfx::AudioDrivenSynth left_effect(kSampleRate, parameters);
    tabletfx::AudioDrivenSynth right_effect(kSampleRate, parameters);
    tabletfx::AudioDrivenSynth stereo_effect(kSampleRate, parameters);
    left_effect.process(left, 1U);
    right_effect.process(right, 1U);
    stereo_effect.process(stereo, 2U);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        require(stereo[frame * 2U] == left[frame] &&
                    stereo[frame * 2U + 1U] == right[frame],
                "left and right envelope/filter states leaked across channels");
    }

    std::array<float, 5U> partial{0.1F, 0.2F, 0.3F, 0.4F, 9.0F};
    stereo_effect.process(partial, 2U);
    require(partial[4] == 9.0F,
            "an incomplete interleaved frame was unexpectedly modified");
    std::array<float, 6U> invalid_channels{0.1F, 0.2F, 0.3F,
                                           0.4F, 0.5F, 0.6F};
    const auto original = invalid_channels;
    stereo_effect.process(invalid_channels, 3U);
    require(invalid_channels == original,
            "unsupported channel count changed the input");
}

void test_reset_and_partition_continuity() {
    constexpr std::size_t frames = 1024U;
    constexpr std::uint16_t channels = 2U;
    std::array<float, frames * channels> input{};
    std::array<float, frames * channels> whole{};
    std::array<float, frames * channels> partitioned{};
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        input[frame * 2U] = 0.42F * std::sin(2.0F * kPi * 277.18F *
                                            static_cast<float>(frame) / kSampleRate);
        input[frame * 2U + 1U] = 0.28F * std::sin(2.0F * kPi * 415.3F *
                                                  static_cast<float>(frame) / kSampleRate);
    }
    whole = input;
    partitioned = input;
    tabletfx::AudioDrivenSynth one_call;
    tabletfx::AudioDrivenSynth many_calls;
    one_call.process(whole, channels);
    constexpr std::array<std::size_t, 7U> partitions{1U, 17U, 63U, 5U,
                                                      128U, 31U, 255U};
    std::size_t offset = 0U;
    std::size_t partition_index = 0U;
    while (offset < frames) {
        const std::size_t count = std::min(partitions[partition_index % partitions.size()],
                                           frames - offset);
        many_calls.process(std::span<float>(partitioned).subspan(offset * channels,
                                                                 count * channels),
                           channels);
        offset += count;
        ++partition_index;
    }
    require(whole == partitioned,
            "audio output changed with callback partition boundaries");

    many_calls.reset();
    partitioned = input;
    many_calls.process(partitioned, channels);
    require(whole == partitioned,
            "reset did not reproduce the same deterministic output");
}

void test_sample_rate_reconfiguration_clamps_cutoff_and_resets_state() {
    tabletfx::AudioDrivenSynth effect;
    auto parameters = effect.parameters();
    parameters.cutoff_min_hz = 1000.0F;
    parameters.cutoff_max_hz = 18000.0F;
    effect.configure(32000.0F, parameters);
    const auto configured = effect.parameters();
    require(effect.sample_rate() == 32000.0F &&
                configured.cutoff_min_hz == 1000.0F &&
                std::abs(configured.cutoff_max_hz - 14400.0F) < 0.1F,
            "sample-rate reconfiguration did not rebuild the cutoff range");
    std::array<float, 64U> block{};
    block.fill(0.2F);
    effect.process(block, 1U);
    require(std::all_of(block.begin(), block.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "reconfigured effect generated non-finite samples");

    effect.configure(std::numeric_limits<float>::quiet_NaN(), parameters);
    require(effect.sample_rate() == kSampleRate &&
                effect.parameters().cutoff_max_hz == 18000.0F,
            "invalid sample rate did not restore the 48 kHz fallback");
}

void test_process_does_not_allocate_and_recovers_nonfinite_samples() {
    tabletfx::AudioDrivenSynth effect;
    std::array<float, 128U * 2U> block{};
    for (std::size_t index = 0U; index < block.size(); ++index) {
        block[index] = 0.35F * std::sin(0.09F * static_cast<float>(index));
    }
    block[7U] = std::numeric_limits<float>::quiet_NaN();
    block[15U] = std::numeric_limits<float>::infinity();
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    effect.process(block, 2U);
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "process() performed a heap allocation");
    for (const float sample : block) {
        require(std::isfinite(sample), "non-finite input poisoned DSP state");
    }
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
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
        test_identity_defaults_bounds_and_zero_latency();
        test_zero_mix_is_transparent_and_impulse_responds_immediately();
        test_input_envelope_opens_filter_without_pitch_tracking();
        test_drive_adds_harmonic_saturation();
        test_stereo_channels_are_independent_and_invalid_inputs_are_safe();
        test_reset_and_partition_continuity();
        test_sample_rate_reconfiguration_clamps_cutoff_and_resets_state();
        test_process_does_not_allocate_and_recovers_nonfinite_samples();
        std::cout << "All project-authored audio-driven synth checks passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Audio-driven synth test failure: " << error.what() << '\n';
        return 1;
    }
}
