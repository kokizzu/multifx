if(BUILD_TESTING)
    add_executable(tabletfx_wasapi_diagnostics_tests
        tests/test_windows_wasapi_diagnostics.cpp)
    target_include_directories(tabletfx_wasapi_diagnostics_tests PRIVATE
        apps include)
    if(MSVC)
        target_compile_options(tabletfx_wasapi_diagnostics_tests PRIVATE
            /W4 /permissive-)
    else()
        target_compile_options(tabletfx_wasapi_diagnostics_tests PRIVATE
            -Wall -Wextra -Wpedantic)
    endif()
    add_test(NAME tabletfx_wasapi_diagnostics_tests
        COMMAND tabletfx_wasapi_diagnostics_tests)
endif()
