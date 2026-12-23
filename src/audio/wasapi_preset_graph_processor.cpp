#include "tabletfx/audio/wasapi_preset_graph_processor.hpp"

#include "tabletfx/channel_conversion.hpp"

#include <algorithm>
#include <bit>
#include <cmath>
#include <limits>
#include <utility>
#include <vector>

namespace tabletfx::audio {
namespace {

bool supported_channels(const std::uint16_t channels) noexcept {
    return channels == 1U || channels == 2U;
}

void accumulate_peak(std::atomic<std::uint32_t>& peak_bits,
                     const float peak) noexcept {
    std::uint32_t previous_bits = peak_bits.load(std::memory_order_relaxed);
    while (std::bit_cast<float>(previous_bits) < peak &&
           !peak_bits.compare_exchange_weak(
               previous_bits, std::bit_cast<std::uint32_t>(peak),
               std::memory_order_relaxed, std::memory_order_relaxed)) {}
}

float block_peak(const std::span<const float> samples) noexcept {
    float peak = 0.0F;
    for (const float sample : samples) {
        const float magnitude = std::isfinite(sample) ? std::abs(sample) : 2.0F;
        peak = std::max(peak, magnitude);
    }
    return peak;
}

} // namespace

struct WasapiPresetGraphProcessor::Impl final {
    PresetGraphRuntime graph;
    std::vector<float> input_scratch;
    std::vector<float> output_scratch;
    WasapiRuntimeInfo runtime{};
    std::uint16_t graph_channels = 0U;
    std::atomic<bool> ready{false};
    std::atomic<bool> callback_failed{false};
    std::atomic<std::uint32_t> final_output_peak_bits{0U};

