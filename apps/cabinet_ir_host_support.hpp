#pragma once

#include "tabletfx/audio/cabinet_ir_library.hpp"

#include <algorithm>
#include <cstddef>
#include <optional>
#include <string_view>
#include <utility>

namespace tabletfx::audio::cabinet_ir_host_support {

[[nodiscard]] inline std::optional<std::size_t> index_for_sha256(
    const CabinetIrLibraryScan& snapshot, const std::string_view sha256) {
    if (sha256.empty()) return std::nullopt;
    const auto entry = std::find_if(
        snapshot.entries.begin(), snapshot.entries.end(),
        [sha256](const CabinetIrLibraryEntry& item) {
            return std::string_view(item.sha256) == sha256;
        });
    if (entry == snapshot.entries.end()) return std::nullopt;
    return static_cast<std::size_t>(entry - snapshot.entries.begin());
}

// A failed or incomplete scan must not replace the host's last good snapshot.
// The caller updates its selection only after this transaction succeeds.
[[nodiscard]] inline bool commit_complete_snapshot(
    CabinetIrLibraryScan& active, CabinetIrLibraryScan refreshed) {
    if (!refreshed.complete) return false;
    active = std::move(refreshed);
    return true;
}

// Windows cycles to the entry after the IR already active in the preset.
// If that exact hash disappeared, retain the numeric cursor where possible.
[[nodiscard]] inline std::size_t next_cursor_after_refresh(
    const CabinetIrLibraryScan& refreshed,
    const std::string_view active_sha256,
    const std::size_t previous_cursor) {
    if (refreshed.entries.empty()) return 0U;
    const auto selected = index_for_sha256(refreshed, active_sha256);
    return selected
        ? (*selected + 1U) % refreshed.entries.size()
        : previous_cursor % refreshed.entries.size();
}

} // namespace tabletfx::audio::cabinet_ir_host_support
