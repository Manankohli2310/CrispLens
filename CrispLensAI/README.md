---
title: CrispLens
emoji: 🔍
colorFrom: red
colorTo: pink
sdk: gradio
python_version: "3.10"
app_file: app.py
pinned: false
---

# CrispLens AI Engine

GPU-backed image enhancement API for the independent CrispLens frontend.

## Models

- General photographs: RealESRGAN_x4plus
- Anime and digital artwork: RealESRGAN_x4plus_anime_6B

## Features

- 2x and 4x output scaling
- Balanced and quality processing modes
- Face pre-detection
- Optional face refinement
- Optional clarity boost
- PNG, JPG and WEBP output
- Tiled inference to reduce peak memory use

## Deployment

This Space uses the Gradio SDK and Hugging Face ZeroGPU. The separate
CrispLens frontend is hosted on GitHub Pages and calls the Gradio API.

## Important runtime limits

The enhancement handler requests up to 120 seconds of ZeroGPU runtime.
Very large images may exceed that limit. ZeroGPU also applies account-level
daily GPU quotas and queueing. Actual speed depends on image dimensions,
tile count, model, and current GPU availability.

## Model weights

Place these files in `weights/`:

- `RealESRGAN_x4plus.pth`
- `RealESRGAN_x4plus_anime_6B.pth`

Keep the upstream model licenses and notices with the project.
