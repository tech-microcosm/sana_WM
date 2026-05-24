"""Project path management for SANA-WM."""

from __future__ import annotations

from pathlib import Path


class ProjectPaths:
    """Centralised access to all project directories."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or Path(__file__).resolve().parent.parent).resolve()

    @property
    def config_dir(self) -> Path:
        return self.root / "config"

    @property
    def prompts_dir(self) -> Path:
        return self.root / "prompts"

    @property
    def scripts_dir(self) -> Path:
        return self.root / "scripts"

    @property
    def outputs_dir(self) -> Path:
        return self.root / "outputs"

    @property
    def remote_dir(self) -> Path:
        return self.root / "remote"

    @property
    def utils_dir(self) -> Path:
        return self.root / "utils"

    def ensure_dirs(self) -> None:
        """Create all project directories if they don't exist."""
        for d in [
            self.config_dir,
            self.prompts_dir,
            self.scripts_dir,
            self.outputs_dir,
        ]:
            d.mkdir(parents=True, exist_ok=True)
