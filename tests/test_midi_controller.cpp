#include "tabletfx/audio/midi_controller.hpp"

#include <array>
#include <atomic>
#include <cstdint>
#include <iostream>
#include <thread>
#include <type_traits>

namespace {

using namespace tabletfx::audio::midi;

int failures = 0;

void expect(bool condition, const char* message) {
    if (!condition) {
        std::cerr << "FAIL: " << message << '\n';
        ++failures;
    }
}

bool same_message(const Message& left, const Message& right) {
    return left.kind == right.kind && left.channel == right.channel &&
           left.number == right.number && left.value == right.value;
}

void test_short_message_decode() {
    Message decoded{MessageKind::program_change, 16U, 127U, 0U};
    const std::array<std::uint8_t, 2U> program{{0xc0U, 12U}};
    expect(decode_short_message(program, decoded) &&
               same_message(decoded,
                   Message{MessageKind::program_change, 1U, 12U, 0U}),
           "two-byte Program Change decodes to a one-based channel");

    const std::array<std::uint8_t, 3U> control{{0xbfU, 74U, 64U}};
    expect(decode_short_message(control, decoded) &&
               same_message(decoded,
                   Message{MessageKind::control_change, 16U, 74U, 64U}),
           "three-byte Control Change preserves channel, controller, and value");

    const Message previous = decoded;
    const std::array<std::uint8_t, 2U> short_control{{0xb2U, 7U}};
    const std::array<std::uint8_t, 3U> note{{0x92U, 7U, 100U}};
    const std::array<std::uint8_t, 3U> high_data{{0xb2U, 128U, 100U}};
    const std::array<std::uint8_t, 3U> system{{0xf0U, 1U, 2U}};
    expect(!decode_short_message(short_control, decoded) &&
               !decode_short_message(note, decoded) &&
               !decode_short_message(high_data, decoded) &&
               !decode_short_message(system, decoded) &&
               same_message(decoded, previous),
           "unsupported and malformed short messages are ignored without changing output");
}

Message pc(std::uint8_t channel, std::uint8_t number) {
    return Message{MessageKind::program_change, channel, number, 0U};
}

Message cc(std::uint8_t channel, std::uint8_t number, std::uint8_t value) {
    return Message{MessageKind::control_change, channel, number, value};
}

Binding bind(Target target, MessageKind kind, std::uint8_t channel,
             std::uint8_t number) {
    return make_binding(target, kind, channel, number);
}

void test_assignment_validation_and_atomic_conflicts() {
    BindingSet bindings;
    const auto first = bind(Target::preset_slot(0U), MessageKind::program_change,
                            1U, 12U);
    expect(bindings.assign(first) == BindingStatus::assigned,
           "first preset binding is accepted");
    expect(bindings.assign(first) == BindingStatus::assigned,
           "reassigning the same message to the same target is idempotent");

    const auto conflicting = bind(Target::preset_slot(1U),
                                   MessageKind::program_change, 1U, 12U);
    expect(bindings.assign(conflicting) == BindingStatus::conflict,
           "duplicate MIDI message on another target is rejected");
    expect(bindings.size() == 1U && bindings.find_target(Target::preset_slot(0U)) != nullptr &&
               bindings.find_target(Target::preset_slot(1U)) == nullptr,
           "conflict leaves the existing binding set unchanged");

    const auto replacement = bind(Target::preset_slot(0U),
                                  MessageKind::program_change, 2U, 48U);
    expect(bindings.assign(replacement) == BindingStatus::assigned &&
               bindings.find_message(pc(2U, 48U)) != nullptr &&
               bindings.find_message(pc(1U, 12U)) == nullptr,
           "a target can be atomically rebound to a unique message");
    expect(bindings.assign(bind(Target::preset_slot(128U),
                                 MessageKind::program_change, 1U, 3U)) ==
               BindingStatus::invalid_target,
           "preset target outside slots 0 through 127 is rejected");
    expect(bindings.assign(bind(Target::pedal(7U), MessageKind::control_change,
                                0U, 3U)) == BindingStatus::invalid_message,
           "invalid MIDI channel is rejected");
}

void test_global_target_capacity() {
    BindingSet bindings;
    bool all_assigned = true;
    for (std::uint32_t slot = 0U; slot < kPresetSlotCount; ++slot) {
        all_assigned &= bindings.assign(bind(
            Target::preset_slot(slot), MessageKind::program_change, 1U,
            static_cast<std::uint8_t>(slot))) == BindingStatus::assigned;
    }
    for (std::uint32_t pedal = 0U; pedal < kMaximumPedalTargets; ++pedal) {
        all_assigned &= bindings.assign(bind(
            Target::pedal(1000U + pedal), MessageKind::control_change, 2U,
            static_cast<std::uint8_t>(pedal))) == BindingStatus::assigned;
    }
    for (std::uint32_t source = 0U; source < kMaximumControllerSources; ++source) {
        all_assigned &= bindings.assign(bind(
            Target::controller_source(source), MessageKind::control_change, 3U,
            static_cast<std::uint8_t>(source))) == BindingStatus::assigned;
    }
    expect(all_assigned && bindings.size() == kMaximumBindings,
           "fixed binding storage covers preset, pedal, and expression targets");
    expect(bindings.assign(bind(Target::pedal(9999U), MessageKind::control_change,
                                3U, 90U)) == BindingStatus::capacity,
           "binding capacity is bounded and reports exhaustion");
    expect(bindings.clear(Target::pedal(1010U)) == BindingStatus::assigned &&
               bindings.assign(bind(Target::pedal(9999U),
                                    MessageKind::control_change, 3U, 90U)) ==
                   BindingStatus::assigned,
           "cleared pedal target storage can be reused");
}

void test_program_change_dispatch() {
    MidiControllerCore controller;
    expect(controller.assign(bind(Target::preset_slot(0U),
                                  MessageKind::program_change, 1U, 12U)) ==
               BindingStatus::assigned,
           "Program Change is assigned to preset slot zero");
    expect(controller.assign(bind(Target::preset_slot(127U),
                                  MessageKind::program_change, 16U, 127U)) ==
               BindingStatus::assigned,
           "Program Change is assigned to the last slot and channel");

    (void)controller.enqueue(pc(1U, 12U));
    auto result = controller.process_next();
    expect(result.kind == OutcomeKind::command &&
               result.command.kind == CommandKind::recall_preset &&
               result.command.target_id == 0U,
           "Program Change emits a preset recall command");
    (void)controller.enqueue(pc(1U, 12U));
    result = controller.process_next();
    expect(result.kind == OutcomeKind::command &&
               result.command.target_id == 0U,
           "repeated Program Change is not debounced");
    (void)controller.enqueue(pc(1U, 127U));
    expect(controller.process_next().kind == OutcomeKind::none,
           "unmapped Program Change does nothing");
    (void)controller.enqueue(pc(16U, 127U));
    result = controller.process_next();
    expect(result.kind == OutcomeKind::command &&
               result.command.target_id == 127U,
           "Program Change matching is channel-specific through channel 16");
}

void test_control_change_edges_and_target_actions() {
    MidiControllerCore controller;
    const auto pedal = Target::pedal(0x0042A17EU);
    expect(controller.assign(bind(pedal, MessageKind::control_change, 2U, 19U)) ==
               BindingStatus::assigned,
           "CC binding uses a stable pedal identifier");
    expect(controller.assign(bind(Target::preset_slot(8U),
                                  MessageKind::control_change, 3U, 20U)) ==
               BindingStatus::assigned,
           "CC can target a preset slot when explicitly assigned");
    expect(controller.assign(bind(Target::pedal(77U),
                                  MessageKind::program_change, 4U, 21U)) ==
               BindingStatus::assigned,
           "Program Change can target a pedal when explicitly assigned");

    (void)controller.enqueue(cc(2U, 19U, 63U));
    expect(controller.process_next().kind == OutcomeKind::none,
           "CC value below 64 does not fire");
    (void)controller.enqueue(cc(2U, 19U, 64U));
    auto result = controller.process_next();
    expect(result.kind == OutcomeKind::command &&
               result.command.kind == CommandKind::toggle_pedal &&
               result.command.target_id == pedal.id,
           "CC rising through 64 emits a pedal-toggle command");
    (void)controller.enqueue(cc(2U, 19U, 127U));
    expect(controller.process_next().kind == OutcomeKind::none,
           "sustained high CC does not retrigger");
    (void)controller.enqueue(cc(1U, 19U, 0U));
    expect(controller.process_next().kind == OutcomeKind::none,
           "same CC number on another channel does not rearm channel two");
    (void)controller.enqueue(cc(2U, 19U, 63U));
    expect(controller.process_next().kind == OutcomeKind::none,
           "CC release rearms without triggering");
    (void)controller.enqueue(cc(2U, 19U, 64U));
    result = controller.process_next();
    expect(result.kind == OutcomeKind::command &&
               result.command.kind == CommandKind::toggle_pedal,
           "a second CC press emits exactly one more toggle");

    (void)controller.enqueue(cc(3U, 20U, 64U));
    result = controller.process_next();
    expect(result.kind == OutcomeKind::command &&
               result.command.kind == CommandKind::recall_preset &&
               result.command.target_id == 8U,
           "CC-to-preset binding emits a recall command");
    (void)controller.enqueue(pc(4U, 21U));
    result = controller.process_next();
    expect(result.kind == OutcomeKind::command &&
               result.command.kind == CommandKind::toggle_pedal &&
               result.command.target_id == 77U,
           "Program-Change-to-pedal binding emits a toggle command");
}

void test_continuous_controller_values_and_learning() {
    MidiControllerCore controller;
    const auto target = Target::controller_source(7U);
    expect(controller.assign(bind(target, MessageKind::control_change, 4U, 11U)) ==
               BindingStatus::assigned,
           "continuous CC can target a stable expression source");
    constexpr std::array<std::uint8_t, 6U> values{0U, 63U, 64U, 127U, 64U, 0U};
    for (const auto value : values) {
        (void)controller.enqueue(cc(4U, 11U, value));
        const auto result = controller.process_next();
        expect(result.kind == OutcomeKind::command &&
                   result.command.kind == CommandKind::set_controller_value &&
                   result.command.target_id == target.id &&
                   result.command.value == value,
               "each CC value reaches its expression source without edge filtering");
    }
    (void)controller.enqueue(cc(3U, 11U, 100U));
    expect(controller.process_next().kind == OutcomeKind::none,
           "continuous CC binding remains channel-specific");

    MidiControllerCore learning;
    const auto learned_target = Target::controller_source(3U);
    expect(learning.start_learning(learned_target),
           "expression source enters MIDI Learn");
    (void)learning.enqueue(pc(1U, 8U));
    expect(learning.process_next().kind == OutcomeKind::none &&
               learning.is_learning(learned_target),
           "expression Learn ignores Program Change and stays armed");
    (void)learning.enqueue(cc(9U, 22U, 0U));
    auto result = learning.process_next();
    expect(result.kind == OutcomeKind::learn_candidate &&
               result.binding.target == learned_target &&
               result.binding.kind == MessageKind::control_change,
           "expression Learn accepts the first Control Change at any value");
    expect(learning.resolve_learn(true),
           "persisted expression binding leaves Learn mode");
    (void)learning.enqueue(cc(9U, 22U, 1U));
    result = learning.process_next();
    expect(result.kind == OutcomeKind::command &&
               result.command.kind == CommandKind::set_controller_value &&
               result.command.target_id == learned_target.id &&
               result.command.value == 1U,
           "learned expression source dispatches below the pedal threshold");
}

void test_continuous_controller_overflow_rearms_on_fresh_event() {
    MidiControllerCore controller;
    expect(controller.assign(bind(Target::controller_source(0U),
                                  MessageKind::control_change, 1U, 10U)) ==
               BindingStatus::assigned,
           "overflow test binds an expression source");
    for (std::size_t index = 0U; index < kMidiQueueUsableCapacity; ++index) {
        (void)controller.enqueue(cc(1U, 10U, 127U));
    }
    expect(!controller.enqueue(cc(1U, 10U, 126U)),
           "overflow test fills the bounded MIDI queue");
    expect(controller.process_next().kind == OutcomeKind::queue_overflow,
           "continuous route exposes MIDI queue overflow");
    for (std::size_t index = 0U; index < kMidiQueueUsableCapacity; ++index) {
        (void)controller.process_next();
    }
    (void)controller.enqueue(cc(1U, 10U, 127U));
    const auto result = controller.process_next();
    expect(result.kind == OutcomeKind::command &&
               result.command.kind == CommandKind::set_controller_value &&
               result.command.value == 127U,
           "first fresh expression value after overflow is accepted");
}

void test_learning_persistence_and_conflicts() {
    MidiControllerCore controller;
    const auto target = Target::pedal(700U);
    const auto old_binding = bind(target, MessageKind::control_change, 1U, 9U);
    const auto occupied_binding = bind(Target::preset_slot(3U),
                                       MessageKind::program_change, 1U, 10U);
    expect(controller.assign(old_binding) == BindingStatus::assigned &&
               controller.assign(occupied_binding) == BindingStatus::assigned,
           "initial Learn fixture bindings are installed");
    expect(controller.start_learning(target), "MIDI Learn accepts a stable target");

    (void)controller.enqueue(pc(1U, 10U));
    auto result = controller.process_next();
    expect(result.kind == OutcomeKind::learning_conflict &&
               result.conflicting_target == Target::preset_slot(3U) &&
               controller.is_learning(target),
           "conflicting Learn preserves mappings and remains active");

    (void)controller.enqueue(cc(5U, 23U, 127U));
    result = controller.process_next();
    expect(result.kind == OutcomeKind::learn_candidate &&
               result.binding.target == target &&
               result.binding.matches(cc(5U, 23U, 0U)),
           "valid Learn proposes a CC binding without executing it");
    expect(controller.process_next().kind == OutcomeKind::awaiting_learn_commit,
           "input dispatch waits for the control thread to resolve persistence");
    const auto failed_candidate = controller.pending_binding_set();
    expect(failed_candidate.find_message(cc(5U, 23U, 0U)) != nullptr &&
               controller.bindings().find_message(cc(1U, 9U, 0U)) != nullptr,
           "candidate can be persisted separately while active map stays unchanged");
    expect(controller.resolve_learn(false) && controller.is_learning(target) &&
               controller.bindings().find_message(cc(1U, 9U, 0U)) != nullptr,
           "failed persistence preserves the old binding and keeps Learn active");

    (void)controller.enqueue(cc(5U, 23U, 0U));
    result = controller.process_next();
    expect(result.kind == OutcomeKind::learn_candidate &&
               result.command.kind == CommandKind::none &&
               controller.resolve_learn(false) && controller.is_learning(target),
           "Learn captures a low CC candidate and failed persistence keeps Learn active");
    (void)controller.enqueue(cc(5U, 23U, 127U));
    result = controller.process_next();
    expect(result.kind == OutcomeKind::learn_candidate &&
               result.command.kind == CommandKind::none,
           "retry produces a candidate and never an audio command");
    const auto persisted_candidate = controller.pending_binding_set();
    expect(persisted_candidate.find_message(cc(5U, 23U, 0U)) != nullptr &&
               persisted_candidate.find_message(cc(1U, 9U, 0U)) == nullptr,
           "successful retry candidate replaces the target's previous source");
    expect(controller.resolve_learn(true) && !controller.is_learning(target) &&
               controller.bindings().find_message(cc(5U, 23U, 0U)) != nullptr &&
               controller.bindings().find_message(cc(1U, 9U, 0U)) == nullptr,
           "successful persistence installs the new binding and cancels Learn");
    expect(controller.process_next().kind == OutcomeKind::none,
           "learned message is not replayed after commit");
    (void)controller.enqueue(cc(5U, 23U, 127U));
    expect(controller.process_next().kind == OutcomeKind::none,
           "Learned high CC remains held until a release");
    (void)controller.enqueue(cc(5U, 23U, 0U));
    expect(controller.process_next().kind == OutcomeKind::none,
           "release after Learn rearms the new binding");
    (void)controller.enqueue(cc(5U, 23U, 127U));
    expect(controller.process_next().kind == OutcomeKind::command,
           "only the subsequent press dispatches the newly learned binding");
}

void test_learning_captures_cc_release_and_retains_edge_state() {
    {
        MidiControllerCore controller;
        const auto target = Target::pedal(701U);
        expect(controller.start_learning(target), "CC-zero Learn starts");
        (void)controller.enqueue(cc(6U, 44U, 0U));
        const auto result = controller.process_next();
        expect(result.kind == OutcomeKind::learn_candidate &&
                   result.binding.matches(cc(6U, 44U, 127U)) &&
                   result.command.kind == CommandKind::none,
               "Learn captures a valid CC zero release without executing it");
        expect(controller.resolve_learn(true), "CC-zero candidate persists");
        (void)controller.enqueue(cc(6U, 44U, 127U));
        const auto command = controller.process_next();
        expect(command.kind == OutcomeKind::command &&
                   command.command.kind == CommandKind::toggle_pedal &&
                   command.command.target_id == target.id,
               "CC zero retained as low state allows the next press edge");
    }

    {
        MidiControllerCore controller;
        const auto target = Target::pedal(702U);
        expect(controller.start_learning(target), "CC-high Learn starts");
        (void)controller.enqueue(cc(7U, 45U, 127U));
        const auto learned = controller.process_next();
        expect(learned.kind == OutcomeKind::learn_candidate &&
                   controller.resolve_learn(true),
               "Learn captures and persists a high CC value");
        (void)controller.enqueue(cc(7U, 45U, 127U));
        expect(controller.process_next().kind == OutcomeKind::none,
               "held high CC does not toggle immediately after Learn commits");
        (void)controller.enqueue(cc(7U, 45U, 0U));
        expect(controller.process_next().kind == OutcomeKind::none,
               "fresh release rearms the learned high CC");
        (void)controller.enqueue(cc(7U, 45U, 64U));
        const auto command = controller.process_next();
        expect(command.kind == OutcomeKind::command &&
                   command.command.kind == CommandKind::toggle_pedal,
               "fresh press after release triggers the learned pedal");
    }
}

void test_queue_capacity_overflow_wrap_and_reset() {
    SpscEventQueue<kMidiQueueCapacity> queue;
    for (std::uint32_t i = 0U; i < kMidiQueueUsableCapacity; ++i) {
        const Message message{
            MessageKind::program_change,
            static_cast<std::uint8_t>(i / 128U + 1U),
            static_cast<std::uint8_t>(i % 128U), 0U};
        expect(queue.push(message), "SPSC queue accepts events up to its usable capacity");
    }
    expect(!queue.push(pc(1U, 127U)) && queue.take_overflow() &&
               !queue.take_overflow(),
           "full queue drops the incoming event and exposes a one-shot overflow latch");
    for (std::uint32_t i = 0U; i < kMidiQueueUsableCapacity; ++i) {
        Message message;
        const bool popped = queue.pop(message);
        expect(popped && message.kind == MessageKind::program_change &&
                   message.channel == static_cast<std::uint8_t>(i / 128U + 1U) &&
                   message.number == static_cast<std::uint8_t>(i % 128U),
               "SPSC queue preserves FIFO order through wraparound");
    }

    SpscEventQueue<kMidiQueueCapacity> reset_queue;
    for (std::uint32_t i = 0U; i < kMidiQueueCapacity; ++i) {
        (void)reset_queue.push(pc(1U, static_cast<std::uint8_t>(i % 128U)));
    }
    reset_queue.reset_after_producer_stopped();
    Message discarded;
    expect(!reset_queue.pop(discarded) && reset_queue.take_overflow(),
           "stopped-input reset clears queued messages and preserves overflow notice");

    SpscEventQueue<kMidiQueueCapacity> wrap_queue;
    bool ordered = true;
    for (std::uint32_t cycle = 0U; cycle < 12U; ++cycle) {
        for (std::uint32_t i = 0U; i < 173U; ++i) {
            ordered &= wrap_queue.push(cc(1U, static_cast<std::uint8_t>(i % 128U),
                                          static_cast<std::uint8_t>(cycle)));
        }
        for (std::uint32_t i = 0U; i < 173U; ++i) {
            Message message;
            ordered &= wrap_queue.pop(message) &&
                message.number == static_cast<std::uint8_t>(i % 128U) &&
                message.value == static_cast<std::uint8_t>(cycle);
        }
    }
    expect(ordered, "ring index wraparound preserves consecutive bursts");
}

void test_device_reset_and_observable_controller_overflow() {
    MidiControllerCore controller;
    const auto pedal = Target::pedal(42U);
    const auto binding = bind(pedal, MessageKind::control_change, 1U, 7U);
    expect(controller.assign(binding) == BindingStatus::assigned,
           "device reset fixture binding installed");
    expect(controller.start_learning(Target::preset_slot(2U)),
           "device reset fixture starts Learn");
    for (std::uint32_t i = 0U; i < kMidiQueueCapacity; ++i) {
        (void)controller.enqueue(cc(1U, 7U, 127U));
    }
    controller.reset_after_device_stopped();
    auto result = controller.process_next();
    expect(result.kind == OutcomeKind::queue_overflow &&
               controller.bindings().find_message(cc(1U, 7U, 0U)) != nullptr &&
               !controller.is_learning(Target::preset_slot(2U)),
           "device reset clears events and Learn, retains bindings, and exposes overflow");
    expect(controller.process_next().kind == OutcomeKind::none,
           "device reset leaves no queued commands");

    (void)controller.enqueue(cc(1U, 7U, 0U));
    expect(controller.process_next().kind == OutcomeKind::none,
           "release after preserved overflow notice re-arms the retained mapping");
    (void)controller.enqueue(cc(1U, 7U, 127U));
    result = controller.process_next();
    expect(result.kind == OutcomeKind::command &&
               result.command.kind == CommandKind::toggle_pedal,
           "device reset clears held-CC state so a new device press works");
}

void test_overflow_requires_fresh_release_then_press() {
    MidiControllerCore controller;
    const auto target = Target::pedal(810U);
    expect(controller.assign(bind(target, MessageKind::control_change, 1U, 7U)) ==
               BindingStatus::assigned,
           "overflow recovery binding installed");

    (void)controller.enqueue(cc(1U, 7U, 127U));
    auto command = controller.process_next();
    expect(command.kind == OutcomeKind::command &&
               command.command.kind == CommandKind::toggle_pedal,
           "first CC press toggles before the overflow fixture");

    bool queued_stale_highs = true;
    for (std::size_t index = 0U; index < kMidiQueueUsableCapacity; ++index) {
        if (!controller.enqueue(cc(1U, 7U, 127U))) queued_stale_highs = false;
    }
    expect(queued_stale_highs, "stale high events fill the queue before overflow");
    expect(!controller.enqueue(cc(1U, 7U, 127U)),
           "overflowing high event is dropped and reported");
    expect(controller.process_next().kind == OutcomeKind::queue_overflow,
           "consumer reports queue overflow before draining retained events");

    bool stale_events_suppressed = true;
    for (std::size_t index = 0U; index < kMidiQueueUsableCapacity; ++index) {
        stale_events_suppressed &=
            controller.process_next().kind == OutcomeKind::none;
    }
    expect(stale_events_suppressed,
           "queued pre-overflow high values cannot duplicate pedal toggles");

    (void)controller.enqueue(cc(1U, 7U, 0U));
    expect(controller.process_next().kind == OutcomeKind::none,
           "post-notice release clears overflow recovery latch");
    (void)controller.enqueue(cc(1U, 7U, 127U));
    command = controller.process_next();
    expect(command.kind == OutcomeKind::command &&
               command.command.kind == CommandKind::toggle_pedal &&
               command.command.target_id == target.id,
           "only a fresh post-notice release then press toggles after overflow");
}

void test_single_producer_single_consumer_publication() {
    SpscEventQueue<256U> queue;
    constexpr std::uint32_t batches = 32U;
    constexpr std::uint32_t events_per_batch = 96U;
    std::atomic<std::uint32_t> acknowledged_batch{0U};
    std::atomic<bool> failed{false};
    std::thread producer([&] {
        for (std::uint32_t batch = 0U; batch < batches; ++batch) {
            while (acknowledged_batch.load(std::memory_order_acquire) != batch) {
                std::this_thread::yield();
            }
            for (std::uint32_t i = 0U; i < events_per_batch; ++i) {
                const Message message{
                    MessageKind::control_change,
                    static_cast<std::uint8_t>(batch / 8U + 1U),
                    static_cast<std::uint8_t>(i),
                    static_cast<std::uint8_t>(batch)};
                if (!queue.push(message)) failed.store(true, std::memory_order_relaxed);
            }
        }
    });

    bool ordered = true;
    for (std::uint32_t batch = 0U; batch < batches; ++batch) {
        for (std::uint32_t i = 0U; i < events_per_batch; ++i) {
            Message message;
            while (!queue.pop(message)) std::this_thread::yield();
            ordered &= message.kind == MessageKind::control_change &&
                message.channel == static_cast<std::uint8_t>(batch / 8U + 1U) &&
                message.number == static_cast<std::uint8_t>(i) &&
                message.value == static_cast<std::uint8_t>(batch);
        }
        acknowledged_batch.store(batch + 1U, std::memory_order_release);
    }
    producer.join();
    expect(ordered && !failed.load(std::memory_order_relaxed) &&
               !queue.take_overflow(),
           "SPSC producer/consumer publication preserves 3072 ordered events");
}

}  // namespace

int main() {
    static_assert(std::is_trivially_copyable_v<Message>);
    test_short_message_decode();
    test_assignment_validation_and_atomic_conflicts();
    test_global_target_capacity();
    test_program_change_dispatch();
    test_control_change_edges_and_target_actions();
    test_continuous_controller_values_and_learning();
    test_continuous_controller_overflow_rearms_on_fresh_event();
    test_learning_persistence_and_conflicts();
    test_learning_captures_cc_release_and_retains_edge_state();
    test_queue_capacity_overflow_wrap_and_reset();
    test_device_reset_and_observable_controller_overflow();
    test_overflow_requires_fresh_release_then_press();
    test_single_producer_single_consumer_publication();

    std::cout << "MIDI event bytes=" << sizeof(Message)
              << " queue bytes=" << sizeof(SpscEventQueue<kMidiQueueCapacity>)
              << " controller bytes=" << sizeof(MidiControllerCore) << '\n';
    if (failures != 0) {
        std::cerr << failures << " MIDI controller checks failed\n";
        return 1;
    }
    std::cout << "MIDI controller core tests passed\n";
    return 0;
}
