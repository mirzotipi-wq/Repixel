# Optional motion fallback (A053)

The engine-vector path is preferred. `repixel.temporal.optical_flow.resolve_motion`
uses supplied backward, jitter-free normalized UV without modifying its convention.
Invalid vectors, false validity and low confidence produce rejected pixels. They
do not trigger an implicit switch to estimated flow. Reprojection still checks
coordinates, support, history validity, depth and surface identity.

Without engine vectors, estimation is disabled by default. Explicitly pass
`allow_estimation=True` and a previous image to use the original RePixel global
translation estimator. The implementation is covered by this repository's
[Apache-2.0 license](../LICENSE), uses NumPy, acquires no assets, and has no network
or model-loading path. There are no third-party weights whose license needs to be
inferred. An absent previous frame, disabled estimator, insufficient search support
or exceeded work budget returns `status="unavailable"`, zero confidence and false
validity. An executed estimator can also reject every pixel while remaining
`status="available"`; that records an observed estimation failure.

## Numerical contract

Images are equal-size FP32 `[3,H,W]` linear SDR RGB, finite and within `[0,1]`.
The search fits one translation to the full image. Its displacement is the observed
**current-to-previous** endpoint difference in raw sample pixels. With current and
previous sample offsets `Jc` and `Jp`, the adapter computes:

```text
backward_uv = (observed_backward_pixels - Jc + Jp) / [W,H]
```

This is the convention specified in [the accepted flow research](flow_antialiasing.md).
It removes the observed jitter exactly once. Forward flow is estimated by a second
search with reversed images; it is not inferred by negating an arbitrary dense field.
The bidirectional residual of these two global translations must be at most one
search step. Global translation is a limited motion model, so this test cannot prove
visibility or general dense correspondence.

Every candidate uses the same interior pixels, cropped by the maximum displacement.
This prevents a candidate from winning merely by reducing its evaluation overlap.
The exhaustive grid uses steps of 1, 0.5 or 0.25 pixels. Maximum displacement is
bounded to 1–8 pixels, each image to 1,048,576 pixels, and both directions together
to 16,000,000 pixel-candidate evaluations. A smaller caller budget is supported.
This is a small-input CPU diagnostic, with no real-time performance claim.

Confidence combines the best/second-best fit margin, per-pixel photometric error,
and local spatial texture. Uniform and tied periodic patterns are rejected.
Defaults are a 0.5-pixel grid, a 2-pixel search radius, mean squared error at most
0.01, local texture variance scale 0.00001 and confidence threshold 0.2. These are
explicit experimental settings, not calibrated probabilities or universal thresholds.
All positive-weight raw sampling taps must fit inside the image; invalid endpoint
pixels return finite zero vectors and zero confidence with false validity.

## Verified scope and limitations

`tests/test_optical_flow.py` uses independently generated scalar bilinear fixtures.
It measures endpoint error for known integer and subpixel translations, checks the
jitter conversion, and exercises ambiguity, brightness changes, independent input
images, invalid engine vectors, masks, malformed data and exhausted work budgets.
The source-bound assignment report records actual commands and numerical results.

This estimator does not solve independent object motion, nonrigid motion, changes
of scale, rotation, occlusion or photometrically complex rendered scenes. A confident
global estimate can still be wrong on an individual object. Downstream history
rejection is mandatory, and representative flow quality remains unestablished.
The implementation supplies no learned estimator, no implicit external plugin,
no learned weights and no production-quality flow claim.
