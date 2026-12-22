#!/usr/bin/env bash
set -eu
# Training writes checkpoints, CUDA cache and logs to the external work volume.
# Copy train.py and tiles.npz into JOB before invoking this script.
: "${JOB:=/Volumes/GujiOCR-Work/kxzd-ocr-dataset/tmp/kxzd-v5-train}"
: "${PYTHON:=python3}"
mkdir -p "$JOB/cache" "$JOB/cuda"
export TMPDIR="$JOB" TMP="$JOB" TEMP="$JOB" XDG_CACHE_HOME="$JOB/cache" CUDA_CACHE_PATH="$JOB/cuda"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
cd "$JOB"
test -f train.py
test -f tiles.npz
CUDA_VISIBLE_DEVICES=0 "$PYTHON" -u train.py 17 > run17.log 2>&1 &
a=$!
CUDA_VISIBLE_DEVICES=1 "$PYTHON" -u train.py 29 > run29.log 2>&1 &
b=$!
wait "$a"
wait "$b"
