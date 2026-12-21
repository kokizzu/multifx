if(BUILD_TESTING)
    add_executable(tabletfx_windows_preset_host_support_tests
        tests/test_windows_preset_host_support.cpp)
    target_include_directories(tabletfx_windows_preset_host_support_tests PRIVATE
        apps include)
    target_link_libraries(tabletfx_windows_preset_host_support_tests
        PRIVATE tabletfx_core)
    if(MSVC)
        target_compile_options(tabletfx_windows_preset_host_support_tests PRIVATE
            /W4 /permissive-)
    else()
        target_compile_options(tabletfx_windows_preset_host_support_tests PRIVATE
            -Wall -Wextra -Wpedantic)
    endif()
    add_test(NAME tabletfx_windows_preset_host_support_tests
        COMMAND tabletfx_windows_preset_host_support_tests)
endif()
