"""ComfyUI inference backend (extension hook)."""

from __future__ import annotations

from typing import Optional

from config.schema import InferenceConfig
from inference.backends.base import BaseBackend
from utils.log import get_logger

log = get_logger(__name__)


class ComfyUIBackend(BaseBackend):
    """Placeholder backend for ComfyUI workflow-based inference.

    To implement:
    1. Generate ComfyUI workflow JSON from InferenceConfig
    2. Submit via ComfyUI API (localhost:8188 on the remote pod)
    3. Poll for completion and download results
    """

    name = "comfyui"

    def build_command(self, model_path: Optional[str] = None) -> str:
        log.warning("ComfyUI backend is not yet fully implemented.")
        return "echo 'ComfyUI backend: not implemented'"

    def get_remote_setup_commands(self) -> list[str]:
        return [
            "test -d /workspace/ComfyUI || git clone https://github.com/comfyanonymous/ComfyUI.git /workspace/ComfyUI",
            "pip install -q -r /workspace/ComfyUI/requirements.txt",
        ]

    def validate_config(self) -> list[str]:
        return ["ComfyUI backend is a placeholder — not yet production-ready."]
