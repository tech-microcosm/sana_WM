"""Remote environment setup for SANA inference on RunPod."""

from __future__ import annotations

from typing import Optional

from remote.executor import RemoteExecutor
from config.schema import RemoteConfig
from utils.log import get_logger

log = get_logger(__name__)

# Baseline system packages required on the remote pod
_APT_PACKAGES = [
    "git",
    "git-lfs",
    "ffmpeg",
    "libgl1",
    "libglib2.0-0",
]

# Python packages needed beyond what the PyTorch template provides
_PIP_PACKAGES = [
    "accelerate",
    "diffusers>=0.32.0",
    "transformers>=4.44.0",
    "sentencepiece",
    "protobuf",
    "safetensors",
    "huggingface_hub",
    "einops",
    "omegaconf",
    "decord",
    "imageio[ffmpeg]",
    "av",
]


class EnvironmentManager:
    """Manages the remote pod environment lifecycle."""

    def __init__(self, executor: RemoteExecutor, config: RemoteConfig) -> None:
        self.executor = executor
        self.config = config

    async def full_setup(self, *, skip_apt: bool = False) -> None:
        """Run the complete environment setup sequence."""
        log.info("Starting full remote environment setup …")
        if not skip_apt:
            await self.install_system_packages()
        await self.install_python_packages()
        await self.clone_sana_repo()
        await self.configure_hf_token()
        log.info("Remote environment setup complete.")

    async def install_system_packages(self) -> None:
        """Install required system-level packages via apt."""
        pkgs = " ".join(_APT_PACKAGES)
        log.info("Installing system packages: %s", pkgs)
        await self.executor.run_checked(
            f"apt-get update -qq && apt-get install -y -qq {pkgs}",
            context="apt install",
            timeout=120,
        )

    async def install_python_packages(self) -> None:
        """Install required Python packages via pip."""
        pkgs = " ".join(f'"{p}"' for p in _PIP_PACKAGES)
        log.info("Installing Python packages …")
        await self.executor.run_checked(
            f"pip install -q --break-system-packages {pkgs}",
            context="pip install",
            timeout=300,
        )

    async def clone_sana_repo(self) -> None:
        """Clone the SANA repository if not already present."""
        repo_dir = f"{self.config.workspace}/Sana"
        result = await self.executor.run(f"test -d {repo_dir} && echo exists")
        if "exists" in result.stdout:
            log.info("SANA repo already present at %s — pulling latest …", repo_dir)
            await self.executor.run_checked(
                "git pull --ff-only",
                cwd=repo_dir,
                context="git pull",
                timeout=60,
            )
        else:
            log.info("Cloning SANA repo …")
            await self.executor.run_checked(
                f"git clone --depth 1 {self.config.repo_url} {repo_dir}",
                context="git clone",
                timeout=120,
            )
        # Install SANA repo requirements if they exist
        result = await self.executor.run(f"test -f {repo_dir}/requirements.txt && echo exists")
        if "exists" in result.stdout:
            log.info("Installing SANA repo requirements …")
            await self.executor.run_checked(
                f"pip install -q --break-system-packages -r {repo_dir}/requirements.txt",
                context="sana requirements",
                timeout=300,
            )

    async def configure_hf_token(self) -> None:
        """Set up HuggingFace authentication on the remote host."""
        token = self.config.hf_token
        if not token:
            log.warning("No HF_TOKEN configured — gated model downloads may fail.")
            return
        log.info("Configuring HuggingFace token on remote …")
        await self.executor.run_checked(
            f'huggingface-cli login --token "{token}" --add-to-git-credential',
            context="hf login",
            timeout=30,
        )

    async def verify(self) -> dict[str, str]:
        """Run basic verification checks and return status dict."""
        checks: dict[str, str] = {}

        # Python version
        r = await self.executor.run("python3 --version")
        checks["python"] = r.stdout.strip()

        # PyTorch + CUDA
        r = await self.executor.run(
            'python3 -c "import torch; print(f\\"torch={torch.__version__} cuda={torch.cuda.is_available()} device={torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}\\")"'
        )
        checks["pytorch"] = r.stdout.strip()

        # GPU
        checks["gpu"] = await self.executor.check_gpu()

        # Disk
        checks["disk"] = await self.executor.check_disk()

        for k, v in checks.items():
            log.info("  %s: %s", k, v)

        return checks
