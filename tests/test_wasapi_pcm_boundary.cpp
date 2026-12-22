#include "tabletfx/audio/wasapi_sample_codec.hpp"

#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <new>
#include <span>

namespace {

std::atomic<bool> track_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

struct CallbackState final {
    float gain = 1.0F;
    std::uint32_t calls = 0U;
    std::uint32_t frames = 0U;
    std::uint16_t input_channels = 0U;
    std::uint16_t output_channels = 0U;
};

bool expect(bool condition, const char* label) {
    if (!condition) std::fprintf(stderr, "WASAPI_PCM_BOUNDARY_FAIL %s\n", label);
    return condition;
}

void process_float_callback(void* context, const float* input,
                            std::uint16_t input_channels, float* output,
                            std::uint16_t output_channels,
                            std::uint32_t frames) noexcept {
    auto& state = *static_cast<CallbackState*>(context);
    ++state.calls;
    state.frames = frames;
    state.input_channels = input_channels;
    state.output_channels = output_channels;
    for (std::size_t sample = 0U;
         sample < static_cast<std::size_t>(frames) * output_channels;
         ++sample) {
        output[sample] = input[sample] * state.gain;
    }
}

bool test_pcm_capture_float32_callback_and_final_pcm_render() {
    using tabletfx::audio::detail::WasapiSampleFormat;
    using tabletfx::audio::detail::wasapi_decode_interleaved;
    using tabletfx::audio::detail::wasapi_encode_interleaved;

    constexpr WasapiSampleFormat input_format{16U, false};
    constexpr WasapiSampleFormat output_format{24U, false};
    const std::array<std::byte, 8U> endpoint_input{
        std::byte{0x00}, std::byte{0x80}, // -1.0
        std::byte{0x00}, std::byte{0x40}, // +0.5
        std::byte{0x00}, std::byte{0xe0}, // -0.25
        std::byte{0x00}, std::byte{0x20}, // +0.25
    };
    std::array<float, 4U> graph_input{};
    std::array<float, 4U> graph_output{};
    std::array<std::byte, 12U> endpoint_output{};
    CallbackState callback{0.5F};

    const std::size_t before = allocation_count.load(std::memory_order_relaxed);
    track_allocations.store(true, std::memory_order_release);
    const bool decoded = wasapi_decode_interleaved(
        endpoint_input, graph_input, input_format, 2U, 2U);
    process_float_callback(&callback, graph_input.data(), 2U,
                           graph_output.data(), 2U, 2U);
    const bool encoded = wasapi_encode_interleaved(
        graph_output, endpoint_output, output_format, 2U, 2U);
    track_allocations.store(false, std::memory_order_release);
    const std::size_t after = allocation_count.load(std::memory_order_relaxed);

    bool ok = true;
    ok = expect(decoded, "PCM capture decodes into the shared Float32 block") && ok;
    ok = expect(graph_input == std::array<float, 4U>{-1.0F, 0.5F, -0.25F, 0.25F},
                "PCM16 samples reach the Float32 graph boundary") && ok;
    ok = expect(callback.calls == 1U && callback.frames == 2U &&
                    callback.input_channels == 2U && callback.output_channels == 2U,
                "one Float32 graph callback processes the captured block") && ok;
    ok = expect(encoded, "the final Float32 block encodes to the render format") && ok;
    const std::array<std::byte, 12U> expected_output{
        std::byte{0x00}, std::byte{0x00}, std::byte{0xc0}, // -0.5
        std::byte{0x00}, std::byte{0x00}, std::byte{0x20}, // +0.25
        std::byte{0x00}, std::byte{0x00}, std::byte{0xf0}, // -0.125
        std::byte{0x00}, std::byte{0x00}, std::byte{0x10}, // +0.125
    };
    ok = expect(endpoint_output == expected_output,
                "render PCM24 bytes match final endpoint encoding") && ok;
    ok = expect(after == before,
                "capture decode, graph callback, and render encode allocate nothing") && ok;
    return ok;
}

bool test_pcm24_sign_extension_and_float32_sanitization() {
    using tabletfx::audio::detail::WasapiSampleFormat;
    using tabletfx::audio::detail::wasapi_decode_interleaved;
    using tabletfx::audio::detail::wasapi_encode_interleaved;

    constexpr WasapiSampleFormat pcm24{24U, false};
    const std::array<std::byte, 6U> pcm24_bytes{
        std::byte{0x00}, std::byte{0x00}, std::byte{0x80},
        std::byte{0xff}, std::byte{0xff}, std::byte{0x7f},
    };
    std::array<float, 2U> decoded24{};
    if (!expect(wasapi_decode_interleaved(
                    pcm24_bytes, decoded24, pcm24, 1U, 2U),
                "PCM24 boundary values decode")) return false;
    if (!expect(decoded24[0] == -1.0F &&
                    decoded24[1] == 8388607.0F / 8388608.0F,
                "PCM24 sign extension and positive maximum are correct")) {
        return false;
    }

    constexpr WasapiSampleFormat float32{32U, true};
    const std::array<float, 3U> float_input{
        0.25F, std::numeric_limits<float>::quiet_NaN(),
        std::numeric_limits<float>::infinity()};
    const auto float_bytes = std::as_bytes(std::span{float_input});
    std::array<float, 3U> decoded_float{};
    std::array<float, 3U> rendered_float{};
    std::array<std::byte, sizeof(rendered_float)> encoded_float_bytes{};
    if (!expect(wasapi_decode_interleaved(
                    float_bytes, decoded_float, float32, 1U, 3U),
                "Float32 endpoint input stays in Float32")) return false;
    CallbackState callback{};
    process_float_callback(&callback, decoded_float.data(), 1U,
                           rendered_float.data(), 1U, 3U);
    if (!expect(wasapi_encode_interleaved(
                    rendered_float, encoded_float_bytes, float32, 1U, 3U),
                "Float32 render output stays in Float32")) return false;
    std::array<float, 3U> round_trip{};
    std::memcpy(round_trip.data(), encoded_float_bytes.data(),
                encoded_float_bytes.size());
    return expect(callback.calls == 1U && round_trip[0] == 0.25F &&
                      round_trip[1] == 0.0F && round_trip[2] == 0.0F,
                  "Float32 route preserves finite values and silences non-finite input");
}

bool test_invalid_codec_shapes_reject_before_writing() {
    using tabletfx::audio::detail::WasapiSampleFormat;
    using tabletfx::audio::detail::wasapi_decode_interleaved;
    using tabletfx::audio::detail::wasapi_encode_interleaved;

    const std::array<std::byte, 1U> short_input{std::byte{0x40}};
    std::array<float, 2U> output{9.0F, 9.0F};
    if (!expect(!wasapi_decode_interleaved(
                    short_input, output, WasapiSampleFormat{16U, false}, 1U, 2U),
                "undersized PCM capture block is rejected")) return false;
    if (!expect(output == std::array<float, 2U>{9.0F, 9.0F},
                "rejected capture leaves Float32 destination unchanged")) return false;

    const std::array<float, 2U> float_input{0.25F, -0.25F};
    std::array<std::byte, 3U> short_output{std::byte{0xaa}, std::byte{0xaa},
                                           std::byte{0xaa}};
    return expect(!wasapi_encode_interleaved(
                      float_input, short_output, WasapiSampleFormat{24U, false},
                      1U, 2U) &&
                      short_output == std::array<std::byte, 3U>{
                          std::byte{0xaa}, std::byte{0xaa}, std::byte{0xaa}},
                  "undersized render block rejects before changing endpoint bytes");
}

bool test_pcm8_and_pcm32_formats() {
    using tabletfx::audio::detail::WasapiSampleFormat;
    using tabletfx::audio::detail::wasapi_decode_interleaved;
    using tabletfx::audio::detail::wasapi_encode_interleaved;

    const std::array<std::byte, 3U> pcm8_bytes{
        std::byte{0x00}, std::byte{0x80}, std::byte{0xff}};
    std::array<float, 3U> decoded8{};
    if (!expect(wasapi_decode_interleaved(
                    pcm8_bytes, decoded8, WasapiSampleFormat{8U, false}, 1U, 3U),
                "PCM8 boundary values decode")) return false;
    if (!expect(decoded8 == std::array<float, 3U>{
                                  -1.0F, 0.0F, 127.0F / 128.0F},
                "unsigned PCM8 maps silence and both signed ranges")) return false;

    const std::array<std::byte, 8U> pcm32_bytes{
        std::byte{0x00}, std::byte{0x00}, std::byte{0x00}, std::byte{0x80},
        std::byte{0xff}, std::byte{0xff}, std::byte{0xff}, std::byte{0x7f}};
    std::array<float, 2U> decoded32{};
    if (!expect(wasapi_decode_interleaved(
                    pcm32_bytes, decoded32, WasapiSampleFormat{32U, false},
                    1U, 2U),
                "PCM32 boundary values decode")) return false;
    if (!expect(decoded32 == std::array<float, 2U>{
                                  -1.0F, 2147483647.0F / 2147483648.0F},
                "PCM32 signed limits map to normalized Float32")) return false;

    std::array<std::byte, 3U> encoded8{};
    if (!expect(wasapi_encode_interleaved(
                    std::array<float, 3U>{-1.0F, 0.0F, 1.0F}, encoded8,
                    WasapiSampleFormat{8U, false}, 1U, 3U),
                "PCM8 render block encodes")) return false;
    return expect(encoded8 == std::array<std::byte, 3U>{
                                   std::byte{0x01}, std::byte{0x80},
                                   std::byte{0xff}},
                  "PCM8 render quantization keeps established endpoint mapping");
}

} // namespace

void* operator new(std::size_t size) {
    if (track_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size == 0U ? 1U : size)) return memory;
    throw std::bad_alloc{};
}

void* operator new[](std::size_t size) { return ::operator new(size); }
void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }

int main() {
    bool ok = test_pcm_capture_float32_callback_and_final_pcm_render();
    ok = test_pcm24_sign_extension_and_float32_sanitization() && ok;
    ok = test_invalid_codec_shapes_reject_before_writing() && ok;
    ok = test_pcm8_and_pcm32_formats() && ok;
    if (!ok) return 1;
    std::puts("WASAPI PCM boundary tests passed");
    return 0;
}
