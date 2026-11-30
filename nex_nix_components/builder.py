"""
nex_nix_components/builder.py - Hermetic Package Builder outside Nix Store Paths.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from rich.console import Console

from .audit import scan_artifact_for_nix_leaks

console = Console()


def get_sanitized_build_env() -> dict[str, str]:
    env = dict(os.environ)
    for var in ["NIX_CFLAGS_COMPILE", "NIX_LDFLAGS", "NIX_ENFORCE_PURITY"]:
        env.pop(var, None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PIP_NO_BUILD_ISOLATION"] = "0"
    return env


def build_package(project_dir: Path, clean: bool = False) -> list[Path]:
    dist_dir = project_dir / "dist"
    if clean and dist_dir.exists():
        console.print("[dim]Cleaning existing dist/ directory...[/dim]")
        shutil.rmtree(dist_dir)

    dist_dir.mkdir(parents=True, exist_ok=True)
    env = get_sanitized_build_env()

    uv_bin = shutil.which("uv")
    if uv_bin:
        cmd = [uv_bin, "build", "--out-dir", str(dist_dir)]
        builder_name = "uv build"
    else:
        cmd = [sys.executable, "-m", "build", "--outdir", str(dist_dir)]
        builder_name = "python -m build"

    console.print(f"[bold cyan]🔨 Building package artifacts via {builder_name}...[/bold cyan]")
    proc = subprocess.run(cmd, cwd=str(project_dir), env=env, capture_output=True, text=True)

    if proc.returncode != 0:
        console.print(f"[bold red]❌ Build Failed:[/bold red]\n{proc.stderr}")
        raise RuntimeError(f"Package build failed with exit code {proc.returncode}")

    artifacts = [p for p in dist_dir.glob("*") if p.suffix in (".whl", ".gz")]
    if not artifacts:
        raise RuntimeError("Build finished but no .whl or .tar.gz artifacts were produced.")

    console.print(f"[bold green]✔ Built {len(artifacts)} artifact(s):[/bold green]")
    for art in artifacts:
        console.print(f"   └── {art.name} ({art.stat().st_size:,} bytes)")
        scan_artifact_for_nix_leaks(art)

    return artifacts
