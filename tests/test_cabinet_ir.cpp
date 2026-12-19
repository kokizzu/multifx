#include "tabletfx/effects/cabinet_ir.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <complex>
#include <iostream>
#include <limits>
#include <new>
#include <numbers>
#include <span>
#include <vector>

namespace {

int failures = 0;
std::atomic<std::size_t> allocation_count{0};
std::atomic<bool> count_allocations{false};

void check(bool condition, const char* message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        ++failures;
    }
}

bool near(float actual, float expected, float tolerance = 3.0e-5F) {
    return std::abs(actual - expected) <= tolerance;
}

float steady_sine_rms(float frequency_hz, bool hpf_enabled, float hpf_hz,
                      bool lpf_enabled, float lpf_hz) {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t sample_count = 48000;
    constexpr std::size_t measured_frames = 12000;
    tabletfx::CabinetIr effect(sample_rate, 1);
    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames> ir{};
    ir[0] = 1.0F;
    if (!effect.load_impulse_response(ir, 1, 48000, 24)) return 0.0F;

    tabletfx::CabinetIrFilterParameters filters;
    filters.hpf_enabled = hpf_enabled;
    filters.hpf_hz = hpf_hz;
    filters.lpf_enabled = lpf_enabled;
    filters.lpf_hz = lpf_hz;
    effect.configure_filters(filters);

    std::vector<float> samples(sample_count);
    for (std::size_t frame = 0; frame < samples.size(); ++frame) {
        samples[frame] = 0.5F * std::sin(
            2.0F * std::numbers::pi_v<float> * frequency_hz *
            static_cast<float>(frame) / sample_rate);
    }
    effect.process(samples, 1);

    const std::size_t start = samples.size() - measured_frames;
    double sum_squares = 0.0;
    for (std::size_t frame = start; frame < samples.size(); ++frame) {
        const double value = samples[frame];
        sum_squares += value * value;
    }
    return static_cast<float>(std::sqrt(
        sum_squares / static_cast<double>(measured_frames)));
}

void project_authored_filter_defaults_bounds_and_sample_rate_limit() {
    tabletfx::CabinetIr effect(48000.0F, 1);
    const auto defaults = effect.filter_parameters();
    check(!defaults.hpf_enabled && !defaults.lpf_enabled,
          "cabinet filters should default off to preserve existing IR sound");
    check(near(defaults.hpf_hz, 80.0F) && near(defaults.lpf_hz, 12000.0F),
          "disabled project filter controls should expose stable sane defaults");

    tabletfx::CabinetIrFilterParameters requested;
    requested.hpf_enabled = true;
    requested.hpf_hz = -100.0F;
    requested.lpf_enabled = true;
    requested.lpf_hz = 50000.0F;
    effect.configure_filters(requested);
    const auto bounded = effect.filter_parameters();
    check(near(bounded.hpf_hz, tabletfx::CabinetIr::kMinimumHpfHz) &&
              near(bounded.lpf_hz, tabletfx::CabinetIr::kMaximumLpfHz),
          "project filter controls should clamp frequencies to documented project bounds");

    requested.hpf_hz = std::numeric_limits<float>::quiet_NaN();
    requested.lpf_hz = std::numeric_limits<float>::infinity();
    effect.configure_filters(requested);
    const auto finite = effect.filter_parameters();
    check(near(finite.hpf_hz, tabletfx::CabinetIr::kMinimumHpfHz) &&
              near(finite.lpf_hz, tabletfx::CabinetIr::kMaximumLpfHz),
          "non-finite cutoff updates should retain the prior finite settings");

    tabletfx::CabinetIr low_rate(8000.0F, 1);
    requested.hpf_hz = 8000.0F;
    requested.lpf_hz = 50000.0F;
    low_rate.configure_filters(requested);
    const auto rate_limited = low_rate.filter_parameters();
    check(near(rate_limited.hpf_hz, tabletfx::CabinetIr::kMaximumHpfHz) &&
              near(rate_limited.lpf_hz, 3600.0F),
          "filter cutoffs should stay below the sample-rate safety ceiling");
}

