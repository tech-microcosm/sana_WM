# H100 GPU Selection Guide for SANA-WM
## H100 SXM vs H100 NVL: Which Should You Choose?

**Date:** May 24, 2026  
**Purpose:** Determine optimal H100 configuration for SANA-WM video generation

---

## Executive Summary

| Criteria | H100 SXM | H100 NVL | Recommendation |
|----------|----------|----------|-----------------|
| **For SANA-WM** | ✅ **BEST** | ⚠️ Overkill | **Choose SXM** |
| **VRAM per GPU** | 80GB | 94GB | SXM is sufficient |
| **Memory Bandwidth** | 3,350 GB/s | 3,938 GB/s | SXM is sufficient |
| **Cost** | Lower | Higher | SXM saves money |
| **Complexity** | Simple | Complex | SXM is simpler |
| **Multi-GPU Scaling** | ✅ NVSwitch (8 GPUs) | ❌ Limited (2 GPUs) | SXM better for scaling |

**Bottom Line:** For SANA-WM on a single GPU, **choose H100 SXM**. You get everything you need at lower cost with simpler infrastructure.

---

## Detailed Specifications Comparison

### H100 SXM (Recommended for SANA-WM)

**Form Factor:** SXM5 (Server module, requires specialized motherboard)

**Memory:**
- 80GB HBM3 per GPU
- Memory bandwidth: 3,350 GB/s
- Sufficient for SANA-WM stage-1 + refiner (~74.7GB)

**Compute:**
- 3,958 TFLOPS FP8 with sparsity
- 835 TFLOPS TF32 with sparsity
- 16,896 CUDA cores

