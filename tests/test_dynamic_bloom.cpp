#include "tabletfx/effects/dynamic_bloom.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <vector>

namespace {

using tabletfx::effects::DynamicBloomParameters;
using tabletfx::effects::DynamicBloomReverb;

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};
constexpr float kSampleRate = 48000.0F;

void require(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "Dynamic Bloom test failed: %s\n", message);
        std::abort();
    }
}

double energy(std::span<const float> samples, std::size_t channels,
              std::size_t first_frame, std::size_t last_frame,
              std::size_t channel = 0U) {
    double total = 0.0;
    for (std::size_t frame = first_frame; frame < last_frame; ++frame) {
        const double sample = samples[frame * channels + channel];
        total += sample * sample;
    }
    return total;
}

std::vector<float> render_impulse(DynamicBloomParameters parameters,
                                  std::size_t frames = 48000U) {
    parameters.mix = 1.0F;
    DynamicBloomReverb effect(kSampleRate, 1U, parameters);
    std::vector<float> audio(frames, 0.0F);
    audio[0] = 0.5F;
    effect.process(audio, 1U);
    return audio;
}

std::vector<float> render_burst_tone(float frequency_hz,
                                     DynamicBloomParameters parameters,
                                     std::size_t frames = 144000U) {
    parameters.mix = 1.0F;
    parameters.predelay_ms = 0.0F;
    parameters.rise_time = tabletfx::effects::DynamicBloomRiseTime::Short;
    parameters.duck_amount = 0.0F;
    parameters.mot_rate_hz = 0.0F;
    parameters.damping_hz = 18000.0F;
    DynamicBloomReverb effect(kSampleRate, 1U, parameters);
    std::vector<float> audio(frames, 0.0F);
    constexpr std::size_t burst_frames = 6000U;
    for (std::size_t frame = 0U; frame < burst_frames; ++frame) {
        audio[frame] = 0.35F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(frame) / kSampleRate);
    }
    effect.process(audio, 1U);
    return audio;
}

std::vector<float> render_continuous_tone(float frequency_hz,
                                         DynamicBloomParameters parameters,
                                         std::size_t frames = 48000U) {
    parameters.mix = 1.0F;
    parameters.predelay_ms = 0.0F;
    parameters.rise_time = tabletfx::effects::DynamicBloomRiseTime::Short;
    parameters.duck_amount = 0.0F;
    parameters.mot_rate_hz = 0.0F;
    parameters.damping_hz = 18000.0F;
    DynamicBloomReverb effect(kSampleRate, 1U, parameters);
    std::vector<float> audio(frames, 0.0F);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        audio[frame] = 0.35F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz *
            static_cast<float>(frame) / kSampleRate);
    }
    effect.process(audio, 1U);
    return audio;
}

