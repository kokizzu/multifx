#include "tabletfx/effects/nonlinear_reverb.hpp"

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
#include <vector>

namespace {

using namespace tabletfx::effects;

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0};
constexpr float kSampleRate = 48000.0F;

void require(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "Nonlinear Reverb test failed: %s\n", message);
        std::abort();
    }
}

float max_difference(std::span<const float> left,
                     std::span<const float> right) {
    require(left.size() == right.size(), "comparison buffers have equal size");
    float result = 0.0F;
    for (std::size_t i = 0; i < left.size(); ++i) {
        result = std::max(result, std::abs(left[i] - right[i]));
    }
    return result;
}

std::vector<float> render_impulse(
    tabletfx::effects::NonlinearReverbShape shape,
    std::size_t frames = 9600U) {
    tabletfx::effects::NonlinearReverbParameters parameters;
    parameters.decay_seconds = 0.20F;
    parameters.predelay_ms = 0.0F;
    parameters.shape = shape;
    parameters.late_dry = 0.0F;
    parameters.mix = 1.0F;
    parameters.level_db = 0.0F;
    parameters.diffusion = 0.0F;
    parameters.low_cut_hz = 20.0F;
    parameters.high_cut_hz = 20000.0F;
    parameters.mod = 0.0F;
    parameters.spread = 1.0F;

    tabletfx::effects::NonlinearReverb effect(kSampleRate, 1U, parameters);
    std::vector<float> audio(frames, 0.0F);
    audio[0] = 0.5F;
    effect.process(audio, 1U);
    return audio;
}

void test_defaults_bounds_memory_and_zero_dry_latency() {
    using namespace tabletfx;
    NonlinearReverb effect(kSampleRate, 2U);
    const auto defaults = effect.parameters();
    require(effect.id() == "nonlinear-reverb", "stable effect id");
    require(effect.fixed_latency_samples() == 0U,
            "dry signal has no fixed algorithmic latency");
    require(defaults.shape == NonlinearReverbShape::Gaussian,
            "project-authored default shape");
    require(effect.memory_bytes() > sizeof(effect), "bounded history is counted");
    require(effect.memory_bytes() < 4U * 1024U * 1024U,
            "48 kHz stereo history stays within the documented project bound");
    std::array<float, 8U> immediate{};
    immediate[0] = 0.25F;
    effect.process(immediate, 2U);
    require(std::abs(immediate[0]) > 0.1F,
            "the dry component is audible on the input frame");

    auto extreme = defaults;
    extreme.decay_seconds = 10.0F;
    extreme.predelay_ms = 900.0F;
    extreme.late_dry = -1.0F;
    extreme.mix = 2.0F;
    extreme.level_db = 80.0F;
    extreme.diffusion = -1.0F;
    extreme.low_cut_hz = -20.0F;
    extreme.high_cut_hz = 100000.0F;
    extreme.mod = 2.0F;
    extreme.rate_hz = 0.0F;
    extreme.spread = 2.0F;
    effect.configure(extreme);
    const auto bounded = effect.parameters();
    require(bounded.decay_seconds == 2.0F && bounded.predelay_ms == 250.0F &&
                bounded.late_dry == 0.0F && bounded.mix == 1.0F &&
                bounded.level_db == 12.0F && bounded.diffusion == 0.0F &&
                bounded.low_cut_hz == 20.0F &&
                bounded.high_cut_hz == 20000.0F && bounded.mod == 1.0F &&
                bounded.rate_hz == 0.05F && bounded.spread == 1.0F,
            "project-authored controls clamp to documented implementation bounds");
    require(effect.memory_bytes() < 4U * 1024U * 1024U,
            "maximum configuration reuses bounded storage");
    NonlinearReverb highest_rate(192000.0F, 2U);
    require(highest_rate.memory_bytes() < 4U * 1024U * 1024U,
            "worst supported sample rate stays within fixed memory bounds");

    auto invalid = bounded;
    invalid.decay_seconds = std::numeric_limits<float>::quiet_NaN();
    invalid.predelay_ms = std::numeric_limits<float>::infinity();
    invalid.shape = static_cast<NonlinearReverbShape>(255U);
    effect.configure(invalid);
    require(effect.parameters().decay_seconds == bounded.decay_seconds &&
                effect.parameters().predelay_ms == bounded.predelay_ms &&
                effect.parameters().shape == bounded.shape,
            "invalid values fall back to prior safe settings");
}

