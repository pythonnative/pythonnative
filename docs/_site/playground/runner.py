"""Host PythonNative inside a docs page.

Python runs in Pyodide on the page's own thread, next to the browser
preview's renderer core, so the preview's transport calls the page
directly instead of over a WebSocket. Everything else (mounting, Fast
Refresh, error screens) is the preview's own code.
"""

import contextlib
import importlib
import io
import os
import sys
from typing import Any, List

import js

from pythonnative import bridge, diagnostics
from pythonnative.bridge import codec
from pythonnative.bridge.web import WebTransport
from pythonnative.errors import ErrorReport
from pythonnative.hosts.base import ScreenHost
from pythonnative.preview import PreviewSession

ROOT = "/home/pyodide"
ENTRY = "app.main"
MAIN = f"{ROOT}/app/main.py"


class InPageTransport(WebTransport):
    """The preview's transport with the page's handlers called directly."""

    asynchronous_commits = False

    def _request(self, message: List[Any]) -> Any:
        return js.pnRequest(codec.dumps(message))


class Peer:
    """The page, as the transport's connected client."""

    def send(self, text: str) -> None:
        """Deliver one message to the page."""
        js.pnRequest(text)


class Server:
    """The part of ``DevServer`` a session reads."""

    project_name = "playground"


class Session(PreviewSession):
    """The preview's session without a dev server, a file watcher, or DevTools."""

    def __init__(self) -> None:
        self.project_root = ROOT
        self.entry_module = ENTRY
        self.log = lambda line: print(line, file=sys.stderr)
        self.server = Server()
        self.transport = InPageTransport(log=self.log)
        self.transport.on_peer_changed = self._on_peer_changed
        self.transport.on_dev_message = self._on_dev_message
        diagnostics.set_dev_mode(True)
        diagnostics.set_error_reporter(self, self._report_error)
        diagnostics.add_listener(self._describe_error)
        bridge.set_transport(self.transport)

    def _describe_error(self, report: ErrorReport) -> None:
        """Tell the page about an error, with the traceback cut down to the example's own code."""
        if report.level != "error":
            return
        lines = [f"{report.type}: {report.message}" if report.message else report.type]
        for frame in reversed(report.frames):
            if not frame.framework:
                lines += [f"  line {frame.line}, in {frame.function}", f"    {frame.code}"]
        self.transport.send_dev({"type": "error", "phase": report.phase, "text": "\n".join(lines)})


def _show_redbox(self: ScreenHost, exc: BaseException, phase: str = "render") -> None:
    # The page prints `_describe_error`'s version, so drop the full traceback.
    with contextlib.redirect_stderr(io.StringIO()):
        _original_show_redbox(self, exc, phase)


_original_show_redbox = ScreenHost.show_redbox
ScreenHost.show_redbox = _show_redbox  # type: ignore[method-assign]

os.makedirs(os.path.dirname(MAIN), exist_ok=True)
open(f"{ROOT}/app/__init__.py", "w").close()
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True

peer = Peer()
session = Session()
_mounted = False


def receive(text: str) -> None:
    """Handle one frame from the page."""
    session.transport.on_preview_message(peer, text)


def _write(code: str) -> None:
    # Examples in the docs often define one component and stop there; mount the last one.
    suffix = (
        "\n\nif 'App' not in globals():\n"
        "    App = [value for value in list(globals().values()) if isinstance(value, pn.Component)][-1]\n"
    )
    with open(MAIN, "w") as file:
        file.write(code + suffix)
    importlib.invalidate_caches()


def run(code: str, fresh: bool = False) -> None:
    """Mount ``code``, or Fast Refresh the running app to it.

    ``fresh`` discards component state by remounting.
    """
    global _mounted
    _write(code)
    if _mounted and not fresh and ENTRY in sys.modules:
        session.transport.post_to_application(_refresh)
        return
    for name in [name for name in sys.modules if name == "app" or name.startswith("app.")]:
        del sys.modules[name]
    if not _mounted:
        _mounted = True
        session.transport.on_preview_connected(peer, {})
    else:
        session.transport.post_to_application(lambda: session._on_dev_message({"type": "remount"}))


def _refresh() -> None:
    from pythonnative.hosts import live_hosts
    from pythonnative.hot_reload import apply_reload

    hosts = list(live_hosts())
    if not hosts:
        # The first import failed, so there is no screen to refresh yet.
        session._on_dev_message({"type": "remount"})
        return
    result = apply_reload([ENTRY], hosts)
    ok = result.mode != "error"
    session.transport.send_dev(
        {"type": "reload", "ok": ok, "mode": result.mode, "modules": result.reloaded, "error": result.error, "ms": 0}
    )
