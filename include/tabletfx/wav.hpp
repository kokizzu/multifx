#pragma once

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <span>
#include <vector>

namespace tabletfx {

struct AudioBuffer {
    std::uint32_t sample_rate = 0;
    std::uint16_t channels = 0;
    std::vector<float> interleaved;

    [[nodiscard]] std::size_t frames() const noexcept {
        return channels == 0 ? 0 : interleaved.size() / channels;
    }
};

[[nodiscard]] AudioBuffer read_wav(const std::filesystem::path& path);
// Decode one bounded, uncompressed mono/stereo Cabinet IR WAV from the same
// bytes the caller hashes. This avoids reopening an untrusted path between
// integrity verification and sample decoding.
inline constexpr std::size_t kMaximumCabinetIrWavBytes = 16U * 1024U * 1024U;
[[nodiscard]] AudioBuffer decode_cabinet_ir_wav(
    std::span<const std::byte> bytes);
// Decode the exact hashed preset WAV, allowing ten seconds and up to eight channels.
[[nodiscard]] AudioBuffer decode_convolution_ir_wav(std::span<const std::byte> bytes);
// Read a native/offline convolution IR from WAV or uncompressed AIFF/AIF.
// AIFF input is bounded to ten seconds and at most eight source channels; only
// its first one or two channels are decoded for the convolver. Ogg Opus import
// is currently browser-only because native builds have no bundled decoder.
[[nodiscard]] AudioBuffer read_convolution_ir(const std::filesystem::path& path);
void write_wav_float32(const std::filesystem::path& path, const AudioBuffer& audio);

} // namespace tabletfx
