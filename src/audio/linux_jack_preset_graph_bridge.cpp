#include "tabletfx/audio/linux_jack_preset_graph_bridge.hpp"

#include <algorithm>
#include <cstring>
#include <exception>
#include <limits>
#include <new>
#include <utility>

namespace tabletfx::audio {
namespace {

static_assert(std::atomic<std::uint32_t>::is_always_lock_free);
static_assert(std::atomic<bool>::is_always_lock_free);

bool supported_channels(const std::uint16_t channels) noexcept {
    return channels == 1U || channels == 2U;
}

} // namespace

LinuxJackPresetGraphBridge::~LinuxJackPresetGraphBridge() = default;

bool LinuxJackPresetGraphBridge::prepare(
    const preset::PresetDocument& document, const std::string_view scene_id,
    const std::uint32_t sample_rate_hz, const std::uint16_t channels,
    const std::size_t capacity_frames, std::string& error) {
    return prepare(document, scene_id, sample_rate_hz, channels,
                   capacity_frames, std::filesystem::path{}, error);
}

bool LinuxJackPresetGraphBridge::prepare(
    const preset::PresetDocument& document, const std::string_view scene_id,
    const std::uint32_t sample_rate_hz, const std::uint16_t channels,
    const std::size_t capacity_frames,
    const std::filesystem::path& asset_root, std::string& error,
    const std::optional<double> input_calibration_reference_db_u) {
    if (processor_ != nullptr) {
        error = "Linux JACK preset graph bridge is already prepared";
        return false;
    }
    if (sample_rate_hz < 8000U || sample_rate_hz > 192000U ||
        !supported_channels(channels) || capacity_frames == 0U ||
        capacity_frames > kMaximumCallbackFrames ||
        capacity_frames > std::numeric_limits<std::size_t>::max() / channels) {
        error = "Linux JACK preset graph bridge requires mono/stereo, 8–192 kHz, and bounded blocks";
        return false;
    }

    try {
        const std::uint64_t requested_graph_frames =
            static_cast<std::uint64_t>(capacity_frames) *
                kEngineSampleRateHz + sample_rate_hz - 1U;
        const std::size_t graph_frames_for_callback = static_cast<std::size_t>(
            requested_graph_frames / sample_rate_hz);
        const std::size_t workspace_frames = std::min<std::size_t>(
            kMaximumProcessorBlockFrames,
            std::max(std::min<std::size_t>(capacity_frames,
                                           kMaximumProcessorBlockFrames),
                     graph_frames_for_callback));
        auto candidate = std::make_unique<WasapiPresetGraphProcessor>();
        const auto processor_block_frames = static_cast<std::uint32_t>(
            workspace_frames);
        const WasapiRuntimeInfo runtime{
            kEngineSampleRateHz, processor_block_frames, channels, channels};
        if (!candidate->configure_initial(
                document, scene_id, runtime, asset_root, error,
                input_calibration_reference_db_u)) {
            return false;
        }

        bool conversion_active = sample_rate_hz != kEngineSampleRateHz;
        std::size_t input_chunk_frames = 0U;
        std::size_t boundary_latency_frames = 0U;
        if (conversion_active) {
            constexpr std::size_t kRateBoundaryGuardFrames = 16U;
            const std::size_t usable_graph_frames =
                workspace_frames > kRateBoundaryGuardFrames
                    ? workspace_frames - kRateBoundaryGuardFrames
                    : 1U;
            const std::uint64_t maximum_device_chunk =
                static_cast<std::uint64_t>(usable_graph_frames) *
                sample_rate_hz / kEngineSampleRateHz;
            input_chunk_frames = std::max<std::size_t>(
                1U, std::min({capacity_frames, workspace_frames,
                              static_cast<std::size_t>(maximum_device_chunk)}));
            const std::size_t input_adapter_capacity = input_chunk_frames +
                detail::FloatRateBoundaryAdapter::kTapCount + 2U;
            const std::size_t output_adapter_capacity = workspace_frames +
                detail::FloatRateBoundaryAdapter::kTapCount * 2U + 2U;
            if (!input_rate_adapter_.configure(
                    sample_rate_hz, kEngineSampleRateHz, channels,
                    input_adapter_capacity) ||
                !output_rate_adapter_.configure(
                    kEngineSampleRateHz, sample_rate_hz, channels,
                    output_adapter_capacity)) {
                input_rate_adapter_.disable();
                output_rate_adapter_.disable();
                error = "could not configure bounded Linux JACK rate converters";
                return false;
            }
            const std::uint64_t input_latency_device_frames =
                static_cast<std::uint64_t>(
                    input_rate_adapter_.latency_output_frames()) *
                    sample_rate_hz + kEngineSampleRateHz - 1U;
            boundary_latency_frames = static_cast<std::size_t>(
                input_latency_device_frames / kEngineSampleRateHz) +
                output_rate_adapter_.latency_output_frames();
        }

        const std::size_t samples = workspace_frames * channels;
        std::vector<float> input(samples, 0.0F);
        std::vector<float> output(samples, 0.0F);
        processor_ = std::move(candidate);
        input_interleaved_ = std::move(input);
        output_interleaved_ = std::move(output);
        sample_rate_hz_ = sample_rate_hz;
        channels_ = channels;
        capacity_frames_ = capacity_frames;
        rate_input_chunk_frames_ = input_chunk_frames;
        rate_boundary_latency_frames_ = boundary_latency_frames;
        startup_silence_remaining_frames_ = boundary_latency_frames;
        sample_rate_conversion_active_ = conversion_active;
        oversized_callback_count_.store(0U, std::memory_order_relaxed);
        requested_capacity_frames_.store(0U, std::memory_order_relaxed);
        rate_boundary_underflow_frames_.store(0U, std::memory_order_relaxed);
        bridge_callback_failed_.store(false, std::memory_order_relaxed);
        error.clear();
        return true;
    } catch (const std::exception& exception) {
        error = std::string("could not prepare Linux JACK preset graph bridge: ") +
                exception.what();
        return false;
    } catch (...) {
        error = "could not prepare Linux JACK preset graph bridge";
        return false;
    }
}

bool LinuxJackPresetGraphBridge::request(
    const preset::PresetDocument& document, const std::string_view scene_id,
    const GraphTailPolicy tail_policy, std::string& error) {
    return request(document, scene_id, tail_policy,
                   std::filesystem::path{}, error);
}

bool LinuxJackPresetGraphBridge::request(
    const preset::PresetDocument& document, const std::string_view scene_id,
    const GraphTailPolicy tail_policy,
    const std::filesystem::path& asset_root, std::string& error) {
    if (processor_ == nullptr || !processor_->ready()) {
        error = "Linux JACK preset graph bridge is not ready";
        return false;
    }
    return processor_->request(document, scene_id, tail_policy,
                               asset_root, error);
}

bool LinuxJackPresetGraphBridge::reclaim_retired() noexcept {
    return processor_ != nullptr && processor_->reclaim_retired();
}

void LinuxJackPresetGraphBridge::clear_output(
    const std::array<float*, 2U>& output_planes,
    const std::uint32_t frames) const noexcept {
    const auto active_channels = channels_ == 0U
        ? 2U : std::min<std::uint16_t>(channels_, 2U);
    for (std::uint16_t channel = 0U; channel < active_channels; ++channel) {
        if (output_planes[channel] != nullptr) {
            std::fill_n(output_planes[channel], frames, 0.0F);
        }
    }
}

void LinuxJackPresetGraphBridge::process(
    const std::array<const float*, 2U>& input_planes,
    const std::array<float*, 2U>& output_planes,
    const std::uint32_t frames) noexcept {
    if (frames == 0U) return;
    if (processor_ == nullptr || !processor_->ready() || channels_ == 0U ||
        capacity_frames_ == 0U) {
        clear_output(output_planes, frames);
        bridge_callback_failed_.store(true, std::memory_order_release);
        return;
    }

    if (frames > capacity_frames_) {
        oversized_callback_count_.fetch_add(1U, std::memory_order_relaxed);
        auto requested = requested_capacity_frames_.load(
            std::memory_order_relaxed);
        while (requested < frames &&
               !requested_capacity_frames_.compare_exchange_weak(
                   requested, frames, std::memory_order_relaxed,
                   std::memory_order_relaxed)) {
        }

        bool buffers_valid = true;
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            buffers_valid = buffers_valid && input_planes[channel] != nullptr &&
                            output_planes[channel] != nullptr;
        }
        if (!buffers_valid) {
            clear_output(output_planes, frames);
            bridge_callback_failed_.store(true, std::memory_order_release);
            return;
        }

        // Keep the output continuous while the control thread prepares a
        // bridge with sufficient workspace. This is a planar Float32 copy;
        // endpoint-format conversion remains owned by JACK/device I/O.
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            std::memmove(output_planes[channel], input_planes[channel],
                         static_cast<std::size_t>(frames) * sizeof(float));
        }
        return;
    }

    bool buffers_valid = true;
    for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
        buffers_valid = buffers_valid && input_planes[channel] != nullptr &&
                        output_planes[channel] != nullptr;
    }
    if (!buffers_valid) {
        clear_output(output_planes, frames);
        bridge_callback_failed_.store(true, std::memory_order_release);
        return;
    }

    if (sample_rate_conversion_active_) {
        process_rate_converted(input_planes, output_planes, frames);
        return;
    }

    const auto channel_count = static_cast<std::size_t>(channels_);
    std::uint32_t processed_frames = 0U;
    while (processed_frames < frames) {
        const auto block_frames = std::min<std::uint32_t>(
            kMaximumProcessorBlockFrames, frames - processed_frames);
        for (std::uint32_t frame = 0U; frame < block_frames; ++frame) {
            const auto interleaved_offset =
                static_cast<std::size_t>(frame) * channel_count;
            const auto planar_offset = processed_frames + frame;
            for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                input_interleaved_[interleaved_offset + channel] =
                    input_planes[channel][planar_offset];
            }
        }

        WasapiPresetGraphProcessor::process_callback(
            processor_.get(), input_interleaved_.data(), channels_,
            output_interleaved_.data(), channels_, block_frames);
        for (std::uint32_t frame = 0U; frame < block_frames; ++frame) {
            const auto interleaved_offset =
                static_cast<std::size_t>(frame) * channel_count;
            const auto planar_offset = processed_frames + frame;
            for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                output_planes[channel][planar_offset] =
                    output_interleaved_[interleaved_offset + channel];
            }
        }
        processed_frames += block_frames;
    }
}

