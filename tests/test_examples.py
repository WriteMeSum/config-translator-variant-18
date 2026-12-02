"""Проверка воспроизводимости трех примеров из документации."""

import unittest
from pathlib import Path

import yaml

from config_translator.__main__ import translate


class ExampleTests(unittest.TestCase):
    """Сравнить содержимое YAML с ожидаемыми настройками каждого примера."""

    def test_examples(self):
        """Перевести HTTP-сервис, теплицу и библиотеку."""
        directory = Path(__file__).resolve().parents[1] / "examples"
        expected = {
            "http": {"Service": "catalog",
                     "Listen": {"Host": "127.0.0.1", "Port": 2001},
                     "Workers": 4},
            "greenhouse": {"Zone": "северная секция",
                           "Climate": {"Day": 24, "Night": 20},
                           "Sensor": {"Type": "thermometer", "Interval": 15}},
            "library": {"Branch": "Центральная библиотека",
                        "Loan": {"StandardDays": 7, "MaximumDays": 14},
                        "Notice": {"Subject": "Срок выдачи", "DaysBefore": 2}},
        }
        for example, value in expected.items():
            with self.subTest(example=example):
                source = (directory / f"{example}.conf").read_text(
                    encoding="utf-8"
                )
                self.assertEqual(yaml.safe_load(translate(source)), value)
