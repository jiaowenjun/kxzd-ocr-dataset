#!/usr/bin/env bash
set -eu
export TMPDIR="$PWD" TMP="$PWD" TEMP="$PWD" XDG_CACHE_HOME="$PWD/cache" CUDA_CACHE_PATH="$PWD/cuda" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
: "${PYTHON:=python3}"
CUDA_VISIBLE_DEVICES=0 "$PYTHON" -u train.py 17 > run17.log 2>&1 &
a=$!
CUDA_VISIBLE_DEVICES=1 "$PYTHON" -u train.py 29 > run29.log 2>&1 &
b=$!
wait "$a"
wait "$b"
