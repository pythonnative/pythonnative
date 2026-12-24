#!/usr/bin/env python3
"""Run every live example in the docs and save its screenshots.

Each ```` ```python live="name" ```` fence under ``docs/`` runs in the
playground runtime that the site publishes, in light and dark mode, and the
result is written to ``docs/assets/screens/``. An example that raises fails
the script, so this doubles as an end-to-end test of the playground.

Run it after adding or changing a live example:

    uv run --group docs --with playwright python scripts/capture-docs.py [name ...]

Playwright drives an installed Chrome; set ``CHROME_BIN`` when it isn't found.
Pyodide comes from the CDN unless ``--pyodide`` names an unpacked npm package.
"""

import argparse
import functools
import io
import json
import os
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image
from playwright.sync_api import Page, Route, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SCREENS = DOCS / "assets" / "screens"
sys.path.insert(0, str(DOCS / "_site"))

import hooks  # noqa: E402

CDN = "https://cdn.jsdelivr.net/npm/pyodide@"
# The parent page: it relays messages to the frame and collects what comes back.
HOST = """<!doctype html><style>body{margin:0;background:transparent}iframe{border:0;display:block}</style>
<script>
window.messages = [];
addEventListener("message", (event) => {
  if (event.data?.source !== "pn-playground") return;
  messages.push(event.data);
  const run = {target: "pn-playground", type: "run", code: window.code};
  if (event.data.type === "ready") event.source.postMessage(run, "*");
});
</script>"""


class Handler(SimpleHTTPRequestHandler):
    """Serve the runtime quietly, with the types browsers insist on."""

    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".mjs": "text/javascript"}

    def log_message(self, *_args: object) -> None:
        """Keep requests out of the output."""


def examples() -> dict[str, tuple[str, int]]:
    """Every live example under ``docs/``, by name."""
    found: dict[str, tuple[str, int]] = {}
    for path in sorted(DOCS.rglob("*.md")):
        for match in hooks.LIVE.finditer(path.read_text(encoding="utf-8")):
            name = match["name"]
            if name in found:
                raise SystemExit(f"{path.relative_to(ROOT)}: the live example name '{name}' is used twice")
            indent = len(match["indent"])
            code = "\n".join(line[indent:] for line in match["code"].split("\n"))
            found[name] = (code, int(dict(hooks.OPTION.findall(match["options"])).get("height", "320")))
    return found


# An example's name, code, frame query, and window size.
Job = tuple[str, str, str, tuple[int, int]]


def capture(page: Page, base: str, code: str, query: str, size: tuple[int, int], settle: int) -> bytes:
    """Run ``code`` in the playground runtime and return a screenshot of it.

    Raises:
        RuntimeError: When the example reports an error or never starts.
    """
    page.set_viewport_size({"width": size[0], "height": size[1]})
    page.goto(f"{base}/host.html")
    page.evaluate(
        "([code, src, width, height]) => { window.code = code; const f = document.createElement('iframe');"
        " f.src = src; f.width = width; f.height = height; document.body.append(f); }",
        [code, f"index.html?{query}", *size],
    )
    page.wait_for_function("messages.some((m) => ['running', 'fatal', 'error'].includes(m.type))", timeout=60_000)
    page.wait_for_timeout(settle)
    errors = page.evaluate(
        "messages.filter((m) => m.type === 'error' || m.type === 'fatal').map((m) => m.text || m.type)"
    )
    warnings = page.evaluate("messages.filter((m) => /\\[PN\\] WARN/.test(m.text || '')).map((m) => m.text)")
    if errors or warnings:
        raise RuntimeError("\n".join([*errors, *warnings]))
    return page.screenshot(omit_background=True)


def save(name: str, png: bytes) -> None:
    """Write a screenshot as WebP, leaving the file alone when the picture didn't change."""
    target = SCREENS / f"{name}.webp"
    image = Image.open(io.BytesIO(png))
    data = io.BytesIO()
    image.save(data, "WEBP", quality=88, method=6)
    if not target.exists() or target.read_bytes() != data.getvalue():
        target.write_bytes(data.getvalue())
        print(f"  wrote {target.relative_to(ROOT)}")


def main() -> int:
    """Capture the requested examples; returns the exit status."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("names", nargs="*", help="examples to capture (default: all, plus the home page's phone)")
    parser.add_argument("--pyodide", type=Path, help="an unpacked pyodide npm package to use instead of the CDN")
    parser.add_argument("--settle", type=int, default=900, help="milliseconds to wait before each picture")
    parser.add_argument("--workers", type=int, default=4, help="how many browsers to run at once")
    parser.add_argument("--check", action="store_true", help="only run the examples; don't write pictures")
    options = parser.parse_args()

    catalog = examples()
    unknown = set(options.names) - set(catalog) - {"habits-phone"}
    if unknown:
        parser.error(f"no live example named {', '.join(sorted(unknown))}")
    jobs: list[Job] = [
        (name, code, f"width=320&height={height}", (320, height)) for name, (code, height) in catalog.items()
    ]
    habits = (DOCS / "_site" / "apps" / "habits.py").read_text(encoding="utf-8")
    jobs.append(("habits-phone", habits, "device=iphone-15", (455, 914)))
    if options.names:
        jobs = [job for job in jobs if job[0] in options.names]
    SCREENS.mkdir(parents=True, exist_ok=True)

    def from_disk(route: Route) -> None:
        name = route.request.url.rsplit("/", 1)[-1]
        kind = "text/javascript" if name.endswith(("js", "mjs")) else "application/wasm"
        route.fulfill(
            path=options.pyodide / name,
            content_type=kind if name.endswith(("js", "wasm")) else "application/octet-stream",
            headers={"access-control-allow-origin": "*"},
        )

    def run(base: str, share: list[Job]) -> list[str]:
        """Run some of the examples in a browser of their own; returns the ones that failed."""
        failed = []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get("CHROME_BIN") or None)
            context = browser.new_context(device_scale_factor=2)
            if options.pyodide:
                context.route(f"{CDN}*/**", from_disk)
            for name, code, query, size in share:
                print(name, flush=True)
                for scheme in ("light",) if options.check else ("light", "dark"):
                    page = context.new_page()
                    try:
                        png = capture(page, base, code, f"{query}&scheme={scheme}", size, options.settle)
                    except Exception as error:
                        failed.append(name)
                        messages = json.dumps(page.evaluate("messages"), indent=1)[-3000:]
                        print(f"{name} FAILED ({scheme}): {error}\n{messages}", flush=True)
                        break
                    finally:
                        page.close()
                    if not options.check:
                        save(f"{name}-{scheme}", png)
            browser.close()
        return failed

    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(options.workers) as pool:
        hooks.build_runtime(Path(folder) / "runtime")
        (Path(folder) / "runtime" / "host.html").write_text(HOST, encoding="utf-8")
        handler = functools.partial(Handler, directory=str(Path(folder) / "runtime"))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        shares = [jobs[start :: options.workers] for start in range(options.workers)]
        failed = [name for names in pool.map(functools.partial(run, base), shares) for name in names]
        server.shutdown()
    if failed:
        print(f"{len(failed)} of {len(jobs)} examples failed: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
