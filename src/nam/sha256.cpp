#include "tabletfx/nam/sha256.hpp"

#include <algorithm>
#include <array>
#include <bit>

namespace tabletfx::nam::detail {
namespace {

constexpr std::array<std::uint32_t, 64U> kRoundConstants = {
    0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U,
    0x3956c25bU, 0x59f111f1U, 0x923f82a4U, 0xab1c5ed5U,
    0xd807aa98U, 0x12835b01U, 0x243185beU, 0x550c7dc3U,
    0x72be5d74U, 0x80deb1feU, 0x9bdc06a7U, 0xc19bf174U,
    0xe49b69c1U, 0xefbe4786U, 0x0fc19dc6U, 0x240ca1ccU,
    0x2de92c6fU, 0x4a7484aaU, 0x5cb0a9dcU, 0x76f988daU,
    0x983e5152U, 0xa831c66dU, 0xb00327c8U, 0xbf597fc7U,
    0xc6e00bf3U, 0xd5a79147U, 0x06ca6351U, 0x14292967U,
    0x27b70a85U, 0x2e1b2138U, 0x4d2c6dfcU, 0x53380d13U,
    0x650a7354U, 0x766a0abbU, 0x81c2c92eU, 0x92722c85U,
    0xa2bfe8a1U, 0xa81a664bU, 0xc24b8b70U, 0xc76c51a3U,
    0xd192e819U, 0xd6990624U, 0xf40e3585U, 0x106aa070U,
    0x19a4c116U, 0x1e376c08U, 0x2748774cU, 0x34b0bcb5U,
    0x391c0cb3U, 0x4ed8aa4aU, 0x5b9cca4fU, 0x682e6ff3U,
    0x748f82eeU, 0x78a5636fU, 0x84c87814U, 0x8cc70208U,
    0x90befffaU, 0xa4506cebU, 0xbef9a3f7U, 0xc67178f2U,
};

} // namespace

Sha256::Sha256() noexcept
    : state_{0x6a09e667U, 0xbb67ae85U, 0x3c6ef372U, 0xa54ff53aU,
             0x510e527fU, 0x9b05688cU, 0x1f83d9abU, 0x5be0cd19U} {}

void Sha256::transform(const unsigned char* block) noexcept {
    std::array<std::uint32_t, 64U> words{};
    for (std::size_t index = 0U; index < 16U; ++index) {
        const std::size_t offset = index * 4U;
        words[index] =
            (static_cast<std::uint32_t>(block[offset]) << 24U) |
            (static_cast<std::uint32_t>(block[offset + 1U]) << 16U) |
            (static_cast<std::uint32_t>(block[offset + 2U]) << 8U) |
            static_cast<std::uint32_t>(block[offset + 3U]);
    }
    for (std::size_t index = 16U; index < words.size(); ++index) {
        const std::uint32_t x = words[index - 15U];
        const std::uint32_t y = words[index - 2U];
        const std::uint32_t sigma0 = std::rotr(x, 7) ^ std::rotr(x, 18) ^ (x >> 3U);
        const std::uint32_t sigma1 = std::rotr(y, 17) ^ std::rotr(y, 19) ^ (y >> 10U);
        words[index] = words[index - 16U] + sigma0 + words[index - 7U] + sigma1;
    }

    std::uint32_t a = state_[0];
    std::uint32_t b = state_[1];
    std::uint32_t c = state_[2];
    std::uint32_t d = state_[3];
    std::uint32_t e = state_[4];
    std::uint32_t f = state_[5];
    std::uint32_t g = state_[6];
    std::uint32_t h = state_[7];
    for (std::size_t index = 0U; index < words.size(); ++index) {
        const std::uint32_t sum1 = std::rotr(e, 6) ^ std::rotr(e, 11) ^ std::rotr(e, 25);
        const std::uint32_t choose = (e & f) ^ (~e & g);
        const std::uint32_t temp1 = h + sum1 + choose + kRoundConstants[index] + words[index];
        const std::uint32_t sum0 = std::rotr(a, 2) ^ std::rotr(a, 13) ^ std::rotr(a, 22);
        const std::uint32_t majority = (a & b) ^ (a & c) ^ (b & c);
        const std::uint32_t temp2 = sum0 + majority;
        h = g;
        g = f;
        f = e;
        e = d + temp1;
        d = c;
        c = b;
        b = a;
        a = temp1 + temp2;
    }
    state_[0] += a;
    state_[1] += b;
    state_[2] += c;
    state_[3] += d;
    state_[4] += e;
    state_[5] += f;
    state_[6] += g;
    state_[7] += h;
}

void Sha256::update(std::span<const std::byte> bytes) noexcept {
    if (finished_ || bytes.empty()) {
        return;
    }
    total_bytes_ += static_cast<std::uint64_t>(bytes.size());
    const auto* data = reinterpret_cast<const unsigned char*>(bytes.data());
    std::size_t offset = 0U;

    if (pending_size_ != 0U) {
        const std::size_t copied = std::min(pending_.size() - pending_size_, bytes.size());
        std::copy_n(data, copied, pending_.data() + pending_size_);
        pending_size_ += copied;
        offset += copied;
        if (pending_size_ == pending_.size()) {
            transform(pending_.data());
            pending_size_ = 0U;
        }
    }

    while (bytes.size() - offset >= pending_.size()) {
        transform(data + offset);
        offset += pending_.size();
    }
    const std::size_t remaining = bytes.size() - offset;
    if (remaining != 0U) {
        std::copy_n(data + offset, remaining, pending_.data());
        pending_size_ = remaining;
    }
}

void Sha256::update(std::string_view bytes) noexcept {
    update(std::span<const std::byte>(
        reinterpret_cast<const std::byte*>(bytes.data()), bytes.size()));
}

std::string Sha256::finish_hex() {
    if (finished_) {
        return {};
    }
    const std::uint64_t bit_length = total_bytes_ * 8U;
    pending_[pending_size_++] = 0x80U;
    if (pending_size_ > 56U) {
        std::fill(pending_.begin() + static_cast<std::ptrdiff_t>(pending_size_),
                  pending_.end(), 0U);
        transform(pending_.data());
        pending_size_ = 0U;
    }
    std::fill(pending_.begin() + static_cast<std::ptrdiff_t>(pending_size_),
              pending_.begin() + 56, 0U);
    for (std::size_t index = 0U; index < 8U; ++index) {
        pending_[63U - index] = static_cast<unsigned char>(bit_length >> (index * 8U));
    }
    transform(pending_.data());
    finished_ = true;

    constexpr char kHex[] = "0123456789abcdef";
    std::string result(64U, '0');
    std::size_t output_index = 0U;
    for (const std::uint32_t word : state_) {
        for (int shift = 28; shift >= 0; shift -= 4) {
            const auto nibble = static_cast<std::size_t>((word >> shift) & 0x0fU);
            result[output_index++] = kHex[nibble];
        }
    }
    return result;
}

} // namespace tabletfx::nam::detail
