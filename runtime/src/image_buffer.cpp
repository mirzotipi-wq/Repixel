#include "repixel/repixel.h"

#include <cstdint>
#include <limits>

namespace {

bool checked_multiply(size_t left, size_t right, size_t& output) {
    if (right != 0 && left > std::numeric_limits<size_t>::max() / right) {
        return false;
    }
    output = left * right;
    return true;
}

}  // namespace

extern "C" {

const char* repixel_get_version(void) {
    return REPIXEL_VERSION;
}

repixel_capabilities repixel_get_capabilities(void) {
    return {REPIXEL_ABI_VERSION, 1u, 0u, 0u};
}

repixel_status repixel_compute_buffer_requirements(
    const repixel_image_layout* layout, repixel_buffer_requirements* output) {
    static_assert(sizeof(float) == 4, "Float32 requires a four-byte float");
    if (layout == nullptr || output == nullptr || layout->width == 0 ||
        layout->height == 0 || layout->channels == 0 || layout->channels > 4) {
        return REPIXEL_STATUS_INVALID_ARGUMENT;
    }

    size_t component_bytes = 0;
    switch (layout->component_type) {
        case REPIXEL_COMPONENT_UINT8:
            component_bytes = 1;
            break;
        case REPIXEL_COMPONENT_FLOAT32:
            component_bytes = 4;
            break;
        default:
            return REPIXEL_STATUS_UNSUPPORTED_FORMAT;
    }

    size_t row_bytes = 0;
    if (!checked_multiply(layout->width, layout->channels, row_bytes) ||
        !checked_multiply(row_bytes, component_bytes, row_bytes)) {
        return REPIXEL_STATUS_SIZE_OVERFLOW;
    }
    const size_t stride = layout->row_stride_bytes == 0 ? row_bytes : layout->row_stride_bytes;
    if (stride < row_bytes || stride % component_bytes != 0) {
        return REPIXEL_STATUS_INVALID_ARGUMENT;
    }

    size_t preceding_rows = 0;
    if (!checked_multiply(layout->height - 1, stride, preceding_rows) ||
        preceding_rows > std::numeric_limits<size_t>::max() - row_bytes) {
        return REPIXEL_STATUS_SIZE_OVERFLOW;
    }
    *output = {row_bytes, stride, preceding_rows + row_bytes};
    return REPIXEL_STATUS_OK;
}

repixel_status repixel_validate_image_buffer(
    const repixel_image_layout* layout, const void* data, size_t capacity_bytes) {
    if (data == nullptr) {
        return REPIXEL_STATUS_INVALID_ARGUMENT;
    }
    repixel_buffer_requirements requirements{};
    const repixel_status result = repixel_compute_buffer_requirements(layout, &requirements);
    if (result != REPIXEL_STATUS_OK) {
        return result;
    }
    if (layout->component_type == REPIXEL_COMPONENT_FLOAT32 &&
        reinterpret_cast<std::uintptr_t>(data) % alignof(float) != 0) {
        return REPIXEL_STATUS_INVALID_ARGUMENT;
    }
    if (capacity_bytes < requirements.minimum_capacity_bytes) {
        return REPIXEL_STATUS_INSUFFICIENT_CAPACITY;
    }
    return REPIXEL_STATUS_OK;
}

}  // extern "C"
