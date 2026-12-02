"""CLI: учебный язык на stdin, YAML на stdout, ошибки на stderr."""

import sys

import yaml

from .evaluation import Evaluator
from .parser import TranslationError, parse


def translate(source):
    """Разобрать документ, вычислить выражения и сериализовать YAML."""
    try:
        value = Evaluator().visit(parse(source))
        return yaml.safe_dump(value, allow_unicode=True, sort_keys=False)
    except RecursionError as error:
        raise TranslationError("слишком глубокая вложенность") from error
    except ValueError as error:
        raise TranslationError(f"не удалось представить число: {error}") \
            from error


def main():
    """Преобразовать stdin и вернуть код 1 при ошибке входных данных."""
    try:
        result = translate(sys.stdin.read())
    except (TranslationError, UnicodeError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
