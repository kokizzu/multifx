#include "tabletfx/effects/multiband_compressor.hpp"
#include "tabletfx/effects/multiband_compressor_profiles.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <new>
#include <numeric>
#include <span>
#include <string_view>
#include <vector>

namespace {

constexpr float kSampleRate = 48'000.0F;
constexpr std::uint16_t kChannels = 2U;
constexpr std::size_t kFrames = 128U;
constexpr std::size_t kSamples = kFrames * kChannels;
constexpr std::size_t kWarmupCallbacks = 3'000U;
constexpr std::size_t kMeasuredCallbacks = 20'000U;
constexpr double kDeadlineUs =
    static_cast<double>(kFrames) * 1'000'000.0 / kSampleRate;

bool track_process_allocations = false;
std::size_t process_allocations = 0U;

struct Profile {
    const char* name;
    tabletfx::MultibandCompressorParameters parameters;
    bool alternating_level;
    bool external_detector;
    bool bypassed = false;
    bool pre_warm_bypass_reference = false;
    bool switch_harmonic_mode = false;
    std::string_view profile_id;
};

struct PreWarmBypassState {
    float peak_maximizer_envelope = 0.0F;
    float peak_maximizer_target_gain = 1.0F;
    float peak_maximizer_gain = 1.0F;
    float peak_maximizer_disable_gain_step = 0.0F;
    std::uint32_t peak_maximizer_disable_ramp_remaining = 0U;
};

#if defined(_MSC_VER)
#define MULTIFX_BENCH_NOINLINE __declspec(noinline)
#elif defined(__GNUC__) || defined(__clang__)
#define MULTIFX_BENCH_NOINLINE __attribute__((noinline))
#else
#define MULTIFX_BENCH_NOINLINE
#endif

// Reproduce the pre-warm-up Thru/Mute bypass body so its callback cost can be
// compared under the same timer, input, compiler, and benchmark workload.
MULTIFX_BENCH_NOINLINE void process_pre_warm_bypass_reference(
    std::span<float> interleaved,
    tabletfx::MultibandBypassMode bypass_mode,
    PreWarmBypassState& state) noexcept {
    if (bypass_mode == tabletfx::MultibandBypassMode::Mute) {
        std::fill(interleaved.begin(), interleaved.end(), 0.0F);
    }
    state.peak_maximizer_envelope = 0.0F;
    state.peak_maximizer_target_gain = 1.0F;
    state.peak_maximizer_gain = 1.0F;
    state.peak_maximizer_disable_gain_step = 0.0F;
    state.peak_maximizer_disable_ramp_remaining = 0U;
}

#undef MULTIFX_BENCH_NOINLINE

double percentile(const std::vector<double>& sorted, double fraction) {
    const double rank = std::ceil(fraction * static_cast<double>(sorted.size()));
    const std::size_t index = std::clamp<std::size_t>(
        static_cast<std::size_t>(rank > 0.0 ? rank - 1.0 : 0.0),
        0U, sorted.size() - 1U);
    return sorted[index];
}

double percent_of_deadline(double microseconds) {
    return 100.0 * microseconds / kDeadlineUs;
}

std::array<float, kSamples> make_input(bool alternating_level) {
    std::array<float, kSamples> input{};
    constexpr float two_pi = 6.28318530717958647692F;
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float phase = static_cast<float>(frame) * two_pi * 110.0F /
                            kSampleRate;
        float sample = 0.20F * std::sin(phase) +
                       0.07F * std::sin(3.0F * phase);
        if (alternating_level && (frame % 64U) >= 32U) {
            sample *= 0.025F;
        }
        input[frame * kChannels] = sample;
        input[frame * kChannels + 1U] = sample * 0.91F;
    }
    return input;
}

std::array<float, kSamples> make_detector() {
    std::array<float, kSamples> detector{};
    constexpr float two_pi = 6.28318530717958647692F;
    for (std::size_t frame = 0U; frame < kFrames; ++frame) {
        const float phase = static_cast<float>(frame) * two_pi / kSampleRate;
        const float sample = 0.12F * std::sin(phase * 90.0F) +
                             0.12F * std::sin(phase * 1000.0F) +
                             0.12F * std::sin(phase * 8000.0F);
        detector[frame * kChannels] = sample;
        detector[frame * kChannels + 1U] = sample * 0.85F;
    }
    return detector;
}