void test_project_defaults_bounds_and_preallocated_memory() {
    DynamicBloomReverb effect(kSampleRate, 2U);
    const auto defaults = effect.parameters();
    require(effect.id() == "dynamic-bloom-reverb",
            "stable Dynamic Bloom identifier");
    require(effect.fixed_latency_samples() == 0U,
            "dry path has no fixed algorithmic latency");
    require(defaults.decay_seconds == 2.4F &&
                defaults.rise_time == tabletfx::effects::DynamicBloomRiseTime::Medium &&
                defaults.duck_amount == 0.65F &&
                defaults.duck_threshold_db == -24.0F &&
                defaults.mot_rate_hz == 0.35F &&
                defaults.low_freq_hz == 250.0F &&
                defaults.low_gain_db == 0.0F &&
                defaults.low_cut_hz == 0.0F &&
                defaults.high_cut_hz == 0.0F &&
                defaults.mix == 0.25F,
            "project-authored defaults are stable");
    require(effect.memory_bytes() > sizeof(effect) &&
                effect.memory_bytes() < 2U * 1024U * 1024U,
            "48 kHz stereo state remains bounded under 2 MiB");

    DynamicBloomParameters extreme;
    extreme.decay_seconds = 100.0F;
    extreme.infinite_decay = true;
    extreme.rise_time = static_cast<tabletfx::effects::DynamicBloomRiseTime>(255U);
    extreme.duck_amount = 2.0F;
    extreme.duck_threshold_db = -100.0F;
    extreme.duck_attack_ms = 0.0F;
    extreme.duck_release_ms = 9000.0F;
    extreme.predelay_ms = 500.0F;
    extreme.damping_hz = 50000.0F;
    extreme.mot_rate_hz = 100.0F;
    extreme.low_freq_hz = 1.0F;
    extreme.low_gain_db = -100.0F;
    extreme.low_cut_hz = 1.0F;
    extreme.high_cut_hz = 50000.0F;
    extreme.diffusion = -1.0F;
    extreme.mix = 2.0F;
    extreme.level_db = 80.0F;
    effect.configure(extreme);
    const auto bounded = effect.parameters();
    require(bounded.decay_seconds == 45.0F && bounded.infinite_decay &&
                bounded.rise_time == tabletfx::effects::DynamicBloomRiseTime::Medium &&
                bounded.duck_amount == 1.0F &&
                bounded.duck_threshold_db == -60.0F &&
                bounded.duck_attack_ms == 0.1F &&
                bounded.duck_release_ms == 2000.0F &&
                bounded.predelay_ms == 200.0F &&
                bounded.damping_hz == 18000.0F &&
                bounded.mot_rate_hz == 10.0F &&
                bounded.low_freq_hz == 20.0F &&
                bounded.low_gain_db == -12.0F &&
                bounded.low_cut_hz == 20.0F &&
                bounded.high_cut_hz == 20000.0F &&
                bounded.diffusion == 0.0F &&
                bounded.mix == 1.0F &&
                bounded.level_db == 12.0F,
            "all project controls clamp to their documented implementation ranges");
    require(effect.memory_bytes() < 2U * 1024U * 1024U,
            "maximum controls reuse constructor-allocated memory");

    auto upper_endpoints = effect.parameters();
    upper_endpoints.mot_rate_hz = 0.0F;
    upper_endpoints.low_freq_hz =
        DynamicBloomReverb::kMaximumLowFrequencyHz;
    upper_endpoints.low_gain_db = DynamicBloomReverb::kMaximumLowGainDb;
    upper_endpoints.low_cut_hz = DynamicBloomReverb::kMaximumCutHz;
    upper_endpoints.high_cut_hz = 0.0F;
    effect.configure(upper_endpoints);
    require(effect.parameters().mot_rate_hz == 0.0F &&
                effect.parameters().low_freq_hz == 20000.0F &&
                effect.parameters().low_gain_db == 12.0F &&
                effect.parameters().low_cut_hz == 20000.0F &&
                effect.parameters().high_cut_hz == 0.0F,
            "upper project-authored frequency/gain and zero-rate endpoints apply");

    auto lower_endpoints = effect.parameters();
    lower_endpoints.low_freq_hz =
        DynamicBloomReverb::kMinimumLowFrequencyHz;
    lower_endpoints.low_gain_db = DynamicBloomReverb::kMinimumLowGainDb;
    lower_endpoints.low_cut_hz = 0.0F;
    lower_endpoints.high_cut_hz = DynamicBloomReverb::kMinimumCutHz;
    effect.configure(lower_endpoints);
    require(effect.parameters().low_freq_hz == 20.0F &&
                effect.parameters().low_gain_db == -12.0F &&
                effect.parameters().low_cut_hz == 0.0F &&
                effect.parameters().high_cut_hz == 20.0F,
            "lower project-authored frequency/gain and high-cut endpoints apply");

    DynamicBloomReverb high_rate(192000.0F, 2U);
    require(high_rate.memory_bytes() < 4U * 1024U * 1024U,
            "highest supported sample rate stays within fixed memory bound");

    bool bad_rate = false;
    try {
        DynamicBloomReverb invalid(1000.0F, 1U);
    } catch (const std::invalid_argument&) {
        bad_rate = true;
    }
    require(bad_rate, "invalid sample rates are rejected before allocation");
    bool bad_channels = false;
    try {
        DynamicBloomReverb invalid(48000.0F, 3U);
    } catch (const std::invalid_argument&) {
        bad_channels = true;
    }
    require(bad_channels, "unsupported channel layouts are rejected");
}

