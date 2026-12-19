#include "tabletfx/audio/midi_binding_document.hpp"

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <span>

namespace {

using namespace tabletfx::audio::midi;

int failures = 0;

void expect(bool condition, const char* message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        ++failures;
    }
}

BindingSet small_bindings() {
    BindingSet bindings;
    (void)bindings.assign(make_binding(Target::preset_slot(3U),
        MessageKind::program_change, 1U, 5U));
    (void)bindings.assign(make_binding(Target::pedal(0x42a17eU),
        MessageKind::control_change, 2U, 8U));
    return bindings;
}

std::size_t encode(const BindingSet& bindings,
                   std::array<std::uint8_t,
                       kMidiBindingDocumentMaximumBytes>& document) {
    std::size_t bytes = 0U;
    expect(encode_midi_binding_document(bindings, document, bytes) ==
               BindingDocumentStatus::ok,
           "valid map encodes successfully");
    return bytes;
}

void rewrite_crc(std::span<std::uint8_t> document) {
    const auto payload = std::span<const std::uint8_t>(
        document.data() + kMidiBindingDocumentHeaderBytes,
        document.size() - kMidiBindingDocumentHeaderBytes);
    midi_document_write_u32(document, 12U, midi_binding_crc32(payload));
}

bool contains(const BindingSet& bindings, Target target, MessageKind kind,
              std::uint8_t channel, std::uint8_t number) {
    const auto* binding = bindings.find_target(target);
    return binding != nullptr && binding->kind == kind &&
           binding->channel == channel && binding->number == number;
}

void test_crc_and_empty_document() {
    constexpr std::array<std::uint8_t, 9U> reference{
        '1', '2', '3', '4', '5', '6', '7', '8', '9'};
    expect(midi_binding_crc32(reference) == 0xcbf43926U,
           "CRC-32 matches the standard IEEE test vector");

    BindingSet empty;
    std::array<std::uint8_t, kMidiBindingDocumentMaximumBytes> document{};
    const auto bytes = encode(empty, document);
    expect(bytes == kMidiBindingDocumentHeaderBytes,
           "empty binding map has only the fixed document header");
    BindingSet decoded;
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(document.data(), bytes), decoded) ==
               BindingDocumentStatus::ok && decoded.size() == 0U,
           "empty document round-trips");
}

void test_round_trip_and_canonical_order() {
    auto forward = small_bindings();
    BindingSet reverse;
    (void)reverse.assign(make_binding(Target::pedal(0x42a17eU),
        MessageKind::control_change, 2U, 8U));
    (void)reverse.assign(make_binding(Target::preset_slot(3U),
        MessageKind::program_change, 1U, 5U));

    std::array<std::uint8_t, kMidiBindingDocumentMaximumBytes> first{};
    std::array<std::uint8_t, kMidiBindingDocumentMaximumBytes> second{};
    const auto first_size = encode(forward, first);
    const auto second_size = encode(reverse, second);
    expect(first_size == second_size &&
               std::equal(first.begin(), first.begin() +
                              static_cast<std::ptrdiff_t>(first_size),
                          second.begin()),
           "serialization is canonical regardless of assignment order");

    BindingSet decoded;
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(first.data(), first_size), decoded) ==
               BindingDocumentStatus::ok && decoded.size() == forward.size() &&
               contains(decoded, Target::preset_slot(3U),
                        MessageKind::program_change, 1U, 5U) &&
               contains(decoded, Target::pedal(0x42a17eU),
                        MessageKind::control_change, 2U, 8U),
           "preset and stable-pedal bindings round-trip exactly");
}

BindingSet full_bindings(bool reverse) {
    BindingSet bindings;
    const auto add_preset = [&bindings](std::uint32_t slot) {
        (void)bindings.assign(make_binding(Target::preset_slot(slot),
            MessageKind::program_change, 1U,
            static_cast<std::uint8_t>(slot)));
    };
    const auto add_pedal = [&bindings](std::uint32_t pedal) {
        (void)bindings.assign(make_binding(Target::pedal(0x10000000U + pedal),
            MessageKind::control_change, 2U,
            static_cast<std::uint8_t>(pedal)));
    };
    if (reverse) {
        for (std::uint32_t pedal = 63U; pedal > 0U; --pedal) add_pedal(pedal);
        add_pedal(0U);
        for (std::uint32_t slot = 127U; slot > 0U; --slot) add_preset(slot);
        add_preset(0U);
    } else {
        for (std::uint32_t slot = 0U; slot < kPresetSlotCount; ++slot) {
            add_preset(slot);
        }
        for (std::uint32_t pedal = 0U; pedal < kMaximumPedalTargets; ++pedal) {
            add_pedal(pedal);
        }
    }
    return bindings;
}