bool run_profile(const Profile& profile) {
    tabletfx::MultibandCompressor effect(
        kSampleRate, kChannels, profile.parameters);
    const auto input = make_input(profile.alternating_level);
    const auto detector = make_detector();
    PreWarmBypassState pre_warm_bypass_state{};
    std::array<float, kSamples> block{};
    std::vector<double> durations;
    durations.reserve(kMeasuredCallbacks);
    std::size_t allocations = 0U;
    std::size_t deadline_misses = 0U;
    double checksum = 0.0;
    bool finite = true;
    auto current_parameters = profile.parameters;
    bool next_mode_is_dist2 = true;

    for (std::size_t callback = 0U;
         callback < kWarmupCallbacks + kMeasuredCallbacks; ++callback) {
        block = input;
        const auto start = std::chrono::steady_clock::now();
        track_process_allocations = true;
        if (profile.switch_harmonic_mode && callback >= kWarmupCallbacks &&
            (callback - kWarmupCallbacks) % 256U == 0U) {
            current_parameters.bands[1].harmonic_mode = next_mode_is_dist2
                ? tabletfx::MultibandHarmonicMode::Dist2
                : tabletfx::MultibandHarmonicMode::Dist3;
            effect.set_parameters(current_parameters);
            next_mode_is_dist2 = !next_mode_is_dist2;
        }
        if (profile.pre_warm_bypass_reference) {
            process_pre_warm_bypass_reference(
                block, profile.parameters.bypass_mode, pre_warm_bypass_state);
        } else if (profile.bypassed) {
            effect.process_bypassed(block, kChannels);
        } else if (profile.external_detector) {
            effect.process_with_detector(block, kChannels, detector, kChannels);
        } else {
            effect.process(block, kChannels);
        }
        track_process_allocations = false;
        const auto finish = std::chrono::steady_clock::now();

        for (const float sample : block) {
            finite = finite && std::isfinite(sample);
            checksum += static_cast<double>(sample);
        }
        if (callback >= kWarmupCallbacks) {
            const double elapsed =
                std::chrono::duration<double, std::micro>(finish - start).count();
            durations.push_back(elapsed);
            allocations += process_allocations;
            deadline_misses += elapsed > kDeadlineUs ? 1U : 0U;
        }
        process_allocations = 0U;
    }

    std::sort(durations.begin(), durations.end());
    const double p50 = percentile(durations, 0.50);
    const double p95 = percentile(durations, 0.95);
    const double p99 = percentile(durations, 0.99);
    const double p999 = percentile(durations, 0.999);
    const double maximum = durations.back();
    const double mean = std::accumulate(durations.begin(), durations.end(), 0.0) /
                        static_cast<double>(durations.size());

    std::cout << "profile=" << profile.name;
    if (!profile.profile_id.empty()) {
        std::cout << " profile_id=" << profile.profile_id;
    }
    std::cout
              << " sample_rate_hz=48000 block_frames=128 channels=2"
              << " warmup_callbacks=" << kWarmupCallbacks
              << " measured_callbacks=" << kMeasuredCallbacks
              << " callback_deadline_us=" << std::fixed << std::setprecision(4)
              << kDeadlineUs
              << " processor_state_bytes=" << effect.memory_bytes()
              << " mid_harmonic_mode="
              << (profile.parameters.bands[1].harmonic_mode ==
                          tabletfx::MultibandHarmonicMode::Dist2 ? "dist2" :
                  profile.parameters.bands[1].harmonic_mode ==
                          tabletfx::MultibandHarmonicMode::Dist3 ? "dist3" :
                                                                   "clean")
              << " switches_mode=" << (profile.switch_harmonic_mode ? "true" : "false")
              << " processing_mode="
              << (profile.pre_warm_bypass_reference
                      ? "pre-warm-bypass-reference"
                      : profile.bypassed ? "bypassed" : "active")
              << " detector_route="
              << (profile.external_detector ? "external-right" : "block-input")
              << " fixed_audio_path_latency_frames=0"
              << " process_allocations=" << allocations
              << " deadline_misses=" << deadline_misses
              << " mean_percent=" << percent_of_deadline(mean)
              << " p50_percent=" << percent_of_deadline(p50)
              << " p95_percent=" << percent_of_deadline(p95)
              << " p99_percent=" << percent_of_deadline(p99)
              << " p99_9_percent=" << percent_of_deadline(p999)
              << " max_percent=" << percent_of_deadline(maximum)
              << " finite_output=" << (finite ? "true" : "false")
              << " checksum=" << checksum << '\n';
    return finite && allocations == 0U;
}

