# Upgrading to SANA-WM for 1-Minute Camera-Controlled Generation

## Current Setup: SANA-Video
- ✅ Text-to-video (3-5 sec)
- ✅ Image-to-video (3-5 sec)
- ❌ No camera trajectory control
- ❌ Limited to short clips

## Target: SANA-WM (World Model)
- ✅ 1-minute generation
- ✅ 6-DoF camera trajectory control
- ✅ Egocentric walk-throughs
- ✅ Scene persistence

---

## Required Changes

### 1. Model Weights

**Current models:**
```
Efficient-Large-Model/Sana_1600M_1024px_BF16_diffusers  # SANA-Video
```

**Need to download:**
```
NVlabs/SANA-WM-2.6B  # World model variant
```

Check if available on HuggingFace or GitHub releases:
- https://github.com/NVlabs/Sana/releases
- https://huggingface.co/NVlabs

### 2. Camera Trajectory Input

Add camera trajectory specification to config schema:

```python
# config/schema.py - Add to VideoConfig

class CameraTrajectory(BaseModel):
    """6-DoF camera trajectory for world model."""
    positions: list[tuple[float, float, float]]  # [(x,y,z), ...] in meters
    orientations: list[tuple[float, float, float, float]]  # quaternions (w,x,y,z)
    timestamps: list[float]  # Time in seconds for each pose
    
    # Or simplified:
    trajectory_file: Optional[str] = None  # Path to .json trajectory file

class VideoConfig(BaseModel):
    # ... existing fields ...
    camera_trajectory: Optional[CameraTrajectory] = None
    use_world_model: bool = False  # Enable SANA-WM mode
```

### 3. Trajectory Generation Tools

You'll need to generate camera trajectories. Options:

#### A. Manual Trajectory Definition
```python
# scripts/generate_trajectory.py
def create_mansion_walkthrough():
    """Generate egocentric mansion walk-through trajectory."""
    trajectory = {
        "positions": [
            (0, 1.6, 0),      # Start: entrance, eye height
            (2, 1.6, 0),      # Move forward 2m
            (4, 1.6, 0),      # Continue forward
            (4, 1.6, -2),     # Turn right, enter hallway
            (6, 1.6, -2),     # Walk down hallway
            (6, 1.6, -4),     # Turn into kitchen
            # ... continue for 60 seconds worth of poses
        ],
        "orientations": [
            (1, 0, 0, 0),     # Looking forward
            (1, 0, 0, 0),
            (0.924, 0, -0.383, 0),  # Turn right 45°
            # ... quaternions for each position
        ],
        "fps": 24,
        "duration": 60.0
    }
    return trajectory
```

#### B. Use Blender Camera Animation
1. Import mansion image as reference
2. Animate camera path in Blender
3. Export camera poses as JSON
4. Convert to SANA-WM format

#### C. Use COLMAP/NeRF Camera Poses
If you have multiple mansion photos:
1. Run COLMAP to reconstruct 3D scene
2. Extract camera poses
3. Interpolate smooth trajectory

### 4. Update Inference Command Builder

```python
# inference/command.py - Extend for SANA-WM

def _build_sana_wm(self, model_path: Optional[str] = None, input_image: Optional[str] = None) -> str:
    """Build command for SANA-WM world model inference."""
    v = self.cfg.video
    s = self.cfg.sampling
    
    # Upload trajectory file to remote
    trajectory_path = f"{self.cfg.remote.inputs_dir}/trajectory.json"
    
    cmd_parts = [
        f"cd {self.cfg.remote.workspace}/Sana",
        "&&",
        "python3 -m scripts.inference_wm",  # WM-specific script
        f'--prompt "{self._escape_prompt()}"',
        f"--input_image {input_image}",
        f"--camera_trajectory {trajectory_path}",
        f"--duration {v.duration_seconds}",
        f"--resolution {v.width} {v.height}",
        f"--fps {v.fps}",
        f"--model_path {model_path}",
        # ... other flags
    ]
    return " ".join(cmd_parts)
```

### 5. Example Config for Mansion Walk-Through