void project_authored_filters_have_independent_high_and_low_cut_response() {
    const float low_input = steady_sine_rms(100.0F, false, 80.0F, false, 12000.0F);
    const float high_input = steady_sine_rms(8000.0F, false, 80.0F, false, 12000.0F);
    const float high_pass_low = steady_sine_rms(100.0F, true, 1000.0F, false, 12000.0F);
    const float high_pass_high = steady_sine_rms(4000.0F, true, 1000.0F, false, 12000.0F);
    const float low_pass_high = steady_sine_rms(8000.0F, false, 80.0F, true, 1000.0F);
    const float low_pass_low = steady_sine_rms(100.0F, false, 80.0F, true, 1000.0F);
    check(low_input > 0.3F && high_input > 0.3F,
          "disabled filter reference should retain low and high tones");
    check(high_pass_low / low_input < 0.2F,
          "project HPF should attenuate frequencies well below its cutoff");
    check(high_pass_high / steady_sine_rms(4000.0F, false, 80.0F, false, 12000.0F) > 0.85F,
          "project HPF should preserve frequencies well above its cutoff");
    check(low_pass_high / high_input < 0.2F,
          "project LPF should attenuate frequencies well above its cutoff");
    check(low_pass_low / low_input > 0.85F,
          "project LPF should preserve frequencies well below its cutoff");
}

void exact_xr1_format_is_required_and_valid_ir_is_immediate() {
    tabletfx::CabinetIr effect(48000.0F, 1);
    check(effect.id() == "cabinet-ir",
          "cabinet IR must be a distinct cabinet processor");

    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames> ir{};
    ir[0] = 1.0F;
    ir[1] = 0.25F;
    check(effect.load_impulse_response(ir, 1, 48000, 24),
          "24-bit 48 kHz 2,048-frame mono IR should load");
    check(effect.has_impulse_response() &&
              effect.impulse_frames() == tabletfx::CabinetIr::kRequiredIrFrames,
          "successful load should report the source IR duration at 48 kHz");
    check(effect.memory_bytes() >= sizeof(effect) &&
              effect.memory_bytes() <= 1024 * 1024,
          "48 kHz mono IR should stay below 1 MiB including the prepared convolver");

    std::array<float, 3 * tabletfx::CabinetIr::kPartitionFrames> audio{};
    audio[0] = 0.5F;
    effect.process(audio, 1);
    check(std::all_of(audio.begin(),
                      audio.begin() + tabletfx::CabinetIr::kLatencyFrames,
                      [](float sample) { return sample == 0.0F; }),
          "the cabinet path should add no algorithmic dry-path latency");
    check(near(audio[tabletfx::CabinetIr::kLatencyFrames], 0.5F) &&
              near(audio[tabletfx::CabinetIr::kLatencyFrames + 1], 0.125F),
          "partitioned convolution should preserve the first two IR taps");
}

void invalid_format_is_rejected_without_replacing_loaded_ir() {
    tabletfx::CabinetIr effect(48000.0F, 2);
    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames> mono_ir{};
    mono_ir[0] = 1.0F;
    check(effect.load_impulse_response(mono_ir, 1, 48000, 24),
          "valid mono IR should load before rejection checks");

    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames - 1> short_ir{};
    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames> non_finite_ir{};
    non_finite_ir[12] = std::numeric_limits<float>::quiet_NaN();
    check(!effect.load_impulse_response(short_ir, 1, 48000, 24),
          "non-2,048-frame IR should be rejected");
    check(!effect.load_impulse_response(mono_ir, 1, 44100, 24),
          "non-48 kHz IR should be rejected");
    check(!effect.load_impulse_response(mono_ir, 1, 48000, 16),
          "non-24-bit WAV should be rejected");
    check(!effect.load_impulse_response(mono_ir, 2, 48000, 24),
          "stereo IR should not be accepted by the documented single-mono path");
    check(!effect.load_impulse_response(mono_ir, 3, 48000, 24),
          "unsupported IR channel count should be rejected");
    check(!effect.load_impulse_response(non_finite_ir, 1, 48000, 24),
          "non-finite decoded samples should be rejected");
    check(effect.has_impulse_response() &&
              effect.impulse_frames() == tabletfx::CabinetIr::kRequiredIrFrames,
          "failed loads should preserve the previous IR");
}

