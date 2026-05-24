"""Inference backend registry for SANA-WM.

Backends provide hooks for ComfyUI, diffusers, and HuggingFace pipelines.
The native SANA backend is the primary path; others are extension hooks.
"""

from inference.backends.base import BaseBackend

__all__ = ["BaseBackend"]