void test_immediate_dry_path_and_predelay_only_affects_wet() {
    DynamicBloomParameters dry_parameters;
    dry_parameters.mix = 0.0F;
    dry_parameters.level_db = 0.0F;
    DynamicBloomReverb dry(kSampleRate, 1U, dry_parameters);
    std::array<float, 8U> audio{0.25F, -0.125F, 0.0F, 0.5F,
                                -0.25F, 0.125F, 0.0F, 0.0F};
    const auto original = audio;
    dry.process(audio, 1U);
    require(audio == original,
            "Mix=0 preserves the direct signal exactly on the input frame");

    DynamicBloomParameters wet_parameters;
    wet_parameters.predelay_ms = 40.0F;
    wet_parameters.mix = 1.0F;
    DynamicBloomReverb wet(kSampleRate, 1U, wet_parameters);
    std::vector<float> wet_audio(6000U, 0.0F);
    wet_audio[0] = 0.5F;
    wet.process(wet_audio, 1U);
    require(std::all_of(wet_audio.begin(), wet_audio.begin() + 1900,
                        [](float sample) { return sample == 0.0F; }),
            "wet predelay holds the first response while dry path remains separate");
}

void test_bloom_rises_in_feedback_path() {
    DynamicBloomParameters short_rise_parameters;
    short_rise_parameters.decay_seconds = 5.0F;
    short_rise_parameters.rise_time = tabletfx::effects::DynamicBloomRiseTime::Short;
    short_rise_parameters.predelay_ms = 0.0F;
    short_rise_parameters.duck_amount = 0.0F;
    auto slow_parameters = short_rise_parameters;
    slow_parameters.rise_time = tabletfx::effects::DynamicBloomRiseTime::Long;

    const auto short_rise = render_impulse(short_rise_parameters);
    const auto slow = render_impulse(slow_parameters);
    require(short_rise.size() == slow.size(),
            "bloom comparison uses matching response duration");

    double largest_difference = 0.0;
    for (std::size_t i = 0U; i < short_rise.size(); ++i) {
        largest_difference = std::max(
            largest_difference,
            std::abs(static_cast<double>(short_rise[i] - slow[i])));
    }
    require(largest_difference > 1.0e-5,
            "Rise Time changes the feedback response");

    const double short_early = energy(short_rise, 1U, 0U, 12000U);
    const double slow_early = energy(slow, 1U, 0U, 12000U);
    require(slow_early > 0.0 && short_early > 0.0 &&
                slow_early < short_early,
            "long rise suppresses early feedback while the tail remains active");
    require(energy(slow, 1U, 24000U, 42000U) > 0.0,
            "long rise retains a later reverb tail");
}

void test_ducking_reduces_feedback_while_input_is_strong() {
    DynamicBloomParameters open_parameters;
    open_parameters.decay_seconds = 5.0F;
    open_parameters.rise_time = tabletfx::effects::DynamicBloomRiseTime::Short;
    open_parameters.predelay_ms = 0.0F;
    open_parameters.mix = 1.0F;
    open_parameters.duck_amount = 0.0F;
    open_parameters.duck_attack_ms = 0.1F;
    auto ducked_parameters = open_parameters;
    ducked_parameters.duck_amount = 1.0F;
    ducked_parameters.duck_threshold_db = -48.0F;
    ducked_parameters.duck_release_ms = 100.0F;

    DynamicBloomReverb open(kSampleRate, 1U, open_parameters);
    DynamicBloomReverb ducked(kSampleRate, 1U, ducked_parameters);
    constexpr std::size_t frames = 24000U;
    std::vector<float> open_audio(frames, 0.0F);
    for (std::size_t frame = 0U; frame < 6000U; ++frame) {
        open_audio[frame] = 0.4F * std::sin(
            2.0F * 3.14159265F * 220.0F *
            static_cast<float>(frame) / kSampleRate);
    }
    auto ducked_audio = open_audio;
    open.process(open_audio, 1U);
    ducked.process(ducked_audio, 1U);
    double difference = 0.0;
    for (std::size_t i = 0U; i < frames; ++i) {
        difference += std::abs(static_cast<double>(open_audio[i] -
                                                   ducked_audio[i]));
    }
    require(difference > 0.1,
            "duck amount changes the wet feedback during strong input");

    const double open_tail = energy(open_audio, 1U, 12000U, frames);
    const double ducked_tail = energy(ducked_audio, 1U, 12000U, frames);
    require(ducked_tail < open_tail,
            "ducked feedback leaves less late energy after the input stops");
}

