"""
nex_nix_components/audit.py - Pre-Flight Metadata, Git State & Structural Nix-Store Leak Scanner.
"""
from __future__ import annotations

import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path
from rich.console import Console

console = Console()

NIX_STORE_REGEX = re.compile(rb"/nix/store/[a-z0-9]{32}-[a-zA-Z0-9_\-\.]+")
_SCANNABLE_EXTS = (
    ".py", ".so", ".dylib", ".pyd", ".dll", ".toml", ".txt", ".cfg", ".ini",
    "METADATA", "WHEEL", "RECORD", "PKG-INFO",
)
_NATIVE_BINARY_EXTS = (".so", ".dylib", ".pyd", ".dll")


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
        raise ValueError("pyproject.toml failed PEP 621 audit:\n - " + "\n - ".join(errors))

    console.print("[bold green]✔ pyproject.toml PEP 621 specification verified.[/bold green]")
    return {"status": "PASSED"}


def _inspect_native_binary_headers(binary_bytes: bytes, filename: str) -> list[str]:
    """Runs structural Mach-O (otool) or ELF (readelf) RPATH/NEEDED inspection when available."""
    sys_name = platform.system()
    hits: list[str] = []
    with tempfile.NamedTemporaryFile(suffix=Path(filename).suffix) as tmp:
        tmp.write(binary_bytes)
        tmp.flush()
        cmds: list[list[str]] = []
        if sys_name == "Darwin" and shutil.which("otool"):
            cmds = [["otool", "-L", tmp.name], ["otool", "-l", tmp.name]]
        elif sys_name == "Linux" and shutil.which("readelf"):
            cmds = [["readelf", "-d", tmp.name]]
        for cmd in cmds:
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode == 0:
                for m in NIX_STORE_REGEX.findall(proc.stdout.encode("utf-8", errors="ignore")):
                    hits.append(m.decode("utf-8", errors="ignore"))
    return sorted(set(hits))


def scan_artifact_for_nix_leaks(artifact_path: Path) -> None:
    console.print(f"[dim]Scanning {artifact_path.name} for leaked Nix store paths...[/dim]")
    leaks: list[tuple[str, list[str]]] = []

    if artifact_path.suffix == ".whl":
        with zipfile.ZipFile(artifact_path, "r") as zf:
            for info in zf.infolist():
                if info.filename.endswith(_SCANNABLE_EXTS) or "/bin/" in info.filename:
                    data = zf.read(info)
                    found = [m.decode("utf-8", errors="ignore") for m in NIX_STORE_REGEX.findall(data)]
                    if info.filename.endswith(_NATIVE_BINARY_EXTS):
                        found.extend(_inspect_native_binary_headers(data, info.filename))
                    if found:
                        leaks.append((info.filename, sorted(set(found))))
    elif artifact_path.suffix in (".gz", ".tgz") or artifact_path.name.endswith(".tar.gz"):
        with tarfile.open(artifact_path, "r:gz") as tf:
            for member in tf.getmembers():
                if (member.issym() or member.islnk()) and NIX_STORE_REGEX.search(member.linkname.encode("utf-8", errors="ignore")):
                    leaks.append((f"{member.name} (symlink)", [member.linkname]))
                    continue
                if member.isfile() and member.name.endswith(_SCANNABLE_EXTS):
                    f = tf.extractfile(member)
                    if f:
                        data = f.read()
                        found = [m.decode("utf-8", errors="ignore") for m in NIX_STORE_REGEX.findall(data)]
                        if member.name.endswith(_NATIVE_BINARY_EXTS):
                            found.extend(_inspect_native_binary_headers(data, member.name))
                        if found:
                            leaks.append((member.name, sorted(set(found))))

    if leaks:
        console.print(f"[bold red]❌ CRITICAL FAILURE: Found /nix/store references inside {artifact_path.name}![/bold red]")
        for fname, paths in leaks[:5]:
            console.print(f"   File: [cyan]{fname}[/cyan]")
            for p in paths[:3]:
                console.print(f"     └── [red]{p}[/red]")
        raise RuntimeError(f"Hermeticity violation: {artifact_path.name} contains hardcoded Nix store paths.")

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