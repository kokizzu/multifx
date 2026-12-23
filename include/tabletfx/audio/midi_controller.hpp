#pragma once

#include <array>
#include <atomic>
#include <bitset>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <span>

namespace tabletfx::audio::midi {

inline constexpr std::uint32_t kPresetSlotCount = 128U;
inline constexpr std::size_t kMaximumPedalTargets = 64U;
inline constexpr std::size_t kMaximumControllerSources = 64U;
inline constexpr std::size_t kMaximumBindings =
    static_cast<std::size_t>(kPresetSlotCount) + kMaximumPedalTargets +
    kMaximumControllerSources;
inline constexpr std::size_t kLegacyMaximumBindings =
    static_cast<std::size_t>(kPresetSlotCount) + kMaximumPedalTargets;
inline constexpr std::size_t kMidiQueueCapacity = 256U;
inline constexpr std::size_t kMidiQueueUsableCapacity = kMidiQueueCapacity - 1U;

enum class MessageKind : std::uint8_t {
    program_change = 1U,
    control_change = 2U,
};

struct Message {
    MessageKind kind = MessageKind::program_change;
    std::uint8_t channel = 0U;
    std::uint8_t number = 0U;
    std::uint8_t value = 0U;
};

// Decode the short MIDI messages supported by the controller. This helper is
// safe for a realtime device callback: it reads at most three bytes, performs
// no allocation, and leaves output unchanged for unsupported or malformed
// messages. Channels are exposed as 1..16; MIDI data bytes remain 0..127.
[[nodiscard]] inline bool decode_short_message(
    const std::span<const std::uint8_t> bytes, Message& output) noexcept {
    if (bytes.empty()) return false;
    const std::uint8_t status = bytes[0];
    const std::uint8_t kind = status & 0xf0U;
    const std::uint8_t channel = static_cast<std::uint8_t>((status & 0x0fU) + 1U);
    if (kind == 0xc0U && bytes.size() == 2U && bytes[1] <= 127U) {
        output = Message{MessageKind::program_change, channel, bytes[1], 0U};
        return true;
    }
    if (kind == 0xb0U && bytes.size() == 3U &&
        bytes[1] <= 127U && bytes[2] <= 127U) {
        output = Message{MessageKind::control_change, channel, bytes[1], bytes[2]};
        return true;
    }
    return false;
}

[[nodiscard]] constexpr bool valid_message(const Message& message) noexcept {
    const bool known_kind = message.kind == MessageKind::program_change ||
                            message.kind == MessageKind::control_change;
    return known_kind && message.channel >= 1U && message.channel <= 16U &&
           message.number <= 127U &&
           (message.kind != MessageKind::control_change || message.value <= 127U);
}

enum class TargetKind : std::uint8_t {
    preset_slot = 1U,
    pedal = 2U,
    controller_source = 3U,
};

struct Target {
    TargetKind kind = TargetKind::preset_slot;
    std::uint32_t id = std::numeric_limits<std::uint32_t>::max();

    [[nodiscard]] static constexpr Target preset_slot(std::uint32_t slot) noexcept {
        return Target{TargetKind::preset_slot, slot};
    }

    [[nodiscard]] static constexpr Target pedal(std::uint32_t stable_id) noexcept {
        return Target{TargetKind::pedal, stable_id};
    }

    [[nodiscard]] static constexpr Target controller_source(
        std::uint32_t source_id) noexcept {
        return Target{TargetKind::controller_source, source_id};
    }

    [[nodiscard]] constexpr bool valid() const noexcept {
        switch (kind) {
        case TargetKind::preset_slot:
            return id < kPresetSlotCount;
        case TargetKind::pedal:
            return true;
        case TargetKind::controller_source:
            return id < kMaximumControllerSources;
        }
        return false;
    }

    bool operator==(const Target&) const = default;
};

struct Binding {
    Target target{};
    MessageKind kind = MessageKind::program_change;
    std::uint8_t channel = 0U;
    std::uint8_t number = 0U;
    bool occupied = false;

    [[nodiscard]] constexpr bool valid() const noexcept {
        const bool known_kind = kind == MessageKind::program_change ||
                                kind == MessageKind::control_change;
        return occupied && target.valid() && known_kind && channel >= 1U &&
               channel <= 16U && number <= 127U &&
               (target.kind != TargetKind::controller_source ||
                kind == MessageKind::control_change);
    }

    [[nodiscard]] constexpr bool matches(const Message& message) const noexcept {
        return valid() && message.kind == kind && message.channel == channel &&
               message.number == number;
    }

