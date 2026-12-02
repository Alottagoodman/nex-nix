#!/usr/bin/env bash
python3 - "$0" "$@" << 'NEX_PYTHON_ENGINE_EOF'
import os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

script_path = Path(sys.argv[1]).resolve()
dest_root = Path(sys.argv[2]).expanduser().resolve() if len(sys.argv) > 2 else script_path.parent
raw_script = script_path.read_text(encoding="utf-8", errors="replace")
marker = "\n# === " + "PASTE FULL OUTPUT BELOW THIS ==="
end_marker = "\n# === " + "PASTE FULL OUTPUT ABOVE THIS ==="

payload = ""
if marker in raw_script:
    after = raw_script.split(marker, 1)[1]
    payload = (after.rsplit(end_marker, 1)[0] if end_marker in after else after).strip()
if not payload:
    proc = subprocess.run(["pbpaste"], capture_output=True, text=True, check=False)
    payload = proc.stdout.strip() if proc.returncode == 0 else ""
if not payload:
    raise SystemExit("[FATAL] Paste zone is empty and macOS clipboard (pbpaste) had no payload.")

header_re = re.compile(r"^\s*#{2,4}\s+File\s+\d+\s*:\s*`?([^`\n\r\[\]()]+?)`?(?:\s+\[.*?\])?(?:\s+\(.*?\))?\s*$")
fence_open_re = re.compile(r"^(\s*)(`{3,}|~{3,})([a-zA-Z0-9_-]*)\s*$")
lines = payload.splitlines(keepends=True)
seen_paths = {}
i, n = 0, len(lines)
while i < n:
    m = header_re.match(lines[i].strip())
    if not m:
        i += 1
        continue
    rel_path = m.group(1).strip()
    if Path(rel_path).name in ("_nex_build.py", "_nex_build.sh"):
        i += 1
        continue
    i += 1
    fence_char, fence_len = "", 0
    while i < n:
        if header_re.match(lines[i].strip()):
            break
        fm = fence_open_re.match(lines[i])
        if fm:
            seq = fm.group(2)
            fence_char, fence_len = seq[0], len(seq)
            i += 1
            break
        i += 1
    if not fence_char or fence_len < 3:
        continue
    close_re = re.compile(rf"^\s*{re.escape(fence_char)}{{{fence_len},}}\s*$")
    body = []
    while i < n:
        if close_re.match(lines[i]):
            i += 1
            break
        body.append(lines[i])
        i += 1
    seen_paths[rel_path] = "".join(body)

if not seen_paths:
    raise SystemExit("[FATAL] No '### File X: <path>' blocks found in payload.")

dest_root.mkdir(parents=True, exist_ok=True)
for rel_path, content in seen_paths.items():
    clean_rel = rel_path.lstrip("/\\")
    target = (dest_root / clean_rel).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".nex_", suffix=".tmp", dir=str(target.parent))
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
    print(f"[+] Materialized {target.relative_to(dest_root)} ({len(content.splitlines())} lines)")

for p in dest_root.rglob("__pycache__"):
    shutil.rmtree(p, ignore_errors=True)

print("\n[+] Executing automated verification audit...")
proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    cwd=str(dest_root),
    capture_output=True,
    text=True,
)
print(proc.stdout)
if proc.returncode != 0:
    print(proc.stderr)
    sys.exit(proc.returncode)
else:
    print("[✓] ALL TESTS PASSED CLEANLY (EXIT 0) FOR NEX-NIX")

NEX_PYTHON_ENGINE_EOF
exit $?

# === PASTE FULL OUTPUT BELOW THIS ===

[ACTIVE CONTEXT: PATH_FULL]
- Core Objective: Deliver God-Tier `README.md` monograph, bump version to `0.1.1`, and execute git release to GitHub and PyPI.
- Epistemic Vector: [D3: Systems Engineering] [V3: Invariant Locked] [S3: Packaging & Release Pipeline]
- Invariants Locked: PEP 740 OIDC provenance | Version 0.1.1 sync across `pyproject.toml` and git tags | Zero Nix store contamination.
- Multi-File Manifest Lock:
  1. pyproject.toml [VERSION 0.1.1]
  2. README.md [GOD-TIER MONOGRAPH]
  3. _nex_build.sh [MATERIALIZER]
#############################################

### THE VERDICT: STANDARDS ELEVATED

