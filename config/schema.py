"""Pydantic schemas for SANA-WM configuration."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


# ── Enums ──────────────────────────────────────────────────────────────────────

class PrecisionMode(str, Enum):
    FP16 = "fp16"
    BF16 = "bf16"
    FP8 = "fp8"


class ModelVariant(str, Enum):
    SANA_VIDEO_1_6B = "sana_video_1.6b"
    SANA_VIDEO_4_8B = "sana_video_4.8b"
    SANA_VIDEO_1_6B_DISTILLED = "sana_video_1.6b_distilled"
    SANA_VIDEO_4_8B_DISTILLED = "sana_video_4.8b_distilled"
    SANA_WM_2_6B = "sana_wm_2.6b"
    SANA_WM_2_6B_DISTILLED = "sana_wm_2.6b_distilled"


class InferenceBackend(str, Enum):
    SANA_NATIVE = "sana_native"
    DIFFUSERS = "diffusers"
    COMFYUI = "comfyui"
    HF_PIPELINE = "hf_pipeline"


# ── Sub-configs ────────────────────────────────────────────────────────────────

class CameraTrajectory(BaseModel):
    """Camera trajectory for SANA-WM world model."""
    action_string: Optional[str] = Field(
        None,
        description="WASD+IJKL action string (e.g., 'w-10,d-5,none-3'). w/a/s/d = move, i/j/k/l = rotate.",
    )
    trajectory_file: Optional[str] = Field(
        None,
        description="Path to .npy file with (F, 4, 4) camera-to-world poses",
    )
    translation_speed: float = Field(0.05, description="Movement speed for action string")
    rotation_speed_deg: float = Field(1.2, description="Rotation speed in degrees for action string")


class VideoConfig(BaseModel):
    """Video generation parameters."""
    width: int = Field(1280, ge=256, le=3840, description="Frame width in pixels")
    height: int = Field(720, ge=256, le=2160, description="Frame height in pixels")
    num_frames: int = Field(77, ge=1, le=2400, description="Total frames to generate")
    fps: int = Field(24, ge=1, le=120, description="Output video FPS")
    duration_seconds: Optional[float] = Field(
        None,
        ge=0.5,
        le=120.0,
        description="Target duration; overrides num_frames if set",
    )
    input_image: Optional[str] = Field(
        None,
        description="Path to input image for image-to-video generation (local path)",
    )
    image_conditioning_strength: float = Field(
        0.8,
        ge=0.0,
        le=1.0,
        description="Strength of image conditioning (1.0 = strong, 0.0 = none)",
    )
    camera_trajectory: Optional[CameraTrajectory] = Field(
        None,
        description="Camera trajectory for SANA-WM world model",
    )

    @field_validator("duration_seconds", mode="before")
    @classmethod
    def compute_frames_from_duration(cls, v: Any, info: Any) -> Any:
        return v

    def effective_num_frames(self) -> int:
        """Return frame count, computing from duration if provided."""
        if self.duration_seconds is not None:
            return max(1, int(self.duration_seconds * self.fps))
        return self.num_frames


class ModelConfig(BaseModel):
    """Model selection and precision."""
    variant: str = Field(
        "sana_video_1.6b_distilled",
        description="Model variant identifier",
    )
    precision: PrecisionMode = Field(
        PrecisionMode.BF16,
        description="Inference precision mode",
    )
    backend: InferenceBackend = Field(
        InferenceBackend.SANA_NATIVE,
        description="Inference backend to use",
    )
    repo_id: str = Field(
        "Efficient-Large-Model/Sana_1600M_1024px_BF16_diffusers",
        description="HuggingFace repo ID or local path",
    )
    revision: Optional[str] = Field(None, description="Model revision / branch")
    custom_pipeline: Optional[str] = Field(
        None,
        description="Custom pipeline class for HF/diffusers",
    )


class SamplingConfig(BaseModel):
    """Sampling / generation parameters."""
    seed: int = Field(42, description="Random seed for reproducibility")
    num_inference_steps: int = Field(20, ge=1, le=200)
    guidance_scale: float = Field(4.5, ge=0.0, le=30.0)
    flow_shift: float = Field(5.0, description="Flow matching shift parameter")
    negative_prompt: str = Field(
        "",
        description="Negative prompt for classifier-free guidance",
    )


class RemoteConfig(BaseModel):
    """RunPod SSH connection settings."""
    host: str = Field(..., description="RunPod pod IP or hostname")
    port: int = Field(22, ge=1, le=65535)
    user: str = Field("root")
    ssh_key: str = Field("~/.ssh/id_ed25519", description="Path to SSH private key")
    workspace: str = Field(
        "/workspace",
        description="Remote working directory",
    )
    repo_url: str = Field(
        "https://github.com/NVlabs/Sana.git",
        description="SANA repo to clone on remote",
    )
    hf_token: Optional[str] = Field(None, description="HuggingFace token for gated models")
    inputs_dir: str = Field(
        "/workspace/inputs",
        description="Remote directory for input images",
    )


class OutputConfig(BaseModel):
    """Output handling."""
    local_dir: str = Field("outputs", description="Local output directory")
    remote_dir: str = Field(
        "/workspace/outputs",
        description="Remote output directory",
    )
    filename_template: str = Field(
        "{timestamp}_{variant}_{width}x{height}_{seed}",
        description="Output filename template",
    )
    sync_after_inference: bool = Field(True, description="Auto-sync outputs locally")


# ── Top-level config ──────────────────────────────────────────────────────────

class InferenceConfig(BaseModel):
    """Complete inference job configuration."""
    prompt: str = Field(..., description="Text prompt for video generation")
    video: VideoConfig = Field(default_factory=VideoConfig)
    model: ModelConfig = Field(default_factory=ModelConfig)
    sampling: SamplingConfig = Field(default_factory=SamplingConfig)
    remote: RemoteConfig = Field(default_factory=lambda: RemoteConfig(host="localhost"))
    output: OutputConfig = Field(default_factory=OutputConfig)
    tags: list[str] = Field(default_factory=list, description="Job tags for organisation")
    notes: str = Field("", description="Free-form notes")
