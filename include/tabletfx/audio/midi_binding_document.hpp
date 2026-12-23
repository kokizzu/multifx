#pragma once

#include "tabletfx/audio/midi_controller.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <span>
#include <string>
#include <system_error>

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <cerrno>
#include <fcntl.h>
#include <unistd.h>
#endif

namespace tabletfx::audio::midi {

// Version-2 bounded binary document: 8-byte magic, little-endian uint16
// version/count, little-endian CRC-32 of the payload, then fixed 8-byte
// records. Each record is kind, channel, number, target kind, and uint32 ID.
// Version 1 documents with preset and pedal targets remain readable.
// Encoding/decoding has no dynamic allocation and is intended for a host's
// serialized control thread. File helpers are bounded control-thread work and
// must never be called from the audio callback.
inline constexpr std::size_t kMidiBindingDocumentHeaderBytes = 16U;
inline constexpr std::size_t kMidiBindingDocumentRecordBytes = 8U;
inline constexpr std::size_t kMidiBindingDocumentMaximumBytes =
    kMidiBindingDocumentHeaderBytes +
    kMaximumBindings * kMidiBindingDocumentRecordBytes;
inline constexpr std::uint16_t kMidiBindingDocumentLegacyVersion = 1U;
inline constexpr std::uint16_t kMidiBindingDocumentVersion = 2U;
inline constexpr std::array<std::uint8_t, 8U> kMidiBindingDocumentMagic{
    'T', 'F', 'X', 'M', 'I', 'D', 'I', 0U};

enum class BindingDocumentStatus : std::uint8_t {
    ok,
    output_too_small,
    input_too_large,
    malformed,
    unsupported_version,
    checksum_mismatch,
    invalid_binding,
    conflicting_binding,
    duplicate_binding,
    capacity_exceeded,
    invalid_file_path,
    file_not_found,
    file_read_error,
    file_write_error,
    file_replace_error,
};

[[nodiscard]] inline constexpr std::size_t midi_binding_document_size(
    std::size_t count) noexcept {
    return count <= kMaximumBindings
        ? kMidiBindingDocumentHeaderBytes +
              count * kMidiBindingDocumentRecordBytes
        : 0U;
}

[[nodiscard]] inline constexpr std::uint32_t midi_binding_crc32(
    std::span<const std::uint8_t> bytes) noexcept {
    std::uint32_t crc = 0xffffffffU;
    for (const auto byte : bytes) {
        crc ^= byte;
        for (std::uint8_t bit = 0U; bit < 8U; ++bit) {
            const auto mask = static_cast<std::uint32_t>(
                0U - static_cast<std::uint32_t>(crc & 1U));
            crc = (crc >> 1U) ^ (0xedb88320U & mask);
        }
    }
    return ~crc;
}

[[nodiscard]] inline constexpr std::uint16_t midi_document_read_u16(
    std::span<const std::uint8_t> bytes, std::size_t offset) noexcept {
    return static_cast<std::uint16_t>(bytes[offset]) |
           static_cast<std::uint16_t>(
               static_cast<std::uint16_t>(bytes[offset + 1U]) << 8U);
}

[[nodiscard]] inline constexpr std::uint32_t midi_document_read_u32(
    std::span<const std::uint8_t> bytes, std::size_t offset) noexcept {
    return static_cast<std::uint32_t>(bytes[offset]) |
           (static_cast<std::uint32_t>(bytes[offset + 1U]) << 8U) |
           (static_cast<std::uint32_t>(bytes[offset + 2U]) << 16U) |
           (static_cast<std::uint32_t>(bytes[offset + 3U]) << 24U);
}

inline constexpr void midi_document_write_u16(std::span<std::uint8_t> bytes,
                                               std::size_t offset,
                                               std::uint16_t value) noexcept {
    bytes[offset] = static_cast<std::uint8_t>(value & 0xffU);
    bytes[offset + 1U] = static_cast<std::uint8_t>((value >> 8U) & 0xffU);
}

inline constexpr void midi_document_write_u32(std::span<std::uint8_t> bytes,
                                               std::size_t offset,
                                               std::uint32_t value) noexcept {
    bytes[offset] = static_cast<std::uint8_t>(value & 0xffU);
    bytes[offset + 1U] = static_cast<std::uint8_t>((value >> 8U) & 0xffU);
    bytes[offset + 2U] = static_cast<std::uint8_t>((value >> 16U) & 0xffU);
    bytes[offset + 3U] = static_cast<std::uint8_t>((value >> 24U) & 0xffU);
}

[[nodiscard]] inline constexpr bool midi_binding_less(
    const Binding& left, const Binding& right) noexcept {
    const auto left_target_kind = static_cast<std::uint8_t>(left.target.kind);
    const auto right_target_kind = static_cast<std::uint8_t>(right.target.kind);
    if (left_target_kind != right_target_kind) {
        return left_target_kind < right_target_kind;
    }
    if (left.target.id != right.target.id) return left.target.id < right.target.id;
    const auto left_kind = static_cast<std::uint8_t>(left.kind);
    const auto right_kind = static_cast<std::uint8_t>(right.kind);
    if (left_kind != right_kind) return left_kind < right_kind;
    if (left.channel != right.channel) return left.channel < right.channel;
    return left.number < right.number;
}

[[nodiscard]] inline BindingDocumentStatus encode_midi_binding_document(
    const BindingSet& bindings, std::span<std::uint8_t> output,
    std::size_t& bytes_written) noexcept {
    const auto count = bindings.size();
    const auto required = midi_binding_document_size(count);
    if (required == 0U) return BindingDocumentStatus::capacity_exceeded;
    if (output.size() < required) return BindingDocumentStatus::output_too_small;

    std::array<Binding, kMaximumBindings> ordered{};
    for (std::size_t index = 0U; index < count; ++index) {
        ordered[index] = bindings[index];
        if (!ordered[index].valid()) return BindingDocumentStatus::invalid_binding;
        for (std::size_t previous = 0U; previous < index; ++previous) {
            if (ordered[index].target == ordered[previous].target) {
                return BindingDocumentStatus::duplicate_binding;
            }
            if (ordered[index].same_source(ordered[previous])) {
                return BindingDocumentStatus::conflicting_binding;
            }
        }
    }

    // The fixed-size insertion sort avoids allocator use and makes serialized
    // bytes independent of assignment order.
    for (std::size_t index = 1U; index < count; ++index) {
        const auto value = ordered[index];
        auto position = index;
        while (position > 0U && midi_binding_less(value, ordered[position - 1U])) {
            ordered[position] = ordered[position - 1U];
            --position;
        }
        ordered[position] = value;
    }

    std::fill(output.begin(), output.begin() +
              static_cast<std::ptrdiff_t>(required), 0U);
    for (std::size_t index = 0U; index < kMidiBindingDocumentMagic.size(); ++index) {
        output[index] = kMidiBindingDocumentMagic[index];
    }
    midi_document_write_u16(output, 8U, kMidiBindingDocumentVersion);
    midi_document_write_u16(output, 10U, static_cast<std::uint16_t>(count));

    auto offset = kMidiBindingDocumentHeaderBytes;
    for (std::size_t index = 0U; index < count; ++index) {
        const auto& binding = ordered[index];
        output[offset] = static_cast<std::uint8_t>(binding.kind);
        output[offset + 1U] = binding.channel;
        output[offset + 2U] = binding.number;
        output[offset + 3U] = static_cast<std::uint8_t>(binding.target.kind);
        midi_document_write_u32(output, offset + 4U, binding.target.id);
        offset += kMidiBindingDocumentRecordBytes;
    }
    const auto payload = std::span<const std::uint8_t>(
        output.data() + kMidiBindingDocumentHeaderBytes,
        required - kMidiBindingDocumentHeaderBytes);
    midi_document_write_u32(output, 12U, midi_binding_crc32(payload));
    bytes_written = required;
    return BindingDocumentStatus::ok;
}

[[nodiscard]] inline BindingDocumentStatus decode_midi_binding_document(
    std::span<const std::uint8_t> input, BindingSet& output) noexcept {
    if (input.size() > kMidiBindingDocumentMaximumBytes) {
        return BindingDocumentStatus::input_too_large;
    }
    if (input.size() < kMidiBindingDocumentHeaderBytes) {
        return BindingDocumentStatus::malformed;
    }
    for (std::size_t index = 0U; index < kMidiBindingDocumentMagic.size(); ++index) {
        if (input[index] != kMidiBindingDocumentMagic[index]) {
            return BindingDocumentStatus::malformed;
        }
    }
    const auto version = midi_document_read_u16(input, 8U);
    if (version != kMidiBindingDocumentLegacyVersion &&
        version != kMidiBindingDocumentVersion) {
        return BindingDocumentStatus::unsupported_version;
    }

    const auto count = static_cast<std::size_t>(midi_document_read_u16(input, 10U));
    if (count > kMaximumBindings) return BindingDocumentStatus::capacity_exceeded;
    if (version == kMidiBindingDocumentLegacyVersion &&
        count > kLegacyMaximumBindings) {
        return BindingDocumentStatus::capacity_exceeded;
    }
    const auto expected = midi_binding_document_size(count);
    if (input.size() != expected) return BindingDocumentStatus::malformed;
    const auto payload = input.subspan(kMidiBindingDocumentHeaderBytes);
    if (midi_document_read_u32(input, 12U) != midi_binding_crc32(payload)) {
        return BindingDocumentStatus::checksum_mismatch;
    }

    BindingSet candidate;
    auto offset = kMidiBindingDocumentHeaderBytes;
    for (std::size_t index = 0U; index < count; ++index) {
        const auto kind = static_cast<MessageKind>(input[offset]);
        const auto channel = input[offset + 1U];
        const auto number = input[offset + 2U];
        const auto target_kind = static_cast<TargetKind>(input[offset + 3U]);
        const auto target_id = midi_document_read_u32(input, offset + 4U);
        if (version == kMidiBindingDocumentLegacyVersion &&
            target_kind != TargetKind::preset_slot &&
            target_kind != TargetKind::pedal) {
            return BindingDocumentStatus::invalid_binding;
        }
        const Binding binding{
            Target{target_kind, target_id}, kind, channel, number, true};
        if (!binding.valid()) return BindingDocumentStatus::invalid_binding;
        const auto status = candidate.assign(binding);
        if (status == BindingStatus::conflict) {
            return BindingDocumentStatus::conflicting_binding;
        }
        if (status == BindingStatus::capacity) {
            return BindingDocumentStatus::capacity_exceeded;
        }
        if (status != BindingStatus::assigned) {
            return BindingDocumentStatus::invalid_binding;
        }
        if (candidate.size() != index + 1U) {
            return BindingDocumentStatus::duplicate_binding;
        }
        offset += kMidiBindingDocumentRecordBytes;
    }

    output = candidate;
    return BindingDocumentStatus::ok;
}

namespace detail {

[[nodiscard]] inline std::filesystem::path midi_binding_temporary_path(
    const std::filesystem::path& destination) {
    static std::atomic<std::uint64_t> counter{0U};
#if defined(_WIN32)
    const auto process_id = static_cast<std::uint64_t>(::GetCurrentProcessId());
#else
    const auto process_id = static_cast<std::uint64_t>(::getpid());
#endif
    const auto suffix = ".tmp." + std::to_string(process_id) + "." +
        std::to_string(counter.fetch_add(1U, std::memory_order_relaxed));
    auto temporary = destination;
    temporary += std::filesystem::path(suffix);
    return temporary;
}

inline void remove_midi_binding_temporary(
    const std::filesystem::path& path) noexcept {
#if defined(_WIN32)
    (void)::DeleteFileW(path.c_str());
#else
    (void)::unlink(path.c_str());
#endif
}

[[nodiscard]] inline BindingDocumentStatus write_midi_binding_document_atomic(
    const std::filesystem::path& destination,
    std::span<const std::uint8_t> bytes) {
    if (destination.empty() || destination.filename().empty()) {
        return BindingDocumentStatus::invalid_file_path;
    }

    const auto parent = destination.parent_path();
    if (!parent.empty()) {
        std::error_code error;
        std::filesystem::create_directories(parent, error);
        if (error) return BindingDocumentStatus::file_write_error;
    }

    for (unsigned attempt = 0U; attempt < 32U; ++attempt) {
        const auto temporary = midi_binding_temporary_path(destination);
#if defined(_WIN32)
        const auto handle = ::CreateFileW(
            temporary.c_str(), GENERIC_WRITE, 0U, nullptr, CREATE_NEW,
            FILE_ATTRIBUTE_NORMAL, nullptr);
        if (handle == INVALID_HANDLE_VALUE) {
            const auto error = ::GetLastError();
            if (error == ERROR_FILE_EXISTS || error == ERROR_ALREADY_EXISTS) {
                continue;
            }
            return BindingDocumentStatus::file_write_error;
        }

        DWORD written = 0U;
        const auto write_ok = ::WriteFile(
            handle, bytes.data(), static_cast<DWORD>(bytes.size()),
            &written, nullptr) != 0 &&
            static_cast<std::size_t>(written) == bytes.size();
        const auto flush_ok = write_ok && ::FlushFileBuffers(handle) != 0;
        const auto close_ok = ::CloseHandle(handle) != 0;
        if (!write_ok || !flush_ok || !close_ok) {
            remove_midi_binding_temporary(temporary);
            return BindingDocumentStatus::file_write_error;
        }

        if (::MoveFileExW(temporary.c_str(), destination.c_str(),
                MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) == 0) {
            remove_midi_binding_temporary(temporary);
            return BindingDocumentStatus::file_replace_error;
        }
        return BindingDocumentStatus::ok;
#else
        const auto descriptor = ::open(
            temporary.c_str(), O_WRONLY | O_CREAT | O_EXCL, 0600);
        if (descriptor < 0) {
            if (errno == EEXIST) continue;
            return BindingDocumentStatus::file_write_error;
        }

        std::size_t offset = 0U;
        bool write_ok = true;
        while (offset < bytes.size()) {
            const auto written = ::write(
                descriptor, bytes.data() + offset, bytes.size() - offset);
            if (written < 0 && errno == EINTR) continue;
            if (written <= 0) {
                write_ok = false;
                break;
            }
            offset += static_cast<std::size_t>(written);
        }
        const auto flush_ok = write_ok && ::fsync(descriptor) == 0;
        const auto close_ok = ::close(descriptor) == 0;
        if (!write_ok || !flush_ok || !close_ok) {
            remove_midi_binding_temporary(temporary);
            return BindingDocumentStatus::file_write_error;
        }

        if (std::rename(temporary.c_str(), destination.c_str()) != 0) {
            remove_midi_binding_temporary(temporary);
            return BindingDocumentStatus::file_replace_error;
        }
        return BindingDocumentStatus::ok;
#endif
    }
    return BindingDocumentStatus::file_write_error;
}

}  // namespace detail

// Bounded file load for a serialized host/control thread. The temporary buffer
// includes one sentinel byte so files larger than the canonical 1,552-byte
// format are rejected without allocating based on filesystem metadata.
[[nodiscard]] inline BindingDocumentStatus load_midi_binding_document_file(
    const std::filesystem::path& path, BindingSet& output) {
    if (path.empty() || path.filename().empty()) {
        return BindingDocumentStatus::invalid_file_path;
    }
    std::array<std::uint8_t, kMidiBindingDocumentMaximumBytes + 1U> bytes{};
    std::size_t length = 0U;
#if defined(_WIN32)
    const auto handle = ::CreateFileW(
        path.c_str(), GENERIC_READ,
        FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, nullptr,
        OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (handle == INVALID_HANDLE_VALUE) {
        const auto error = ::GetLastError();
        return error == ERROR_FILE_NOT_FOUND || error == ERROR_PATH_NOT_FOUND
            ? BindingDocumentStatus::file_not_found
            : BindingDocumentStatus::file_read_error;
    }

    bool read_ok = true;
    while (length < bytes.size()) {
        DWORD count = 0U;
        const auto requested = static_cast<DWORD>(bytes.size() - length);
        if (::ReadFile(handle, bytes.data() + length, requested,
                       &count, nullptr) == 0) {
            read_ok = false;
            break;
        }
        if (count == 0U) break;
        length += static_cast<std::size_t>(count);
    }
    const auto close_ok = ::CloseHandle(handle) != 0;
    if (!read_ok || !close_ok) return BindingDocumentStatus::file_read_error;
#else
    const auto descriptor = ::open(path.c_str(), O_RDONLY);
    if (descriptor < 0) {
        return errno == ENOENT
            ? BindingDocumentStatus::file_not_found
            : BindingDocumentStatus::file_read_error;
    }

    bool read_ok = true;
    while (length < bytes.size()) {
        const auto count = ::read(
            descriptor, bytes.data() + length, bytes.size() - length);
        if (count < 0 && errno == EINTR) continue;
        if (count < 0) {
            read_ok = false;
            break;
        }
        if (count == 0) break;
        length += static_cast<std::size_t>(count);
    }
    const auto close_ok = ::close(descriptor) == 0;
    if (!read_ok || !close_ok) return BindingDocumentStatus::file_read_error;
#endif
    if (length > kMidiBindingDocumentMaximumBytes) {
        return BindingDocumentStatus::input_too_large;
    }
    return decode_midi_binding_document(
        std::span<const std::uint8_t>(bytes.data(), length), output);
}

// Save uses the canonical encoder and atomically replaces the destination.
// Call only from a serialized host/control thread, never an audio callback.
[[nodiscard]] inline BindingDocumentStatus save_midi_binding_document_file(
    const std::filesystem::path& path, const BindingSet& bindings) {
    std::array<std::uint8_t, kMidiBindingDocumentMaximumBytes> bytes{};
    std::size_t length = 0U;
    const auto status = encode_midi_binding_document(bindings, bytes, length);
    if (status != BindingDocumentStatus::ok) return status;
    return detail::write_midi_binding_document_atomic(
        path, std::span<const std::uint8_t>(bytes.data(), length));
}

}  // namespace tabletfx::audio::midi
