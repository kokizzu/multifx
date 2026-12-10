#include "tabletfx/effects/plex_delay.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::atomic<bool> watch_allocations{false};
std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

tabletfx::PlexDelayParameters simple_parameters() {
    tabletfx::PlexDelayParameters p;
    p.active_lines = 2U;
    p.time_ms.fill(1.0F);
    p.time_mode.fill(tabletfx::DelayTimeMode::milliseconds);
    p.line_level.fill(1.0F);
    p.line_pan.fill(0.0F);
    p.decay_seconds = 3.0F;
    p.diffusion = 0.0F;
    p.low_cut_hz = 0.0F;
    p.high_cut_hz = 20000.0F;
    p.mix = 1.0F;
    return p;
}

void test_mute_fx_in_bypass_passes_dry_and_spills_tail_without_allocations() {
    auto parameters = simple_parameters();
    parameters.active_lines = 1U;
    parameters.time_ms[0] = 1.0F;
    parameters.mix = 0.5F;
    parameters.bypass_mode = tabletfx::PlexDelayBypassMode::mute_fx_in;
    tabletfx::PlexDelay delay(8000.0F, 100.0F, parameters);
    std::array<float, 1U> impulse{1.0F};
    delay.process(impulse, 1U);

    std::array<float, 24U> bypassed{};
    bypassed.fill(0.25F);
    delay.process_bypassed(bypassed, 1U);
    require(std::abs(bypassed[0] - 0.125F) < 1.0e-6F,
            "MUTE FX IN dry output should retain the configured Mix law");
    require(std::any_of(bypassed.begin() + 1, bypassed.end(),
                        [](float sample) { return sample > 0.125F; }),
            "MUTE FX IN bypass should emit an existing delay tail");

    std::array<float, 256U> allocation_probe{};
    allocation_probe.fill(0.1F);
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    delay.process_bypassed(allocation_probe, 1U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "MUTE FX IN bypass should not allocate while processing audio");

    tabletfx::PlexDelayParameters defaults;
    tabletfx::PlexDelay default_delay(8000.0F, 100.0F, defaults);
    std::array<float, 2U> default_dry{0.5F, -0.25F};
    default_delay.process_bypassed(default_dry, 2U);
    require(std::abs(default_dry[0] - 0.375F) < 1.0e-6F &&
                std::abs(default_dry[1] + 0.1875F) < 1.0e-6F,
            "the default MUTE FX IN mode should apply the default Mix to dry audio");

    auto non_default = defaults;
    non_default.mix = 0.4F;
    non_default.level_db = -6.0F;
    non_default.balance = 0.5F;
    tabletfx::PlexDelay adjusted_delay(8000.0F, 100.0F, non_default);
    std::array<float, 2U> adjusted_dry{0.5F, -0.5F};
    adjusted_delay.process_bypassed(adjusted_dry, 2U);
    const float level = std::pow(10.0F, -6.0F / 20.0F);
    require(std::abs(adjusted_dry[0] - 0.5F * 0.6F * level * 0.5F) <
                    1.0e-6F &&
                std::abs(adjusted_dry[1] + 0.5F * 0.6F * level) <
                    1.0e-6F,
            "MUTE FX IN dry output should honor project Mix, Level, and Balance");

    parameters.bypass_mode = tabletfx::PlexDelayBypassMode::thru;
    tabletfx::PlexDelay thru(8000.0F, 100.0F, parameters);
    std::array<float, 4U> thru_audio{0.1F, -0.2F, 0.3F, -0.4F};
    const auto original = thru_audio;
    thru.process_bypassed(thru_audio, 1U);
    require(thru_audio == original,
            "project THRU bypass should preserve input exactly");
}

void report_project_bypass_callback_cost() {
    constexpr std::size_t measurement_count = 10000U;
    constexpr std::size_t maximum_callback_frames = 128U;
    constexpr std::size_t transient_tail_scratch_bytes =
        maximum_callback_frames * 2U * sizeof(float);
    const auto measure_callback_size = [&](
        std::size_t callback_frames,
        tabletfx::PlexDelayBypassMode bypass_mode,
        const char* mode_name) {
        const std::size_t callback_samples = callback_frames * 2U;
        const double callback_budget_nanoseconds =
            1000000000.0 * static_cast<double>(callback_frames) / 48000.0;
        tabletfx::PlexDelayParameters parameters;
        parameters.bypass_mode = bypass_mode;
        tabletfx::PlexDelay delay(48000.0F, 2000.0F, parameters);
        const std::size_t memory_before = delay.memory_bytes();
        std::array<float, maximum_callback_frames * 2U> audio{};
        const std::span<float> callback_audio(audio.data(), callback_samples);
        for (std::size_t block = 0U; block < 16U; ++block) {
            for (std::size_t sample = 0U; sample < callback_samples; ++sample) {
                audio[sample] = 0.2F * std::sin(
                    6.2831853071795864769F * 220.0F *
                    static_cast<float>(block * callback_frames + sample / 2U) /
                    48000.0F);
            }
            delay.process(callback_audio, 2U);
        }
        std::vector<double> elapsed_nanoseconds;
        elapsed_nanoseconds.reserve(measurement_count);
        std::size_t deadline_misses = 0U;
        for (std::size_t callback = 0U; callback < measurement_count; ++callback) {
            std::fill_n(audio.begin(), callback_samples, 0.05F);
            const auto start = std::chrono::steady_clock::now();
            delay.process_bypassed(callback_audio, 2U);
            const auto elapsed = std::chrono::steady_clock::now() - start;
            const double elapsed_ns =
                std::chrono::duration<double, std::nano>(elapsed).count();
            elapsed_nanoseconds.push_back(elapsed_ns);
            if (elapsed_ns > callback_budget_nanoseconds) ++deadline_misses;
        }
        std::sort(elapsed_nanoseconds.begin(), elapsed_nanoseconds.end());
        const auto percentile = [&](double fraction) {
            const std::size_t index = static_cast<std::size_t>(
                fraction * static_cast<double>(elapsed_nanoseconds.size() - 1U));
            return elapsed_nanoseconds[index];
        };
        const auto callback_percent = [&](double nanoseconds) {
            return 100.0 * nanoseconds / callback_budget_nanoseconds;
        };
        const std::size_t memory_after = delay.memory_bytes();
        std::cout << mode_name << " Plex bypass CPU (48 kHz stereo, "
                  << callback_frames << " frames, " << measurement_count
                  << " callbacks): state_bytes=" << memory_before
                  << " memory_delta_bytes="
                  << static_cast<long long>(memory_after) -
                         static_cast<long long>(memory_before)
                  << " transient_tail_stack_scratch_bytes="
                  << transient_tail_scratch_bytes
                  << " p50_percent=" << callback_percent(percentile(0.50))
                  << " p95_percent=" << callback_percent(percentile(0.95))
                  << " p99_percent=" << callback_percent(percentile(0.99))
                  << " p99_9_percent=" << callback_percent(percentile(0.999))
                  << " max_percent=" << callback_percent(elapsed_nanoseconds.back())
                  << " deadline_misses=" << deadline_misses << "/"
                  << measurement_count << "\n";
    };
    for (const auto callback_frames :
         std::array<std::size_t, 2U>{64U, 128U}) {
        measure_callback_size(callback_frames,
                              tabletfx::PlexDelayBypassMode::thru,
                              "THRU");
        measure_callback_size(callback_frames,
                              tabletfx::PlexDelayBypassMode::mute_fx_in,
                              "MUTE FX IN");
    }
}
} // namespace

