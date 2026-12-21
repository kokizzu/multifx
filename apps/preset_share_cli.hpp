#pragma once

#include "tabletfx/audio/preset_share.hpp"

#include <iostream>
#include <string>
#include <string_view>

namespace tabletfx::audio::preset_share_cli {

// Returns -1 for a normal host invocation, otherwise the standalone command's
// exit status. Share operations run before any audio or MIDI endpoint setup.
inline int try_run(const int argc, char** argv) {
    if (argc < 2 || argv == nullptr || argv[1] == nullptr) return -1;
    const std::string_view operation(argv[1]);
    const bool exporting = operation == "--preset-share-export";
    const bool importing = operation == "--preset-share-import";
    if (!exporting && !importing) return -1;
    if (argc != 4 || argv[2] == nullptr || argv[3] == nullptr ||
        argv[2][0] == '\0' || argv[3][0] == '\0') {
        std::cerr << operation
                  << " requires exactly a source and destination path\n";
        return 2;
    }
    std::string error;
    const bool succeeded = exporting
        ? preset_share::export_file(argv[2], argv[3], error)
        : preset_share::import_file(argv[2], argv[3], error);
    if (!succeeded) {
        std::cerr << (exporting ? "Could not export preset share: "
                                : "Could not import preset share: ")
                  << error << '\n';
        return 1;
    }
    std::cout << (exporting ? "Exported portable preset share to "
                            : "Imported portable preset to ")
              << argv[3] << '\n';
    return 0;
}

} // namespace tabletfx::audio::preset_share_cli