void test_motion_rate_and_low_frequency_decay_controls() {
    DynamicBloomParameters static_parameters;
    static_parameters.decay_seconds = 5.0F;
    static_parameters.predelay_ms = 0.0F;
    static_parameters.duck_amount = 0.0F;
    static_parameters.mix = 1.0F;
    static_parameters.mot_rate_hz = 0.0F;
    const auto static_motion = render_impulse(static_parameters);
    auto moving_parameters = static_parameters;
    moving_parameters.mot_rate_hz =
        DynamicBloomReverb::kMaximumMotionRateHz;
    const auto moving = render_impulse(moving_parameters);
    double motion_difference = 0.0;
    for (std::size_t frame = 0U; frame < static_motion.size(); ++frame) {
        motion_difference += std::abs(static_cast<double>(
            static_motion[frame] - moving[frame]));
    }
    const double static_tail_energy =
        energy(static_motion, 1U, 6000U, static_motion.size());
    const double moving_tail_energy =
        energy(moving, 1U, 6000U, moving.size());
    require(motion_difference > 0.0001 && static_tail_energy > 0.0 &&
                moving_tail_energy > 0.0 &&
                std::abs(moving_tail_energy - static_tail_energy) >
                    static_tail_energy * 0.0001,
            "Mot Rate changes the measured late feedback envelope");

    DynamicBloomParameters low_gain_parameters;
    low_gain_parameters.decay_seconds = 0.8F;
    low_gain_parameters.low_freq_hz = 500.0F;
    low_gain_parameters.low_gain_db = -12.0F;
    const auto faster_low_decay = render_burst_tone(110.0F,
                                                     low_gain_parameters);
    low_gain_parameters.low_gain_db = 12.0F;
    const auto slower_low_decay = render_burst_tone(110.0F,
                                                    low_gain_parameters);
    const double faster_tail = energy(faster_low_decay, 1U, 48000U,
                                      faster_low_decay.size());
    const double slower_tail = energy(slower_low_decay, 1U, 48000U,
                                      slower_low_decay.size());
    require(slower_tail > faster_tail * 1.5,
            "positive Low Gain extends low-frequency feedback decay");
}

void test_low_and_high_cut_wet_filters_and_safe_pairing() {
    DynamicBloomParameters unfiltered_parameters;
    const auto low_open = render_continuous_tone(100.0F,
                                                 unfiltered_parameters);
    unfiltered_parameters.low_cut_hz = 1000.0F;
    const auto low_cut = render_continuous_tone(100.0F,
                                               unfiltered_parameters);
    const double low_open_energy = energy(low_open, 1U, 8000U,
                                          low_open.size());
    const double low_cut_energy = energy(low_cut, 1U, 8000U,
                                         low_cut.size());
    require(low_open_energy > 0.0 && low_cut_energy < low_open_energy * 0.1,
            "Low Cut attenuates bass in the wet output");

    DynamicBloomParameters high_open_parameters;
    const auto high_open = render_continuous_tone(5000.0F,
                                                  high_open_parameters);
    high_open_parameters.high_cut_hz = 500.0F;
    const auto high_cut = render_continuous_tone(5000.0F,
                                                 high_open_parameters);
    const double high_open_energy = energy(high_open, 1U, 8000U,
                                           high_open.size());
    const double high_cut_energy = energy(high_cut, 1U, 8000U,
                                          high_cut.size());
    require(high_open_energy > 0.0 &&
                high_cut_energy < high_open_energy * 0.1,
            "High Cut attenuates treble in the wet output");

    DynamicBloomReverb effect(kSampleRate, 1U);
    auto valid = effect.parameters();
    valid.low_cut_hz = 120.0F;
    valid.high_cut_hz = 1800.0F;
    effect.configure(valid);
    auto crossed = effect.parameters();
    crossed.low_cut_hz = 3000.0F;
    crossed.high_cut_hz = 1000.0F;
    effect.configure(crossed);
    require(effect.parameters().low_cut_hz == 120.0F &&
                effect.parameters().high_cut_hz == 1800.0F,
            "crossed wet cutoff frequencies retain the prior valid passband");
}

