#include "tabletfx/audio/phrase_looper_slots.hpp"

#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

class TemporaryDirectory final {
public:
    TemporaryDirectory() {
        const auto nonce = std::chrono::steady_clock::now()
                               .time_since_epoch()
                               .count();
        path_ = std::filesystem::temp_directory_path() /
                ("tabletfx-phrase-looper-slots-" + std::to_string(nonce));
        std::filesystem::create_directory(path_);
    }

    ~TemporaryDirectory() {
        std::error_code error;
        std::filesystem::remove_all(path_, error);
    }

    [[nodiscard]] const std::filesystem::path& path() const noexcept {
        return path_;
    }

private:
    std::filesystem::path path_;
};

void test_slot_round_trip_and_bounded_memory() {
    TemporaryDirectory temporary;
    tabletfx::audio::PhraseLooperSlots slots(temporary.path());
    tabletfx::Looper source(2U);
    tabletfx::Looper restored(2U);
    constexpr std::array<float, 12U> original{
        -1.25F, 0.25F, -0.5F, 0.75F, 1.5F, -2.0F,
        0.125F, -0.375F, 2.25F, -3.5F, 4.0F, -5.0F};
    constexpr std::array<float, 8U> previous{
        0.5F, 0.25F, 0.125F, 0.0625F,
        -0.5F, -0.25F, -0.125F, -0.0625F};
    std::string error;

    require(source.load_loop_samples(original), "seed the source loop");
    require(slots.save(8U, source, 48000U, &error),
            "save a stopped loop to the highest slot");
    require(slots.save(8U, source, 48000U, &error),
            "atomically replace an existing slot file");
    require(slots.slot_path(8U).filename() == "slot-08.wav",
            "slot filenames should be stable and zero-padded");
    require(std::filesystem::file_size(slots.slot_path(8U)) ==
                44U + original.size() * sizeof(float),
            "project WAV slot should contain bounded float32 samples");

    require(restored.load_loop_samples(previous), "seed previous loop");
    const std::size_t fixed_memory = restored.memory_bytes();
    require(slots.load(8U, restored, 48000U, &error),
            "load the saved loop into the stopped looper");
    require(restored.loop_frames() == 6U && restored.can_undo(),
            "slot load should preserve frame count and keep the prior loop undoable");
    require(restored.memory_bytes() == fixed_memory,
            "slot load should reuse the existing DSP buffers");
    std::array<float, 12U> snapshot{};
    require(restored.copy_loop_samples(snapshot) == original.size() &&
                snapshot == original,
            "save/load should preserve the exact interleaved float32 samples");
    require(restored.undo() && restored.loop_frames() == 4U,
            "undo after slot load should restore the previous loop");
}