    [[nodiscard]] constexpr bool same_source(const Binding& other) const noexcept {
        return kind == other.kind && channel == other.channel &&
               number == other.number;
    }

    bool operator==(const Binding&) const = default;
};

[[nodiscard]] constexpr Binding make_binding(Target target, MessageKind kind,
                                              std::uint8_t channel,
                                              std::uint8_t number) noexcept {
    return Binding{target, kind, channel, number, true};
}

enum class BindingStatus : std::uint8_t {
    assigned,
    conflict,
    invalid_target,
    invalid_message,
    capacity,
    busy,
};

// Fixed-size global mapping: one source per target, and one target per source.
// Preset slots use their stable 0..127 slot number; pedals use stable IDs.
class BindingSet final {
public:
    [[nodiscard]] BindingStatus assign(const Binding& binding) noexcept {
        if (!binding.target.valid()) return BindingStatus::invalid_target;
        if (!binding.valid()) return BindingStatus::invalid_message;

        std::size_t existing_target = size_;
        std::size_t pedal_count = 0U;
        for (std::size_t index = 0U; index < size_; ++index) {
            const auto& current = entries_[index];
            if (current.target.kind == TargetKind::pedal) ++pedal_count;
            if (current.target == binding.target) {
                existing_target = index;
            } else if (current.same_source(binding)) {
                return BindingStatus::conflict;
            }
        }

        if (existing_target < size_) {
            entries_[existing_target] = binding;
            return BindingStatus::assigned;
        }
        if (size_ >= entries_.size() ||
            (binding.target.kind == TargetKind::pedal &&
             pedal_count >= kMaximumPedalTargets)) {
            return BindingStatus::capacity;
        }
        entries_[size_] = binding;
        ++size_;
        return BindingStatus::assigned;
    }

    [[nodiscard]] BindingStatus clear(Target target) noexcept {
        if (!target.valid()) return BindingStatus::invalid_target;
        for (std::size_t index = 0U; index < size_; ++index) {
            if (entries_[index].target != target) continue;
            for (std::size_t move = index + 1U; move < size_; ++move) {
                entries_[move - 1U] = entries_[move];
            }
            --size_;
            entries_[size_] = Binding{};
            return BindingStatus::assigned;
        }
        return BindingStatus::assigned;
    }

    [[nodiscard]] const Binding* find_target(Target target) const noexcept {
        for (std::size_t index = 0U; index < size_; ++index) {
            if (entries_[index].target == target) return &entries_[index];
        }
        return nullptr;
    }

    [[nodiscard]] const Binding* find_message(const Message& message) const noexcept {
        if (!valid_message(message)) return nullptr;
        for (std::size_t index = 0U; index < size_; ++index) {
            if (entries_[index].matches(message)) return &entries_[index];
        }
        return nullptr;
    }

    [[nodiscard]] constexpr std::size_t size() const noexcept { return size_; }
    [[nodiscard]] constexpr std::size_t capacity() const noexcept {
        return entries_.size();
    }
    [[nodiscard]] const Binding& operator[](std::size_t index) const noexcept {
        return entries_[index];
    }

private:
    std::array<Binding, kMaximumBindings> entries_{};
    std::size_t size_ = 0U;
};

// Single-producer/single-consumer MIDI queue. One cell is reserved to
// distinguish full from empty, so Capacity=256 holds 255 events. Reset only
// after the MIDI producer has stopped; the overflow notice stays observable.
template <std::size_t Capacity>
class SpscEventQueue final {
    static_assert(Capacity >= 2U);
    static_assert(Capacity <= std::numeric_limits<std::uint32_t>::max());
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free,
                  "MIDI queue indices must remain lock-free");

public:
    [[nodiscard]] bool push(const Message& message) noexcept {
        if (!valid_message(message)) return false;
        const auto head = head_.load(std::memory_order_relaxed);
        const auto next = increment(head);
        if (next == tail_.load(std::memory_order_acquire)) {
            post_overflow_epoch_.store(true, std::memory_order_relaxed);
            overflow_.store(true, std::memory_order_release);
            return false;
        }
        auto queued = message;
        if (post_overflow_epoch_.load(std::memory_order_relaxed)) {
            const auto kind = static_cast<std::uint8_t>(queued.kind);
            queued.kind = static_cast<MessageKind>(kind | 0x80U);
        }
        events_[head] = queued;
        head_.store(next, std::memory_order_release);
        return true;
    }

    [[nodiscard]] bool pop(Message& message) noexcept {
        bool after_overflow = false;
        return pop(message, after_overflow);
    }

