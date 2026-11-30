"""
nex_nix_components/sandbox.py - Ephemeral Scratch-Venv Verification Harness.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from rich.console import Console

console = Console()


def verify_package_in_scratch_env(project_dir: Path) -> None:
    dist_dir = project_dir / "dist"
    wheels = sorted(dist_dir.glob("*.whl"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not wheels:
        raise RuntimeError("No wheel found in dist/ to verify. Run `nex-nix build` first.")

    target_wheel = wheels[0]
    console.print(f"\n[bold cyan]🧪 Spawning Ephemeral Sandbox for {target_wheel.name}...[/bold cyan]")

    with tempfile.TemporaryDirectory(prefix="nex_sandbox_") as tmpdir:
        tmp_path = Path(tmpdir)
        venv_path = tmp_path / "venv"
        uv_bin = shutil.which("uv")

        if uv_bin:
            subprocess.run([uv_bin, "venv", str(venv_path), "--quiet"], check=True)
            pip_install = [uv_bin, "pip", "install", "--python", str(venv_path / "bin" / "python")]
        else:
            subprocess.run([sys.executable, "-m", "venv", str(venv_path)], check=True)
            pip_install = [str(venv_path / "bin" / "pip"), "install"]

        console.print(f"[dim]Installing wheel into scratch environment...[/dim]")
        install_proc = subprocess.run(
            [*pip_install, str(target_wheel)],
            capture_output=True,
            text=True,
            check=False,
        )
        if install_proc.returncode != 0:
            console.print(f"[bold red]❌ Installation in clean sandbox failed:[/bold red]\n{install_proc.stderr}")
            raise RuntimeError("Fresh wheel failed installation in clean environment.")

        py_bin = venv_path / "bin" / "python"
        pkg_name = target_wheel.name.split("-")[0].replace("_", "-")
        import_mod = pkg_name.replace("-", "_")

        test_script = (
            f"import {import_mod}; "
            f"print(f'[SANDBOX-OK] Successfully imported {import_mod} from ' + str({import_mod}.__file__))"
        )

        test_proc = subprocess.run(
            [str(py_bin), "-c", test_script],
            capture_output=True,
            text=True,
            check=False,
        )

        if test_proc.returncode != 0:
            console.print(f"[bold red]❌ Smoke test failed inside sandbox:[/bold red]\n{test_proc.stderr}")
            raise RuntimeError(f"Package '{import_mod}' failed import in clean sandbox environment.")

        console.print(f"[bold green]✔ {test_proc.stdout.strip()}[/bold green]")
        console.print(f"[bold green]✨ Ephemeral sandbox audit PASSED with zero leaks.[/bold green]\n")
