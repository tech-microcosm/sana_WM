# Quick Launch Guide — RunPod to Video in 5 Minutes

**For when you launch a new GPU pod and want to generate videos quickly.**

---

## Prerequisites (One-Time Setup on Local Machine)

✅ Already done:
- Framework installed in `/home/chinmay/projects/sana_WM`
- Python venv at `.venv/`
- SSH key at `~/.ssh/id_ed25519`
- Input image at `inputs/mansion.png`

---

## Step 1: Launch RunPod GPU Pod

1. Go to RunPod dashboard
2. Launch RTX 5090 (or RTX 4090/A100) pod
3. Note the connection details:
   ```
   Host: <IP_ADDRESS>
   Port: <SSH_PORT>
   ```

**Example:** `40.142.99.118:10228`

---

## Step 2: Update Connection Details (30 seconds)

```bash
cd /home/chinmay/projects/sana_WM

# Update .env file with new pod details
nano .env
# Change RUNPOD_HOST and RUNPOD_PORT
# Save and exit (Ctrl+X, Y, Enter)
```

Or use command line:
```bash
export RUNPOD_HOST="<NEW_IP>"
export RUNPOD_PORT="<NEW_PORT>"
```

---

## Step 3: Setup Remote Environment (5-10 minutes)

```bash
source .venv/bin/activate

# One-time setup on new pod
python main.py setup \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT

# Install SANA-WM specific dependencies
ssh root@$RUNPOD_HOST -p $RUNPOD_PORT << 'EOF'
pip install --break-system-packages \
    pyrallis \
    flash-linear-attention \
    timm \
    opencv-python \
    imageio \
    pillow
EOF
```

**What this does:**
- Installs system packages (git, ffmpeg, etc.)
- Installs Python packages (diffusers, transformers, etc.)
- Clones SANA repository
- Installs SANA-WM dependencies
- Verifies environment

**Expected time:** 5-10 minutes

---

## Step 4: Download SANA-WM Model (5-10 minutes, one-time)

**Option A: Automatic (during first inference)**
```bash
# Model downloads automatically on first run
python main.py infer \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT
```

**Option B: Manual (recommended for control)**
```bash
# SSH into pod
ssh root@$RUNPOD_HOST -p $RUNPOD_PORT

# Download model manually
cd /workspace
huggingface-cli download Efficient-Large-Model/SANA-WM_bidirectional \
    --local-dir models/SANA-WM_bidirectional

# Exit SSH
exit
```

**Model size:** ~11GB  
**Download time:** 5-10 minutes (depends on network)

---

## Step 5: Generate Videos! (10-40 seconds each)

### Test 1: 10-Second Video
```bash
source .venv/bin/activate

python main.py infer \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT
```

**Expected:**
- Generation: ~10-15 seconds
- Output: `outputs/{timestamp}_sana_wm_2_6b_1280x704_42.mp4`
- Duration: 10 seconds

### Test 2: 60-Second Video
```bash
python main.py infer \
    -c config/examples/mansion_wm_simple.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT
```

**Expected:**
- Generation: ~30-40 seconds
- Output: 60-second mansion walk-through
- Full egocentric tour

---

## Quick Commands Cheat Sheet

```bash
# Activate environment
source .venv/bin/activate

# Check GPU status
python main.py gpu-check \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT

# Dry-run (preview command without executing)
python main.py infer \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT \
    --dry-run

# Generate 10s video
python main.py infer \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT

# Generate 60s video
python main.py infer \
    -c config/examples/mansion_wm_simple.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT

# Custom prompt
python main.py infer \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT \
    -p "Slow cinematic dolly through abandoned mansion at sunset"

# Sync outputs only (if download failed)
python main.py sync \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT
```

---

## Reusing Existing Pod (Instant Start)

If you're reconnecting to a pod that already has everything set up:

```bash
source .venv/bin/activate

# Just run inference directly (no setup needed)
python main.py infer \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT
```

**Time to first video:** ~10-15 seconds (just generation time)

---

## Timeline Summary

