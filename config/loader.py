"""YAML config loading and merging for SANA-WM."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from config.schema import InferenceConfig, RemoteConfig


def _deep_merge(base: dict, override: dict) -> dict:
    """Recursively merge *override* into *base* (mutates *base*)."""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def _load_yaml(path: Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_config(
    config_path: str | Path,
    overrides: dict[str, Any] | None = None,
) -> InferenceConfig:
    """Load an InferenceConfig from a YAML file with optional overrides.

    Environment variables from .env are loaded automatically and can
    populate ``remote.*`` fields via ``RUNPOD_*`` env vars.
    """
    load_dotenv()

    data = _load_yaml(Path(config_path))

    # Apply CLI / programmatic overrides
    if overrides:
        data = _deep_merge(data, overrides)

    # Inject env-var defaults for remote config if not set in YAML
    remote = data.setdefault("remote", {})
    remote.setdefault("host", os.getenv("RUNPOD_HOST", ""))
    remote.setdefault("port", int(os.getenv("RUNPOD_PORT", "22")))
    remote.setdefault("user", os.getenv("RUNPOD_USER", "root"))
    remote.setdefault("ssh_key", os.getenv("RUNPOD_SSH_KEY", "~/.ssh/id_ed25519"))
    remote.setdefault("hf_token", os.getenv("HF_TOKEN"))

    return InferenceConfig(**data)


def load_remote_config(
    config_path: str | Path | None = None,
) -> RemoteConfig:
    """Load just the RemoteConfig, useful for setup / sync commands."""
    load_dotenv()

    data: dict[str, Any] = {}
    if config_path is not None:
        full = _load_yaml(Path(config_path))
        data = full.get("remote", {})

    data.setdefault("host", os.getenv("RUNPOD_HOST", ""))
    data.setdefault("port", int(os.getenv("RUNPOD_PORT", "22")))
    data.setdefault("user", os.getenv("RUNPOD_USER", "root"))
    data.setdefault("ssh_key", os.getenv("RUNPOD_SSH_KEY", "~/.ssh/id_ed25519"))
    data.setdefault("hf_token", os.getenv("HF_TOKEN"))

    return RemoteConfig(**data)
