"""Async SSH client wrapper using asyncssh."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import asyncssh

from config.schema import RemoteConfig
from utils.log import get_logger

log = get_logger(__name__)


@dataclass
class CommandResult:
    """Result of a remote command execution."""
    stdout: str
    stderr: str
    exit_status: int
    command: str

    @property
    def ok(self) -> bool:
        return self.exit_status == 0

    def raise_on_error(self, context: str = "") -> None:
        if not self.ok:
            msg = f"Remote command failed (exit {self.exit_status})"
            if context:
                msg = f"{context}: {msg}"
            msg += f"\n  cmd: {self.command}\n  stderr: {self.stderr[:500]}"
            raise RuntimeError(msg)


class SSHClient:
    """Async SSH client for RunPod pod communication.

    Usage::

        async with SSHClient(remote_cfg) as ssh:
            result = await ssh.run("nvidia-smi")
            print(result.stdout)
    """

    def __init__(self, config: RemoteConfig) -> None:
        self.config = config
        self._conn: Optional[asyncssh.SSHClientConnection] = None

    # ── Connection lifecycle ───────────────────────────────────────────────

    async def connect(self) -> None:
        """Establish SSH connection to the remote pod."""
        key_path = Path(self.config.ssh_key).expanduser()
        log.info(
            "Connecting to %s:%s as %s …",
            self.config.host,
            self.config.port,
            self.config.user,
        )
        self._conn = await asyncssh.connect(
            host=self.config.host,
            port=self.config.port,
            username=self.config.user,
            client_keys=[str(key_path)],
            known_hosts=None,  # RunPod pods have ephemeral host keys
            connect_timeout=30,
        )
        log.info("SSH connection established.")

    async def disconnect(self) -> None:
        """Close the SSH connection."""
        if self._conn is not None:
            self._conn.close()
            await self._conn.wait_closed()
            self._conn = None
            log.info("SSH connection closed.")

    async def __aenter__(self) -> SSHClient:
        await self.connect()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.disconnect()

    # ── Command execution ──────────────────────────────────────────────────

    def _ensure_connected(self) -> asyncssh.SSHClientConnection:
        if self._conn is None:
            raise RuntimeError("SSH client is not connected. Use `async with` or call connect().")
        return self._conn

    async def run(
        self,
        command: str,
        *,
        cwd: Optional[str] = None,
        env: Optional[dict[str, str]] = None,
        timeout: Optional[float] = None,
        check: bool = False,
    ) -> CommandResult:
        """Execute a command on the remote host.

        Args:
            command: Shell command string.
            cwd: Working directory on remote (prepends ``cd <cwd> &&``).
            env: Extra environment variables.
            timeout: Seconds before the command is killed.
            check: If True, raise on non-zero exit.

        Returns:
            CommandResult with stdout, stderr, exit_status.
        """
        conn = self._ensure_connected()

        # Build full command
        parts: list[str] = []
        if env:
            exports = " ".join(f'{k}="{v}"' for k, v in env.items())
            parts.append(f"export {exports}")
        if cwd:
            parts.append(f"cd {cwd}")
        parts.append(command)
        full_cmd = " && ".join(parts)

        log.debug("SSH exec: %s", full_cmd[:200])
        try:
            result = await asyncio.wait_for(
                conn.run(full_cmd, check=False),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            raise TimeoutError(f"Command timed out after {timeout}s: {command[:100]}")

        cmd_result = CommandResult(
            stdout=result.stdout or "",
            stderr=result.stderr or "",
            exit_status=result.exit_status or 0,
            command=full_cmd,
        )

        if check:
            cmd_result.raise_on_error()

        return cmd_result

    async def run_stream(
        self,
        command: str,
        *,
        cwd: Optional[str] = None,
        callback: Optional[object] = None,
    ) -> CommandResult:
        """Execute a command and stream stdout line-by-line via callback.

        Falls back to buffered execution — streaming callback receives
        each line as it becomes available.
        """
        conn = self._ensure_connected()

        full_cmd = command
        if cwd:
            full_cmd = f"cd {cwd} && {command}"

        log.debug("SSH stream exec: %s", full_cmd[:200])

        process = await conn.create_process(full_cmd)
        stdout_lines: list[str] = []
        stderr_lines: list[str] = []

        async def _read_stdout() -> None:
            assert process.stdout is not None
            async for line in process.stdout:
                line_str = line.rstrip("\n")
                stdout_lines.append(line_str)
                if callback and callable(callback):
                    callback(line_str)
                else:
                    log.info("[remote] %s", line_str)

        async def _read_stderr() -> None:
            assert process.stderr is not None
            async for line in process.stderr:
                stderr_lines.append(line.rstrip("\n"))

        await asyncio.gather(_read_stdout(), _read_stderr())
        await process.wait()

        return CommandResult(
            stdout="\n".join(stdout_lines),
            stderr="\n".join(stderr_lines),
            exit_status=process.exit_status or 0,
            command=full_cmd,
        )

    # ── File transfer ──────────────────────────────────────────────────────

    async def upload(
        self,
        local_path: str | Path,
        remote_path: str,
    ) -> None:
        """Upload a local file/directory to the remote host via SCP."""
        conn = self._ensure_connected()
        log.info("Uploading %s → %s", local_path, remote_path)
        await asyncssh.scp(str(local_path), (conn, remote_path))

    async def download(
        self,
        remote_path: str,
        local_path: str | Path,
    ) -> None:
        """Download a remote file/directory to the local host via SCP."""
        conn = self._ensure_connected()
        local = Path(local_path)
        local.parent.mkdir(parents=True, exist_ok=True)
        log.info("Downloading %s → %s", remote_path, local)
        await asyncssh.scp((conn, remote_path), str(local))