void test_level_and_trails_controls() {
    DynamicBloomParameters unity_parameters;
    unity_parameters.mix = 0.0F;
    unity_parameters.level_db = 0.0F;
    DynamicBloomReverb unity(kSampleRate, 1U, unity_parameters);
    DynamicBloomParameters raised_parameters = unity_parameters;
    raised_parameters.level_db = 12.0F;
    DynamicBloomReverb raised(kSampleRate, 1U, raised_parameters);
    std::array<float, 1U> unity_audio{0.25F};
    std::array<float, 1U> raised_audio{0.25F};
    unity.process(unity_audio, 1U);
    raised.process(raised_audio, 1U);
    require(std::abs(raised_audio[0] / unity_audio[0] - 3.9810717F) <
                0.0001F,
            "Level applies its project-authored dB range to the block output");

    DynamicBloomParameters trails_parameters;
    trails_parameters.predelay_ms = 0.0F;
    trails_parameters.mix = 1.0F;
    trails_parameters.trails = false;
    DynamicBloomReverb no_trails(kSampleRate, 1U, trails_parameters);
    std::array<float, 6000U> impulse{};
    impulse[0] = 0.5F;
    no_trails.process(impulse, 1U);
    std::array<float, 32U> bypass{};
    bypass.fill(0.125F);
    const auto dry = bypass;
    no_trails.process_bypassed(bypass, 1U);
    require(bypass == dry,
            "Trails Off mutes the stored tail and preserves bypassed dry input");
}

