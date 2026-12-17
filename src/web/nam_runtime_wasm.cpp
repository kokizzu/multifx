#include "tabletfx/nam/model_inspector.hpp"
#include "tabletfx/nam/model_runtime.hpp"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <exception>
#include <limits>
#include <new>
#include <span>
#include <string>
#include <string_view>
#include <utility>

namespace {

constexpr std::uint32_t kMaxDocumentBytes = 16U * 1024U * 1024U;
constexpr std::uint32_t kMaxBlockFrames = 4096U;
constexpr std::size_t kErrorMessageCapacity = 256U;

enum ErrorCode : std::int32_t {
    NoError = 0,
    InvalidArgument = 1,
    InvalidDocument = 2,
    UnsupportedModel = 3,
    SampleRateMismatch = 4,
    WeightsHashMismatch = 5,
    CoreFailure = 6,
    InternalFailure = 7,
};

struct RuntimeHandle final {
    RuntimeHandle(tabletfx::nam::NamAmpModel&& loaded_model,
                  std::uint32_t block_limit) noexcept
        : model(std::move(loaded_model)), max_block_frames(block_limit) {}

    tabletfx::nam::NamAmpModel model;
    std::uint32_t max_block_frames;
};

std::int32_t last_error_code = NoError;
char last_error_message[kErrorMessageCapacity]{};

void set_error(std::int32_t code, std::string_view message) noexcept {
    last_error_code = code;
    const std::size_t copy_bytes =
        std::min(message.size(), kErrorMessageCapacity - 1U);
    if (copy_bytes != 0U) {
        std::memcpy(last_error_message, message.data(), copy_bytes);
    }
    last_error_message[copy_bytes] = '\0';
}

void clear_error() noexcept {
    set_error(NoError, {});
}

std::int32_t map_model_error(tabletfx::nam::ModelRuntimeErrorCode code) noexcept {
    using tabletfx::nam::ModelRuntimeErrorCode;
    switch (code) {
    case ModelRuntimeErrorCode::IoFailure:
    case ModelRuntimeErrorCode::InvalidOptions:
        return InvalidArgument;
    case ModelRuntimeErrorCode::WeightsHashMismatch:
        return WeightsHashMismatch;
    case ModelRuntimeErrorCode::UnsupportedArchitecture:
    case ModelRuntimeErrorCode::InvalidChannels:
        return UnsupportedModel;
    case ModelRuntimeErrorCode::UnsupportedSampleRate:
        return SampleRateMismatch;
    case ModelRuntimeErrorCode::CoreLoadFailure:
        return CoreFailure;
    }
    return InternalFailure;
}

} // namespace

