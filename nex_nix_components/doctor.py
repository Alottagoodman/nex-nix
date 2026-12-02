"""
nex_nix_components/doctor.py - Substrate & Hermeticity Environment Diagnostics.
"""
from __future__ import annotations

import os
import platform
import shutil
from rich.console import Console

from .builder import get_sanitized_build_env

console = Console()


def run_doctor() -> dict[str, bool]:
    console.print("\n[bold cyan]🩺 NEX-NIX SUBSTRATE DIAGNOSTICS[/bold cyan]")
    checks = {
        "nix": shutil.which("nix") is not None,
        "uv": shutil.which("uv") is not None,
        "twine": shutil.which("twine") is not None,
        "git": shutil.which("git") is not None,
        "otool_or_readelf": (
            shutil.which("otool") is not None if platform.system() == "Darwin" else shutil.which("readelf") is not None
        ),
    }
    for name, ok in checks.items():
        mark = "[bold green]✔[/bold green]" if ok else "[bold yellow]⚠[/bold yellow]"
        console.print(f"  {mark} {name}: {'AVAILABLE' if ok else 'MISSING'}")

    active_nix_vars = sorted(k for k in os.environ if k.startswith("NIX_") or k in ("CFLAGS", "LDFLAGS", "DYLD_FALLBACK_LIBRARY_PATH"))
    sanitized = get_sanitized_build_env()
    console.print(f"  [dim]Active host Nix/compiler env vars: {len(active_nix_vars)} (all neutralized during `nex-nix build`)[/dim]")
    console.print(f"  [dim]Sanitized build env var count: {len(sanitized)}[/dim]\n")
    return checks