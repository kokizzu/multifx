#include "tabletfx/effects/prime_eleven_reverb.hpp"

#include <algorithm>
#include <array>
#include <atomic>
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

std::atomic<std::size_t> allocation_count{0};

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

std::size_t first_nonzero(std::span<const float> audio) {
    for (std::size_t index = 0; index < audio.size(); ++index) {
        if (std::abs(audio[index]) > 1.0e-7F) return index;
    }
    return audio.size();
}

double energy(std::span<const float> audio) {
    double result = 0.0;
    for (float sample : audio) result += static_cast<double>(sample) * sample;
    return result;
}

void test_defaults_identity_and_parameter_bounds() {
    tabletfx::PrimeElevenReverb reverb;
    const auto defaults = reverb.parameters();
    require(reverb.id() == "prime-eleven-reverb", "effect ID is unstable");
    require(defaults.decay_seconds == 3.0F && defaults.tone == 0.55F &&
                defaults.pre_delay_ms == 20.0F && defaults.mix == 0.25F && defaults.tails,
            "unexpected project-authored sane defaults");
    require(reverb.memory_bytes() > sizeof(reverb),
            "memory report must include the preallocated reverb state");

    auto bounded = defaults;
    bounded.decay_seconds = -100.0F;
    bounded.tone = 2.0F;
    bounded.pre_delay_ms = 1000.0F;
    bounded.mix = -1.0F;
    reverb.configure(bounded);
    const auto actual = reverb.parameters();
    require(actual.decay_seconds == 0.5F && actual.tone == 1.0F &&
                actual.pre_delay_ms == 120.0F && actual.mix == 0.0F,
            "project-authored controls were not bounded");

    bounded.decay_seconds = std::numeric_limits<float>::quiet_NaN();
    bounded.tone = std::numeric_limits<float>::infinity();
    bounded.pre_delay_ms = std::numeric_limits<float>::quiet_NaN();
    bounded.mix = std::numeric_limits<float>::infinity();
    reverb.configure(bounded);
    const auto finite = reverb.parameters();
    require(finite.decay_seconds == 3.0F && finite.tone == 0.55F &&
                finite.pre_delay_ms == 20.0F && finite.mix == 0.25F,
            "non-finite controls must return to safe defaults");
}

void test_dry_path_and_wet_only_predelay() {
    tabletfx::PrimeElevenReverbParameters dry_parameters;
    dry_parameters.mix = 0.0F;
    dry_parameters.pre_delay_ms = 120.0F;
    tabletfx::PrimeElevenReverb dry(48000.0F, 1, dry_parameters);
    std::array<float, 96> audio{};
    audio[0] = 0.375F;
    audio[17] = -0.125F;
    const auto original = audio;
    dry.process(audio, 1);
    require(audio == original,
            "mix=0 must preserve the dry path sample-for-sample with zero added latency");

    auto parameters = dry_parameters;
    parameters.mix = 1.0F;
    parameters.pre_delay_ms = 0.0F;
    tabletfx::PrimeElevenReverb no_predelay(48000.0F, 1, parameters);
    std::vector<float> immediate(12000, 0.0F);
    immediate[0] = 1.0F;
    no_predelay.process(immediate, 1);
    const auto immediate_onset = first_nonzero(immediate);

    parameters.pre_delay_ms = 20.0F;
    tabletfx::PrimeElevenReverb predelayed(48000.0F, 1, parameters);
    std::vector<float> delayed(12000, 0.0F);
    delayed[0] = 1.0F;
    predelayed.process(delayed, 1);
    const auto delayed_onset = first_nonzero(delayed);
    require(delayed_onset >= immediate_onset + 959 &&
                delayed_onset <= immediate_onset + 961,
            "Pre-Delay must shift the wet onset without delaying the dry path");
}