extern "C" {

// Copies a bounded serialized document and constructs/prewarms NAM Core away
// from the browser audio callback. The returned handle belongs to this module
// instance and must be destroyed with tf_nam_destroy.
void* tf_nam_create_document(const char* bytes, std::uint32_t length,
                             double sample_rate_hz,
                             std::uint32_t max_block_frames) noexcept {
    clear_error();
    if (bytes == nullptr || length == 0U || length > kMaxDocumentBytes) {
        set_error(InvalidArgument,
                  "NAM document must be non-empty and at most 16 MiB.");
        return nullptr;
    }
    if (max_block_frames == 0U || max_block_frames > kMaxBlockFrames) {
        set_error(InvalidArgument,
                  "NAM block size must be between 1 and 4096 frames.");
        return nullptr;
    }

    tabletfx::nam::ModelRuntimeOptions options;
    options.sample_rate_hz = sample_rate_hz;
    options.max_block_frames = max_block_frames;
    options.inspection_limits.max_file_bytes = kMaxDocumentBytes;
    options.inspection_limits.max_weight_count = 750'000U;
    options.inspection_limits.max_json_values = 1'000'000U;
    options.inspection_limits.max_depth = 32U;
    options.inspection_limits.max_object_members = 256U;
    options.inspection_limits.max_key_bytes = 128U;
    options.inspection_limits.max_string_bytes = 2048U;
    options.inspection_limits.min_sample_rate_hz = 8000.0;
    options.inspection_limits.max_sample_rate_hz = 192000.0;

    try {
        std::string document(bytes, static_cast<std::size_t>(length));
        tabletfx::nam::NamAmpModel model =
            tabletfx::nam::NamAmpModel::load_document(std::move(document), options);
        auto* handle = new (std::nothrow) RuntimeHandle(std::move(model),
                                                        max_block_frames);
        if (handle == nullptr) {
            set_error(InternalFailure,
                      "Not enough memory for the NAM runtime handle.");
            return nullptr;
        }
        return handle;
    } catch (const tabletfx::nam::ModelRuntimeError& error) {
        set_error(map_model_error(error.code()), error.what());
    } catch (const tabletfx::nam::InspectionError& error) {
        const auto code = error.code() ==
                tabletfx::nam::InspectionErrorCode::FileTooLarge ||
                error.code() == tabletfx::nam::InspectionErrorCode::WeightLimitExceeded
            ? InvalidArgument
            : InvalidDocument;
        set_error(code, error.what());
    } catch (const std::bad_alloc&) {
        set_error(InternalFailure,
                  "Not enough memory to load this NAM model.");
    } catch (const std::exception& error) {
        set_error(InternalFailure, error.what());
    } catch (...) {
        set_error(InternalFailure, "Unexpected NAM runtime failure.");
    }
    return nullptr;
}

// Processes one bounded float32 block in place. A mono NAM output is copied to
// both channels for stereo callers, matching NamAmpModel's established route.
void tf_nam_process(void* opaque_handle, float* interleaved,
                    std::uint32_t frames, std::uint32_t channels) noexcept {
    auto* const handle = static_cast<RuntimeHandle*>(opaque_handle);
    if (handle == nullptr || interleaved == nullptr || frames == 0U ||
        frames > handle->max_block_frames ||
        (channels != 1U && channels != 2U)) {
        set_error(InvalidArgument,
                  "NAM processing requires a valid handle and a bounded mono or stereo block.");
        return;
    }

    const std::size_t sample_count = static_cast<std::size_t>(frames) *
                                     static_cast<std::size_t>(channels);
    handle->model.process(std::span<float>(interleaved, sample_count),
                          static_cast<std::uint16_t>(channels));
    if (handle->model.processing_failed()) {
        set_error(CoreFailure, "NAM Core reported a processing failure.");
    } else {
        clear_error();
    }
}

std::uint32_t tf_nam_memory_lower_bound_bytes(void* opaque_handle) noexcept {
    auto* const handle = static_cast<RuntimeHandle*>(opaque_handle);
    if (handle == nullptr) {
        set_error(InvalidArgument, "NAM memory query requires a valid handle.");
        return 0U;
    }
    const std::size_t bytes = handle->model.memory_bytes();
    if (bytes > static_cast<std::size_t>(
                    std::numeric_limits<std::uint32_t>::max())) {
        return std::numeric_limits<std::uint32_t>::max();
    }
    return static_cast<std::uint32_t>(bytes);
}

std::int32_t tf_nam_processing_failed(void* opaque_handle) noexcept {
    auto* const handle = static_cast<RuntimeHandle*>(opaque_handle);
    if (handle == nullptr) {
        set_error(InvalidArgument, "NAM status query requires a valid handle.");
        return 1;
    }
    return handle->model.processing_failed() ? 1 : 0;
}

void tf_nam_destroy(void* opaque_handle) noexcept {
    delete static_cast<RuntimeHandle*>(opaque_handle);
}

std::int32_t tf_nam_last_error_code() noexcept {
    return last_error_code;
}

const char* tf_nam_last_error_message() noexcept {
    return last_error_message;
}

} // extern "C"