    void record_final_output_peak(const std::span<const float> output) noexcept {
        accumulate_peak(final_output_peak_bits, block_peak(output));
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        return sizeof(WasapiPresetGraphProcessor) + sizeof(*this) +
            (input_scratch.capacity() + output_scratch.capacity()) * sizeof(float) +
            graph.memory_bytes();
    }
};

WasapiPresetGraphProcessor::WasapiPresetGraphProcessor()
    : impl_(std::make_unique<Impl>()) {}

WasapiPresetGraphProcessor::~WasapiPresetGraphProcessor() = default;

bool WasapiPresetGraphProcessor::configure_initial(
    const preset::PresetDocument& document, const std::string_view scene_id,
    const WasapiRuntimeInfo& runtime, std::string& error,
    const std::optional<double> input_calibration_reference_db_u) {
    return configure_initial(document, scene_id, runtime,
                             std::filesystem::path{}, error,
                             input_calibration_reference_db_u);
}

bool WasapiPresetGraphProcessor::configure_initial(
    const preset::PresetDocument& document, const std::string_view scene_id,
    const WasapiRuntimeInfo& runtime,
    const std::filesystem::path& asset_root, std::string& error,
    const std::optional<double> input_calibration_reference_db_u) {
    if (impl_ == nullptr || impl_->ready.load(std::memory_order_acquire) ||
        !supported_channels(runtime.input_channels) ||
        !supported_channels(runtime.output_channels) ||
        runtime.sample_rate_hz < 8000U || runtime.sample_rate_hz > 192000U ||
        runtime.max_block_frames == 0U || runtime.max_block_frames > 8192U) {
        error = "preset WASAPI route requires mono/stereo 8–192 kHz and bounded blocks";
        return false;
    }
    const std::uint16_t graph_channels =
        document.routing.input_layout == preset::ChannelLayout::mono ? 1U : 2U;
    if (document.routing.output_layout != document.routing.input_layout ||
        (graph_channels != 1U && graph_channels != 2U) ||
        runtime.max_block_frames >
            std::numeric_limits<std::size_t>::max() / graph_channels) {
        error = "preset WASAPI route requires matching mono/stereo preset layouts";
        return false;
    }
    try {
        const std::size_t samples =
            static_cast<std::size_t>(runtime.max_block_frames) * graph_channels;
        if (runtime.input_channels != graph_channels) {
            impl_->input_scratch.assign(samples, 0.0F);
        } else {
            std::vector<float>().swap(impl_->input_scratch);
        }
        if (runtime.output_channels != graph_channels) {
            impl_->output_scratch.assign(samples, 0.0F);
        } else {
            std::vector<float>().swap(impl_->output_scratch);
        }
        if (!impl_->graph.configure(static_cast<float>(runtime.sample_rate_hz),
                                    graph_channels,
                                    runtime.max_block_frames, error,
                                    input_calibration_reference_db_u) ||
            !impl_->graph.load_initial(document, scene_id, asset_root, error)) {
            std::vector<float>().swap(impl_->input_scratch);
            std::vector<float>().swap(impl_->output_scratch);
            return false;
        }
        impl_->runtime = runtime;
        impl_->graph_channels = graph_channels;
        impl_->callback_failed.store(false, std::memory_order_relaxed);
        impl_->ready.store(true, std::memory_order_release);
        error.clear();
        return true;
    } catch (...) {
        std::vector<float>().swap(impl_->input_scratch);
        std::vector<float>().swap(impl_->output_scratch);
        error = "could not prepare preset WASAPI processing buffers";
        return false;
    }
}

bool WasapiPresetGraphProcessor::request(
    const preset::PresetDocument& document, const std::string_view scene_id,
    const GraphTailPolicy tail_policy, std::string& error) {
    return request(document, scene_id, tail_policy,
                   std::filesystem::path{}, error);
}

bool WasapiPresetGraphProcessor::request(
    const preset::PresetDocument& document, const std::string_view scene_id,
    const GraphTailPolicy tail_policy,
    const std::filesystem::path& asset_root, std::string& error) {
    if (impl_ == nullptr || !impl_->ready.load(std::memory_order_acquire)) {
        error = "preset WASAPI route is not ready";
        return false;
    }
    return impl_->graph.request(document, scene_id, tail_policy,
                                asset_root, error);
}

bool WasapiPresetGraphProcessor::reclaim_retired() noexcept {
    return impl_ != nullptr && impl_->ready.load(std::memory_order_acquire) &&
           impl_->graph.reclaim_retired();
}

bool WasapiPresetGraphProcessor::process(
    const float* const input_interleaved, const std::uint16_t input_channels,
    float* const output_interleaved, const std::uint16_t output_channels,
    const std::uint32_t frames) noexcept {
    if (output_interleaved == nullptr || !supported_channels(output_channels) ||
        frames == 0U || frames > 8192U) {
        if (impl_ != nullptr) {
            impl_->callback_failed.store(true, std::memory_order_release);
        }
        return false;
    }
    const std::size_t output_samples =
        static_cast<std::size_t>(frames) * output_channels;
    std::fill_n(output_interleaved, output_samples, 0.0F);
    if (input_interleaved == nullptr || !supported_channels(input_channels)) {
        if (impl_ != nullptr) {
            impl_->callback_failed.store(true, std::memory_order_release);
            impl_->record_final_output_peak(
                std::span<const float>(output_interleaved, output_samples));
        }
        return false;
    }
    const std::size_t input_samples =
        static_cast<std::size_t>(frames) * input_channels;
    const auto input = std::span<const float>(input_interleaved, input_samples);
    const auto output = std::span<float>(output_interleaved, output_samples);

    if (impl_ == nullptr || !impl_->ready.load(std::memory_order_acquire)) {
        const auto conversion = tabletfx::convert_channels(
            input, input_channels, output, output_channels);
        if (impl_ != nullptr) {
            if (!conversion.succeeded()) {
                impl_->callback_failed.store(true, std::memory_order_release);
            }
            impl_->record_final_output_peak(output);
        }
        return conversion.succeeded();
    }
    if (frames > impl_->runtime.max_block_frames) {
        (void)tabletfx::convert_channels(
            input, input_channels, output, output_channels);
        impl_->record_final_output_peak(output);
        impl_->callback_failed.store(true, std::memory_order_release);
        return false;
    }

    const std::size_t graph_samples =
        static_cast<std::size_t>(frames) * impl_->graph_channels;
    const float* graph_input_data = input_interleaved;
    if (input_channels != impl_->graph_channels) {
        const auto graph_input_scratch = std::span<float>(
            impl_->input_scratch.data(), graph_samples);
        const auto to_graph = tabletfx::convert_channels(
            input, input_channels, graph_input_scratch, impl_->graph_channels);
        if (!to_graph.succeeded()) {
            (void)tabletfx::convert_channels(
                input, input_channels, output, output_channels);
            impl_->record_final_output_peak(output);
            impl_->callback_failed.store(true, std::memory_order_release);
            return false;
        }
        graph_input_data = graph_input_scratch.data();
    }
    const auto graph_input = std::span<const float>(graph_input_data, graph_samples);
    auto graph_output = output;
    if (output_channels != impl_->graph_channels) {
        graph_output = std::span<float>(
            impl_->output_scratch.data(), graph_samples);
    }
    if (!impl_->graph.process(graph_input, graph_output)) {
        (void)tabletfx::convert_channels(
            input, input_channels, output, output_channels);
        impl_->record_final_output_peak(output);
        impl_->callback_failed.store(true, std::memory_order_release);
        return false;
    }
    if (output_channels != impl_->graph_channels) {
        const auto from_graph = tabletfx::convert_channels(
            std::span<const float>(impl_->output_scratch.data(), graph_samples),
            impl_->graph_channels, output, output_channels);
        if (!from_graph.succeeded()) {
            (void)tabletfx::convert_channels(
                input, input_channels, output, output_channels);
            impl_->record_final_output_peak(output);
            impl_->callback_failed.store(true, std::memory_order_release);
            return false;
        }
        impl_->record_final_output_peak(output);
    }
    return true;
}

bool WasapiPresetGraphProcessor::set_input_gain_db(const float gain_db) noexcept {
    return impl_ != nullptr && impl_->ready.load(std::memory_order_acquire) &&
           impl_->graph.set_input_gain_db(gain_db);
}

bool WasapiPresetGraphProcessor::set_output_gain_db(const float gain_db) noexcept {
    return impl_ != nullptr && impl_->ready.load(std::memory_order_acquire) &&
           impl_->graph.set_output_gain_db(gain_db);
}

bool WasapiPresetGraphProcessor::set_controller_value(
    const std::string_view source_id,
    const float normalized_position) noexcept {
    return impl_ != nullptr && impl_->ready.load(std::memory_order_acquire) &&
           impl_->graph.set_controller_value(source_id, normalized_position);
}

float WasapiPresetGraphProcessor::input_gain_db() const noexcept {
    return impl_ == nullptr ? 0.0F : impl_->graph.input_gain_db();
}

float WasapiPresetGraphProcessor::output_gain_db() const noexcept {
    return impl_ == nullptr ? 0.0F : impl_->graph.output_gain_db();
}

bool WasapiPresetGraphProcessor::set_input_gate_enabled(
    const bool enabled) noexcept {
    return impl_ != nullptr && impl_->ready.load(std::memory_order_acquire) &&
           impl_->graph.set_input_gate_enabled(enabled);
}

bool WasapiPresetGraphProcessor::set_input_gate_threshold_db(
    const float threshold_db) noexcept {
    return impl_ != nullptr && impl_->ready.load(std::memory_order_acquire) &&
           impl_->graph.set_input_gate_threshold_db(threshold_db);
}

bool WasapiPresetGraphProcessor::input_gate_enabled() const noexcept {
    return impl_ != nullptr && impl_->graph.input_gate_enabled();
}

float WasapiPresetGraphProcessor::input_gate_threshold_db() const noexcept {
    return impl_ == nullptr ? -62.0F : impl_->graph.input_gate_threshold_db();
}

float WasapiPresetGraphProcessor::take_input_peak() noexcept {
    return impl_ == nullptr ? 0.0F : impl_->graph.take_input_peak();
}

float WasapiPresetGraphProcessor::take_output_peak() noexcept {
    if (impl_ == nullptr) return 0.0F;
    const float final_peak = std::bit_cast<float>(
        impl_->final_output_peak_bits.exchange(0U, std::memory_order_relaxed));
    if (!impl_->ready.load(std::memory_order_acquire)) return final_peak;
    if (impl_->runtime.output_channels == impl_->graph_channels) {
        return std::max(final_peak, impl_->graph.take_output_peak());
    }
    (void)impl_->graph.take_output_peak();
    return final_peak;
}

float WasapiPresetGraphProcessor::output_correlation() const noexcept {
    return impl_ == nullptr ? 1.0F : impl_->graph.output_correlation();
}

void WasapiPresetGraphProcessor::process_callback(
    void* const context, const float* const input_interleaved,
    const std::uint16_t input_channels, float* const output_interleaved,
    const std::uint16_t output_channels, const std::uint32_t frames) noexcept {
    if (context == nullptr) {
        if (output_interleaved != nullptr && output_channels <= 8U &&
            frames <= 8192U) {
            std::fill_n(output_interleaved,
                        static_cast<std::size_t>(frames) * output_channels, 0.0F);
        }
        return;
    }
    (void)static_cast<WasapiPresetGraphProcessor*>(context)->process(
        input_interleaved, input_channels, output_interleaved,
        output_channels, frames);
}

bool WasapiPresetGraphProcessor::ready() const noexcept {
    return impl_ != nullptr && impl_->ready.load(std::memory_order_acquire);
}

bool WasapiPresetGraphProcessor::callback_failed() const noexcept {
    return impl_ == nullptr ||
        impl_->callback_failed.load(std::memory_order_acquire);
}

std::string_view WasapiPresetGraphProcessor::active_preset_id() const noexcept {
    return impl_ != nullptr && ready() ? impl_->graph.active_preset_id()
                                      : std::string_view{};
}

std::string_view WasapiPresetGraphProcessor::active_scene_id() const noexcept {
    return impl_ != nullptr && ready() ? impl_->graph.active_scene_id()
                                      : std::string_view{};
}

std::size_t WasapiPresetGraphProcessor::memory_bytes() const noexcept {
    return impl_ == nullptr ? sizeof(*this) : impl_->memory_bytes();
}

} // namespace tabletfx::audio
