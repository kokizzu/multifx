#include "tabletfx/audio/wasapi_live_effect_processor.hpp"
#include "tabletfx/effects/flanger.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <new>

namespace {

std::atomic<std::size_t> allocation_count{0U};

bool expect(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "WASAPI_TAP_MODULATION_RESET_FAIL %s\n", message);
        return false;
    }
    return true;
}

bool test_supported_route_requests() {
    using namespace tabletfx::audio;
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    constexpr std::array<WasapiLiveEffectId, 8U> supported_routes{
        WasapiLiveEffectId::chorus,
        WasapiLiveEffectId::flanger,
        WasapiLiveEffectId::manual_thru_zero_flanger,
        WasapiLiveEffectId::step_tremolo,
        WasapiLiveEffectId::stereo_harmonic_tremolo,
        WasapiLiveEffectId::tone_master_tube_bias_tremolo,
        WasapiLiveEffectId::barber_pole_phaser,
        WasapiLiveEffectId::xr1_wow_flutter,
    };
    std::array<float, 256U> input{};
    std::array<float, 256U> output{};
    for (std::size_t frame = 0U; frame < 128U; ++frame) {
        const float sample = 0.2F * std::sin(
            6.2831853071795864769F * 220.0F *
            static_cast<float>(frame) / 48000.0F);
        input[frame * 2U] = sample;
        input[frame * 2U + 1U] = sample;
    }

    for (const auto route : supported_routes) {
        WasapiLiveEffectProcessor processor(route);
        if (!expect(processor.supported(),
                    "construct supported modulation route") ||
            !expect(!processor.supports_modulation_phase_reset() &&
                        !processor.request_modulation_phase_reset(),
                    "do not accept a phase reset before runtime readiness") ||
            !expect(processor.configure_runtime(runtime),
                    "prepare supported modulation route") ||
            !expect(processor.supports_modulation_phase_reset() &&
                        processor.request_modulation_phase_reset(),
                    "accept the generic reset on a phase-reset-capable route")) {
            return false;
        }
        if (route == WasapiLiveEffectId::chorus &&
            !expect(processor.request_chorus_modulation_phase_reset(),
                    "preserve the Chorus-specific compatibility request")) {
            return false;
        }

        allocation_count.store(0U, std::memory_order_relaxed);
        WasapiLiveEffectProcessor::process_callback(
            &processor, input.data(), 2U, output.data(), 2U, 128U);
        if (!expect(allocation_count.load(std::memory_order_relaxed) == 0U,
                    "reset request and supported route callback allocate nothing") ||
            !expect(std::all_of(output.begin(), output.end(),
                       [](float sample) { return std::isfinite(sample); }) &&
                        !processor.callback_failed(),
                    "supported route reset keeps callback output finite")) {
            return false;
        }
    }

    WasapiLiveEffectProcessor peak_limiter(
        WasapiLiveEffectId::peak_limiter);
    WasapiLiveEffectProcessor delay(WasapiLiveEffectId::delay);
    if (!expect(peak_limiter.configure_runtime(runtime) &&
                    delay.configure_runtime(runtime),
                "prepare routes that do not expose modulation reset") ||
        !expect(!peak_limiter.supports_modulation_phase_reset() &&
                    !peak_limiter.request_modulation_phase_reset() &&
                    !delay.supports_modulation_phase_reset() &&
                    !delay.request_modulation_phase_reset(),
                "reject reset requests for routes without a phase-reset hook") ||
        !expect(delay.request_chorus_modulation_phase_reset() == false,
                "keep the existing Chorus-only request scoped to Chorus")) {
        return false;
    }
    return true;
}

bool test_flanger_phase_reset_preserves_delay_tail() {
    tabletfx::FlangerParameters parameters;
    parameters.rate_hz = 2.0F;
    parameters.base_delay_ms = 2.0F;
    parameters.depth_ms = 0.5F;
    parameters.feedback = 0.6F;
    parameters.mix = 1.0F;
    parameters.smoothing_ms = 0.0F;
    tabletfx::Flanger flanger(48000.0F, 2U, parameters);

    std::array<float, 256U> impulse{};
    impulse[0U] = 0.5F;
    impulse[1U] = 0.5F;
    flanger.process(impulse, 2U);
    flanger.reset_modulation_phase();

    std::array<float, 256U> tail{};
    flanger.process(tail, 2U);
    double tail_energy = 0.0;
    for (const float sample : tail) {
        if (!std::isfinite(sample)) {
            return expect(false, "Flanger phase reset keeps tail finite");
        }
        tail_energy += static_cast<double>(sample) * sample;
    }
    return expect(tail_energy > 1.0e-4,
                  "phase-only Flanger reset preserves its pre-existing delay tail");
}

