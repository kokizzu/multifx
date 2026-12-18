#include "tabletfx/audio/wasapi_session_recorder.hpp"

#include <algorithm>
#include <array>
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <system_error>

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <fcntl.h>
#include <io.h>
#include <sys/stat.h>
#else
#include <fcntl.h>
#include <unistd.h>
#endif

namespace tabletfx::audio {
namespace {

constexpr std::uint32_t kGraphSampleRateHz = 48000U;
constexpr std::size_t kWorkerBatchFrames = 1024U;
constexpr std::size_t kWriterBufferBytes = 16384U;

[[nodiscard]] bool is_power_of_two(const std::size_t value) noexcept {
    return value >= 2U && (value & (value - 1U)) == 0U;
}

[[nodiscard]] std::int16_t to_pcm16(const float sample) noexcept {
    if (!std::isfinite(sample)) return 0;
    const float bounded = std::clamp(sample, -1.0F, 1.0F);
    const float scale = bounded < 0.0F ? 32768.0F : 32767.0F;
    const auto quantized = static_cast<long>(std::lrint(bounded * scale));
    return static_cast<std::int16_t>(std::clamp<long>(quantized, -32768L, 32767L));
}

void write_u16_le(std::FILE* file, const std::uint16_t value) noexcept {
    const std::array<unsigned char, 2U> bytes{
        static_cast<unsigned char>(value & 0xffU),
        static_cast<unsigned char>((value >> 8U) & 0xffU)};
    (void)std::fwrite(bytes.data(), 1U, bytes.size(), file);
}

void write_u32_le(std::FILE* file, const std::uint32_t value) noexcept {
    const std::array<unsigned char, 4U> bytes{
        static_cast<unsigned char>(value & 0xffU),
        static_cast<unsigned char>((value >> 8U) & 0xffU),
        static_cast<unsigned char>((value >> 16U) & 0xffU),
        static_cast<unsigned char>((value >> 24U) & 0xffU)};
    (void)std::fwrite(bytes.data(), 1U, bytes.size(), file);
}

[[nodiscard]] bool write_pcm16_wav_header(std::FILE* file,
                                           const std::uint32_t rate,
                                           const std::uint16_t channels,
                                           const std::uint32_t frames) noexcept {
    const std::uint64_t data_bytes_64 =
        static_cast<std::uint64_t>(frames) * channels * sizeof(std::int16_t);
    if (data_bytes_64 > std::numeric_limits<std::uint32_t>::max() - 36U) {
        return false;
    }
    const auto data_bytes = static_cast<std::uint32_t>(data_bytes_64);
    if (std::fseek(file, 0L, SEEK_SET) != 0) return false;
    (void)std::fwrite("RIFF", 1U, 4U, file);
    write_u32_le(file, 36U + data_bytes);
    (void)std::fwrite("WAVEfmt ", 1U, 8U, file);
    write_u32_le(file, 16U);
    write_u16_le(file, 1U);
    write_u16_le(file, channels);
    write_u32_le(file, rate);
    write_u32_le(file, rate * channels * 2U);
    write_u16_le(file, static_cast<std::uint16_t>(channels * 2U));
    write_u16_le(file, 16U);
    (void)std::fwrite("data", 1U, 4U, file);
    write_u32_le(file, data_bytes);
    return std::ferror(file) == 0;
}

[[nodiscard]] std::FILE* open_exclusive(const std::filesystem::path& path) noexcept {
#ifdef _WIN32
    const int fd = _wopen(path.c_str(), _O_CREAT | _O_EXCL | _O_RDWR | _O_BINARY,
                          _S_IREAD | _S_IWRITE);
    if (fd < 0) return nullptr;
    std::FILE* file = _fdopen(fd, "w+b");
    if (file == nullptr) _close(fd);
#else
    const int fd = ::open(path.c_str(), O_CREAT | O_EXCL | O_RDWR, 0600);
    if (fd < 0) return nullptr;
    std::FILE* file = ::fdopen(fd, "w+b");
    if (file == nullptr) ::close(fd);
#endif
    return file;
}

void remove_file(const std::filesystem::path& path) noexcept {
    std::error_code ignored;
    std::filesystem::remove(path, ignored);
}

} // namespace

PairedAudioSpscRing::PairedAudioSpscRing(
    const std::size_t capacity_frames, const std::uint16_t dry_channels,
    const std::uint16_t processed_channels)
    : capacity_frames_(capacity_frames),
      capacity_mask_(capacity_frames - 1U), dry_channels_(dry_channels),
      processed_channels_(processed_channels) {
    if (!is_power_of_two(capacity_frames) ||
        capacity_frames > std::numeric_limits<std::uint32_t>::max() ||
        dry_channels == 0U ||
        dry_channels > 2U || processed_channels == 0U ||
        processed_channels > 2U ||
        capacity_frames > std::numeric_limits<std::size_t>::max() /
                              channels_per_frame()) {
        throw std::invalid_argument("Invalid paired audio ring configuration");
    }
    samples_.assign(capacity_frames_ * channels_per_frame(), 0.0F);
}

std::size_t PairedAudioSpscRing::write(
    const float* dry_interleaved, const float* processed_interleaved,
    const std::uint32_t frames) noexcept {
    if (frames == 0U) return 0U;
    if (dry_interleaved == nullptr || processed_interleaved == nullptr) return 0U;
    const std::uint32_t write_sequence =
        write_sequence_.load(std::memory_order_relaxed);
    const std::uint32_t read_sequence =
        read_sequence_.load(std::memory_order_acquire);
    const auto queued = static_cast<std::uint32_t>(write_sequence - read_sequence);
    if (queued > capacity_frames_) return 0U;
    const std::size_t accepted = std::min<std::size_t>(
        frames, capacity_frames_ - static_cast<std::size_t>(queued));
    const std::size_t channels = channels_per_frame();
    for (std::size_t frame = 0U; frame < accepted; ++frame) {
        const std::size_t slot =
            (static_cast<std::size_t>(write_sequence +
                                      static_cast<std::uint32_t>(frame)) &
             capacity_mask_) * channels;
        std::copy_n(dry_interleaved + frame * dry_channels_, dry_channels_,
                    samples_.data() + slot);
        std::copy_n(processed_interleaved + frame * processed_channels_,
                    processed_channels_, samples_.data() + slot + dry_channels_);
    }
    write_sequence_.store(write_sequence + static_cast<std::uint32_t>(accepted),
                          std::memory_order_release);
    return accepted;
}

std::size_t PairedAudioSpscRing::read(float* paired_interleaved,
                                      const std::size_t max_frames) noexcept {
    if (paired_interleaved == nullptr || max_frames == 0U) return 0U;
    const std::uint32_t read_sequence =
        read_sequence_.load(std::memory_order_relaxed);
    const std::uint32_t write_sequence =
        write_sequence_.load(std::memory_order_acquire);
    const auto available = static_cast<std::uint32_t>(write_sequence - read_sequence);
    if (available > capacity_frames_) return 0U;
    const std::size_t frames = std::min<std::size_t>(max_frames, available);
    const std::size_t channels = channels_per_frame();
    for (std::size_t frame = 0U; frame < frames; ++frame) {
        const std::size_t slot =
            (static_cast<std::size_t>(read_sequence +
                                      static_cast<std::uint32_t>(frame)) &
             capacity_mask_) * channels;
        std::copy_n(samples_.data() + slot, channels,
                    paired_interleaved + frame * channels);
    }
    read_sequence_.store(read_sequence + static_cast<std::uint32_t>(frames),
                         std::memory_order_release);
    return frames;
}

void PairedAudioSpscRing::reset() noexcept {
    write_sequence_.store(0U, std::memory_order_relaxed);
    read_sequence_.store(0U, std::memory_order_relaxed);
}

std::uint32_t PairedAudioSpscRing::queued_frames() const noexcept {
    const std::uint32_t write_sequence =
        write_sequence_.load(std::memory_order_acquire);
    const std::uint32_t read_sequence =
        read_sequence_.load(std::memory_order_acquire);
    return static_cast<std::uint32_t>(write_sequence - read_sequence);
}

class WasapiSessionRecorder::Writer final {
public:
    Writer(std::FILE* dry_file, std::FILE* processed_file,
           std::array<std::filesystem::path, 2U> partial_paths,
           std::array<std::filesystem::path, 2U> final_paths,
           const std::uint32_t rate, const std::uint16_t dry_channels,
           const std::uint16_t processed_channels)
        : files_{dry_file, processed_file},
          partial_paths_(std::move(partial_paths)),
          final_paths_(std::move(final_paths)), rate_(rate),
          channels_{dry_channels, processed_channels} {}