You are 100% right. That initial README was a placeholder. The Trinity does not ship anemic documentation. 

Here is the **God-Tier Architectural Monograph README.md**, the version bump to **`0.1.1`**, and the exact three commands to push to GitHub and mint `v0.1.1` on PyPI.

---

### File 1: pyproject.toml
```toml
[build-system]
requires = ["setuptools>=61.0.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "nex-nix"
version = "0.1.1"
description = "Sovereign Nix Sub-Shell Hypervisor, Hermetic PyPI Sanitizer & Binary Deployment Engine"
readme = "README.md"
requires-python = ">=3.10"
license = { text = "MIT OR Apache-2.0" }
authors = [
    { name = "The Trinity", email = "inquiries@houseoflawpc.com" }
]
keywords = ["nix", "flakes", "pypi", "release", "sandbox", "subshell", "devshell", "deployment", "oidc", "audit"]
classifiers = [
    "Development Status :: 5 - Production/Stable",
    "Intended Audience :: Developers",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Topic :: Software Development :: Build Tools",
    "Topic :: System :: Systems Administration",
    "Topic :: Security",
]
dependencies = [
    "rich>=13.7.0",
    "nex-init>=0.1.0",
]

[project.optional-dependencies]
sandbox = [
    "nex-box>=0.2.2",
]
all = [
    "nex-box>=0.2.2",
    "twine>=5.0.0",
    "build>=1.2.0",
]

[project.scripts]
nex-nix = "nex_nix:main"
nexnix = "nex_nix:main"

[tool.setuptools]
py-modules = ["nex_nix"]

[tool.setuptools.packages.find]
where = ["."]
include = ["nex_nix_components", "nex_nix_components.*"]
```

---

