# SPDX-FileCopyrightText: 2026 ocaml-mutants contributors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Run a single native Alcotest contract with a unittest reporter."""

import subprocess
import unittest


def contract(suite: str, group: str, index: int) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [
            "opam", "exec", "--", "dune", "exec",
            f"./test/{suite}_contract_tests.exe", "--",
            "test", group, str(index), "--color=never",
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
    def test_capture_encoding_errors(self) -> None:
        result = contract("run_report_consistency", "codec", 9)
        self.assertEqual(result.returncode, 0, result.stdout)
