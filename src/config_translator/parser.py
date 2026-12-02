"""Построение дерева разбора и диагностика синтаксических ошибок."""

from functools import lru_cache

from lark import Lark, UnexpectedInput, UnexpectedToken


class TranslationError(Exception):
    """Ошибка исходного текста с сообщением для пользователя."""


@lru_cache(maxsize=1)
def make_parser():
    """Один раз загрузить грамматику и построить анализатор LALR."""
    return Lark.open(
        "grammar.lark", rel_to=__file__, parser="lalr",
        propagate_positions=True, maybe_placeholders=False,
    )


def syntax_message(error, source):
    """Показать строку, столбец и контекст синтаксической ошибки."""
    if isinstance(error, UnexpectedToken) and error.token.type == "$END":
        line = source.count("\n") + 1
        column = len(source.rsplit("\n", 1)[-1]) + 1
        return f"Строка {line}, столбец {column}: неожиданный конец ввода"
    position = f"Строка {error.line}, столбец {error.column}"
    return f"{position}: неверный синтаксис\n{error.get_context(source)}"


def parse(source):
    """Разобрать входной текст средствами Lark."""
    try:
        return make_parser().parse(source)
    except UnexpectedInput as error:
        raise TranslationError(syntax_message(error, source)) from error
