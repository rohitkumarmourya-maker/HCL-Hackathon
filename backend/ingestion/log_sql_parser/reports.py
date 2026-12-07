"""Test reports -> a summary piece plus one piece per failed test.

Supports JUnit XML (pytest, Maven, Jest, ...), pytest-json-report JSON, and anything else
(HTML report, other XML) as plain text.
"""

import re
from html.parser import HTMLParser

from defusedxml import ElementTree  # repo files are untrusted: blocks XML entity attacks

from ..linking import exception_types, find_references, resolve_path

MAX_DETAIL_CHARS = 5000
MAX_TEXT_CHARS = 5000


def _case(name, group="", status="passed", seconds=None, message="", details="", file=""):
    return {"name": name, "group": group, "status": status, "seconds": seconds,
            "message": message, "details": details, "file": file}


def junit_tests(text: str) -> list[dict] | None:
    """None if the XML is not a JUnit report."""
    root = ElementTree.fromstring(text)
    if root.tag not in ("testsuites", "testsuite"):
        return None
    tests = []
    for case in root.iter("testcase"):
        test = _case(case.get("name", "?"), case.get("classname", ""), seconds=case.get("time"),
                     file=case.get("file", ""))
        for tag, status in (("failure", "failed"), ("error", "error"), ("skipped", "skipped")):
            node = case.find(tag)
            if node is not None:
                test.update(status=status, message=node.get("message", ""), details=(node.text or "").strip())
                break
        tests.append(test)
    return tests


def pytest_json_tests(data: dict) -> list[dict]:
    tests = []
    for t in data["tests"]:
        file, _, name = t.get("nodeid", "?").partition("::")
        status = {"xfailed": "skipped", "xpassed": "passed"}.get(t.get("outcome"), t.get("outcome", "passed"))
        test = _case(name or file, file, status, (t.get("call") or {}).get("duration"), file=file)
        for phase in ("setup", "call", "teardown"):
            info = t.get(phase) or {}
            if info.get("outcome") == "failed":
                test.update(message=(info.get("crash") or {}).get("message", ""), details=str(info.get("longrepr", "")))
                break
        tests.append(test)
    return tests


def _report_file(test: dict, root) -> str:
    """tests/test_auth.py from the report's file attribute or a classname like tests.test_auth.TestLogin."""
    if test["file"] and (path := resolve_path(test["file"], root)):
        return path
    parts = test["group"].split(".")
    for cut in (len(parts), len(parts) - 1):
        for ext in (".py", ".java", ".ts", ".js"):
            if cut > 0 and (path := resolve_path("/".join(parts[:cut]) + ext, root)):
                return path
    return ""


def report_pieces(tests: list[dict], report_format: str, root) -> list[dict]:
    counts = {s: sum(t["status"] == s for t in tests) for s in ("passed", "failed", "error", "skipped")}
    failed = [t for t in tests if t["status"] in ("failed", "error")]
    summary = [f"Test report ({report_format}): {len(tests)} tests, {counts['passed']} passed, "
               f"{counts['failed']} failed, {counts['error']} errors, {counts['skipped']} skipped"]
    summary += [f"FAILED {t['group']}::{t['name']} - {t['message'][:200]}" for t in failed]
    passed = [t["name"] for t in tests if t["status"] == "passed"]
    if passed:
        summary.append("Passed: " + ", ".join(passed[:100]))

    pieces = [{"text": "\n".join(summary), "type": "test_summary", "header": "Test report summary",
               "extra": {**{f"tests_{k}": v for k, v in counts.items()}, "tests_total": len(tests),
                         "referenced_files": sorted({f for t in tests if (f := _report_file(t, root))}),
                         "referenced_symbols": [t["name"] for t in failed][:30]}}]
    for t in failed:
        text = f"Test {t['group']}::{t['name']} {t['status'].upper()}\nMessage: {t['message']}\n{t['details'][:MAX_DETAIL_CHARS]}"
        files, file_lines, symbols = find_references(text, root)
        test_file = _report_file(t, root)
        pieces.append({"text": text, "type": "test_failure", "symbol": t["name"],
                       "header": f"Failed test {t['name']}",
                       "extra": {"test_status": t["status"], "test_group": t["group"],
                                 "error_types": exception_types(text),
                                 "referenced_files": list(dict.fromkeys(([test_file] if test_file else []) + files)),
                                 "file_line_refs": file_lines,
                                 "referenced_symbols": [t["name"], *symbols]}})
    return pieces


class _TextOnly(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], False

    def handle_starttag(self, tag, attrs):
        self.skip = tag in ("script", "style")
        if tag in ("tr", "p", "div", "br", "li", "pre", "h1", "h2", "h3"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        self.skip = False

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def text_report_pieces(markup: str, root) -> list[dict]:
    """HTML or unknown XML: keep the visible text, cut into pieces."""
    parser = _TextOnly()
    parser.feed(markup)
    text = re.sub(r"\n\s*\n+", "\n", "".join(parser.parts)).strip()
    pieces = []
    for i in range(0, len(text), MAX_TEXT_CHARS):
        part = text[i:i + MAX_TEXT_CHARS]
        files, file_lines, symbols = find_references(part, root)
        pieces.append({"text": part, "type": "test_report", "header": "Test report (text)",
                       "extra": {"error_types": exception_types(part), "referenced_files": files,
                                 "file_line_refs": file_lines, "referenced_symbols": symbols}})
    return pieces
