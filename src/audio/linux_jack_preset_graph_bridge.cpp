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
        auto candidate = std::make_unique<WasapiPresetGraphProcessor>();
        const auto processor_block_frames = static_cast<std::uint32_t>(
            std::min<std::size_t>(capacity_frames,
                                  kMaximumProcessorBlockFrames));
        const WasapiRuntimeInfo runtime{
            sample_rate_hz, processor_block_frames, channels, channels};
        if (!candidate->configure_initial(
                document, scene_id, runtime, asset_root, error,
                input_calibration_reference_db_u)) {
            return false;
        }

        const std::size_t workspace_frames = std::min<std::size_t>(
            capacity_frames, kMaximumProcessorBlockFrames);
        const std::size_t samples = workspace_frames * channels;
        std::vector<float> input(samples, 0.0F);
        std::vector<float> output(samples, 0.0F);
        processor_ = std::move(candidate);
        input_interleaved_ = std::move(input);
        output_interleaved_ = std::move(output);
        sample_rate_hz_ = sample_rate_hz;
        channels_ = channels;
        capacity_frames_ = capacity_frames;
        oversized_callback_count_.store(0U, std::memory_order_relaxed);
        requested_capacity_frames_.store(0U, std::memory_order_relaxed);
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

std::size_t LinuxJackPresetGraphBridge::workspace_bytes() const noexcept {
    return (input_interleaved_.capacity() + output_interleaved_.capacity()) *
           sizeof(float);
}

std::size_t LinuxJackPresetGraphBridge::memory_bytes() const noexcept {
    return sizeof(*this) + workspace_bytes() +
        (processor_ == nullptr ? 0U : processor_->memory_bytes());
}

} // namespace tabletfx::audio
