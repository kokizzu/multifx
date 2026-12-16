cmake_minimum_required(VERSION 3.20)
project(tabletfx_android_audio_boundary_tests LANGUAGES CXX)

include(CTest)

add_executable(tabletfx_android_audio_boundary_tests
    ../src/audio/android_pcm_float_bridge.cpp
    ../src/audio/android_oboe_full_duplex.cpp
    ../src/audio/android_oboe_stream_factory.cpp
    ../tests/test_android_oboe_audio_boundary.cpp)
target_compile_features(tabletfx_android_audio_boundary_tests PRIVATE cxx_std_17)
target_include_directories(tabletfx_android_audio_boundary_tests PRIVATE
    ../include
    tests/oboe_stub)
target_compile_options(tabletfx_android_audio_boundary_tests PRIVATE
    -Wall -Wextra -Wpedantic)
add_test(NAME tabletfx_android_audio_boundary_tests
    COMMAND tabletfx_android_audio_boundary_tests)
