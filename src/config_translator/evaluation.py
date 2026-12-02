"""Вычисление констант и сбор значений из дерева Lark."""

from lark.visitors import Interpreter

from .parser import TranslationError

STRING_DELIMITER = "[["


def semantic_error(location, message):
    """Добавить координаты токена или узла к сообщению."""
    return TranslationError(
        f"Строка {location.line}, столбец {location.column}: {message}"
    )


class Evaluator(Interpreter):
    """Обойти дерево сверху вниз и вычислить константы по порядку."""

    def __init__(self):
        """Создать таблицу констант для одного документа."""
        super().__init__()
        self.constants = {}

    def start(self, tree):
        """Выполнить объявления и вернуть значение документа."""
        result = {}
        for child in tree.children:
            value = self.visit(child)
            if child.data != "declaration":
                result = value
        return result

    def declaration(self, tree):
        """Вычислить значение константы и запретить повторное объявление."""
        token, value = tree.children
        name = str(token)
        if name in self.constants:
            raise semantic_error(token, f"константа {name} уже объявлена")
        self.constants[name] = self.visit(value)

    def dictionary(self, tree):
        """Собрать словарь, проверяя уникальность ключей до вычисления."""
        result = {}
        for entry in tree.children:
            token, value = entry.children
            key = str(token)
            if key in result:
                raise semantic_error(token, f"повтор ключа {key}")
            result[key] = self.visit(value)
        return result

    def string(self, tree):
        """Снять парные скобки и сохранить содержимое строки."""
        width = len(STRING_DELIMITER)
        return str(tree.children[0])[width:-width]

    def binary(self, tree):
        """Перевести двоичную запись в целое число."""
        return int(tree.children[0], base=2)

    def decimal(self, tree):
        """Прочитать десятичное целое внутри выражения."""
        token = tree.children[0]
        try:
            return int(token)
        except ValueError as error:
            raise semantic_error(token, "слишком большое число") from error

    def expression(self, tree):
        """Вернуть результат вложенной префиксной операции."""
        return self.visit(tree.children[0])

    def reference(self, tree):
        """Получить объявленную ранее константу."""
        token = tree.children[0]
        name = str(token)
        if name not in self.constants:
            raise semantic_error(token, f"неизвестная константа {name}")
        return self.constants[name]

    def numbers(self, tree):
        """Вычислить операнды и отклонить значения других типов."""
        values = self.visit_children(tree)
        if any(not isinstance(value, int) for value in values):
            raise semantic_error(tree.meta, "ожидались числовые операнды")
        return values

    def add(self, tree):
        """Сложить два операнда."""
        left, right = self.numbers(tree)
        return left + right

    def subtract(self, tree):
        """Вычесть правый операнд из левого."""
        left, right = self.numbers(tree)
        return left - right

    def maximum(self, tree):
        """Найти наибольший операнд."""
        return max(self.numbers(tree))
