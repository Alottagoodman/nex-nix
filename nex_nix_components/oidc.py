"""
nex_nix_components/oidc.py - PEP 740 OIDC Trusted Publishing Workflow Generator.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path
from rich.console import Console

console = Console()

_OIDC_TEMPLATE = """name: release

on:
  push:
    tags:
      - "v*"

permissions:
  contents: read

jobs:
  build-and-publish:
    runs-on: ubuntu-latest
    environment:
      name: pypi
      url: https://pypi.org/p/{pkg_name}
    permissions:
      id-token: write  # MANDATORY FOR OIDC TOKENLESS EXCHANGE (PEP 740)
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python -m pip install --upgrade pip uv twine build
      - run: uv build --out-dir dist/
      - run: twine check --strict dist/*
      - uses: pypa/gh-action-pypi-publish@release/v1
        with:
          packages-dir: dist/
          attestations: true
"""


def generate_oidc_workflow(project_dir: Path, pkg_name: str) -> Path:
    workflow_dir = project_dir / ".github" / "workflows"
    workflow_dir.mkdir(parents=True, exist_ok=True)
    target = workflow_dir / "release.yml"
    content = _OIDC_TEMPLATE.format(pkg_name=pkg_name)

    fd, tmp_name = tempfile.mkstemp(prefix=".nex_oidc_", suffix=".tmp", dir=str(workflow_dir))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise

    console.print(f"[bold green]✔ Provisioned PEP 740 OIDC workflow:[/bold green] [cyan]{target}[/cyan]")
    return target