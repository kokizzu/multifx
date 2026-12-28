#include "tabletfx/wav.hpp"

#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <fstream>
#include <limits>
#include <stdexcept>
#include <string>
#include <string_view>

namespace tabletfx {
namespace {

std::uint16_t read_u16(const unsigned char* bytes) noexcept {
    return static_cast<std::uint16_t>(bytes[0] | (static_cast<std::uint16_t>(bytes[1]) << 8U));
}

std::uint32_t read_u32(const unsigned char* bytes) noexcept {
    return static_cast<std::uint32_t>(bytes[0]) |
           (static_cast<std::uint32_t>(bytes[1]) << 8U) |
           (static_cast<std::uint32_t>(bytes[2]) << 16U) |
           (static_cast<std::uint32_t>(bytes[3]) << 24U);
}

std::uint16_t read_be_u16(const unsigned char* bytes) noexcept {
    return static_cast<std::uint16_t>(
        (static_cast<std::uint16_t>(bytes[0]) << 8U) | bytes[1]);
}

std::uint32_t read_be_u32(const unsigned char* bytes) noexcept {
    return (static_cast<std::uint32_t>(bytes[0]) << 24U) |
           (static_cast<std::uint32_t>(bytes[1]) << 16U) |
           (static_cast<std::uint32_t>(bytes[2]) << 8U) |
           static_cast<std::uint32_t>(bytes[3]);
}

void read_aiff_exact(std::istream& stream, unsigned char* destination,
                     std::size_t bytes, const std::filesystem::path& path) {
    stream.read(reinterpret_cast<char*>(destination),
                static_cast<std::streamsize>(bytes));
    if (stream.gcount() != static_cast<std::streamsize>(bytes)) {
        throw std::runtime_error("Truncated AIFF file: " + path.string());
    }
}

std::uint32_t parse_aiff_sample_rate(const unsigned char* bytes,
                                    const std::filesystem::path& path) {
    const std::uint16_t sign_and_exponent = read_be_u16(bytes);
    const std::uint16_t exponent = sign_and_exponent & 0x7fffU;
    const std::uint32_t mantissa_high = read_be_u32(bytes + 2);
    const std::uint32_t mantissa_low = read_be_u32(bytes + 6);
    if ((sign_and_exponent & 0x8000U) != 0 || exponent == 0x7fffU ||
        (mantissa_high & 0x80000000U) == 0) {
        throw std::runtime_error("Invalid AIFF sample rate: " + path.string());
    }
    const long double mantissa =
        static_cast<long double>(mantissa_high) / 2147483648.0L +
        static_cast<long double>(mantissa_low) / 9223372036854775808.0L;
    const long double sample_rate = std::ldexp(
        mantissa, static_cast<int>(exponent) - 16383);
    if (!std::isfinite(sample_rate) || sample_rate < 8000.0L ||
        sample_rate > 192000.0L) {
        throw std::runtime_error("Unsupported AIFF sample rate: " + path.string());
    }
    const long long rounded = std::llround(sample_rate);
    if (std::abs(sample_rate - static_cast<long double>(rounded)) > 0.001L) {
        throw std::runtime_error("AIFF sample rate must be an integer: " + path.string());
    }
    return static_cast<std::uint32_t>(rounded);
}

float decode_aiff_sample(const unsigned char* bytes,
                         std::uint16_t bits_per_sample) noexcept {
    if (bits_per_sample == 8) {
        const std::int8_t value = std::bit_cast<std::int8_t>(bytes[0]);
        return static_cast<float>(value) / 128.0F;
    }
    if (bits_per_sample == 16) {
        const std::int16_t value =
            std::bit_cast<std::int16_t>(read_be_u16(bytes));
        return static_cast<float>(value) / 32768.0F;
    }
    if (bits_per_sample == 24) {
        std::uint32_t encoded =
            (static_cast<std::uint32_t>(bytes[0]) << 16U) |
            (static_cast<std::uint32_t>(bytes[1]) << 8U) |
            static_cast<std::uint32_t>(bytes[2]);
        if ((encoded & 0x00800000U) != 0) {
            encoded |= 0xff000000U;
        }
        return static_cast<float>(std::bit_cast<std::int32_t>(encoded) /
                                  8388608.0);
    }
    const std::int32_t value =
        std::bit_cast<std::int32_t>(read_be_u32(bytes));
    return static_cast<float>(static_cast<double>(value) / 2147483648.0);
}

AudioBuffer read_uncompressed_aiff(std::istream& stream,
                                   const std::filesystem::path& path) {
    stream.seekg(0, std::ios::end);
    const std::streamoff file_length =
        static_cast<std::streamoff>(stream.tellg());
    if (file_length < 12) {
        throw std::runtime_error("AIFF file is too short: " + path.string());
    }
    stream.seekg(0, std::ios::beg);

    std::array<unsigned char, 12> header{};
    read_aiff_exact(stream, header.data(), header.size(), path);
    const std::uint64_t form_end =
        static_cast<std::uint64_t>(read_be_u32(header.data() + 4)) + 8U;
    if (form_end < 12 || form_end > static_cast<std::uint64_t>(file_length) ||
        std::string(reinterpret_cast<const char*>(header.data()), 4) != "FORM" ||
        std::string(reinterpret_cast<const char*>(header.data() + 8), 4) != "AIFF") {
        throw std::runtime_error("Invalid uncompressed AIFF FORM header: " +
                                 path.string());
    }

    bool have_common = false;
    bool have_sound = false;
    std::uint16_t source_channels = 0;
    std::uint16_t bits_per_sample = 0;
    std::uint32_t source_frames = 0;
    std::uint32_t sample_rate = 0;
    std::uint64_t sound_offset = 0;
    std::uint64_t sound_bytes = 0;

    for (std::uint64_t position = 12; position < form_end;) {
        if (form_end - position < 8) {
            throw std::runtime_error("Truncated AIFF chunk header: " +
                                     path.string());
        }
        stream.seekg(static_cast<std::streamoff>(position), std::ios::beg);
        std::array<unsigned char, 8> chunk_header{};
        read_aiff_exact(stream, chunk_header.data(), chunk_header.size(), path);
        const std::string chunk_id(
            reinterpret_cast<const char*>(chunk_header.data()), 4);
        const std::uint32_t chunk_length = read_be_u32(chunk_header.data() + 4);
        const std::uint64_t body = position + 8U;
        const std::uint64_t chunk_end = body + chunk_length;
        const std::uint64_t next = chunk_end + (chunk_length & 1U);
        if (chunk_end > form_end || next > form_end) {
            throw std::runtime_error("AIFF chunk exceeds the FORM boundary: " +
                                     path.string());
        }

        if (chunk_id == "COMM") {
            if (have_common || chunk_length < 18) {
                throw std::runtime_error("Invalid AIFF COMM chunk: " +
                                         path.string());
            }
            std::array<unsigned char, 18> common{};
            read_aiff_exact(stream, common.data(), common.size(), path);
            source_channels = read_be_u16(common.data());
            source_frames = read_be_u32(common.data() + 2);
            bits_per_sample = read_be_u16(common.data() + 6);
            sample_rate = parse_aiff_sample_rate(common.data() + 8, path);
            have_common = true;
        } else if (chunk_id == "SSND") {
            if (have_sound || chunk_length < 8) {
                throw std::runtime_error("Invalid AIFF SSND chunk: " +
                                         path.string());
            }
            std::array<unsigned char, 8> sound_header{};
            read_aiff_exact(stream, sound_header.data(), sound_header.size(), path);
            const std::uint32_t offset = read_be_u32(sound_header.data());
            if (offset > chunk_length - 8U) {
                throw std::runtime_error("Invalid AIFF sound offset: " +
                                         path.string());
            }
            sound_offset = body + 8U + offset;
            sound_bytes = chunk_length - 8U - offset;
            have_sound = true;
        }
        position = next;
    }

    if (!have_common || !have_sound || source_channels == 0 ||
        source_channels > 8 || source_frames == 0 ||
        (bits_per_sample != 8 && bits_per_sample != 16 &&
         bits_per_sample != 24 && bits_per_sample != 32)) {
        throw std::runtime_error("Unsupported uncompressed AIFF format: " +
                                 path.string());
    }
    if (static_cast<std::uint64_t>(source_frames) >
        static_cast<std::uint64_t>(sample_rate) * 10U) {
        throw std::runtime_error("AIFF convolution IR exceeds the 10-second import limit: " +
                                 path.string());
    }
    const std::uint32_t bytes_per_sample = bits_per_sample / 8U;
    const std::uint64_t source_frame_bytes =
        static_cast<std::uint64_t>(source_channels) * bytes_per_sample;
    const std::uint64_t required_sound_bytes =
        static_cast<std::uint64_t>(source_frames) * source_frame_bytes;
    if (sound_bytes < required_sound_bytes) {
        throw std::runtime_error("AIFF sound data is shorter than its declared frames: " +
                                 path.string());
    }

    const std::uint16_t output_channels = std::min<std::uint16_t>(source_channels, 2U);
    AudioBuffer audio{sample_rate, output_channels, {}};
    audio.interleaved.resize(static_cast<std::size_t>(source_frames) * output_channels);

    constexpr std::uint32_t block_frames = 4096;
    const std::size_t block_bytes =
        static_cast<std::size_t>(block_frames) * source_frame_bytes;
    std::vector<unsigned char> encoded(block_bytes);
    stream.seekg(static_cast<std::streamoff>(sound_offset), std::ios::beg);
    for (std::uint32_t first_frame = 0; first_frame < source_frames;) {
        const std::uint32_t frames =
            std::min(block_frames, source_frames - first_frame);
        const std::size_t bytes = static_cast<std::size_t>(frames) *
                                  static_cast<std::size_t>(source_frame_bytes);
        read_aiff_exact(stream, encoded.data(), bytes, path);
        for (std::uint32_t frame = 0; frame < frames; ++frame) {
            for (std::uint16_t channel = 0; channel < output_channels; ++channel) {
                const std::size_t sample_index =
                    (static_cast<std::size_t>(frame) * source_channels + channel) *
                    bytes_per_sample;
                const float sample = decode_aiff_sample(
                    encoded.data() + sample_index, bits_per_sample);
                if (!std::isfinite(sample)) {
                    throw std::runtime_error("AIFF contains a non-finite sample: " +
                                             path.string());
                }
                audio.interleaved[
                    static_cast<std::size_t>(first_frame + frame) * output_channels +
                    channel] = sample;
            }
        }
        first_frame += frames;
    }
    return audio;
}

void write_u16(std::ostream& stream, std::uint16_t value) {
    const std::array<unsigned char, 2> bytes{
        static_cast<unsigned char>(value & 0xffU),
        static_cast<unsigned char>((value >> 8U) & 0xffU),
    };
    stream.write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
}

void write_u32(std::ostream& stream, std::uint32_t value) {
    const std::array<unsigned char, 4> bytes{
        static_cast<unsigned char>(value & 0xffU),
        static_cast<unsigned char>((value >> 8U) & 0xffU),
        static_cast<unsigned char>((value >> 16U) & 0xffU),
        static_cast<unsigned char>((value >> 24U) & 0xffU),
    };
    stream.write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
}

void require_read(std::istream& stream, char* destination, std::streamsize bytes, const std::filesystem::path& path) {
    stream.read(destination, bytes);
    if (stream.gcount() != bytes) {
        throw std::runtime_error("Unexpected end of WAV file: " + path.string());
    }
}

} // namespace

AudioBuffer read_wav(const std::filesystem::path& path) {
    std::ifstream stream(path, std::ios::binary);
    if (!stream) {
        throw std::runtime_error("Could not open WAV file: " + path.string());
    }
    std::array<char, 12> header{};
    require_read(stream, header.data(), static_cast<std::streamsize>(header.size()), path);
    if (std::string(header.data(), 4) != "RIFF" || std::string(header.data() + 8, 4) != "WAVE") {
        throw std::runtime_error("Only little-endian RIFF/WAVE files are supported: " + path.string());
    }

    std::uint16_t format = 0;
    std::uint16_t channels = 0;
    std::uint32_t sample_rate = 0;
    std::uint16_t block_align = 0;
    std::uint16_t bits_per_sample = 0;
    std::vector<unsigned char> data;
    bool have_format = false;
    bool have_data = false;

    while (stream) {
        std::array<unsigned char, 8> chunk_header{};
        stream.read(reinterpret_cast<char*>(chunk_header.data()), static_cast<std::streamsize>(chunk_header.size()));
        if (stream.gcount() == 0) {
            break;
        }
        if (stream.gcount() != static_cast<std::streamsize>(chunk_header.size())) {
            throw std::runtime_error("Truncated WAV chunk header: " + path.string());
        }
        const std::string chunk_id(reinterpret_cast<const char*>(chunk_header.data()), 4);
        const std::uint32_t chunk_size = read_u32(chunk_header.data() + 4);
        if (chunk_id == "fmt ") {
            if (chunk_size < 16 || chunk_size > 65536) {
                throw std::runtime_error("Unsupported WAV format chunk size: " + path.string());
            }
            std::vector<unsigned char> fmt(chunk_size);
            require_read(stream, reinterpret_cast<char*>(fmt.data()), static_cast<std::streamsize>(fmt.size()), path);
            format = read_u16(fmt.data());
            channels = read_u16(fmt.data() + 2);
            sample_rate = read_u32(fmt.data() + 4);
            block_align = read_u16(fmt.data() + 12);
            bits_per_sample = read_u16(fmt.data() + 14);
            have_format = true;
        } else if (chunk_id == "data") {
            data.resize(chunk_size);
            require_read(stream, reinterpret_cast<char*>(data.data()), static_cast<std::streamsize>(data.size()), path);
            have_data = true;
        } else {
            stream.seekg(static_cast<std::streamoff>(chunk_size), std::ios::cur);
            if (!stream) {
                throw std::runtime_error("Invalid WAV chunk size: " + path.string());
            }
        }
        if ((chunk_size & 1U) != 0U) {
            stream.seekg(1, std::ios::cur);
        }
    }

    if (!have_format || !have_data || channels == 0 || channels > 8 || sample_rate < 8000 || sample_rate > 192000) {
        throw std::runtime_error("Missing or unsupported WAV format/data: " + path.string());
    }
    const bool pcm = format == 1 && (bits_per_sample == 16 || bits_per_sample == 24 || bits_per_sample == 32);
    const bool float32 = format == 3 && bits_per_sample == 32;
    if (!pcm && !float32) {
        throw std::runtime_error("WAV must be PCM 16/24/32-bit or IEEE float32: " + path.string());
    }
    const std::uint16_t bytes_per_sample = static_cast<std::uint16_t>(bits_per_sample / 8);
    const std::uint16_t expected_align = static_cast<std::uint16_t>(channels * bytes_per_sample);
    if (block_align != expected_align || block_align == 0) {
        throw std::runtime_error("Invalid WAV block alignment: " + path.string());
    }
    const std::size_t unaligned_bytes = data.size() % block_align;
    if (unaligned_bytes != 0) {
        // A small number of PCM writers include the RIFF word-padding byte in
        // the data chunk length. Accept only one terminal zero byte; reject
        // incomplete samples or frames of any other shape.
        if (unaligned_bytes != 1 || data.empty() || data.back() != 0 || !pcm) {
            throw std::runtime_error("Invalid WAV block alignment: " + path.string());
        }
        data.pop_back();
    }

    AudioBuffer audio{sample_rate, channels, {}};
    audio.interleaved.resize(data.size() / bytes_per_sample);
    for (std::size_t i = 0, offset = 0; i < audio.interleaved.size(); ++i, offset += bytes_per_sample) {
        float sample = 0.0F;
        if (float32) {
            sample = std::bit_cast<float>(read_u32(data.data() + offset));
        } else if (bits_per_sample == 16) {
            const auto value = static_cast<std::int16_t>(read_u16(data.data() + offset));
            sample = static_cast<float>(value) / 32768.0F;
        } else if (bits_per_sample == 24) {
            std::int32_t value = static_cast<std::int32_t>(data[offset]) |
                                 (static_cast<std::int32_t>(data[offset + 1]) << 8U) |
                                 (static_cast<std::int32_t>(data[offset + 2]) << 16U);
            if ((value & 0x00800000) != 0) {
                value |= static_cast<std::int32_t>(0xff000000U);
            }
            sample = static_cast<float>(value) / 8388608.0F;
        } else {
            const auto value = static_cast<std::int32_t>(read_u32(data.data() + offset));
            sample = static_cast<float>(static_cast<double>(value) / 2147483648.0);
        }
        if (!std::isfinite(sample)) {
            throw std::runtime_error("WAV contains a non-finite audio sample: " + path.string());
        }
        audio.interleaved[i] = sample;
    }
    return audio;
}

static AudioBuffer decode_ir_wav(std::span<const std::byte> bytes, bool convolution) {
    if (bytes.size() < 44U || bytes.size() > kMaximumCabinetIrWavBytes) {
        throw std::runtime_error("Cabinet IR WAV must be 44 bytes–16 MiB");
    }
    const auto* const data = reinterpret_cast<const unsigned char*>(bytes.data());
    const auto chunk_name = [data, byte_length = bytes.size()](
                                std::size_t offset,
                                std::string_view expected) noexcept {
        return offset <= byte_length && expected.size() <= byte_length - offset &&
               std::string_view(reinterpret_cast<const char*>(data + offset),
                                expected.size()) == expected;
    };
    if (!chunk_name(0U, "RIFF") || !chunk_name(8U, "WAVE")) {
        throw std::runtime_error("Cabinet IR must be a little-endian RIFF/WAVE file");
    }
    const std::uint64_t riff_end =
        static_cast<std::uint64_t>(read_u32(data + 4U)) + 8U;
    if (riff_end != bytes.size() || riff_end < 12U) {
        throw std::runtime_error("Cabinet IR WAV RIFF length is invalid");
    }

    std::uint16_t format = 0U;
    std::uint16_t channels = 0U;
    std::uint32_t sample_rate = 0U;
    std::uint16_t block_align = 0U;
    std::uint16_t bits_per_sample = 0U;
    std::size_t sample_data_offset = 0U;
    std::size_t sample_data_bytes = 0U;
    bool have_format = false;
    bool have_data = false;

    for (std::uint64_t position = 12U; position < riff_end;) {
        if (riff_end - position < 8U) {
            throw std::runtime_error("Cabinet IR WAV has a truncated chunk header");
        }
        const auto offset = static_cast<std::size_t>(position);
        const std::uint32_t chunk_size = read_u32(data + offset + 4U);
        const std::uint64_t body = position + 8U;
        const std::uint64_t chunk_end = body + chunk_size;
        const std::uint64_t next = chunk_end + (chunk_size & 1U);
        if (chunk_end > riff_end || next > riff_end) {
            throw std::runtime_error("Cabinet IR WAV chunk exceeds the RIFF boundary");
        }
        if (chunk_name(offset, "fmt ")) {
            if (have_format || chunk_size < 16U || chunk_size > 65536U) {
                throw std::runtime_error("Cabinet IR WAV format chunk is invalid");
            }
            const auto* const format_data = data + static_cast<std::size_t>(body);
            format = read_u16(format_data);
            channels = read_u16(format_data + 2U);
            sample_rate = read_u32(format_data + 4U);
            block_align = read_u16(format_data + 12U);
            bits_per_sample = read_u16(format_data + 14U);
            have_format = true;
        } else if (chunk_name(offset, "data")) {
            if (have_data) {
                throw std::runtime_error("Cabinet IR WAV contains multiple data chunks");
            }
            sample_data_offset = static_cast<std::size_t>(body);
            sample_data_bytes = chunk_size;
            have_data = true;
        }
        position = next;
    }

    const bool pcm = format == 1U &&
        (bits_per_sample == 16U || bits_per_sample == 24U ||
         bits_per_sample == 32U);
    const bool float32 = format == 3U && bits_per_sample == 32U;
    if (!have_format || !have_data || channels == 0U || channels > (convolution ? 8U : 2U) ||
        sample_rate < 8000U || sample_rate > 192000U || (!pcm && !float32)) {
        throw std::runtime_error("Cabinet IR WAV format is unsupported");
    }
    const std::uint16_t bytes_per_sample =
        static_cast<std::uint16_t>(bits_per_sample / 8U);
    const std::uint16_t expected_align =
        static_cast<std::uint16_t>(channels * bytes_per_sample);
    if (block_align != expected_align || block_align == 0U ||
        sample_data_bytes == 0U || sample_data_bytes % block_align != 0U) {
        throw std::runtime_error("Cabinet IR WAV sample alignment is invalid");
    }
    const std::size_t source_frames = sample_data_bytes / block_align;
    if (source_frames == 0U ||
        source_frames > static_cast<std::uint64_t>(sample_rate) * (convolution ? 10U : 2U)) {
        throw std::runtime_error(convolution ? "Convolution IR WAV exceeds ten seconds" : "Cabinet IR WAV duration exceeds two seconds");
    }

    AudioBuffer audio{sample_rate, channels, {}};
    audio.interleaved.resize(source_frames * channels);
    for (std::size_t index = 0U, offset = sample_data_offset;
         index < audio.interleaved.size(); ++index, offset += bytes_per_sample) {
        float sample = 0.0F;
        if (float32) {
            sample = std::bit_cast<float>(read_u32(data + offset));
        } else if (bits_per_sample == 16U) {
            sample = static_cast<float>(std::bit_cast<std::int16_t>(
                read_u16(data + offset))) / 32768.0F;
        } else if (bits_per_sample == 24U) {
            std::int32_t value = static_cast<std::int32_t>(data[offset]) |
                (static_cast<std::int32_t>(data[offset + 1U]) << 8U) |
                (static_cast<std::int32_t>(data[offset + 2U]) << 16U);
            if ((value & 0x00800000) != 0) {
                value |= static_cast<std::int32_t>(0xff000000U);
            }
            sample = static_cast<float>(value) / 8388608.0F;
        } else {
            sample = static_cast<float>(static_cast<double>(
                std::bit_cast<std::int32_t>(read_u32(data + offset))) /
                2147483648.0);
        }
        if (!std::isfinite(sample) || std::abs(sample) > 16.0F) {
            throw std::runtime_error("Cabinet IR WAV contains an invalid sample");
        }
        audio.interleaved[index] = sample;
    }
    return audio;
}

AudioBuffer decode_cabinet_ir_wav(std::span<const std::byte> bytes) {
    return decode_ir_wav(bytes, false);
}

AudioBuffer decode_convolution_ir_wav(std::span<const std::byte> bytes) {
    return decode_ir_wav(bytes, true);
}

AudioBuffer read_convolution_ir(const std::filesystem::path& path) {
    std::ifstream stream(path, std::ios::binary);
    if (!stream) {
        throw std::runtime_error("Could not open convolution IR: " + path.string());
    }
    std::array<char, 12> header{};
    stream.read(header.data(), static_cast<std::streamsize>(header.size()));
    if (stream.gcount() != static_cast<std::streamsize>(header.size())) {
        throw std::runtime_error("Convolution IR file is too short: " + path.string());
    }
    const std::string container(header.data(), 4);
    const std::string form_type(header.data() + 8, 4);
    if (container == "RIFF" && form_type == "WAVE") {
        return read_wav(path);
    }
    if (container == "FORM" && form_type == "AIFF") {
        stream.seekg(0, std::ios::beg);
        return read_uncompressed_aiff(stream, path);
    }
    if (container == "FORM" && form_type == "AIFC") {
        throw std::runtime_error("Compressed AIFF-C is not supported for convolution IRs: " +
                                 path.string());
    }
    throw std::runtime_error(
        "Convolution IR must be WAV or uncompressed AIFF/AIF; Ogg Opus import is "
        "currently browser-only: " + path.string());
}

void write_wav_float32(const std::filesystem::path& path, const AudioBuffer& audio) {
    if (audio.sample_rate < 8000 || audio.sample_rate > 192000 || audio.channels == 0 || audio.channels > 8 ||
        audio.interleaved.empty() || audio.interleaved.size() % audio.channels != 0) {
        throw std::invalid_argument("Invalid audio buffer for WAV output");
    }
    const std::uint64_t data_bytes_64 = static_cast<std::uint64_t>(audio.interleaved.size()) * sizeof(float);
    if (data_bytes_64 > std::numeric_limits<std::uint32_t>::max() - 36U) {
        throw std::length_error("WAV output exceeds RIFF size limit");
    }
    const auto data_bytes = static_cast<std::uint32_t>(data_bytes_64);
    std::ofstream stream(path, std::ios::binary | std::ios::trunc);
    if (!stream) {
        throw std::runtime_error("Could not create WAV file: " + path.string());
    }
    stream.write("RIFF", 4);
    write_u32(stream, 36U + data_bytes);
    stream.write("WAVEfmt ", 8);
    write_u32(stream, 16U);
    write_u16(stream, 3U);
    write_u16(stream, audio.channels);
    write_u32(stream, audio.sample_rate);
    write_u32(stream, audio.sample_rate * audio.channels * static_cast<std::uint32_t>(sizeof(float)));
    write_u16(stream, static_cast<std::uint16_t>(audio.channels * sizeof(float)));
    write_u16(stream, 32U);
    stream.write("data", 4);
    write_u32(stream, data_bytes);
    for (float sample : audio.interleaved) {
        write_u32(stream, std::bit_cast<std::uint32_t>(sample));
    }
    if (!stream) {
        throw std::runtime_error("Failed while writing WAV file: " + path.string());
    }
}

} // namespace tabletfx
