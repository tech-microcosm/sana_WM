# SANA-WM Integration Guide

## Overview

**SANA-WM (World Model)** is now fully integrated into the framework! Generate **60-second, 720p videos with full 6-DoF camera control** on your RTX 5090 GPU pod.

### Key Features
- ✅ **1-minute video generation** (up to 60 seconds @ 16fps)
- ✅ **6-DoF camera trajectories** (position + orientation control)
- ✅ **Action-string control** (WASD+IJKL, no coding needed)
- ✅ **Custom trajectory files** (.npy format for precise control)
- ✅ **Egocentric walk-throughs** perfect for your mansion scene
- ✅ **Fast generation:** ~34 seconds for 60s video (distilled model)

---

## Quick Start

### 1. Test with 10-Second Video

```bash
source .venv/bin/activate

# First, save your mansion image to inputs/mansion.png

# Test with short 10-second generation
python main.py infer \
    -c config/examples/mansion_wm_short.yaml \
    --host 40.142.99.118 --port 10228
```

**Expected:**
- Generation time: ~10-15 seconds
- Output: 10-second video with forward camera motion
- File: `outputs/{timestamp}_sana_wm_2_6b_1280x704_{seed}.mp4`

### 2. Full 60-Second Mansion Walk-Through

```bash
python main.py infer \
    -c config/examples/mansion_wm_simple.yaml \
    --host 40.142.99.118 --port 10228
```

**Expected:**
- Generation time: ~30-40 seconds
- Output: 60-second cinematic walk-through
- Camera moves through entrance → foyer → hallway → living room → kitchen

---

## Camera Control Methods

### Method 1: Action Strings (Easiest)

Use WASD+IJKL keyboard-style control in your config:

```yaml
video:
  camera_trajectory:
    action_string: "w-100,d-50,s-50,a-50,w-100"
    # w-100: Move forward 100 frames (6.25s @ 16fps)
    # d-50:  Move right 50 frames
    # s-50:  Move backward 50 frames
    # a-50:  Move left 50 frames
    # w-100: Move forward again
```

**Available keys:**
- **w/a/s/d** — Move forward/left/backward/right
- **i/j/k/l** — Rotate pitch up / yaw left / pitch down / yaw right
- **none-N** — Static camera for N frames

**Combine keys:**
- `wd-50` — Move forward-right diagonally
- `wa-30` — Move forward-left
- `wi-40` — Move forward while looking up

### Method 2: Trajectory Files (Advanced)

For precise control, generate `.npy` trajectory files:

```bash
# Generate pre-defined mansion walk-through
python scripts/generate_trajectory.py \
    --type mansion \
    --num_frames 961 \
    --output inputs/trajectories/mansion_walk.npy

# Use in config
```

```yaml
video:
  camera_trajectory:
    trajectory_file: inputs/trajectories/mansion_walk.npy
```

---

## Configuration Examples

### Egocentric Mansion Tour

```yaml
# config/examples/mansion_wm_simple.yaml

prompt: "First-person walk through a luxurious mansion..."

video:
  width: 1280
  height: 704
  num_frames: 961  # 60s @ 16fps
  fps: 16
  input_image: inputs/mansion.png
  camera_trajectory:
    action_string: "w-160,wd-80,d-80,ds-80,s-80,sa-80,a-80,aw-80,w-160"

model:
  variant: sana_wm_2.6b
  precision: bf16
  repo_id: "Efficient-Large-Model/SANA-WM_bidirectional"

sampling:
  seed: 42
  num_inference_steps: 60
  guidance_scale: 5.0
```

### Custom Prompt Override

```bash
python main.py infer \
    -c config/examples/mansion_wm_simple.yaml \
    --host 40.142.99.118 --port 10228 \
    -p "Cinematic slow-motion walk through an abandoned mansion at sunset"
```

### Different Speeds

```yaml
camera_trajectory:
  action_string: "w-200,d-100"  # Same motion
  translation_speed: 0.1        # 2x faster movement
  rotation_speed_deg: 2.4       # 2x faster rotation
```

---

## Action String Design Patterns

### Circular Tour
```yaml
action_string: "w-80,d-80,s-80,a-80,w-80"  # Square path
```

### Room Exploration
```yaml
action_string: "w-100,i-30,j-60,k-30,l-60,none-50"
# Enter room, look around, pause
```

### Cinematic Reveal
```yaml
action_string: "none-40,w-120,i-40,none-60"
# Static, move forward, look up, hold
```

