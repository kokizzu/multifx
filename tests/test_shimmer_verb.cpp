#include "tabletfx/effects/shimmer_verb.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <new>
#include <numeric>
#include <span>
#include <string_view>
#include <vector>

namespace {

std::atomic<bool> gTrackAllocations{false};
std::atomic<std::size_t> gTrackedAllocations{0U};

void expect(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "FAIL: %s\n", message);
        std::exit(1);
    }
}

const tabletfx::ShimmerVerbParameterMetadata* find_metadata(
    std::string_view key) {
    for (const auto& parameter : tabletfx::kShimmerVerbParameterMetadata) {
        if (parameter.key == key) {
            return &parameter;
        }
    }
    return nullptr;
}

float render_impulse_difference(tabletfx::ShimmerVerbParameters parameters,
                                tabletfx::ShimmerVerbDirection direction) {
    parameters.mix = 1.0F;
    parameters.direction = direction;
    tabletfx::ShimmerVerb effect(48000.0F, parameters);
    std::array<float, 96000> samples{};
    samples[0] = 1.0F;
    effect.process(samples, 1U);
    float peak = 0.0F;
    for (float sample : samples) {
        peak = std::max(peak, std::abs(sample));
    }
    return peak;
}

double sinusoid_energy(std::span<const float> samples, float frequency_hz,
                       float sample_rate) {
    const double omega = 2.0 * 3.14159265358979323846 * frequency_hz /
                         sample_rate;
    const double coefficient = 2.0 * std::cos(omega);
    double previous = 0.0;
    double previous2 = 0.0;
    for (const float sample : samples) {
        const double current = static_cast<double>(sample) +
                               coefficient * previous - previous2;
        previous2 = previous;
        previous = current;
    }
    return previous * previous + previous2 * previous2 -
           coefficient * previous * previous2;
}

std::vector<float> render_impulse(tabletfx::ShimmerVerbParameters parameters,
                                 std::size_t frame_count) {
    parameters.mix = 1.0F;
    tabletfx::ShimmerVerb effect(48000.0F, parameters);
    std::vector<float> samples(frame_count, 0.0F);
    samples[0] = 1.0F;
    effect.process(samples, 1U);
    return samples;
}

std::size_t first_nonzero_frame(const std::vector<float>& samples) {
    for (std::size_t frame = 0; frame < samples.size(); ++frame) {
        if (std::abs(samples[frame]) > 1.0e-6F) {
            return frame;
        }
    }
    return samples.size();
}

