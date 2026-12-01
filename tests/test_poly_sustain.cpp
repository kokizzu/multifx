#include "tabletfx/effects/poly_sustain.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>
#include <span>
#include <vector>

namespace {

std::atomic<std::size_t> allocation_count{0U};
std::atomic<bool> watch_allocations{false};

void require(const bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

void fill_chord(std::span<float> samples, const std::uint16_t channels,
                const float sample_rate) {
    const std::size_t frames = samples.size() / channels;
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const float time = static_cast<float>(frame) / sample_rate;
        const float value = 0.20F * std::sin(2.0F * 3.14159265358979323846F * 110.0F * time) +
                            0.13F * std::sin(2.0F * 3.14159265358979323846F * 164.81F * time) +
                            0.09F * std::sin(2.0F * 3.14159265358979323846F * 220.0F * time);
        for (std::uint16_t channel = 0U; channel < channels; ++channel) {
            samples[frame * channels + channel] = value;
        }
    }
}

double rms(std::span<const float> samples) {
    double energy = 0.0;
    for (const float sample : samples) {
        energy += static_cast<double>(sample) * static_cast<double>(sample);
    }
    return samples.empty() ? 0.0 : std::sqrt(energy / static_cast<double>(samples.size()));
}

double maximum_difference(std::span<const float> left,
                          std::span<const float> right) {
    require(left.size() == right.size(), "comparison buffers must match");
    double maximum = 0.0;
    for (std::size_t sample = 0U; sample < left.size(); ++sample) {
        maximum = std::max(maximum,
            std::abs(static_cast<double>(left[sample]) -
                     static_cast<double>(right[sample])));
    }
    return maximum;
}

}  // namespace

