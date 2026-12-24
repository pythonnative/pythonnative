"""MkDocs hooks for the PythonNative docs site.

- Turns ```` ```python live="name" ```` fences into live examples: the code, a
  screenshot of it running, and (with JavaScript) an editor that runs it.
- Publishes the playground runtime under ``/playground/runtime/``, built from
  this checkout: the browser preview's page and WebAssembly renderer core, and
  the ``pythonnative`` package itself for Pyodide to import.
- Gives every page a meta description, and publishes ``llms.txt`` plus each
  hand-written page's Markdown source.
"""

from __future__ import annotations

import html
import importlib.util
import logging
import posixpath
import re
import shutil
import sys
import tomllib
import zipfile
from pathlib import Path
from typing import Any

from markupsafe import Markup

log = logging.getLogger("mkdocs.hooks.pythonnative")

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "src" / "pythonnative"
RUNTIME = Path(__file__).parent / "playground"

# Parts of the package that only run on a developer's machine or in a build.
PYODIDE_PYTHON = (3, 13)
SKIPPED = {"__pycache__", "cli", "devserver", "native", "project", "templates"}

LIVE = re.compile(
    r"^(?P<indent>[ ]*)```python live=\"(?P<name>[\w-]+)\"(?P<options>[^\n]*)\n(?P<code>.*?)^(?P=indent)```[ ]*$",
    re.MULTILINE | re.DOTALL,
)
OPTION = re.compile(r'([\w-]+)="([^"]*)"')
FENCE = re.compile(r"^[ ]*(`{3,}|~{3,}).*?^[ ]*\1[ ]*$", re.MULTILINE | re.DOTALL)

_sources: dict[str, tuple[str, str, str]] = {}


def on_config(config: Any) -> Any:
    """Give templates the package version and the home page's app."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    config.extra["release"] = project["version"]
    config.extra["showcase"] = Markup((Path(__file__).parent / "apps" / "habits.py").read_text(encoding="utf-8"))
    return config


def on_page_markdown(markdown: str, page: Any, config: Any, files: Any) -> str:
    """Expand live examples, and fill in the page's meta description."""
    if not page.meta.get("description"):
        summary = _summary(markdown)
        if summary:
            page.meta["description"] = summary
    if not page.file.src_uri.startswith("api/"):
        _sources[page.file.src_uri] = (page.canonical_url or page.url, page.meta.get("description", ""), markdown)

    def expand(match: re.Match[str]) -> str:
        return _live_block(match, page, files)

    return LIVE.sub(expand, markdown)


def on_post_build(config: Any) -> None:
    """Publish the playground runtime, Markdown sources, and ``llms.txt``."""
    site = Path(config.site_dir)
    build_runtime(site / "playground" / "runtime")
    _publish_sources(site, config)


def build_runtime(target: Path) -> None:
    """Write the self-contained page that runs PythonNative code in the browser."""
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    shutil.copytree(PACKAGE / "devserver" / "static", target / "static")
    for name in ("boot.js", "runner.py", "embed.css"):
        shutil.copy(RUNTIME / name, target / name)
    page = (PACKAGE / "devserver" / "static" / "index.html").read_text(encoding="utf-8")
    for old, new in {
        "</head>": '  <meta name="robots" content="noindex" />\n  <link rel="stylesheet" href="./embed.css" />\n</head>',
        'src="/static/shell.js"': 'src="./boot.js"',
        '"/static/': '"./static/',
        '"/devtools"': '"#"',
    }.items():
        if old not in page:
            raise RuntimeError(f"The preview page no longer contains {old!r}; update docs/_site/hooks.py")
        page = page.replace(old, new)
    (target / "index.html").write_text(page, encoding="utf-8")
    with zipfile.ZipFile(target / "pythonnative.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(PACKAGE.rglob("*")):
            relative = path.relative_to(PACKAGE)
            if path.suffix in {".py", ".json"} and not SKIPPED.intersection(relative.parts):
                info = zipfile.ZipInfo(f"pythonnative/{relative.as_posix()}")
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, path.read_bytes())
                if path.suffix == ".py" and sys.version_info[:2] == PYODIDE_PYTHON:
                    # Imports take most of the startup time without this. The hash is never checked.
                    code = compile(path.read_bytes(), f"/lib/pn/{info.filename}", "exec", dont_inherit=True)
                    data = importlib._bootstrap_external._code_to_hash_pyc(code, bytes(8), False)  # type: ignore
                    cache = f"{posixpath.dirname(info.filename)}/__pycache__/{path.stem}.cpython-313.pyc"
                    archive.writestr(zipfile.ZipInfo(cache), data, zipfile.ZIP_DEFLATED)