    ~Writer() { close_files(); }

    Writer(const Writer&) = delete;
    Writer& operator=(const Writer&) = delete;

    [[nodiscard]] static std::unique_ptr<Writer> create(
        const std::filesystem::path& directory, const std::uint32_t rate,
        const std::uint16_t dry_channels,
        const std::uint16_t processed_channels, std::string& error) {
        const auto stamp = std::chrono::duration_cast<std::chrono::microseconds>(
                               std::chrono::system_clock::now().time_since_epoch())
                               .count();
        for (unsigned attempt = 0U; attempt < 1000U; ++attempt) {
            const std::string base = "multifx-session-" + std::to_string(stamp) +
                                     "-" + std::to_string(attempt);
            std::array<std::filesystem::path, 2U> partial{
                directory / (base + "-dry.wav.partial"),
                directory / (base + "-processed.wav.partial")};
            std::array<std::filesystem::path, 2U> final{
                directory / (base + "-dry.wav"),
                directory / (base + "-processed.wav")};
            std::error_code exists_error;
            const bool dry_exists =
                std::filesystem::exists(final[0], exists_error);
            const bool processed_exists =
                !exists_error &&
                std::filesystem::exists(final[1], exists_error);
            if (exists_error) {
                error = "Could not inspect paired recording destination paths";
                return {};
            }
            if (dry_exists || processed_exists) {
                continue;
            }
            std::FILE* dry = open_exclusive(partial[0]);
            if (dry == nullptr) {
                if (errno == EEXIST) continue;
                error = "Could not exclusively create the dry recording file";
                return {};
            }
            std::FILE* processed = open_exclusive(partial[1]);
            if (processed == nullptr) {
                const int open_error = errno;
                (void)std::fclose(dry);
                remove_file(partial[0]);
                if (open_error == EEXIST) continue;
                error = "Could not exclusively create the processed recording file";
                return {};
            }
            auto writer = std::unique_ptr<Writer>(new Writer(
                dry, processed, std::move(partial), std::move(final), rate,
                dry_channels, processed_channels));
            if (!writer->initialize(error)) return {};
            return writer;
        }
        error = "Could not reserve a unique paired recording filename";
        return {};
    }

