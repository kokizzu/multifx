#pragma once

#include "tabletfx/audio/midi_binding_document.hpp"
#include "tabletfx/audio/midi_controller.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <span>

namespace tabletfx::audio::midi::windows_host {

// Shared by the WinMM callback and injected tests. The caller owns the bytes;
// this path only decodes the supported short message and publishes it to the
// bounded MIDI queue.
[[nodiscard]] inline bool enqueue_short_message_bytes(
    const std::span<const std::uint8_t> bytes,
    MidiControllerCore& controller) noexcept {
    Message message;
    return decode_short_message(bytes, message) && controller.enqueue(message);
}

// WinMM MIM_DATA packs status, data1, and data2 into the low three bytes of
// dwParam1. Keep this unpacking in the portable seam so injected host tests
// cover the same path as the native callback.
[[nodiscard]] inline bool enqueue_winmm_packed_short_message(
    const std::uintptr_t packed_message,
    MidiControllerCore& controller) noexcept {
    const auto status = static_cast<std::uint8_t>(packed_message & 0xffU);
    const auto data1 = static_cast<std::uint8_t>((packed_message >> 8U) & 0xffU);
    const auto data2 = static_cast<std::uint8_t>((packed_message >> 16U) & 0xffU);
    const std::uint8_t kind = status & 0xf0U;
    if (kind == 0xc0U) {
        const std::array<std::uint8_t, 2U> bytes{status, data1};
        return enqueue_short_message_bytes(bytes, controller);
    }
    if (kind == 0xb0U) {
        const std::array<std::uint8_t, 3U> bytes{status, data1, data2};
        return enqueue_short_message_bytes(bytes, controller);
    }
    return false;
}

enum class BindingReloadStatus : std::uint8_t {
    reloaded,
    learning_active,
    document_error,
    controller_rejected,
};

struct BindingReloadResult final {
    BindingReloadStatus status = BindingReloadStatus::document_error;
    BindingDocumentStatus document_status = BindingDocumentStatus::file_read_error;
    std::size_t binding_count = 0U;
};

// Reload is transactional: decode into a temporary complete map, then publish
// it only after validation. The host passes its Learn state so a reload cannot
// silently cancel an in-progress Learn operation.
[[nodiscard]] inline BindingReloadResult reload_binding_document(
    const std::filesystem::path& path, MidiControllerCore& controller,
    const bool learning_active) {
    if (learning_active) {
        return {BindingReloadStatus::learning_active,
                BindingDocumentStatus::ok, controller.bindings().size()};
    }

    BindingSet candidate;
    const auto document_status = load_midi_binding_document_file(path, candidate);
    if (document_status != BindingDocumentStatus::ok) {
        return {BindingReloadStatus::document_error, document_status,
                controller.bindings().size()};
    }
    const auto count = candidate.size();
    if (!controller.commit_binding_set_after_persistence(candidate, true)) {
        return {BindingReloadStatus::controller_rejected,
                BindingDocumentStatus::ok, controller.bindings().size()};
    }
    return {BindingReloadStatus::reloaded, BindingDocumentStatus::ok, count};
}

}  // namespace tabletfx::audio::midi::windows_host
