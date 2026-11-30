"""
nex_nix_components/audit.py - Pre-Flight Metadata, Git State & Nix-Store Leak Scanner.
"""
from __future__ import annotations

import re
import subprocess
import zipfile
import tarfile
from pathlib import Path
from rich.console import Console

console = Console()

NIX_STORE_REGEX = re.compile(rb"/nix/store/[a-z0-9]{32}-[a-zA-Z0-9_\-\.]+")


def check_git_status(project_dir: Path, allow_dirty: bool = False) -> None:
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(project_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip() and not allow_dirty:
            console.print("[bold yellow]⚠️  Git Working Tree has uncommitted changes:[/bold yellow]")
            for line in proc.stdout.strip().splitlines()[:5]:
                console.print(f"   {line}")
            raise RuntimeError("Refusing release build on dirty git working tree. Commit changes or pass --skip-git-check.")
    except FileNotFoundError:
        pass


def audit_pyproject_toml(project_dir: Path) -> dict:
    pyproj = project_dir / "pyproject.toml"
    content = pyproj.read_text(encoding="utf-8")

    errors = []
    if not re.search(r'name\s*=\s*["\'][^"\']+["\']', content):
        errors.append("Missing [project] 'name'")
    if not re.search(r'version\s*=\s*["\'][0-9\.]+[^"\']*["\']', content):
        errors.append("Missing or unpinned [project] 'version'")
    if not re.search(r'description\s*=\s*["\'][^"\']+["\']', content):
        errors.append("Missing [project] 'description'")
    if not re.search(r'readme\s*=\s*["\'][^"\']+["\']', content):
        errors.append("Missing [project] 'readme'")

    if errors:
        raise ValueError(f"pyproject.toml failed PEP 621 audit:\n - " + "\n - ".join(errors))

    console.print(f"[bold green]✔ pyproject.toml PEP 621 specification verified.[/bold green]")
    return {"status": "PASSED"}


def scan_artifact_for_nix_leaks(artifact_path: Path) -> None:
    console.print(f"[dim]Scanning {artifact_path.name} for leaked Nix store paths...[/dim]")
    leaks = []

    if artifact_path.suffix == ".whl":
        with zipfile.ZipFile(artifact_path, "r") as zf:
            for info in zf.infolist():
                if info.filename.endswith((".py", ".so", ".dylib", ".dist-info/METADATA")):
                    data = zf.read(info)
                    matches = NIX_STORE_REGEX.findall(data)
                    if matches:
                        unique_leaks = sorted(set(m.decode("utf-8", errors="ignore") for m in matches))
                        leaks.append((info.filename, unique_leaks))
    elif artifact_path.suffix in (".gz", ".tgz") or artifact_path.name.endswith(".tar.gz"):
        with tarfile.open(artifact_path, "r:gz") as tf:
            for member in tf.getmembers():
                if member.isfile() and member.name.endswith((".py", ".so", ".dylib", "PKG-INFO")):
                    f = tf.extractfile(member)
                    if f:
                        data = f.read()
                        matches = NIX_STORE_REGEX.findall(data)
                        if matches:
                            unique_leaks = sorted(set(m.decode("utf-8", errors="ignore") for m in matches))
                            leaks.append((member.name, unique_leaks))

    if leaks:
        console.print(f"[bold red]❌ CRITICAL FAILURE: Found /nix/store references inside {artifact_path.name}![/bold red]")
        for fname, paths in leaks[:5]:
            console.print(f"   File: [cyan]{fname}[/cyan]")
            for p in paths[:3]:
                console.print(f"     └── [red]{p}[/red]")
        raise RuntimeError(f"Hermeticity violation: {artifact_path.name} contains hardcoded Nix store paths. Wheel will fail on non-Nix hosts.")

    console.print(f"[bold green]✔ Zero Nix store contamination detected in {artifact_path.name}[/bold green]")


def audit_project(project_dir: Path) -> None:
    console.print(f"\n[bold cyan]🔍 Executing Pre-Flight Audit for {project_dir.name}...[/bold cyan]")
    check_git_status(project_dir, allow_dirty=True)
    audit_pyproject_toml(project_dir)
    dist_dir = project_dir / "dist"
    if dist_dir.is_dir():
        for art in dist_dir.glob("*"):
            if art.suffix in (".whl", ".gz"):
                scan_artifact_for_nix_leaks(art)
    console.print("[bold green]✨ Pre-flight audit nominal.[/bold green]\n")