void mono_ir_processes_stereo_channels_independently() {
    tabletfx::CabinetIr effect(48000.0F, 2);
    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames> ir{};
    ir[0] = 0.25F;
    ir[2] = 0.5F;
    check(effect.load_impulse_response(ir, 1, 48000, 24),
          "mono IR should load into a stereo processor");

    std::array<float, 2 * tabletfx::CabinetIr::kPartitionFrames> audio{};
    audio[0] = 0.4F;
    audio[1] = -0.8F;
    effect.process(audio, 2);
    check(near(audio[0], 0.1F) && near(audio[1], -0.2F),
          "mono IR should preserve independent left/right input without added latency");
    check(near(audio[4], 0.2F) && near(audio[5], -0.4F),
          "mono IR taps should be applied independently to both channels");
}

void processor_resamples_only_after_valid_source_format() {
    tabletfx::CabinetIr effect(96000.0F, 1);
    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames> ir{};
    ir[0] = 1.0F;
    check(effect.load_impulse_response(ir, 1, 48000, 24),
          "valid source-format IR should load at a different host rate");
    check(effect.impulse_frames() == 4096,
          "48 kHz 2,048-frame IR should double in frames at a 96 kHz host rate");
    std::array<float, tabletfx::CabinetIr::kPartitionFrames> input{};
    input[0] = 0.75F;
    effect.process(input, 1);
    check(near(input[0], 0.75F),
          "resampling must preserve the first tap without adding algorithmic latency");
}

void partition_boundaries_match_the_loaded_impulse_response() {
    tabletfx::CabinetIr effect(48000.0F, 1);
    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames> ir{};
    ir[0] = 0.75F;
    ir[1] = -0.25F;
    ir[63] = 0.125F;
    ir[64] = -0.5F;
    ir[65] = 0.375F;
    ir[127] = -0.0625F;
    ir[128] = 0.25F;
    ir[tabletfx::CabinetIr::kRequiredIrFrames - 1] = 0.03125F;
    check(effect.load_impulse_response(ir, 1, 48000, 24),
          "sparse boundary IR should load before convolution check");

    std::vector<float> audio(tabletfx::CabinetIr::kLatencyFrames + ir.size() +
                                 tabletfx::CabinetIr::kPartitionFrames,
                             0.0F);
    audio[0] = 1.0F;
    effect.process(audio, 1);
    const std::array<std::size_t, 8> taps{
        0, 1, 63, 64, 65, 127, 128,
        tabletfx::CabinetIr::kRequiredIrFrames - 1};
    for (const std::size_t tap : taps) {
        check(near(audio[tabletfx::CabinetIr::kLatencyFrames + tap], ir[tap],
                   1.0e-4F),
              "partitioned IR loader should preserve taps at and across partition edges");
    }
}

void reset_clear_and_channel_mismatch_are_safe() {
    tabletfx::CabinetIr effect(48000.0F, 1);
    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames> ir{};
    ir[0] = 1.0F;
    check(effect.load_impulse_response(ir, 1, 48000, 24),
          "IR should load before reset checks");

    std::array<float, tabletfx::CabinetIr::kPartitionFrames> first{};
    first[0] = 0.5F;
    effect.process(first, 1);
    effect.reset();
    std::array<float, tabletfx::CabinetIr::kPartitionFrames> after_reset{};
    effect.process(after_reset, 1);
    std::array<float, tabletfx::CabinetIr::kPartitionFrames> after_reset_output{};
    effect.process(after_reset_output, 1);
    check(std::all_of(after_reset_output.begin(), after_reset_output.end(),
                      [](float sample) { return sample == 0.0F; }),
          "reset should clear convolution history while retaining the IR");

    std::array<float, 2> wrong_channels{0.25F, 0.5F};
    effect.process(wrong_channels, 2);
    check(wrong_channels == std::array<float, 2>{0.25F, 0.5F},
          "channel mismatch should leave the buffer untouched");

    effect.clear_impulse_response();
    check(!effect.has_impulse_response() && effect.impulse_frames() == 0,
          "clear should unload coefficient and history storage");
    std::array<float, 1> unloaded{0.25F};
    effect.process(unloaded, 1);
    check(unloaded[0] == 0.25F,
          "an unloaded cabinet processor should remain transparent");
}