def _live_block(match: re.Match[str], page: Any, files: Any) -> str:
    name, code = match["name"], match["code"]
    options = dict(OPTION.findall(match["options"]))
    height = options.get("height", "320")
    alt = html.escape(options.get("alt", f"The {name.replace('-', ' ')} example running"), quote=True)
    folder = posixpath.dirname(page.file.src_uri) or "."
    images = []
    for scheme in ("light", "dark"):
        screen = f"assets/screens/{name}-{scheme}.webp"
        if files.get_file_from_path(screen) is None:
            log.warning(
                "No screenshot for live example '%s' in %s; run scripts/capture-docs.py", name, page.file.src_uri
            )
            continue
        source = posixpath.relpath(screen, folder)
        images.append(f'![{alt}]({source}#only-{scheme}){{ width="320" height="{height}" loading=lazy }}')
    lines = [
        f'<div class="pn-live" data-name="{name}" data-height="{height}" markdown>',
        "",
        '<div class="pn-live__code" markdown>',
        "",
        "```python" + (f' title="{options["title"]}"' if "title" in options else ""),
        *code.rstrip("\n").split("\n"),
        "```",
        "",
        "</div>",
        "",
        '<div class="pn-live__device" markdown>',
        "",
        " ".join(images),
        "",
        "</div>",
        "",
        "</div>",
    ]
    indent = match["indent"]
    # The fence's own lines already carry the indentation; the wrapper needs it added.
    body = set(range(5, 5 + len(code.rstrip("\n").split("\n"))))
    return "\n".join(line if index in body or not line else indent + line for index, line in enumerate(lines))


def _summary(markdown: str) -> str:
    """The first paragraph as plain text, cut at a sentence end near 160 characters."""
    text = FENCE.sub("", markdown)
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block or re.match(r"[#<!\-*|:=>\d`\[]", block) and not re.match(r"\[?`|\[[^\]]+\][\[(]|\*\*", block):
            continue
        plain = re.sub(r"!?\[([^\]]*)\](\[[^\]]*\]|\([^)]*\))", r"\1", block)
        plain = re.sub(r"[`*]|\{[^}]*\}", "", plain)
        plain = re.sub(r"\s+", " ", plain).strip()
        if len(plain) <= 165:
            return plain
        sentences = re.split(r"(?<=[.!?]) ", plain)
        result = sentences[0]
        for sentence in sentences[1:]:
            if len(result) + len(sentence) + 1 > 165:
                break
            result += " " + sentence
        return result if len(result) <= 200 else result[:197].rsplit(" ", 1)[0] + "..."
    return ""


def _publish_sources(site: Path, config: Any) -> None:
    lines = [
        f"# {config.site_name}",
        "",
        f"> {config.site_description}",
        "",
        "Each page below is also published as Markdown: add `index.md` to its URL.",
        "",
    ]
    for uri, (url, description, markdown) in _sources.items():
        folder = site / posixpath.relpath(url, config.site_url) if url.startswith("http") else site / url
        if folder.is_dir():
            (folder / "index.md").write_text(markdown, encoding="utf-8")
        title = next((line[2:].strip() for line in markdown.splitlines() if line.startswith("# ")), uri)
        lines.append(f"- [{title}]({url}): {description}" if description else f"- [{title}]({url})")
    lines += ["", f"- [API reference]({config.site_url}api/pythonnative/): Every public name, by module."]
    (site / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