int main() {
    constexpr float sample_rate = 48000.0F;
    tabletfx::effects::PolySustainParameters parameters;
    parameters.attack_ms = 0.0F;
    parameters.decay_ms = 60.0F;
    parameters.fx_level = 1.0F;
    parameters.operation = tabletfx::effects::PolySustainOperation::DryKill;
    tabletfx::effects::PolySustain sustain(sample_rate, 1U, parameters);

    std::vector<float> history(6000U, 0.0F);
    fill_chord(history, 1U, sample_rate);
    sustain.process_bypassed(history, 1U);
    for (const float sample : history) require(std::isfinite(sample), "captured source must stay finite");
    require(std::abs(rms(history)) > 0.05, "capture pass must preserve the input chord");

    std::vector<float> captured(4096U, 0.0F);
    sustain.process(captured, 1U);
    require(std::abs(rms(captured)) > 0.01,
            "held chord must remain audible while the input is silent");
    for (const float sample : captured) require(std::isfinite(sample), "held output must stay finite");

    std::vector<float> tail(4096U, 0.0F);
    sustain.process_bypassed(tail, 1U);
    const double early_tail = rms(std::span<const float>(tail).first(512U));
    const double late_tail = rms(std::span<const float>(tail).last(512U));
    require(early_tail > 0.0, "bypass must begin releasing the held chord");
    require(late_tail < early_tail, "the held chord must decay after bypass");

    parameters.operation = tabletfx::effects::PolySustainOperation::MuteAll;
    parameters.attack_ms = 0.0F;
    sustain.configure(parameters);
    std::vector<float> muted(256U, 0.25F);
    sustain.process(muted, 1U);
    for (const float sample : muted) require(sample == 0.0F, "Mute All must silence the output");

    parameters.interval_semitones = 30.0F;
    parameters.attack_ms = -1.0F;
    parameters.decay_ms = 20000.0F;
    sustain.configure(parameters);
    require(sustain.parameters().interval_semitones == 12.0F, "interval must be bounded to +12 semitones");
    require(sustain.parameters().attack_ms == 0.0F, "negative attack must be bounded to zero");
    require(sustain.parameters().decay_ms == 10000.0F, "decay must be bounded to 10 seconds");
    require(sustain.memory_bytes() >= sizeof(sustain), "memory report must include the processor object");

    sustain.reset();
    std::array<float, 4> invalid_input{0.2F, -0.2F, 0.1F, -0.1F};
    sustain.process(invalid_input, 2U);  // Mismatched layout is a safe no-op.
    require(invalid_input[0] == 0.2F, "mismatched channel input must be unchanged");
    require(invalid_input[1] == -0.2F, "mismatched channel input must be unchanged");

    tabletfx::effects::PolySustainParameters lifecycle_parameters;
    lifecycle_parameters.attack_ms = 0.0F;
    lifecycle_parameters.decay_ms = 2000.0F;
    lifecycle_parameters.operation = tabletfx::effects::PolySustainOperation::DryKill;
    tabletfx::effects::PolySustain lifecycle(sample_rate, 1U, lifecycle_parameters);
    std::vector<float> lifecycle_history(6000U, 0.0F);
    fill_chord(lifecycle_history, 1U, sample_rate);
    lifecycle.process_bypassed(lifecycle_history, 1U);
    std::vector<float> held_silence(4096U, 0.0F);
    lifecycle.process(held_silence, 1U);
    require(std::abs(rms(held_silence)) > 0.01,
            "capture must sustain the synthetic chord through silent input");
    lifecycle.reset();
    std::vector<float> reset_silence(4096U, 0.0F);
    lifecycle.process(reset_silence, 1U);
    require(rms(reset_silence) == 0.0,
            "reset must clear captured audio and leave silent input silent");

    lifecycle_parameters.operation = tabletfx::effects::PolySustainOperation::Normal;
    lifecycle_parameters.level_db = 12.0F;
    lifecycle.configure(lifecycle_parameters);
    std::array<float, 1024> hot_input{};
    hot_input.fill(15.9F);
    lifecycle.process(hot_input, 1U);
    for (const float sample : hot_input) {
        require(std::isfinite(sample), "bounded output must remain finite");
        require(std::abs(sample) <= 16.0F, "output must stay within the processor's declared magnitude bound");
    }

    tabletfx::effects::PolySustainParameters allocation_parameters;
    allocation_parameters.attack_ms = 0.0F;
    allocation_parameters.decay_ms = 2000.0F;
    tabletfx::effects::PolySustain allocation_effect(sample_rate, 2U,
                                                      allocation_parameters);
    std::vector<float> stereo_history(6000U * 2U, 0.0F);
    fill_chord(stereo_history, 2U, sample_rate);
    allocation_effect.process_bypassed(stereo_history, 2U);
    std::array<float, 256> stereo_active{};
    fill_chord(stereo_active, 2U, sample_rate);
    std::array<float, 256> stereo_tail{};
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    allocation_effect.process(stereo_active, 2U);
    allocation_effect.process(stereo_active, 2U);
    allocation_effect.process_bypassed(stereo_tail, 2U);
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "capture, hold, and release callbacks must not allocate");

    tabletfx::effects::PolySustainParameters partition_parameters;
    partition_parameters.interval_semitones = 3.0F;
    partition_parameters.attack_ms = 33.0F;
    partition_parameters.decay_ms = 800.0F;
    partition_parameters.operation = tabletfx::effects::PolySustainOperation::Normal;
    tabletfx::effects::PolySustain whole_buffer(sample_rate, 2U,
                                                partition_parameters);
    tabletfx::effects::PolySustain partitioned(sample_rate, 2U,
                                                partition_parameters);
    std::vector<float> partition_history(6000U * 2U, 0.0F);
    fill_chord(partition_history, 2U, sample_rate);
    auto whole_history = partition_history;
    whole_buffer.process_bypassed(whole_history, 2U);
    partitioned.process_bypassed(partition_history, 2U);

    std::vector<float> whole_active(4097U * 2U, 0.0F);
    fill_chord(whole_active, 2U, sample_rate);
    auto partitioned_active = whole_active;
    std::vector<float> whole_release(4097U * 2U, 0.0F);
    auto partitioned_release = whole_release;
    allocation_count.store(0U, std::memory_order_relaxed);
    watch_allocations.store(true, std::memory_order_relaxed);
    whole_buffer.process(whole_active, 2U);
    constexpr std::size_t partition_frames = 257U;
    for (std::size_t first_frame = 0U; first_frame < 4097U;
         first_frame += partition_frames) {
        const std::size_t frames = std::min(partition_frames, 4097U - first_frame);
        auto chunk = std::span<float>(partitioned_active).subspan(
            first_frame * 2U, frames * 2U);
        partitioned.process(chunk, 2U);
    }
    require(maximum_difference(whole_active, partitioned_active) == 0.0,
            "large callback chunking must preserve active output exactly");

    whole_buffer.process_bypassed(whole_release, 2U);
    for (std::size_t first_frame = 0U; first_frame < 4097U;
         first_frame += partition_frames) {
        const std::size_t frames = std::min(partition_frames, 4097U - first_frame);
        auto chunk = std::span<float>(partitioned_release).subspan(
            first_frame * 2U, frames * 2U);
        partitioned.process_bypassed(chunk, 2U);
    }
    watch_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "large active/release spans must not allocate");
    require(maximum_difference(whole_release, partitioned_release) == 0.0,
            "large callback chunking must preserve release output exactly");

    tabletfx::effects::PolySustainParameters dry_path_parameters;
    dry_path_parameters.attack_ms = 0.0F;
    dry_path_parameters.fx_level = 0.0F;
    dry_path_parameters.operation = tabletfx::effects::PolySustainOperation::Normal;
    tabletfx::effects::PolySustain active_dry_path(sample_rate, 1U,
                                                    dry_path_parameters);
    tabletfx::effects::PolySustain bypass_dry_path(sample_rate, 1U,
                                                    dry_path_parameters);
    std::array<float, 512> active_impulse{};
    std::array<float, 512> bypass_impulse{};
    active_impulse[0] = 1.0F;
    bypass_impulse[0] = 1.0F;
    active_dry_path.process(active_impulse, 1U);
    bypass_dry_path.process_bypassed(bypass_impulse, 1U);
    require(active_impulse[0] == 1.0F && bypass_impulse[0] == 1.0F,
            "Normal operation dry path must be immediate when enabled or bypassed");
    require(maximum_difference(active_impulse, bypass_impulse) == 0.0,
            "Poly Sustain must add no fixed latency to its dry path");

    dry_path_parameters.fx_level = 1.0F;
    tabletfx::effects::PolySustain wet_enabled_path(sample_rate, 1U,
                                                     dry_path_parameters);
    std::array<float, 512> wet_enabled_impulse{};
    wet_enabled_impulse[0] = 1.0F;
    wet_enabled_path.process(wet_enabled_impulse, 1U);
    require(wet_enabled_impulse[0] == 1.0F,
            "enabled Normal operation must preserve immediate dry onset");

    tabletfx::PolyPitchShifter wet_path(sample_rate, 1U);
    std::vector<float> wet_impulse(1024U, 0.0F);
    wet_impulse[0] = 1.0F;
    wet_path.process(wet_impulse, 1U);
    const auto first_wet_sample = std::find_if(
        wet_impulse.begin(), wet_impulse.end(), [](const float sample) {
            return std::abs(sample) > 1.0e-7F;
        });
    require(first_wet_sample != wet_impulse.end(),
            "pitch-shifter wet path must emit the test impulse");
    const auto wet_onset_frames = static_cast<std::size_t>(
        std::distance(wet_impulse.begin(), first_wet_sample));
    const auto wet_delay_frames = static_cast<std::size_t>(std::lround(
        wet_path.algorithmic_latency_ms() * sample_rate / 1000.0F));
    const auto wet_peak = std::max_element(
        wet_impulse.begin(), wet_impulse.end(), [](const float left,
                                                    const float right) {
            return std::abs(left) < std::abs(right);
        });
    const auto wet_peak_frames = static_cast<std::size_t>(
        std::distance(wet_impulse.begin(), wet_peak));
    require(wet_delay_frames > 0U,
            "pitch-shifter must report a finite wet-path processing delay");

    std::cout << "Poly Sustain capture/hold-through-silence/release/reset/bounds passed; "
              << "stereo callback allocations=0; large-span partition match=exact; native_memory_bytes="
              << allocation_effect.memory_bytes()
              << "; dry_latency_frames=0; wet_pitch_reported_latency_frames="
              << wet_delay_frames << "; unshifted_impulse_first_nonzero_frames="
              << wet_onset_frames << "; impulse_peak_frames=" << wet_peak_frames
              << "; peak_value=" << *wet_peak << '\n';
    return 0;
}

void* operator new(const std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* allocation = std::malloc(size == 0U ? 1U : size)) return allocation;
    throw std::bad_alloc{};
}

void* operator new[](const std::size_t size) {
    if (watch_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* allocation = std::malloc(size == 0U ? 1U : size)) return allocation;
    throw std::bad_alloc{};
}

void operator delete(void* allocation) noexcept { std::free(allocation); }
void operator delete[](void* allocation) noexcept { std::free(allocation); }
void operator delete(void* allocation, std::size_t) noexcept { std::free(allocation); }
void operator delete[](void* allocation, std::size_t) noexcept { std::free(allocation); }
