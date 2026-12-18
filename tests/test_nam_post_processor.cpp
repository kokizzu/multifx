#include "tabletfx/nam/post_processor.hpp"
#include "tabletfx/effects/shelf_tilt_eq.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <vector>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

void test_default_is_bit_exact_and_allocation_free() {
    tabletfx::nam::PostProcessor processor;
    require(processor.prepare(48000.0, std::nullopt, {}),
            "neutral NAM post-processing options were rejected");
    std::array<float, 8U> samples{0.5F, -0.25F, -0.0F, 0.125F,
                                  -0.75F, 0.0F, 0.25F, -0.5F};
    const auto original = samples;
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    processor.process(samples);
    count_allocations.store(false, std::memory_order_release);
    require(samples == original,
            "disabled NAM post-processing changed the neutral float samples");
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "neutral post-processing allocated on the audio path");
    require(processor.fixed_latency_samples() == 0U,
            "NAM post-processing added fixed sample latency");
}

void test_static_loudness_correction_and_trim() {
    using tabletfx::nam::PostProcessingOptions;
    using tabletfx::nam::PostProcessor;

    PostProcessingOptions options;
    options.normalization_enabled = true;
    options.normalization_trim_db = 2.5F;
    PostProcessor processor;
    require(processor.prepare(48000.0, -26.383899688720703, options),
            "valid metadata normalization settings were rejected");
    const double expected_db = std::clamp(-18.0 - -26.383899688720703,
                                          -12.0, 12.0) + 2.5;
    require(std::abs(processor.normalization_adjustment_db() - expected_db) < 1e-5,
            "metadata correction or post-correction trim differs from the specified formula");

    std::vector<float> samples(4096U, 0.125F);
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    processor.process(samples);
    count_allocations.store(false, std::memory_order_release);
    const float expected_gain = std::pow(10.0F,
        static_cast<float>(expected_db / 20.0));
    require(std::abs(samples.back() - 0.125F * expected_gain) < 1e-4F,
            "normalization ramp did not settle to the bounded static gain");
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "normalization allocated while processing");
    require(processor.memory_bytes() == sizeof(PostProcessor),
            "post-processing memory report omitted embedded fixed state");
}

void test_invalid_trim_and_eq_ranges_are_rejected() {
    using tabletfx::nam::PostProcessingOptions;
    using tabletfx::nam::PostProcessor;

    PostProcessingOptions options;
    options.normalization_trim_db = 24.0F;
    PostProcessor at_limit;
    require(at_limit.prepare(48000.0, std::nullopt, options),
            "the documented +24 dB trim endpoint was rejected");
    options.normalization_trim_db = 24.01F;
    PostProcessor out_of_range;
    require(!out_of_range.prepare(48000.0, std::nullopt, options),
            "normalization trim above +24 dB was accepted");

    options = {};
    options.amp_eq.enabled = true;
    options.amp_eq.bass_db = -12.0F;
    PostProcessor eq_at_limit;
    require(eq_at_limit.prepare(48000.0, std::nullopt, options),
            "the documented -12 dB EQ endpoint was rejected");
    options.amp_eq.bass_db = -12.01F;
    PostProcessor eq_out_of_range;
    require(!eq_out_of_range.prepare(48000.0, std::nullopt, options),
            "EQ gain below -12 dB was accepted");

    options = {};
    options.amp_eq.low_cut_hz = 19.0F;
    require(!tabletfx::nam::valid_post_processing_options(options),
            "low-cut frequency below its documented range was accepted");
    options = {};
    options.amp_eq.presence_hz = 12001.0F;
    require(!tabletfx::nam::valid_post_processing_options(options),
            "presence frequency above its documented range was accepted");
    options = {};
    options.amp_eq.depth_db = 6.01F;
    require(!tabletfx::nam::valid_post_processing_options(options),
            "depth gain above its documented range was accepted");
    options = {};
    options.amp_eq.low_mid_q = 4.01F;
    require(!tabletfx::nam::valid_post_processing_options(options),
            "low-mid Q above its documented range was accepted");
}

