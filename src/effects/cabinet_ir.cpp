#include "tabletfx/effects/cabinet_ir.hpp"

#include <algorithm>
#include <cmath>
#include <complex>
#include <numbers>
#include <new>
#include <stdexcept>
#include <vector>

namespace tabletfx {
namespace {

float checked_sample_rate(float sample_rate) {
    if (!std::isfinite(sample_rate) || sample_rate < 8000.0F ||
        sample_rate > 192000.0F) {
        throw std::invalid_argument(
            "CabinetIr sample rate must be between 8 kHz and 192 kHz");
    }
    return sample_rate;
}

std::uint16_t checked_channels(std::uint16_t channels) {
    if (channels != 1U && channels != 2U) {
        throw std::invalid_argument("CabinetIr supports mono or stereo only");
    }
    return channels;
}

float bounded_filter_frequency(float value, float fallback, float minimum,
                               float maximum, float sample_rate) noexcept {
    if (!std::isfinite(value)) value = fallback;
    const float nyquist_safe_maximum = sample_rate * 0.45F;
    return std::clamp(value, minimum,
                      std::min(maximum, nyquist_safe_maximum));
}

bool finite_bounded_samples(std::span<const float> samples) noexcept {
    return std::all_of(samples.begin(), samples.end(), [](float value) {
        return std::isfinite(value) && std::abs(value) <= 16.0F;
    });
}

void forward_fft(std::vector<std::complex<float>>& values) noexcept {
    const std::size_t size = values.size();
    for (std::size_t index = 1U, reversed = 0U; index < size; ++index) {
        std::size_t bit = size >> 1U;
        while ((reversed & bit) != 0U) {
            reversed ^= bit;
            bit >>= 1U;
        }
        reversed ^= bit;
        if (index < reversed) std::swap(values[index], values[reversed]);
    }

    for (std::size_t length = 2U; length <= size; length <<= 1U) {
        const std::size_t half = length / 2U;
        const float phase = -2.0F * std::numbers::pi_v<float> /
                            static_cast<float>(length);
        const std::complex<float> step(std::cos(phase), std::sin(phase));
        for (std::size_t block = 0U; block < size; block += length) {
            std::complex<float> twiddle(1.0F, 0.0F);
            for (std::size_t offset = 0U; offset < half; ++offset) {
                const std::complex<float> even = values[block + offset];
                const std::complex<float> odd =
                    values[block + offset + half] * twiddle;
                values[block + offset] = even + odd;
                values[block + offset + half] = even - odd;
                twiddle *= step;
            }
        }
    }
}

bool normalize_ir(std::span<const float> source, std::uint16_t channels,
                  std::uint32_t sample_rate, std::vector<float>& normalized,
                  float& gain_out) {
    const std::size_t frames = source.size() / channels;
    double total_energy = 0.0;
    for (float sample : source) {
        total_energy += static_cast<double>(sample) * sample;
    }
    if (!std::isfinite(total_energy) || total_energy < 1.0e-16) return false;

    std::size_t fft_size = 2U;
    while (fft_size < frames) fft_size <<= 1U;
    std::vector<std::complex<float>> spectrum(fft_size);
    double band_energy = 0.0;
    std::size_t band_bins = 0U;
    for (std::uint16_t channel = 0U; channel < channels; ++channel) {
        std::fill(spectrum.begin(), spectrum.end(),
                  std::complex<float>{});
        for (std::size_t frame = 0U; frame < frames; ++frame) {
            spectrum[frame] = source[frame * channels + channel];
        }
        forward_fft(spectrum);
        for (std::size_t bin = 1U; bin <= fft_size / 2U; ++bin) {
            const double frequency = static_cast<double>(bin) * sample_rate /
                                     static_cast<double>(fft_size);
            if (frequency < 80.0 || frequency > 8000.0) continue;
            const double real = spectrum[bin].real();
            const double imaginary = spectrum[bin].imag();
            band_energy += real * real + imaginary * imaginary;
            ++band_bins;
        }
    }

    const double mean_band_energy = band_bins == 0U
        ? total_energy / static_cast<double>(source.size())
        : band_energy / static_cast<double>(band_bins);
    const double requested_gain = mean_band_energy > 0.0
        ? 1.0 / std::sqrt(mean_band_energy)
        : 3.981071706;
    constexpr float kMinimumGain = 0.063095734F;
    constexpr float kMaximumGain = 3.981071706F;
    gain_out = std::clamp(
        std::isfinite(requested_gain) ? static_cast<float>(requested_gain)
                                      : kMaximumGain,
        kMinimumGain, kMaximumGain);

    normalized.assign(source.begin(), source.end());
    for (float& sample : normalized) sample *= gain_out;
    return true;
}

} // namespace

CabinetIr::CabinetIr(float sample_rate, std::uint16_t channels)
    : sample_rate_(checked_sample_rate(sample_rate)),
      channels_(checked_channels(channels)) {}

std::size_t CabinetIr::memory_bytes() const noexcept {
    return sizeof(*this) +
           (convolver_ != nullptr ? convolver_->memory_bytes() : 0U);
}

ConvolutionReverbParameters CabinetIr::convolver_parameters() const noexcept {
    ConvolutionReverbParameters parameters;
    parameters.mix = 1.0F;
    parameters.level_db = 0.0F;
    parameters.high_pass_hz = filter_parameters_.hpf_enabled
        ? filter_parameters_.hpf_hz : 0.0F;
    parameters.low_pass_hz = filter_parameters_.lpf_enabled
        ? filter_parameters_.lpf_hz : 0.0F;
    parameters.tails = false;
    return parameters;
}

void CabinetIr::configure_filters(
    CabinetIrFilterParameters parameters) noexcept {
    parameters.hpf_hz = bounded_filter_frequency(
        parameters.hpf_hz, filter_parameters_.hpf_hz, kMinimumHpfHz,
        kMaximumHpfHz, sample_rate_);
    parameters.lpf_hz = bounded_filter_frequency(
        parameters.lpf_hz, filter_parameters_.lpf_hz, kMinimumLpfHz,
        kMaximumLpfHz, sample_rate_);
    filter_parameters_ = parameters;
    if (convolver_ != nullptr) {
        convolver_->configure(convolver_parameters());
    }
}

bool CabinetIr::load_impulse_response(std::span<const float> mono_pcm,
                                      std::uint16_t ir_channels,
                                      std::uint32_t ir_sample_rate,
                                      std::uint16_t bits_per_sample) noexcept {
    if (ir_channels != 1U || ir_sample_rate != kRequiredIrSampleRate ||
        bits_per_sample != kRequiredIrBitsPerSample ||
        mono_pcm.size() != kRequiredIrFrames) {
        return false;
    }
    return prepare_impulse_response(mono_pcm, ir_channels, ir_sample_rate,
                                    false);
}

bool CabinetIr::load_library_impulse_response(
    std::span<const float> interleaved, std::uint16_t ir_channels,
    std::uint32_t ir_sample_rate) noexcept {
    return prepare_impulse_response(interleaved, ir_channels, ir_sample_rate,
                                    true);
}

bool CabinetIr::prepare_impulse_response(
    std::span<const float> interleaved, std::uint16_t ir_channels,
    std::uint32_t ir_sample_rate, bool normalize) noexcept {
    if ((ir_channels != 1U && ir_channels != 2U) ||
        ir_sample_rate < 8000U || ir_sample_rate > 192000U ||
        interleaved.empty() || interleaved.size() % ir_channels != 0U) {
        return false;
    }
    const std::size_t source_frames = interleaved.size() / ir_channels;
    if (source_frames == 0U ||
        source_frames > static_cast<std::uint64_t>(ir_sample_rate) *
                            kMaximumSourceSeconds ||
        !finite_bounded_samples(interleaved)) {
        return false;
    }
    const double target_frames = static_cast<double>(source_frames) *
                                 sample_rate_ / ir_sample_rate;
    if (!std::isfinite(target_frames) || target_frames < 1.0 ||
        target_frames > static_cast<double>(
                            ConvolutionReverb::kMaximumImpulseFrames) + 0.5) {
        return false;
    }

    try {
        std::vector<float> normalized;
        float gain = 1.0F;
        std::span<const float> prepared = interleaved;
        if (normalize) {
            if (!normalize_ir(interleaved, ir_channels, ir_sample_rate,
                              normalized, gain)) {
                return false;
            }
            prepared = normalized;
        } else if (!std::any_of(interleaved.begin(), interleaved.end(),
                                [](float sample) { return sample != 0.0F; })) {
            return false;
        }

        auto candidate = std::make_unique<ConvolutionReverb>(sample_rate_,
                                                              channels_);
        if (!candidate->load_impulse_response(prepared, ir_channels,
                                              ir_sample_rate)) {
            return false;
        }
        candidate->configure(convolver_parameters());
        // reset() applies the prepared 100% wet setting immediately, while
        // keeping all history empty before the candidate is published.
        candidate->reset();

        impulse_frames_ = candidate->impulse_frames();
        normalization_gain_ = gain;
        convolver_.swap(candidate);
        return true;
    } catch (const std::bad_alloc&) {
        return false;
    } catch (const std::length_error&) {
        return false;
    } catch (const std::exception&) {
        return false;
    }
}

void CabinetIr::clear_impulse_response() noexcept {
    convolver_.reset();
    impulse_frames_ = 0U;
    normalization_gain_ = 1.0F;
}

void CabinetIr::process(std::span<float> interleaved,
                        std::uint16_t channels) noexcept {
    if (convolver_ != nullptr) convolver_->process(interleaved, channels);
}

void CabinetIr::process_bypassed(std::span<float> interleaved,
                                 std::uint16_t channels) noexcept {
    if (convolver_ != nullptr) {
        convolver_->process_bypassed(interleaved, channels);
    }
}

void CabinetIr::reset() noexcept {
    if (convolver_ != nullptr) convolver_->reset();
}

} // namespace tabletfx
