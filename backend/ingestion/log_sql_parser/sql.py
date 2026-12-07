"""SQL files -> one piece per CREATE/ALTER/DROP statement, other statements grouped,
plus a schema summary (tables, columns, foreign keys) for ER-diagram questions.

SQLGlot reads the structure. It does not give line numbers, so statements are split
here first (on ';' outside quotes and comments) while counting lines.
"""

import sqlglot
from sqlglot import exp

MAX_GROUP_CHARS = 4000
DIALECTS = (None, "postgres", "mysql", "sqlite", "tsql")


def split_statements(sql: str) -> list[tuple[str, int, int]]:
    """Return (statement, start_line, end_line) for every statement."""
    statements, buf = [], []
    line, start = 1, None
    quote = None                  # ', ", ` or a $tag$ (Postgres function bodies)
    line_comment = block_comment = False
    i = 0
    while i < len(sql):
        ch, nxt = sql[i], sql[i + 1:i + 2]
        if ch == "\n":
            line += 1
        if start is None and not ch.isspace():
            start = line
        if line_comment:
            line_comment = ch != "\n"
        elif block_comment:
            block_comment = not (ch == "*" and nxt == "/")
        elif quote:
            if sql.startswith(quote, i):
                buf.append(quote)
                i += len(quote)
                quote = None
                continue
        elif ch + nxt == "--":
            line_comment = True
        elif ch + nxt == "/*":
            block_comment = True
        elif ch in "'\"`":
            quote = ch
        elif ch == "$":
            end = sql.find("$", i + 1)
            tag = sql[i:end + 1] if end > 0 else ""
            if tag == "$$" or tag[1:-1].isidentifier():
                quote = tag
                buf.append(tag)
                i += len(tag)
                continue
        elif ch == ";":
            _flush(statements, buf, start, line)
            buf, start = [], None
            i += 1
            continue
        buf.append(ch)
        i += 1
    _flush(statements, buf, start, line)
    return statements


def _flush(statements, buf, start, end):
    text = "".join(buf).strip()
    code = [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("--")]
    if code and start is not None:
        statements.append((text, start, end))


def _parse(text: str):
    for dialect in DIALECTS:
        try:
            tree = sqlglot.parse_one(text, read=dialect)
            if tree is not None and not isinstance(tree, exp.Command):
                return tree
        except Exception:  # sqlglot has many error types; just try the next dialect
            continue
    return None


def _target(ref) -> str:
    """REFERENCES users(id) -> "users(id)"."""
    schema = ref.this
    if isinstance(schema, exp.Schema):
        cols = ",".join(c.name for c in schema.expressions)
        return f"{schema.this.name}({cols})" if cols else schema.this.name
    return ref.this.name if ref.this else "?"


def _foreign_key(fk) -> str:
    ref = fk.args.get("reference")
    return f"{','.join(e.name for e in fk.expressions)} -> {_target(ref) if ref else '?'}"


def table_info(tree) -> dict | None:
    """Columns, primary key and foreign keys of a CREATE TABLE."""
    schema = tree.this
    if not isinstance(tree, exp.Create) or not isinstance(schema, exp.Schema) or not isinstance(schema.this, exp.Table):
        return None
    info = {"name": schema.this.name, "columns": [], "primary_key": [], "foreign_keys": []}
    for item in schema.expressions:
        if isinstance(item, exp.ColumnDef):
            kind = item.args.get("kind")
            info["columns"].append(f"{item.name} {kind.sql() if kind else ''}".strip())
            for constraint in item.constraints:
                c = constraint.args.get("kind")
                if isinstance(c, exp.PrimaryKeyColumnConstraint):
                    info["primary_key"].append(item.name)
                elif isinstance(c, exp.Reference):
                    info["foreign_keys"].append(f"{item.name} -> {_target(c)}")
        elif isinstance(item, exp.Constraint):          # CONSTRAINT fk_x FOREIGN KEY (...) ...
            for node in item.expressions:
                _add_key(info, node)
        else:                                           # PRIMARY KEY (...) / FOREIGN KEY (...)
            _add_key(info, item)
    return info


def _add_key(info: dict, node) -> None:
    if isinstance(node, exp.PrimaryKey):
        info["primary_key"] += [e.name for e in node.expressions]
    elif isinstance(node, exp.ForeignKey):
        info["foreign_keys"].append(_foreign_key(node))


def _linked_tables(info: dict) -> list[str]:
    return sorted({info["name"], *(fk.split("-> ")[1].split("(")[0] for fk in info["foreign_keys"])})


def sql_pieces(text: str) -> list[dict]:
    pieces, tables, group = [], [], []

    def flush_group():
        if group:
            names = sorted({t for _, _, _, ts in group for t in ts})
            pieces.append({"text": ";\n".join(s for s, _, _, _ in group) + ";", "type": "sql_script",
                           "start": group[0][1], "end": group[-1][2],
                           "header": "SQL statements on tables: " + ", ".join(names),
                           "extra": {"tables": names, "referenced_symbols": names}})
            group.clear()

    for statement, start, end in split_statements(text):
        tree = _parse(statement)
        names = sorted({t.name for t in tree.find_all(exp.Table) if t.name}) if tree else []
        if not isinstance(tree, (exp.Create, exp.Alter, exp.Drop)):
            if sum(len(s) for s, _, _, _ in group) + len(statement) > MAX_GROUP_CHARS:
                flush_group()
            group.append((statement, start, end, names))
            continue

        flush_group()
        info = table_info(tree)
        kind = tree.args.get("kind")
        piece = {"text": statement + ";", "type": "sql_ddl", "start": start, "end": end,
                 "symbol": names[0] if names else "",
                 "header": f"SQL {tree.key.upper()} {kind or ''} {', '.join(names)}",
                 "extra": {"tables": names, "referenced_symbols": names}}
        if info:
            tables.append(info)
            piece["symbol"] = info["name"]
            piece["extra"] = {"tables": names, "columns": [c.split()[0] for c in info["columns"]],
                              "primary_key": info["primary_key"], "foreign_keys": info["foreign_keys"],
                              "referenced_symbols": _linked_tables(info)}
        pieces.append(piece)
    flush_group()

    if tables:
        lines = [f"Database schema with {len(tables)} tables"]
        for t in tables:
            lines.append(f"\nTable {t['name']}: " + ", ".join(t["columns"]))
            lines += [f"  primary key: {', '.join(t['primary_key'])}"] if t["primary_key"] else []
            lines += [f"  foreign key: {fk}" for fk in t["foreign_keys"]]
        last_line = text.count("\n") + 1
        pieces.append({"text": "\n".join(lines), "type": "sql_schema_summary", "start": 1, "end": last_line,
                       "header": "SQL schema summary",
                       "extra": {"tables": [t["name"] for t in tables],
                                 "foreign_keys": [f"{t['name']}.{fk}" for t in tables for fk in t["foreign_keys"]],
                                 "referenced_symbols": sorted({n for t in tables for n in _linked_tables(t)})}})
    return pieces
