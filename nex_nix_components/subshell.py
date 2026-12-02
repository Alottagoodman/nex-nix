"""
nex_nix_components/subshell.py - JIT Nix Sub-Shell Spawner & Flake Profile Runner.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import List, Optional
from rich.console import Console

console = Console()

try:
    import nex_box
    HAS_NEX_BOX = True
except ImportError:
    HAS_NEX_BOX = False


def _execute_subshell(
    full_cmd: List[str],
    target_cwd: str,
    sandbox: bool,
    timeout: int,
    stream_output: bool,
) -> subprocess.CompletedProcess[str]:
    if sandbox and HAS_NEX_BOX:
        console.print("[yellow]🔒 Wrapping sub-shell in nex-box APFS CoW sandbox...[/yellow]")
        outcome = nex_box.run(
            command=full_cmd,
            cwd=target_cwd,
            commit=False,
            timeout_ms=timeout * 1000,
        )
        if stream_output:
            if outcome.stdout:
                sys.stdout.write(outcome.stdout)
            if outcome.stderr:
                sys.stderr.write(outcome.stderr)
        return subprocess.CompletedProcess(
            args=full_cmd,
            returncode=outcome.exit_code,
            stdout=outcome.stdout,
            stderr=outcome.stderr,
        )

    if stream_output:
        return subprocess.run(full_cmd, cwd=target_cwd, text=True, timeout=timeout)

    return subprocess.run(
        full_cmd,
        cwd=target_cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def run_with_packages(
    packages: List[str],
    command: List[str],
    cwd: Optional[Path] = None,
    sandbox: bool = False,
    timeout: int = 120,
    stream_output: bool = False,
) -> subprocess.CompletedProcess[str]:
    target_cwd = str(cwd.resolve()) if cwd else os.getcwd()
    nix_pkgs_args = [f"nixpkgs#{pkg}" for pkg in packages]
    full_cmd = ["nix", "shell", *nix_pkgs_args, "--command", *command]

    console.print(f"[bold cyan]⚡ Spawning JIT Nix Sub-Shell with:[/bold cyan] {', '.join(packages)}")
    console.print(f"[dim]Command: {' '.join(command)}[/dim]")
    return _execute_subshell(full_cmd, target_cwd, sandbox, timeout, stream_output)


def run_in_flake_profile(
    profile_name: str,
    command: List[str],
    flake_dir: Optional[Path] = None,
    cwd: Optional[Path] = None,
    sandbox: bool = False,
    timeout: int = 120,
    stream_output: bool = False,
) -> subprocess.CompletedProcess[str]:
    target_flake = str(flake_dir.resolve()) if flake_dir else os.getcwd()
    target_cwd = str(cwd.resolve()) if cwd else os.getcwd()
    full_cmd = ["nix", "develop", f"{target_flake}#{profile_name}", "--command", *command]

    console.print(f"[bold cyan]⚡ Entering Flake devShell profile:[/bold cyan] [bold magenta]#{profile_name}[/bold magenta]")
    return _execute_subshell(full_cmd, target_cwd, sandbox, timeout, stream_output)