#ifndef REPIXEL_REPIXEL_H
#define REPIXEL_REPIXEL_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define REPIXEL_ABI_VERSION 1u

typedef enum repixel_status {
    REPIXEL_STATUS_OK = 0,
    REPIXEL_STATUS_INVALID_ARGUMENT = 1,
    REPIXEL_STATUS_UNSUPPORTED_FORMAT = 2,
    REPIXEL_STATUS_SIZE_OVERFLOW = 3,
    REPIXEL_STATUS_INSUFFICIENT_CAPACITY = 4
} repixel_status;

typedef enum repixel_component_type {
    REPIXEL_COMPONENT_UINT8 = 1,
    REPIXEL_COMPONENT_FLOAT32 = 2
} repixel_component_type;

/* Interleaved, positive-size, top-to-bottom image. Channels must be 1 through 4.
 * A zero row stride requests tightly packed rows. Strides count bytes and must
 * be a multiple of the component size. Negative strides are not representable.
 */
typedef struct repixel_image_layout {
    size_t width;
    size_t height;
    uint32_t channels;
    /* A repixel_component_type value; other integers are rejected safely. */
    uint32_t component_type;
    size_t row_stride_bytes;
} repixel_image_layout;

typedef struct repixel_buffer_requirements {
    size_t row_bytes;
    size_t row_stride_bytes;
    /* No padding is required after the last row. */
    size_t minimum_capacity_bytes;
} repixel_buffer_requirements;

typedef struct repixel_capabilities {
    uint32_t abi_version;
    uint32_t cpu_buffer_validation;
    uint32_t neural_inference;
    uint32_t vulkan_compute;
} repixel_capabilities;

/* These functions are thread-safe, allocate no memory, and never access pixels.
 * A successful validation cannot establish pointer lifetime or real allocation
 * size: the caller remains responsible for truthful capacity and valid storage.
 */
const char* repixel_get_version(void);
repixel_capabilities repixel_get_capabilities(void);

/* On failure, a non-null output is left unchanged. */
repixel_status repixel_compute_buffer_requirements(
    const repixel_image_layout* layout, repixel_buffer_requirements* output);

/* Float32 data must be aligned to alignof(float); UINT8 has no alignment rule.
 * data must be non-null. No memory is read or written through data.
 */
repixel_status repixel_validate_image_buffer(
    const repixel_image_layout* layout, const void* data, size_t capacity_bytes);

#ifdef __cplusplus
}
#endif

#endif
