#pragma once

#include <cstdint>
#include <limits>
#include <memory>
#include <utility>
#include <vector>

namespace oboe {

enum class AudioFormat : std::uint8_t { Float, I16, Unspecified };
enum class Result : std::int32_t { OK = 0, ErrorInvalidState = -1, ErrorDisconnected = -2 };
enum class DataCallbackResult : std::uint8_t { Continue, Stop };
enum class Direction : std::uint8_t { Input, Output };
enum class PerformanceMode : std::uint8_t { LowLatency };
enum class SharingMode : std::uint8_t { Shared };
enum class Usage : std::uint8_t { Media };
enum class ContentType : std::uint8_t { Music };
enum class InputPreset : std::uint8_t { Unprocessed };

template <typename T>
class ResultWithValue {
public:
    ResultWithValue(Result result, T value) noexcept : result_(result), value_(value) {}
    [[nodiscard]] explicit operator bool() const noexcept {
        return result_ == Result::OK;
    }
    [[nodiscard]] T value() const noexcept { return value_; }

private:
    Result result_;
    T value_;
};

class AudioStream {
public:
    inline static std::uint32_t close_calls = 0U;

    AudioStream(std::int32_t sample_rate, std::int32_t channels,
                std::int32_t capacity, AudioFormat format,
                std::int32_t device_id = -1) noexcept
        : sample_rate_(sample_rate), channels_(channels), capacity_(capacity),
          format_(format), device_id_(device_id) {}
    virtual ~AudioStream() = default;
    [[nodiscard]] std::int32_t getSampleRate() const noexcept { return sample_rate_; }
    [[nodiscard]] std::int32_t getChannelCount() const noexcept { return channels_; }
    [[nodiscard]] std::int32_t getBufferCapacityInFrames() const noexcept {
        return capacity_;
    }
    [[nodiscard]] AudioFormat getFormat() const noexcept { return format_; }
    [[nodiscard]] std::int32_t getDeviceId() const noexcept { return device_id_; }
    [[nodiscard]] std::int32_t getFramesPerBurst() const noexcept { return 128; }
    Result requestStop() noexcept { return Result::OK; }
    Result close() noexcept {
        ++close_calls;
        return Result::OK;
    }
    void setReadResult(Result result) noexcept { read_result_ = result; }
    ResultWithValue<std::int32_t> read(void*, std::int32_t frames,
                                       std::int64_t) noexcept {
        return ResultWithValue<std::int32_t>(read_result_,
                                             read_result_ == Result::OK ? frames : 0);
    }

private:
    std::int32_t sample_rate_;
    std::int32_t channels_;
    std::int32_t capacity_;
    AudioFormat format_;
    std::int32_t device_id_;
    Result read_result_ = Result::OK;
};

class AudioStreamErrorCallback {
public:
    virtual ~AudioStreamErrorCallback() = default;
    virtual void onErrorAfterClose(AudioStream*, Result) {}
};

class AudioStreamRoutingCallback {
public:
    virtual ~AudioStreamRoutingCallback() = default;
    virtual void onRoutingChanged(AudioStream*, const std::int32_t*,
                                  std::int32_t) {}
};

class AudioStreamDataCallback {
public:
    virtual ~AudioStreamDataCallback() = default;
};

class FullDuplexStream : public AudioStreamDataCallback {
public:
    using StartHook = void (*)(FullDuplexStream*) noexcept;
    inline static StartHook start_hook = nullptr;

    virtual ~FullDuplexStream() = default;
    void setSharedInputStream(std::shared_ptr<AudioStream>& stream) noexcept {
        input_ = stream;
    }
    void setSharedOutputStream(std::shared_ptr<AudioStream>& stream) noexcept {
        output_ = stream;
    }
    virtual Result start() noexcept {
        if (start_hook != nullptr) start_hook(this);
        return Result::OK;
    }
    virtual Result stop() noexcept { return Result::OK; }
    virtual ResultWithValue<std::int32_t> readInput(std::int32_t frames) {
        return input_ ? input_->read(nullptr, frames, 0)
                      : ResultWithValue<std::int32_t>(Result::ErrorInvalidState, 0);
    }
    virtual DataCallbackResult onBothStreamsReady(const void*, int, void*, int) = 0;

private:
    std::shared_ptr<AudioStream> input_;
    std::shared_ptr<AudioStream> output_;
};

class AudioStreamBuilder {
public:
    inline static std::vector<Direction> open_directions{};
    inline static std::vector<AudioStreamErrorCallback*> error_callbacks{};
    inline static std::vector<std::shared_ptr<AudioStreamRoutingCallback>>
        routing_callbacks{};
    inline static AudioFormat failed_open_format = AudioFormat::Unspecified;
    inline static std::int32_t input_device_id_override =
        std::numeric_limits<std::int32_t>::min();

    AudioStreamBuilder* setDirection(Direction value) noexcept { direction_ = value; return this; }
    AudioStreamBuilder* setPerformanceMode(PerformanceMode) noexcept { return this; }
    AudioStreamBuilder* setSharingMode(SharingMode) noexcept { return this; }
    AudioStreamBuilder* setSampleRate(std::int32_t value) noexcept { sample_rate_ = value; return this; }
    AudioStreamBuilder* setChannelCount(std::int32_t value) noexcept { channels_ = value; return this; }
    AudioStreamBuilder* setFormat(AudioFormat value) noexcept { format_ = value; return this; }
    AudioStreamBuilder* setFormatConversionAllowed(bool) noexcept { return this; }
    AudioStreamBuilder* setChannelConversionAllowed(bool) noexcept { return this; }
    AudioStreamBuilder* setFramesPerDataCallback(std::int32_t) noexcept { return this; }
    AudioStreamBuilder* setDeviceId(std::int32_t value) noexcept { device_id_ = value; return this; }
    AudioStreamBuilder* setUsage(Usage) noexcept { return this; }
    AudioStreamBuilder* setContentType(ContentType) noexcept { return this; }
    AudioStreamBuilder* setDataCallback(AudioStreamDataCallback*) noexcept { return this; }
    AudioStreamBuilder* setErrorCallback(AudioStreamErrorCallback* value) noexcept {
        error_callbacks.push_back(value);
        return this;
    }
    AudioStreamBuilder* setRoutingCallback(
        std::shared_ptr<AudioStreamRoutingCallback> value) noexcept {
        routing_callbacks.push_back(std::move(value));
        return this;
    }
    AudioStreamBuilder* setInputPreset(InputPreset) noexcept { return this; }
    Result openStream(std::shared_ptr<AudioStream>& stream) noexcept {
        open_directions.push_back(direction_);
        if (format_ == failed_open_format) return Result::ErrorInvalidState;
        const auto actual_device_id =
            direction_ == Direction::Input &&
                    input_device_id_override !=
                        std::numeric_limits<std::int32_t>::min()
                ? input_device_id_override
                : device_id_;
        stream = std::make_shared<AudioStream>(sample_rate_, channels_, 512,
                                               format_, actual_device_id);
        return Result::OK;
    }

private:
    Direction direction_ = Direction::Output;
    std::int32_t sample_rate_ = 0;
    std::int32_t channels_ = 0;
    std::int32_t device_id_ = -1;
    AudioFormat format_ = AudioFormat::Unspecified;
};

} // namespace oboe