```yaml
# config/examples/mansion_walkthrough_1min.yaml

prompt: "First-person walk through a luxurious mansion, exploring the grand entrance, hallways, living room, and kitchen with cinematic lighting."

video:
  width: 1280
  height: 720
  duration_seconds: 60.0
  fps: 24
  input_image: inputs/mansion.png
  use_world_model: true
  camera_trajectory:
    trajectory_file: inputs/trajectories/mansion_walkthrough.json

model:
  variant: sana_wm_2.6b
  precision: bf16
  backend: sana_native
  repo_id: "NVlabs/SANA-WM-2.6B"

sampling:
  seed: 42
  num_inference_steps: 50  # WM may need more steps
  guidance_scale: 4.5
  flow_shift: 5.0

output:
  local_dir: outputs
  sync_after_inference: true

tags:
  - world-model
  - 1-minute
  - egocentric
  - mansion-walkthrough
```

---

## Implementation Steps

### Step 1: Check Model Availability
```bash
# Check if SANA-WM weights are released
git clone https://github.com/NVlabs/Sana.git /tmp/sana_check
cd /tmp/sana_check
git log --all --grep="WM" --oneline
```

### Step 2: Download SANA-WM Weights
```bash
# On remote pod
cd /workspace
huggingface-cli download NVlabs/SANA-WM-2.6B --local-dir models/sana_wm_2.6b
```

### Step 3: Create Trajectory Generator
```bash
# Add trajectory generation utility
python scripts/create_trajectory.py \
    --type egocentric_walkthrough \
    --duration 60 \
    --fps 24 \
    --output inputs/trajectories/mansion_walkthrough.json
```

### Step 4: Extend Framework
1. Add `CameraTrajectory` to `config/schema.py`
2. Add trajectory upload to `inference/runner.py`
3. Add `_build_sana_wm()` to `inference/command.py`
4. Create trajectory generation scripts

### Step 5: Test
```bash
python main.py infer \
    -c config/examples/mansion_walkthrough_1min.yaml \
    --host 40.142.99.118 --port 10228 \
    --dry-run
```

---

## Alternative: Extend SANA-Video with Autoregressive Chunks

If SANA-WM weights aren't available yet, you can:

1. **Generate 3-second chunks** with different camera angles
2. **Stitch them together** with temporal blending
3. **Use last frame as next input** for continuity

```python
# Pseudo-code for chunked generation
chunks = []
current_frame = mansion_image

for i in range(20):  # 20 chunks × 3 sec = 60 sec
    prompt = f"Camera moves forward through mansion, segment {i+1}"
    chunk = generate_video(
        input_image=current_frame,
        prompt=prompt,
        duration=3.0
    )
    chunks.append(chunk)
    current_frame = chunk[-1]  # Last frame becomes next input

final_video = stitch_with_blending(chunks)
```

**Limitations:**
- ❌ No precise camera control
- ❌ Potential discontinuities between chunks
- ❌ Scene drift over time
- ✅ Works with current setup

---

## Recommended Path Forward

### Option A: Wait for SANA-WM Release (Best Quality)
- Check NVlabs/Sana GitHub for WM model release
- Full 6-DoF camera control
- Native 1-minute generation
- Best scene persistence

### Option B: Chunk-Based Approach (Available Now)
- Use current SANA-Video setup
- Generate 20× 3-second segments
- Stitch with blending
- Less control, but functional

### Option C: Hybrid Approach
- Generate key frames with SANA-Video
- Use video interpolation (FILM, RIFE) to extend
- Add camera motion in post (After Effects, Blender)

---

## Estimated Timeline

| Task | Time | Difficulty |
|------|------|------------|
| Check SANA-WM availability | 10 min | Easy |
| Download WM weights (if available) | 30 min | Easy |
| Extend config schema | 1 hour | Medium |
| Create trajectory generator | 2-3 hours | Medium |
| Update inference pipeline | 2 hours | Medium |
| Test & debug | 2-4 hours | Medium |
| **Total (if WM available)** | **1 day** | **Medium** |

---

## Resources

- **SANA-WM Paper:** https://arxiv.org/abs/2605.15178
- **GitHub:** https://github.com/NVlabs/Sana
- **Camera Trajectory Tools:**
  - Blender camera animation export
  - COLMAP for pose estimation
  - Custom trajectory generators

---

## Next Immediate Action

Run this to check SANA-WM availability:

```bash
# Check GitHub releases
curl -s https://api.github.com/repos/NVlabs/Sana/releases | grep -i "wm"

# Check HuggingFace
curl -s https://huggingface.co/api/models/NVlabs | grep -i "wm"
```

If SANA-WM is available, I can extend the framework immediately.  
If not, we can implement the chunk-based approach with your current setup.