void test_maximum_capacity_and_output_bound() {
    static_assert(kMidiBindingDocumentMaximumBytes == 1552U);
    auto bindings = full_bindings(false);
    expect(bindings.size() == kMaximumBindings &&
               bindings.capacity() == kMaximumBindings,
           "test map fills every preset and pedal target slot");

    std::array<std::uint8_t, kMidiBindingDocumentMaximumBytes> document{};
    const auto bytes = encode(bindings, document);
    expect(bytes == kMidiBindingDocumentMaximumBytes,
           "maximum map fits the exact 1,552-byte document bound");
    auto reverse = full_bindings(true);
    std::array<std::uint8_t, kMidiBindingDocumentMaximumBytes> reverse_document{};
    const auto reverse_bytes = encode(reverse, reverse_document);
    expect(reverse_bytes == bytes && document == reverse_document,
           "maximum map is deterministic under reverse insertion order");

    std::array<std::uint8_t, 31U> short_buffer{};
    short_buffer.fill(0xa5U);
    std::size_t bytes_written = 99U;
    const auto status = encode_midi_binding_document(
        small_bindings(), short_buffer, bytes_written);
    expect(status == BindingDocumentStatus::output_too_small &&
               bytes_written == 99U && short_buffer.front() == 0xa5U,
           "undersized output leaves both destination and length unchanged");

    BindingSet decoded;
    expect(decode_midi_binding_document(document, decoded) ==
               BindingDocumentStatus::ok && decoded.size() == kMaximumBindings,
           "maximum-size document parses without truncating bindings");
}

void test_malformed_documents_fail_closed_and_keep_output() {
    std::array<std::uint8_t, kMidiBindingDocumentMaximumBytes> valid{};
    const auto size = encode(small_bindings(), valid);
    BindingSet output;
    const auto preserved = make_binding(Target::preset_slot(99U),
        MessageKind::program_change, 10U, 90U);
    (void)output.assign(preserved);

    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(valid.data(), size - 1U), output) ==
               BindingDocumentStatus::malformed && output.size() == 1U &&
               contains(output, Target::preset_slot(99U),
                        MessageKind::program_change, 10U, 90U),
           "truncated document is rejected without changing the destination");

    std::array<std::uint8_t, kMidiBindingDocumentMaximumBytes + 1U> oversized{};
    expect(decode_midi_binding_document(oversized, output) ==
               BindingDocumentStatus::input_too_large && output.size() == 1U,
           "oversized input is rejected before parsing");

    auto malformed = valid;
    malformed[0] ^= 0xffU;
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(malformed.data(), size), output) ==
               BindingDocumentStatus::malformed,
           "invalid document magic is rejected");

    malformed = valid;
    malformed[8] = 2U;
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(malformed.data(), size), output) ==
               BindingDocumentStatus::unsupported_version,
           "unknown schema version is rejected");

    malformed = valid;
    malformed[12] ^= 1U;
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(malformed.data(), size), output) ==
               BindingDocumentStatus::checksum_mismatch,
           "corrupt payload/checksum is rejected");

    malformed = valid;
    midi_document_write_u16(malformed, 10U,
        static_cast<std::uint16_t>(kMaximumBindings + 1U));
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(malformed.data(), size), output) ==
               BindingDocumentStatus::capacity_exceeded,
           "binding count beyond fixed map capacity is rejected");

    malformed = valid;
    midi_document_write_u16(malformed, 10U, 0U);
    rewrite_crc(std::span<std::uint8_t>(malformed.data(), size));
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(malformed.data(), size), output) ==
               BindingDocumentStatus::malformed,
           "header count must agree with the exact document length");

    expect(output.size() == 1U &&
               contains(output, Target::preset_slot(99U),
                        MessageKind::program_change, 10U, 90U),
           "every failed parse leaves prior decoded bindings intact");
}