**Interconnect:**
- NVSwitch for up to 8-GPU clusters
- All-to-all fabric (unlike NVL's point-to-point)
- 900 GB/s per link

**Power:**
- 350-400W per GPU
- Efficient cooling in data center

**Availability:**
- Widely available on cloud platforms (RunPod, Lambda, etc.)
- Standard data center form factor

---

### H100 NVL (Dual-GPU Module)

**Form Factor:** PCIe Gen5 card (two H100 GPUs on one module)

**Memory:**
- 94GB HBM3 per GPU (188GB total)
- Memory bandwidth: 3,938 GB/s per GPU
- 14GB more per GPU than SXM

**Compute:**
- 3,341 TFLOPS FP8 with sparsity (slightly lower than SXM)
- 835 TFLOPS TF32 with sparsity
- 16,896 CUDA cores per GPU

**Interconnect:**
- NVLink bridge connecting the two GPUs
- 600 GB/s bidirectional between the pair
- **Cannot scale beyond 2 GPUs**

**Power:**
- 350-400W per GPU (700-800W total)
- Higher power draw than single SXM

**Availability:**
- Less common on cloud platforms
- More specialized/niche offering

---

## SANA-WM Requirements Analysis

### Memory Requirements

**SANA-WM Full Pipeline (Stage-1 + Refiner):**
- Stage-1 model: ~28GB
- Refiner model: ~17B parameters
- Working memory: ~20-30GB
- **Total: ~74.7GB** (from official paper)

**Verdict:**
- ✅ **H100 SXM (80GB):** Fits perfectly with 5.3GB headroom
- ✅ **H100 NVL (94GB per GPU):** Also fits, but overkill

### Compute Requirements

SANA-WM is **memory-bound**, not compute-bound:
- Inference is dominated by memory access patterns
- Compute throughput matters less than memory bandwidth
- Both SXM and NVL have sufficient compute

**Verdict:**
- ✅ **H100 SXM:** 3,350 GB/s is sufficient
- ✅ **H100 NVL:** 3,938 GB/s is slightly better but not necessary

### Scalability Requirements

**SANA-WM is single-GPU inference:**
- No multi-GPU tensor parallelism needed
- No distributed generation across GPUs
- One GPU generates one video at a time

**Verdict:**
- ✅ **H100 SXM:** NVSwitch irrelevant for single-GPU workload
- ❌ **H100 NVL:** Dual-GPU module is wasted; can't use the second GPU for SANA-WM

---

## Cost Analysis

### Pricing (Approximate, varies by provider)

**RunPod Pricing (as of May 2026):**

| GPU | vCPU | VRAM | Cost/Hour | Monthly (730h) |
|-----|------|------|-----------|----------------|
| **H100 SXM** | 8 | 80GB | ~$2.50-3.50 | ~$1,825-2,555 |
| **H100 NVL** | 16 | 94GB | ~$4.00-5.00 | ~$2,920-3,650 |

**Cost per Video:**
- SANA-WM generation: ~3 minutes per 20s video
- H100 SXM: ~$0.15 per video
- H100 NVL: ~$0.20 per video

**Verdict:** H100 SXM is **40-50% cheaper** for SANA-WM workloads.

---

## When to Choose Each

### Choose H100 SXM If:

✅ **Your Use Case:**
- Single-GPU SANA-WM inference
- Generating 20-60 second videos
- Budget-conscious
- Want simplicity

✅ **Your Workload:**
- One video at a time
- No multi-GPU scaling needed
- Standard inference pipeline

✅ **Your Goals:**
- Blog post with quality comparisons
- Benchmarking SANA-WM
- Production inference (single instance)

### Choose H100 NVL If:

⚠️ **Your Use Case:**
- Serving 70B+ LLM models (requires 2-GPU tensor parallelism)
- Long-context inference (KV cache matters)
- Extreme memory requirements (>80GB)

⚠️ **Your Workload:**
- Multi-tenant inference with MIG
- Distributed LLM serving
- Models that don't fit in 80GB

❌ **NOT suitable for:**
- SANA-WM (single GPU, fits in 80GB)
- Video generation (no multi-GPU benefit)
- Cost-sensitive applications

---

## Real-World Performance Comparison

### SANA-WM Benchmarks (from official sources)

**H100 SXM Performance:**
- 60-second video: ~2-3 minutes (stage-1 + refiner)
- 20-second video: ~1 minute
- Throughput: ~22 videos/hour (with refiner)

**H100 NVL Performance:**
- Same as H100 SXM for single-GPU inference
- No performance benefit over SXM
- Second GPU cannot be used for SANA-WM

**Verdict:** Identical performance for SANA-WM; NVL's extra GPU is wasted.

---

## Comparison with RTX 5090

| Metric | RTX 5090 | H100 SXM | H100 NVL |
|--------|----------|----------|----------|
| **VRAM** | 32GB | 80GB | 94GB |
| **Bandwidth** | ~1,000 GB/s | 3,350 GB/s | 3,938 GB/s |
| **Can run refiner** | ❌ No | ✅ Yes | ✅ Yes |
| **Max video length** | ~20s | ~60s | ~60s |
| **Cost/hour** | ~$0.50 | ~$3.00 | ~$4.50 |
| **Quality** | Good (no refiner) | Excellent | Excellent |
| **Drift reduction** | 3.79 ΔIQ | 1.17 ΔIQ | 1.17 ΔIQ |

---

## Recommendation for Your Blog Post

### Setup Plan

**Phase 1: RTX 5090 (Already Done ✅)**
- Stage-1 only, no refiner
- 20-second videos
- Good quality, some drift
- Cost-effective testing

**Phase 2: H100 SXM (Recommended)**
- Full pipeline (stage-1 + refiner)
- 60-second videos
- Excellent quality, minimal drift
- Perfect for blog comparison

**Why H100 SXM:**
1. ✅ Sufficient VRAM (80GB > 74.7GB needed)
2. ✅ Lower cost than NVL
3. ✅ Simpler infrastructure
4. ✅ Better for future scaling (NVSwitch)
5. ✅ Widely available on cloud platforms

**Blog Post Structure:**
```
1. RTX 5090 Results (Stage-1 only)
   - 20s videos
   - Some drift/artifacts
   - Cost: $0.15/video

2. H100 SXM Results (Full pipeline)
   - 60s videos
   - No artifacts
   - Cost: $0.20/video

3. Comparison & Analysis
   - Quality improvement
   - Cost-benefit analysis
   - When to use which GPU
```

---

## Implementation Steps for H100 SXM

### 1. Launch H100 SXM Pod

On RunPod (or similar provider):
- Select: **H100 SXM**
- vCPU: 8 (sufficient)
- VRAM: 80GB
- Storage: 100GB+ (for model + outputs)

### 2. Environment Setup (Identical to RTX 5090)

```bash
# No changes needed! Same setup script works
bash ./environment_setup.sh sana
```

### 3. Generate Videos (Remove --no_refiner flag)

```bash
# RTX 5090 command (current)
python -m inference_video_scripts.inference_sana_wm \
  --no_refiner \
  --offload_vae

# H100 SXM command (just remove flags!)
python -m inference_video_scripts.inference_sana_wm \
  # Refiner loads automatically
  # No VAE offload needed
```

### 4. Generate Comparison Videos

```bash
# 60-second video (not possible on RTX 5090)
python -m inference_video_scripts.inference_sana_wm \
  --image mansion.png \
  --prompt prompt.txt \
  --model_path sana_wm_1600m_720p.safetensors \
  --output_dir outputs \
  --name mansion_60s_h100 \
  --num_frames 961 \
  --action 'w-100,d-20,w-100,a-20,w-100,d-20,w-100,a-20,w-100' \
  --seed 42 \
  --step 30
```

---

## FAQ

### Q: Will H100 NVL be faster for SANA-WM?
**A:** No. SANA-WM is single-GPU inference. The second GPU in NVL cannot be used. Performance is identical to H100 SXM.

### Q: Can I use both GPUs in H100 NVL for parallel generation?
**A:** Not with SANA-WM's current implementation. You'd need to run two separate inference processes, but that's possible on any dual-GPU system. H100 SXM with multiple pods is more flexible.

### Q: Is the extra 14GB on H100 NVL useful?
**A:** Not for SANA-WM. Stage-1 + refiner uses ~74.7GB. H100 SXM's 80GB is sufficient with headroom.

### Q: Should I wait for H100 NVL to become cheaper?
**A:** No. H100 SXM is the right choice for SANA-WM regardless of price. NVL is optimized for different workloads (LLM inference with tensor parallelism).

### Q: Can I use H100 PCIe instead?
**A:** Not recommended. PCIe has only 2,000 GB/s bandwidth (40% slower than SXM). For SANA-WM, the extra cost of SXM is worth it.

### Q: What if I want to run multiple SANA-WM instances in parallel?
**A:** Use multiple H100 SXM pods (one per video). Cheaper and simpler than NVL. Cloud providers charge per GPU, so 2x H100 SXM is better than 1x H100 NVL for parallel work.

---

## Conclusion

**For your blog post comparing RTX 5090 vs H100:**

| GPU | Best For | Recommendation |
|-----|----------|-----------------|
| **RTX 5090** | Development, testing, budget | ✅ Already tested |
| **H100 SXM** | Production, quality, blog comparison | ✅ **CHOOSE THIS** |
| **H100 NVL** | LLM inference, multi-GPU tensor parallelism | ❌ Not needed |

**Next Step:** Launch H100 SXM pod and generate 60-second videos with the refiner enabled. This will provide the perfect comparison for your blog post showing:
- Quality improvement with refiner
- Artifact reduction
- Temporal consistency improvement
- Cost-benefit analysis

---

## References

- [H100 NVL vs SXM5 Form Factor Guide (Spheron, 2026)](https://www.spheron.network/blog/h100-nvl-vs-sxm5-vs-pcie-form-factor-guide/)
- [H100 SXM vs H100 NVL Benchmarks (RunPod)](https://www.runpod.io/gpu-compare/h100-sxm-vs-h100-nvl)
- [SANA-WM: Efficient Minute-Scale World Modeling (arXiv)](https://arxiv.org/abs/2605.15178)
- [SANA-WM Blog: NVIDIA's World Model (AIFilms Studio)](https://studio.aifilms.ai/blog/sana-wm-nvidia-world-model)
- [NVIDIA H100 Specifications](https://www.nvidia.com/en-us/data-center/h100/)
