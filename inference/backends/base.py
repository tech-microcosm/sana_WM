"""Abstract base class for inference backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

from config.schema import InferenceConfig


class BaseBackend(ABC):
    """Interface that all inference backends must implement.

    This enables future extension to ComfyUI, diffusers, or custom pipelines
    without changing the orchestration layer.
    """

    name: str = "base"

    def __init__(self, config: InferenceConfig) -> None:
        self.config = config

    @abstractmethod
    def build_command(self, model_path: Optional[str] = None) -> str:
        """Return the shell command to run inference on the remote pod."""
        ...

    @abstractmethod
    def get_remote_setup_commands(self) -> list[str]:
        """Return any backend-specific setup commands (pip installs, etc.)."""
        ...

    def get_output_extensions(self) -> list[str]:
        """File extensions this backend produces."""
        return ["mp4"]

    def validate_config(self) -> list[str]:
        """Return a list of validation warnings (empty = all good)."""
        return []