    [[nodiscard]] std::size_t memory_bytes() const noexcept {
        return writer_buffers_[0].size() + writer_buffers_[1].size();
    }

    [[nodiscard]] bool write(const float* paired, const std::size_t frames,
                             const std::uint16_t dry_channels,
                             const std::uint16_t processed_channels,
                             std::vector<std::int16_t>& dry_pcm,
                             std::vector<std::int16_t>& processed_pcm,
                             std::string& error) noexcept {
        if (paired == nullptr || dry_channels != channels_[0] ||
            processed_channels != channels_[1] || files_[0] == nullptr ||
            files_[1] == nullptr) {
            error = "Paired recording writer received an invalid block";
            return false;
        }
        const std::size_t pair_channels =
            static_cast<std::size_t>(dry_channels) + processed_channels;
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            const float* samples = paired + frame * pair_channels;
            for (std::uint16_t channel = 0U; channel < dry_channels; ++channel) {
                dry_pcm[frame * dry_channels + channel] = to_pcm16(samples[channel]);
            }
            for (std::uint16_t channel = 0U; channel < processed_channels;
                 ++channel) {
                processed_pcm[frame * processed_channels + channel] =
                    to_pcm16(samples[dry_channels + channel]);
            }
        }
        const bool dry_ok =
            std::fwrite(dry_pcm.data(), sizeof(std::int16_t),
                        frames * dry_channels, files_[0]) ==
            frames * dry_channels;
        const bool processed_ok =
            std::fwrite(processed_pcm.data(), sizeof(std::int16_t),
                        frames * processed_channels, files_[1]) ==
            frames * processed_channels;
        if (!dry_ok || !processed_ok) {
            error = "A paired WAV write failed; partial files were preserved";
            return false;
        }
        frames_ += static_cast<std::uint32_t>(frames);
        return true;
    }

