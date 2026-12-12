#pragma once

#include "tabletfx/effects/looper.hpp"

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <span>
#include <string>
#include <utility>
#include <vector>

namespace tabletfx::audio {

// Host-side storage for eight project-authored WAV Phrase Looper slots.
// File operations allocate and must never be called from an audio callback.
class PhraseLooperSlots final {
public:
    static constexpr std::size_t kSlotCount = 8U;
    static constexpr std::size_t kMaximumWavBytes =
        44U + Looper::kMaximumFrames * Looper::kMaximumChannels * sizeof(float) +
        4096U;

    explicit PhraseLooperSlots(std::filesystem::path directory)
        : directory_(std::move(directory)) {}

    [[nodiscard]] const std::filesystem::path& directory() const noexcept {
        return directory_;
    }

    [[nodiscard]] std::filesystem::path slot_path(std::size_t slot) const;

    [[nodiscard]] bool save(std::size_t slot, const Looper& looper,
                            std::uint32_t sample_rate_hz,
                            std::string* error = nullptr) const noexcept;

    [[nodiscard]] bool load(std::size_t slot, Looper& looper,
                            std::uint32_t sample_rate_hz,
                            std::string* error = nullptr) const noexcept;

    // Buffer-oriented overloads let a live host do disk work on its control
    // thread, then hand the bounded samples to the audio processor at a
    // stopped callback boundary.
    [[nodiscard]] bool save_samples(std::size_t slot,
                                    std::span<const float> samples,
                                    std::uint16_t channels,
                                    std::uint32_t sample_rate_hz,
                                    std::string* error = nullptr) const noexcept;

    [[nodiscard]] bool load_samples(std::size_t slot,
                                    std::uint16_t expected_channels,
                                    std::uint32_t expected_sample_rate_hz,
                                    std::vector<float>& samples,
                                    std::string* error = nullptr) const noexcept;

private:
    [[nodiscard]] bool save_owned_samples(
        std::size_t slot, std::vector<float>&& samples,
        std::uint16_t channels, std::uint32_t sample_rate_hz,
        std::string* error) const noexcept;
    void set_error(std::string* error, const char* message) const noexcept;

    std::filesystem::path directory_;
};

} // namespace tabletfx::audio
