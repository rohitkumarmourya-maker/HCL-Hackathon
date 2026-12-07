"""Find functions, classes, methods, imports and calls in source code.

Python  -> Python's built-in `ast` module
others  -> Tree-sitter (JavaScript, TypeScript, Java, Go, Rust, C/C++, C#, Ruby, PHP, ...)
"""

import ast
from dataclasses import dataclass, field
from functools import lru_cache


@dataclass
class Symbol:
    name: str            # full name, e.g. "AuthService.login"
    kind: str            # function | method | class
    start_line: int
    end_line: int
    parent: str | None = None
    calls: list[str] = field(default_factory=list)


def parse_code(text: str, language: str) -> tuple[list[Symbol], list[str]]:
    """Return (symbols, imports). Empty lists if the language can't be parsed."""
    if language == "python":
        try:
            return parse_python(text)
        except SyntaxError:
            pass  # broken file: try tree-sitter instead
    return parse_with_tree_sitter(text, language)


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(i for i in items if i))


# ---------------------------------------------------------------- Python (ast)


def parse_python(text: str) -> tuple[list[Symbol], list[str]]:
    tree = ast.parse(text)

    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            imports.append("." * node.level + (node.module or ""))

    symbols = []

    def visit(body, parent, inside_class):
        for node in body:
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                continue
            name = f"{parent}.{node.name}" if parent else node.name
            is_class = isinstance(node, ast.ClassDef)
            kind = "class" if is_class else "method" if inside_class else "function"
            start = min([d.lineno for d in node.decorator_list] + [node.lineno])  # include @decorators
            calls = [] if is_class else [
                ast.unparse(n.func) for n in ast.walk(node)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name | ast.Attribute)
            ]
            symbols.append(Symbol(name, kind, start, node.end_lineno, parent, _unique(calls)))
            visit(node.body, name, is_class)

    visit(tree.body, None, False)
    return symbols, _unique(imports)


# ---------------------------------------------------------------- other languages (tree-sitter)

CLASS_NODES = {"class_declaration", "class_definition", "class_specifier", "interface_declaration",
               "enum_declaration", "struct_item", "impl_item", "trait_item", "type_spec", "class", "module"}
FUNCTION_NODES = {"function_declaration", "function_definition", "method_definition", "method_declaration",
                  "constructor_declaration", "function_item", "method"}
IMPORT_NODES = {"import_statement", "import_declaration", "import_from_statement", "using_directive",
                "preproc_include", "use_declaration"}
CALL_NODES = {"call_expression", "method_invocation", "call", "invocation_expression"}


@lru_cache
def _get_parser(language: str):
    try:
        import tree_sitter
        import tree_sitter_language_pack as pack
        if hasattr(pack, "get_parser"):  # older versions of the language pack
            return pack.get_parser(language)
        return tree_sitter.Parser(pack.get_language(language))
    except Exception:
        return None  # language not supported -> file is still chunked by lines


def parse_with_tree_sitter(text: str, language: str) -> tuple[list[Symbol], list[str]]:
    parser = _get_parser(language)
    if parser is None:
        return [], []
    source = text.encode("utf-8")
    tree = parser.parse(source)

    def text_of(node) -> str:
        return source[node.start_byte:node.end_byte].decode("utf-8", errors="replace")

    def name_of(node) -> str | None:
        target = node.child_by_field_name("name")
        if target is None and node.child_by_field_name("declarator") is not None:
            target = node.child_by_field_name("declarator")  # C/C++: int main(...) -> nested declarators
            while target.child_by_field_name("declarator") is not None:
                target = target.child_by_field_name("declarator")
        if target is None:
            target = node.child_by_field_name("type")  # Rust: impl User { ... }
        return text_of(target) if target is not None else None

    def calls_in(node) -> list[str]:
        calls, stack = [], [node]
        while stack:
            current = stack.pop()
            if current.type in CALL_NODES:
                fn = current.child_by_field_name("function") or current.child_by_field_name("name") \
                    or current.child_by_field_name("method")
                if fn is not None and "(" not in text_of(fn):
                    calls.append(text_of(fn))
            stack.extend(current.children)
        return _unique(calls)

    symbols, imports = [], []

    def visit(node, parent, inside_class):
        if not node.is_named:
            return
        if node.type in IMPORT_NODES:
            imports.append(text_of(node).split("\n")[0])
            return
        is_class = node.type in CLASS_NODES
        is_function = node.type in FUNCTION_NODES
        if node.type == "variable_declarator":  # JS/TS: const handler = () => {...}
            value = node.child_by_field_name("value")
            is_function = value is not None and value.type in ("arrow_function", "function_expression")

        short_name = name_of(node) if (is_class or is_function) else None
        if short_name:
            name = f"{parent}.{short_name}" if parent else short_name
            kind = "class" if is_class else "method" if inside_class else "function"
            symbols.append(Symbol(name, kind, node.start_point[0] + 1, node.end_point[0] + 1, parent,
                                  [] if is_class else calls_in(node)))
            parent, inside_class = name, is_class
        for child in node.children:
            visit(child, parent, inside_class)

    visit(tree.root_node, None, False)
    return symbols, _unique(imports)
