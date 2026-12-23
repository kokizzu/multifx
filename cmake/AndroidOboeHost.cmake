if(ANDROID)
    find_package(oboe CONFIG REQUIRED)

    if(TARGET oboe::oboe)
        set(TABLETFX_OBOE_TARGET oboe::oboe)
    elseif(TARGET oboe)
        set(TABLETFX_OBOE_TARGET oboe)
    else()
        message(FATAL_ERROR
            "The local Oboe package must export oboe::oboe or oboe")
    endif()

    add_library(tabletfx_android_oboe_host STATIC
        src/audio/android_pcm_float_bridge.cpp
        src/audio/android_oboe_full_duplex.cpp
        src/audio/android_session_recording_processor.cpp
        src/audio/android_oboe_stream_factory.cpp)
    target_include_directories(tabletfx_android_oboe_host PUBLIC include)
    target_compile_features(tabletfx_android_oboe_host PUBLIC cxx_std_17)
    target_link_libraries(tabletfx_android_oboe_host
        PUBLIC tabletfx_wasapi_live_processor ${TABLETFX_OBOE_TARGET})
    target_compile_options(tabletfx_android_oboe_host PRIVATE
        -Wall -Wextra -Wpedantic)
endif()
