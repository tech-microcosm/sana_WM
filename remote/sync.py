"""Output synchronization from remote pod to local machine."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from typing import Optional

from config.schema import OutputConfig, RemoteConfig
from remote.ssh import SSHClient
from utils.log import get_logger

log = get_logger(__name__)


class OutputSync:
    """Handles synchronization of generated outputs from remote to local."""

    def __init__(
        self,
        ssh: SSHClient,
        output_config: OutputConfig,
        remote_config: RemoteConfig,
    ) -> None:
        self.ssh = ssh
        self.output = output_config
        self.remote = remote_config

    async def sync_outputs(
        self,
        *,
        pattern: str = "*",
        delete_remote: bool = False,
    ) -> list[Path]:
        """Download generated files from remote to local output directory.

        Uses rsync if available, falling back to scp.

        Returns:
            List of local paths for downloaded files.
        """
        local_dir = Path(self.output.local_dir)
        local_dir.mkdir(parents=True, exist_ok=True)

        remote_dir = self.output.remote_dir

        # List remote output files
        result = await self.ssh.run(
            f"ls -1 {remote_dir}/{pattern} 2>/dev/null || echo '(empty)'"
        )
        files = [
            f.strip()
            for f in result.stdout.splitlines()
            if f.strip() and f.strip() != "(empty)"
        ]

        if not files:
            log.info("No output files found on remote.")
            return []

        log.info("Found %d output files to sync.", len(files))

        downloaded: list[Path] = []

        # Try rsync first (preferred — handles resume, delta, etc.)
        if await self._has_rsync():
            downloaded = await self._rsync_download(remote_dir, local_dir, pattern)
        else:
            # Fallback to scp via asyncssh
            for remote_file in files:
                fname = Path(remote_file).name
                local_file = local_dir / fname
                await self.ssh.download(remote_file, local_file)
                downloaded.append(local_file)
                log.info("Downloaded: %s", local_file)

        if delete_remote and files:
            log.info("Cleaning up remote outputs …")
            await self.ssh.run(f"rm -f {remote_dir}/{pattern}")

        return downloaded

    async def _has_rsync(self) -> bool:
        """Check if rsync is available locally."""
        try:
            proc = await asyncio.create_subprocess_exec(
                "which", "rsync",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.wait()
            return proc.returncode == 0
        except FileNotFoundError:
            return False

    async def _rsync_download(
        self,
        remote_dir: str,
        local_dir: Path,
        pattern: str,
    ) -> list[Path]:
        """Use rsync over SSH for efficient file transfer."""
        key_path = Path(self.remote.ssh_key).expanduser()
        ssh_cmd = f"ssh -p {self.remote.port} -i {key_path} -o StrictHostKeyChecking=no"

        rsync_src = f"{self.remote.user}@{self.remote.host}:{remote_dir}/"
        rsync_cmd = [
            "rsync",
            "-avz",
            "--progress",
            "-e", ssh_cmd,
            rsync_src,
            str(local_dir) + "/",
        ]

        log.info("Running rsync: %s", " ".join(rsync_cmd))

        proc = await asyncio.create_subprocess_exec(
            *rsync_cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            log.error("rsync failed: %s", stderr.decode())
            raise RuntimeError(f"rsync failed with exit code {proc.returncode}")

        log.info("rsync complete.")

        # Return list of local files
        return sorted(local_dir.glob(pattern))

    async def sync_single_file(
        self,
        remote_path: str,
        local_path: Path | str,
    ) -> Path:
        """Download a specific file from remote."""
        local = Path(local_path)
        local.parent.mkdir(parents=True, exist_ok=True)
        await self.ssh.download(remote_path, local)
        log.info("Downloaded: %s → %s", remote_path, local)
        return local
