#include "tabletfx/effects/prime_rig_width.hpp"

#include <array>
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <limits>
#include <new>
#include <stdexcept>

namespace {

std::atomic<bool> count_allocations{false};
std::atomic<std::size_t> allocation_count{0U};

void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}

bool close(float actual, float expected, float tolerance = 1.0e-6F) {
    return std::abs(actual - expected) <= tolerance;
}

void test_default_and_endpoints() {
    tabletfx::PrimeRigWidth width;
    require(width.width_percent() == 100.0F,
            "default width must be the 100% no-op");
    require(width.memory_bytes() == sizeof(width),
            "memory report must equal fixed parameter state");

    std::array<float, 8U> audio{0.2F, -0.4F, 0.8F, 0.1F,
                                -0.3F, 0.7F, 0.0F, -0.2F};
    const auto original = audio;
    width.process(audio, 2U);
    require(audio == original, "100% must be bit-exact stereo passthrough");

    require(width.configure(0.0F), "accept the mono endpoint");
    width.process(audio, 2U);
    for (std::size_t frame = 0U; frame < audio.size() / 2U; ++frame) {
        require(audio[frame * 2U] == audio[frame * 2U + 1U],
                "0% must sum stereo input to mono");
        require(close(audio[frame * 2U],
                      (original[frame * 2U] + original[frame * 2U + 1U]) * 0.5F),
                "mono endpoint must preserve the mid signal");
    }
}

void test_linear_project_interpolation_and_mono_passthrough() {
    tabletfx::PrimeRigWidth width;
    require(width.configure(50.0F), "accept project midpoint");
    std::array<float, 2U> stereo{1.0F, -1.0F};
    width.process(stereo, 2U);
    require(close(stereo[0], 0.5F) && close(stereo[1], -0.5F),
            "50% linearly halves the side signal");

    std::array<float, 3U> mono{0.25F, -0.5F, 0.75F};
    const auto original = mono;
    width.process(mono, 1U);
    require(mono == original, "mono signals must remain unchanged");
}

void test_reject_invalid_controls_without_changing_state() {
    tabletfx::PrimeRigWidth width;
    require(width.configure(25.0F), "accept a valid control before validation");
    for (const float invalid : {
             -0.01F, 100.01F, std::numeric_limits<float>::quiet_NaN(),
             std::numeric_limits<float>::infinity(),
             -std::numeric_limits<float>::infinity()}) {
        require(!width.configure(invalid), "reject invalid width values");
        require(width.width_percent() == 25.0F,
                "invalid updates must preserve the previous value");
    }
}

void test_non_stereo_layouts_and_no_process_allocations() {
    tabletfx::PrimeRigWidth width;
    require(width.configure(40.0F), "configure active stereo width");
    std::array<float, 4U> unsupported{0.1F, 0.2F, 0.3F, 0.4F};
    const auto original = unsupported;
    width.process(unsupported, 0U);
    width.process(unsupported, 3U);
    require(unsupported == original,
            "unsupported channel layouts must be passed through");

    std::array<float, 256U> audio{};
    for (std::size_t index = 0U; index < audio.size(); ++index) {
        audio[index] = static_cast<float>(index % 17U) * 0.01F;
    }
    allocation_count.store(0U, std::memory_order_relaxed);
    count_allocations.store(true, std::memory_order_relaxed);
    for (std::size_t callback = 0U; callback < 128U; ++callback) {
        width.process(audio, 2U);
    }
    count_allocations.store(false, std::memory_order_relaxed);
    require(allocation_count.load(std::memory_order_relaxed) == 0U,
            "processing must not allocate");
}

} // namespace

int main() {
    test_default_and_endpoints();
    test_linear_project_interpolation_and_mono_passthrough();
    test_reject_invalid_controls_without_changing_state();
    test_non_stereo_layouts_and_no_process_allocations();
    return 0;
}

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void* operator new[](std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed)) {
        allocation_count.fetch_add(1U, std::memory_order_relaxed);
    }
    if (void* memory = std::malloc(size)) return memory;
    throw std::bad_alloc();
}

void operator delete(void* memory) noexcept { std::free(memory); }
void operator delete[](void* memory) noexcept { std::free(memory); }
void operator delete(void* memory, std::size_t) noexcept { std::free(memory); }
void operator delete[](void* memory, std::size_t) noexcept { std::free(memory); }
