#!/usr/bin/env bash
# Reproduces every experiment of docs/proposal/solution-proposal.md.
# Needs: python3 with opencv-python-headless numpy scikit-image robotframework,
#        node + playwright (chromium) for the rendering experiments.
set -euo pipefail
cd "$(dirname "$0")"
REPO=../../..
OUT=out
python make_fixtures.py "$OUT"
node render_variants.js "$OUT"
python ssim_equivalence.py                 # E1 OpenCV SSIM == scikit-image SSIM
python tolerance_matrix.py "$OUT"          # E3 tolerance strategies vs real changes
python colour_guard.py "$OUT"              # E4 colour blind spot and guard
echo "== expected behaviour: current release"
python -m robot --outputdir "$OUT/legacy" --pythonpath "$REPO" --console dotted expected_behaviour.robot || true
echo "== expected behaviour: prototype"
python -m robot --outputdir "$OUT/prototype" --pythonpath ../prototype --console dotted expected_behaviour.robot
echo "== original acceptance tests on the prototype"
python -m robot --outputdir "$OUT/atest" --pythonpath ../prototype --console dotted "$REPO/atest"
python benchmark.py legacy "$REPO" "$OUT"
python benchmark.py prototype ../prototype "$OUT"