void descriptor_defaults_ranges_and_state_match_the_processor() {
    tabletfx::ShimmerVerb effect;
    const auto& descriptor = tabletfx::kShimmerVerbDescriptor;
    const auto defaults = effect.parameters();
    expect(descriptor.stable_id == effect.id(), "descriptor has stable effect ID");
    expect(descriptor.display_name == "Shimmer Verb",
           "descriptor has the display name");
    expect(descriptor.category == "Reverb", "descriptor category is Reverb");
    expect(descriptor.parameter_count == 7U,
           "descriptor lists seven parameter records");
    expect(descriptor.parameters ==
               tabletfx::kShimmerVerbParameterMetadata.data(),
           "descriptor references the immutable parameter table");
    expect(defaults.size == find_metadata("size")->default_value,
           "Reverb Size default matches metadata");
    expect(defaults.decay_time_seconds ==
               find_metadata("decay_time_seconds")->default_value,
           "Decay Time default matches metadata");
    expect(defaults.shimmer_intensity ==
               find_metadata("shimmer_intensity")->default_value,
           "Shimmer Intensity default matches metadata");
    expect(static_cast<float>(defaults.direction) ==
               find_metadata("direction")->default_value,
           "Direction default matches metadata");
    expect(static_cast<float>(defaults.pitch_shift) ==
               find_metadata("pitch_shift")->default_value,
           "Pitch Shift default matches metadata");
    expect(defaults.mix * 100.0F == find_metadata("mix")->default_value,
           "Mix default matches metadata");
    expect(!defaults.spillover &&
               find_metadata("spillover")->default_value == 0.0F,
           "bypass tails default to Off in the parameter metadata");
    expect(defaults.mix == 0.0F, "default Mix is transparent");
    expect(descriptor.fixed_dry_latency_frames == 0U,
           "dry path has zero fixed latency");
    expect(descriptor.wet_onset_frames_at_48k_default_size == 528U,
           "default-size wet onset metadata is 528 frames at 48 kHz");
    expect(descriptor.fixed_state_bytes == sizeof(effect),
           "descriptor state estimate equals the fixed object state");
    expect(effect.memory_bytes() == sizeof(effect),
           "runtime memory_bytes reports the actual object size");
    expect(effect.memory_bytes() == descriptor.fixed_state_bytes,
           "runtime and static state estimates agree for this fixed-state effect");

    const auto* size = find_metadata("size");
    const auto* decay = find_metadata("decay_time_seconds");
    const auto* intensity = find_metadata("shimmer_intensity");
    const auto* direction = find_metadata("direction");
    const auto* pitch_shift = find_metadata("pitch_shift");
    const auto* mix = find_metadata("mix");
    expect(size != nullptr && size->minimum == 0.5F && size->maximum == 2.0F &&
               size->step == 0.01F && size->smoothing_ms == 20.0F,
           "Reverb Size metadata has project range, step, and smoothing");
    expect(decay != nullptr && decay->minimum == 0.2F &&
               decay->maximum == 12.0F && decay->step == 0.01F &&
               decay->smoothing_ms == 20.0F,
           "Decay Time metadata has project range, step, and smoothing");
    expect(intensity != nullptr && intensity->minimum == 0.0F &&
               intensity->maximum == 10.0F && intensity->step == 0.1F &&
               intensity->smoothing_ms == 20.0F,
           "Shimmer Intensity metadata records documented span and project step");
    expect(direction != nullptr && direction->kind ==
               tabletfx::ShimmerVerbParameterKind::Choice &&
               direction->unit == "Forward / Reverse" &&
               direction->smoothing_ms == 20.0F,
           "Direction metadata names the two wet-grain reading choices");
    expect(pitch_shift != nullptr && pitch_shift->kind ==
               tabletfx::ShimmerVerbParameterKind::Choice &&
               pitch_shift->unit == "Octave up / octave down" &&
               pitch_shift->default_value == 0.0F &&
               pitch_shift->minimum == 0.0F && pitch_shift->maximum == 1.0F &&
               pitch_shift->step == 1.0F && pitch_shift->smoothing_ms == 20.0F,
           "Pitch Shift metadata records the project octave choices");
    expect(mix != nullptr && mix->minimum == 0.0F && mix->maximum == 100.0F &&
               mix->step == 1.0F && mix->smoothing_ms == 10.0F,
           "Mix metadata has project range, step, and smoothing");
    expect(descriptor.channel_behavior.find("Mono or stereo") !=
               std::string_view::npos,
           "descriptor states mono/stereo channel behavior");
}

