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

import argparse
import functools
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

import griffe
from markupsafe import Markup

import pythonnative
from pythonnative.cli import pn as pn_cli
from pythonnative.icons import icon_shapes

log = logging.getLogger("mkdocs.hooks.pythonnative")

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "src" / "pythonnative"
RUNTIME = Path(__file__).parent / "playground"

# Parts of the package that only run on a developer's machine or in a build.
PYODIDE_PYTHON = (3, 13)
SKIPPED = {"__pycache__", "cli", "devserver", "native", "project", "templates"}

# The lookbehind leaves the style guide's example of the syntax alone.
LIVE = re.compile(
    r"^(?<!````markdown\n)(?P<indent>[ ]*)```python live=\"(?P<name>[\w-]+)\"(?P<options>[^\n]*)\n"
    r"(?P<code>.*?)^(?P=indent)```[ ]*$",
    re.MULTILINE | re.DOTALL,
)
GALLERY = re.compile(r"^```gallery\n(?P<names>.*?)^```$", re.MULTILINE | re.DOTALL)
API = re.compile(r"^```api\n(?P<names>.*?)^```$", re.MULTILINE | re.DOTALL)
CLI = re.compile(r"^```cli\n(?P<command>.*?)\n```$", re.MULTILINE)
OPTION = re.compile(r'([\w-]+)="([^"]*)"')
FENCE = re.compile(r"^[ ]*(`{3,}|~{3,}).*?^[ ]*\1[ ]*$", re.MULTILINE | re.DOTALL)

# Stand-ins for components that draw nothing the playground can show.
TILE_ICONS = {
    "fragment": "group",
    "image": "image",
    "image-background": "wallpaper",
    "keyboard-avoiding-view": "keyboard",
    "refresh-control": "refresh-cw",
    "safe-area-view": "smartphone",
    "status-bar": "signal",
    "strict-mode": "shield-check",
    "web-view": "globe",
}

_sources: dict[str, tuple[str, str, str]] = {}
_sections: list[tuple[str, list[Any]]] = []


# Attributes on `<code>` mean a fence, so this leaves those alone.
SHORT_CODE = re.compile(r"(?<!<pre>)<code>(?=[^<]*[ -])([^<\n]{1,24})</code>")


