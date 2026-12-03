#include "tabletfx/effects/feedbacker.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <new>
#include <stdexcept>
#include <span>
#include <utility>
#include <vector>

namespace {
std::atomic<std::size_t> g_allocation_count{0U};
}

void* operator new(const std::size_t size) {
    g_allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void* operator new[](const std::size_t size) {
    return ::operator new(size);
}

void operator delete(void* memory) noexcept {
    std::free(memory);
}

void operator delete(void* memory, const std::size_t) noexcept {
    std::free(memory);
}

void operator delete[](void* memory) noexcept {
    std::free(memory);
}

void operator delete[](void* memory, const std::size_t) noexcept {
    std::free(memory);
}

namespace {

constexpr float kSampleRate = 48000.0F;
constexpr double kPi = 3.14159265358979323846;

void require_finite(const std::vector<float>& audio) {
    assert(std::all_of(audio.begin(), audio.end(), [](const float sample) {
        return std::isfinite(sample);
    }));
}

void fill_sine(std::span<float> audio, const double frequency_hz,
               const double amplitude, const double starting_phase = 0.0,
               const std::size_t channel_count = 1U,
               const std::size_t starting_frame = 0U) {
    const std::size_t frames = audio.size() / channel_count;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const double phase = starting_phase +
            2.0 * kPi * frequency_hz *
                static_cast<double>(starting_frame + frame) /
                static_cast<double>(kSampleRate);
        const float sample = static_cast<float>(amplitude * std::sin(phase));
        for (std::size_t channel = 0U; channel < channel_count; ++channel) {
            audio[frame * channel_count + channel] = sample;
        }
    }
}

double estimate_frequency(const std::vector<float>& audio,
                          const std::size_t first_frame,
                          const std::size_t last_frame,
                          const std::size_t channel_count = 1U) {
    assert(last_frame > first_frame + 1U);
    std::vector<std::size_t> crossings;
    crossings.reserve((last_frame - first_frame) / 100U + 2U);
    float previous = audio[first_frame * channel_count];
    for (std::size_t frame = first_frame + 1U; frame < last_frame; ++frame) {
        const float current = audio[frame * channel_count];
        if (previous <= 0.0F && current > 0.0F) crossings.push_back(frame);
        previous = current;
    }
    assert(crossings.size() >= 3U);
    const std::size_t first = crossings.front();
    const std::size_t last = crossings.back();
    const double mean_period = static_cast<double>(last - first) /
        static_cast<double>(crossings.size() - 1U);
    return static_cast<double>(kSampleRate) / mean_period;
}

struct RenderedFeedback {
    std::vector<float> audio;
    std::size_t pitch_response_samples = 0U;
    std::size_t tone_onset_samples = 0U;
};

RenderedFeedback render_feedback(const tabletfx::effects::FeedbackerType type,
                                  const double input_hz = 220.0,
                                  const float attack_ms = 0.0F) {
    using namespace tabletfx::effects;
    constexpr std::size_t frames = 24000U;
    std::vector<float> audio(frames, 0.0F);
    fill_sine(audio, input_hz, 0.25);
    FeedbackerParameters parameters;
    parameters.type = type;
    parameters.feedback_gain = 0.5F;
    parameters.attack_ms = attack_ms;
    parameters.release_ms = 1000.0F;
    parameters.dry_kill = FeedbackerDryKill::On;
    parameters.dry_level = 0.0F;
    parameters.silence_threshold_db = -72.0F;
    parameters.onset_threshold_db = -50.0F;
    parameters.offset_threshold_db = 30.0F;
    Feedbacker effect(kSampleRate, 1U, parameters);
    effect.process(audio, 1U);
    require_finite(audio);
    const auto onset = std::find_if(audio.begin(), audio.end(), [](float sample) {
        return std::abs(sample) >= 0.05F;
    });
    const std::size_t onset_samples = onset == audio.end()
        ? audio.size() : static_cast<std::size_t>(onset - audio.begin());
    return {std::move(audio), effect.last_pitch_response_samples(), onset_samples};
}

void test_defaults_bounds_and_input_validation() {
    using namespace tabletfx::effects;
    Feedbacker effect;
    assert(effect.id() == "feedbacker");
    assert(effect.parameters().type == FeedbackerType::Unison);
    assert(effect.parameters().feedback_gain == 0.18F);
    assert(effect.parameters().attack_ms == 35.0F);
    assert(effect.parameters().release_ms == 750.0F);
    assert(effect.fixed_latency_samples() == 0U);
    assert(effect.memory_bytes() == sizeof(effect));

    auto parameters = effect.parameters();
    parameters.feedback_gain = 2.0F;
    parameters.attack_ms = -10.0F;
    parameters.release_ms = 9000.0F;
    parameters.dry_level = std::numeric_limits<float>::quiet_NaN();
    parameters.silence_threshold_db = -120.0F;
    parameters.onset_threshold_db = 20.0F;
    parameters.offset_threshold_db = -2.0F;
    parameters.type = static_cast<FeedbackerType>(255U);
    parameters.dry_kill = static_cast<FeedbackerDryKill>(255U);
    effect.configure(parameters);
    assert(effect.parameters().type == FeedbackerType::Unison);
    assert(effect.parameters().dry_kill == FeedbackerDryKill::Off);
    assert(effect.parameters().feedback_gain == 1.0F);
    assert(effect.parameters().attack_ms == 0.0F);
    assert(effect.parameters().release_ms == 5000.0F);
    assert(effect.parameters().dry_level == 0.85F);
    assert(effect.parameters().silence_threshold_db == -90.0F);
    assert(effect.parameters().onset_threshold_db == -6.0F);
    assert(effect.parameters().offset_threshold_db == 0.0F);

    bool rejected_channels = false;
    try {
        Feedbacker unsupported(kSampleRate, 3U);
    } catch (const std::invalid_argument&) {
        rejected_channels = true;
    }
    assert(rejected_channels);

    bool rejected_sample_rate = false;
    try {
        Feedbacker unsupported(7999.0F, 1U);
    } catch (const std::invalid_argument&) {
        rejected_sample_rate = true;
    }
    assert(rejected_sample_rate);
}

void test_dry_path_has_zero_fixed_latency() {
    using namespace tabletfx::effects;
    FeedbackerParameters parameters;
    parameters.feedback_gain = 0.0F;
    parameters.dry_level = 1.0F;
    Feedbacker effect(kSampleRate, 1U, parameters);
    std::array<float, 32U> impulse{};
    impulse[0] = 0.5F;
    effect.process(impulse, 1U);
    assert(effect.fixed_dry_path_latency_samples() == 0U);
    assert(impulse[0] == 0.5F);
    assert(std::all_of(impulse.begin() + 1, impulse.end(), [](float sample) {
        return sample == 0.0F;
    }));
}

void test_pitch_response_by_guitar_register() {
    struct NoteCase {
        const char* name;
        double frequency_hz;
    };
    constexpr std::array notes{
        NoteCase{"low E", 82.4069},
        NoteCase{"A", 110.0},
        NoteCase{"mid", 220.0},
        NoteCase{"high E", 329.6276},
    };
    for (const NoteCase& note : notes) {
        const RenderedFeedback rendered = render_feedback(
            tabletfx::effects::FeedbackerType::Unison, note.frequency_hz, 35.0F);
        const double one_period_samples =
            static_cast<double>(kSampleRate) / note.frequency_hz;
        assert(rendered.pitch_response_samples > 0U);
        assert(static_cast<double>(rendered.pitch_response_samples) <
               1.8 * one_period_samples);
        const double total_response_bound =
            1.8 * one_period_samples + 35.0 * kSampleRate / 1000.0;
        assert(static_cast<double>(rendered.tone_onset_samples) <
               total_response_bound);
        assert(rendered.tone_onset_samples > rendered.pitch_response_samples);
        const double generated_hz = estimate_frequency(
            rendered.audio, 6000U, 23000U);
        assert(std::abs(generated_hz - note.frequency_hz) <
               std::max(4.0, note.frequency_hz * 0.025));
    }
}

void test_unison_pitch_tracking_is_low_latency() {
    const RenderedFeedback rendered = render_feedback(
        tabletfx::effects::FeedbackerType::Unison);
    assert(rendered.pitch_response_samples > 0U);
    assert(rendered.pitch_response_samples < 600U);
    const double frequency = estimate_frequency(rendered.audio, 6000U, 23000U);
    assert(std::abs(frequency - 220.0) < 4.0);
}

void test_fixed_intervals_and_descending_modes() {
    using tabletfx::effects::FeedbackerType;
    struct Case {
        FeedbackerType type;
        double expected_hz;
    };
    constexpr std::array cases{
        Case{FeedbackerType::OctaveDown, 110.0},
        Case{FeedbackerType::OctaveUp, 440.0},
        Case{FeedbackerType::OctaveAndFifth, 660.0},
        Case{FeedbackerType::TwoOctavesAndSeventh,
             220.0 * std::exp2(35.0 / 12.0)},
        Case{FeedbackerType::MidToLow, 440.0},
        Case{FeedbackerType::HighToLow, 1100.0},
    };
    for (const Case& item : cases) {
        const RenderedFeedback rendered = render_feedback(item.type);
        const double frequency = estimate_frequency(
            rendered.audio, 6000U, 23000U);
        assert(std::abs(frequency - item.expected_hz) < 12.0);
    }
}

void test_random_onset_is_repeatable_and_random_trigger_reselects() {
    using namespace tabletfx::effects;
    const RenderedFeedback first = render_feedback(
        FeedbackerType::RandomOnset);
    const RenderedFeedback second = render_feedback(
        FeedbackerType::RandomOnset);
    assert(first.audio == second.audio);

    constexpr std::size_t first_frames = 12000U;
    constexpr std::size_t second_frames = 12000U;
    std::vector<float> audio(first_frames + second_frames, 0.0F);
    fill_sine(audio, 220.0, 0.25);
    FeedbackerParameters parameters;
    parameters.type = FeedbackerType::RandomTrigger;
    parameters.feedback_gain = 0.5F;
    parameters.attack_ms = 0.0F;
    parameters.release_ms = 1000.0F;
    parameters.dry_kill = FeedbackerDryKill::On;
    parameters.silence_threshold_db = -72.0F;
    parameters.onset_threshold_db = -50.0F;
    parameters.offset_threshold_db = 30.0F;
    Feedbacker effect(kSampleRate, 1U, parameters);
    effect.process(std::span<float>(audio).first(first_frames), 1U);
    const double before = estimate_frequency(audio, 5000U, 11000U);
    effect.retrigger();
    effect.process(std::span<float>(audio).subspan(first_frames), 1U);
    require_finite(audio);
    const double after = estimate_frequency(audio, 17000U, 23000U);
    assert(std::abs(after - before) > 25.0);
}

void test_dry_kill_and_bypass_trails() {
    using namespace tabletfx::effects;
    constexpr std::size_t frames = 12000U;
    std::vector<float> audio(frames, 0.0F);
    fill_sine(audio, 220.0, 0.25);
    FeedbackerParameters parameters;
    parameters.feedback_gain = 0.0F;
    parameters.dry_kill = FeedbackerDryKill::On;
    Feedbacker dry_kill(kSampleRate, 1U, parameters);
    dry_kill.process(audio, 1U);
    assert(std::all_of(audio.begin(), audio.end(), [](float sample) {
        return sample == 0.0F;
    }));

    parameters.feedback_gain = 0.4F;
    parameters.dry_kill = FeedbackerDryKill::Always;
    parameters.trails_on_bypass = true;
    parameters.attack_ms = 0.0F;
    parameters.release_ms = 500.0F;
    parameters.silence_threshold_db = -72.0F;
    parameters.onset_threshold_db = -50.0F;
    parameters.offset_threshold_db = 36.0F;
    std::vector<float> held(frames, 0.0F);
    fill_sine(held, 220.0, 0.25);
    Feedbacker trails(kSampleRate, 1U, parameters);
    trails.process(held, 1U);
    assert(std::any_of(held.end() - 256, held.end(), [](float sample) {
        return std::abs(sample) > 1.0e-5F;
    }));

    std::array<float, 8192U> bypass{};
    bypass.fill(0.25F);
    trails.process_bypassed(bypass, 1U);
    assert(std::any_of(bypass.begin(), bypass.begin() + 256,
                       [](float sample) { return std::abs(sample) > 1.0e-5F; }));
    const float early_peak = *std::max_element(
        bypass.begin(), bypass.begin() + 1024,
        [](float left, float right) { return std::abs(left) < std::abs(right); });
    const float late_peak = *std::max_element(
        bypass.end() - 1024, bypass.end(),
        [](float left, float right) { return std::abs(left) < std::abs(right); });
    assert(std::abs(late_peak) < std::abs(early_peak));

    parameters.trails_on_bypass = false;
    Feedbacker no_trails(kSampleRate, 1U, parameters);
    std::vector<float> active(frames, 0.0F);
    fill_sine(active, 220.0, 0.25);
    no_trails.process(active, 1U);
    std::array<float, 256U> stopped{};
    no_trails.process_bypassed(stopped, 1U);
    assert(std::all_of(stopped.begin(), stopped.end(), [](float sample) {
        return sample == 0.0F;
    }));
}

void test_stereo_linking_reset_and_safety_ceiling() {
    using namespace tabletfx::effects;
    constexpr std::size_t frames = 12000U;
    std::vector<float> stereo(frames * 2U, 0.0F);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float sample = static_cast<float>(0.25 * std::sin(
            2.0 * kPi * 220.0 * static_cast<double>(frame) / kSampleRate));
        stereo[frame * 2U] = sample;
        stereo[frame * 2U + 1U] = sample;
    }
    FeedbackerParameters parameters;
    parameters.feedback_gain = 1.0F;
    parameters.dry_level = 1.0F;
    parameters.silence_threshold_db = -72.0F;
    parameters.onset_threshold_db = -50.0F;
    parameters.offset_threshold_db = 36.0F;
    Feedbacker effect(kSampleRate, 2U, parameters);
    effect.process(stereo, 2U);
    require_finite(stereo);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        assert(std::abs(stereo[frame * 2U] - stereo[frame * 2U + 1U]) < 1.0e-6F);
    }
    assert(std::all_of(stereo.begin(), stereo.end(), [](float sample) {
        return std::abs(sample) <= 1.0F;
    }));

    std::array<float, 32U> mismatch{};
    mismatch.fill(0.25F);
    const auto before = mismatch;
    effect.process(mismatch, 1U);
    assert(mismatch == before);

    effect.reset();
    std::array<float, 4096U> silence{};
    effect.process(silence, 2U);
    assert(std::all_of(silence.begin(), silence.end(), [](float sample) {
        return sample == 0.0F;
    }));
}

