"""Remote model download and management."""

from __future__ import annotations

from config.schema import ModelConfig, RemoteConfig
from remote.executor import RemoteExecutor
from utils.log import get_logger

log = get_logger(__name__)

# Known SANA model repo mappings
_MODEL_REPOS: dict[str, str] = {
    "sana_video_1.6b": "Efficient-Large-Model/Sana_1600M_1024px_BF16_diffusers",
    "sana_video_4.8b": "Efficient-Large-Model/Sana_1600M_1024px_BF16_diffusers",
    "sana_video_1.6b_distilled": "Efficient-Large-Model/Sana_1600M_1024px_BF16_diffusers",
    "sana_video_4.8b_distilled": "Efficient-Large-Model/Sana_1600M_1024px_BF16_diffusers",
    "sana_wm_2.6b": "Efficient-Large-Model/SANA-WM_bidirectional",
    "sana_wm_2.6b_distilled": "Efficient-Large-Model/SANA-WM_bidirectional",
}


class ModelManager:
    """Handles model downloading and caching on the remote pod."""

    def __init__(
        self,
        executor: RemoteExecutor,
        model_config: ModelConfig,
        remote_config: RemoteConfig,
    ) -> None:
        self.executor = executor
        self.model = model_config
        self.remote = remote_config
        self.models_dir = f"{remote_config.workspace}/models"

    async def ensure_model(self) -> str:
        """Download the model if not already cached. Returns the remote model path."""
        repo_id = self.model.repo_id or _MODEL_REPOS.get(self.model.variant, "")
        if not repo_id:
            raise ValueError(f"Unknown model variant and no repo_id: {self.model.variant}")

        model_path = f"{self.models_dir}/{repo_id.replace('/', '_')}"

        # Check if already downloaded
        result = await self.executor.run(f"test -d {model_path} && echo exists")
        if "exists" in result.stdout:
            log.info("Model already cached at %s", model_path)
            return model_path

        log.info("Downloading model %s → %s …", repo_id, model_path)
        await self.executor.run_checked(
            f"mkdir -p {self.models_dir}",
            context="mkdir models",
        )

        # Use huggingface_hub snapshot_download for robust downloading
        env_parts: list[str] = []
        if self.remote.hf_token:
            env_parts.append(f'HF_TOKEN="{self.remote.hf_token}"')
        env_prefix = " ".join(env_parts)

        revision_arg = ""
        if self.model.revision:
            revision_arg = f', revision="{self.model.revision}"'

        download_cmd = (
            f'{env_prefix} python3 -c "'
            f"from huggingface_hub import snapshot_download; "
            f"snapshot_download("
            f"repo_id='{repo_id}'{revision_arg}, "
            f"local_dir='{model_path}', "
            f"local_dir_use_symlinks=False"
            f')"'
        )

        await self.executor.run_checked(
            download_cmd,
            context=f"model download ({repo_id})",
            timeout=1800,  # 30 min timeout for large models
        )

        log.info("Model download complete: %s", model_path)
        return model_path

    async def list_cached_models(self) -> list[str]:
        """List models already cached on the remote pod."""
        result = await self.executor.run(
            f"ls -1 {self.models_dir} 2>/dev/null || echo '(empty)'"
        )
        models = [
            line.strip()
            for line in result.stdout.splitlines()
            if line.strip() and line.strip() != "(empty)"
        ]
        return models

    async def clear_cache(self, model_name: str | None = None) -> None:
        """Remove cached models. If *model_name* is None, clear all."""
        if model_name:
            target = f"{self.models_dir}/{model_name}"
            log.warning("Removing cached model: %s", target)
            await self.executor.run_checked(f"rm -rf {target}", context="clear model")
        else:
            log.warning("Clearing entire model cache at %s", self.models_dir)
            await self.executor.run_checked(
                f"rm -rf {self.models_dir}", context="clear all models"
            )
