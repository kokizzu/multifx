if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    # The preset-graph planar/float32 adapter and its prerecorded-audio tests
    # have no JACK header or library dependency. Keep this callback route
    # buildable on Linux systems that do not have the JACK development package.
    add_library(tabletfx_linux_jack_preset_graph_bridge STATIC
        src/audio/linux_jack_preset_graph_bridge.cpp)
    target_include_directories(tabletfx_linux_jack_preset_graph_bridge PUBLIC
        include)
    target_link_libraries(tabletfx_linux_jack_preset_graph_bridge
        PUBLIC tabletfx_wasapi_live_processor)
    target_compile_options(tabletfx_linux_jack_preset_graph_bridge PRIVATE
        -Wall -Wextra -Wpedantic)

    if(BUILD_TESTING)
        add_executable(tabletfx_linux_jack_host_control_tests
            tests/test_linux_jack_host_control.cpp)
        target_include_directories(tabletfx_linux_jack_host_control_tests PRIVATE
            apps)
        target_compile_options(tabletfx_linux_jack_host_control_tests PRIVATE
            -Wall -Wextra -Wpedantic)
        add_test(NAME tabletfx_linux_jack_host_control_tests
            COMMAND tabletfx_linux_jack_host_control_tests)
        add_executable(tabletfx_linux_jack_preset_graph_bridge_tests
            tests/test_linux_jack_preset_graph_bridge.cpp)
        target_link_libraries(tabletfx_linux_jack_preset_graph_bridge_tests
            PRIVATE tabletfx_linux_jack_preset_graph_bridge
                    tabletfx_cabinet_ir_library
                    tabletfx_nam_user_library)
        target_include_directories(tabletfx_linux_jack_preset_graph_bridge_tests
            PRIVATE apps)
        target_compile_definitions(
            tabletfx_linux_jack_preset_graph_bridge_tests PRIVATE
            TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
        target_compile_options(tabletfx_linux_jack_preset_graph_bridge_tests
            PRIVATE -Wall -Wextra -Wpedantic)
        add_test(NAME tabletfx_linux_jack_preset_graph_bridge_tests
            COMMAND tabletfx_linux_jack_preset_graph_bridge_tests)
    endif()

    find_path(TABLETFX_JACK_INCLUDE_DIR jack/jack.h)
    find_library(TABLETFX_JACK_LIBRARY NAMES jack)

    if(TABLETFX_JACK_INCLUDE_DIR AND TABLETFX_JACK_LIBRARY)
        add_library(tabletfx_linux_jack_bridge STATIC
            src/audio/linux_jack_bridge.cpp)
        target_include_directories(tabletfx_linux_jack_bridge PUBLIC include)
        target_link_libraries(tabletfx_linux_jack_bridge
            PUBLIC tabletfx_wasapi_live_processor)
        target_compile_options(tabletfx_linux_jack_bridge PRIVATE
            -Wall -Wextra -Wpedantic)

        add_executable(tabletfx_linux_jack_host apps/linux_jack_host.cpp)
        target_include_directories(tabletfx_linux_jack_host PRIVATE
            "${TABLETFX_JACK_INCLUDE_DIR}")
        target_link_libraries(tabletfx_linux_jack_host PRIVATE
            tabletfx_linux_jack_bridge
            tabletfx_linux_jack_preset_graph_bridge
            tabletfx_cabinet_ir_library
            tabletfx_nam_user_library
            "${TABLETFX_JACK_LIBRARY}")
        target_compile_options(tabletfx_linux_jack_host PRIVATE
            -Wall -Wextra -Wpedantic)

        add_executable(tabletfx_linux_jack_host_tests
            tests/test_linux_jack_bridge.cpp)
        target_link_libraries(tabletfx_linux_jack_host_tests PRIVATE
            tabletfx_linux_jack_bridge)
        target_compile_definitions(tabletfx_linux_jack_host_tests PRIVATE
            TABLETFX_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}")
        target_compile_options(tabletfx_linux_jack_host_tests PRIVATE
            -Wall -Wextra -Wpedantic)
        if(BUILD_TESTING)
            add_test(NAME tabletfx_linux_jack_host_tests
                COMMAND tabletfx_linux_jack_host_tests)
            add_test(NAME tabletfx_linux_jack_host_help
                COMMAND tabletfx_linux_jack_host --help)
            add_test(NAME tabletfx_linux_jack_host_effect_list
                COMMAND tabletfx_linux_jack_host --list-effects)
            set_tests_properties(tabletfx_linux_jack_host_effect_list
                PROPERTIES PASS_REGULAR_EXPRESSION "clean-boost")
            add_test(NAME tabletfx_linux_jack_host_cabinet_ir_list
                COMMAND tabletfx_linux_jack_host
                    --list-cabinet-irs
                    --cabinet-ir-library-user
                    "${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures")
            set_tests_properties(tabletfx_linux_jack_host_cabinet_ir_list
                PROPERTIES PASS_REGULAR_EXPRESSION "Relative path")
            set(TABLETFX_LINUX_JACK_NAM_LIBRARY_TEST_DIR
                "${CMAKE_CURRENT_BINARY_DIR}/linux-jack-nam-cli-library")
            set(TABLETFX_LINUX_JACK_NAM_FIXTURE
                "${CMAKE_CURRENT_SOURCE_DIR}/third_party/NeuralAmpModelerCore/example_models/A2.nam")
            add_test(NAME tabletfx_linux_jack_host_nam_import
                COMMAND tabletfx_linux_jack_host
                    --nam-model-library-user
                    "${TABLETFX_LINUX_JACK_NAM_LIBRARY_TEST_DIR}"
                    --nam-import 1 "${TABLETFX_LINUX_JACK_NAM_FIXTURE}"
                    --nam-origin "repository-local NeuralAmpModelerCore example"
                    --nam-license "example-model terms remain external"
                    --nam-attribution
                    "third_party/NeuralAmpModelerCore/example_models/A2.nam")
            set_tests_properties(tabletfx_linux_jack_host_nam_import
                PROPERTIES
                    FIXTURES_SETUP tabletfx_linux_jack_nam_library
                    PASS_REGULAR_EXPRESSION
                    "Imported NAM model: slot=1.*calibration=Partial input_dbu=14.76 output_dbu=missing")
            add_test(NAME tabletfx_linux_jack_host_nam_list
                COMMAND tabletfx_linux_jack_host
                    --nam-model-library-user
                    "${TABLETFX_LINUX_JACK_NAM_LIBRARY_TEST_DIR}"
                    --list-nam-models)
            set_tests_properties(tabletfx_linux_jack_host_nam_list
                PROPERTIES
                    FIXTURES_REQUIRED tabletfx_linux_jack_nam_library
                    PASS_REGULAR_EXPRESSION
                    "slot=1.*calibration=Partial input_dbu=14.76 output_dbu=missing")
            add_test(NAME tabletfx_linux_jack_host_nam_select_requires_preset
                COMMAND tabletfx_linux_jack_host
                    --nam-model-library-user
                    "${TABLETFX_LINUX_JACK_NAM_LIBRARY_TEST_DIR}"
                    --nam-select 1
                    0000000000000000000000000000000000000000000000000000000000000000
                    stage.nam)
            set_tests_properties(
                tabletfx_linux_jack_host_nam_select_requires_preset
                PROPERTIES WILL_FAIL TRUE)
            if(Python3_Interpreter_FOUND)
                add_test(
                    NAME tabletfx_linux_jack_host_preset_share_cli
                    COMMAND ${Python3_EXECUTABLE}
                        "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_linux_jack_preset_share_cli.py"
                        --host $<TARGET_FILE:tabletfx_linux_jack_host>)
                set_tests_properties(
                    tabletfx_linux_jack_host_preset_share_cli
                    PROPERTIES TIMEOUT 60)
                add_test(
                    NAME tabletfx_linux_jack_host_mbc_profile_save_as
                    COMMAND ${Python3_EXECUTABLE}
                        "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_linux_jack_mbc_profile_save_as.py"
                        --host $<TARGET_FILE:tabletfx_linux_jack_host>)
                set_tests_properties(
                    tabletfx_linux_jack_host_mbc_profile_save_as
                    PROPERTIES TIMEOUT 60)
                add_test(
                    NAME tabletfx_linux_jack_host_stage_parameter_save_as
                    COMMAND ${Python3_EXECUTABLE}
                        "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_linux_jack_stage_parameter_save_as.py"
                        --host $<TARGET_FILE:tabletfx_linux_jack_host>)
                set_tests_properties(
                    tabletfx_linux_jack_host_stage_parameter_save_as
                    PROPERTIES TIMEOUT 60)
                add_test(NAME tabletfx_linux_jack_host_nam_cli_assignment
                    COMMAND ${Python3_EXECUTABLE}
                        "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_linux_jack_nam_cli_assignment.py"
                        --host $<TARGET_FILE:tabletfx_linux_jack_host>
                        --model "${TABLETFX_LINUX_JACK_NAM_FIXTURE}")
                set_tests_properties(
                    tabletfx_linux_jack_host_nam_cli_assignment
                    PROPERTIES TIMEOUT 60)
            endif()
            add_test(NAME tabletfx_linux_jack_host_cabinet_ir_select_requires_preset
                COMMAND tabletfx_linux_jack_host
                    --cabinet-ir-library-user
                    "${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures"
                    --cabinet-ir-select user missing.wav)
            set_tests_properties(
                tabletfx_linux_jack_host_cabinet_ir_select_requires_preset
                PROPERTIES WILL_FAIL TRUE)
            add_test(NAME tabletfx_linux_jack_host_scene_list
                COMMAND tabletfx_linux_jack_host
                    --preset
                    "${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/linux_jack_host_cli.preset.json"
                    --scene scene.lift
                    --list-scenes)
            set_tests_properties(tabletfx_linux_jack_host_scene_list
                PROPERTIES PASS_REGULAR_EXPRESSION "scene.lift")
            add_test(NAME tabletfx_linux_jack_host_session_recordings_parse
                COMMAND tabletfx_linux_jack_host
                    --preset
                    "${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/linux_jack_host_cli.preset.json"
                    --session-recordings
                    "${CMAKE_CURRENT_BINARY_DIR}/session-recording-parse-only"
                    --list-scenes)
            set_tests_properties(
                tabletfx_linux_jack_host_session_recordings_parse
                PROPERTIES PASS_REGULAR_EXPRESSION "scene.lift")
            add_test(NAME tabletfx_linux_jack_host_missing_preset
                COMMAND tabletfx_linux_jack_host
                    --preset
                    "${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/missing-linux-jack-host-cli.preset.json"
                    --list-scenes)
            set_tests_properties(tabletfx_linux_jack_host_missing_preset
                PROPERTIES WILL_FAIL TRUE)
            add_test(NAME tabletfx_linux_jack_host_unknown_scene
                COMMAND tabletfx_linux_jack_host
                    --preset
                    "${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/linux_jack_host_cli.preset.json"
                    --scene scene.missing
                    --list-scenes)
            set_tests_properties(tabletfx_linux_jack_host_unknown_scene
                PROPERTIES WILL_FAIL TRUE)
            add_test(NAME tabletfx_linux_jack_host_calibration_requires_explicit_capture
                COMMAND tabletfx_linux_jack_host
                    --preset
                    "${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/linux_jack_host_cli.preset.json"
                    --input-calibration-profile ignored.json)
            set_tests_properties(
                tabletfx_linux_jack_host_calibration_requires_explicit_capture
                PROPERTIES WILL_FAIL TRUE)
            add_test(NAME tabletfx_linux_jack_host_calibration_options_parse
                COMMAND tabletfx_linux_jack_host
                    --preset
                    "${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/linux_jack_host_cli.preset.json"
                    --capture-port test:capture
                    --input-calibration-profile ignored.json
                    --calibration-reference-recording ignored.wav
                    --calibration-reference-dbu -18
                    --calibration-tone-hz 1000
                    --calibration-reference-source manual
                    --list-scenes)
            set_tests_properties(tabletfx_linux_jack_host_calibration_options_parse
                PROPERTIES PASS_REGULAR_EXPRESSION "scene.lift")
            add_test(NAME tabletfx_linux_jack_host_calibration_requires_reference_level
                COMMAND tabletfx_linux_jack_host
                    --preset
                    "${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/linux_jack_host_cli.preset.json"
                    --capture-port test:capture
                    --input-calibration-profile ignored.json
                    --calibration-reference-recording ignored.wav
                    --list-scenes)
            set_tests_properties(
                tabletfx_linux_jack_host_calibration_requires_reference_level
                PROPERTIES WILL_FAIL TRUE)
            add_test(NAME tabletfx_linux_jack_host_calibration_uses_default_profile_file
                COMMAND tabletfx_linux_jack_host
                    --preset
                    "${CMAKE_CURRENT_SOURCE_DIR}/tests/fixtures/linux_jack_host_cli.preset.json"
                    --capture-port test:capture
                    --calibration-reference-recording ignored.wav
                    --calibration-reference-dbu -18
                    --list-scenes)
            set_tests_properties(
                tabletfx_linux_jack_host_calibration_uses_default_profile_file
                PROPERTIES
                    PASS_REGULAR_EXPRESSION "scene.lift"
                    ENVIRONMENT "XDG_CONFIG_HOME=${CMAKE_CURRENT_BINARY_DIR}/test-xdg-config")
        endif()
    else()
        message(STATUS
            "JACK development files were not found; Linux JACK host targets are disabled")
    endif()
endif()
