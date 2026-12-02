"""Автоматическая проверка измеримых требований методички."""

import ast
import re
import subprocess
from pathlib import Path

from radon.complexity import cc_visit

MAX_FILE_LINES = 1000
MAX_PYTHON_LINE = 80
MAX_OTHER_LINE = 120
MAX_FUNCTION_LINES = 40
MAX_ARGUMENTS = 7
MAX_COMPLEXITY = 10
SNAKE_CASE = re.compile(r"[a-z_][a-z0-9_]*")
FORBIDDEN_PARTS = {"__pycache__", ".idea", ".vscode", "build", "dist"}
FORBIDDEN_SUFFIXES = {".pyc", ".zip", ".jar", ".class", ".png", ".pdf"}


def class_attributes(node):
    """Перечислить имена атрибутов, объявленных в теле класса."""
    for child in node.body:
        if isinstance(child, ast.Assign):
            targets = child.targets
        elif isinstance(child, ast.AnnAssign):
            targets = [child.target]
        else:
            continue
        for target in targets:
            if isinstance(target, ast.Name):
                yield target.id, target.lineno


def naming_violations(path, tree):
    """Требовать snake_case у функций, методов и атрибутов классов."""
    names = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.append((node.name, node.lineno))
        elif isinstance(node, ast.ClassDef):
            names.extend(class_attributes(node))
    return [f"{path}:{line}: {name} не соответствует snake_case"
            for name, line in names if not SNAKE_CASE.fullmatch(name)]


def python_violations(path, source):
    """Проверить размер функций, аргументы, docstring и сложность."""
    tree = ast.parse(source)
    errors = naming_violations(path, tree)
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        location = f"{path}:{node.lineno} {node.name}"
        if node.end_lineno - node.lineno + 1 > MAX_FUNCTION_LINES:
            errors.append(f"{location}: функция длиннее 40 строк")
        count = len(node.args.posonlyargs + node.args.args +
                    node.args.kwonlyargs)
        count += bool(node.args.vararg) + bool(node.args.kwarg)
        if count > MAX_ARGUMENTS:
            errors.append(f"{location}: больше 7 аргументов")
        if ast.get_docstring(node) is None:
            errors.append(f"{location}: нет docstring")
    blocks = list(cc_visit(source))
    while blocks:
        block = blocks.pop()
        blocks.extend(getattr(block, "methods", []))
        blocks.extend(getattr(block, "closures", []))
        if block.complexity > MAX_COMPLEXITY:
            errors.append(f"{path}: {block.name}: сложность > 10")
    return errors


def file_violations(path):
    """Проверить текстовый файл и отсутствие запрещенных артефактов."""
    if not path.is_file():
        return []
    if FORBIDDEN_PARTS.intersection(path.parts):
        return [f"{path}: служебный каталог"]
    if path.suffix in FORBIDDEN_SUFFIXES:
        return [f"{path}: бинарный/служебный файл или архив"]
    try:
        source = path.read_text(encoding="utf-8")
        if "\0" in source:
            return [f"{path}: бинарный файл"]
    except UnicodeError:
        return [f"{path}: бинарный файл"]
    errors = size_violations(path, source)
    if path.suffix == ".py":
        errors.extend(python_violations(path, source))
    return errors


def size_violations(path, source):
    """Проверить количество строк и длину каждой строки."""
    lines = source.splitlines()
    errors = []
    if len(lines) > MAX_FILE_LINES:
        errors.append(f"{path}: больше 1000 строк")
    limit = MAX_PYTHON_LINE if path.suffix == ".py" else MAX_OTHER_LINE
    for index, line in enumerate(lines, 1):
        if len(line) > limit:
            errors.append(f"{path}:{index}: строка длиннее {limit}")
    return errors


def main():
    """Проверить индекс и новые файлы, учитывая .gitignore."""
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard",
         "-z"], capture_output=True, check=True,
    )
    paths = sorted(set(result.stdout.decode().strip("\0").split("\0")))
    errors = []
    for filename in paths:
        errors.extend(file_violations(Path(filename)))
    if errors:
        print("\n".join(errors))
        return 1
    print("Размеры, имена, docstring, сложность и состав файлов проверены.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
