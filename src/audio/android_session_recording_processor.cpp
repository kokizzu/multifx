#include "tabletfx/audio/android_session_recording_processor.hpp"

#include <exception>

namespace tabletfx::audio {

static_assert(std::atomic<PairedSessionRecorder*>::is_always_lock_free,
              "Android session callback recorder pointer must be lock-free");

AndroidSessionRecordingProcessor::AndroidSessionRecordingProcessor(
    const std::size_t ring_capacity_frames) noexcept
    : ring_capacity_frames_(ring_capacity_frames) {}

bool AndroidSessionRecordingProcessor::prepare(
    const std::uint32_t sample_rate_hz,
    const std::uint16_t input_channels,
    const std::uint16_t output_channels,
    const AndroidFloatProcessorCallback processor,
    void* const processor_context) noexcept {
    if (processor == nullptr || sample_rate_hz < 8000U ||
        sample_rate_hz > 192000U || input_channels == 0U ||
        input_channels > 2U || output_channels == 0U ||
        output_channels > 2U || ring_capacity_frames_ == 0U) {
        return false;
    }

    if (recorder_ != nullptr) {
        const auto recorder_state = recorder_->state();
        if (recorder_state == WasapiSessionRecorderState::recording ||
            recorder_state == WasapiSessionRecorderState::starting ||
            recorder_state == WasapiSessionRecorderState::sealed ||
            recorder_state == WasapiSessionRecorderState::finalizing) {
            return false;
        }
        callback_recorder_.store(nullptr, std::memory_order_release);
        recorder_.reset();
    }

    sample_rate_hz_ = sample_rate_hz;
    input_channels_ = input_channels;
    output_channels_ = output_channels;
    processor_ = processor;
    processor_context_ = processor_context;
    prepared_ = true;
    return true;
}

bool AndroidSessionRecordingProcessor::start_recording(
    const std::filesystem::path& directory, std::string& error) {
    if (!prepared_) {
        error = "Android session processor is not prepared";
        return false;
    }
    if (recorder_ == nullptr) {
        try {
            auto recorder = std::make_unique<PairedSessionRecorder>(
                ring_capacity_frames_);
            if (!recorder->configure_route(sample_rate_hz_, input_channels_,
                                           output_channels_)) {
                error = "Could not configure Android paired session capture";
                return false;
            }
            recorder_ = std::move(recorder);
            callback_recorder_.store(recorder_.get(),
                                     std::memory_order_release);
        } catch (const std::exception&) {
            error = "Could not allocate Android paired session capture";
            return false;
        }
    }
    return recorder_->start_recording(directory, error);
}

bool AndroidSessionRecordingProcessor::request_stop() noexcept {
    auto* const recorder =
        callback_recorder_.load(std::memory_order_acquire);
    return recorder != nullptr && recorder->request_stop();
}

void AndroidSessionRecordingProcessor::audio_stopped() noexcept {
    auto* const recorder =
        callback_recorder_.load(std::memory_order_acquire);
    if (recorder != nullptr) recorder->audio_stopped();
}

bool AndroidSessionRecordingProcessor::wait_for_completion(
    const std::chrono::milliseconds timeout) noexcept {
    auto* const recorder =
        callback_recorder_.load(std::memory_order_acquire);
    return recorder != nullptr && recorder->wait_for_completion(timeout);
}

WasapiSessionRecorderState AndroidSessionRecordingProcessor::state() const noexcept {
    const auto* const recorder =
        callback_recorder_.load(std::memory_order_acquire);
    return recorder == nullptr ? WasapiSessionRecorderState::unconfigured
                               : recorder->state();
}

WasapiSessionRecorderStats AndroidSessionRecordingProcessor::stats() const noexcept {
    const auto* const recorder =
        callback_recorder_.load(std::memory_order_acquire);
    return recorder == nullptr ? WasapiSessionRecorderStats{} : recorder->stats();
}

std::array<std::filesystem::path, 2U>
AndroidSessionRecordingProcessor::output_paths() const {
    const auto* const recorder =
        callback_recorder_.load(std::memory_order_acquire);
    return recorder == nullptr
        ? std::array<std::filesystem::path, 2U>{}
        : recorder->output_paths();
}

std::filesystem::path
AndroidSessionRecordingProcessor::manifest_path() const {
    const auto* const recorder =
        callback_recorder_.load(std::memory_order_acquire);
    return recorder == nullptr ? std::filesystem::path{}
                               : recorder->manifest_path();
}

std::filesystem::path
AndroidSessionRecordingProcessor::project_path() const {
    const auto* const recorder =
        callback_recorder_.load(std::memory_order_acquire);
    return recorder == nullptr ? std::filesystem::path{}
                               : recorder->project_path();
}

std::string AndroidSessionRecordingProcessor::error_message() const {
    const auto* const recorder =
        callback_recorder_.load(std::memory_order_acquire);
    return recorder == nullptr ? std::string{} : recorder->error_message();
}

void AndroidSessionRecordingProcessor::process_callback(
    void* const context, const float* const input_interleaved,
    const std::uint16_t input_channels, float* const output_interleaved,
    const std::uint16_t output_channels, const std::uint32_t frames) noexcept {
    auto* const self = static_cast<AndroidSessionRecordingProcessor*>(context);
    if (self == nullptr || self->processor_ == nullptr) return;
    self->processor_(self->processor_context_, input_interleaved,
                     input_channels, output_interleaved, output_channels, frames);
    auto* const recorder =
        self->callback_recorder_.load(std::memory_order_acquire);
    if (recorder != nullptr) {
        recorder->append_block(input_interleaved, input_channels,
                               output_interleaved, output_channels, frames);
    }
}

} // namespace tabletfx::audio
