"""SANA native inference backend."""

from __future__ import annotations

from typing import Optional

from config.schema import InferenceConfig
from inference.backends.base import BaseBackend
from inference.command import CommandBuilder


class SanaNativeBackend(BaseBackend):
    """Backend using SANA's own inference scripts directly."""

    name = "sana_native"

    def __init__(self, config: InferenceConfig) -> None:
        super().__init__(config)
        self._builder = CommandBuilder(config)

    def build_command(self, model_path: Optional[str] = None) -> str:
        return self._builder._build_sana_native(model_path)

    def get_remote_setup_commands(self) -> list[str]:
        return [
            "pip install -q einops omegaconf safetensors",
        ]

    def validate_config(self) -> list[str]:
        warnings: list[str] = []
        v = self.config.video
        if v.width % 8 != 0 or v.height % 8 != 0:
            warnings.append(f"Resolution {v.width}x{v.height} not divisible by 8.")
        return warnings