    [[nodiscard]] bool finalize(std::array<std::filesystem::path, 2U>& outputs,
                                std::string& error) noexcept {
        bool headers_ok = true;
        for (std::size_t track = 0U; track < files_.size(); ++track) {
            headers_ok = write_pcm16_wav_header(files_[track], rate_,
                                                 channels_[track], frames_) &&
                         headers_ok;
            if (std::fflush(files_[track]) != 0) headers_ok = false;
        }
        if (!headers_ok) {
            error = "Could not finalize paired WAV headers; partial files were preserved";
            close_files();
            return false;
        }
        close_files();
        if (!publish_pair()) {
            error = "Could not publish both WAVs without overwriting an existing file";
            return false;
        }
        outputs = final_paths_;
        return true;
    }

private:
    [[nodiscard]] bool initialize(std::string& error) noexcept {
        for (std::size_t track = 0U; track < files_.size(); ++track) {
            if (std::setvbuf(files_[track], writer_buffers_[track].data(),
                             _IOFBF, writer_buffers_[track].size()) != 0 ||
                !write_pcm16_wav_header(files_[track], rate_, channels_[track],
                                        0U)) {
                error = "Could not initialize paired WAV writer buffers or headers";
                return false;
            }
        }
        return true;
    }

    void close_files() noexcept {
        for (auto& file : files_) {
            if (file != nullptr) {
                (void)std::fclose(file);
                file = nullptr;
            }
        }
    }

    [[nodiscard]] bool publish_pair() noexcept {
#ifdef _WIN32
        if (!MoveFileW(partial_paths_[0].c_str(), final_paths_[0].c_str())) {
            return false;
        }
        if (!MoveFileW(partial_paths_[1].c_str(), final_paths_[1].c_str())) {
            (void)DeleteFileW(final_paths_[0].c_str());
            return false;
        }
#else
        if (::link(partial_paths_[0].c_str(), final_paths_[0].c_str()) != 0) {
            return false;
        }
        if (::link(partial_paths_[1].c_str(), final_paths_[1].c_str()) != 0) {
            (void)::unlink(final_paths_[0].c_str());
            return false;
        }
        (void)::unlink(partial_paths_[0].c_str());
        (void)::unlink(partial_paths_[1].c_str());
#endif
        return true;
    }

    std::array<std::FILE*, 2U> files_{};
    std::array<std::filesystem::path, 2U> partial_paths_{};
    std::array<std::filesystem::path, 2U> final_paths_{};
    std::uint32_t rate_ = 0U;
    std::array<std::uint16_t, 2U> channels_{};
    std::uint32_t frames_ = 0U;
    std::array<std::array<char, kWriterBufferBytes>, 2U> writer_buffers_{};
};

WasapiSessionRecorder::WasapiSessionRecorder(
    const std::size_t ring_capacity_frames)
    : ring_capacity_frames_(ring_capacity_frames) {}

WasapiSessionRecorder::~WasapiSessionRecorder() {
    audio_stopped();
    if (worker_.joinable()) worker_.join();
}

