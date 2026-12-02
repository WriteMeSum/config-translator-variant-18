"""Положительные и отрицательные проверки грамматики."""

import unittest

from config_translator.parser import TranslationError, parse


class ParserTests(unittest.TestCase):
    """Проверить структуру дерева и диагностику синтаксиса."""

    def test_dictionary_and_declaration(self):
        """Разобрать объявление, вложенный словарь и выражение."""
        source = "var N := 0b1 dict(A = dict(B = @{+ N 1}),)"
        result = parse(source)
        self.assertEqual(
            [child.data for child in result.children],
            ["declaration", "dictionary"],
        )

    def test_invalid_syntax(self):
        """Отклонить неверные числа, имена и разделители."""
        invalid = (
            "0b102", "0b", "dict(name = 0b1)", "dict(A := 0b1)",
            "dict(A = 0b1 B = 0b1)", "var Name = 0b1", "dict(A = 17)",
            "@{+ 1}", "@{max()}", "@{* 1 1}", "dict() dict()",
            "[[незакрытая строка", "{# незакрытый комментарий",
            "dict(A = @{+ 0b1 1)",
        )
        for source in invalid:
            with self.subTest(source=source):
                with self.assertRaisesRegex(TranslationError, "Строка"):
                    parse(source)

    def test_eof_location(self):
        """У незакрытого словаря указать реальную позицию конца."""
        with self.assertRaisesRegex(TranslationError, "Строка 2, столбец 1"):
            parse("dict(\n")
