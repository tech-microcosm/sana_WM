# SANA-WM Quick Start Guide

## Your RunPod Pod
- **Host:** 40.142.99.118:10228
- **GPU:** NVIDIA GeForce RTX 5090 (32GB VRAM)
- **Status:** ✅ Ready for inference

## Setup Complete
The remote environment has been configured with:
- Python 3.12.3 + PyTorch 2.8.0 (CUDA 12.8)
- All required packages (diffusers, transformers, accelerate, etc.)
- SANA repository cloned at `/workspace/Sana`

---

## Quick Commands

### 1. Text-to-Video (3 sec, distilled model)

```bash
source .venv/bin/activate

# Default config
python main.py infer \
  -c config/examples/short_video_distilled.yaml \
  --host 40.142.99.118 --port 10228

# Custom prompt
python main.py infer \
  -c config/examples/short_video_distilled.yaml \
  --host 40.142.99.118 --port 10228 \
  -p "A robotic arm assembles circuit boards in a factory."

# Custom seed for reproducibility
python main.py infer \
  -c config/examples/short_video_distilled.yaml \
  --host 40.142.99.118 --port 10228 \
  --seed 12345
```

### 2. Image-to-Video (Animate the Mansion)

First, save your uploaded mansion image to `inputs/mansion.png`, then:

```bash
python main.py infer \
  -c config/examples/image_to_video.yaml \
  --host 40.142.99.118 --port 10228
```

Or override the input image from CLI:

```bash
python main.py infer \
  -c config/examples/short_video_distilled.yaml \
  --host 40.142.99.118 --port 10228 \
  -i inputs/mansion.png \
  -p "Cinematic camera dolly through the grand mansion entrance."
```

### 3. FP8 Fast Prototyping

```bash
python main.py infer \
  -c config/examples/fp8_fast.yaml \
  --host 40.142.99.118 --port 10228 \
  -p "A drone flyover of a futuristic city at night."
```

### 4. Dry Run (Preview Command)

```bash
python main.py infer \
  -c config/examples/short_video_distilled.yaml \
  --host 40.142.99.118 --port 10228 \
  --dry-run
```

### 5. Sync Outputs Only

```bash
python main.py sync \
  -c config/examples/short_video_distilled.yaml \
  --host 40.142.99.118 --port 10228
```

### 6. Check GPU Status

```bash
python main.py gpu-check \
  -c config/examples/short_video_distilled.yaml \
  --host 40.142.99.118 --port 10228
```

---

## Output Location

Generated videos are automatically synced to:
```
outputs/
```

Filename format:
```
{timestamp}_{variant}_{width}x{height}_{seed}.mp4
```

Example: `20260522_180030_sana_video_1_6b_distilled_1280x720_42.mp4`

---

## Configuration Tips

### Create Custom Configs

Copy and modify the examples in `config/examples/`:
- `short_video_distilled.yaml` — Fast 3-5 sec generation
- `long_video.yaml` — Extended 60 sec (high VRAM)
- `fp8_fast.yaml` — Ultra-fast FP8 mode
- `image_to_video.yaml` — Animate static images

### Key YAML Fields

```yaml
prompt: "Your text prompt here"

video:
  width: 1280
  height: 720
  duration_seconds: 3.0  # or num_frames: 72
  fps: 24
  input_image: inputs/your_image.png  # optional
  image_conditioning_strength: 0.8

model:
  variant: sana_video_1.6b_distilled
  precision: bf16  # or fp16, fp8
  backend: sana_native

sampling:
  seed: 42
  num_inference_steps: 20
  guidance_scale: 4.5
```

---

## Troubleshooting

**Q: Connection timeout?**
- Verify pod is running on RunPod dashboard
- Check SSH port hasn't changed

**Q: Out of memory?**
- Use distilled model variants
- Reduce resolution (e.g., 1024x576)
- Use FP8 precision

**Q: Slow generation?**
- Distilled models: ~20 steps
- Full models: ~50 steps
- FP8 mode is fastest

---

## Next Steps

1. **Save your mansion image** to `inputs/mansion.png`
2. **Run your first test:**
   ```bash
   python main.py infer -c config/examples/short_video_distilled.yaml \
       --host 40.142.99.118 --port 10228 --dry-run
   ```
3. **Remove `--dry-run`** to generate video
4. **Check outputs/** for the result

Happy generating! 🎬
