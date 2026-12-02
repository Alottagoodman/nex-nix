"""
nex_nix.py - Pure CLI Orchestrator Shell (<= 150 LOC Ceiling).
The Sovereign Nix Sub-Shell Hypervisor, PyPI Sanitizer & Binary Deployment Engine.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from rich.console import Console

import nex_nix_components as _comp
from nex_init.router import install_parent_proxy

console = Console()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nex-nix",
        description="Sovereign Nix Sub-Shell Hypervisor, PyPI Sanitizer & Binary Deployment Engine (The Trinity)",
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_audit = sub.add_parser("audit", help="Audit pyproject.toml, git state, and scan wheels/sdists for /nix/store leaks.")
    p_audit.add_argument("path", nargs="?", default=".", help="Path to project directory.")

    p_build = sub.add_parser("build", help="Build hermetic wheel & sdist with all Nix compiler/linker flags stripped.")
    p_build.add_argument("path", nargs="?", default=".", help="Path to project directory.")
    p_build.add_argument("--clean", action="store_true", help="Wipe dist/ before building.")

    p_verify = sub.add_parser("verify", help="Install wheel in ephemeral scratch venv and test imports.")
    p_verify.add_argument("path", nargs="?", default=".", help="Path to project directory.")

    p_pub = sub.add_parser("publish", help="Full pipeline: audit -> build -> verify -> publish to PyPI.")
    p_pub.add_argument("path", nargs="?", default=".", help="Path to project directory.")
    p_pub.add_argument("--token", default=None, help="Explicit PyPI token.")
    p_pub.add_argument("--repository", default="pypi", choices=["pypi", "testpypi"], help="Target PyPI index.")
    p_pub.add_argument("--skip-git-check", action="store_true", help="Allow dirty working tree.")

    p_exec = sub.add_parser("exec", help="Run a command inside an ephemeral sub-Nix shell with ad-hoc packages.")
    p_exec.add_argument("--with", dest="packages", nargs="+", required=True, help="Packages to inject.")
    p_exec.add_argument("--sandbox", action="store_true", help="Wrap in nex-box APFS CoW sandbox.")
    p_exec.add_argument("cmd", nargs=argparse.REMAINDER, help="Command to execute.")

    p_run = sub.add_parser("run-in", help="Execute command inside a declared flake devShell profile.")
    p_run.add_argument("profile", help="Profile name in devShells (e.g. formal, hardware, pypi).")
    p_run.add_argument("--flake", default=None, help="Path to flake directory (default: current directory).")
    p_run.add_argument("--sandbox", action="store_true", help="Wrap in nex-box APFS CoW sandbox.")
    p_run.add_argument("cmd", nargs=argparse.REMAINDER, help="Command to execute.")

    p_deploy = sub.add_parser("deploy", help="Pull/build a Nix package and deploy an executable wrapper.")
    p_deploy.add_argument("attribute", help="Flake or nixpkgs attribute (e.g. nixpkgs#ffmpeg).")
    p_deploy.add_argument("--to", dest="destination", required=True, help="Target directory for wrapper.")
    p_deploy.add_argument("--bin-name", default=None, help="Custom executable name.")

    p_oidc = sub.add_parser("init-oidc", help="Generate PEP 740 OIDC Trusted Publishing GitHub Actions workflow.")
    p_oidc.add_argument("path", nargs="?", default=".", help="Path to project directory.")
    p_oidc.add_argument("--pkg-name", required=True, help="PyPI package name (e.g. nex-nix).")

    sub.add_parser("doctor", help="Audit local Nix, uv, binary inspection tools, and active env pollution.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    try:
        if args.subcommand == "audit":
            _comp.audit_project(Path(args.path).resolve())
        elif args.subcommand == "build":
            _comp.build_package(Path(args.path).resolve(), clean=args.clean)
        elif args.subcommand == "verify":
            _comp.verify_package_in_scratch_env(Path(args.path).resolve())
        elif args.subcommand == "publish":
            _comp.publish_pipeline(
                Path(args.path).resolve(), token=args.token, repository=args.repository, allow_dirty=args.skip_git_check
            )
        elif args.subcommand == "exec":
            clean_cmd = args.cmd[1:] if args.cmd and args.cmd[0] == "--" else args.cmd
            if not clean_cmd:
                raise ValueError("No command specified after '--'")
            res = _comp.run_with_packages(args.packages, clean_cmd, sandbox=args.sandbox, stream_output=True)
            sys.exit(res.returncode)
        elif args.subcommand == "run-in":
            clean_cmd = args.cmd[1:] if args.cmd and args.cmd[0] == "--" else args.cmd
            if not clean_cmd:
                raise ValueError("No command specified after '--'")
            res = _comp.run_in_flake_profile(
                args.profile,
                clean_cmd,
                flake_dir=Path(args.flake).resolve() if args.flake else None,
                sandbox=args.sandbox,
                stream_output=True,
            )
            sys.exit(res.returncode)
        elif args.subcommand == "deploy":
            _comp.deploy_binary_closure(args.attribute, target_dir=Path(args.destination).resolve(), bin_name=args.bin_name)
        elif args.subcommand == "init-oidc":
            _comp.generate_oidc_workflow(Path(args.path).resolve(), pkg_name=args.pkg_name)
        elif args.subcommand == "doctor":
            _comp.run_doctor()
    except Exception as exc:
        console.print(f"\n[bold red]❌ Operational Abort:[/bold red] {exc}")
        sys.exit(1)


__getattr__, __dir__, __all__ = install_parent_proxy(globals(), __file__, __name__)

if __name__ == "__main__":
    main()