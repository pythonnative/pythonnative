#!/usr/bin/env python3
"""Check the Python in the docs against the package it documents.

Every ```` ```python ```` fence in ``docs/``, the README, and the package's
docstrings is parsed and type-checked with ``mypy --strict``. A snippet with
``import pythonnative as pn`` stands on its own, so an undefined name in it is an error
and ``pn lint`` checks it too. A shorter fragment may use names the surrounding
prose defines; its calls, props, and styles are still checked.

A fence that isn't meant to pass opts out with a comment on the line before it
that says why:

    <!-- check-docs: skip, it shows the error -->

Prose is checked for the punctuation the style guide rules out. Run it with:

    uv run --group docs python scripts/check-docs.py [path ...]
"""

import argparse
import ast
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(
    r"^(?P<indent>[ ]*)(?P<marks>`{3,})(?P<info>[^\n`]*)\n(?P<code>.*?)^(?P=indent)(?P=marks)[ ]*$", re.M | re.S
)
SNIPPET = re.compile(r"--8<-- \"[^\"]+\"")
SKIP = "<!-- check-docs: skip"
BANNED = {"\u2014": "an em dash", "\u201c": "a curly quote", "\u201d": "a curly quote", "\u2019": "a curly apostrophe"}
# The widest line the site's code column shows without scrolling.
WIDTH = 92

# A fragment leaves out what the prose around it already gave.
FRAGMENT = (
    "name-defined",
    "no-untyped-def",
    "no-untyped-call",
    "empty-body",
    "has-type",
    "misc",
    "return",
    "syntax",  # `async with` at the top level
    "top-level-await",
    "used-before-def",
)
# Files in a multi-file example import each other, and example apps import their own packages.
ALWAYS = ("import-not-found", "import-untyped", "untyped-decorator", "no-any-return")


@dataclass(frozen=True)
class Snippet:
    """One Python fence: where it starts, and its code without the indentation."""

    path: Path
    line: int
    code: str

    @property
    def complete(self) -> bool:
        """Whether the snippet imports PythonNative, and so should run by itself."""
        return re.search(r"^import pythonnative as pn$", self.code, re.M) is not None

    def place(self, line: int) -> str:
        """The ``path:line`` of a line inside the snippet."""
        return f"{self.path.relative_to(ROOT)}:{self.line + line}"


def fences(path: Path, text: str, offset: int = 0) -> list[Snippet]:
    """The Python fences in Markdown ``text``, leaving out the ones that opted out."""
    found = []
    for match in FENCE.finditer(text):
        info = match["info"].split()
        if not info or info[0] != "python" or SNIPPET.search(match["code"]):
            continue
        before = text[: match.start()]
        if before.rstrip().rsplit("\n", 1)[-1].strip().startswith(SKIP):
            continue
        indent = len(match["indent"])
        code = "\n".join(line[indent:] for line in match["code"].split("\n"))
        found.append(Snippet(path, offset + before.count("\n") + 1, code))
    return found


def docstring_fences(path: Path) -> list[Snippet]:
    """The Python fences in a module's docstrings."""
    text = path.read_text(encoding="utf-8")
    found = []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            if "```python" in node.value.value:
                found += fences(path, node.value.value, node.lineno - 1)
    return found


def check_prose(path: Path) -> list[str]:
    """Punctuation the style guide rules out, outside code."""
    text = FENCE.sub(lambda match: "\n" * match[0].count("\n"), path.read_text(encoding="utf-8"))
    problems = []
    for number, line in enumerate(text.split("\n"), 1):
        plain = re.sub(r"`[^`]*`", "", line)
        problems += [f"{path.relative_to(ROOT)}:{number}: {what}" for mark, what in BANNED.items() if mark in plain]
    return problems


def check_types(snippets: list[Snippet]) -> list[str]:
    """Type-check the snippets in one mypy run, and lint the complete ones."""
    if not snippets:
        return []
    problems = []
    with tempfile.TemporaryDirectory() as folder:
        names: dict[str, tuple[Snippet, int]] = {}
        for kind in ("complete", "fragment"):
            (Path(folder) / kind).mkdir()
            (Path(folder) / kind / "__init__.py").touch()
        for index, snippet in enumerate(snippets):
            try:
                ast.parse(snippet.code, type_comments=False)
            except SyntaxError as error:
                problems.append(f"{snippet.place(error.lineno or 1)}: {error.msg}")
                continue
            kind = "complete" if snippet.complete else "fragment"
            name = f"{kind}/snippet_{index}"
            head = "" if snippet.complete else "import pythonnative as pn\n"
            names[name] = (snippet, head.count("\n"))
            (Path(folder) / f"{name}.py").write_text(head + snippet.code, encoding="utf-8")
        config = Path(folder) / "mypy.ini"
        config.write_text(
            "[mypy]\nstrict = True\nwarn_unused_ignores = False\n"
            f"disable_error_code = {', '.join(ALWAYS)}\n"
            f"[mypy-fragment.*]\ndisable_error_code = {', '.join(ALWAYS + FRAGMENT)}\n",
            encoding="utf-8",
        )
        files = [f"{name}.py" for name in names]
        mypy = [
            sys.executable,
            "-m",
            "mypy",
            "--config-file",
            str(config),
            "--no-error-summary",
            "--hide-error-context",
        ]
        cache = ["--cache-dir", str(ROOT / ".mypy_cache" / "docs")]
        output = subprocess.run([*mypy, *cache, *files], cwd=folder, capture_output=True, text=True)
        if output.returncode not in (0, 1):
            raise SystemExit(output.stdout + output.stderr)
        lint = [sys.executable, "-m", "pythonnative.cli.pn", "lint"]
        linted = subprocess.run(
            [*lint, *[file for file in files if file.startswith("complete")]],
            cwd=folder,
            capture_output=True,
            text=True,
        )
        for line in [*output.stdout.splitlines(), *linted.stdout.splitlines()]:
            match = re.match(r"((?:complete|fragment)/snippet_\d+)\.py:(\d+):(?:\d+:)? ?(.*)", line)
            if match and not match[3].startswith("note:"):
                snippet, shift = names[match[1]]
                problems.append(f"{snippet.place(int(match[2]) - shift)}: {match[3]}")
    return problems


def main() -> int:
    """Check the requested files, or everything; returns the exit status."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("paths", nargs="*", type=Path, help="files or folders (default: the docs, README, and package)")
    options = parser.parse_args()
    paths = [
        found
        for path in options.paths
        for found in (sorted(path.resolve().rglob("*.[mp][dy]")) if path.is_dir() else [path.resolve()])
    ] or [
        *(path for path in sorted((ROOT / "docs").rglob("*.md"))),
        *(ROOT / name for name in ("README.md", "CONTRIBUTING.md")),
        *sorted((ROOT / "src" / "pythonnative").rglob("*.py")),
    ]
    snippets: list[Snippet] = []
    problems: list[str] = []
    for path in paths:
        if path.suffix == ".py":
            if "templates" not in path.parts:
                snippets += docstring_fences(path)
            continue
        snippets += fences(path, path.read_text(encoding="utf-8"))
        problems += check_prose(path)
    problems += [
        f"{snippet.place(number)}: {len(line)} characters wide; {WIDTH} fit without scrolling"
        for snippet in snippets
        for number, line in enumerate(snippet.code.split("\n"), 1)
        if snippet.path.suffix == ".md" and len(line) > WIDTH
    ]
    problems += check_types(snippets)
    print("\n".join(problems))
    print(f"{len(problems)} problems in {len(snippets)} snippets from {len(paths)} files")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