void parameter_clamps_match_metadata() {
    tabletfx::ShimmerVerb effect;
    auto parameters = effect.parameters();
    parameters.size = -4.0F;
    parameters.decay_time_seconds = 200.0F;
    parameters.shimmer_intensity = 100.0F;
    parameters.direction = static_cast<tabletfx::ShimmerVerbDirection>(99U);
    parameters.pitch_shift = static_cast<tabletfx::ShimmerVerbPitchShift>(99U);
    parameters.mix = -1.0F;
    effect.configure(parameters);
    auto configured = effect.parameters();
    expect(configured.size == find_metadata("size")->minimum,
           "Reverb Size clamps to metadata minimum");
    expect(configured.decay_time_seconds == find_metadata(
               "decay_time_seconds")->maximum,
           "Decay Time clamps to metadata maximum");
    expect(configured.shimmer_intensity ==
               find_metadata("shimmer_intensity")->maximum,
           "Shimmer Intensity clamps to metadata maximum");
    expect(configured.direction == tabletfx::ShimmerVerbDirection::Forward,
           "invalid Direction falls back to Forward");
    expect(configured.pitch_shift == tabletfx::ShimmerVerbPitchShift::OctaveUp,
           "invalid Pitch Shift falls back to Octave up");
    expect(configured.mix == find_metadata("mix")->minimum / 100.0F,
           "Mix clamps to metadata minimum");

    parameters.size = std::numeric_limits<float>::quiet_NaN();
    parameters.decay_time_seconds = std::numeric_limits<float>::infinity();
    parameters.shimmer_intensity =
        std::numeric_limits<float>::quiet_NaN();
    parameters.mix = std::numeric_limits<float>::infinity();
    effect.configure(parameters);
    const auto non_finite = effect.parameters();
    expect(non_finite.size == configured.size &&
               non_finite.decay_time_seconds == configured.decay_time_seconds &&
               non_finite.shimmer_intensity == configured.shimmer_intensity &&
               non_finite.mix == configured.mix,
           "non-finite controls retain the last safe values");
}

void default_mix_is_bit_exact_transparent() {
    tabletfx::ShimmerVerb effect;
    std::array<float, 512> samples{};
    std::array<float, 512> expected{};
    for (std::size_t index = 0; index < samples.size(); ++index) {
        samples[index] = static_cast<float>(static_cast<int>(index % 31U) - 15) /
                         16.0F;
        expected[index] = samples[index];
    }
    samples[0] = expected[0] = 12.0F;
    samples[1] = expected[1] = -9.0F;
    effect.process(samples, 2U);
    expect(samples == expected,
           "default Mix produces a bit-exact transparent stereo signal");
}

void mix_zero_is_immediate_and_stereo_channels_are_preserved() {
    tabletfx::ShimmerVerbParameters parameters;
    parameters.mix = 0.0F;
    parameters.shimmer_intensity = 10.0F;
    tabletfx::ShimmerVerb effect(48000.0F, parameters);
    std::array<float, 512> samples{};
    std::array<float, 512> expected{};
    for (std::size_t index = 0; index < samples.size(); ++index) {
        samples[index] = static_cast<float>(static_cast<int>(index % 17U) - 8) /
                         8.0F;
        expected[index] = samples[index];
    }
    effect.process(samples, 2U);
    expect(samples == expected,
           "Mix zero remains immediate while the internal wet state updates");

    std::array<float, 5> unsupported{0.1F, -0.2F, 0.3F, -0.4F, 0.5F};
    const auto original = unsupported;
    effect.process(unsupported, 3U);
    expect(unsupported == original,
           "unsupported channel counts are left untouched");
}

void base_wet_return_has_no_extra_dry_latency() {
    tabletfx::ShimmerVerbParameters parameters;
    parameters.mix = 1.0F;
    parameters.shimmer_intensity = 0.0F;
    const auto rendered = render_impulse(parameters, 4096U);
    const std::size_t onset = first_nonzero_frame(rendered);
    expect(onset == tabletfx::kShimmerVerbDescriptor
                        .wet_onset_frames_at_48k_default_size,
           "measured base wet onset matches descriptor latency metadata");
}

void shimmer_and_direction_change_the_wet_feedback() {
    tabletfx::ShimmerVerbParameters dry_shimmer;
    dry_shimmer.shimmer_intensity = 0.0F;
    const auto no_shimmer = render_impulse(dry_shimmer, 24000U);

    auto forward_parameters = dry_shimmer;
    forward_parameters.shimmer_intensity = 10.0F;
    const auto forward = render_impulse(forward_parameters, 24000U);
    auto reverse_parameters = forward_parameters;
    reverse_parameters.direction = tabletfx::ShimmerVerbDirection::Reverse;
    const auto reverse = render_impulse(reverse_parameters, 24000U);

    float shimmer_difference = 0.0F;
    float direction_difference = 0.0F;
    for (std::size_t index = 0; index < no_shimmer.size(); ++index) {
        shimmer_difference = std::max(
            shimmer_difference, std::abs(forward[index] - no_shimmer[index]));
        direction_difference = std::max(
            direction_difference, std::abs(forward[index] - reverse[index]));
    }
    expect(shimmer_difference > 1.0e-4F,
           "nonzero Shimmer Intensity changes the regenerated wet signal");
    expect(direction_difference > 1.0e-4F,
           "Forward and Reverse change the bounded wet-grain reading direction");
    expect(render_impulse_difference(forward_parameters,
                                     tabletfx::ShimmerVerbDirection::Forward) >
               1.0e-4F,
           "forward shimmer produces a nonzero wet impulse response");
}