void test_bypass_trails_reset_stereo_and_invalid_input() {
    DynamicBloomParameters parameters;
    parameters.predelay_ms = 0.0F;
    parameters.mix = 1.0F;
    parameters.trails = true;
    DynamicBloomReverb stereo(kSampleRate, 2U, parameters);
    std::vector<float> left_only(6000U * 2U, 0.0F);
    left_only[0] = 0.5F;
    stereo.process(left_only, 2U);
    for (std::size_t frame = 0U; frame < 6000U; ++frame) {
        require(left_only[frame * 2U + 1U] == 0.0F,
                "independent stereo channels do not cross-feed");
    }
    require(std::any_of(left_only.begin(), left_only.end(),
                        [](float sample) { return sample != 0.0F; }),
            "an impulse produces a wet response");

    // At this point the delay-line heads may be between sparse echo taps.
    // Observe enough frames to catch the next stored tail arrival.
    std::array<float, 4096U> bypass{};
    bypass.fill(0.125F);
    const auto dry = bypass;
    stereo.process_bypassed(bypass, 2U);
    require(bypass != dry,
            "Trails On adds the stored tail to dry bypass audio");

    stereo.reset();
    std::array<float, 128U> silence{};
    stereo.process(silence, 2U);
    require(std::all_of(silence.begin(), silence.end(),
                        [](float sample) { return sample == 0.0F; }),
            "reset clears reverb, predelay, bloom, and duck state");

    std::array<float, 8U> invalid{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(),
        std::numeric_limits<float>::max(), -std::numeric_limits<float>::max(),
        0.5F, -0.5F, 0.0F};
    stereo.process(invalid, 2U);
    require(std::all_of(invalid.begin(), invalid.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "non-finite and extreme samples do not create non-finite output");

    const auto before = invalid;
    stereo.process(invalid, 1U);
    require(invalid == before,
            "channel mismatch leaves caller audio untouched");
}


void test_infinite_decay_is_state_bounded_at_maximum_input() {
    DynamicBloomParameters parameters;
    parameters.decay_seconds = DynamicBloomReverb::kMaximumDecaySeconds;
    parameters.infinite_decay = true;
    parameters.rise_time = tabletfx::effects::DynamicBloomRiseTime::Long;
    parameters.duck_amount = 0.0F;
    parameters.predelay_ms = 0.0F;
    parameters.diffusion = 1.0F;
    parameters.mot_rate_hz =
        DynamicBloomReverb::kMaximumMotionRateHz;
    parameters.low_freq_hz = DynamicBloomReverb::kMinimumLowFrequencyHz;
    parameters.low_gain_db = DynamicBloomReverb::kMaximumLowGainDb;
    parameters.low_cut_hz = DynamicBloomReverb::kMinimumCutHz;
    parameters.high_cut_hz = DynamicBloomReverb::kMaximumCutHz;
    parameters.mix = 1.0F;
    parameters.level_db = 0.0F;
    DynamicBloomReverb effect(kSampleRate, 1U, parameters);

    std::vector<float> audio(120000U);
    for (std::size_t frame = 0U; frame < audio.size(); ++frame) {
        audio[frame] = (frame & 1U) == 0U
                           ? DynamicBloomReverb::kMaximumInputMagnitude
                           : -DynamicBloomReverb::kMaximumInputMagnitude;
    }
    effect.process(audio, 1U);
    require(std::all_of(audio.begin(), audio.end(), [](float sample) {
                return std::isfinite(sample) &&
                       std::abs(sample) <=
                           DynamicBloomReverb::kMaximumFeedbackState;
            }),
            "unity feedback and maximum input remain within the hard state bound");
}

void test_parameter_clamps_invalid_controls_and_no_process_allocations() {
    DynamicBloomReverb effect(kSampleRate, 2U);
    auto invalid = effect.parameters();
    invalid.decay_seconds = std::numeric_limits<float>::quiet_NaN();
    invalid.rise_time = static_cast<tabletfx::effects::DynamicBloomRiseTime>(255U);
    invalid.duck_amount = std::numeric_limits<float>::quiet_NaN();
    invalid.duck_threshold_db = std::numeric_limits<float>::infinity();
    invalid.damping_hz = std::numeric_limits<float>::quiet_NaN();
    invalid.mot_rate_hz = std::numeric_limits<float>::quiet_NaN();
    invalid.low_freq_hz = std::numeric_limits<float>::infinity();
    invalid.low_gain_db = std::numeric_limits<float>::quiet_NaN();
    invalid.low_cut_hz = std::numeric_limits<float>::infinity();
    invalid.high_cut_hz = std::numeric_limits<float>::quiet_NaN();
    effect.configure(invalid);
    const auto safe = effect.parameters();
    require(safe.decay_seconds == 2.4F && !safe.infinite_decay &&
                safe.rise_time == tabletfx::effects::DynamicBloomRiseTime::Medium &&
                safe.duck_amount == 0.65F &&
                safe.duck_threshold_db == -24.0F &&
                safe.damping_hz == 8000.0F &&
                safe.mot_rate_hz == 0.35F &&
                safe.low_freq_hz == 250.0F &&
                safe.low_gain_db == 0.0F &&
                safe.low_cut_hz == 0.0F &&
                safe.high_cut_hz == 0.0F,
            "non-finite controls keep the previous safe values");

    std::array<float, 256U> callback{};
    callback.fill(0.05F);
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (int i = 0; i < 64; ++i) {
        effect.process(callback, 2U);
    }
    effect.process_bypassed(callback, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "audio and bypass processing perform no heap allocations");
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
    test_project_defaults_bounds_and_preallocated_memory();
    test_immediate_dry_path_and_predelay_only_affects_wet();
    test_bloom_rises_in_feedback_path();
    test_ducking_reduces_feedback_while_input_is_strong();
    test_motion_rate_and_low_frequency_decay_controls();
    test_low_and_high_cut_wet_filters_and_safe_pairing();
    test_level_and_trails_controls();
    test_bypass_trails_reset_stereo_and_invalid_input();
    test_infinite_decay_is_state_bounded_at_maximum_input();
    test_parameter_clamps_invalid_controls_and_no_process_allocations();
}