void test_slot_bounds_and_transport_guards() {
    TemporaryDirectory temporary;
    tabletfx::audio::PhraseLooperSlots slots(temporary.path());
    tabletfx::Looper stereo(2U);
    constexpr std::array<float, 8U> loop{
        0.25F, -0.25F, 0.5F, -0.5F, 0.75F, -0.75F, 1.0F, -1.0F};
    std::string error;

    require(stereo.load_loop_samples(loop), "seed a short test loop");
    require(!slots.save(0U, stereo, 48000U, &error) && !error.empty(),
            "slot zero should be rejected with a reason");
    require(!slots.save(9U, stereo, 48000U, &error),
            "slot above eight should be rejected");
    require(!slots.save(1U, stereo, 7999U, &error),
            "save should reject an invalid source sample rate");
    require(slots.save(1U, stereo, 48000U, &error),
            "save a valid loop for mismatch tests");

    const auto original_frames = stereo.loop_frames();
    require(!slots.load(1U, stereo, 44100U, &error) &&
                stereo.loop_frames() == original_frames,
            "sample-rate mismatch must reject without changing the current loop");
    tabletfx::Looper mono(1U);
    require(!slots.load(1U, mono, 48000U, &error) && mono.loop_frames() == 0U,
            "channel mismatch must reject without changing the target loop");
    require(!slots.load(2U, stereo, 48000U, &error),
            "an empty slot must be rejected");

    {
        std::ofstream corrupt(slots.slot_path(6U), std::ios::binary);
        require(static_cast<bool>(corrupt), "create corrupt slot fixture");
        const std::array<char, 44U> invalid_header{};
        corrupt.write(invalid_header.data(),
                      static_cast<std::streamsize>(invalid_header.size()));
    }
    require(!slots.load(6U, stereo, 48000U, &error) &&
                stereo.loop_frames() == original_frames,
            "corrupt WAV input must be rejected without changing the loop");

    require(stereo.play(), "start loop for active-transport guard checks");
    require(!slots.save(1U, stereo, 48000U, &error),
            "save must reject while the loop is playing");
    require(!slots.load(1U, stereo, 48000U, &error),
            "load must reject while the loop is playing");
    stereo.stop();

    const auto oversized_path = slots.slot_path(7U);
    {
        std::ofstream oversized(oversized_path, std::ios::binary);
        require(static_cast<bool>(oversized), "create oversized slot fixture");
        oversized.seekp(static_cast<std::streamoff>(
            tabletfx::audio::PhraseLooperSlots::kMaximumWavBytes));
        oversized.put('\0');
    }
    require(!slots.load(7U, stereo, 48000U, &error),
            "oversized slot files must be rejected before WAV decoding");
}

void test_maximum_loop_slot_round_trip() {
    TemporaryDirectory temporary;
    tabletfx::audio::PhraseLooperSlots slots(temporary.path());
    tabletfx::Looper source(2U);
    tabletfx::Looper restored(2U);
    std::vector<float> samples(192'000U * 2U);
    for (std::size_t frame = 0U; frame < 192'000U; ++frame) {
        const float sample = static_cast<float>(frame % 997U) / 997.0F;
        samples[frame * 2U] = sample;
        samples[frame * 2U + 1U] = -sample;
    }
    require(source.load_loop_samples(samples),
            "seed the maximum stereo loop without exceeding fixed capacity");
    const std::size_t fixed_memory = restored.memory_bytes();
    std::string error;
    const auto save_start = std::chrono::steady_clock::now();
    require(slots.save(3U, source, 48000U, &error),
            "save the maximum stereo loop");
    const auto save_end = std::chrono::steady_clock::now();
    require(slots.load(3U, restored, 48000U, &error),
            "load the maximum stereo loop");
    const auto load_end = std::chrono::steady_clock::now();
    std::vector<float> snapshot(samples.size());
    require(restored.copy_loop_samples(snapshot) == samples.size() &&
                snapshot == samples,
            "maximum stereo slot round trip must preserve every sample");
    require(restored.memory_bytes() == fixed_memory &&
                restored.loop_frames() == 192'000U,
            "maximum slot load must reuse fixed DSP buffers");

    const double save_ms = std::chrono::duration<double, std::milli>(
        save_end - save_start).count();
    const double load_ms = std::chrono::duration<double, std::milli>(
        load_end - save_end).count();
    std::printf(
        "Phrase Looper slot maximum frames=192000 channels=2 wav_bytes=%llu "
        "fixed_dsp_memory_bytes=%zu host_save_ms=%.3f host_load_ms=%.3f\n",
        static_cast<unsigned long long>(
            std::filesystem::file_size(slots.slot_path(3U))),
        fixed_memory, save_ms, load_ms);
}

} // namespace

int main() {
    try {
        test_slot_round_trip_and_bounded_memory();
        test_slot_bounds_and_transport_guards();
        test_maximum_loop_slot_round_trip();
        std::cout << "All Phrase Looper slot tests passed.\n";
        return 0;
    } catch (const std::exception& exception) {
        std::cerr << "Phrase Looper slot test failure: " << exception.what() << '\n';
        return 1;
    }
}
