# SPDX-FileCopyrightText: 2026 ocaml-mutants contributors
# SPDX-License-Identifier: MIT OR Apache-2.0

"""Check Dune stage scheduling and individual native contracts."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from jsonschema.validators import validator_for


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

    def test_help_links_to_project_issues(self) -> None:
        opam = shutil.which("opam")
        if opam is None:
            self.fail("opam is required to run the CLI.")
        help_text = subprocess.run(
            [
                opam,
                "exec",
                "--",
                "dune",
                "exec",
                "./bin/main.exe",
                "--",
                "--help=plain",
            ],
            capture_output=True,
            text=True,
            timeout=120,
            check=True,
        ).stdout
        self.assertIn("https://github.com/34dipity/ocaml-mutants/issues", help_text)

    def test_custom_stage_requires_parallel_consent(self) -> None:
        opam = shutil.which("opam")
        if opam is None:
            raise FileNotFoundError("opam")
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            project = root / "workspace"
            project.mkdir()
            files = {
                "dune-project": "(lang dune 3.21)\n(name stage_contract)\n",
                "subject.ml": "let first = true\nlet second = false\n",
                "probe.ml": "let () = prerr_endline (Sys.getcwd ())\n",
                "dune": """(library (name subject) (modules subject))
(executable (name probe) (modules probe))
(rule (alias oracle)
 (deps (env_var OCAML_MUTANTS_ACTIVE))
 (action (run %{exe:probe.exe})))
""",
                ".ocaml-mutants.toml": """version = 1
[mutation]
include = ["subject.ml"]
[test]
baseline_runs = 1
parallel_safe = false
[[test.stages]]
name = "oracle"
command = ["dune", "build", "@oracle"]
[execution]
jobs = 2
[cache]
mode = "off"
""",
            }
            for name, contents in files.items():
                (project / name).write_text(contents, encoding="utf-8")
            store = str(root / "cache")
            result = subprocess.run(
                [
                    opam,
                    "exec",
                    "--",
                    "dune",
                    "exec",
                    "bin/main.exe",
                    "--",
                    "run",
                    str(project),
                    "--json",
                    "--no-color",
                ],
                env={**os.environ, "XDG_CACHE_HOME": store, "LOCALAPPDATA": store},
                capture_output=True,
                text=True,
                timeout=90,
                check=False,
            )
            report = json.loads(result.stdout)
            if result.returncode != 1 or len(report["mutants"]) < 2:
                raise RuntimeError(result.stderr, report)
            for mutant in report["mutants"]:
                self.assertIn("worker-0-stage-0", mutant["stderr"]["contents"])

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

    def test_capture_schema_accepts_only_complete_metadata(self) -> None:
        schema = json.loads(
            Path("schema/run-report-v1.schema.json").read_text(encoding="utf-8")
        )
        validator = validator_for(schema)(schema["$defs"]["captured"])
        previous = {"contents": "", "total_bytes": 0, "truncated": False}
        self.assertTrue(validator.is_valid(previous))
        digest = {"retained_raw_sha256": "a" * 64}
        errors = {"encoding_errors": 0}
        self.assertTrue(validator.is_valid(previous | digest | errors))
        self.assertFalse(validator.is_valid(previous | errors))
        self.assertFalse(validator.is_valid(previous | digest))

    def test_explicit_build_directory(self) -> None:
        result = _contract("test_command", "resolution", 1)
        if result.returncode:
            self.fail(result.stdout)