bool test_step_tremolo_resets_at_callback_without_a_gap() {
    using namespace tabletfx::audio;
    constexpr WasapiRuntimeInfo runtime{48000U, 128U, 2U, 2U};
    tabletfx::StepTremoloParameters parameters;
    parameters.rate_hz = 4.0F;
    parameters.depth = 1.0F;
    parameters.step_count = 4U;
    parameters.levels.fill(0.8F);
    parameters.levels[0U] = 0.2F;
    parameters.levels[1U] = 0.4F;
    parameters.levels[2U] = 0.6F;
    parameters.levels[3U] = 0.8F;
    parameters.transition_ms = 5.0F;

    WasapiLiveEffectProcessor baseline(WasapiLiveEffectId::step_tremolo);
    WasapiLiveEffectProcessor tapped(WasapiLiveEffectId::step_tremolo);
    if (!expect(baseline.configure_step_tremolo(parameters) &&
                    tapped.configure_step_tremolo(parameters) &&
                    baseline.configure_runtime(runtime) &&
                    tapped.configure_runtime(runtime),
                "prepare matched Step Tremolo histories")) {
        return false;
    }

    std::array<float, 256U> input{};
    std::array<float, 256U> baseline_output{};
    std::array<float, 256U> tapped_output{};
    input.fill(0.4F);
    for (std::size_t block = 0U; block < 90U; ++block) {
        WasapiLiveEffectProcessor::process_callback(
            &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
        WasapiLiveEffectProcessor::process_callback(
            &tapped, input.data(), 2U, tapped_output.data(), 2U, 128U);
    }
    if (!expect(baseline_output == tapped_output,
                "matched Step Tremolo histories agree before the reset")) {
        return false;
    }

    allocation_count.store(0U, std::memory_order_relaxed);
    if (!expect(tapped.request_modulation_phase_reset(),
                "queue Step Tremolo reset from the control thread")) {
        return false;
    }
    WasapiLiveEffectProcessor::process_callback(
        &baseline, input.data(), 2U, baseline_output.data(), 2U, 128U);
    WasapiLiveEffectProcessor::process_callback(
        &tapped, input.data(), 2U, tapped_output.data(), 2U, 128U);
    const std::size_t allocations =
        allocation_count.load(std::memory_order_relaxed);

    double difference_energy = 0.0;
    double window_energy = 0.0;
    float maximum_step = 0.0F;
    for (std::size_t sample = 0U; sample < tapped_output.size(); ++sample) {
        if (!std::isfinite(tapped_output[sample]) ||
            !std::isfinite(baseline_output[sample])) {
            return expect(false, "reset output remains finite");
        }
        const double difference = static_cast<double>(tapped_output[sample]) -
                                  baseline_output[sample];
        difference_energy += difference * difference;
        window_energy += static_cast<double>(tapped_output[sample]) *
                         tapped_output[sample];
        if (sample >= 2U) {
            maximum_step = std::max(maximum_step,
                std::abs(tapped_output[sample] - tapped_output[sample - 2U]));
        }
    }
    return expect(difference_energy > 1.0e-3,
                  "callback-boundary reset changes the next modulation block") &&
        expect(window_energy > 1.0e-3,
               "reset does not create a silent callback-sized block") &&
        expect(maximum_step < 0.1F,
               "existing Step Tremolo smoothing prevents a reset discontinuity") &&
        expect(allocations == 0U,
               "queued reset and audio callback perform no allocations") &&
        expect(!baseline.callback_failed() && !tapped.callback_failed(),
               "Step Tremolo callbacks remain healthy");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1U, std::memory_order_relaxed);
    if (void* memory = std::malloc(size); memory != nullptr) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    if (!test_supported_route_requests() ||
        !test_flanger_phase_reset_preserves_delay_tail() ||
        !test_step_tremolo_resets_at_callback_without_a_gap()) {
        return 1;
    }
    std::puts("WASAPI TAP modulation reset tests passed.");
    return 0;
}
