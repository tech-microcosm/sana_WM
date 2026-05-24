"""Diffusers pipeline inference backend."""

from __future__ import annotations

from typing import Optional

from config.schema import InferenceConfig
from inference.backends.base import BaseBackend
from inference.command import CommandBuilder


class DiffusersBackend(BaseBackend):
    """Backend using HuggingFace diffusers SanaPipeline."""

    name = "diffusers"

    def __init__(self, config: InferenceConfig) -> None:
        super().__init__(config)
        self._builder = CommandBuilder(config)

    def build_command(self, model_path: Optional[str] = None) -> str:
        return self._builder._build_diffusers(model_path)

    def get_remote_setup_commands(self) -> list[str]:
        return [
            'pip install -q "diffusers>=0.32.0" "transformers>=4.44.0" accelerate sentencepiece',
        ]