void test_model_metadata_is_static_and_invalid_loudness_is_ignored() {
    const float invalid_loudness_gain =
        tabletfx::nam::amp_normalization_adjustment_db(-120.0, 0.0F);
    require(invalid_loudness_gain == 0.0F,
            "out-of-range model loudness metadata was used for automatic correction");
    require(tabletfx::nam::amp_normalization_adjustment_db(
                std::nullopt, 3.0F) == 3.0F,
            "valid manual trim was not kept when model loudness is absent");
    require(tabletfx::nam::amp_normalization_adjustment_db(
                -100.0, 0.0F) == 12.0F &&
                tabletfx::nam::amp_normalization_adjustment_db(
                    0.0, 0.0F) == -12.0F,
            "automatic metadata correction did not clamp to +/-12 dB");
}

void test_amp_eq_low_cut_is_smooth_and_audio_remains_finite() {
    using tabletfx::nam::PostProcessingOptions;
    using tabletfx::nam::PostProcessor;

    PostProcessingOptions options;
    options.amp_eq.enabled = true;
    options.amp_eq.low_cut_enabled = true;
    options.amp_eq.low_cut_hz = 500.0F;
    PostProcessor processor;
    require(processor.prepare(48000.0, std::nullopt, options),
            "valid NAM Amp EQ low-cut settings were rejected");
    constexpr double pi = 3.14159265358979323846;
    std::vector<float> samples(9600U);
    for (std::size_t index = 0U; index < samples.size(); ++index) {
        samples[index] = static_cast<float>(0.2 * std::sin(
            2.0 * pi * 100.0 * static_cast<double>(index) / 48000.0));
    }
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    processor.process(samples);
    count_allocations.store(false, std::memory_order_release);
    double input_square = 0.0;
    double output_square = 0.0;
    bool non_silent = false;
    for (std::size_t index = 2400U; index < samples.size(); ++index) {
        const double input = 0.2 * std::sin(
            2.0 * pi * 100.0 * static_cast<double>(index) / 48000.0);
        input_square += input * input;
        output_square += static_cast<double>(samples[index]) * samples[index];
        require(std::isfinite(samples[index]),
                "NAM Amp EQ produced a non-finite sample");
        non_silent = non_silent || std::abs(samples[index]) > 1e-7F;
    }
    const double attenuation = std::sqrt(output_square / input_square);
    require(attenuation < 0.2,
            "the 500 Hz low cut did not attenuate a 100 Hz input tone");
    require(non_silent,
            "the EQ activation ramp introduced an unintended silent output");
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "NAM Amp EQ allocated while processing");
}

void test_amp_eq_full_control_set_is_bounded_and_allocation_free() {
    using tabletfx::nam::PostProcessingOptions;
    using tabletfx::nam::PostProcessor;

    PostProcessingOptions options;
    auto& eq = options.amp_eq;
    eq.enabled = true;
    eq.bass_db = 12.0F;
    eq.mid_db = -12.0F;
    eq.treble_db = 12.0F;
    eq.low_cut_enabled = true;
    eq.low_cut_hz = 500.0F;
    eq.high_cut_enabled = true;
    eq.high_cut_hz = 20000.0F;
    eq.low_mid_hz = 2000.0F;
    eq.low_mid_db = 12.0F;
    eq.low_mid_q = 4.0F;
    eq.presence_hz = 12000.0F;
    eq.presence_db = -12.0F;
    eq.presence_q = 4.0F;
    eq.depth_db = 6.0F;
    eq.depth_hz = 250.0F;

    PostProcessor processor;
    require(processor.prepare(48000.0, std::nullopt, options),
            "the full documented NAM Amp EQ control endpoints were rejected");
    std::vector<float> samples(4096U);
    constexpr double pi = 3.14159265358979323846;
    for (std::size_t index = 0U; index < samples.size(); ++index) {
        const double time = static_cast<double>(index) / 48000.0;
        samples[index] = static_cast<float>(0.0001 * (
            std::sin(2.0 * pi * 90.0 * time) +
            std::sin(2.0 * pi * 425.0 * time) +
            std::sin(2.0 * pi * 3000.0 * time) +
            std::sin(2.0 * pi * 12000.0 * time)));
    }
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    processor.process(samples);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "full NAM Amp EQ control set allocated on the audio path");
    bool changed = false;
    for (float sample : samples) {
        require(std::isfinite(sample),
                "full NAM Amp EQ control set produced a non-finite output");
        changed = changed || std::abs(sample) > 1e-6F;
    }
    require(changed, "full NAM Amp EQ control set produced only silence");
}