| Step | First Time | Subsequent Times |
|------|-----------|------------------|
| Launch pod | 1 min | 1 min |
| Update connection | 30 sec | 30 sec |
| Setup environment | 2-3 min | **Skip** |
| Download model | 5-10 min | **Skip** |
| Generate 10s video | 10-15 sec | 10-15 sec |
| Generate 60s video | 30-40 sec | 30-40 sec |
| **Total (first time)** | **~10-15 min** | **~2 min** |

---

## Troubleshooting

### "Connection refused"
```bash
# Verify pod is running
# Check SSH port in RunPod dashboard
# Update .env with correct host/port
```

### "Model not found"
```bash
# Download manually (see Step 4, Option B)
```

### "Input image not found"
```bash
# Verify mansion.png exists
ls -lh inputs/mansion.png

# If missing, add your image
cp /path/to/your/mansion.png inputs/mansion.png
```

### Slow generation
```bash
# Use distilled model (already default in configs)
# Or reduce steps in config:
#   sampling:
#     num_inference_steps: 40  # instead of 60
```

---

## Before Terminating Pod

### Save Important Files (if needed)
```bash
# Download any custom outputs
python main.py sync \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT
```

### What Gets Lost
When you terminate the pod:
- ❌ Downloaded models (~11GB SANA-WM)
- ❌ Generated videos (unless synced)
- ❌ Environment setup

### What Persists
On your local machine:
- ✅ Framework code
- ✅ Configs
- ✅ Input images
- ✅ Downloaded outputs (in `outputs/`)

**Next launch:** You'll need to re-run setup and re-download models (~10-15 min total)

---

## Cost Optimization

### RunPod Pricing (approximate)
- **RTX 5090:** ~$0.50-0.80/hour
- **RTX 4090:** ~$0.30-0.50/hour
- **A100 40GB:** ~$1.00-1.50/hour

### Efficient Workflow
1. **Batch your work:** Generate multiple videos in one session
2. **Use spot instances:** 50-70% cheaper (may be interrupted)
3. **Terminate when done:** Don't leave pod idle
4. **Download outputs immediately:** Sync before terminating

### Example Session (30 minutes)
```bash
# Generate 5 different videos
for i in {1..5}; do
    python main.py infer \
        -c config/examples/mansion_wm_short.yaml \
        --host $RUNPOD_HOST --port $RUNPOD_PORT \
        --seed $i
done

# Total cost: ~$0.25 (RTX 5090 @ $0.50/hr)
```

---

## Advanced: Persistent Storage (Optional)

To avoid re-downloading models every time:

### Option 1: RunPod Network Volume
1. Create network volume in RunPod
2. Mount to `/workspace/models`
3. Models persist across pod launches

### Option 2: Manual Model Upload
```bash
# Download model locally once
huggingface-cli download Efficient-Large-Model/SANA-WM_bidirectional \
    --local-dir ~/sana_wm_model

# Upload to new pod via rsync
rsync -avz -e "ssh -p $RUNPOD_PORT" \
    ~/sana_wm_model/ \
    root@$RUNPOD_HOST:/workspace/models/SANA-WM_bidirectional/
```

---

## Full Example Session

```bash
# 1. Launch pod, get connection details
export RUNPOD_HOST="40.142.99.118"
export RUNPOD_PORT="10228"

# 2. Activate environment
cd /home/chinmay/projects/sana_WM
source .venv/bin/activate

# 3. Setup (first time only)
python main.py setup \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT

# 4. Generate 10s test
python main.py infer \
    -c config/examples/mansion_wm_short.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT

# 5. Check output
ls -lh outputs/

# 6. Generate 60s video
python main.py infer \
    -c config/examples/mansion_wm_simple.yaml \
    --host $RUNPOD_HOST --port $RUNPOD_PORT

# 7. Verify outputs
ls -lh outputs/

# 8. Terminate pod in RunPod dashboard
```

---

## Ready to Go!

**Fastest path to video:**
1. Launch pod → 1 min
2. Update host/port → 30 sec
3. Run inference → 10-15 sec

**Total:** ~2 minutes (if pod already has models)

**First time:** ~10-15 minutes (includes setup + model download)
