# SPDX-FileCopyrightText: 2026 ocaml-mutants contributors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Run a single native Alcotest contract with a unittest reporter."""

import shutil
import subprocess
import unittest


def _contract(suite: str, group: str, index: int) -> subprocess.CompletedProcess[str]:
    opam = shutil.which("opam")
    if opam is None:
        raise FileNotFoundError("opam")
    result = subprocess.run(
        [
            opam,
            "exec",
            "--",
            "dune",
            "exec",
            f"./test/{suite}_contract_tests.exe",
            "--",
            "test",
            group,
            str(index),
            "--color=never",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=120,
        check=False,
    )
    if "1 test run." not in result.stdout or (
        result.returncode and "[FAIL]" not in result.stdout
    ):
        raise RuntimeError(result.stdout)
    return result


class FocusedContracts(unittest.TestCase):
    """Propagate native assertion failures to unittest."""

    def test_private_targets(self) -> None:
        result = _contract("test_command", "resolution", 0)
        if result.returncode:
            self.fail(result.stdout)

    def test_capture_encoding_errors(self) -> None:
        result = _contract("run_report_consistency", "codec", 9)
        if result.returncode:
            self.fail(result.stdout)

    def test_legacy_capture(self) -> None:
        result = _contract("run_report_consistency", "codec", 10)
        if result.returncode:
            self.fail(result.stdout)

    def test_explicit_build_directory(self) -> None:
        result = _contract("test_command", "resolution", 1)
        if result.returncode:
            self.fail(result.stdout)