bool browser_profile_values_match(
    const tabletfx::MultibandCompressorProfile& profile) {
    using tabletfx::MultibandBypassMode;
    using tabletfx::MultibandCrossoverSlope;
    using tabletfx::MultibandDetector;
    using tabletfx::multiband_compressor_profiles::browser_parameter_values;
    using tabletfx::multiband_compressor_profiles::kBrowserParameterValueCount;

    const auto values = browser_parameter_values(profile.parameters);
    if (values.size() != kBrowserParameterValueCount || values.size() != 38U) {
        return false;
    }

    const auto& parameters = profile.parameters;
    const auto as_flag = [](bool value) { return value ? 1.0F : 0.0F; };
    bool matches =
        values[0] == parameters.low_mid_crossover_hz &&
        values[1] == parameters.mid_high_crossover_hz &&
        values[2] == (parameters.crossover_slope ==
                              MultibandCrossoverSlope::TwelveDbPerOctave
                          ? 0.0F : 1.0F) &&
        values[3] == as_flag(parameters.auto_attack_release) &&
        values[28] == parameters.output_level_db &&
        values[29] == parameters.balance_percent &&
        values[30] == (parameters.bypass_mode == MultibandBypassMode::Mute
                           ? 1.0F : 0.0F) &&
        values[31] == parameters.cross_band_link &&
        values[32] == as_flag(parameters.low_band_audio_high_pass) &&
        values[33] == as_flag(parameters.peak_maximize) &&
        values[34] == parameters.mix;
    for (std::size_t band_index = 0U;
         band_index < parameters.bands.size(); ++band_index) {
        const auto& band = parameters.bands[band_index];
        const std::size_t offset = 4U + band_index * 8U;
        matches = matches &&
            values[offset + 0U] == band.threshold_db &&
            values[offset + 1U] == band.ratio &&
            values[offset + 2U] == band.knee_db &&
            values[offset + 3U] == band.attack_ms &&
            values[offset + 4U] == band.release_ms &&
            values[offset + 5U] == band.level_db &&
            values[offset + 6U] == (band.detector == MultibandDetector::Peak
                                        ? 0.0F : 1.0F) &&
            values[offset + 7U] == as_flag(band.muted) &&
            values[35U + band_index] ==
                static_cast<float>(band.harmonic_mode);
    }
    return matches;
}

bool run_shipped_profile_bank() {
    using tabletfx::multiband_compressor_profiles::profile_at;
    using tabletfx::multiband_compressor_profiles::profiles;

    constexpr std::array<std::string_view, 8U> expected_ids{
        "neutral-default", "low-anchor", "pick-clarity", "long-sustain",
        "slap-headroom", "smooth-support", "bright-attack", "parallel-density"};
    constexpr std::array<std::string_view, 8U> expected_names{
        "Neutral Default", "Low Anchor", "Pick Clarity", "Long Sustain",
        "Slap Headroom", "Smooth Support", "Bright Attack", "Parallel Density"};
    if (profiles().size() != expected_ids.size()) {
        std::cerr << "Expected exactly eight shipped MBC profiles; found "
                  << profiles().size() << '\n';
        return false;
    }

    bool all_ok = true;
    for (std::size_t index = 0U; index < expected_ids.size(); ++index) {
        const auto profile = profile_at(index);
        if (!profile.has_value() || profile->id != expected_ids[index] ||
            profile->name != expected_names[index] ||
            !browser_profile_values_match(*profile)) {
            std::cerr << "MBC profile bank mapping validation failed at index "
                      << index << '\n';
            return false;
        }
        all_ok = run_profile({profile->name.data(), profile->parameters,
                              false, false, false, false, false, profile->id}) &&
                 all_ok;
    }
    std::cout << "MBC profile bank validation=passed profiles="
              << expected_ids.size()
              << " values_per_profile=38 mapping=verified\n";
    return all_ok;
}

} // namespace