def on_config(config: Any) -> Any:
    """Give templates the package version and the home page's app."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    config.extra["release"] = project["version"]
    config.extra["showcase"] = Markup((Path(__file__).parent / "apps" / "habits.py").read_text(encoding="utf-8"))
    return config


def on_nav(nav: Any, config: Any, files: Any) -> Any:
    """Remember the order of the pages for ``llms.txt``."""

    def pages(item: Any) -> list[Any]:
        return [page for child in item.children for page in pages(child)] if item.children else [item]

    _sections[:] = [(item.title or "", pages(item)) for item in nav.items]
    return nav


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

    # Search ranks what app developers look for first, and the package's internals last.
    section = page.file.src_uri.split("/")[0]
    rank = {"getting-started.md": 3, "guides": 2, "concepts": 2, "examples": 1.5, "meta": 0.8}.get(section, 1)
    if '!!! note "Internal"' in markdown:
        rank = 0.2
    page.meta.setdefault("search", {}).setdefault("boost", rank)
    markdown = LIVE.sub(expand, markdown)
    markdown = GALLERY.sub(lambda match: _gallery(match["names"].split(), page, files), markdown)
    if page.file.src_uri == "api/pythonnative.md":
        listed = {name for match in API.finditer(markdown) for name in match["names"].split()}
        for name in sorted(set(pythonnative.__all__) - listed):
            log.warning("pythonnative.%s isn't listed in docs/api/pythonnative.md", name)
    if page.file.src_uri == "api/component-properties.md":
        listed = set(re.findall(r"`(\w+)`", markdown))
        for name in sorted(set(pythonnative.Style.__annotations__) - listed):
            log.warning("Style property %s isn't described in %s", name, page.file.src_uri)
    if page.file.src_uri == "api/cli.md":
        for name in sorted(set(_commands()) - {match["command"] for match in CLI.finditer(markdown)}):
            log.warning("pn %s isn't documented in docs/api/cli.md", name)
    markdown = CLI.sub(lambda match: _command(match["command"]), markdown)
    return API.sub(lambda match: _api_table(match["names"].split()), markdown)


def on_page_content(html: str, page: Any, config: Any, files: Any) -> str:
    """Tidy the converted page.

    The anchors written as ``[](){ #name }`` become plain anchors instead of empty links,
    a table's blank corner becomes an ordinary cell, and short inline code such as
    ``pn deps --lock`` stays on one line.
    """
    html = html.replace('<a href="" id=', "<a id=").replace("<th></th>", "<td></td>")
    return SHORT_CODE.sub(r'<code class="pn-short">\1</code>', html)


def on_post_build(config: Any) -> None:
    """Publish the playground runtime, Markdown sources, and ``llms.txt``."""
    site = Path(config.site_dir)
    build_runtime(site / "playground" / "runtime")
    _publish_sources(site, config)
    _ignore_filler_words(site)
    for section, first in {"api": "pythonnative", "concepts": "mental-model", "meta": "faq"}.items():
        (site / section / "index.html").write_text(
            f'<!doctype html><title>Redirecting</title><link rel="canonical" href="{first}/">'
            f'<meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={first}/">'
            f'<a href="{first}/">Continue</a>\n',
            encoding="utf-8",
        )


FILLER = (
    "a an and are as at be can do does for from get how i if in into is it "
    "my of on or that the to what when where with"
)


def _ignore_filler_words(site: Path) -> None:
    """Drop words such as "a" and "to" from searches.

    The index leaves them out, but a search matches the start of a word, so "pass data to a
    screen" would find every word that starts with an "a". A search for one word stays as typed.
    """
    (worker,) = (site / "assets/javascripts/workers").glob("search.*.min.js")
    script = """\
const filler = new Set("%s".split(" "));
addEventListener("message", ({ data }) => {
  if (data.type !== 2 || data.data.includes('"')) return;
  const words = data.data.split(/\\s+/).filter((word) => !filler.has(word.toLowerCase()));
  if (words.some(Boolean)) data.data = words.join(" ");
});
"""
    worker.write_text(script % FILLER + worker.read_text(encoding="utf-8"), encoding="utf-8")


def build_runtime(target: Path) -> None:
    """Write the self-contained page that runs PythonNative code in the browser."""
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    shutil.copytree(PACKAGE / "devserver" / "static", target / "static")
    for name in ("boot.js", "runner.py", "embed.css"):
        shutil.copy(RUNTIME / name, target / name)
    page = (PACKAGE / "devserver" / "static" / "index.html").read_text(encoding="utf-8")
    for old, new in {
        "</head>": (
            '  <meta name="robots" content="noindex" />\n  <link rel="stylesheet" href="./embed.css" />\n</head>'
        ),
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
        '<div class="pn-live__box" markdown>',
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
        "",
        "</div>",
    ]
    indent = match["indent"]
    # The fence's own lines already carry the indentation; the wrapper needs it added.
    body = set(range(7, 7 + len(code.rstrip("\n").split("\n"))))
    return "\n".join(line if index in body or not line else indent + line for index, line in enumerate(lines))


def _gallery(names: list[str], page: Any, files: Any) -> str:
    """Tiles for component pages: each page's screenshot, title, and first sentence."""
    folder = posixpath.dirname(page.file.src_uri) or "."
    tiles = []
    for name in names:
        source = (ROOT / "docs" / "api" / "components" / f"{name}.md").read_text(encoding="utf-8")
        title = source.split("\n", 1)[0].removeprefix("# ")
        images = []
        for scheme in ("light", "dark"):
            screen = f"assets/screens/component-{name}-{scheme}.webp"
            if files.get_file_from_path(screen) is not None:
                link = f"{posixpath.relpath(screen, folder)}#only-{scheme}"
                images.append(f'![]({link}){{ width="320" loading=lazy }}')
        stage = (
            " ".join(images)
            or f'<svg viewBox="0 0 24 24" aria-hidden="true">{_icon(TILE_ICONS.get(name, "image"))}</svg>'
        )
        empty = "" if images else " pn-tile__stage--empty"
        tiles.append(
            f'<a class="pn-tile" href="{name}/" markdown="span">'
            f'<span class="pn-tile__stage{empty}">{stage}</span>'
            f'<span class="pn-tile__name">{title}</span>'
            f'<span class="pn-tile__text">{_summary(source).split(". ")[0].rstrip(".")}.</span></a>'
        )
    return '<div class="pn-gallery" markdown>\n\n' + "\n".join(tiles) + "\n\n</div>"


@functools.cache
def _commands() -> dict[str, Any]:
    actions = pn_cli._build_parser()._actions
    return next(action.choices for action in actions if isinstance(action, argparse._SubParsersAction))


def _command(name: str) -> str:
    """A `pn` command's usage and options, from its own argument parser."""
    parser = _commands()[name]
    usage, rows = [f"pn {name}"], []
    for action in parser._actions:
        if isinstance(action, argparse._HelpAction):
            continue
        metavar = action.metavar or action.dest
        if action.option_strings:
            takes = "" if action.nargs == 0 else f" {metavar.upper().replace('_', '-')}"
            label = ", ".join(f"`{option}{takes}`" for option in reversed(action.option_strings))
            usage += [] if "[options]" in usage else ["[options]"]
        else:
            shown = "|".join(action.choices) if action.choices else metavar + ("..." if action.nargs == "*" else "")
            optional = action.nargs in ("?", "*")
            usage.append(f"[{shown}]" if optional else f"{{{shown}}}" if action.choices else shown)
            label = f"`{metavar}`"
        text = html.escape(action.help or "", quote=False)
        text = re.sub(r"'(pn [a-z ]+)'", r"`\1`", text) or f"Default: `{action.default}`"
        text = re.sub(r"(?<![\w`-])(--[a-z][a-z-]*|\^\S+\$)", r"`\1`", text)
        rows.append(f"| {label} | {text} |")
    lines = ["```text", " ".join(usage), "```"]
    if rows:
        lines += ["", '<div class="pn-names" markdown>', "", "| Argument | |", "| --- | --- |", *rows, "", "</div>"]
    return "\n".join(lines)


@functools.cache
def _package() -> Any:
    return griffe.load("pythonnative", search_paths=[str(PACKAGE.parent)], docstring_parser="google")


def _api_table(names: list[str]) -> str:
    """A table linking each public name to its entry, with its docstring's first sentence."""
    rows = []
    for name in names:
        item = _package()[name]
        item = item.final_target if item.is_alias else item
        if item.is_module and name in item.members and not item.is_package:
            item = item[name]  # `component` and `style` share their names with their modules.
        text = item.docstring.value if item.docstring else ""
        if not text and item.is_attribute and item.value is not None:
            text = str(item.value)
        summary = re.split(r"(?<=[.:]) |\n\n|\n(?=[A-Z])", " ".join(text.split("\n\n")[0].split()))[0]
        if not summary:
            log.warning("pythonnative.%s has no docstring to summarize", name)
        summary = re.sub(r" \((RFC \d+)\)", "", summary.replace("``", "`").replace("|", "\\|")).rstrip(".:")
        path = item.path if item.path.endswith(f"{name}.{name}") else f"pythonnative.{name}"
        rows.append(f"| [`{name}`][{path}] | {summary} |")
    return '<div class="pn-names" markdown>\n\n| Name | |\n| --- | --- |\n' + "\n".join(rows) + "\n\n</div>"


def _icon(name: str) -> str:
    """A bundled icon's shapes as SVG markup."""
    shapes = []
    for shape in icon_shapes(name):
        attributes = " ".join(f'{key}="{value}"' for key, value in shape.items() if key != "kind")
        shapes.append(f"<{shape['kind']} {attributes}/>")
    return "".join(shapes)


def _summary(markdown: str) -> str:
    """The first paragraph as plain text, cut at a sentence end near 160 characters."""
    text = FENCE.sub("", markdown)
    for block in re.split(r"\n\s*\n", text):
        if block.startswith("    "):
            continue  # the body of an admonition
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
    for section, pages in _sections:
        listed = [page for page in pages if page.file and page.file.src_uri in _sources]
        if listed:
            lines += [f"## {section or listed[0].title}", ""]
            lines += [_publish_source(site, config, page) for page in listed] + [""]
    overview = f"- [Overview]({config.site_url}api/pythonnative/): Every public name, by module."
    lines += ["## API reference", "", overview]
    (site / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _publish_source(site: Path, config: Any, page: Any) -> str:
    """Write one page's Markdown, and return its line in ``llms.txt``."""
    url, description, markdown = _sources[page.file.src_uri]
    folder = site / posixpath.relpath(url, config.site_url) if url.startswith("http") else site / url
    if folder.is_dir():
        (folder / "index.md").write_text(markdown, encoding="utf-8")
    return f"- [{page.title}]({url}): {description}" if description else f"- [{page.title}]({url})"