void test_malformed_and_near_silent_input_is_safe() {
    using namespace tabletfx::effects;
    FeedbackerParameters parameters;
    parameters.feedback_gain = 0.8F;
    parameters.dry_kill = FeedbackerDryKill::On;
    Feedbacker effect(kSampleRate, 1U, parameters);
    std::array<float, 256U> malformed{};
    malformed.fill(1.0e30F);
    malformed[3] = std::numeric_limits<float>::quiet_NaN();
    malformed[9] = std::numeric_limits<float>::infinity();
    malformed[13] = -std::numeric_limits<float>::infinity();
    effect.process(malformed, 1U);
    assert(std::all_of(malformed.begin(), malformed.end(), [](float sample) {
        return std::isfinite(sample) && std::abs(sample) <= 1.0F;
    }));

    effect.reset();
    std::array<float, 4096U> near_silence{};
    near_silence.fill(1.0e-7F);
    effect.process(near_silence, 1U);
    assert(std::all_of(near_silence.begin(), near_silence.end(), [](float sample) {
        return sample == 0.0F;
    }));
}

void test_oscillator_phase_is_continuous_across_mode_change() {
    using namespace tabletfx::effects;
    constexpr std::size_t first_frames = 4096U;
    constexpr std::size_t second_frames = 512U;
    FeedbackerParameters parameters;
    parameters.type = FeedbackerType::Unison;
    parameters.feedback_gain = 0.45F;
    parameters.attack_ms = 0.0F;
    parameters.release_ms = 1000.0F;
    parameters.dry_kill = FeedbackerDryKill::On;
    parameters.silence_threshold_db = -72.0F;
    parameters.onset_threshold_db = -50.0F;
    parameters.offset_threshold_db = 36.0F;
    Feedbacker effect(kSampleRate, 1U, parameters);
    std::vector<float> first(first_frames, 0.0F);
    fill_sine(first, 220.0, 0.25);
    effect.process(first, 1U);

    std::array<float, second_frames> second{};
    fill_sine(second, 220.0, 0.25, 0.0, 1U, first_frames);
    parameters.type = FeedbackerType::OctaveUp;
    effect.configure(parameters);
    effect.process(second, 1U);
    const float transition = std::abs(second.front() - first.back());
    assert(transition < 0.10F);
    assert(std::all_of(second.begin(), second.end(), [](float sample) {
        return std::isfinite(sample);
    }));
}

void test_processing_does_not_allocate() {
    using namespace tabletfx::effects;
    FeedbackerParameters parameters;
    parameters.dry_kill = FeedbackerDryKill::On;
    Feedbacker effect(kSampleRate, 2U, parameters);
    std::array<float, 256U> block{};
    fill_sine(block, 220.0, 0.2, 0.0, 2U);
    const std::size_t before = g_allocation_count.load(std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 128U; ++callback) {
        effect.process(block, 2U);
    }
    const std::size_t after = g_allocation_count.load(std::memory_order_relaxed);
    assert(after == before);
}

} // namespace

int main() {
    test_defaults_bounds_and_input_validation();
    test_dry_path_has_zero_fixed_latency();
    test_pitch_response_by_guitar_register();
    test_unison_pitch_tracking_is_low_latency();
    test_fixed_intervals_and_descending_modes();
    test_random_onset_is_repeatable_and_random_trigger_reselects();
    test_dry_kill_and_bypass_trails();
    test_stereo_linking_reset_and_safety_ceiling();
    test_malformed_and_near_silent_input_is_safe();
    test_oscillator_phase_is_continuous_across_mode_change();
    test_processing_does_not_allocate();
}