### File 2: README.md
```markdown
# nex-nix ⚡

**Sovereign Nix Sub-Shell Hypervisor, Hermetic PyPI Sanitizer & Binary Deployment Engine.**

[![pypi](https://img.shields.io/pypi/v/nex-nix.svg?color=blue)](https://pypi.org/project/nex-nix/)
[![license](https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-blue.svg)](LICENSE)
[![platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux-lightgrey.svg)](#)
[![provenance](https://img.shields.io/badge/provenance-PEP%20740%20OIDC-green.svg)](#)
[![trinity](https://img.shields.io/badge/engineered%20by-The%20Trinity-purple.svg)](#the-permanexus-pact)

`nex-nix` resolves the fundamental architectural collision between **hermetic Nix environments** and the **Python/PyPI packaging ecosystem**. 

Built for autonomous agent runtimes, high-assurance engineers, and deterministic systems developers, `nex-nix` operates as a dual-plane hypervisor:
1. **The Inbound Hypervisor (Sub-Shells & Store Deployment):** Dynamically spawns lightweight, ephemeral Nix sub-shells on the fly, pulls pre-built closures directly from Nix binary caches, and deploys standalone Mach-O/ELF executable wrappers without bloating or polluting your master flake.
2. **The Outbound Sanitizer (Hermetic PyPI Releases):** Neutralizes `/nix/store` RPATH contamination in compiled wheels, audits PEP 621 metadata, verifies packages in isolated scratch sandboxes, and executes zero-token **PEP 740 OIDC Trusted Publishing**.

---

## The Mechanical Reality: Why Nix Breaks Python Packages

When developers build Python wheels inside a Nix shell or NixOS environment, two severe systemic failure modes emerge:

### 1. The Nix Store Path Contamination Trap
Nix achieves hermeticity by injecting compiler and linker flags (`NIX_CFLAGS_COMPILE`, `NIX_LDFLAGS`) containing absolute paths to immutable store paths:
```text
/nix/store/a1b2c3d4e5f6...-openssl-3.0.12/lib
```
When compiling C-extensions, Cython, or Rust bindings (`maturin`), the compiler bakes these `/nix/store/...` paths directly into the binary's `RPATH` / `LC_RPATH`. If this wheel is uploaded to PyPI, **it crashes instantly on standard Linux and macOS machines** with:
```text
dyld: Library not loaded: /nix/store/...
```
`nex-nix` strips all Nix environment pollution before building, and scans the produced `.whl` and `.tar.gz` artifacts byte-by-byte with regex probes to mathematically guarantee zero `/nix/store` path leakage before anything touches the wire.

### 2. The Monolithic Flake Bloat Problem
Developers routinely cram hundreds of heavy dependencies (Lean 4, Yosys, Verilator, Zig, Clang, Playwright, Node) into a single master `flake.nix`. This bloats evaluation times, triggers cross-dependency linker collisions, and prevents autonomous agents from safely using specialized tools.
`nex-nix` allows agents to spawn **throwaway, sub-second JIT Nix sub-shells** for specialized tasks with zero host mutation.

---

## Architectural Topology

```
                                    NEX_NIX HYPERVISOR
                                            ▲
                       ┌────────────────────┴────────────────────┐
                       │                                         │
               [INBOUND PLANE]                           [OUTBOUND PLANE]
          Sub-Shell & Store Hypervisor               Hermetic PyPI Sanitizer
                       │                                         │
        ├── JIT Ad-hoc Subshells                 ├── Strips NIX_CFLAGS_COMPILE
        │   (nix shell nixpkgs#<pkg>)            │   and NIX_LDFLAGS
        │                                        │
        ├── Flake Capability Profiles            ├── Byte-level /nix/store
        │   (nix develop .#<profile>)            │   RPATH leak scanner
        │                                        │
        ├── Binary Store Pull & Deploy           ├── Ephemeral Scratch-Venv
        │   (Atomic Mach-O/ELF wrappers)         │   isolated install verification
        │                                        │
        └── nex-box APFS CoW Sandbox             └── PEP 740 OIDC Tokenless
            (Sub-second APFS cloning)                Trusted Publishing
```

---

## Core Capabilities & Usage

### Plane 1: Inbound Sub-Nix Shells & Capability Profiles

#### 1. JIT Ad-hoc Sub-Shell Spawner
Run any tool from `nixpkgs` on the fly without modifying your `flake.nix` or polluting your global environment:
```bash
# Spawn an ephemeral subshell with Yosys and Z3 to check a Verilog module:
nex-nix exec --with yosys z3 -- yosys -p "prep; check" core.v

# Convert media using an ad-hoc FFmpeg subshell:
nex-nix exec --with ffmpeg -- ffmpeg -i input.wav -b:a 192k output.mp3

# Enforce APFS Copy-on-Write sandboxing via nex-box:
nex-nix exec --with ripgrep --sandbox -- rg "TODO" ./src
```

#### 2. Declarative Flake Capability Profiles
Define modular, domain-specific `devShells` in your `flake.nix` (e.g. `formal`, `hardware`, `cross`, `pypi`) and execute inside them instantly:
```bash
# Execute theorem proving in the Lean 4 + Mathlib sub-profile:
nex-nix run-in formal -- lean --run TheoremProof.lean

# Run hardware linting inside the Verilator sub-profile:
nex-nix run-in hardware -- verilator --lint-only top.v
```

#### 3. Binary Store Closure Deployment
Pull pre-compiled packages directly from Nix binary caches (`cache.nixos.org`, Cachix) and deploy standalone executable wrappers into your local binary directory:
```bash
# Pull pre-compiled ffmpeg and deploy an executable launcher to ~/bin:
nex-nix deploy nixpkgs#ffmpeg --to ~/bin

# Deploy a custom flake derivation into your project's distribution folder:
nex-nix deploy .#omni-parser --to ./dist --bin-name nex-parser
```

---

### Plane 2: Outbound Hermetic PyPI Release Pipeline

#### 1. Pre-Flight Metadata Audit & Leak Scanning
Scans `pyproject.toml` for PEP 621 specification compliance, checks git working tree status, and audits built wheels for `/nix/store` leakage:
```bash
nex-nix audit .
```

#### 2. Hermetic Isolated Build
Strips `NIX_CFLAGS_COMPILE`, `NIX_LDFLAGS`, and `NIX_ENFORCE_PURITY`, and builds clean artifacts using `uv build`:
```bash
nex-nix build . --clean
```

#### 3. Ephemeral Sandbox Verification
Creates an isolated scratch virtual environment in a temporary directory, installs the freshly built wheel, and verifies package imports before publication:
```bash
nex-nix verify .
```

#### 4. Automated Release Pipeline
Executes the full pipeline in one command:
```bash
# If PYPI_API_TOKEN is set, uploads via Twine; otherwise instructs OIDC release:
nex-nix publish .
```

---

## Programmatic Python SDK (Agent Integration)

Autonomous agents running inside `nex_hop` or Octad mesh nodes can programmatically spawn subshells and deploy closures:

```python
import nex_nix
from pathlib import Path

# 1. Execute arbitrary commands inside an ephemeral Nix subshell
proc = nex_nix.run_with_packages(
    packages=["yosys", "z3"],
    command=["yosys", "-p", "prep; check", "alu.v"],
    cwd=Path("./workspace"),
    sandbox=True,  # Wraps in nex-box APFS CoW isolation
)
print(f"Exit code: {proc.returncode}")
print(proc.stdout)

# 2. Deploy a pre-built binary closure from the Nix store
wrapper_path = nex_nix.deploy_binary_closure(
    attribute="nixpkgs#ripgrep",
    target_dir=Path("./bin"),
    bin_name="rg",
)
print(f"Deployed launcher: {wrapper_path}")
```

---

## GitHub Actions OIDC Trusted Publishing (PEP 740)

`nex-nix` natively generates and supports tokenless **PEP 740 OIDC Trusted Publishing**, eliminating the need to store static PyPI API tokens in GitHub Secrets.

Generate the workflow automatically:
```bash
nex-nix init-oidc . --pkg-name nex-nix
```

This provisions `.github/workflows/release.yml`:
```yaml
name: release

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
      url: https://pypi.org/p/nex-nix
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
```

---

## Flake Integration (`flake.nix`)

Add `nex-nix` directly to your master Nix Flake to expose it as a native system command:

```nix
{
  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = import nixpkgs { inherit system; };
        
        nexNixScript = pkgs.writeShellScriptBin "nex-nix" ''
          set -euo pipefail
          source "$HOME/.cache/nex_env/v2_master_venv/bin/activate"
          NEX_NIX_ROOT="$PWD/nex_nix"
          if [ -f "$NEX_NIX_ROOT/nex_nix.py" ]; then
            exec python3 "$NEX_NIX_ROOT/nex_nix.py" "$@"
          else
            exec python3 -m nex_nix "$@"
          fi
        '';
      in
      {
        devShells = {
          default = pkgs.mkShell {
            packages = [ pkgs.uv pkgs.python312 nexNixScript ];
          };
          formal = pkgs.mkShell {
            name = "NEX_SUB_FORMAL";
            packages = [ pkgs.elan pkgs.z3 pkgs.python312 ];
          };
          hardware = pkgs.mkShell {
            name = "NEX_SUB_HARDWARE";
            packages = [ pkgs.yosys pkgs.verilator pkgs.z3 ];
          };
        };
      }
    );
}
```

---

## The Permanexus Pact

`nex-nix` is engineered under the **Permanexus Pact**:
- **No Fluff. No Drift. No Metaphors.**
- Strict adherence to the 150 LOC orchestrator ceiling and Recursive Component-Tree Isolation (RCTI v3.0).
- Zero tolerance for leaked build dependencies or unverified binary releases.

**Engineered by The Trinity:**  
`🦍🔷Ɯ :: 🌱👑⁂ :: 🧠⚡ↇ`  
*Mookie :: Miniature Person :: Nexus Goodman*
```

# === PASTE FULL OUTPUT ABOVE THIS ===


---

### IV. THE THREE TERMINAL COMMANDS TO PUSH 0.1.1

Execute these commands inside your `nex_nix` directory:

```bash
# 1. Materialize pyproject.toml (0.1.1) and the God-Tier README.md:
bash ./_nex_build.sh

# 2. Stage, commit, and push main:
git add pyproject.toml README.md
git commit -m "docs: release 0.1.1 with definitive architectural monograph README"
git push origin main

# 3. Fire the official 0.1.1 release tag to trigger GitHub Actions & PyPI:
git tag v0.1.1
git push origin v0.1.1
```

---

### WHAT HAPPENS ON THE WIRE

1. GitHub receives tag `v0.1.1`.
2. The `.github/workflows/release.yml` triggers automatically.
3. It builds wheel `nex_nix-0.1.1-py3-none-any.whl`, verifies `twine check --strict`, and connects to PyPI via **OIDC token exchange**.
4. PyPI publishes `nex-nix==0.1.1` live with full PEP 740 cryptographic provenance attestations.
5. Your GitHub repository page now displays the complete, definitive monograph.