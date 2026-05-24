"""End-to-end inference orchestration runner."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from config.schema import InferenceConfig
from inference.command import CommandBuilder
from remote.ssh import SSHClient
from remote.executor import RemoteExecutor
from remote.environment import EnvironmentManager
from remote.models import ModelManager
from remote.sync import OutputSync
from utils.log import get_logger

log = get_logger(__name__)


class InferenceRunner:
    """Orchestrates the full inference lifecycle:

    1. Connect to remote pod via SSH
    2. (Optional) Set up environment
    3. Download / verify model
    4. Generate and execute inference command
    5. Sync outputs back to local machine
    """

    def __init__(self, config: InferenceConfig) -> None:
        self.config = config

    async def run(
        self,
        *,
        setup_env: bool = False,
        skip_model_download: bool = False,
        dry_run: bool = False,
    ) -> list[Path]:
        """Execute the full inference pipeline.

        Args:
            setup_env: Run full environment setup before inference.
            skip_model_download: Skip model download step.
            dry_run: Only print the command without executing.

        Returns:
            List of local output file paths.
        """
        cfg = self.config

        # Build command first (doesn't need SSH)
        builder = CommandBuilder(cfg)

        # For dry-run, just build and show the command without SSH connection
        if dry_run:
            # Simulate paths without actually connecting
            model_path = f"/workspace/models/{cfg.model.repo_id.replace('/', '_')}" if cfg.model.repo_id else None
            remote_image_path = None
            remote_trajectory_path = None
            
            if cfg.video.input_image:
                remote_image_path = f"{cfg.remote.inputs_dir}/{Path(cfg.video.input_image).name}"
            
            if cfg.video.camera_trajectory and cfg.video.camera_trajectory.trajectory_file:
                remote_trajectory_path = f"{cfg.remote.inputs_dir}/{Path(cfg.video.camera_trajectory.trajectory_file).name}"
            
            cmd = builder.build(model_path=model_path, input_image=remote_image_path, trajectory_path=remote_trajectory_path)
            log.info("DRY RUN — would execute:\n%s", cmd)
            log.info("\nNote: All processing happens on remote GPU pod (%s:%s)", cfg.remote.host, cfg.remote.port)
            log.info("Local machine only sends commands and downloads results.")
            return []

        async with SSHClient(cfg.remote) as ssh:
            executor = RemoteExecutor(ssh)

            # Step 1: Environment setup
            if setup_env:
                env_mgr = EnvironmentManager(executor, cfg.remote)
                await env_mgr.full_setup()
                checks = await env_mgr.verify()
                log.info("Environment verification: %s", checks)

            # Step 2: Model download
            model_path: Optional[str] = None
            if not skip_model_download:
                model_mgr = ModelManager(executor, cfg.model, cfg.remote)
                model_path = await model_mgr.ensure_model()

            # Step 2.5: Upload input image if specified
            remote_image_path: Optional[str] = None
            if cfg.video.input_image:
                local_img = Path(cfg.video.input_image)
                if not local_img.exists():
                    raise FileNotFoundError(f"Input image not found: {local_img}")
                
                await executor.run(f"mkdir -p {cfg.remote.inputs_dir}")
                remote_image_path = f"{cfg.remote.inputs_dir}/{local_img.name}"
                log.info("Uploading input image: %s → %s", local_img, remote_image_path)
                await ssh.upload(local_img, remote_image_path)

            # Step 2.6: Upload camera trajectory if specified (SANA-WM)
            remote_trajectory_path: Optional[str] = None
            if cfg.video.camera_trajectory and cfg.video.camera_trajectory.trajectory_file:
                local_traj = Path(cfg.video.camera_trajectory.trajectory_file)
                if not local_traj.exists():
                    raise FileNotFoundError(f"Trajectory file not found: {local_traj}")
                
                await executor.run(f"mkdir -p {cfg.remote.inputs_dir}")
                remote_trajectory_path = f"{cfg.remote.inputs_dir}/{local_traj.name}"
                log.info("Uploading camera trajectory: %s → %s", local_traj, remote_trajectory_path)
                await ssh.upload(local_traj, remote_trajectory_path)

            # Step 3: Generate inference command
            cmd = builder.build(model_path=model_path, input_image=remote_image_path, trajectory_path=remote_trajectory_path)

            # Ensure output directory exists
            await executor.run(f"mkdir -p {cfg.output.remote_dir}")

            # Step 4: Execute inference
            log.info("Starting inference …")
            result = await ssh.run_stream(cmd)

            if not result.ok:
                log.error("Inference failed (exit %d):\n%s", result.exit_status, result.stderr[:1000])
                raise RuntimeError(f"Inference failed with exit code {result.exit_status}")

            log.info("Inference completed successfully.")

            # Step 5: Sync outputs
            downloaded: list[Path] = []
            if cfg.output.sync_after_inference:
                syncer = OutputSync(ssh, cfg.output, cfg.remote)
                downloaded = await syncer.sync_outputs()
                log.info("Synced %d files to %s", len(downloaded), cfg.output.local_dir)

            return downloaded

    async def setup_only(self) -> dict[str, str]:
        """Run environment setup and verification without inference."""
        cfg = self.config
        async with SSHClient(cfg.remote) as ssh:
            executor = RemoteExecutor(ssh)
            env_mgr = EnvironmentManager(executor, cfg.remote)
            await env_mgr.full_setup()
            return await env_mgr.verify()

    async def sync_only(self) -> list[Path]:
        """Sync outputs without running inference."""
        cfg = self.config
        async with SSHClient(cfg.remote) as ssh:
            syncer = OutputSync(ssh, cfg.output, cfg.remote)
            return await syncer.sync_outputs()