void octave_down_reverb_moves_feedback_energy_lower() {
    constexpr float kSampleRate = 48000.0F;
    constexpr std::size_t kFrameCount = 48000U;
    constexpr std::size_t kInputFrames = 12000U;
    constexpr std::size_t kAnalysisStart = 18000U;
    constexpr std::size_t kAnalysisFrames = 24000U;
    const auto render = [](tabletfx::ShimmerVerbPitchShift pitch_shift) {
        tabletfx::ShimmerVerbParameters parameters;
        parameters.shimmer_intensity = 10.0F;
        parameters.pitch_shift = pitch_shift;
        parameters.mix = 1.0F;
        tabletfx::ShimmerVerb effect(kSampleRate, parameters);
        std::array<float, kFrameCount> samples{};
        for (std::size_t frame = 0; frame < kInputFrames; ++frame) {
            samples[frame] = 0.25F * std::sin(
                2.0F * 3.14159265358979323846F * 220.0F *
                static_cast<float>(frame) / kSampleRate);
        }
        effect.process(samples, 1U);
        const std::span<const float> tail(samples.data() + kAnalysisStart,
                                          kAnalysisFrames);
        return std::array<double, 2>{
            sinusoid_energy(tail, 110.0F, kSampleRate),
            sinusoid_energy(tail, 440.0F, kSampleRate)};
    };
    const auto octave_up = render(tabletfx::ShimmerVerbPitchShift::OctaveUp);
    const auto octave_down = render(tabletfx::ShimmerVerbPitchShift::OctaveDown);
    expect(octave_up[1] > octave_down[1] * 1.05,
           "Octave up retains more 440 Hz feedback energy than octave down");
    expect(octave_down[0] > octave_up[0] * 1.05,
           "Octave down retains more 110 Hz feedback energy than octave up");
    expect(octave_down[0] > 1.0e-3 && octave_up[1] > 1.0e-3,
           "both pitch modes produce measurable shifted feedback energy");
}

void reset_and_partitioning_are_deterministic() {
    tabletfx::ShimmerVerbParameters parameters;
    parameters.size = 1.35F;
    parameters.decay_time_seconds = 4.5F;
    parameters.shimmer_intensity = 7.0F;
    parameters.direction = tabletfx::ShimmerVerbDirection::Reverse;
    parameters.mix = 0.45F;

    constexpr std::size_t kSamples = 8192U;
    std::array<float, kSamples> input{};
    for (std::size_t index = 0; index < input.size(); ++index) {
        const float phase = static_cast<float>(index % 101U) * 0.0622F;
        input[index] = std::sin(phase) * 0.35F;
    }
    auto whole = input;
    auto partitioned = input;
    tabletfx::ShimmerVerb whole_effect(48000.0F, parameters);
    tabletfx::ShimmerVerb partitioned_effect(48000.0F, parameters);
    whole_effect.process(whole, 2U);
    constexpr std::array<std::size_t, 7> kChunkFrames{1U, 7U, 31U, 64U,
                                                       13U, 127U, 3U};
    std::size_t frame_offset = 0U;
    std::size_t chunk_index = 0U;
    while (frame_offset < input.size() / 2U) {
        const std::size_t frames = std::min(
            kChunkFrames[chunk_index % kChunkFrames.size()],
            input.size() / 2U - frame_offset);
        const std::size_t sample_offset = frame_offset * 2U;
        partitioned_effect.process(
            std::span<float>(partitioned.data() + sample_offset, frames * 2U),
            2U);
        frame_offset += frames;
        ++chunk_index;
    }
    for (std::size_t index = 0; index < whole.size(); ++index) {
        expect(std::abs(whole[index] - partitioned[index]) < 1.0e-6F,
               "processing is invariant to callback partition sizes");
    }

    tabletfx::ShimmerVerb reset_effect(48000.0F, parameters);
    std::array<float, 1024> first{};
    std::copy_n(input.begin(), first.size(), first.begin());
    reset_effect.process(first, 2U);
    reset_effect.reset();
    auto after_reset = input;
    reset_effect.process(after_reset, 2U);
    auto fresh = input;
    tabletfx::ShimmerVerb fresh_effect(48000.0F, parameters);
    fresh_effect.process(fresh, 2U);
    expect(after_reset == fresh,
           "reset reproduces a fresh instance with the same parameters");
}

