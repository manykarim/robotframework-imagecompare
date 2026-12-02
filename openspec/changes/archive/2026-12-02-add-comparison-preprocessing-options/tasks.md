# Tasks

## 1. Candidate resizing

- [x] 1.1 Add `resize_candidate: bool = False` to `compare_images`; when sizes differ, resize the candidate with `INTER_AREA` to the reference size before resolving masks, and log both original sizes. Verify with unit tests in `utest/test_preprocessing.py`: a 2× downscaled copy compares at reference size, equal sizes are not resized, and without the flag the dimension message is unchanged.
- [x] 1.2 Verify masks resolve against the reference size after a resize: a unit test with a `top` area mask on a resized candidate masks the same reference-space rows.

## 2. Blur

- [x] 2.1 Add `blur: bool = False`; blur both grayscale images (`k = max(3, width/30)` rounded up to odd, σ = 1.5) only for the SSIM computation. Verify with a unit test: a photo plus seeded ±3 noise has a lower score with `blur=True`, and there is a `threshold` between the two scores at which the blurred run passes and the unblurred run fails (measured on Beach_left.jpg: 0.0312 unblurred, 0.0018 blurred; use `threshold=0.005`, at which the real Beach and Farm L/R changes still fail with blur).
- [x] 2.2 Verify the colour check and pixel budgets ignore `blur`: a unit test where red/green still fails with `blur=True`.

## 3. Block-based SSIM

- [x] 3.1 Add a block-score helper that returns the worst `1 − mean(block)` over the SSIM map in `block_size` steps, keeping the sign. Verify with unit tests on hand-built SSIM maps: uniform 1.0 → 0.0, one block at −0.5 → 1.5, ragged edge blocks included.
- [x] 3.2 Add `block_based_ssim: bool = False` and `block_size: int = 32` (≥ 1, otherwise `ValueError` naming `block_size`); run the block check after a passing global check and log the worst block score with the block size. Verify with unit tests: the generated A4 "CHANGED" pair (global score 0.00102 on OpenCV 5.1, 0.00114 on 4.14, because `cv2.putText` renders differently; worst 32 px block 0.75–0.80) passes at `threshold=0.002` without blocks and fails with them, without asserting the exact global score; `block_size=0` is rejected.
- [x] 3.3 Verify anti-correlation: generate a seeded random-noise image (not a photo: an inverted photo block measured mean SSIM +0.448) with one grid-aligned 32×32 block inverted; it fails with `block_based_ssim=True` and `threshold=0.5`. Expected block score ≈ 1.835 (mean SSIM −0.835) and global score ≈ 0.034; record the measured values in the test docstring. (Measured on the test fixture, seed 5, block at x 96-128, y 64-96: block score 1.824, global 0.033, on OpenCV 5.1.)

## 4. Acceptance tests and documentation

- [x] 4.1 Add Robot acceptance tests in `atest/` for `resize_candidate` (downscaled screenshot passes with a suitable threshold) and `block_based_ssim` (local change caught at `threshold > 0`). Verify with `robot atest/`, and confirm `atest/Compare.robot` still passes.
- [x] 4.2 Document the four arguments in the `Compare Images` docstring: pipeline position, the blur scope, that block scores reuse the SSIM map (and differ slightly from DocTest), and the advice to pair `block_based_ssim` with `threshold > 0` and that block scores need a larger threshold than the global score (JPEG q95 noise: 0.0003 globally, 0.0035 in the worst 32 px block). Regenerate the docs via `tasks.py`; verify the generated keyword docs show them.
- [x] 4.3 Add a changelog entry. Verify it appears in the 0.4.0 section.
