#pragma once

#include "tabletfx/audio/cabinet_ir_library.hpp"

#include <array>
#include <cstddef>
#include <filesystem>
#include <optional>
#include <string>
#include <string_view>

namespace tabletfx::audio {

inline constexpr std::size_t kMaximumCabinetIrRecommendations = 64U;
inline constexpr std::size_t
    kMaximumCabinetIrRecommendationDocumentBytes = 16U * 1024U;

struct CabinetIrRecommendation {
    // A fixed lower-case SHA-256 hex value has no terminator or path semantics.
    std::array<char, 64U> nam_sha256{};
    std::array<char, 64U> cabinet_ir_sha256{};

    [[nodiscard]] std::string_view nam_hash() const noexcept;
    [[nodiscard]] std::string_view cabinet_ir_hash() const noexcept;
    friend bool operator==(const CabinetIrRecommendation&,
                           const CabinetIrRecommendation&) = default;
};

// Machine-local preferences are separate from preset/share documents. The
// fixed table bounds memory to about 8 KiB and all operations are control-path
// only; no lookup or persistence work belongs in an audio callback.
class CabinetIrRecommendationStore {
public:
    [[nodiscard]] std::size_t size() const noexcept;
    [[nodiscard]] bool locked() const noexcept;
    void set_locked(bool value) noexcept;
    [[nodiscard]] std::optional<std::string_view> recommended_ir_sha256(
        std::string_view nam_sha256) const noexcept;

    // Manual selection may change a mapping even while automatic selection is
    // locked. It requires an exact target hash in a complete, fresh scan.
    bool set_recommendation(const CabinetIrLibraryScan& fresh_snapshot,
                            std::string_view nam_sha256,
                            std::string_view cabinet_ir_sha256,
                            std::string& error);
    bool erase_recommendation(std::string_view nam_sha256) noexcept;

private:
    std::array<CabinetIrRecommendation,
               kMaximumCabinetIrRecommendations> recommendations_{};
    std::size_t count_ = 0U;
    bool locked_ = false;

    friend bool parse_cabinet_ir_recommendations(
        std::string_view, CabinetIrRecommendationStore&, std::string&);
    friend bool serialize_cabinet_ir_recommendations(
        const CabinetIrRecommendationStore&, std::string&, std::string&);
};

// Manual lookup ignores the lock. Automatic lookup returns no choice while
// locked. Both reject cached, incomplete, or unindexed library snapshots.
[[nodiscard]] const CabinetIrLibraryEntry*
find_cabinet_ir_recommendation(
    const CabinetIrRecommendationStore& store,
    const CabinetIrLibraryScan& fresh_snapshot,
    std::string_view nam_sha256) noexcept;
[[nodiscard]] const CabinetIrLibraryEntry*
resolve_automatic_cabinet_ir_recommendation(
    const CabinetIrRecommendationStore& store,
    const CabinetIrLibraryScan& fresh_snapshot,
    std::string_view nam_sha256) noexcept;

bool serialize_cabinet_ir_recommendations(
    const CabinetIrRecommendationStore& store, std::string& json_text,
    std::string& error);
bool parse_cabinet_ir_recommendations(
    std::string_view json_text, CabinetIrRecommendationStore& store,
    std::string& error);

// Load and save a bounded machine-local preferences file. Reads reject links,
// non-regular files, duplicate JSON keys, malformed hashes, duplicate model
// identities, unknown fields, and oversized documents. Save is atomic and
// preserves the prior file on failure.
bool save_cabinet_ir_recommendations(
    const std::filesystem::path& path,
    const CabinetIrRecommendationStore& store, std::string& error);
bool load_cabinet_ir_recommendations(
    const std::filesystem::path& path,
    CabinetIrRecommendationStore& store, std::string& error);

} // namespace tabletfx::audio
