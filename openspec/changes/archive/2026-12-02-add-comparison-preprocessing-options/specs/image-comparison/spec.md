# Spec Delta

## Purpose

Defines how `Compare Images` decides whether a reference image and a candidate image match, including which kinds of visual change it detects and which tolerances users can apply.

## ADDED Requirements

### Requirement: Candidate resizing
With `resize_candidate=True`, when the candidate's dimensions differ from the reference's, `Compare Images` SHALL scale the candidate to the reference's dimensions before applying masks and comparing, and SHALL log both original sizes. Without it, the dimension-mismatch failure SHALL be unchanged.

#### Scenario: Downscaled screenshot passes after resize
- **WHEN** the reference is a 900×600 screenshot and the candidate is the same content captured at 450×300, compared with `resize_candidate=True` and a `threshold` that tolerates the scaling blur
- **THEN** the candidate is compared at 900×600, and the log names both original sizes

#### Scenario: Default keeps the dimension failure
- **WHEN** images of different dimensions are compared without `resize_candidate`
- **THEN** `Compare Images` fails with the message starting `The compared images have different dimensions`

#### Scenario: Equal sizes are not resized
- **WHEN** images of equal dimensions are compared with `resize_candidate=True`
- **THEN** the candidate is compared unscaled, and no resize is logged

### Requirement: Blur before scoring
With `blur=True`, `Compare Images` SHALL smooth both grayscale images with the same Gaussian blur before computing the SSIM score, so fine-grained noise contributes less to the score.

#### Scenario: Sensor noise is reduced by blur
- **WHEN** a photo is compared with a copy that has ±3 levels of random noise, using a `threshold` between the blurred and unblurred scores
- **THEN** the comparison passes with `blur=True` and fails without it

### Requirement: Block-based SSIM check
With `block_based_ssim=True`, `Compare Images` SHALL split the SSIM map into square blocks of `block_size` pixels (default 32; edge blocks may be smaller) and fail when any block's score (1 − mean SSIM over the block) exceeds `threshold`, even if the global score is within it.

#### Scenario: Local change hidden in the global score is caught
- **WHEN** an A4 page at 200 dpi differs only by one added word, compared with `threshold=0.002`
- **THEN** `Compare Images` passes without `block_based_ssim` and fails with `block_based_ssim=True`

#### Scenario: Block size is configurable
- **WHEN** `block_based_ssim=True` and `block_size=64` are given
- **THEN** blocks of 64×64 pixels are evaluated, and the worst block score and block size are logged

#### Scenario: Invalid block size is rejected
- **WHEN** `block_based_ssim=True` and `block_size=0` are given
- **THEN** `Compare Images` fails with an error naming `block_size`

### Requirement: Anti-correlated blocks fail
Block scores SHALL keep the sign of SSIM: a block whose mean SSIM is negative SHALL score above 1 and fail for any valid `threshold`.

#### Scenario: Inverted block fails
- **WHEN** the candidate equals the reference except that one 32×32 block of fine detail is colour-inverted, compared with `block_based_ssim=True` and `threshold=0.5`
- **THEN** `Compare Images` fails with `The compared images are different.`
