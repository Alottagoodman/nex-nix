"""
nex_nix_components/publisher.py - PyPI Publication & Direct Token Uploader.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from rich.console import Console

from .audit import check_git_status, audit_pyproject_toml
from .builder import build_package
from .sandbox import verify_package_in_scratch_env

console = Console()


def publish_pipeline(
    project_dir: Path,
    token: str | None = None,
    repository: str = "pypi",
    allow_dirty: bool = False,
) -> None:
    console.print(f"\n[bold magenta]{'=' * 80}[/bold magenta]")
    console.print(f"[bold white]🚀 NEX-NIX: INITIATING PRODUCTION RELEASE PIPELINE[/bold white]")
    console.print(f"[bold magenta]{'=' * 80}[/bold magenta]")

    check_git_status(project_dir, allow_dirty=allow_dirty)
    audit_pyproject_toml(project_dir)
    artifacts = build_package(project_dir, clean=True)
    verify_package_in_scratch_env(project_dir)

    console.print("[bold cyan]🔍 Verifying PyPI metadata rendering via twine check...[/bold cyan]")
    twine_bin = shutil.which("twine")
    check_cmd = [twine_bin, "check", "--strict", *[str(a) for a in artifacts]] if twine_bin else [sys.executable, "-m", "twine", "check", "--strict", *[str(a) for a in artifacts]]
    check_proc = subprocess.run(check_cmd, capture_output=True, text=True)
    if check_proc.returncode != 0:
        console.print(f"[bold red]❌ Twine Check Failed:[/bold red]\n{check_proc.stdout}\n{check_proc.stderr}")
        raise RuntimeError("Package metadata violates PyPI rendering standards.")
    console.print("[bold green]✔ Twine check passed: 100% compliant.[/bold green]")

    pypi_token = token or os.environ.get("PYPI_API_TOKEN") or os.environ.get("TWINE_PASSWORD")
    if not pypi_token:
        console.print(f"\n[bold yellow]ℹ️  No PYPI_API_TOKEN detected in environment.[/bold yellow]")
        console.print(f"   [white]To publish via GitHub OIDC Trusted Publishing (Recommended):[/white]")
        console.print(f"   1. git tag v<version>")
        console.print(f"   2. git push origin v<version>")
        console.print(f"   GitHub Actions will exchange OIDC tokens and release with PEP 740 provenance attestations.")
        return

    console.print(f"\n[bold green]📡 Uploading to {repository.upper()} via API Token...[/bold green]")
    upload_cmd = [
        sys.executable, "-m", "twine", "upload",
        "--repository", repository,
        "-u", "__token__",
        "-p", pypi_token,
        *[str(a) for a in artifacts],
    ]
    upload_proc = subprocess.run(upload_cmd, capture_output=True, text=True)
    if upload_proc.returncode != 0:
        console.print(f"[bold red]❌ Upload Failed:[/bold red]\n{upload_proc.stderr}")
        raise RuntimeError("PyPI upload failed.")

    console.print(f"\n[bold green]🏆 SUCCESS: Package successfully published to {repository.upper()}![/bold green]")