void* operator new(std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

namespace {

void test_line_timing_count_pan_and_dry_path() {
    auto p = simple_parameters();
    p.active_lines = 1U;
    p.time_ms[0] = 1.0F;
    p.line_pan[0] = -1.0F;
    p.line_pan[1] = 1.0F;
    p.line_level[1] = 0.0F;
    tabletfx::PlexDelay delay(8000.0F, 100.0F, p);
    require(delay.delay_samples(0U) == 8U && delay.maximum_delay_ms() == 100.0F,
            "line time should resolve to frames within requested storage");

    std::array<float, 40U> stereo{};
    stereo[0] = 1.0F;
    stereo[1] = 1.0F;
    delay.process(stereo, 2U);
    require(stereo[16U] > 0.8F && stereo[17U] == 0.0F,
            "hard-left line pan should only emit on the left channel");

    delay.reset();
    p = delay.parameters();
    p.mix = 0.0F;
    delay.configure(p);
    stereo.fill(0.0F);
    stereo[0] = 0.25F;
    stereo[1] = -0.5F;
    delay.process(stereo, 2U);
    require(stereo[0] == 0.25F && stereo[1] == -0.5F,
            "zero mix should preserve the dry stereo input exactly");
}

void test_kill_dry_removes_direct_signal_and_keeps_wet_output() {
    auto normal_parameters = simple_parameters();
    normal_parameters.active_lines = 1U;
    normal_parameters.time_ms[0] = 1.0F;
    normal_parameters.line_pan[0] = 0.0F;
    normal_parameters.mix = 0.5F;

    auto kill_dry_parameters = normal_parameters;
    kill_dry_parameters.kill_dry = true;

    tabletfx::PlexDelay normal(8000.0F, 100.0F, normal_parameters);
    tabletfx::PlexDelay kill_dry(8000.0F, 100.0F, kill_dry_parameters);
    std::array<float, 32U> normal_audio{};
    std::array<float, 32U> kill_dry_audio{};
    normal_audio[0] = 1.0F;
    kill_dry_audio[0] = 1.0F;
    normal.process(normal_audio, 1U);
    kill_dry.process(kill_dry_audio, 1U);

    const std::size_t echo_frame = kill_dry.delay_samples(0U);
    require(std::abs(normal_audio[0] - 0.5F) < 1.0e-6F &&
                std::abs(kill_dry_audio[0]) < 1.0e-6F,
            "Kill Dry should remove the direct signal without muting the effect");
    require(normal_audio[echo_frame] > 0.0F &&
                std::abs(normal_audio[echo_frame] - kill_dry_audio[echo_frame]) <
                    1.0e-6F,
            "Kill Dry should preserve the wet signal at the selected Mix setting");
}

void test_project_global_mix_offset_defaults_clamps_and_preserves_base_mix() {
    tabletfx::PlexDelay delay(8000.0F, 100.0F);
    auto parameters = delay.parameters();
    require(!delay.parameters().global_mix_enabled &&
                delay.parameters().global_mix_offset_percentage_points == 0.0F &&
                delay.parameters().mix == 0.25F &&
                delay.effective_mix() == parameters.mix,
            "project Global Mix should default off at zero offset and retain the base Mix");

    parameters.global_mix_offset_percentage_points = 20.0F;
    delay.configure(parameters);
    require(delay.effective_mix() == parameters.mix &&
                delay.parameters().mix == 0.25F &&
                delay.parameters().global_mix_offset_percentage_points == 20.0F,
            "a stored offset should not change output while the option is disabled");

    parameters.global_mix_enabled = true;
    delay.configure(parameters);
    require(delay.effective_mix() == 0.45F &&
                delay.parameters().mix == 0.25F,
            "enabled offset should add percentage points without rewriting base Mix");

    parameters.global_mix_offset_percentage_points = 100.0F;
    delay.configure(parameters);
    require(delay.parameters().global_mix_offset_percentage_points == 50.0F &&
                delay.effective_mix() == 0.75F,
            "the project offset should clamp to +50 percentage points");

    parameters.mix = 0.1F;
    parameters.global_mix_offset_percentage_points = -50.0F;
    delay.configure(parameters);
    require(delay.effective_mix() == 0.0F,
            "the effective Mix should clamp at zero");

    parameters.mix = 0.9F;
    parameters.global_mix_offset_percentage_points = 50.0F;
    delay.configure(parameters);
    require(delay.effective_mix() == 1.0F,
            "the effective Mix should clamp at one");

    parameters.global_mix_offset_percentage_points =
        std::numeric_limits<float>::quiet_NaN();
    delay.configure(parameters);
    require(delay.parameters().global_mix_offset_percentage_points == 50.0F &&
                delay.effective_mix() == 1.0F,
            "non-finite offset updates should retain the previous finite value");
}

void test_project_global_mix_matches_static_mix_without_extra_signal_path() {
    auto offset_parameters = simple_parameters();
    offset_parameters.active_lines = 1U;
    offset_parameters.time_ms[0] = 4.0F;
    offset_parameters.mix = 0.25F;
    offset_parameters.global_mix_enabled = true;
    offset_parameters.global_mix_offset_percentage_points = 20.0F;
    auto static_parameters = offset_parameters;
    static_parameters.global_mix_enabled = false;
    static_parameters.mix = 0.45F;

    tabletfx::PlexDelay offset_delay(8000.0F, 100.0F, offset_parameters);
    tabletfx::PlexDelay static_delay(8000.0F, 100.0F, static_parameters);
    std::array<float, 256U> offset_audio{};
    std::array<float, 256U> static_audio{};
    offset_audio[0U] = static_audio[0U] = 0.75F;
    for (std::size_t frame = 32U; frame < 256U; frame += 19U) {
        offset_audio[frame] = static_audio[frame] =
            static_cast<float>(static_cast<int>(frame % 11U) - 5) / 10.0F;
    }
    offset_delay.process(offset_audio, 1U);
    static_delay.process(static_audio, 1U);
    require(offset_audio == static_audio,
            "project Global Mix output should equal the corresponding static Mix output");
}

void test_input_select_routes_stereo_sources_to_wet_matrix() {
    const auto render = [](tabletfx::PlexDelayInputSelect input_select) {
        auto parameters = simple_parameters();
        parameters.active_lines = 1U;
        parameters.input_select = input_select;
        parameters.line_pan[0] = 0.0F;
        parameters.time_ms[0] = 1.0F;
        tabletfx::PlexDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 40U> audio{};
        audio[0] = 0.75F;
        audio[1] = 0.25F;
        delay.process(audio, 2U);
        return std::array<float, 2U>{audio[16U], audio[17U]};
    };

    const auto sum = render(tabletfx::PlexDelayInputSelect::sum_lr);
    const auto left = render(tabletfx::PlexDelayInputSelect::left);
    const auto right = render(tabletfx::PlexDelayInputSelect::right);
    require(left[0] > sum[0] && sum[0] > right[0] &&
                left[1] > sum[1] && sum[1] > right[1],
            "Left, Right, and summed input selection should route distinct wet sources");
    require(std::abs(left[0] - sum[0] * 1.5F) < 1.0e-5F &&
                std::abs(left[1] - sum[1] * 1.5F) < 1.0e-5F &&
                std::abs(right[0] - sum[0] * 0.5F) < 1.0e-5F &&
                std::abs(right[1] - sum[1] * 0.5F) < 1.0e-5F,
            "L+R should preserve the project default average of the stereo input");
    require(tabletfx::PlexDelayParameters{}.input_select ==
                tabletfx::PlexDelayInputSelect::sum_lr,
            "summed L+R should remain the default input selection");
}

void test_input_diffusion_smears_only_the_wet_delay_send() {
    const auto render = [](float diffusion_mix) {
        auto parameters = simple_parameters();
        parameters.active_lines = 1U;
        parameters.time_ms[0] = 5.0F;
        parameters.mix = 0.5F;
        parameters.input_diffusion_mix = diffusion_mix;
        parameters.input_diffusion_time_ms = 20.0F;
        tabletfx::PlexDelay delay(8000.0F, 100.0F, parameters);
        std::array<float, 512U> audio{};
        audio[0] = 1.0F;
        delay.process(audio, 1U);
        return audio;
    };

    const auto direct = render(0.0F);
    const auto diffused = render(1.0F);
    require(std::abs(direct[0] - 0.5F) < 1.0e-6F &&
                std::abs(diffused[0] - direct[0]) < 1.0e-6F,
            "input diffusion must leave the immediate dry path unchanged");
    require(std::abs(direct[40U] - diffused[40U]) > 0.05F,
            "input diffusion should change the first wet echo");
    const auto active_samples = [](const auto& audio) {
        return std::count_if(audio.begin() + 40, audio.end(),
            [](float sample) { return std::abs(sample) > 1.0e-5F; });
    };
    require(active_samples(diffused) > active_samples(direct),
            "the input diffuser should spread transient energy across more wet samples");

    auto bounded_parameters = simple_parameters();
    bounded_parameters.input_diffusion_mix = 2.0F;
    bounded_parameters.input_diffusion_time_ms = 500.0F;
    tabletfx::PlexDelay bounded(48000.0F, 100.0F, bounded_parameters);
    require(bounded.parameters().input_diffusion_mix == 1.0F &&
                bounded.parameters().input_diffusion_time_ms == 50.0F &&
                bounded.memory_bytes() <= sizeof(bounded) +
                    tabletfx::plex_delay_storage_limit_bytes +
                    tabletfx::plex_delay_input_diffusion_storage_limit_bytes,
            "input diffusion controls and fixed memory must remain bounded");
}

void test_matrix_diffusion_routes_energy_to_other_line() {
    auto p = simple_parameters();
    p.time_ms[0] = 1.0F;
    p.time_ms[1] = 2.0F;
    p.line_level.fill(0.0F);
    p.line_level[1] = 1.0F;
    p.diffusion = 1.0F;
    tabletfx::PlexDelay delay(8000.0F, 100.0F, p);
    require(delay.delay_samples(0U) == 8U && delay.delay_samples(1U) == 16U,
            "the matrix must retain distinct per-line timing");
    std::array<float, 64U> mono{};
    mono[0] = 1.0F;
    delay.process(mono, 1U);
    require(mono[16U] > 0.8F && mono[24U] > mono[16U] * 0.8F,
            "diffusion should route a delayed line into a later line output");
}

void test_tempo_pre_delay_master_time_and_bounds() {
    auto p = simple_parameters();
    p.active_lines = 1U;
    p.time_mode[0] = tabletfx::DelayTimeMode::tempo_sync;
    p.division[0] = tabletfx::DelayDivision::quarter;
    p.tempo_bpm = 120.0F;
    p.master_time = 0.5F;
    p.pre_delay_ms = 10.0F;
    tabletfx::PlexDelay delay(8000.0F, 1000.0F, p);
    require(delay.delay_samples(0U) == 2000U &&
                delay.pre_delay_samples() == 80U,
            "quarter-note 120 BPM at half master time and pre-delay must be exact");

    p = delay.parameters();
    p.active_lines = 99U;
    p.time_ms[0] = -10.0F;
    p.tempo_bpm = 10000.0F;
    p.master_time = 50.0F;
    p.decay_seconds = 0.0F;
    p.diffusion = 2.0F;
    p.pre_delay_ms = 50000.0F;
    p.line_level[0] = 9.0F;
    p.line_pan[0] = -9.0F;
    p.balance = -5.0F;
    delay.configure(p);
    const auto bounded = delay.parameters();
    require(bounded.active_lines == 8U && bounded.time_ms[0] == 1.0F &&
                bounded.tempo_bpm == 300.0F && bounded.master_time == 4.0F &&
                bounded.decay_seconds == 0.1F && bounded.diffusion == 1.0F &&
                bounded.pre_delay_ms == delay.maximum_delay_ms() &&
                bounded.line_level[0] == 2.0F &&
                bounded.line_pan[0] == -1.0F && bounded.balance == -1.0F,
            "the project-authored parameter limits should be enforced");
}

void test_stack_hold_and_reset() {
    auto p = simple_parameters();
    p.active_lines = 1U;
    p.time_ms[0] = 1.0F;
    p.decay_seconds = 0.1F;
    tabletfx::PlexDelay delay(8000.0F, 100.0F, p);
    std::array<float, 16U> seed{};
    seed[0] = 1.0F;
    delay.process(seed, 1U);

    p = delay.parameters();
    p.stack_mode = tabletfx::PlexDelayStackMode::hold;
    delay.configure(p);
    std::array<float, 32U> held{};
    delay.process(held, 1U);
    require(held[0U] > 0.8F && held[8U] > 0.8F && held[16U] > 0.8F,
            "Hold should preserve the tail; outputs: " +
                std::to_string(held[0U]) + ", " +
                std::to_string(held[8U]) + ", " +
                std::to_string(held[16U]));

    delay.reset();
    held.fill(0.0F);
    delay.process(held, 1U);
    require(std::all_of(held.begin(), held.end(),
                        [](float x) { return x == 0.0F; }),
            "reset should clear line, pre-delay, and filter history");
}

void test_memory_cap_finite_audio_and_no_process_allocations() {
    tabletfx::PlexDelay capped(384000.0F, 2000.0F);
    require(capped.maximum_delay_ms() < 100.0F &&
                capped.memory_bytes() <= sizeof(capped) +
                    tabletfx::plex_delay_storage_limit_bytes +
                    tabletfx::plex_delay_input_diffusion_storage_limit_bytes +
                    tabletfx::plex_shift_history_storage_limit_bytes,
            "the fixed storage caps should bound delay, diffusion, and pitch history at high sample rates");

    auto p = simple_parameters();
    p.diffusion = 1.0F;
    p.input_diffusion_mix = 0.7F;
    p.input_diffusion_time_ms = 22.0F;
    p.stack_mode = tabletfx::PlexDelayStackMode::stack;
    p.pitch_shift_enabled = true;
    p.pitch_shift_semitones[0] = 7.0F;
    p.global_mix_enabled = true;
    p.global_mix_offset_percentage_points = 20.0F;
    tabletfx::PlexDelay delay(48000.0F, 100.0F, p);
    std::array<float, 512U> audio{};
    audio[0] = 0.8F;
    audio[1] = -0.2F;
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    delay.process(audio, 2U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "Plex Delay process() must not allocate");
    require(std::all_of(audio.begin(), audio.end(),
                        [](float x) { return std::isfinite(x) && std::abs(x) <= 8.0F; }),
            "matrix feedback must remain finite and signal bounded");
}

void test_unknown_enums_and_nonfinite_inputs_recover() {
    auto p = simple_parameters();
    p.time_ms[0] = std::numeric_limits<float>::quiet_NaN();
    p.time_mode[0] = static_cast<tabletfx::DelayTimeMode>(99U);
    p.division[0] = static_cast<tabletfx::DelayDivision>(99U);
    p.stack_mode = static_cast<tabletfx::PlexDelayStackMode>(99U);
    p.input_select = static_cast<tabletfx::PlexDelayInputSelect>(99U);
    p.input_diffusion_mix = std::numeric_limits<float>::infinity();
    p.input_diffusion_time_ms = std::numeric_limits<float>::quiet_NaN();
    p.mix = std::numeric_limits<float>::infinity();
    tabletfx::PlexDelay delay(8000.0F, 100.0F, p);
    require(delay.parameters().time_ms[0] == 45.0F &&
                delay.parameters().time_mode[0] == tabletfx::DelayTimeMode::milliseconds &&
                delay.parameters().stack_mode == tabletfx::PlexDelayStackMode::off &&
                delay.parameters().input_select == tabletfx::PlexDelayInputSelect::sum_lr &&
                delay.parameters().input_diffusion_mix == 0.0F &&
                delay.parameters().input_diffusion_time_ms == 10.0F &&
                delay.parameters().mix == 0.25F,
            "invalid parameters and enum values should fall back safely");
    std::array<float, 4U> audio{
        std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity(), 100.0F, -100.0F};
    delay.process(audio, 2U);
    require(std::all_of(audio.begin(), audio.end(),
                        [](float x) { return std::isfinite(x); }),
            "nonfinite and extreme input samples should not contaminate output");
}

float render_plex_sine_rms(tabletfx::PlexDelayParameters parameters,
                           float frequency_hz) {
    parameters.active_lines = 1U;
    parameters.time_ms[0] = 1.0F;
    parameters.time_mode[0] = tabletfx::DelayTimeMode::milliseconds;
    parameters.line_level[0] = 1.0F;
    parameters.line_pan[0] = 0.0F;
    parameters.diffusion = 0.0F;
    parameters.low_cut_hz = 0.0F;
    parameters.high_cut_hz = 20000.0F;
    parameters.mix = 1.0F;
    tabletfx::PlexDelay delay(8000.0F, 100.0F, parameters);
    std::array<float, 8000U> audio{};
    for (std::size_t i = 0; i < audio.size(); ++i) {
        audio[i] = 0.2F * std::sin(2.0F * 3.14159265358979323846F *
                                   frequency_hz * static_cast<float>(i) /
                                   8000.0F);
    }
    delay.process(audio, 1U);
    double square_sum = 0.0;
    for (std::size_t i = 6000U; i < audio.size(); ++i) {
        square_sum += static_cast<double>(audio[i]) * audio[i];
    }
    return static_cast<float>(std::sqrt(square_sum / 2000.0));
}

std::vector<float> render_plex_shift(
    tabletfx::PlexDelayParameters parameters, float frequency_hz = 440.0F,
    std::size_t frame_count = 8000U,
    tabletfx::PlexPitchDirection direction =
        tabletfx::PlexPitchDirection::forward) {
    constexpr float sample_rate = 8000.0F;
    parameters.active_lines = 1U;
    parameters.time_ms[0] = 400.0F;
    parameters.time_mode[0] = tabletfx::DelayTimeMode::milliseconds;
    parameters.line_level[0] = 1.0F;
    parameters.line_pan[0] = 0.0F;
    parameters.diffusion = 0.0F;
    parameters.low_cut_hz = 0.0F;
    parameters.high_cut_hz = 20000.0F;
    parameters.decay_seconds = 0.1F;
    parameters.mix = 1.0F;
    parameters.pitch_direction = direction;
    tabletfx::PlexDelay delay(sample_rate, 1000.0F, parameters);
    std::vector<float> audio(frame_count);
    for (std::size_t frame = 0; frame < frame_count; ++frame) {
        const float t = static_cast<float>(frame) / sample_rate;
        const float sweep = 150.0F + 900.0F * t;
        audio[frame] = 0.2F * std::sin(
            2.0F * 3.14159265358979323846F * frequency_hz * t) +
            0.04F * std::sin(
                2.0F * 3.14159265358979323846F * sweep * t);
    }
    delay.process(audio, 1U);
    return audio;
}

void test_plex_shift_default_identity_and_voice_pitch() {
    auto plain = simple_parameters();
    plain.active_lines = 1U;
    plain.time_ms[0] = 400.0F;
    plain.line_level[0] = 1.0F;
    plain.line_pan[0] = 0.0F;
    plain.diffusion = 0.0F;
    plain.mix = 1.0F;
    auto identity = plain;
    identity.pitch_shift_enabled = true;
    const auto unpitched = render_plex_shift(plain);
    const auto enabled_at_unison = render_plex_shift(identity);
    require(unpitched == enabled_at_unison,
            "Plex Shift mode at unison should preserve the existing delay output");

    auto shifted = plain;
    shifted.pitch_shift_enabled = true;
    shifted.pitch_shift_semitones[0] = 12.0F;
    const auto octave_up = render_plex_shift(shifted);
    std::size_t positive_crossings = 0U;
    for (std::size_t frame = 3520U; frame < 3920U; ++frame) {
        if (octave_up[frame - 1U] <= 0.0F && octave_up[frame] > 0.0F) {
            ++positive_crossings;
        }
    }
    require(positive_crossings >= 34U && positive_crossings <= 50U,
            "one active +12-semitone voice should produce an octave-up wet signal");
}

void test_plex_shift_master_scales_are_independent() {
    auto pitch_master = simple_parameters();
    pitch_master.pitch_shift_enabled = true;
    pitch_master.pitch_shift_semitones[0] = 12.0F;
    pitch_master.pitch_detune_cents[0] = 25.0F;
    pitch_master.master_pitch = 0.5F;
    pitch_master.master_detune = 1.0F;
    auto per_voice_pitch = pitch_master;
    per_voice_pitch.pitch_shift_semitones[0] = 6.0F;
    per_voice_pitch.master_pitch = 1.0F;
    require(render_plex_shift(pitch_master) == render_plex_shift(per_voice_pitch),
            "Master Pitch should scale shifts without changing per-voice detune");

    auto detune_master = simple_parameters();
    detune_master.pitch_shift_enabled = true;
    detune_master.pitch_shift_semitones[0] = 12.0F;
    detune_master.pitch_detune_cents[0] = 25.0F;
    detune_master.master_pitch = 1.0F;
    detune_master.master_detune = 2.0F;
    auto per_voice_detune = detune_master;
    per_voice_detune.pitch_detune_cents[0] = 50.0F;
    per_voice_detune.master_detune = 1.0F;
    require(render_plex_shift(detune_master) == render_plex_shift(per_voice_detune),
            "Master Detune should scale detunes without changing per-voice pitch");
}

void test_plex_detune_only_uses_cents_without_semitone_shift() {
    auto unpitched = simple_parameters();
    const auto dry_pitch_mode = render_plex_shift(unpitched);

    auto detuned = unpitched;
    detuned.pitch_shift_enabled = true;
    detuned.pitch_shift_semitones[0] = 0.0F;
    detuned.pitch_detune_cents[0] = 25.0F;
    detuned.master_detune = 1.0F;
    const auto detune_output = render_plex_shift(detuned);
    double difference = 0.0;
    for (std::size_t frame = 3600U; frame < 3900U; ++frame) {
        const double delta = static_cast<double>(
            detune_output[frame] - dry_pitch_mode[frame]);
        difference += delta * delta;
    }
    require(std::sqrt(difference / 300.0) > 0.001,
            "a cents-only voice should change output while semitone shift stays zero");

    detuned.master_detune = 0.0F;
    require(render_plex_shift(detuned) == dry_pitch_mode,
            "zero Master Detune should restore unison without changing delay output");
}

void test_plex_detune_granule_length_changes_only_the_projected_voice() {
    auto short_granules = simple_parameters();
    short_granules.pitch_shift_enabled = true;
    short_granules.pitch_shift_semitones[0] = 0.0F;
    short_granules.pitch_detune_cents[0] = 25.0F;
    short_granules.master_detune = 1.0F;
    short_granules.pitch_granule_length_ms = 2.0F;
    auto long_granules = short_granules;
    long_granules.pitch_granule_length_ms = 15.0F;

    const auto short_output = render_plex_shift(short_granules);
    const auto long_output = render_plex_shift(long_granules);
    double difference = 0.0;
    for (std::size_t frame = 3600U; frame < 7000U; ++frame) {
        const double delta = static_cast<double>(short_output[frame] -
                                                 long_output[frame]);
        difference += delta * delta;
    }
    require(std::sqrt(difference / 3400.0) > 0.001,
            "Detune Granule Length should alter the cents-only project voice");
}

void test_plex_shift_reverse_granules_and_bounds() {
    auto p = simple_parameters();
    p.pitch_shift_enabled = true;
    p.pitch_shift_semitones[0] = 7.0F;
    const auto forward = render_plex_shift(
        p, 440.0F, 8000U, tabletfx::PlexPitchDirection::forward);
    const auto reverse = render_plex_shift(
        p, 440.0F, 8000U, tabletfx::PlexPitchDirection::reverse);
    double difference = 0.0;
    for (std::size_t frame = 3600U; frame < 3900U; ++frame) {
        const double delta = static_cast<double>(forward[frame] - reverse[frame]);
        difference += delta * delta;
    }
    require(std::sqrt(difference / 300.0) > 0.005,
            "reverse granule direction should change the processed snippets");

    p.pitch_shift_semitones[0] = 99.0F;
    p.pitch_detune_cents[0] = -99.0F;
    p.master_pitch = 3.0F;
    p.master_detune = -1.0F;
    p.pitch_direction = static_cast<tabletfx::PlexPitchDirection>(99U);
    tabletfx::PlexDelay delay(8000.0F, 1000.0F, p);
    const auto bounded = delay.parameters();
    require(bounded.pitch_shift_semitones[0] == 24.0F &&
                bounded.pitch_detune_cents[0] == -50.0F &&
                bounded.master_pitch == 2.0F &&
                bounded.master_detune == 0.0F &&
                bounded.pitch_direction == tabletfx::PlexPitchDirection::forward,
            "Plex Shift values and master scales should clamp to project bounds");
}

void test_plex_shift_granule_length_default_bounds_and_audio() {
    const tabletfx::PlexDelayParameters defaults{};
    require(defaults.pitch_granule_length_ms ==
                tabletfx::plex_shift_default_granule_length_ms,
            "Granule Length should retain the previous 5.333 ms default");

    auto default_parameters = simple_parameters();
    default_parameters.pitch_shift_enabled = true;
    default_parameters.pitch_shift_semitones[0] = 7.0F;
    auto explicit_default = default_parameters;
    explicit_default.pitch_granule_length_ms =
        tabletfx::plex_shift_default_granule_length_ms;
    require(render_plex_shift(default_parameters) ==
                render_plex_shift(explicit_default),
            "the project default Granule Length should preserve existing output");

    auto short_parameters = default_parameters;
    short_parameters.pitch_granule_length_ms = 1.0F;
    auto long_parameters = default_parameters;
    long_parameters.pitch_granule_length_ms = 15.0F;
    const auto short_audio = render_plex_shift(short_parameters);
    const auto long_audio = render_plex_shift(long_parameters);
    double difference = 0.0;
    for (std::size_t frame = 3520U; frame < 7000U; ++frame) {
        const double delta = static_cast<double>(short_audio[frame] -
                                                 long_audio[frame]);
        difference += delta * delta;
    }
    require(std::sqrt(difference / 3480.0) > 0.001,
            "shorter and longer project granules should produce distinct shifted audio");

    auto bounded_parameters = simple_parameters();
    bounded_parameters.pitch_granule_length_ms = -5.0F;
    tabletfx::PlexDelay short_bounded(8000.0F, 100.0F, bounded_parameters);
    require(short_bounded.parameters().pitch_granule_length_ms ==
                tabletfx::plex_shift_min_granule_length_ms,
            "Granule Length should clamp to the project minimum");

    bounded_parameters.pitch_granule_length_ms = 500.0F;
    tabletfx::PlexDelay long_bounded(8000.0F, 100.0F, bounded_parameters);
    require(long_bounded.parameters().pitch_granule_length_ms ==
                tabletfx::plex_shift_max_granule_length_ms,
            "Granule Length should clamp to the project maximum");

    bounded_parameters.pitch_granule_length_ms =
        std::numeric_limits<float>::quiet_NaN();
    tabletfx::PlexDelay nonfinite_bounded(8000.0F, 100.0F,
                                          bounded_parameters);
    require(nonfinite_bounded.parameters().pitch_granule_length_ms ==
                tabletfx::plex_shift_default_granule_length_ms,
            "a nonfinite Granule Length should fall back to the project default");

    bounded_parameters.pitch_granule_length_ms =
        tabletfx::plex_shift_max_granule_length_ms;
    tabletfx::PlexDelay high_rate_bounded(384000.0F, 100.0F,
                                          bounded_parameters);
    require(high_rate_bounded.parameters().pitch_granule_length_ms > 1.0F &&
                high_rate_bounded.parameters().pitch_granule_length_ms < 2.665F &&
                high_rate_bounded.memory_bytes() <=
                    sizeof(high_rate_bounded) +
                    tabletfx::plex_delay_storage_limit_bytes +
                    tabletfx::plex_delay_input_diffusion_storage_limit_bytes +
                    tabletfx::plex_shift_history_storage_limit_bytes,
            "the fixed history cap should further bound long granules at high sample rates");
}

void test_plex_shift_granule_length_updates_on_boundary_without_allocation() {
    auto parameters = simple_parameters();
    parameters.pitch_shift_enabled = true;
    parameters.pitch_shift_semitones[0] = 7.0F;
    tabletfx::PlexDelay changed(8000.0F, 1000.0F, parameters);
    tabletfx::PlexDelay control(8000.0F, 1000.0F, parameters);

    const auto sample_at = [](std::size_t frame) {
        constexpr float sample_rate = 8000.0F;
        const float time = static_cast<float>(frame) / sample_rate;
        const float sweep = 150.0F + 900.0F * time;
        return 0.2F * std::sin(
                   2.0F * 3.14159265358979323846F * 440.0F * time) +
               0.04F * std::sin(
                   2.0F * 3.14159265358979323846F * sweep * time);
    };
    std::array<float, 3202U> prefix{};
    for (std::size_t frame = 0; frame < prefix.size(); ++frame) {
        prefix[frame] = sample_at(frame);
    }
    auto control_prefix = prefix;
    changed.process(prefix, 1U);
    control.process(control_prefix, 1U);

    auto updated = changed.parameters();
    updated.pitch_granule_length_ms = 15.0F;
    changed.configure(updated);

    std::array<float, 20U> before_boundary{};
    std::array<float, 20U> control_before_boundary{};
    for (std::size_t frame = 0; frame < before_boundary.size(); ++frame) {
        before_boundary[frame] = sample_at(prefix.size() + frame);
        control_before_boundary[frame] = before_boundary[frame];
    }
    changed.process(before_boundary, 1U);
    control.process(control_before_boundary, 1U);
    require(before_boundary == control_before_boundary,
            "a changed granule length should wait for the current grain boundary");

    std::array<float, 64U> after_boundary{};
    std::array<float, 64U> control_after_boundary{};
    for (std::size_t frame = 0; frame < after_boundary.size(); ++frame) {
        after_boundary[frame] = sample_at(prefix.size() + 20U + frame);
        control_after_boundary[frame] = after_boundary[frame];
    }
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    changed.process(after_boundary, 1U);
    control.process(control_after_boundary, 1U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "granule-length processing must not allocate");
    double difference = 0.0;
    for (std::size_t frame = 0; frame < after_boundary.size(); ++frame) {
        const double delta = static_cast<double>(after_boundary[frame] -
            control_after_boundary[frame]);
        difference += delta * delta;
    }
    require(std::sqrt(difference / after_boundary.size()) > 0.001,
            "the new granule length should take effect after the grain boundary");
}

void test_wet_filter_and_lfo_controls() {
    auto p = simple_parameters();
    p.wet_filter_type = tabletfx::PlexWetFilterType::low_pass;
    p.wet_filter_frequency_hz = 600.0F;
    const float low = render_plex_sine_rms(p, 200.0F);
    const float high = render_plex_sine_rms(p, 2400.0F);
    require(low > high * 4.0F,
            "the wet low-pass should attenuate upper frequencies");

    p.wet_filter_type = tabletfx::PlexWetFilterType::peaking;
    p.wet_filter_frequency_hz = 500.0F;
    p.wet_filter_q = 4.0F;
    p.wet_filter_gain_db = 6.0F;
    const float static_peak = render_plex_sine_rms(p, 1500.0F);
    p.filter_lfo_enabled = true;
    p.filter_lfo_type = tabletfx::PlexFilterLfoType::triangle;
    p.filter_lfo_rate_hz = 2.0F;
    p.filter_mod_frequency_hz = 3000.0F;
    const float modulated_peak = render_plex_sine_rms(p, 1500.0F);
    require(std::abs(modulated_peak - static_peak) > 0.001F,
            "the filter LFO should modulate the wet filter frequency");
}

std::vector<float> render_plex_delay_lfo(
    tabletfx::PlexDelayParameters parameters, float frequency_hz = 440.0F) {
    constexpr float sample_rate = 48000.0F;
    constexpr std::size_t frames = 36000U;
    std::vector<float> audio(frames);
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float phase = 2.0F * 3.14159265358979323846F * frequency_hz *
                            static_cast<float>(frame) / sample_rate;
        audio[frame] = 0.4F * std::sin(phase);
    }
    tabletfx::PlexDelay delay(sample_rate, 500.0F, parameters);
    delay.process(audio, 1U);
    return audio;
}

void test_project_delay_time_lfo_and_tempo_sync() {
    auto parameters = simple_parameters();
    parameters.active_lines = 1U;
    parameters.time_ms[0] = 41.0F;
    parameters.line_pan[0] = 0.0F;
    parameters.mix = 1.0F;
    parameters.diffusion = 0.0F;
    parameters.low_cut_hz = 0.0F;
    parameters.high_cut_hz = 20000.0F;
    const auto baseline = render_plex_delay_lfo(parameters);

    auto zero_depth = parameters;
    zero_depth.delay_lfo_enabled = true;
    zero_depth.delay_lfo_depth_ms = 0.0F;
    require(render_plex_delay_lfo(zero_depth) == baseline,
            "zero-depth Plex delay LFO should preserve the integer-read signal exactly");

    auto active = zero_depth;
    active.delay_lfo_depth_ms = 4.0F;
    active.delay_lfo_rate_hz = 1.0F;
    const auto modulated = render_plex_delay_lfo(active);
    double squared_difference = 0.0;
    for (std::size_t frame = 0U; frame < baseline.size(); ++frame) {
        const double delta = static_cast<double>(modulated[frame] - baseline[frame]);
        squared_difference += delta * delta;
    }
    const double rms_difference =
        std::sqrt(squared_difference / static_cast<double>(baseline.size()));
    require(rms_difference > 0.005,
            "project delay-time modulation should alter the wet delay output");

    auto tempo_synced = active;
    tempo_synced.delay_lfo_tempo_sync = true;
    tempo_synced.tempo_bpm = 120.0F;
    tempo_synced.delay_lfo_division = tabletfx::DelayDivision::quarter;
    auto manual = active;
    manual.delay_lfo_rate_hz = 2.0F;
    const auto synced_audio = render_plex_delay_lfo(tempo_synced);
    const auto manual_audio = render_plex_delay_lfo(manual);
    float maximum_sync_error = 0.0F;
    for (std::size_t frame = 0U; frame < synced_audio.size(); ++frame) {
        maximum_sync_error = std::max(
            maximum_sync_error,
            std::abs(synced_audio[frame] - manual_audio[frame]));
    }
    require(maximum_sync_error < 1.0e-6F,
            "quarter-note Plex delay LFO at 120 BPM should match project 2 Hz manual rate");

    tabletfx::PlexDelay resettable(48000.0F, 500.0F, active);
    std::array<float, 512U> prime{};
    prime[0] = 0.5F;
    resettable.process(prime, 1U);
    resettable.reset();
    constexpr std::size_t reset_frames = 36000U;
    std::vector<float> after_reset(reset_frames);
    for (std::size_t frame = 0U; frame < reset_frames; ++frame) {
        const float phase = 2.0F * 3.14159265358979323846F * 440.0F *
                            static_cast<float>(frame) / 48000.0F;
        after_reset[frame] = 0.4F * std::sin(phase);
    }
    resettable.process(after_reset, 1U);
    require(after_reset == modulated,
            "reset should restart the project delay-time LFO phase and delay state deterministically");

    tabletfx::PlexDelay effect(48000.0F, 500.0F, active);
    const std::size_t memory_before = effect.memory_bytes();
    auto bounded = effect.parameters();
    bounded.delay_lfo_rate_hz = 100.0F;
    bounded.delay_lfo_depth_ms = 100.0F;
    effect.configure(bounded);
    const auto safe = effect.parameters();
    require(safe.delay_lfo_rate_hz == 10.0F &&
                safe.delay_lfo_depth_ms == 8.0F &&
                effect.memory_bytes() == memory_before,
            "project Plex LFO limits should clamp without adding delay storage");

    std::array<float, 512U> allocation_probe{};
    allocation_probe[0] = 0.8F;
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    effect.process(allocation_probe, 1U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "active project Plex delay LFO must not allocate while processing");
}

void test_envelope_send_and_ducker() {
    auto p = simple_parameters();
    p.wet_filter_type = tabletfx::PlexWetFilterType::bypass;
    p.time_ms[0] = 1.0F;
    p.line_level.fill(0.0F);
    p.line_level[0] = 1.0F;
    p.mix = 1.0F;
    p.diffusion = 0.0F;
    p.low_cut_hz = 0.0F;
    p.high_cut_hz = 20000.0F;
    const float open_send = render_plex_sine_rms(p, 500.0F);
    p.envelope_enabled = true;
    p.envelope_threshold_db = -12.0F;
    p.envelope_attack_ms = 1.0F;
    p.envelope_release_ms = 1.0F;
    const float shaped_send = render_plex_sine_rms(p, 500.0F);
    require(shaped_send < open_send * 0.8F,
            "the envelope follower should scale the effect send");

    p.envelope_enabled = false;
    p.ducker_attenuation_db = 24.0F;
    p.ducker_threshold_db = -30.0F;
    p.ducker_release_ms = 20.0F;
    const float ducked = render_plex_sine_rms(p, 500.0F);
    require(ducked < open_send * 0.5F,
            "the ducker should reduce wet output while input exceeds threshold");
}

void test_stereo_spread_and_advanced_bounds() {
    auto p = simple_parameters();
    p.active_lines = 1U;
    p.time_ms[0] = 1.0F;
    p.line_pan[0] = -1.0F;
    p.mix = 1.0F;
    p.stereo_spread = 2.0F;
    tabletfx::PlexDelay delay(8000.0F, 100.0F, p);
    std::array<float, 24U> stereo{};
    stereo[0] = 1.0F;
    stereo[1] = 1.0F;
    delay.process(stereo, 2U);
    require(stereo[16U] > 0.7F && stereo[17U] < -0.2F,
            "200% spread should widen a hard-left wet image around the center");

    auto bounded = delay.parameters();
    bounded.wet_filter_frequency_hz = 50000.0F;
    bounded.wet_filter_q = 100.0F;
    bounded.wet_filter_gain_db = 100.0F;
    bounded.filter_lfo_rate_hz = 100.0F;
    bounded.filter_mod_frequency_hz = -100.0F;
    bounded.envelope_threshold_db = -200.0F;
    bounded.envelope_attack_ms = 0.0F;
    bounded.ducker_attenuation_db = 100.0F;
    bounded.ducker_threshold_db = -200.0F;
    bounded.ducker_release_ms = 0.0F;
    bounded.stereo_spread = -20.0F;
    delay.configure(bounded);
    const auto safe = delay.parameters();
    require(safe.wet_filter_frequency_hz == 3600.0F &&
                safe.wet_filter_q == 12.0F && safe.wet_filter_gain_db == 18.0F &&
                safe.filter_lfo_rate_hz == 10.0F &&
                safe.filter_mod_frequency_hz == 20.0F &&
                safe.envelope_threshold_db == -90.0F &&
                safe.envelope_attack_ms == 1.0F &&
                safe.ducker_attenuation_db == 36.0F &&
                safe.ducker_threshold_db == -90.0F &&
                safe.ducker_release_ms == 1.0F && safe.stereo_spread == -2.0F,
            "advanced controls should clamp to project-authored ranges");
}

} // namespace

