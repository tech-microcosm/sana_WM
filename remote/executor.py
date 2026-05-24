"""High-level remote command executor with retries and logging."""

from __future__ import annotations

from typing import Optional

from remote.ssh import SSHClient, CommandResult
from utils.async_helpers import async_retry
from utils.log import get_logger

log = get_logger(__name__)


class RemoteExecutor:
    """Wraps SSHClient with retry logic and structured logging."""

    def __init__(self, ssh: SSHClient) -> None:
        self.ssh = ssh
        self.workspace = ssh.config.workspace

    @async_retry(max_attempts=3, delay=2.0, exceptions=(RuntimeError, TimeoutError, OSError))
    async def run_checked(
        self,
        command: str,
        *,
        cwd: Optional[str] = None,
        timeout: Optional[float] = None,
        context: str = "",
    ) -> CommandResult:
        """Execute a command with auto-retry and error checking."""
        result = await self.ssh.run(
            command,
            cwd=cwd or self.workspace,
            timeout=timeout,
        )
        result.raise_on_error(context=context)
        return result

    async def run(
        self,
        command: str,
        *,
        cwd: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> CommandResult:
        """Execute a command without retry (for idempotent-unsafe ops)."""
        return await self.ssh.run(command, cwd=cwd or self.workspace, timeout=timeout)

    async def run_script(
        self,
        script_content: str,
        *,
        script_name: str = "run.sh",
        timeout: Optional[float] = None,
    ) -> CommandResult:
        """Upload and execute a bash script on the remote host."""
        remote_script = f"{self.workspace}/{script_name}"
        # Write script via heredoc
        write_cmd = f"cat > {remote_script} << 'SANA_SCRIPT_EOF'\n{script_content}\nSANA_SCRIPT_EOF"
        await self.ssh.run(write_cmd)
        await self.ssh.run(f"chmod +x {remote_script}")
        log.info("Executing remote script: %s", script_name)
        return await self.ssh.run(
            f"bash {remote_script}",
            cwd=self.workspace,
            timeout=timeout,
        )

    async def check_gpu(self) -> str:
        """Quick GPU health check — returns nvidia-smi output."""
        result = await self.run_checked(
            "nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader",
            context="GPU check",
            timeout=15,
        )
        log.info("GPU: %s", result.stdout.strip())
        return result.stdout.strip()

    async def check_disk(self) -> str:
        """Return disk usage summary for the workspace."""
        result = await self.run("df -h /workspace | tail -1")
        return result.stdout.strip()