void process_has_no_allocations_and_state_remains_bounded() {
    tabletfx::ShimmerVerbParameters parameters;
    parameters.size = 2.0F;
    parameters.decay_time_seconds = 12.0F;
    parameters.shimmer_intensity = 10.0F;
    parameters.direction = tabletfx::ShimmerVerbDirection::Reverse;
    parameters.mix = 0.8F;
    tabletfx::ShimmerVerb effect(96000.0F, parameters);
    std::array<float, 256> buffer{};
    for (std::size_t index = 0; index < buffer.size(); ++index) {
        buffer[index] = (index % 4U < 2U) ? 0.9F : -0.9F;
    }
    const std::size_t allocations_before = gTrackedAllocations.load();
    gTrackAllocations.store(true);
    for (std::size_t callback = 0; callback < 200U; ++callback) {
        effect.process(buffer, 2U);
    }
    gTrackAllocations.store(false);
    expect(gTrackedAllocations.load() == allocations_before,
           "process performs no heap allocations");
    for (float sample : buffer) {
        expect(std::isfinite(sample) && std::abs(sample) <= 4.0F,
               "maximum-size stress output remains finite and bounded");
    }
    expect(effect.memory_bytes() <= 200U * 1024U,
           "fixed DSP state stays below 200 KiB");
}

void bypass_passes_dry_and_keeps_the_tail_running() {
    tabletfx::ShimmerVerbParameters parameters;
    parameters.mix = 1.0F;
    parameters.shimmer_intensity = 0.0F;
    tabletfx::ShimmerVerb effect(48000.0F, parameters);
    std::array<float, 1> impulse{1.0F};
    effect.process(impulse, 1U);
    std::array<float, 1024> tail{};
    effect.process_bypassed(tail, 1U);
    expect(std::all_of(tail.begin(), tail.end(), [](float sample) {
               return sample == 0.0F;
           }), "default-off bypass clears the wet tail");

    parameters.spillover = true;
    tabletfx::ShimmerVerb spillover_effect(48000.0F, parameters);
    impulse[0] = 1.0F;
    spillover_effect.process(impulse, 1U);
    tail.fill(0.0F);
    spillover_effect.process_bypassed(tail, 1U);
    expect(std::any_of(tail.begin(), tail.end(), [](float sample) {
               return std::abs(sample) > 1.0e-5F;
           }),
           "enabled bypass tails emit the stored wet tail");
}

void run_tests() {
    descriptor_defaults_ranges_and_state_match_the_processor();
    std::puts("PASS descriptor_defaults_ranges_and_state_match_the_processor");
    parameter_clamps_match_metadata();
    std::puts("PASS parameter_clamps_match_metadata");
    default_mix_is_bit_exact_transparent();
    std::puts("PASS default_mix_is_bit_exact_transparent");
    mix_zero_is_immediate_and_stereo_channels_are_preserved();
    std::puts("PASS mix_zero_is_immediate_and_stereo_channels_are_preserved");
    base_wet_return_has_no_extra_dry_latency();
    std::puts("PASS base_wet_return_has_no_extra_dry_latency");
    shimmer_and_direction_change_the_wet_feedback();
    std::puts("PASS shimmer_and_direction_change_the_wet_feedback");
    octave_down_reverb_moves_feedback_energy_lower();
    std::puts("PASS octave_down_reverb_moves_feedback_energy_lower");
    reset_and_partitioning_are_deterministic();
    std::puts("PASS reset_and_partitioning_are_deterministic");
    process_has_no_allocations_and_state_remains_bounded();
    std::puts("PASS process_has_no_allocations_and_state_remains_bounded");
    bypass_passes_dry_and_keeps_the_tail_running();
    std::puts("PASS bypass_passes_dry_and_keeps_the_tail_running");
}

