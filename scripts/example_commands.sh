#!/usr/bin/env bash
# Example SANA-WM orchestration commands.
# Run these from the project root after activating the venv.

# ── Setup ──────────────────────────────────────────────────────────────────────

# 1. Set up local environment
#    bash setup.sh

# 2. Fill in .env with your RunPod connection details:
#    RUNPOD_HOST=<your-pod-ip>
#    RUNPOD_PORT=<your-ssh-port>

# ── Remote Environment Setup ──────────────────────────────────────────────────

# Set up remote pod (install packages, clone repo, configure HF)
python main.py setup --config config/examples/short_video_distilled.yaml

# Verify remote environment only
python main.py setup --config config/examples/short_video_distilled.yaml --verify-only

# ── Inference ─────────────────────────────────────────────────────────────────

# Run inference with distilled model (short 3s video)
python main.py infer --config config/examples/short_video_distilled.yaml

# Dry run — show command without executing
python main.py infer --config config/examples/short_video_distilled.yaml --dry-run

# Override prompt from CLI
python main.py infer --config config/examples/short_video_distilled.yaml \
    --prompt "A robot hand assembles a circuit board under magnification."

# Override seed
python main.py infer --config config/examples/short_video_distilled.yaml --seed 1234

# FP8 fast prototyping
python main.py infer --config config/examples/fp8_fast.yaml

# ── Output Sync ───────────────────────────────────────────────────────────────

# Sync outputs from remote to local
python main.py sync --config config/examples/short_video_distilled.yaml

# ── Batch Inference (future) ──────────────────────────────────────────────────

# Run batch from prompt collection
# python main.py batch --config config/examples/short_video_distilled.yaml \
#     --prompts robotics --count 5
