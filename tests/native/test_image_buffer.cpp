#include "repixel/repixel.h"

#include <cstring>
#include <iostream>
#include <limits>

namespace {
int failures = 0;
int checks = 0;

void check(bool condition, const char* expression, int line) {
    ++checks;
    if (!condition) {
        std::cerr << "line " << line << ": " << expression << '\n';
        ++failures;
    }
}
#define CHECK(expression) check((expression), #expression, __LINE__)

void test_layouts() {
    repixel_image_layout layout{3, 3, 3, REPIXEL_COMPONENT_UINT8, 16};
    repixel_buffer_requirements result{};
    CHECK(repixel_compute_buffer_requirements(&layout, &result) == REPIXEL_STATUS_OK);
    CHECK(result.row_bytes == 9);
    CHECK(result.row_stride_bytes == 16);
    CHECK(result.minimum_capacity_bytes == 41);
    unsigned char image[41]{};
    CHECK(repixel_validate_image_buffer(&layout, image, sizeof(image)) == REPIXEL_STATUS_OK);
    CHECK(repixel_validate_image_buffer(&layout, image, 40) == REPIXEL_STATUS_INSUFFICIENT_CAPACITY);
    CHECK(repixel_validate_image_buffer(&layout, nullptr, 41) == REPIXEL_STATUS_INVALID_ARGUMENT);
    CHECK(repixel_validate_image_buffer(nullptr, image, 41) == REPIXEL_STATUS_INVALID_ARGUMENT);
    CHECK(repixel_compute_buffer_requirements(nullptr, &result) == REPIXEL_STATUS_INVALID_ARGUMENT);
    CHECK(repixel_compute_buffer_requirements(&layout, nullptr) == REPIXEL_STATUS_INVALID_ARGUMENT);

    layout.row_stride_bytes = 0;
    CHECK(repixel_compute_buffer_requirements(&layout, &result) == REPIXEL_STATUS_OK);
    CHECK(result.row_stride_bytes == 9);
    CHECK(result.minimum_capacity_bytes == 27);

    const repixel_image_layout invalid[] = {
        {0, 1, 1, REPIXEL_COMPONENT_UINT8, 0},
        {1, 0, 1, REPIXEL_COMPONENT_UINT8, 0},
        {1, 1, 0, REPIXEL_COMPONENT_UINT8, 0},
        {1, 1, 5, REPIXEL_COMPONENT_UINT8, 0},
        {2, 1, 1, REPIXEL_COMPONENT_UINT8, 1},
        {1, 2, 1, REPIXEL_COMPONENT_FLOAT32, 5},
    };
    for (const auto& bad : invalid) {
        result = {11, 22, 33};
        CHECK(repixel_compute_buffer_requirements(&bad, &result) == REPIXEL_STATUS_INVALID_ARGUMENT);
        CHECK(result.row_bytes == 11 && result.row_stride_bytes == 22 &&
              result.minimum_capacity_bytes == 33);
    }
    layout.component_type = 999;
    CHECK(repixel_compute_buffer_requirements(&layout, &result) == REPIXEL_STATUS_UNSUPPORTED_FORMAT);
}

void test_float_alignment() {
    const repixel_image_layout layout{2, 2, 1, REPIXEL_COMPONENT_FLOAT32, 0};
    float pixels[4]{};
    CHECK(repixel_validate_image_buffer(&layout, pixels, sizeof(pixels)) == REPIXEL_STATUS_OK);
    alignas(float) unsigned char storage[32]{};
    CHECK(repixel_validate_image_buffer(&layout, storage + 1, 16) == REPIXEL_STATUS_INVALID_ARGUMENT);
}

void test_overflow_boundaries() {
    const size_t maximum = std::numeric_limits<size_t>::max();
    const repixel_image_layout overflowing[] = {
        {maximum, 1, 2, REPIXEL_COMPONENT_UINT8, 0},
        {maximum / 2, 1, 1, REPIXEL_COMPONENT_FLOAT32, 0},
        {1, maximum, 1, REPIXEL_COMPONENT_UINT8, 2},
        {1, 2, 1, REPIXEL_COMPONENT_UINT8, maximum},
    };
    repixel_buffer_requirements result{};
    for (const auto& bad : overflowing) {
        CHECK(repixel_compute_buffer_requirements(&bad, &result) == REPIXEL_STATUS_SIZE_OVERFLOW);
    }
    repixel_image_layout boundary{1, 2, 1, REPIXEL_COMPONENT_UINT8, maximum - 1};
    CHECK(repixel_compute_buffer_requirements(&boundary, &result) == REPIXEL_STATUS_OK);
    CHECK(result.minimum_capacity_bytes == maximum);
    boundary.height = 1;
    boundary.row_stride_bytes = maximum;
    CHECK(repixel_compute_buffer_requirements(&boundary, &result) == REPIXEL_STATUS_OK);
    CHECK(result.minimum_capacity_bytes == 1);
}

void test_capabilities() {
    const auto capabilities = repixel_get_capabilities();
    CHECK(capabilities.abi_version == REPIXEL_ABI_VERSION);
    CHECK(capabilities.cpu_buffer_validation == 1);
    CHECK(capabilities.neural_inference == 0);
    CHECK(capabilities.vulkan_compute == 0);
    CHECK(std::strlen(repixel_get_version()) > 0);
}
}  // namespace

int main() {
    test_layouts();
    test_float_alignment();
    test_overflow_boundaries();
    test_capabilities();
    std::cout << checks << " contract checks; " << failures << " failures\n";
    return failures == 0 ? 0 : 1;
}
