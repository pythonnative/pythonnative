"""Foreground / background app lifecycle state.

[`AppState`][pythonnative.AppState] exposes the current lifecycle phase
(``"active"``, ``"inactive"``, or ``"background"``) and lets you
subscribe to transitions. The native ``AppState`` module pushes a
``change`` event on every transition; off device, tests drive the same
path through
[`dispatch_app_state`][pythonnative.native_modules.app_state.dispatch_app_state].

Prefer the [`use_app_state`][pythonnative.use_app_state] hook inside
components; use the imperative API for non-UI code.

Example:
    ```python
    import pythonnative as pn

    @pn.component
    def Banner() -> pn.Node:
        state = pn.use_app_state()
        return pn.Text(f"App is {state}")
    ```
"""

from __future__ import annotations

from typing import Callable, List

from .. import diagnostics
from ..hooks import use_effect, use_state
from .registry import on_event

AppStateStatus = str  # "active" | "inactive" | "background"
"""Where the app is in its lifecycle: ``"active"``, ``"inactive"``, or ``"background"``."""

_VALID = ("active", "inactive", "background")
_current: AppStateStatus = "active"
_listeners: List[Callable[[AppStateStatus], None]] = []


class AppState:
    """Whether the app is active or in the background."""

    @staticmethod
    def current_state() -> AppStateStatus:
        """Return the current lifecycle phase."""
        return _current

    @staticmethod
    def add_listener(callback: Callable[[AppStateStatus], None]) -> Callable[[], None]:
        """Subscribe to lifecycle changes.

        Returns:
            A zero-arg function that unsubscribes when called.
        """
        _listeners.append(callback)

        def _unsubscribe() -> None:
            try:
                _listeners.remove(callback)
            except ValueError:
                pass

        return _unsubscribe


def dispatch_app_state(state: AppStateStatus) -> None:
    """Update the current state and notify every listener.

    Unknown values are ignored so a misbehaving host can't push garbage
    into the tree.
    """
    global _current
    if state not in _VALID or state == _current:
        return
    _current = state
    for listener in list(_listeners):
        try:
            listener(state)
        except Exception:
            diagnostics.swallowed("app_state.dispatch_app_state")


on_event("AppState", "change", lambda payload: dispatch_app_state(str(payload)))


def use_app_state() -> AppStateStatus:
    """Whether the app is active or in the background. Re-renders when it changes.

    Returns:
        The current lifecycle phase; the component re-renders whenever
        it changes.
    """
    state, set_state = use_state(_current)

    def _subscribe() -> Callable[[], None]:
        set_state(_current)
        return AppState.add_listener(set_state)

    use_effect(_subscribe, [])
    return state