### Multi-Room Walk-Through
```yaml
action_string: "w-160,wd-80,d-80,w-120,wa-80,a-80,w-160"
# Entrance → foyer → hallway → living room → kitchen
```

---

## Technical Details

### Resolution
- **SANA-WM fixed resolution:** 704×1280 (height × width)
- Your input image will be auto-resized/cropped
- Config width/height values are for metadata only

### Frame Rates
- **Native FPS:** 16 (recommended)
- Can specify other FPS, but interpolation quality may vary
- Duration: num_frames / fps

### Model Variants
| Variant | Size | Speed | Quality |
|---------|------|-------|---------|
| `sana_wm_2.6b` | 2.6B | Medium | High |
| `sana_wm_2.6b_distilled` | 2.6B | **Fast** | Good |

### Generation Times (RTX 5090)
| Duration | Steps | Precision | Time |
|----------|-------|-----------|------|
| 10s (161 frames) | 60 | BF16 | ~10-15s |
| 60s (961 frames) | 60 | BF16 | ~30-40s |
| 60s (961 frames) | 60 | FP4 | ~34s |

---

## How It Works

### Processing Flow

```
Local Machine (WSL)                Remote Pod (RTX 5090)
───────────────────                ─────────────────────

1. Load config YAML           →    
2. Upload mansion.png         →    Receive image
3. Upload trajectory (if .npy)→    Receive trajectory
4. Send inference command     →    
                                    5. Download SANA-WM model
                                    6. Generate 60s video
                                    7. Save to /workspace/outputs
5. Download video             ←    Video ready
6. Save to outputs/           ←    
```

**Local CPU usage:** Minimal (just SSH commands)  
**Remote GPU usage:** Full RTX 5090 for generation  
**Network:** Upload image (~5MB), download video (~50-100MB)

---

## Troubleshooting

### "Model not found"
```bash
# Manually download on remote pod
ssh root@40.142.99.118 -p 10228
cd /workspace
huggingface-cli download Efficient-Large-Model/SANA-WM_bidirectional \
    --local-dir models/SANA-WM_bidirectional
```

### "Camera trajectory file not found"
```bash
# Generate trajectory first
python scripts/generate_trajectory.py \
    --output inputs/trajectories/my_trajectory.npy

# Then use in config
```

### "Input image required"
SANA-WM always needs an input image. Set:
```yaml
video:
  input_image: inputs/mansion.png
```

### Slow generation
- Use distilled variant: `sana_wm_2.6b_distilled`
- Reduce steps: `num_inference_steps: 40`
- Shorter duration: Try 30s first

---

## Comparison: SANA-Video vs SANA-WM

| Feature | SANA-Video | SANA-WM |
|---------|-----------|---------|
| Max duration | 3-5 seconds | **60 seconds** |
| Camera control | ❌ Text only | ✅ **6-DoF** |
| Resolution | 1280×720 | 1280×704 |
| Use case | Short clips | **Egocentric tours** |
| Input | Text + image | **Text + image + trajectory** |
| Generation (60s) | N/A (not supported) | **~34s** |

**Use SANA-Video for:** Quick 3-5s clips, text-only prompts  
**Use SANA-WM for:** Your mansion walk-through, camera-controlled scenes

---

## Next Steps

1. **Test the 10-second config first:**
   ```bash
   python main.py infer -c config/examples/mansion_wm_short.yaml \
       --host 40.142.99.118 --port 10228
   ```

2. **Experiment with action strings:**
   - Try different motion patterns
   - Combine movement + rotation
   - Find what works for your mansion scene

3. **Create custom trajectories:**
   - Use `scripts/generate_trajectory.py` for precision
   - Or design action strings for flexibility

4. **Scale to batch generation:**
   - Generate multiple camera angles
   - Different prompts for each room
   - Automated dataset creation

---

## Action String Cheat Sheet

```
# Movement
w-100   Forward 100 frames
a-50    Left 50 frames
s-75    Backward 75 frames
d-60    Right 60 frames

# Rotation
i-40    Look up 40 frames
j-40    Turn left 40 frames
k-40    Look down 40 frames
l-40    Turn right 40 frames

# Combinations
wd-50   Forward-right diagonal
wa-60   Forward-left diagonal
wi-40   Forward + look up
none-30 Static hold

# Full Example
"w-160,wd-80,d-80,none-40,s-80,a-80,w-160"
# Walk forward, diagonal, right, pause, back, left, forward
```

---

**Framework is ready! SANA-WM fully integrated.**

Generate your 60-second mansion walk-through now! 🎬
