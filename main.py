#!/usr/bin/env python3
"""SANA-WM Orchestration Framework — CLI entrypoint.

Usage:
    python main.py setup  --config <yaml>
    python main.py infer  --config <yaml> [--dry-run] [--prompt "..."] [--seed N]
    python main.py sync   --config <yaml>
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is on sys.path for imports
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import click

from config.loader import load_config, load_remote_config
from inference.runner import InferenceRunner
from utils.async_helpers import run_sync
from utils.log import setup_logging, get_logger

log = get_logger(__name__)


# ── CLI Group ──────────────────────────────────────────────────────────────────

@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging.")
@click.option("--log-file", type=click.Path(), default=None, help="Log to file.")
def cli(verbose: bool, log_file: str | None) -> None:
    """SANA-WM: Local-to-remote inference orchestration for SANA Video models."""
    level = "DEBUG" if verbose else "INFO"
    lf = Path(log_file) if log_file else None
    setup_logging(level=level, log_file=lf)


# ── Setup Command ─────────────────────────────────────────────────────────────

@cli.command()
@click.option("--config", "-c", required=True, type=click.Path(exists=True), help="YAML config file.")
@click.option("--verify-only", is_flag=True, help="Only run verification, skip setup.")
@click.option("--skip-apt", is_flag=True, help="Skip apt package installation.")
@click.option("--host", default=None, help="Override remote host.")
@click.option("--port", type=int, default=None, help="Override remote SSH port.")
def setup(config: str, verify_only: bool, skip_apt: bool, host: str | None, port: int | None) -> None:
    """Set up the remote RunPod pod environment."""
    overrides: dict = {}
    if host:
        overrides.setdefault("remote", {})["host"] = host
    if port:
        overrides.setdefault("remote", {})["port"] = port
    cfg = load_config(config, overrides=overrides if overrides else None)

    async def _run() -> None:
        runner = InferenceRunner(cfg)
        if verify_only:
            from remote.ssh import SSHClient
            from remote.executor import RemoteExecutor
            from remote.environment import EnvironmentManager

            async with SSHClient(cfg.remote) as ssh:
                executor = RemoteExecutor(ssh)
                env_mgr = EnvironmentManager(executor, cfg.remote)
                checks = await env_mgr.verify()
                for k, v in checks.items():
                    click.echo(f"  {k}: {v}")
        else:
            from remote.ssh import SSHClient
            from remote.executor import RemoteExecutor
            from remote.environment import EnvironmentManager

            async with SSHClient(cfg.remote) as ssh:
                executor = RemoteExecutor(ssh)
                env_mgr = EnvironmentManager(executor, cfg.remote)
                await env_mgr.full_setup(skip_apt=skip_apt)
                checks = await env_mgr.verify()
                click.echo("Environment ready:")
                for k, v in checks.items():
                    click.echo(f"  {k}: {v}")

    run_sync(_run())


# ── Inference Command ─────────────────────────────────────────────────────────

@cli.command()
@click.option("--config", "-c", required=True, type=click.Path(exists=True), help="YAML config file.")
@click.option("--dry-run", is_flag=True, help="Print command without executing.")
@click.option("--setup-env", is_flag=True, help="Run environment setup before inference.")
@click.option("--skip-model-download", is_flag=True, help="Skip model download step.")
@click.option("--prompt", "-p", default=None, help="Override prompt from config.")
@click.option("--seed", "-s", type=int, default=None, help="Override seed.")
@click.option("--input-image", "-i", type=click.Path(exists=True), default=None, help="Override input image path.")
@click.option("--host", default=None, help="Override remote host.")
@click.option("--port", type=int, default=None, help="Override remote SSH port.")
def infer(
    config: str,
    dry_run: bool,
    setup_env: bool,
    skip_model_download: bool,
    prompt: str | None,
    seed: int | None,
    input_image: str | None,
    host: str | None,
    port: int | None,
) -> None:
    """Run SANA video inference on the remote pod."""
    overrides: dict = {}
    if prompt:
        overrides["prompt"] = prompt
    if seed is not None:
        overrides.setdefault("sampling", {})["seed"] = seed
    if input_image:
        overrides.setdefault("video", {})["input_image"] = input_image
    if host:
        overrides.setdefault("remote", {})["host"] = host
    if port:
        overrides.setdefault("remote", {})["port"] = port

    cfg = load_config(config, overrides=overrides if overrides else None)

    async def _run() -> None:
        runner = InferenceRunner(cfg)
        outputs = await runner.run(
            setup_env=setup_env,
            skip_model_download=skip_model_download,
            dry_run=dry_run,
        )
        if outputs:
            click.echo(f"\nGenerated {len(outputs)} output(s):")
            for p in outputs:
                click.echo(f"  {p}")
        elif not dry_run:
            click.echo("Inference complete (no local outputs synced).")

    run_sync(_run())


# ── Sync Command ──────────────────────────────────────────────────────────────

@cli.command()
@click.option("--config", "-c", required=True, type=click.Path(exists=True), help="YAML config file.")
@click.option("--pattern", default="*", help="Glob pattern for files to sync.")
@click.option("--delete-remote", is_flag=True, help="Delete remote files after sync.")
def sync(config: str, pattern: str, delete_remote: bool) -> None:
    """Sync outputs from remote pod to local machine."""
    cfg = load_config(config)

    async def _run() -> None:
        from remote.ssh import SSHClient
        from remote.sync import OutputSync

        async with SSHClient(cfg.remote) as ssh:
            syncer = OutputSync(ssh, cfg.output, cfg.remote)
            files = await syncer.sync_outputs(pattern=pattern, delete_remote=delete_remote)
            click.echo(f"Synced {len(files)} file(s):")
            for f in files:
                click.echo(f"  {f}")

    run_sync(_run())


# ── GPU Check Command ─────────────────────────────────────────────────────────

@cli.command(name="gpu-check")
@click.option("--config", "-c", required=True, type=click.Path(exists=True), help="YAML config file.")
@click.option("--host", default=None, help="Override remote host.")
@click.option("--port", type=int, default=None, help="Override remote SSH port.")
def gpu_check(config: str, host: str | None, port: int | None) -> None:
    """Quick GPU status check on the remote pod."""
    overrides: dict = {}
    if host:
        overrides.setdefault("remote", {})["host"] = host
    if port:
        overrides.setdefault("remote", {})["port"] = port
    cfg = load_config(config, overrides=overrides if overrides else None)

    async def _run() -> None:
        from remote.ssh import SSHClient
        from remote.executor import RemoteExecutor

        async with SSHClient(cfg.remote) as ssh:
            executor = RemoteExecutor(ssh)
            gpu_info = await executor.check_gpu()
            disk_info = await executor.check_disk()
            click.echo(f"GPU:  {gpu_info}")
            click.echo(f"Disk: {disk_info}")

    run_sync(_run())


# ── Entry ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    cli()
