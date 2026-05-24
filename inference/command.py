"""Inference command generation for various SANA backends."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from config.schema import InferenceConfig, InferenceBackend
from utils.log import get_logger

log = get_logger(__name__)


class CommandBuilder:
    """Generates CLI commands for remote SANA inference execution."""

    def __init__(self, config: InferenceConfig) -> None:
        self.cfg = config

    def build(self, model_path: Optional[str] = None, input_image: Optional[str] = None, trajectory_path: Optional[str] = None) -> str:
        """Build the inference command string based on the configured backend."""
        backend = self.cfg.model.backend
        if backend == InferenceBackend.SANA_NATIVE:
            return self._build_sana_native(model_path, input_image, trajectory_path)
        elif backend == InferenceBackend.DIFFUSERS:
            return self._build_diffusers(model_path, input_image)
        elif backend == InferenceBackend.COMFYUI:
            return self._build_comfyui(model_path, input_image)
        elif backend == InferenceBackend.HF_PIPELINE:
            return self._build_hf_pipeline(model_path, input_image)
        else:
            raise ValueError(f"Unknown backend: {backend}")

    def _output_filename(self, ext: str = "mp4") -> str:
        """Generate output filename from template."""
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        name = self.cfg.output.filename_template.format(
            timestamp=ts,
            variant=self.cfg.model.variant.replace(".", "_"),
            width=self.cfg.video.width,
            height=self.cfg.video.height,
            seed=self.cfg.sampling.seed,
        )
        return f"{name}.{ext}"

    def _output_path(self, ext: str = "mp4") -> str:
        remote_dir = self.cfg.output.remote_dir
        return f"{remote_dir}/{self._output_filename(ext)}"

    # ── Backend-specific builders ──────────────────────────────────────────

    def _build_sana_native(self, model_path: Optional[str] = None, input_image: Optional[str] = None, trajectory_path: Optional[str] = None) -> str:
        """Build command for SANA's native inference script (Video or WM)."""
        v = self.cfg.video
        s = self.cfg.sampling
        m = self.cfg.model

        # Check if this is a SANA-WM request
        is_wm = m.variant in ["sana_wm_2.6b", "sana_wm_2.6b_distilled"] or v.camera_trajectory is not None
        
        if is_wm:
            return self._build_sana_wm(model_path, input_image, trajectory_path)

        num_frames = v.effective_num_frames()
        output_path = self._output_path()

        # Determine precision flag
        precision_flags = {
            "fp16": "--mixed_precision fp16",
            "bf16": "--mixed_precision bf16",
            "fp8": "--mixed_precision fp8",
        }
        prec_flag = precision_flags.get(m.precision.value, "--mixed_precision bf16")

        repo_dir = f"{self.cfg.remote.workspace}/Sana"

        cmd_parts = [
            f"cd {repo_dir}",
            "&&",
            "python3 -m inference_video_scripts.inference_sana_video",
            f'--prompt "{self._escape_prompt()}"',
            f"--image_size {v.width} {v.height}",
            f"--num_frames {num_frames}",
            f"--fps {v.fps}",
            f"--seed {s.seed}",
            f"--num_inference_steps {s.num_inference_steps}",
            f"--guidance_scale {s.guidance_scale}",
            f"--flow_shift {s.flow_shift}",
            prec_flag,
            f"--output {output_path}",
        ]

        if model_path:
            cmd_parts.append(f"--model_path {model_path}")

        if input_image:
            cmd_parts.append(f"--input_image {input_image}")
            cmd_parts.append(f"--image_conditioning_strength {v.image_conditioning_strength}")

        if s.negative_prompt:
            cmd_parts.append(f'--negative_prompt "{s.negative_prompt}"')

        cmd = " ".join(cmd_parts)
        log.debug("Built SANA native command: %s", cmd[:300])
        return cmd
    
    def _build_sana_wm(self, model_path: Optional[str] = None, input_image: Optional[str] = None, trajectory_path: Optional[str] = None) -> str:
        """Build command for SANA-WM world model inference."""
        v = self.cfg.video
        s = self.cfg.sampling
        output_path = self._output_path()
        
        repo_dir = f"{self.cfg.remote.workspace}/Sana"
        
        # SANA-WM uses fixed resolution: 704x1280
        # The script will handle resizing
        
        cmd_parts = [
            f"cd {repo_dir}",
            "&&",
            "python3 -m inference_video_scripts.inference_sana_wm",
            f'--prompt "{self._escape_prompt()}"',
            f"--num_frames {v.effective_num_frames()}",
            f"--fps {v.fps}",
            f"--seed {s.seed}",
            f"--step {s.num_inference_steps}",
            f"--cfg_scale {s.guidance_scale}",
            f"--output {output_path}",
        ]
        
        # Input image is required for SANA-WM
        if input_image:
            cmd_parts.append(f"--image {input_image}")
        else:
            log.warning("SANA-WM requires an input image — generation may fail without it")
        
        # Camera trajectory (action string or .npy file)
        if v.camera_trajectory:
            traj = v.camera_trajectory
            if traj.action_string:
                # Use action string directly
                cmd_parts.append(f'--action "{traj.action_string}"')
                cmd_parts.append(f"--translation_speed {traj.translation_speed}")
                cmd_parts.append(f"--rotation_speed_deg {traj.rotation_speed_deg}")
            elif trajectory_path:
                # Use uploaded .npy trajectory file
                cmd_parts.append(f"--trajectory {trajectory_path}")
        else:
            log.warning("No camera trajectory specified for SANA-WM — using default forward motion")
            # Default: move forward for num_frames
            default_action = f"w-{v.effective_num_frames()}"
            cmd_parts.append(f'--action "{default_action}"')
        
        if s.negative_prompt:
            cmd_parts.append(f'--negative_prompt "{s.negative_prompt}"')
        
        cmd = " ".join(cmd_parts)
        log.info("Built SANA-WM command: %s", cmd[:300])
        return cmd

    def _build_diffusers(self, model_path: Optional[str] = None, input_image: Optional[str] = None) -> str:
        """Build command using simple diffusers script."""
        v = self.cfg.video
        s = self.cfg.sampling
        m = self.cfg.model
        num_frames = v.effective_num_frames()
        output_path = self._output_path()
        
        # For SANA-WM, use our simple standalone script
        is_wm = m.variant in ["sana_wm_2.6b", "sana_wm_2.6b_distilled"] or v.camera_trajectory is not None
        if is_wm:
            repo_dir = f"{self.cfg.remote.workspace}/sana_WM"
            script_path = f"{repo_dir}/scripts/inference_diffusers.py"
            
            cmd_parts = [
                f"cd {repo_dir}",
                "&&",
                "python3 scripts/inference_diffusers.py",
                f"--model {m.repo_id}",
                f'--prompt "{self._escape_prompt()}"',
                f"--num_frames {num_frames}",
                f"--fps {v.fps}",
                f"--seed {s.seed}",
                f"--steps {s.num_inference_steps}",
                f"--guidance_scale {s.guidance_scale}",
                f"--height {v.height}",
                f"--width {v.width}",
                f"--output {output_path}",
            ]
            
            if input_image:
                cmd_parts.append(f"--image {input_image}")
            else:
                log.warning("Diffusers WM backend requires input image")
            
            cmd = " ".join(cmd_parts)
            log.info("Built diffusers WM command: %s", cmd[:300])
            return cmd
        
        # Original diffusers code for non-WM models
        v = self.cfg.video
        s = self.cfg.sampling
        m = self.cfg.model
        num_frames = v.effective_num_frames()
        output_path = self._output_path()

        repo = model_path or m.repo_id

        dtype_map = {"fp16": "float16", "bf16": "bfloat16", "fp8": "float16"}
        torch_dtype = dtype_map.get(m.precision.value, "bfloat16")

        script = f'''
import torch
from diffusers import SanaPipeline

pipe = SanaPipeline.from_pretrained(
    "{repo}",
    torch_dtype=torch.{torch_dtype},
).to("cuda")

output = pipe(
    prompt="{self._escape_prompt()}",
    height={v.height},
    width={v.width},
    num_frames={num_frames},
    num_inference_steps={s.num_inference_steps},
    guidance_scale={s.guidance_scale},
    generator=torch.Generator("cuda").manual_seed({s.seed}),
)

# Save video
from diffusers.utils import export_to_video
export_to_video(output.frames[0], "{output_path}", fps={v.fps})
print(f"Saved: {output_path}")
'''

        # Write as heredoc + execute
        cmd = (
            f"mkdir -p {self.cfg.output.remote_dir} && "
            f"python3 -c '{script.strip()}'"
        )
        return cmd

    def _build_comfyui(self, model_path: Optional[str] = None, input_image: Optional[str] = None) -> str:
        """Placeholder for ComfyUI backend — generates a TODO command."""
        log.warning("ComfyUI backend is a placeholder — implement workflow JSON generation.")
        return (
            f"echo 'ComfyUI backend not yet implemented. "
            f"Model: {self.cfg.model.variant}, Prompt: {self.cfg.prompt[:50]}...'"
        )

    def _build_hf_pipeline(self, model_path: Optional[str] = None, input_image: Optional[str] = None) -> str:
        """Build command using HuggingFace pipeline API."""
        v = self.cfg.video
        s = self.cfg.sampling
        m = self.cfg.model
        num_frames = v.effective_num_frames()
        output_path = self._output_path()

        repo = model_path or m.repo_id
        dtype_map = {"fp16": "float16", "bf16": "bfloat16", "fp8": "float16"}
        torch_dtype = dtype_map.get(m.precision.value, "bfloat16")

        pipeline_cls = m.custom_pipeline or "SanaVideoPipeline"

        script = f'''
import torch
from diffusers import {pipeline_cls}

pipe = {pipeline_cls}.from_pretrained("{repo}", torch_dtype=torch.{torch_dtype}).to("cuda")
result = pipe(
    prompt="{self._escape_prompt()}",
    height={v.height}, width={v.width},
    num_frames={num_frames},
    num_inference_steps={s.num_inference_steps},
    guidance_scale={s.guidance_scale},
    generator=torch.Generator("cuda").manual_seed({s.seed}),
)
from diffusers.utils import export_to_video
export_to_video(result.frames[0], "{output_path}", fps={v.fps})
print(f"Saved: {output_path}")
'''
        return (
            f"mkdir -p {self.cfg.output.remote_dir} && "
            f"python3 -c '{script.strip()}'"
        )

    def _escape_prompt(self) -> str:
        """Escape prompt for safe shell embedding."""
        return self.cfg.prompt.replace("'", "\\'").replace('"', '\\"')
