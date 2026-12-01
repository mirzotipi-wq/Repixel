cmake_minimum_required(VERSION 3.24)
project(RePixel VERSION 0.1.0 LANGUAGES C CXX)

if(NOT CMAKE_SYSTEM_NAME STREQUAL "Linux")
    message(FATAL_ERROR "RePixel currently supports Linux only; CI targets Ubuntu 24.04.")
endif()

include(CTest)
include(GNUInstallDirs)
include(CMakePackageConfigHelpers)

add_library(repixel_runtime STATIC runtime/src/image_buffer.cpp)
add_library(RePixel::runtime ALIAS repixel_runtime)
set_target_properties(repixel_runtime PROPERTIES
    EXPORT_NAME runtime
    POSITION_INDEPENDENT_CODE ON
    CXX_EXTENSIONS OFF
)
target_compile_features(repixel_runtime PUBLIC cxx_std_17)
target_compile_definitions(repixel_runtime PRIVATE REPIXEL_VERSION="${PROJECT_VERSION}")
target_include_directories(repixel_runtime PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/sdk/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
)
target_compile_options(repixel_runtime PRIVATE -Wall -Wextra -Wpedantic -Werror)

if(BUILD_TESTING)
    add_executable(repixel_native_tests tests/native/test_image_buffer.cpp)
    target_link_libraries(repixel_native_tests PRIVATE RePixel::runtime)
    target_compile_options(repixel_native_tests PRIVATE -Wall -Wextra -Wpedantic -Werror)
    add_test(NAME native_buffer_contract COMMAND repixel_native_tests)

    add_executable(repixel_c_api_test tests/native/test_c_api.c)
    target_compile_features(repixel_c_api_test PRIVATE c_std_11)
    target_link_libraries(repixel_c_api_test PRIVATE RePixel::runtime)
    target_compile_options(repixel_c_api_test PRIVATE -Wall -Wextra -Wpedantic -Werror)
    add_test(NAME native_c_api COMMAND repixel_c_api_test)
    set_tests_properties(native_buffer_contract native_c_api PROPERTIES TIMEOUT 10)
endif()

install(TARGETS repixel_runtime EXPORT RePixelTargets
    ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR})
install(DIRECTORY sdk/include/ DESTINATION ${CMAKE_INSTALL_INCLUDEDIR})
install(EXPORT RePixelTargets NAMESPACE RePixel::
    DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/RePixel)
configure_package_config_file(runtime/cmake/RePixelConfig.cmake.in
    ${CMAKE_CURRENT_BINARY_DIR}/RePixelConfig.cmake
    INSTALL_DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/RePixel)
write_basic_package_version_file(${CMAKE_CURRENT_BINARY_DIR}/RePixelConfigVersion.cmake
    VERSION ${PROJECT_VERSION} COMPATIBILITY SameMajorVersion)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/RePixelConfig.cmake
    ${CMAKE_CURRENT_BINARY_DIR}/RePixelConfigVersion.cmake
    DESTINATION ${CMAKE_INSTALL_LIBDIR}/cmake/RePixel)
