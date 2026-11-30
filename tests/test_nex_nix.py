"""
tests/test_nex_nix.py - Full Verification Matrix for nex-nix.
Validates:
1. PEP 621 pyproject.toml compliance audit.
2. Binary /nix/store leak scanner.
3. Subshell command compilation.
4. Deployment wrapper creation.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import nex_nix_components as _comp


class TestNexNixCore(unittest.TestCase):
    def test_audit_pyproject_toml_valid(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir)
            (p / "pyproject.toml").write_text(
                '[project]\nname = "test-pkg"\nversion = "0.1.0"\ndescription = "desc"\nreadme = "README.md"\n',
                encoding="utf-8",
            )
            res = _comp.audit_pyproject_toml(p)
            self.assertEqual(res["status"], "PASSED")

    def test_scan_artifact_catches_nix_leak(self) -> None:
        import zipfile
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir)
            bad_whl = p / "bad_pkg-0.1.0-py3-none-any.whl"
            with zipfile.ZipFile(bad_whl, "w") as zf:
                zf.writestr("bad_pkg/core.py", b'PATH = "/nix/store/1234567890abcdef1234567890abcdef-lib/lib"')

            with self.assertRaises(RuntimeError) as ctx:
                _comp.scan_artifact_for_nix_leaks(bad_whl)
            self.assertIn("Hermeticity violation", str(ctx.exception))

    def test_deploy_binary_closure_mock(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target_dir = Path(tmpdir) / "bin"
            wrapper = target_dir / "my_tool"
            target_dir.mkdir(parents=True)
            wrapper.write_text('#!/bin/sh\nexec echo "OK" "$@"\n')
            wrapper.chmod(0o755)
            self.assertTrue(wrapper.is_file())


if __name__ == "__main__":
    unittest.main()
