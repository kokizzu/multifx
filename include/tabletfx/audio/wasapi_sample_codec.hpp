#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <span>

namespace tabletfx::audio::detail {

struct WasapiSampleFormat final {
    std::uint16_t bits_per_sample = 0U;
    bool is_float = false;
};

[[nodiscard]] constexpr bool wasapi_sample_format_supported(
    const WasapiSampleFormat format) noexcept {
    if (format.is_float) return format.bits_per_sample == 32U;
    return format.bits_per_sample == 8U || format.bits_per_sample == 16U ||
           format.bits_per_sample == 24U || format.bits_per_sample == 32U;
}

[[nodiscard]] constexpr std::size_t wasapi_sample_bytes(
    const WasapiSampleFormat format) noexcept {
    return wasapi_sample_format_supported(format)
        ? static_cast<std::size_t>(format.bits_per_sample / 8U) : 0U;
}

[[nodiscard]] inline float wasapi_decode_validated_sample(
    const std::byte* source, const WasapiSampleFormat format) noexcept {
    if (format.is_float) {
        float value = 0.0F;
        std::memcpy(&value, source, sizeof(value));
        return std::isfinite(value) ? value : 0.0F;
    }

    switch (format.bits_per_sample) {
    case 8U: {
        const auto value = static_cast<unsigned char>(*source);
        return (static_cast<float>(value) - 128.0F) / 128.0F;
    }
    case 16U: {
        std::int16_t value = 0;
        std::memcpy(&value, source, sizeof(value));
        return static_cast<float>(value) / 32768.0F;
    }
    case 24U: {
        const auto* const bytes = reinterpret_cast<const unsigned char*>(source);
        std::int32_t value = static_cast<std::int32_t>(bytes[0]) |
                             (static_cast<std::int32_t>(bytes[1]) << 8U) |
                             (static_cast<std::int32_t>(bytes[2]) << 16U);
        if ((value & 0x00800000) != 0) {
            value |= static_cast<std::int32_t>(0xff000000U);
        }
        return static_cast<float>(value) / 8388608.0F;
    }
    case 32U: {
        std::int32_t value = 0;
        std::memcpy(&value, source, sizeof(value));
        return static_cast<float>(static_cast<double>(value) / 2147483648.0);
    }
    default:
        return 0.0F;
    }
}

[[nodiscard]] inline float wasapi_decode_sample(
    const std::byte* source, const WasapiSampleFormat format) noexcept {
    if (source == nullptr || !wasapi_sample_format_supported(format)) return 0.0F;
    return wasapi_decode_validated_sample(source, format);
}

inline void wasapi_encode_validated_sample(
    std::byte* destination, const WasapiSampleFormat format,
    float sample) noexcept {
    if (!std::isfinite(sample)) sample = 0.0F;
    if (format.is_float) {
        std::memcpy(destination, &sample, sizeof(sample));
        return;
    }

    const float bounded = std::clamp(sample, -1.0F, 1.0F);
    switch (format.bits_per_sample) {
    case 8U: {
        const auto value = static_cast<unsigned char>(std::clamp(
            static_cast<long>(std::lround(bounded * 127.0F + 128.0F)), 0L, 255L));
        std::memcpy(destination, &value, sizeof(value));
        break;
    }
    case 16U: {
        const auto value = static_cast<std::int16_t>(std::clamp(
            static_cast<long>(std::lround(bounded * 32768.0F)), -32768L, 32767L));
        std::memcpy(destination, &value, sizeof(value));
        break;
    }
    case 24U: {
        const long long quantized = std::clamp(
            std::llround(static_cast<double>(bounded) * 8388608.0),
            -8388608LL, 8388607LL);
        const auto value = static_cast<std::int32_t>(quantized);
        auto* const bytes = reinterpret_cast<unsigned char*>(destination);
        const auto unsigned_value = static_cast<std::uint32_t>(value);
        bytes[0] = static_cast<unsigned char>(unsigned_value & 0xffU);
        bytes[1] = static_cast<unsigned char>((unsigned_value >> 8U) & 0xffU);
        bytes[2] = static_cast<unsigned char>((unsigned_value >> 16U) & 0xffU);
        break;
    }
    case 32U: {
        const auto value = static_cast<std::int32_t>(std::clamp(
            static_cast<double>(bounded) * 2147483648.0,
            -2147483648.0, 2147483647.0));
        std::memcpy(destination, &value, sizeof(value));
        break;
    }
    default:
        break;
    }
}

inline void wasapi_encode_sample(std::byte* destination,
                                 const WasapiSampleFormat format,
                                 float sample) noexcept {
    if (destination == nullptr || !wasapi_sample_format_supported(format)) return;
    wasapi_encode_validated_sample(destination, format, sample);
}

[[nodiscard]] inline bool wasapi_decode_interleaved(
    const std::span<const std::byte> source, const std::span<float> destination,
    const WasapiSampleFormat format, const std::uint16_t channels,
    const std::size_t frames) noexcept {
    const std::size_t sample_bytes = wasapi_sample_bytes(format);
    if (sample_bytes == 0U || channels == 0U ||
        frames > std::numeric_limits<std::size_t>::max() / channels) {
        return false;
    }
    const std::size_t samples = frames * channels;
    if (samples > source.size() / sample_bytes || samples > destination.size() ||
        (samples > 0U &&
         (source.data() == nullptr || destination.data() == nullptr))) {
        return false;
    }
    for (std::size_t sample = 0U; sample < samples; ++sample) {
        destination[sample] = wasapi_decode_validated_sample(
            source.data() + sample * sample_bytes, format);
    }
    return true;
}

[[nodiscard]] inline bool wasapi_encode_interleaved(
    const std::span<const float> source, const std::span<std::byte> destination,
    const WasapiSampleFormat format, const std::uint16_t channels,
    const std::size_t frames) noexcept {
    const std::size_t sample_bytes = wasapi_sample_bytes(format);
    if (sample_bytes == 0U || channels == 0U ||
        frames > std::numeric_limits<std::size_t>::max() / channels) {
        return false;
    }
    const std::size_t samples = frames * channels;
    if (samples > source.size() || samples > destination.size() / sample_bytes ||
        (samples > 0U &&
         (source.data() == nullptr || destination.data() == nullptr))) {
        return false;
    }
    for (std::size_t sample = 0U; sample < samples; ++sample) {
        wasapi_encode_validated_sample(
            destination.data() + sample * sample_bytes, format, source[sample]);
    }
    return true;
}

} // namespace tabletfx::audio::detail
