#!/usr/bin/env bash
# Remote pod setup script for SANA-WM inference.
# This is uploaded and executed on the RunPod pod by EnvironmentManager.
# It can also be run manually: ssh root@<pod> 'bash -s' < scripts/remote_setup.sh

set -euo pipefail

echo "=== SANA-WM Remote Setup ==="
echo "Host: $(hostname)"
echo "GPU:  $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo 'N/A')"
echo "CUDA: $(nvcc --version 2>/dev/null | grep release || echo 'N/A')"

# System packages
apt-get update -qq
apt-get install -y -qq git git-lfs ffmpeg libgl1-mesa-glx libglib2.0-0

# Python packages
pip install -q \
    accelerate \
    "diffusers>=0.32.0" \
    "transformers>=4.44.0" \
    sentencepiece \
    protobuf \
    safetensors \
    huggingface_hub \
    einops \
    omegaconf \
    decord \
    "imageio[ffmpeg]" \
    av

# Clone SANA if not present
SANA_DIR="/workspace/Sana"
if [ ! -d "$SANA_DIR" ]; then
    echo "Cloning SANA repository …"
    git clone --depth 1 https://github.com/NVlabs/Sana.git "$SANA_DIR"
fi

# Install SANA requirements if present
if [ -f "$SANA_DIR/requirements.txt" ]; then
    pip install -q -r "$SANA_DIR/requirements.txt"
fi

# Create output directory
mkdir -p /workspace/outputs

echo "=== Remote setup complete ==="
nvidia-smi