void test_per_nam_tone_tilt_matches_the_existing_mono_effect() {
    using tabletfx::nam::PostProcessingOptions;
    using tabletfx::nam::PostProcessor;

    PostProcessor neutral;
    require(neutral.prepare(48000.0, std::nullopt, {}),
            "neutral per-NAM Tone Tilt default was rejected");
    std::array<float, 64U> neutral_samples{};
    for (std::size_t index = 0U; index < neutral_samples.size(); ++index) {
        neutral_samples[index] = static_cast<float>(index + 1U) / 128.0F;
    }
    const auto original = neutral_samples;
    neutral.process(neutral_samples);
    require(neutral_samples == original,
            "the default 0 dB per-NAM Tone Tilt changed the audio");

    PostProcessingOptions options;
    options.tone_tilt_gain_db = 6.0F;
    PostProcessor per_nam;
    require(per_nam.prepare(48000.0, std::nullopt, options),
            "the +6 dB per-NAM Tone Tilt endpoint was rejected");
    tabletfx::ShelfTiltEQ serial(
        48000.0F, 1U, tabletfx::ShelfTiltMode::ToneTilt, 1000.0F, 6.0F);
    std::array<float, 8192U> per_nam_samples{};
    for (std::size_t index = 0U; index < per_nam_samples.size(); ++index) {
        per_nam_samples[index] = static_cast<float>(
            0.2 * std::sin(0.013 * static_cast<double>(index)));
    }
    auto serial_samples = per_nam_samples;
    per_nam.process(per_nam_samples);
    serial.process(serial_samples, 1U);
    require(per_nam_samples == serial_samples,
            "per-NAM Tone Tilt differs from the project's existing Tone Tilt DSP");

    options.tone_tilt_gain_db = -6.0F;
    PostProcessor negative_endpoint;
    require(negative_endpoint.prepare(48000.0, std::nullopt, options),
            "the -6 dB per-NAM Tone Tilt endpoint was rejected");
    options.tone_tilt_gain_db = 6.01F;
    PostProcessor too_high;
    require(!too_high.prepare(48000.0, std::nullopt, options),
            "per-NAM Tone Tilt above +6 dB was accepted");
    options.tone_tilt_gain_db = -6.01F;
    PostProcessor too_low;
    require(!too_low.prepare(48000.0, std::nullopt, options),
            "per-NAM Tone Tilt below -6 dB was accepted");

    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    per_nam.process(per_nam_samples);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "per-NAM Tone Tilt allocated on the audio path");
    require(per_nam.fixed_latency_samples() == 0U,
            "per-NAM Tone Tilt added fixed sample latency");
}

} // namespace

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_acquire)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) { return ::operator new(size); }
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_default_is_bit_exact_and_allocation_free();
        test_static_loudness_correction_and_trim();
        test_invalid_trim_and_eq_ranges_are_rejected();
        test_model_metadata_is_static_and_invalid_loudness_is_ignored();
        test_amp_eq_low_cut_is_smooth_and_audio_remains_finite();
        test_amp_eq_full_control_set_is_bounded_and_allocation_free();
        test_per_nam_tone_tilt_matches_the_existing_mono_effect();
    } catch (const std::exception& error) {
        count_allocations.store(false, std::memory_order_release);
        std::cerr << "NAM post-processor test failed: " << error.what() << '\n';
        return 1;
    }
    std::cout << "NAM post-processor tests passed\n";
    return 0;
}