void bypass_is_transparent_and_discards_stale_history() {
    tabletfx::CabinetIr effect(48000.0F, 1);
    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames> ir{};
    ir[1] = 1.0F;
    check(effect.load_impulse_response(ir, 1, 48000, 24),
          "IR should load before bypass checks");
    std::array<float, tabletfx::CabinetIr::kPartitionFrames> input{};
    input[0] = 0.5F;
    effect.process(input, 1);
    check(near(input[0], 0.0F) && near(input[1], 0.5F),
          "the first IR tap is aligned to the input with no added latency");

    std::array<float, tabletfx::CabinetIr::kPartitionFrames> bypassed{};
    bypassed.fill(0.25F);
    effect.process_bypassed(bypassed, 1);
    check(bypassed.front() == 0.25F && bypassed.back() == 0.25F,
          "bypass should leave its audio buffer unchanged");

    std::array<float, tabletfx::CabinetIr::kPartitionFrames> reenabled{};
    effect.process(reenabled, 1);
    std::array<float, tabletfx::CabinetIr::kPartitionFrames> reenabled_output{};
    effect.process(reenabled_output, 1);
    check(std::all_of(reenabled_output.begin(), reenabled_output.end(),
                      [](float sample) { return sample == 0.0F; }),
          "re-enabling after bypass must not emit pre-bypass convolution history");
}