void LinuxJackPresetGraphBridge::process_rate_converted(
    const std::array<const float*, 2U>& input_planes,
    const std::array<float*, 2U>& output_planes,
    const std::uint32_t frames) noexcept {
    const std::size_t channel_count = static_cast<std::size_t>(channels_);
    const std::size_t workspace_frames =
        input_interleaved_.size() / channel_count;
    if (workspace_frames == 0U || rate_input_chunk_frames_ == 0U) {
        clear_output(output_planes, frames);
        bridge_callback_failed_.store(true, std::memory_order_release);
        return;
    }

    std::uint32_t output_written = 0U;
    if (startup_silence_remaining_frames_ > 0U) {
        const std::uint32_t silence_frames = static_cast<std::uint32_t>(
            std::min<std::size_t>(startup_silence_remaining_frames_, frames));
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            std::fill_n(output_planes[channel], silence_frames, 0.0F);
        }
        startup_silence_remaining_frames_ -= silence_frames;
        output_written = silence_frames;
    }

    const auto drain_output = [&]() noexcept {
        while (output_written < frames) {
            const std::size_t requested_frames = std::min<std::size_t>(
                workspace_frames, frames - output_written);
            const std::size_t converted_frames = output_rate_adapter_.pull(
                input_interleaved_.data(), requested_frames);
            if (converted_frames == 0U) break;
            for (std::size_t frame = 0U; frame < converted_frames; ++frame) {
                const std::size_t interleaved_offset = frame * channel_count;
                const std::size_t planar_offset = output_written + frame;
                for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                    output_planes[channel][planar_offset] =
                        input_interleaved_[interleaved_offset + channel];
                }
            }
            output_written += static_cast<std::uint32_t>(converted_frames);
        }
    };

    drain_output();
    std::uint32_t input_consumed = 0U;
    while (input_consumed < frames) {
        const std::uint32_t input_frames = static_cast<std::uint32_t>(
            std::min<std::size_t>(rate_input_chunk_frames_,
                                  frames - input_consumed));
        for (std::uint32_t frame = 0U; frame < input_frames; ++frame) {
            const std::size_t interleaved_offset =
                static_cast<std::size_t>(frame) * channel_count;
            const std::size_t planar_offset = input_consumed + frame;
            for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
                input_interleaved_[interleaved_offset + channel] =
                    input_planes[channel][planar_offset];
            }
        }
        if (input_rate_adapter_.push(input_interleaved_.data(), input_frames) != 0U) {
            clear_output(output_planes, frames);
            bridge_callback_failed_.store(true, std::memory_order_release);
            return;
        }
        input_consumed += input_frames;

        while (true) {
            const std::size_t graph_frames = input_rate_adapter_.pull(
                input_interleaved_.data(), workspace_frames);
            if (graph_frames == 0U) break;
            WasapiPresetGraphProcessor::process_callback(
                processor_.get(), input_interleaved_.data(), channels_,
                output_interleaved_.data(), channels_,
                static_cast<std::uint32_t>(graph_frames));
            if (output_rate_adapter_.push(output_interleaved_.data(),
                                          graph_frames) != 0U) {
                clear_output(output_planes, frames);
                bridge_callback_failed_.store(true, std::memory_order_release);
                return;
            }
            drain_output();
        }
    }

    if (output_written < frames) {
        const std::uint32_t missing_frames = frames - output_written;
        for (std::uint16_t channel = 0U; channel < channels_; ++channel) {
            std::fill_n(output_planes[channel] + output_written,
                        missing_frames, 0.0F);
        }
        if (startup_silence_remaining_frames_ == 0U) {
            rate_boundary_underflow_frames_.fetch_add(
                missing_frames, std::memory_order_relaxed);
        }
    }
}

