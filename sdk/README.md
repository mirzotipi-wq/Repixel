# Native buffer contract (ABI 1)

`include/repixel/repixel.h` is a C-compatible public interface implemented in
C++17. The initial native library checks CPU image layouts and buffer capacity.
It performs no resampling, neural inference, GPU detection, or Vulkan dispatch.
`repixel_get_capabilities()` explicitly reports the latter two capabilities as
unavailable. A capability value describes this implementation, not the hardware.

Images contain 1–4 interleaved channels, with unsigned eight-bit or four-byte
floating-point components. Width and height must be positive. A zero stride
means packed rows. An explicit stride must cover a row and be divisible by the
component size. Float32 storage must be aligned for `float`.

`repixel_compute_buffer_requirements()` computes
`row_bytes = width * channels * component_bytes` and
`minimum_capacity_bytes = (height - 1) * row_stride_bytes + row_bytes` with
overflow checks before every multiplication and addition. The last row does not
require trailing padding. Output is unchanged on error.
`repixel_validate_image_buffer()` also checks non-null storage, alignment and
the caller's declared capacity; it never dereferences the storage pointer.
The caller owns the memory and must guarantee its allocation size and lifetime.
Validation does not check pixel values, range, NaNs, colour space, or exposure.

Build and test on Linux:

```sh
cmake -S . -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --parallel 2
ctest --test-dir build/native --output-on-failure
cmake --install build/native --prefix build/install
```

The build produces `librepixel_runtime.a`. Consumers can configure with the
installation prefix in `CMAKE_PREFIX_PATH`, use `find_package(RePixel CONFIG
REQUIRED)`, and link `RePixel::runtime`. C callers need the C++ linker/runtime
when linking manually. Header structs use native `size_t`; this is an in-process
ABI, not a serialized interchange format. ABI 1 remains experimental: extensions
must preserve current field layouts or explicitly increment the ABI version.
