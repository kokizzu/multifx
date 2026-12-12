#define WIN32_LEAN_AND_MEAN
#define NOMINMAX

#include "tabletfx/audio/phrase_looper_slots.hpp"

#include "tabletfx/wav.hpp"

#include <chrono>
#include <cstdio>
#include <filesystem>
#include <stdexcept>
#include <system_error>
#include <utility>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#endif

namespace tabletfx::audio {
namespace {

constexpr std::uint32_t kMinimumSampleRateHz = 8000U;
constexpr std::uint32_t kMaximumSampleRateHz = 192000U;

[[nodiscard]] bool valid_sample_rate(std::uint32_t sample_rate_hz) noexcept {
    return sample_rate_hz >= kMinimumSampleRateHz &&
           sample_rate_hz <= kMaximumSampleRateHz;
}

[[nodiscard]] bool replace_file(const std::filesystem::path& source,
                                const std::filesystem::path& destination,
                                std::error_code& error) noexcept {
#ifdef _WIN32
    if (MoveFileExW(source.c_str(), destination.c_str(),
                    MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) != 0) {
        error.clear();
        return true;
    }
    error = std::error_code(static_cast<int>(GetLastError()),
                            std::system_category());
    return false;
#else
    std::filesystem::rename(source, destination, error);
    return !error;
#endif
}

} // namespace

std::filesystem::path PhraseLooperSlots::slot_path(std::size_t slot) const {
    if (slot == 0U || slot > kSlotCount) {
        throw std::out_of_range("Phrase Looper slot must be between 1 and 8");
    }
    std::string name = "slot-0";
    name.push_back(static_cast<char>('0' + slot));
    name += ".wav";
    return directory_ / name;
}

void PhraseLooperSlots::set_error(std::string* error,
                                 const char* message) const noexcept {
    if (error == nullptr) return;
    try {
        *error = message;
    } catch (...) {
    }
}

bool PhraseLooperSlots::save(std::size_t slot, const Looper& looper,
                             std::uint32_t sample_rate_hz,
                             std::string* error) const noexcept {
    try {
        if (looper.state() != LooperState::Stopped || looper.loop_frames() == 0U) {
            set_error(error, "Stop Phrase Looper and keep a nonempty loop before saving.");
            return false;
        }
        const std::size_t sample_count = looper.loop_frames() * looper.channels();
        std::vector<float> samples(sample_count);
        if (looper.copy_loop_samples(samples) != sample_count) {
            set_error(error, "Phrase Looper changed state before its slot snapshot.");
            return false;
        }
        return save_owned_samples(slot, std::move(samples), looper.channels(),
                                  sample_rate_hz, error);
    } catch (const std::exception& exception) {
        set_error(error, exception.what());
        return false;
    } catch (...) {
        set_error(error, "Phrase Looper slot save failed.");
        return false;
    }
}

bool PhraseLooperSlots::save_samples(std::size_t slot,
                                     std::span<const float> samples,
                                     std::uint16_t channels,
                                     std::uint32_t sample_rate_hz,
                                     std::string* error) const noexcept {
    try {
        if (slot == 0U || slot > kSlotCount || samples.empty() ||
            channels == 0U || channels > Looper::kMaximumChannels ||
            samples.size() % channels != 0U ||
            samples.size() / channels > Looper::kMaximumFrames) {
            set_error(error, "Phrase Looper slot must contain 1–192000 mono/stereo frames in slots 1–8.");
            return false;
        }
        if (!valid_sample_rate(sample_rate_hz)) {
            set_error(error, "Phrase Looper WAV sample rate must be 8000–192000 Hz.");
            return false;
        }
        std::vector<float> owned_samples(samples.begin(), samples.end());
        return save_owned_samples(slot, std::move(owned_samples), channels,
                                  sample_rate_hz, error);
    } catch (const std::exception& exception) {
        set_error(error, exception.what());
        return false;
    } catch (...) {
        set_error(error, "Phrase Looper slot save failed.");
        return false;
    }
}

bool PhraseLooperSlots::save_owned_samples(
    std::size_t slot, std::vector<float>&& samples,
    std::uint16_t channels, std::uint32_t sample_rate_hz,
    std::string* error) const noexcept {
    try {
        if (slot == 0U || slot > kSlotCount || samples.empty() ||
            channels == 0U || channels > Looper::kMaximumChannels ||
            samples.size() % channels != 0U ||
            samples.size() / channels > Looper::kMaximumFrames ||
            !valid_sample_rate(sample_rate_hz)) {
            set_error(error, "Phrase Looper slot must contain 1–192000 mono/stereo frames in slots 1–8 at 8000–192000 Hz.");
            return false;
        }
        std::error_code filesystem_error;
        std::filesystem::create_directories(directory_, filesystem_error);
        if (filesystem_error) {
            set_error(error, "Could not create the Phrase Looper slot directory.");
            return false;
        }
        const std::filesystem::path destination = slot_path(slot);
        const auto nonce = std::chrono::steady_clock::now()
                               .time_since_epoch()
                               .count();
        std::filesystem::path temporary = destination;
        temporary += ".tmp-" + std::to_string(nonce);
        try {
            write_wav_float32(temporary,
                              AudioBuffer{sample_rate_hz, channels,
                                          std::move(samples)});
            if (!replace_file(temporary, destination, filesystem_error)) {
                std::filesystem::remove(temporary, filesystem_error);
                set_error(error, "Could not atomically replace the Phrase Looper slot WAV.");
                return false;
            }
        } catch (...) {
            std::filesystem::remove(temporary, filesystem_error);
            throw;
        }
        if (error != nullptr) error->clear();
        return true;
    } catch (const std::exception& exception) {
        set_error(error, exception.what());
        return false;
    } catch (...) {
        set_error(error, "Phrase Looper slot save failed.");
        return false;
    }
}

bool PhraseLooperSlots::load(std::size_t slot, Looper& looper,
                             std::uint32_t sample_rate_hz,
                             std::string* error) const noexcept {
    try {
        if (looper.state() != LooperState::Stopped) {
            set_error(error, "Stop Phrase Looper before loading a slot.");
            return false;
        }
        std::vector<float> samples;
        if (!load_samples(slot, looper.channels(), sample_rate_hz, samples,
                          error)) {
            return false;
        }
        if (!looper.load_loop_samples(samples)) {
            set_error(error, "Phrase Looper could not load the slot into its stopped loop buffers.");
            return false;
        }
        if (error != nullptr) error->clear();
        return true;
    } catch (const std::exception& exception) {
        set_error(error, exception.what());
        return false;
    } catch (...) {
        set_error(error, "Phrase Looper slot load failed.");
        return false;
    }
}

bool PhraseLooperSlots::load_samples(std::size_t slot,
                                     std::uint16_t expected_channels,
                                     std::uint32_t expected_sample_rate_hz,
                                     std::vector<float>& samples,
                                     std::string* error) const noexcept {
    try {
        if (slot == 0U || slot > kSlotCount || expected_channels == 0U ||
            expected_channels > Looper::kMaximumChannels) {
            set_error(error, "Phrase Looper slot must be 1–8 with mono/stereo channels.");
            return false;
        }
        if (!valid_sample_rate(expected_sample_rate_hz)) {
            set_error(error, "Phrase Looper WAV sample rate must be 8000–192000 Hz.");
            return false;
        }
        const std::filesystem::path path = slot_path(slot);
        std::error_code filesystem_error;
        const std::uintmax_t file_size = std::filesystem::file_size(path,
                                                                  filesystem_error);
        if (filesystem_error || file_size < 44U ||
            file_size > kMaximumWavBytes) {
            set_error(error, "Phrase Looper slot WAV is missing or outside its size limit.");
            return false;
        }
        AudioBuffer audio = read_wav(path);
        if (audio.sample_rate != expected_sample_rate_hz ||
            audio.channels != expected_channels || audio.frames() == 0U ||
            audio.frames() > Looper::kMaximumFrames) {
            set_error(error, "Phrase Looper slot WAV rate, channels, or duration do not match this processor.");
            return false;
        }
        samples = std::move(audio.interleaved);
        if (error != nullptr) error->clear();
        return true;
    } catch (const std::exception& exception) {
        set_error(error, exception.what());
        return false;
    } catch (...) {
        set_error(error, "Phrase Looper slot load failed.");
        return false;
    }
}

} // namespace tabletfx::audio
