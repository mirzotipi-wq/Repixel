#include "repixel/repixel.h"

int main(void) {
    const repixel_capabilities capabilities = repixel_get_capabilities();
    const repixel_image_layout layout = {2, 2, 4, REPIXEL_COMPONENT_UINT8, 0};
    repixel_buffer_requirements requirements = {0, 0, 0};
    unsigned char pixels[16] = {0};
    if (capabilities.abi_version != REPIXEL_ABI_VERSION ||
        !capabilities.cpu_buffer_validation || capabilities.neural_inference ||
        capabilities.vulkan_compute || repixel_get_version() == NULL) {
        return 1;
    }
    if (repixel_compute_buffer_requirements(&layout, &requirements) != REPIXEL_STATUS_OK ||
        requirements.minimum_capacity_bytes != sizeof(pixels)) {
        return 2;
    }
    return repixel_validate_image_buffer(&layout, pixels, sizeof(pixels)) == REPIXEL_STATUS_OK ? 0 : 3;
}
