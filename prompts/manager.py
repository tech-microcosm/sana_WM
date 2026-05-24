"""Prompt loading and management."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Optional

from utils.log import get_logger

log = get_logger(__name__)


class PromptManager:
    """Load, list, and sample prompts from text files.

    Each .txt file in the prompts directory contains one prompt per line.
    """

    def __init__(self, prompts_dir: Path | str | None = None) -> None:
        self.prompts_dir = Path(prompts_dir or Path(__file__).parent / "examples")
        self._cache: dict[str, list[str]] = {}

    def _load_file(self, path: Path) -> list[str]:
        if path not in self._cache:
            lines = [
                line.strip()
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.strip().startswith("#")
            ]
            self._cache[str(path)] = lines
            log.debug("Loaded %d prompts from %s", len(lines), path.name)
        return self._cache[str(path)]

    def list_collections(self) -> list[str]:
        """Return names of available prompt collections."""
        return sorted(p.stem for p in self.prompts_dir.glob("*.txt"))

    def get_prompts(self, collection: str) -> list[str]:
        """Return all prompts from a named collection."""
        path = self.prompts_dir / f"{collection}.txt"
        if not path.exists():
            raise FileNotFoundError(f"Prompt collection not found: {path}")
        return self._load_file(path)

    def sample(
        self, collection: str, n: int = 1, seed: Optional[int] = None
    ) -> list[str]:
        """Randomly sample *n* prompts from a collection."""
        prompts = self.get_prompts(collection)
        rng = random.Random(seed)
        return rng.sample(prompts, min(n, len(prompts)))
