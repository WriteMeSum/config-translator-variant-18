"""Проверки реального запуска и разделения stdout и stderr."""

import os
import subprocess
import sys
import unittest
from pathlib import Path


def run_cli(source):
    """Запустить скрипт с текущим интерпретатором и передать ему stdin."""
    script = Path(__file__).resolve().parents[1] / "run.sh"
    return subprocess.run(
        [str(script)], input=source, text=True, capture_output=True,
        env={**os.environ, "PYTHON": sys.executable}, check=False,
    )


class CliTests(unittest.TestCase):
    """Проверить код выхода и оба потока CLI."""

    def test_stdout_contains_only_yaml(self):
        """Успешная команда выводит YAML и оставляет stderr пустым."""
        result = run_cli("dict(A = @{+ 0b1 1})")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "A: 2\n")
        self.assertEqual(result.stderr, "")

    def test_errors_leave_stdout_empty(self):
        """При синтаксической или смысловой ошибке YAML не печатается."""
        for source in ("dict(\n", "@{+ Unknown 1}"):
            with self.subTest(source=source):
                result = run_cli(source)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn("Строка", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