    [[nodiscard]] bool pop(Message& message, bool& after_overflow) noexcept {
        after_overflow = false;
        const auto tail = tail_.load(std::memory_order_relaxed);
        if (tail == head_.load(std::memory_order_acquire)) return false;
        message = events_[tail];
        auto kind = static_cast<std::uint8_t>(message.kind);
        after_overflow = (kind & 0x80U) != 0U;
        kind &= 0x7fU;
        message.kind = static_cast<MessageKind>(kind);
        tail_.store(increment(tail), std::memory_order_release);
        return true;
    }

    [[nodiscard]] bool take_overflow() noexcept {
        return overflow_.exchange(false, std::memory_order_acq_rel);
    }

    void reset_after_producer_stopped() noexcept {
        head_.store(0U, std::memory_order_relaxed);
        tail_.store(0U, std::memory_order_relaxed);
        if (!overflow_.load(std::memory_order_relaxed)) {
            post_overflow_epoch_.store(false, std::memory_order_relaxed);
        }
    }

    [[nodiscard]] static constexpr std::size_t capacity() noexcept {
        return Capacity;
    }
    [[nodiscard]] static constexpr std::size_t usable_capacity() noexcept {
        return Capacity - 1U;
    }

private:
    [[nodiscard]] static constexpr std::uint32_t increment(
        std::uint32_t index) noexcept {
        const auto next = index + 1U;
        return next == Capacity ? 0U : next;
    }

    std::array<Message, Capacity> events_{};
    alignas(64) std::atomic<std::uint32_t> head_{0U};
    alignas(64) std::atomic<std::uint32_t> tail_{0U};
    std::atomic<bool> overflow_{false};
    std::atomic<bool> post_overflow_epoch_{false};
};

enum class CommandKind : std::uint8_t {
    none,
    recall_preset,
    toggle_pedal,
    set_controller_value,
};

struct Command {
    CommandKind kind = CommandKind::none;
    std::uint32_t target_id = 0U;
    std::uint8_t value = 0U;
};

enum class OutcomeKind : std::uint8_t {
    none,
    command,
    learn_candidate,
    learning_conflict,
    learning_capacity,
    awaiting_learn_commit,
    queue_overflow,
};

struct Outcome {
    OutcomeKind kind = OutcomeKind::none;
    Command command{};
    Binding binding{};
    Target conflicting_target{};
};

// This core contains no device I/O and no audio processing. Call enqueue() on
// the MIDI producer thread; call process_next() on a control/UI thread. A
// learned candidate is committed only after the host persists pending_binding_set().
class MidiControllerCore final {
public:
    [[nodiscard]] bool enqueue(const Message& message) noexcept {
        return queue_.push(message);
    }

    [[nodiscard]] BindingStatus assign(const Binding& binding) noexcept {
        if (pending_learn_) return BindingStatus::busy;
        return bindings_.assign(binding);
    }

    // Publish a complete map only after its document has been persisted. Call
    // on the serialized control thread, never from the MIDI producer or audio
    // callback. Learn uses resolve_learn() so its candidate and persistence
    // outcome remain coupled.
    [[nodiscard]] bool commit_binding_set_after_persistence(
        const BindingSet& candidate, bool persistence_succeeded) noexcept {
        if (!persistence_succeeded || learning_ || pending_learn_) return false;
        bindings_ = candidate;
        return true;
    }

    [[nodiscard]] BindingStatus clear(Target target) noexcept {
        if (pending_learn_) return BindingStatus::busy;
        return bindings_.clear(target);
    }

    [[nodiscard]] const BindingSet& bindings() const noexcept { return bindings_; }

    [[nodiscard]] bool start_learning(Target target) noexcept {
        if (!target.valid() || pending_learn_) return false;
        learning_ = true;
        learning_target_ = target;
        return true;
    }

    void cancel_learning() noexcept {
        learning_ = false;
        pending_learn_ = false;
        pending_binding_ = Binding{};
    }

    [[nodiscard]] bool is_learning(Target target) const noexcept {
        return learning_ && learning_target_ == target;
    }

    [[nodiscard]] BindingSet pending_binding_set() const noexcept {
        auto candidate = bindings_;
        if (pending_learn_) (void)candidate.assign(pending_binding_);
        return candidate;
    }

    // Resolve the proposed binding after the host has attempted persistence.
    // Failure leaves the active map unchanged and keeps Learn armed.
    [[nodiscard]] bool resolve_learn(bool persisted) noexcept {
        if (!pending_learn_) return false;
        if (persisted &&
            bindings_.assign(pending_binding_) != BindingStatus::assigned) {
            return false;
        }
        pending_learn_ = false;
        pending_binding_ = Binding{};
        if (persisted) learning_ = false;
        return true;
    }

