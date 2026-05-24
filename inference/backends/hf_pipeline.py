"""HuggingFace pipeline inference backend (extension hook)."""

from __future__ import annotations

from typing import Optional

from config.schema import InferenceConfig
from inference.backends.base import BaseBackend
from inference.command import CommandBuilder


class HFPipelineBackend(BaseBackend):
    """Backend using HuggingFace pipeline() API.

    Useful when official diffusers pipelines are not yet available
    and a custom_pipeline class is specified in config.
    """

    name = "hf_pipeline"

    def __init__(self, config: InferenceConfig) -> None:
        super().__init__(config)
        self._builder = CommandBuilder(config)

    def build_command(self, model_path: Optional[str] = None) -> str:
        return self._builder._build_hf_pipeline(model_path)

    def get_remote_setup_commands(self) -> list[str]:
        return [
            'pip install -q "diffusers>=0.32.0" "transformers>=4.44.0" accelerate',
        ]
