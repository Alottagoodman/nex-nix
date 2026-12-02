"""
tests/test_nex_nix.py - Full Verification Matrix for nex-nix.
"""
from __future__ import annotations

import os
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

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
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir)
            bad_whl = p / "bad_pkg-0.1.0-py3-none-any.whl"
            with zipfile.ZipFile(bad_whl, "w") as zf:
                zf.writestr("bad_pkg/core.py", b'PATH = "/nix/store/1234567890abcdef1234567890abcdef-lib/lib"')
            with self.assertRaises(RuntimeError) as ctx:
                _comp.scan_artifact_for_nix_leaks(bad_whl)
            self.assertIn("Hermeticity violation", str(ctx.exception))

    def test_scan_sdist_catches_nix_symlink_leak(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir)
            bad_tar = p / "bad_pkg-0.1.0.tar.gz"
            with tarfile.open(bad_tar, "w:gz") as tf:
                info = tarfile.TarInfo("bad_pkg-0.1.0/libssl.dylib")
                info.type = tarfile.SYMTYPE
                info.linkname = "/nix/store/1234567890abcdef1234567890abcdef-openssl/lib/libssl.dylib"
                tf.addfile(info)
            with self.assertRaises(RuntimeError):
                _comp.scan_artifact_for_nix_leaks(bad_tar)

    def test_sanitized_build_env_strips_flake_pollution(self) -> None:
        dirty = {
            "PATH": "/nix/store/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-clang/bin:/usr/bin:/bin",
            "CFLAGS": "-I/nix/store/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-openssl-dev/include",
            "LDFLAGS": "-L/nix/store/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-openssl-out/lib",
            "DYLD_FALLBACK_LIBRARY_PATH": "/nix/store/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-zlib/lib",
            "NIX_CFLAGS_COMPILE": "-isystem /nix/store/foo",
            "HOME": "/tmp",
        }
        with patch.dict(os.environ, dirty, clear=True):
            clean = _comp.get_sanitized_build_env()
            self.assertNotIn("CFLAGS", clean)
            self.assertNotIn("LDFLAGS", clean)
            self.assertNotIn("DYLD_FALLBACK_LIBRARY_PATH", clean)
            self.assertNotIn("NIX_CFLAGS_COMPILE", clean)
            self.assertEqual(clean["PATH"], "/usr/bin:/bin")
            self.assertEqual(clean["PYTHONNOUSERSITE"], "1")

    def test_generate_oidc_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir)
            wf = _comp.generate_oidc_workflow(p, pkg_name="nex-nix")
            self.assertTrue(wf.is_file())
            txt = wf.read_text(encoding="utf-8")
            self.assertIn("id-token: write", txt)
            self.assertIn("https://pypi.org/p/nex-nix", txt)


if __name__ == "__main__":
    unittest.main()