void process_is_block_invariant_finite_and_allocation_free() {
    tabletfx::CabinetIr single(48000.0F, 2);
    tabletfx::CabinetIr chunked(48000.0F, 2);
    std::array<float, tabletfx::CabinetIr::kRequiredIrFrames> ir{};
    for (std::size_t frame = 0; frame < ir.size(); ++frame) {
        ir[frame] = 0.5F * std::exp(-static_cast<float>(frame) / 280.0F) *
                    std::sin(static_cast<float>(frame) * 0.071F);
    }
    ir[0] = 0.75F;
    check(single.load_impulse_response(ir, 1, 48000, 24) &&
              chunked.load_impulse_response(ir, 1, 48000, 24),
          "test IR should load before block-invariance check");
    const tabletfx::CabinetIrFilterParameters filters{
        true, 250.0F, true, 14000.0F};
    single.configure_filters(filters);
    chunked.configure_filters(filters);

    std::array<float, 4096> source{};
    for (std::size_t index = 0; index < source.size(); ++index) {
        source[index] = 0.2F * std::sin(static_cast<float>(index) * 0.023F);
    }
    auto expected = source;
    auto actual = source;
    single.process(expected, 2);
    constexpr std::array<std::size_t, 7> chunks{17, 128, 3, 211, 64, 509, 31};
    std::size_t cursor = 0;
    std::size_t chunk_index = 0;
    while (cursor < actual.size()) {
        const std::size_t remaining_frames = (actual.size() - cursor) / 2;
        const std::size_t count =
            std::min(chunks[chunk_index++ % chunks.size()], remaining_frames);
        chunked.process(std::span<float>(actual.data() + cursor, count * 2), 2);
        cursor += count * 2;
    }
    for (std::size_t index = 0; index < actual.size(); ++index) {
        check(near(actual[index], expected[index], 1.0e-4F),
              "convolution output must not depend on caller block boundaries");
        check(std::isfinite(actual[index]),
              "cabinet processing must not emit a non-finite sample");
    }

    std::array<float, 256> block{};
    for (int warmup = 0; warmup < 3; ++warmup) single.process(block, 2);
    allocation_count.store(0, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (int iteration = 0; iteration < 16; ++iteration) {
        single.process(block, 2);
    }
    count_allocations.store(false, std::memory_order_release);
    check(allocation_count.load(std::memory_order_relaxed) == 0,
          "process() must not allocate after construction and IR loading");
}

void cabinet_library_loader_accepts_bounded_stereo_shapes_and_rolls_back() {
    tabletfx::CabinetIr effect(48000.0F, 2);
    constexpr std::size_t frames = 192000U;
    std::vector<float> stereo_ir(frames * 2U, 0.0F);
    stereo_ir[0] = 0.5F;
    stereo_ir[1] = 0.25F;
    check(effect.load_library_impulse_response(stereo_ir, 2U, 96000U),
          "the library loader should accept a two-second stereo 96 kHz WAV shape");
    check(effect.impulse_frames() == 96000U,
          "library IR should be resampled off callback to the host rate");
    check(effect.normalization_gain() > 0.063F &&
              effect.normalization_gain() < 3.982F,
          "library IR gain should stay within the source-derived normalization bounds");
    check(effect.memory_bytes() < 4U * 1024U * 1024U,
          "a 2-second stereo source should fit within the bounded convolver memory budget");

    std::array<float, 2U> input{0.2F, -0.4F};
    effect.process(input, 2U);
    check(near(input[0], 0.2F * 0.5F * effect.normalization_gain(), 1.0e-4F) &&
              near(input[1], -0.4F * 0.25F * effect.normalization_gain(), 1.0e-4F),
          "stereo cabinet IR channels should process independently with zero added latency");

    std::array<float, 256U> callback_block{};
    callback_block[0U] = 0.2F;
    callback_block[1U] = -0.4F;
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (std::size_t callback = 0U; callback < 64U; ++callback) {
        effect.process(callback_block, 2U);
    }
    count_allocations.store(false, std::memory_order_release);
    check(allocation_count.load(std::memory_order_relaxed) == 0U,
          "maximum-size library IR processing must not allocate across partition boundaries");
    check(std::all_of(callback_block.begin(), callback_block.end(),
                      [](float sample) { return std::isfinite(sample); }),
          "maximum-size library IR processing must remain finite across partitions");

    std::vector<float> too_long((96001U) * 2U, 0.0F);
    too_long[0] = 1.0F;
    std::vector<float> silent(frames, 0.0F);
    std::vector<float> invalid(frames, 0.0F);
    invalid[0] = std::numeric_limits<float>::quiet_NaN();
    check(!effect.load_library_impulse_response(too_long, 1U, 48000U),
          "library imports longer than two seconds must be rejected");
    check(!effect.load_library_impulse_response(silent, 1U, 96000U),
          "silent cabinet responses must be rejected");
    check(!effect.load_library_impulse_response(invalid, 1U, 96000U),
          "non-finite library samples must be rejected");
    check(effect.has_impulse_response() && effect.impulse_frames() == 96000U,
          "a failed library load must retain the previous active response");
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
    project_authored_filter_defaults_bounds_and_sample_rate_limit();
    project_authored_filters_have_independent_high_and_low_cut_response();
    exact_xr1_format_is_required_and_valid_ir_is_immediate();
    invalid_format_is_rejected_without_replacing_loaded_ir();
    mono_ir_processes_stereo_channels_independently();
    processor_resamples_only_after_valid_source_format();
    partition_boundaries_match_the_loaded_impulse_response();
    reset_clear_and_channel_mismatch_are_safe();
    bypass_is_transparent_and_discards_stale_history();
    process_is_block_invariant_finite_and_allocation_free();
    cabinet_library_loader_accepts_bounded_stereo_shapes_and_rolls_back();
    if (failures != 0) {
        std::cerr << failures << " cabinet IR test(s) failed\n";
        return 1;
    }
    std::cout << "All cabinet IR tests passed\n";
    return 0;
}