    // Runs on the control thread. This method only returns commands; the host
    // applies them via its prepared graph/preset switching path.
    [[nodiscard]] Outcome process_next() noexcept {
        if (pending_learn_) {
            return Outcome{OutcomeKind::awaiting_learn_commit};
        }
        if (queue_.take_overflow()) {
            for (auto& channel : cc_high_) channel.reset();
            for (auto& channel : cc_requires_release_) channel.set();
            return Outcome{OutcomeKind::queue_overflow};
        }

        Message message;
        bool after_overflow = false;
        if (!queue_.pop(message, after_overflow) || !valid_message(message)) {
            return Outcome{};
        }

        const Binding* binding = learning_ ? nullptr : bindings_.find_message(message);
        const bool continuous_controller =
            message.kind == MessageKind::control_change &&
            ((learning_ &&
              learning_target_.kind == TargetKind::controller_source) ||
             (!learning_ && binding != nullptr &&
              binding->target.kind == TargetKind::controller_source));
        if (message.kind == MessageKind::control_change &&
            continuous_controller) {
            auto& requires_release = cc_requires_release_[message.channel - 1U];
            if (requires_release.test(message.number)) {
                // Discard every queued value from before the overrun. The
                // first message tagged after it is a fresh continuous value,
                // regardless of which side of the pedal threshold it uses.
                if (!after_overflow) return Outcome{};
                requires_release.reset(message.number);
            }
            cc_high_[message.channel - 1U].set(
                message.number, message.value >= 64U);
        } else if (message.kind == MessageKind::control_change) {
            auto& high = cc_high_[message.channel - 1U];
            const bool is_high = message.value >= 64U;
            auto& requires_release = cc_requires_release_[message.channel - 1U];
            if (requires_release.test(message.number)) {
                // Events queued before the overflow notice cannot count as a
                // fresh release or press in the recovery sequence.
                if (!after_overflow) return Outcome{};
                if (is_high) {
                    high.set(message.number);
                    if (!learning_) return Outcome{};
                } else {
                    requires_release.reset(message.number);
                    high.reset(message.number);
                    if (!learning_) return Outcome{};
                }
            } else {
                const bool was_high = high.test(message.number);
                high.set(message.number, is_high);
                if (!learning_ && (!is_high || was_high)) return Outcome{};
            }
        }

        if (learning_) {
            if (learning_target_.kind == TargetKind::controller_source &&
                message.kind != MessageKind::control_change) {
                return Outcome{};
            }
            const auto candidate = make_binding(learning_target_, message.kind,
                                                message.channel, message.number);
            auto proposed = bindings_;
            const auto status = proposed.assign(candidate);
            if (status == BindingStatus::conflict) {
                const auto* existing = bindings_.find_message(message);
                return Outcome{OutcomeKind::learning_conflict, {}, {},
                               existing == nullptr ? Target{} : existing->target};
            }
            if (status != BindingStatus::assigned) {
                return Outcome{OutcomeKind::learning_capacity};
            }
            pending_binding_ = candidate;
            pending_learn_ = true;
            return Outcome{OutcomeKind::learn_candidate, {}, candidate};
        }

        if (binding == nullptr) return Outcome{};
        const auto command_kind =
            binding->target.kind == TargetKind::preset_slot
                ? CommandKind::recall_preset
                : binding->target.kind == TargetKind::pedal
                    ? CommandKind::toggle_pedal
                    : CommandKind::set_controller_value;
        return Outcome{OutcomeKind::command,
                       Command{command_kind, binding->target.id, message.value}};
    }

    // Call only after the MIDI producer is stopped. Binding assignments are
    // intentionally retained across device changes.
    void reset_after_device_stopped() noexcept {
        queue_.reset_after_producer_stopped();
        for (auto& channel : cc_high_) channel.reset();
        for (auto& channel : cc_requires_release_) channel.reset();
        cancel_learning();
    }

private:
    SpscEventQueue<kMidiQueueCapacity> queue_{};
    BindingSet bindings_{};
    std::array<std::bitset<128U>, 16U> cc_high_{};
    std::array<std::bitset<128U>, 16U> cc_requires_release_{};
    Target learning_target_{};
    Binding pending_binding_{};
    bool learning_ = false;
    bool pending_learn_ = false;
};

}  // namespace tabletfx::audio::midi