bool LinuxJackPresetGraphBridge::ready() const noexcept {
    return processor_ != nullptr && processor_->ready();
}

bool LinuxJackPresetGraphBridge::callback_failed() const noexcept {
    return processor_ == nullptr ||
        bridge_callback_failed_.load(std::memory_order_acquire) ||
        processor_->callback_failed();
}

std::string_view LinuxJackPresetGraphBridge::active_preset_id() const noexcept {
    return processor_ == nullptr ? std::string_view{}
                                 : processor_->active_preset_id();
}

std::string_view LinuxJackPresetGraphBridge::active_scene_id() const noexcept {
    return processor_ == nullptr ? std::string_view{}
                                 : processor_->active_scene_id();
}

bool LinuxJackPresetGraphBridge::set_input_gain_db(
    const float gain_db) noexcept {
    return processor_ != nullptr && processor_->set_input_gain_db(gain_db);
}

bool LinuxJackPresetGraphBridge::set_output_gain_db(
    const float gain_db) noexcept {
    return processor_ != nullptr && processor_->set_output_gain_db(gain_db);
}

bool LinuxJackPresetGraphBridge::set_controller_value(
    const std::string_view source_id,
    const float normalized_position) noexcept {
    return processor_ != nullptr &&
           processor_->set_controller_value(source_id, normalized_position);
}