void* operator new(std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (track_process_allocations) ++process_allocations;
        return memory;
    }
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (void* memory = std::malloc(size == 0U ? 1U : size)) {
        if (track_process_allocations) ++process_allocations;
        return memory;
    }
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    tabletfx::MultibandCompressorParameters defaults;

    tabletfx::MultibandCompressorParameters auto_stress = defaults;
    auto_stress.auto_attack_release = true;
    for (auto& band : auto_stress.bands) {
        band.threshold_db = -30.0F;
        band.ratio = 4.0F;
        band.attack_ms = 5.0F;
        band.release_ms = 120.0F;
    }
    tabletfx::MultibandCompressorParameters cross_band_link = auto_stress;
    cross_band_link.cross_band_link = 1.0F;
    tabletfx::MultibandCompressorParameters low_band_audio_high_pass = defaults;
    low_band_audio_high_pass.low_band_audio_high_pass = true;
    tabletfx::MultibandCompressorParameters peak_maximize = defaults;
    peak_maximize.peak_maximize = true;
    tabletfx::MultibandCompressorParameters half_mix = defaults;
    half_mix.mix = 0.5F;
    tabletfx::MultibandCompressorParameters harmonic_dist2 = defaults;
    harmonic_dist2.bands[1].harmonic_mode =
        tabletfx::MultibandHarmonicMode::Dist2;
    tabletfx::MultibandCompressorParameters harmonic_dist3 = defaults;
    harmonic_dist3.bands[1].harmonic_mode =
        tabletfx::MultibandHarmonicMode::Dist3;
    tabletfx::MultibandCompressorParameters bypass_low_band_high_pass = defaults;
    bypass_low_band_high_pass.low_band_audio_high_pass = true;

    std::cout << std::fixed << std::setprecision(4)
              << "Project-authored Multiband Compressor isolated DSP benchmark; "
              << "48 kHz stereo, 128 frames (2.6667 ms callback), "
              << kWarmupCallbacks << " warm-up and " << kMeasuredCallbacks
              << " measured callbacks. CPU values are percent of one callback "
              << "deadline, not total-chain or device latency.\n";

    const bool defaults_ok =
        run_profile({"manual-default", defaults, false, false});
    const bool defaults_external_ok =
        run_profile({"manual-default-external", defaults, false, true});
    const bool low_band_audio_high_pass_ok = run_profile(
        {"low-band-audio-high-pass", low_band_audio_high_pass, false, false});
    const bool peak_maximize_ok =
        run_profile({"peak-maximize", peak_maximize, false, false});
    const bool half_mix_ok =
        run_profile({"mix-50-percent", half_mix, false, false});
    const bool harmonic_dist2_ok =
        run_profile({"harmonic-dist2-mid", harmonic_dist2, false, false});
    const bool harmonic_dist3_ok =
        run_profile({"harmonic-dist3-mid", harmonic_dist3, false, false});
    const bool harmonic_switch_ok = run_profile(
        {"harmonic-mid-mode-switch", harmonic_dist2, false, false, false,
         false, true});
    const bool auto_ok =
        run_profile({"auto-transient", auto_stress, true, false});
    const bool auto_external_ok =
        run_profile({"auto-transient-external", auto_stress, true, true});
    const bool cross_band_link_ok = run_profile(
        {"cross-band-link-full", cross_band_link, true, false});
    const bool cross_band_link_external_ok = run_profile(
        {"cross-band-link-full-external", cross_band_link, true, true});
    const bool pre_warm_bypass_reference_ok = run_profile(
        {"pre-warm-bypassed-reference", defaults, false, false, false, true});
    const bool bypassed_ok =
        run_profile({"bypassed-warm-crossovers", defaults, false, false, true});
    const bool pre_warm_bypass_high_pass_reference_ok = run_profile(
        {"pre-warm-bypassed-reference-low-band-hpf", bypass_low_band_high_pass,
         false, false, false, true});
    const bool bypassed_high_pass_ok = run_profile(
        {"bypassed-warm-crossovers-low-band-hpf", bypass_low_band_high_pass,
         false, false, true});
    const bool shipped_profile_bank_ok = run_shipped_profile_bank();
    return defaults_ok && defaults_external_ok && auto_ok && auto_external_ok &&
                   low_band_audio_high_pass_ok && cross_band_link_ok &&
                   cross_band_link_external_ok && peak_maximize_ok &&
                   half_mix_ok &&
                   harmonic_dist2_ok && harmonic_dist3_ok &&
                   harmonic_switch_ok &&
                   bypassed_ok && bypassed_high_pass_ok &&
                   pre_warm_bypass_reference_ok &&
                   pre_warm_bypass_high_pass_reference_ok &&
                   shipped_profile_bank_ok
               ? 0
               : 1;
}