int main() {
    try {
        test_mute_fx_in_bypass_passes_dry_and_spills_tail_without_allocations();
        report_project_bypass_callback_cost();
        test_line_timing_count_pan_and_dry_path();
        test_kill_dry_removes_direct_signal_and_keeps_wet_output();
        test_project_global_mix_offset_defaults_clamps_and_preserves_base_mix();
        test_project_global_mix_matches_static_mix_without_extra_signal_path();
        test_input_select_routes_stereo_sources_to_wet_matrix();
        test_input_diffusion_smears_only_the_wet_delay_send();
        test_matrix_diffusion_routes_energy_to_other_line();
        test_tempo_pre_delay_master_time_and_bounds();
        test_stack_hold_and_reset();
        test_memory_cap_finite_audio_and_no_process_allocations();
        test_unknown_enums_and_nonfinite_inputs_recover();
        test_wet_filter_and_lfo_controls();
        test_project_delay_time_lfo_and_tempo_sync();
        test_envelope_send_and_ducker();
        test_stereo_spread_and_advanced_bounds();
        test_plex_shift_default_identity_and_voice_pitch();
        test_plex_shift_master_scales_are_independent();
        test_plex_detune_only_uses_cents_without_semitone_shift();
        test_plex_detune_granule_length_changes_only_the_projected_voice();
        test_plex_shift_reverse_granules_and_bounds();
        test_plex_shift_granule_length_default_bounds_and_audio();
        test_plex_shift_granule_length_updates_on_boundary_without_allocation();
        std::cout << "Plex Delay tests passed\n";
    } catch (const std::exception& error) {
        std::cerr << "Plex Delay test failure: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