void test_all_eight_shapes_change_the_tail_envelope() {
    using tabletfx::effects::NonlinearReverbShape;
    const auto linear = render_impulse(NonlinearReverbShape::Linear);
    const auto logarithmic = render_impulse(NonlinearReverbShape::Log);
    const auto inverse_log = render_impulse(NonlinearReverbShape::InverseLog);
    const auto gaussian = render_impulse(NonlinearReverbShape::Gaussian);
    const auto inverse_gaussian = render_impulse(NonlinearReverbShape::InverseGaussian);
    const auto triangle = render_impulse(NonlinearReverbShape::Triangle);
    const auto inverse_triangle = render_impulse(NonlinearReverbShape::InverseTriangle);
    const auto full = render_impulse(NonlinearReverbShape::Full);

    require(max_difference(linear, full) > 1.0e-6F,
            "Linear and Full tail profiles differ");
    require(max_difference(logarithmic, inverse_log) > 1.0e-6F,
            "Log and Inverse Log tail profiles differ");
    require(max_difference(gaussian, inverse_gaussian) > 1.0e-6F,
            "Gauss and Inverse Gauss tail profiles differ");
    require(max_difference(triangle, inverse_triangle) > 1.0e-6F,
            "Triangle and Inverse Triangle project interpretations differ");
    const std::array<const std::vector<float>*, 8U> responses{
        &linear, &logarithmic, &inverse_log, &gaussian, &inverse_gaussian,
        &triangle, &inverse_triangle, &full};
    for (std::size_t left = 0U; left < responses.size(); ++left) {
        for (std::size_t right = left + 1U; right < responses.size(); ++right) {
            require(max_difference(*responses[left], *responses[right]) > 1.0e-6F,
                    "each documented shape has a distinct project response");
        }
    }

    const auto energy = [](std::span<const float> samples,
                           std::size_t begin, std::size_t end) {
        double result = 0.0;
        for (std::size_t i = begin; i < end; ++i) {
            result += static_cast<double>(samples[i]) * samples[i];
        }
        return result;
    };
    const std::size_t quarter = linear.size() / 4U;
    const double linear_early = energy(linear, 0U, quarter);
    const double linear_late = energy(linear, 3U * quarter, linear.size());
    if (linear_early >= linear_late) {
        std::fprintf(stderr, "Linear envelope energy early=%.12g late=%.12g\n",
                     linear_early, linear_late);
    }
    require(linear_early < linear_late,
            "Linear reverse shape rises toward the tail end");
    require(energy(gaussian, quarter, 3U * quarter) >
                energy(gaussian, 0U, quarter) * 1.5,
            "Gaussian shape concentrates energy in the middle");
    for (const auto* response : {&linear, &logarithmic, &inverse_log,
                                 &gaussian, &inverse_gaussian, &triangle,
                                 &inverse_triangle, &full}) {
        require(std::all_of(response->begin(), response->end(),
                            [](float sample) { return std::isfinite(sample); }),
                "every shape produces finite samples");
    }
}

void test_bypass_trails_and_stereo_spread_diffusion() {
    using namespace tabletfx::effects;
    NonlinearReverbParameters parameters;
    parameters.decay_seconds = 0.15F;
    parameters.predelay_ms = 0.0F;
    parameters.shape = NonlinearReverbShape::Full;
    parameters.late_dry = 0.0F;
    parameters.mix = 1.0F;
    parameters.diffusion = 0.0F;
    parameters.low_cut_hz = 20.0F;
    parameters.high_cut_hz = 20000.0F;
    parameters.mod = 0.0F;
    parameters.trails = true;
    parameters.spread = 0.0F;
    NonlinearReverb narrow(kSampleRate, 2U, parameters);
    std::vector<float> stereo(3000U * 2U, 0.0F);
    stereo[0] = 0.5F;
    narrow.process(stereo, 2U);
    for (std::size_t frame = 0; frame < 3000U; ++frame) {
        require(std::abs(stereo[frame * 2U] - stereo[frame * 2U + 1U]) < 1.0e-5F,
                "zero spread collapses the wet field to center");
    }

    std::array<float, 128U> bypass{};
    bypass.fill(0.1F);
    narrow.process_bypassed(bypass, 2U);
    const std::array<float, 128U> silence{};
    require(max_difference(bypass, silence) > 1.0e-3F,
            "Trails On continues the stored wet tail while passing dry");

    parameters.spread = 1.0F;
    parameters.diffusion = 0.8F;
    NonlinearReverb wide(kSampleRate, 2U, parameters);
    std::vector<float> left_only(12000U * 2U, 0.0F);
    left_only[0] = 0.5F;
    wide.process(left_only, 2U);
    double right_energy = 0.0;
    double left_energy = 0.0;
    for (std::size_t frame = 0; frame < 12000U; ++frame) {
        left_energy += static_cast<double>(left_only[frame * 2U]) *
                       left_only[frame * 2U];
        right_energy += static_cast<double>(left_only[frame * 2U + 1U]) *
                        left_only[frame * 2U + 1U];
    }
    require(left_energy > right_energy * 1.2,
            "full spread retains a distinct left/right wet image");

    parameters.trails = false;
    NonlinearReverb cut(kSampleRate, 2U, parameters);
    std::vector<float> impulse(12000U * 2U, 0.0F);
    impulse[0] = 0.5F;
    cut.process(impulse, 2U);
    std::array<float, 128U> dry{};
    dry.fill(0.125F);
    const auto before = dry;
    cut.process_bypassed(dry, 2U);
    require(dry == before, "Trails Off bypass passes dry without spillover");
}