bool WasapiSessionRecorder::configure_route(
    const std::uint32_t sample_rate_hz, const std::uint16_t dry_channels,
    const std::uint16_t processed_channels,
    const std::uint32_t maximum_frames) noexcept {
    if (state_.load(std::memory_order_acquire) !=
            WasapiSessionRecorderState::unconfigured ||
        sample_rate_hz != kGraphSampleRateHz || dry_channels == 0U ||
        dry_channels > 2U || processed_channels == 0U ||
        processed_channels > 2U || !is_power_of_two(ring_capacity_frames_)) {
        return false;
    }
    const std::uint32_t configured_maximum =
        maximum_frames == 0U
            ? sample_rate_hz * kDefaultMaximumSeconds
            : maximum_frames;
    const auto channels_max = std::max(dry_channels, processed_channels);
    const std::uint64_t max_pcm_bytes =
        static_cast<std::uint64_t>(configured_maximum) * channels_max * 2U;
    if (configured_maximum == 0U ||
        max_pcm_bytes > std::numeric_limits<std::uint32_t>::max() - 36U) {
        return false;
    }
    try {
        ring_ = std::make_unique<PairedAudioSpscRing>(
            ring_capacity_frames_, dry_channels, processed_channels);
        worker_scratch_.assign(
            kWorkerBatchFrames *
                (static_cast<std::size_t>(dry_channels) + processed_channels),
            0.0F);
        dry_pcm_scratch_.assign(kWorkerBatchFrames * dry_channels, 0);
        processed_pcm_scratch_.assign(kWorkerBatchFrames * processed_channels, 0);
    } catch (...) {
        ring_.reset();
        worker_scratch_.clear();
        dry_pcm_scratch_.clear();
        processed_pcm_scratch_.clear();
        return false;
    }
    sample_rate_hz_ = sample_rate_hz;
    maximum_frames_ = configured_maximum;
    dry_channels_ = dry_channels;
    processed_channels_ = processed_channels;
    state_.store(WasapiSessionRecorderState::ready, std::memory_order_release);
    return true;
}

bool WasapiSessionRecorder::start_recording(
    const std::filesystem::path& directory, std::string& error) {
    auto state = state_.load(std::memory_order_acquire);
    if (state != WasapiSessionRecorderState::ready &&
        state != WasapiSessionRecorderState::complete) {
        error = "Recorder is not ready for a new take";
        return false;
    }
    if (worker_.joinable()) worker_.join();
    std::error_code filesystem_error;
    std::filesystem::create_directories(directory, filesystem_error);
    if (filesystem_error) {
        error = "Could not create the recording directory";
        return false;
    }
    writer_ = Writer::create(directory, sample_rate_hz_, dry_channels_,
                             processed_channels_, error);
    if (!writer_) return false;
    ring_->reset();
    stop_requested_.store(false, std::memory_order_relaxed);
    frames_written_.store(0U, std::memory_order_relaxed);
    dropped_frames_.store(0U, std::memory_order_relaxed);
    worker_write_nanoseconds_.store(0U, std::memory_order_relaxed);
    {
        std::lock_guard lock(control_mutex_);
        error_message_.clear();
        output_paths_ = {};
    }
    state_.store(WasapiSessionRecorderState::starting,
                 std::memory_order_release);
    try {
        worker_ = std::thread([this] { worker_main(); });
    } catch (const std::exception& exception) {
        writer_.reset();
        error = std::string("Could not start the WAV worker: ") + exception.what();
        state_.store(WasapiSessionRecorderState::ready,
                     std::memory_order_release);
        return false;
    }
    state_.store(WasapiSessionRecorderState::recording,
                 std::memory_order_release);
    return true;
}

bool WasapiSessionRecorder::request_stop() noexcept {
    if (state_.load(std::memory_order_acquire) !=
        WasapiSessionRecorderState::recording) {
        return false;
    }
    stop_requested_.store(true, std::memory_order_release);
    return true;
}

void WasapiSessionRecorder::audio_stopped() noexcept {
    auto current = state_.load(std::memory_order_acquire);
    if (current == WasapiSessionRecorderState::recording ||
        current == WasapiSessionRecorderState::starting) {
        state_.store(WasapiSessionRecorderState::sealed,
                     std::memory_order_release);
    }
}

