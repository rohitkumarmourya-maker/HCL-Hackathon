from ingestion import Segment, Settings, SourceFile
from ingestion.code_parser import chunk_code_file, parse_code


def test_python_symbols(sample_repo):
    symbols, imports = parse_code((sample_repo / "app/auth.py").read_text(), "python")
    by_name = {s.name: s for s in symbols}
    assert by_name["hash_password"].kind == "function"
    assert by_name["AuthService"].kind == "class"
    assert by_name["AuthService.login"].kind == "method"
    assert "hash_password" in by_name["AuthService.login"].calls
    assert by_name["AuthService.validate_token"].start_line == 16  # starts at @staticmethod
    assert imports == ["hashlib"]


def test_javascript_symbols(sample_repo):
    symbols, imports = parse_code((sample_repo / "web/client.js").read_text(), "javascript")
    names = {s.name: s for s in symbols}
    assert {"ApiClient", "ApiClient.login", "formatUser"} <= set(names)
    assert "axios.post" in names["ApiClient.login"].calls
    assert imports == ['import axios from "axios";']


def test_other_languages():
    go, _ = parse_code('package m\nimport "fmt"\nfunc Run() { fmt.Println() }\n', "go")
    c, _ = parse_code("int main() { return 0; }\n", "c")
    java, _ = parse_code("class A {\n  void f() {}\n}\n", "java")
    assert [s.name for s in go] == ["Run"]
    assert [s.name for s in c] == ["main"]
    assert [s.name for s in java] == ["A", "A.f"]


def test_chunks_cover_every_line(sample_repo):
    for path, language in [("app/auth.py", "python"), ("web/client.js", "javascript")]:
        file = SourceFile(path, sample_repo / path, Segment.CODE, language)
        lines = (sample_repo / path).read_text().splitlines()
        chunks = chunk_code_file(file, Settings())
        covered = set()
        for chunk in chunks:
            assert chunk.text == "\n".join(lines[chunk.start_line - 1:chunk.end_line])
            covered.update(range(chunk.start_line, chunk.end_line + 1))
        assert {i for i, line in enumerate(lines, 1) if line.strip()} <= covered


def test_chunk_types(sample_repo):
    file = SourceFile("app/auth.py", sample_repo / "app/auth.py", Segment.CODE, "python")
    kinds = {(c.chunk_type, c.symbol) for c in chunk_code_file(file, Settings())}
    assert ("function", "hash_password") in kinds
    assert ("method", "AuthService.login") in kinds
    assert ("class", "AuthService") in kinds
    assert ("module", "") in kinds


def test_long_function_is_split(tmp_path):
    path = tmp_path / "big.py"
    path.write_text("def big():\n" + "".join(f"    x{i} = {i}\n" for i in range(150)))
    chunks = chunk_code_file(SourceFile("big.py", path, Segment.CODE, "python"), Settings())
    assert len(chunks) == 3
    assert all(c.symbol == "big" and c.end_line - c.start_line < 60 for c in chunks)
    assert chunks[-1].end_line == 151