void test_subthreshold_tail_does_not_retrigger_and_silence_rearms() {
    using namespace tabletfx::effects;
    NonlinearReverbParameters parameters;
    parameters.decay_seconds = 0.2F;
    parameters.predelay_ms = 0.0F;
    parameters.shape = NonlinearReverbShape::Linear;
    parameters.late_dry = 0.0F;
    parameters.mix = 1.0F;
    parameters.diffusion = 0.0F;
    parameters.low_cut_hz = 20.0F;
    parameters.high_cut_hz = 20000.0F;
    parameters.mod = 0.0F;
    NonlinearReverb effect(kSampleRate, 1U, parameters);

    std::array<float, 1U> onset{0.5F};
    effect.process(onset, 1U);
    require(effect.tail_age_frames() == 1U,
            "first above-threshold transient starts the shaped tail");

    std::array<float, 128U> quiet_tail{};
    quiet_tail.fill(0.004F);
    effect.process(quiet_tail, 1U);
    require(effect.tail_age_frames() == 129U,
            "sub-threshold tail input advances instead of restarting shape age");

    std::vector<float> silence(2400U, 0.0F); // 50 ms at 48 kHz
    effect.process(silence, 1U);
    std::array<float, 1U> retrigger{0.5F};
    effect.process(retrigger, 1U);
    require(effect.tail_age_frames() == 1U,
            "a new transient after 50 ms silence starts a fresh shape");
}

void test_parameters_change_wet_response_and_no_process_allocations() {
    using namespace tabletfx::effects;
    NonlinearReverbParameters base;
    base.decay_seconds = 0.15F;
    base.predelay_ms = 0.0F;
    base.shape = NonlinearReverbShape::Full;
    base.late_dry = 0.0F;
    base.mix = 1.0F;
    base.diffusion = 0.0F;
    base.low_cut_hz = 20.0F;
    base.high_cut_hz = 20000.0F;
    base.mod = 0.0F;
    std::vector<float> dry(10000U, 0.0F);
    dry[0] = 0.5F;

    auto predelayed_parameters = base;
    predelayed_parameters.predelay_ms = 40.0F;
    auto predelayed = dry;
    NonlinearReverb predelay_effect(kSampleRate, 1U, predelayed_parameters);
    predelay_effect.process(predelayed, 1U);
    require(predelayed[100U] == 0.0F,
            "predelay postpones the wet response without delaying dry input");

    auto diffused_parameters = base;
    diffused_parameters.diffusion = 0.8F;
    auto diffused = dry;
    NonlinearReverb diffuser(kSampleRate, 1U, diffused_parameters);
    diffuser.process(diffused, 1U);
    auto modulated_parameters = base;
    modulated_parameters.mod = 1.0F;
    modulated_parameters.rate_hz = 3.0F;
    auto modulated = dry;
    NonlinearReverb modulator(kSampleRate, 1U, modulated_parameters);
    modulator.process(modulated, 1U);
    require(max_difference(diffused, dry) > 1.0e-4F,
            "diffusion setting changes the reverberant response");
    require(max_difference(modulated, dry) > 1.0e-4F,
            "modulation controls change the reverberant response");

    NonlinearReverb effect(kSampleRate, 2U, base);
    std::array<float, 256U> callback{};
    callback.fill(0.05F);
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_release);
    for (int i = 0; i < 32; ++i) effect.process(callback, 2U);
    effect.process_bypassed(callback, 2U);
    count_allocations.store(false, std::memory_order_release);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "process performs no heap allocations");
}

void test_reset_is_deterministic_and_non_finite_input_is_safe() {
    using namespace tabletfx::effects;
    NonlinearReverbParameters parameters;
    parameters.decay_seconds = 0.2F;
    parameters.predelay_ms = 0.0F;
    parameters.mix = 1.0F;
    parameters.mod = 0.0F;
    NonlinearReverb effect(kSampleRate, 1U, parameters);
    std::array<float, 4096U> first{};
    first[0] = 0.5F;
    effect.process(first, 1U);
    effect.reset();
    std::array<float, 4096U> replay{};
    replay[0] = 0.5F;
    effect.process(replay, 1U);
    require(first == replay, "reset reproduces the same shaped response");

    std::array<float, 32U> invalid{};
    invalid[0] = std::numeric_limits<float>::quiet_NaN();
    invalid[1] = std::numeric_limits<float>::infinity();
    effect.process(invalid, 1U);
    require(std::all_of(invalid.begin(), invalid.end(),
                        [](float sample) { return std::isfinite(sample); }),
            "non-finite input is contained");
    const auto before = invalid;
    effect.process(invalid, 2U);
    require(invalid == before, "unsupported channel layout is left untouched");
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
    test_defaults_bounds_memory_and_zero_dry_latency();
    test_all_eight_shapes_change_the_tail_envelope();
    test_bypass_trails_and_stereo_spread_diffusion();
    test_subthreshold_tail_does_not_retrigger_and_silence_rearms();
    test_parameters_change_wet_response_and_no_process_allocations();
    test_reset_is_deterministic_and_non_finite_input_is_safe();
}
