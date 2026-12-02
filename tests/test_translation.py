"""Проверки вычислений и типов в полученном YAML."""

import unittest

import yaml

from config_translator.__main__ import translate
from config_translator.parser import TranslationError


class TranslationTests(unittest.TestCase):
    """Проверить конструкции языка, включая вложенные значения."""

    def test_comments_and_nested_dictionary(self):
        """Пропустить оба вида комментариев вне строк."""
        source = """' первая строка
        dict(_Key1 = 0B0011, {# блок
        с несколькими строками #}
          Nested = dict(Text = [[Привет ' {# #}]], Empty = dict()),
        ) ' комментарий в конце"""
        result = yaml.safe_load(translate(source))
        self.assertEqual(result, {
            "_Key1": 3,
            "Nested": {"Text": "Привет ' {# #}", "Empty": {}},
        })

    def test_strings_round_trip(self):
        """Сохранить пустые, многострочные и похожие на YAML строки."""
        source = "dict(A = [[]], B = [[true]], C = [[a: b\nстрока ]])"
        result = yaml.safe_load(translate(source))
        self.assertEqual(result, {"A": "", "B": "true", "C": "a: b\nстрока "})

    def test_constant_operations(self):
        """Вычислить вложенные операции и ссылки на предыдущие константы."""
        source = """var N := 0b101
        var M := @{+ N 1}
        dict(Plus = @{+ N @{max(0B11, M, 2)}},
             Minus = @{- 0b1 M},
             Max = @{max 1 M N})"""
        self.assertEqual(yaml.safe_load(translate(source)), {
            "Plus": 11, "Minus": -5, "Max": 6,
        })

    def test_string_and_dictionary_constants(self):
        """Подставить строку и словарь как значения выражений в объявлении."""
        source = """var Name := [[Сервис]]
        var Settings := dict(Label = [[Сеть]])
        dict(Name = [[Сервис]], Settings = dict(Label = [[Сеть]]))"""
        self.assertEqual(yaml.safe_load(translate(source)), {
            "Name": "Сервис", "Settings": {"Label": "Сеть"},
        })

    def test_document_forms(self):
        """Поддержать корневые числа, строки, выражения и пустой документ."""
        for source, expected in (
            ("0b101", 5), ("[[on]]", "on"), ("@{+ 1 1}", 2),
            ("var A := dict()", {}), ("", {}),
        ):
            with self.subTest(source=source):
                self.assertEqual(yaml.safe_load(translate(source)), expected)

    def test_semantic_errors(self):
        """Проверить ссылки, повторные имена и типы операндов."""
        cases = (
            ("@{+ Missing 1}", "неизвестная константа Missing"),
            ("var A := @{+ B 1} var B := 0b1", "неизвестная константа B"),
            ("var A := 0b0 var A := 0b1", "константа A уже объявлена"),
            ("dict(A = 0b1, A = 0b0)", "повтор ключа A"),
            ("var A := [[x]] @{+ A 1}", "ожидались числовые"),
            ("var A := dict() @{max A}", "ожидались числовые"),
        )
        for source, message in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(TranslationError, message):
                    translate(source)

    def test_constants_are_document_local(self):
        """Не переносить ранее объявленные имена в новый документ."""
        translate("var A := 0b1")
        with self.assertRaisesRegex(TranslationError, "неизвестная константа"):
            translate("@{+ A 1}")
