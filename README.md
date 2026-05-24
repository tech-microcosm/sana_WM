# SANA-WM: Local-to-Remote Inference Orchestration

Production-grade Python framework for running **NVIDIA SANA-Video / SANA-WM** inference remotely on RunPod GPU instances from a local WSL Ubuntu environment.

**✨ NEW: SANA-WM (World Model) fully integrated!**
- 🎬 Generate **60-second videos** with **6-DoF camera control**
- 🎮 Action-string control (WASD+IJKL) — no coding needed
- ⚡ Fast generation: **~34 seconds** for 1-minute video
- 🏛️ Perfect for egocentric walk-throughs (like your mansion scene)

## Architecture

```
sana_WM/
├── main.py                  # CLI entrypoint (click)
├── config/                  # YAML config system (Pydantic-validated)
│   ├── schema.py            # Config schemas
│   ├── loader.py            # YAML + env-var config loading
│   └── examples/            # Example inference configs
├── prompts/                 # Prompt management & collections
│   ├── manager.py
│   └── examples/
├── scripts/                 # Shell scripts (remote setup, examples)
├── outputs/                 # Local output directory (synced from remote)
├── remote/                  # SSH orchestration layer
│   ├── ssh.py               # Async SSH client (asyncssh)
│   ├── executor.py          # Retry-aware command executor
│   ├── environment.py       # Remote env setup (apt, pip, repo)
│   ├── models.py            # Model download management
│   └── sync.py              # Output sync (rsync/scp)
├── inference/               # Inference command generation
│   ├── command.py           # CLI command builder
│   ├── runner.py            # End-to-end orchestration
│   └── backends/            # Pluggable backend hooks
│       ├── sana_native.py   # SANA native scripts
│       ├── diffusers_backend.py
│       ├── comfyui.py       # Extension hook
│       └── hf_pipeline.py   # Extension hook
└── utils/                   # Logging, async helpers, path mgmt
```

## Quick Start

### 1. Local Setup (WSL Ubuntu)

```bash
cd sana_WM
bash setup.sh
source .venv/bin/activate
```

### 2. Configure Connection

Edit `.env` with your RunPod pod details:

```
RUNPOD_HOST=<pod-ip>
RUNPOD_PORT=<ssh-port>
RUNPOD_USER=root
RUNPOD_SSH_KEY=~/.ssh/id_ed25519
HF_TOKEN=<your-hf-token>
```

### 3. Set Up Remote Pod

```bash
python main.py setup -c config/examples/short_video_distilled.yaml
```

### 4. Run Inference

```bash
# Full inference with output sync
python main.py infer -c config/examples/short_video_distilled.yaml

# Dry run (show command only)
python main.py infer -c config/examples/short_video_distilled.yaml --dry-run

# Override prompt
python main.py infer -c config/examples/short_video_distilled.yaml \
    -p "A robot hand assembles a circuit board."

# Direct host/port override
python main.py infer -c config/examples/short_video_distilled.yaml \
    --host 1.2.3.4 --port 12345
```

### 5. Sync Outputs

```bash
python main.py sync -c config/examples/short_video_distilled.yaml
```

### 6. GPU Check

```bash
python main.py gpu-check -c config/examples/short_video_distilled.yaml
```

## Configuration

All settings are in YAML with Pydantic validation. See `config/examples/` for templates.

Key sections:
- **video** — resolution, duration, fps, num_frames
- **model** — variant, precision (fp16/bf16/fp8), backend, repo_id
- **sampling** — seed, steps, guidance_scale, flow_shift
- **remote** — host, port, SSH key, workspace
- **output** — local/remote dirs, filename template, auto-sync

## Supported Models

| Variant | VRAM | Duration | Camera Control | Status |
|---------|------|----------|----------------|--------|
| sana_video_1.6b_distilled | ~16 GB | 3-5 sec | ❌ Text only | Ready |
| sana_video_1.6b | ~24 GB | 3-5 sec | ❌ Text only | Ready |
| sana_video_4.8b_distilled | ~24 GB | 3-5 sec | ❌ Text only | Ready |
| **sana_wm_2.6b** | ~24 GB | **60 sec** | ✅ **6-DoF** | **Ready** |
| **sana_wm_2.6b_distilled** | ~24 GB | **60 sec** | ✅ **6-DoF** | **Ready** |

## Precision Modes

- **BF16** — Default, best quality/speed balance
- **FP16** — Slightly less precision, wider GPU support
- **FP8** — Fastest, requires Hopper/Ada+ GPUs

## Backends

1. **sana_native** (default) — Uses SANA's own inference scripts
2. **diffusers** — HuggingFace diffusers SanaPipeline
3. **hf_pipeline** — Generic HF pipeline (custom_pipeline support)
4. **comfyui** — ComfyUI workflow hook (placeholder)

## SANA-WM World Model (NEW!)

**60-second mansion walk-through example:**

```bash
# Quick 10s test
python main.py infer -c config/examples/mansion_wm_short.yaml \
    --host <your-pod-ip> --port <ssh-port>

# Full 60s walk-through
python main.py infer -c config/examples/mansion_wm_simple.yaml \
    --host <your-pod-ip> --port <ssh-port>
```

**Camera control via action strings:**
```yaml
camera_trajectory:
  action_string: "w-160,wd-80,d-80,s-80,a-80,w-160"
  # w/a/s/d = move, i/j/k/l = rotate
```

**📖 Full guide:** `archives/SANA_WM_GUIDE.md`

---

## Design Principles

- **Async-first** — All SSH/remote ops use asyncssh; ready for batch scaling
- **Config-driven** — YAML + env vars, Pydantic-validated, CLI-overridable
- **Modular** — Each concern in its own module; backends are pluggable
- **Robust** — Retry logic, structured logging (Rich), error context
- **Portable** — No hard-coded paths; works on any WSL-to-RunPod setup