void test_invalid_duplicate_and_conflicting_records() {
    std::array<std::uint8_t, kMidiBindingDocumentMaximumBytes> valid{};
    const auto size = encode(small_bindings(), valid);
    BindingSet output;

    auto malformed = valid;
    malformed[kMidiBindingDocumentHeaderBytes + 1U] = 0U;
    rewrite_crc(std::span<std::uint8_t>(malformed.data(), size));
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(malformed.data(), size), output) ==
               BindingDocumentStatus::invalid_binding,
           "invalid MIDI channel is rejected after a valid checksum");

    malformed = valid;
    malformed[kMidiBindingDocumentHeaderBytes] = 99U;
    rewrite_crc(std::span<std::uint8_t>(malformed.data(), size));
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(malformed.data(), size), output) ==
               BindingDocumentStatus::invalid_binding,
           "unknown MIDI message kind is rejected");

    constexpr auto first = kMidiBindingDocumentHeaderBytes;
    constexpr auto second = first + kMidiBindingDocumentRecordBytes;
    malformed = valid;
    for (std::size_t byte = 0U; byte < kMidiBindingDocumentRecordBytes; ++byte) {
        malformed[second + byte] = malformed[first + byte];
    }
    rewrite_crc(std::span<std::uint8_t>(malformed.data(), size));
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(malformed.data(), size), output) ==
               BindingDocumentStatus::duplicate_binding,
           "duplicate target record is rejected");

    malformed = valid;
    for (std::size_t byte = 0U; byte < 3U; ++byte) {
        malformed[second + byte] = malformed[first + byte];
    }
    rewrite_crc(std::span<std::uint8_t>(malformed.data(), size));
    expect(decode_midi_binding_document(
               std::span<const std::uint8_t>(malformed.data(), size), output) ==
               BindingDocumentStatus::conflicting_binding,
           "same MIDI source cannot target two objects");
}

void test_live_binding_map_commits_only_after_persistence() {
    MidiControllerCore controller;
    const auto old_binding = make_binding(Target::preset_slot(4U),
        MessageKind::program_change, 1U, 4U);
    (void)controller.assign(old_binding);

    BindingSet candidate;
    const auto new_binding = make_binding(Target::pedal(700U),
        MessageKind::control_change, 3U, 72U);
    (void)candidate.assign(new_binding);
    expect(!controller.commit_binding_set_after_persistence(candidate, false) &&
               controller.bindings().size() == 1U &&
               controller.bindings().find_target(Target::preset_slot(4U)) != nullptr &&
               controller.bindings().find_target(Target::pedal(700U)) == nullptr,
           "failed save leaves the active map unchanged");
    expect(controller.commit_binding_set_after_persistence(candidate, true) &&
               controller.bindings().size() == 1U &&
               controller.bindings().find_target(Target::preset_slot(4U)) == nullptr &&
               controller.bindings().find_message(
                   Message{MessageKind::control_change, 3U, 72U, 0U}) != nullptr,
           "successful save publishes the complete candidate map in one step");

    expect(controller.start_learning(Target::pedal(701U)),
           "Learn can arm after a persisted map replacement");
    expect(!controller.commit_binding_set_after_persistence(candidate, true),
           "generic map replacement is blocked during the Learn transaction");
    controller.cancel_learning();
    expect(!controller.is_learning(Target::pedal(701U)),
           "Learn cancellation leaves the map transaction available");
}

}  // namespace

int main() {
    test_crc_and_empty_document();
    test_round_trip_and_canonical_order();
    test_maximum_capacity_and_output_bound();
    test_malformed_documents_fail_closed_and_keep_output();
    test_invalid_duplicate_and_conflicting_records();
    test_live_binding_map_commits_only_after_persistence();

    std::cout << "MIDI binding document max bytes="
              << kMidiBindingDocumentMaximumBytes
              << " sort scratch bytes="
              << sizeof(std::array<Binding, kMaximumBindings>)
              << " BindingSet bytes=" << sizeof(BindingSet)
              << " controller bytes=" << sizeof(MidiControllerCore)
              << "\n";
    if (failures != 0) {
        std::cerr << failures << " MIDI binding document checks failed\n";
        return 1;
    }
    std::cout << "MIDI binding document tests passed\n";
    return 0;
}