void test_decay_and_tone_change_the_wet_response() {
    tabletfx::PrimeElevenReverbParameters short_parameters;
    short_parameters.decay_seconds = 0.6F;
    short_parameters.pre_delay_ms = 0.0F;
    short_parameters.mix = 1.0F;
    tabletfx::PrimeElevenReverb short_reverb(48000.0F, 1, short_parameters);
    auto long_parameters = short_parameters;
    long_parameters.decay_seconds = 6.0F;
    tabletfx::PrimeElevenReverb long_reverb(48000.0F, 1, long_parameters);
    std::vector<float> short_signal(48000 * 3, 0.0F);
    std::vector<float> long_signal(short_signal.size(), 0.0F);
    short_signal[0] = 0.8F;
    long_signal[0] = 0.8F;
    short_reverb.process(short_signal, 1);
    long_reverb.process(long_signal, 1);
    const std::span<const float> short_late(short_signal.data() + 48000, 48000);
    const std::span<const float> long_late(long_signal.data() + 48000, 48000);
    require(energy(long_late) > energy(short_late) * 1.2,
            "longer Decay should retain more late reverb energy");

    tabletfx::PrimeElevenReverbParameters dark_parameters;
    dark_parameters.tone = 0.0F;
    dark_parameters.pre_delay_ms = 0.0F;
    dark_parameters.mix = 1.0F;
    tabletfx::PrimeElevenReverb dark(48000.0F, 1, dark_parameters);
    auto bright_parameters = dark_parameters;
    bright_parameters.tone = 1.0F;
    tabletfx::PrimeElevenReverb bright(48000.0F, 1, bright_parameters);
    std::vector<float> dark_signal(24000, 0.0F);
    for (std::size_t frame = 0; frame < 240; ++frame) {
        dark_signal[frame] = 0.7F * std::sin(
            6.28318530718F * 7000.0F * static_cast<float>(frame) / 48000.0F);
    }
    auto bright_signal = dark_signal;
    dark.process(dark_signal, 1);
    bright.process(bright_signal, 1);
    const std::span<const float> dark_late(dark_signal.data() + 12000, 12000);
    const std::span<const float> bright_late(bright_signal.data() + 12000, 12000);
    require(energy(bright_late) > energy(dark_late) * 1.2,
            "higher project Tone should preserve more high-frequency reverb energy");
}

void test_tails_bypass_reset_and_stereo_isolation() {
    tabletfx::PrimeElevenReverbParameters no_tails_parameters;
    no_tails_parameters.decay_seconds = 4.0F;
    no_tails_parameters.pre_delay_ms = 0.0F;
    no_tails_parameters.mix = 0.8F;
    no_tails_parameters.tails = false;
    auto tails_parameters = no_tails_parameters;
    tails_parameters.tails = true;
    tabletfx::PrimeElevenReverb no_tails(48000.0F, 1, no_tails_parameters);
    tabletfx::PrimeElevenReverb tails(48000.0F, 1, tails_parameters);
    std::vector<float> no_tails_excitation(12000, 0.0F);
    std::vector<float> tails_excitation(no_tails_excitation.size(), 0.0F);
    no_tails_excitation[0] = 0.8F;
    tails_excitation[0] = 0.8F;
    no_tails.process(no_tails_excitation, 1);
    tails.process(tails_excitation, 1);

    std::vector<float> bypassed(12000, 0.0F);
    std::vector<float> tail_output(12000, 0.0F);
    no_tails.process_bypassed(bypassed, 1);
    tails.process_bypassed(tail_output, 1);
    require(energy(bypassed) == 0.0,
            "Tails off must clear the wet history on bypass");
    require(energy(tail_output) > 1.0e-8,
            "Tails on must preserve an audible wet tail through bypass");

    tails.reset();
    std::array<float, 256> silence{};
    tails.process(silence, 1);
    require(std::all_of(silence.begin(), silence.end(), [](float sample) {
                return sample == 0.0F;
            }),
            "Reset must clear the reverb history");

    tabletfx::PrimeElevenReverbParameters stereo_parameters;
    stereo_parameters.pre_delay_ms = 0.0F;
    stereo_parameters.mix = 1.0F;
    tabletfx::PrimeElevenReverb stereo(48000.0F, 2, stereo_parameters);
    std::vector<float> stereo_audio(4096 * 2, 0.0F);
    stereo_audio[0] = 0.5F;
    stereo.process(stereo_audio, 2);
    for (std::size_t frame = 0; frame < stereo_audio.size() / 2; ++frame) {
        require(stereo_audio[frame * 2 + 1] == 0.0F,
                "left input must not leak into the independent right channel");
    }
}

void test_process_does_not_allocate() {
    tabletfx::PrimeElevenReverbParameters parameters;
    parameters.tails = true;
    tabletfx::PrimeElevenReverb reverb(48000.0F, 2, parameters);
    std::array<float, 1024> audio{};
    for (std::size_t i = 0; i < audio.size(); ++i) {
        audio[i] = 0.12F * std::sin(0.013F * static_cast<float>(i));
    }
    const auto before = allocation_count.load(std::memory_order_relaxed);
    reverb.process(audio, 2);
    reverb.process_bypassed(audio, 2);
    const auto after = allocation_count.load(std::memory_order_relaxed);
    require(after == before, "reverb audio processing allocated memory");
}

} // namespace

void* operator new(std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    try {
        test_defaults_identity_and_parameter_bounds();
        test_dry_path_and_wet_only_predelay();
        test_decay_and_tone_change_the_wet_response();
        test_tails_bypass_reset_and_stereo_isolation();
        test_process_does_not_allocate();
        std::cout << "All Prime Eleven Reverb tests passed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Prime Eleven Reverb test failure: " << error.what() << '\n';
        return 1;
    }
}