bool WasapiSessionRecorder::wait_for_completion(
    const std::chrono::milliseconds timeout) noexcept {
    const auto deadline = std::chrono::steady_clock::now() + timeout;
    for (;;) {
        const auto current = state_.load(std::memory_order_acquire);
        if (current == WasapiSessionRecorderState::complete ||
            current == WasapiSessionRecorderState::failed) {
            if (worker_.joinable()) worker_.join();
            return current == WasapiSessionRecorderState::complete;
        }
        if (current != WasapiSessionRecorderState::recording &&
            current != WasapiSessionRecorderState::starting &&
            current != WasapiSessionRecorderState::sealed &&
            current != WasapiSessionRecorderState::finalizing) {
            return false;
        }
        if (std::chrono::steady_clock::now() >= deadline) return false;
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
}

void WasapiSessionRecorder::append_block(
    const float* dry_interleaved, const std::uint16_t dry_channels,
    const float* processed_interleaved,
    const std::uint16_t processed_channels,
    const std::uint32_t frames) noexcept {
    if (state_.load(std::memory_order_acquire) !=
        WasapiSessionRecorderState::recording) {
        return;
    }
    if (stop_requested_.load(std::memory_order_acquire)) {
        state_.store(WasapiSessionRecorderState::sealed,
                     std::memory_order_release);
        return;
    }
    if (frames == 0U) return;
    if (frames > kMaximumCallbackFrames || dry_interleaved == nullptr ||
        processed_interleaved == nullptr || dry_channels != dry_channels_ ||
        processed_channels != processed_channels_) {
        state_.store(WasapiSessionRecorderState::failed,
                     std::memory_order_release);
        return;
    }
    const std::uint32_t captured = frames_written_.load(std::memory_order_relaxed);
    const std::uint32_t remaining = captured < maximum_frames_
                                        ? maximum_frames_ - captured
                                        : 0U;
    const auto requested = std::min(frames, remaining);
    const std::size_t accepted = ring_->write(dry_interleaved,
                                               processed_interleaved, requested);
    frames_written_.store(captured + static_cast<std::uint32_t>(accepted),
                          std::memory_order_relaxed);
    if (accepted < requested) {
        dropped_frames_.fetch_add(requested -
                                      static_cast<std::uint32_t>(accepted),
                                  std::memory_order_relaxed);
        state_.store(WasapiSessionRecorderState::sealed,
                     std::memory_order_release);
        return;
    }
    if (requested < frames) {
        state_.store(WasapiSessionRecorderState::sealed,
                     std::memory_order_release);
        return;
    }
    if (stop_requested_.load(std::memory_order_acquire) ||
        captured + static_cast<std::uint32_t>(accepted) >= maximum_frames_) {
        state_.store(WasapiSessionRecorderState::sealed,
                     std::memory_order_release);
    }
}

WasapiSessionRecorderStats WasapiSessionRecorder::stats() const noexcept {
    WasapiSessionRecorderStats result;
    result.state = state_.load(std::memory_order_acquire);
    result.frames = frames_written_.load(std::memory_order_relaxed);
    result.dropped_frames = dropped_frames_.load(std::memory_order_relaxed);
    result.ring_memory_bytes = ring_ ? ring_->memory_bytes() : 0U;
    result.fixed_memory_bytes =
        result.ring_memory_bytes + worker_scratch_.capacity() * sizeof(float) +
        (dry_pcm_scratch_.capacity() + processed_pcm_scratch_.capacity()) *
            sizeof(std::int16_t) +
        (writer_ ? writer_->memory_bytes() : 0U);
    result.worker_write_ms = static_cast<double>(
                                 worker_write_nanoseconds_.load(
                                     std::memory_order_relaxed)) /
                             1'000'000.0;
    return result;
}

std::string WasapiSessionRecorder::error_message() const {
    std::lock_guard lock(control_mutex_);
    if (!error_message_.empty()) return error_message_;
    if (state_.load(std::memory_order_acquire) ==
        WasapiSessionRecorderState::failed) {
        return "Recording failed; inspect the local partial files or callback route";
    }
    return {};
}

std::array<std::filesystem::path, 2U>
WasapiSessionRecorder::output_paths() const {
    std::lock_guard lock(control_mutex_);
    return output_paths_;
}

void WasapiSessionRecorder::worker_main() noexcept {
    for (;;) {
        const auto current = state_.load(std::memory_order_acquire);
        if (current == WasapiSessionRecorderState::failed) {
            return;
        }
        if (current == WasapiSessionRecorderState::starting) {
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
            continue;
        }
        if (current != WasapiSessionRecorderState::recording &&
            current != WasapiSessionRecorderState::sealed) {
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
            continue;
        }
        const std::size_t frames =
            ring_->read(worker_scratch_.data(), kWorkerBatchFrames);
        if (frames > 0U) {
            const auto write_started = std::chrono::steady_clock::now();
            std::string error;
            if (!writer_->write(worker_scratch_.data(), frames, dry_channels_,
                                processed_channels_, dry_pcm_scratch_,
                                processed_pcm_scratch_, error)) {
                set_failure(std::move(error));
                return;
            }
            const auto elapsed = std::chrono::steady_clock::now() - write_started;
            worker_write_nanoseconds_.fetch_add(
                static_cast<std::uint64_t>(
                    std::chrono::duration_cast<std::chrono::nanoseconds>(elapsed)
                        .count()),
                std::memory_order_relaxed);
            continue;
        }
        if (current == WasapiSessionRecorderState::sealed) {
            state_.store(WasapiSessionRecorderState::finalizing,
                         std::memory_order_release);
            std::array<std::filesystem::path, 2U> outputs;
            std::string error;
            const auto finalize_started = std::chrono::steady_clock::now();
            if (!writer_->finalize(outputs, error)) {
                const auto elapsed =
                    std::chrono::steady_clock::now() - finalize_started;
                worker_write_nanoseconds_.fetch_add(
                    static_cast<std::uint64_t>(
                        std::chrono::duration_cast<std::chrono::nanoseconds>(
                            elapsed).count()),
                    std::memory_order_relaxed);
                set_failure(std::move(error));
                return;
            }
            const auto finalize_elapsed =
                std::chrono::steady_clock::now() - finalize_started;
            worker_write_nanoseconds_.fetch_add(
                static_cast<std::uint64_t>(
                    std::chrono::duration_cast<std::chrono::nanoseconds>(
                        finalize_elapsed).count()),
                std::memory_order_relaxed);
            {
                std::lock_guard lock(control_mutex_);
                output_paths_ = std::move(outputs);
            }
            state_.store(WasapiSessionRecorderState::complete,
                         std::memory_order_release);
            return;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
}

void WasapiSessionRecorder::set_failure(std::string message) noexcept {
    {
        std::lock_guard lock(control_mutex_);
        error_message_ = std::move(message);
    }
    state_.store(WasapiSessionRecorderState::failed,
                 std::memory_order_release);
}

void WasapiSessionRecordingCallbackContext::process_callback(
    void* context, const float* input_interleaved,
    const std::uint16_t input_channels, float* output_interleaved,
    const std::uint16_t output_channels, const std::uint32_t frames) noexcept {
    if (context == nullptr) {
        if (output_interleaved != nullptr && output_channels > 0U &&
            frames <= WasapiSessionRecorder::kMaximumCallbackFrames) {
            std::fill_n(output_interleaved,
                        static_cast<std::size_t>(frames) * output_channels, 0.0F);
        }
        return;
    }
    auto& route = *static_cast<WasapiSessionRecordingCallbackContext*>(context);
    if (route.processor_callback != nullptr) {
        route.processor_callback(route.processor_context, input_interleaved,
                                 input_channels, output_interleaved,
                                 output_channels, frames);
    } else if (output_interleaved != nullptr && output_channels > 0U &&
               frames <= WasapiSessionRecorder::kMaximumCallbackFrames) {
        std::fill_n(output_interleaved,
                    static_cast<std::size_t>(frames) * output_channels, 0.0F);
    }
    if (route.recorder != nullptr) {
        route.recorder->append_block(input_interleaved, input_channels,
                                     output_interleaved, output_channels, frames);
    }
}

} // namespace tabletfx::audio