float LinuxJackPresetGraphBridge::input_gain_db() const noexcept {
    return processor_ == nullptr ? 0.0F : processor_->input_gain_db();
}

float LinuxJackPresetGraphBridge::output_gain_db() const noexcept {
    return processor_ == nullptr ? 0.0F : processor_->output_gain_db();
}

bool LinuxJackPresetGraphBridge::set_input_gate_enabled(
    const bool enabled) noexcept {
    return processor_ != nullptr && processor_->set_input_gate_enabled(enabled);
}

bool LinuxJackPresetGraphBridge::set_input_gate_threshold_db(
    const float threshold_db) noexcept {
    return processor_ != nullptr &&
           processor_->set_input_gate_threshold_db(threshold_db);
}

bool LinuxJackPresetGraphBridge::input_gate_enabled() const noexcept {
    return processor_ != nullptr && processor_->input_gate_enabled();
}

float LinuxJackPresetGraphBridge::input_gate_threshold_db() const noexcept {
    return processor_ == nullptr ? -62.0F
                                 : processor_->input_gate_threshold_db();
}

float LinuxJackPresetGraphBridge::take_input_peak() noexcept {
    return processor_ == nullptr ? 0.0F : processor_->take_input_peak();
}

float LinuxJackPresetGraphBridge::take_output_peak() noexcept {
    return processor_ == nullptr ? 0.0F : processor_->take_output_peak();
}

float LinuxJackPresetGraphBridge::output_correlation() const noexcept {
    return processor_ == nullptr ? 1.0F : processor_->output_correlation();
}

std::size_t LinuxJackPresetGraphBridge::workspace_bytes() const noexcept {
    return (input_interleaved_.capacity() + output_interleaved_.capacity()) *
           sizeof(float);
}

std::size_t LinuxJackPresetGraphBridge::memory_bytes() const noexcept {
    return sizeof(*this) + workspace_bytes() +
        rate_boundary_memory_bytes() +
        (processor_ == nullptr ? 0U : processor_->memory_bytes());
}

} // namespace tabletfx::audio