struct BenchResult {
    std::vector<double> callback_ns;
    std::size_t memory_bytes = 0U;
    double first_bypass_callback_ns = 0.0;
};

BenchResult benchmark_profile(tabletfx::ShimmerVerbParameters parameters,
                              std::size_t iterations,
                              bool bypassed = false) {
    constexpr std::size_t kFrames = 128U;
    constexpr std::size_t kSamples = kFrames * 2U;
    tabletfx::ShimmerVerb effect(48000.0F, parameters);
    std::array<float, kSamples> input{};
    std::array<float, kSamples> work{};
    for (std::size_t frame = 0; frame < kFrames; ++frame) {
        const float left = std::sin(static_cast<float>(frame) * 0.071F) * 0.2F;
        const float right = std::sin(static_cast<float>(frame) * 0.089F) * 0.2F;
        input[frame * 2U] = left;
        input[frame * 2U + 1U] = right;
    }
    for (std::size_t warmup = 0; warmup < 3000U; ++warmup) {
        work = input;
        effect.process(work, 2U);
    }
    BenchResult result;
    if (bypassed) {
        work.fill(0.0F);
        const auto start = std::chrono::steady_clock::now();
        effect.process_bypassed(work, 2U);
        const auto finish = std::chrono::steady_clock::now();
        result.first_bypass_callback_ns =
            static_cast<double>(std::chrono::duration_cast<
                std::chrono::nanoseconds>(finish - start).count());
        for (std::size_t warmup = 0; warmup < 2999U; ++warmup) {
            work.fill(0.0F);
            effect.process_bypassed(work, 2U);
        }
    }

    result.memory_bytes = effect.memory_bytes();
    result.callback_ns.reserve(iterations);
    volatile float sink = 0.0F;
    for (std::size_t callback = 0; callback < iterations; ++callback) {
        work = input;
        if (bypassed) work.fill(0.0F);
        const auto start = std::chrono::steady_clock::now();
        if (bypassed) {
            effect.process_bypassed(work, 2U);
        } else {
            effect.process(work, 2U);
        }
        const auto finish = std::chrono::steady_clock::now();
        sink = sink + work[callback % kSamples];
        const auto elapsed = std::chrono::duration_cast<std::chrono::nanoseconds>(
            finish - start);
        result.callback_ns.push_back(static_cast<double>(elapsed.count()));
    }
    (void)sink;
    std::sort(result.callback_ns.begin(), result.callback_ns.end());
    return result;
}

double percentile_ns(const std::vector<double>& sorted, double percentile) {
    const double position = percentile *
        static_cast<double>(sorted.size() - 1U);
    const auto lower = static_cast<std::size_t>(position);
    const auto upper = std::min(lower + 1U, sorted.size() - 1U);
    const double fraction = position - static_cast<double>(lower);
    return sorted[lower] + (sorted[upper] - sorted[lower]) * fraction;
}

std::size_t measure_wet_onset_frames() {
    tabletfx::ShimmerVerbParameters parameters;
    parameters.shimmer_intensity = 0.0F;
    parameters.mix = 1.0F;
    tabletfx::ShimmerVerb effect(48000.0F, parameters);
    constexpr std::size_t kFrames = 2048U;
    std::array<float, kFrames> samples{};
    samples[0] = 1.0F;
    effect.process(samples, 1U);
    for (std::size_t frame = 0; frame < samples.size(); ++frame) {
        if (std::abs(samples[frame]) > 1.0e-6F) {
            return frame;
        }
    }
    return samples.size();
}

