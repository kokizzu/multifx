#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string>
#include <string_view>

namespace tabletfx::nam::detail {

// Small allocation-free SHA-256 accumulator for bounded model-import hashes.
class Sha256 final {
public:
    Sha256() noexcept;

    void update(std::span<const std::byte> bytes) noexcept;
    void update(std::string_view bytes) noexcept;
    [[nodiscard]] std::string finish_hex();

private:
    void transform(const unsigned char* block) noexcept;

    std::array<std::uint32_t, 8U> state_{};
    std::array<unsigned char, 64U> pending_{};
    std::size_t pending_size_ = 0U;
    std::uint64_t total_bytes_ = 0U;
    bool finished_ = false;
};

} // namespace tabletfx::nam::detail