void print_benchmark() {
    constexpr std::size_t kIterations = 20000U;
    constexpr double kCallbackBudgetNs = 2666700.0;
    auto default_parameters = tabletfx::ShimmerVerbParameters{};
    default_parameters.mix = 0.25F;
    auto maximum_parameters = default_parameters;
    maximum_parameters.size = 2.0F;
    maximum_parameters.decay_time_seconds = 12.0F;
    maximum_parameters.shimmer_intensity = 10.0F;
    maximum_parameters.direction = tabletfx::ShimmerVerbDirection::Reverse;
    auto octave_down_parameters = maximum_parameters;
    octave_down_parameters.pitch_shift =
        tabletfx::ShimmerVerbPitchShift::OctaveDown;

    const auto print_profile = [&](std::string_view label,
                                   tabletfx::ShimmerVerbParameters parameters,
                                   bool bypassed = false) {
        const auto result = benchmark_profile(parameters, kIterations, bypassed);
        const auto percentage = [&](double ns) {
            return 100.0 * ns / kCallbackBudgetNs;
        };
        const double average_ns = std::accumulate(
            result.callback_ns.begin(), result.callback_ns.end(), 0.0) /
            static_cast<double>(result.callback_ns.size());
        const auto deadline_misses = static_cast<std::size_t>(std::count_if(
            result.callback_ns.begin(), result.callback_ns.end(),
            [&](double ns) { return ns >= kCallbackBudgetNs; }));
        std::printf(
            "%.*s callbacks=%zu memory=%zu B state_estimate=%zu B "
            "avg/p50/p95/p99/p99.9/max=%.6f/%.6f/%.6f/%.6f/%.6f/%.6f%% "
            "budget deadline_misses=%zu/%zu",
            static_cast<int>(label.size()), label.data(), kIterations,
            result.memory_bytes, tabletfx::kShimmerVerbDescriptor.fixed_state_bytes,
            percentage(average_ns),
            percentage(percentile_ns(result.callback_ns, 0.50)),
            percentage(percentile_ns(result.callback_ns, 0.95)),
            percentage(percentile_ns(result.callback_ns, 0.99)),
            percentage(percentile_ns(result.callback_ns, 0.999)),
            percentage(result.callback_ns.back()), deadline_misses,
            result.callback_ns.size());
        if (bypassed) {
            std::printf(" first_bypass_callback=%.6f%% budget",
                        percentage(result.first_bypass_callback_ns));
        }
        std::putchar('\n');
    };
    std::printf("Benchmark: 48 kHz stereo, 128 frames, %.4f ms budget\n",
                kCallbackBudgetNs / 1000000.0);
    print_profile("default-mix-active", default_parameters);
    print_profile("maximum-size-decay-shimmer-reverse", maximum_parameters);
    print_profile("maximum-size-decay-shimmer-reverse-octave-down",
                  octave_down_parameters);
    maximum_parameters.spillover = true;
    print_profile("maximum-size-decay-shimmer-reverse-tail-on-bypass",
                  maximum_parameters, true);
    maximum_parameters.spillover = false;
    print_profile("default-off-bypass-steady-state", maximum_parameters, true);
    std::printf("dry_latency=0 frames wet_onset=%zu frames (%.3f ms)\n",
                measure_wet_onset_frames(),
                1000.0 * static_cast<double>(measure_wet_onset_frames()) /
                    48000.0);
}

} // namespace

void* operator new(std::size_t size) {
    if (gTrackAllocations.load()) {
        gTrackedAllocations.fetch_add(1U);
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (gTrackAllocations.load()) {
        gTrackedAllocations.fetch_add(1U);
    }
    if (void* memory = std::malloc(size)) {
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main(int argc, char** argv) {
    if (argc > 1 && std::string_view(argv[1]) == "--bench") {
        print_benchmark();
        return 0;
    }
    run_tests();
    return 0;
}
