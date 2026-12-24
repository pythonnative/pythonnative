"""Render components into a fake backend and query the result.

```python
import pythonnative as pn
from pythonnative.testing import render

@pn.component
def Counter() -> pn.Node:
    count, set_count = pn.use_state(0)
    return pn.Button(f"Count: {count}", on_press=lambda: set_count(count + 1))

def test_counter() -> None:
    result = render(Counter())
    assert result.get_by_text("Count: 0")
    result.press(result.get_by_text("Count: 0"))
    assert result.get_by_text("Count: 1")
```
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Generic, List, Optional, Tuple, TypeVar, Union

from ..element import Element, Node
from ..events import dispatch_event, get_event_registry
from .backend import FakeBackend, FakeView
from .clock import current_fake_clock
from .queries import Queries, _live

__all__ = ["FakeHost", "HookResult", "RenderResult", "render", "render_hook", "settle"]

T = TypeVar("T")
Target = Union[FakeView, int]

DEFAULT_VIEWPORT: Tuple[float, float] = (390.0, 844.0)

PRESSABLE_TYPES = frozenset({"Pressable", "Button"})
"""Native types whose ``disabled`` state also blocks presses on their descendants."""


def _flush_renders(reconciler: Any) -> bool:
    """Flush dirty components, then queued transitions; return whether anything is still pending."""
    reconciler.flush_dirty()
    return bool(reconciler._has_dirty_work() or reconciler.transitions.pending)


def settle(reconciler: Any = None, timeout: float = 1.0) -> None:
    """Pump the framework loop and flush pending renders until everything is idle.

    Use after triggering async work (``use_resource``, ``use_query``,
    transitions, coroutines started by handlers) so assertions see the
    settled tree. Under a [`fake_clock`][pythonnative.testing.fake_clock]
    only work due at the clock's current time runs; timers wait for
    ``clock.advance``.
    """
    from .. import runtime

    for _ in range(50):
        clock = current_fake_clock()
        if clock is not None:
            clock.run_until_idle()
            idle = True
        else:
            idle = runtime.drain(timeout)
        pending = _flush_renders(reconciler) if reconciler is not None else False
        if idle and not pending:
            return


class FakeHost:
    """A stand-in for the app around your screens, for testing focus and restored navigation.

    Pass as ``render(..., host=FakeHost())`` to provide restoration state.
    Screens remain in the logical tree. ``set_focused`` simulates the
    application entering or leaving the foreground.
    """

    def __init__(self, initial_state: Optional[Dict[str, Any]] = None) -> None:
        self.is_focused = True
        self.initial_state = initial_state
        self.options: List[Dict[str, Any]] = []
        self._focus_listeners: List[Callable[[bool], None]] = []

    def initial_navigation_state(self) -> Optional[Dict[str, Any]]:
        """Return the ``initial_state`` the host was constructed with (``None`` for a fresh root)."""
        return self.initial_state

    def set_screen_options(self, options: Dict[str, Any]) -> None:
        """Append a copy of ``options`` to ``options`` (see the ``title`` property)."""
        self.options.append(dict(options))

    def add_focus_listener(self, callback: Callable[[bool], None]) -> Callable[[], None]:
        """Register a focus callback fired by ``set_focused``; returns an unsubscribe callable."""
        self._focus_listeners.append(callback)
        return lambda: self._focus_listeners.remove(callback)

    def set_focused(self, focused: bool) -> None:
        """Simulate the platform covering (``False``) or revealing (``True``) the screen."""
        self.is_focused = focused
        for cb in list(self._focus_listeners):
            cb(focused)

    @property
    def title(self) -> Optional[str]:
        """The most recent ``title`` passed to ``set_screen_options``."""
        for options in reversed(self.options):
            if "title" in options:
                return options["title"]
        return None


class RenderResult(Queries):
    """Handle to a mounted tree: queries, events, re-render, unmount.

    Query methods come in four flavors, mirroring Testing Library:
    ``get_by_*`` returns exactly one match or raises ``LookupError``
    (with the tree dumped in the message), ``query_by_*`` returns the
    match or ``None``, ``get_all_by_*`` returns every match, and
    ``find_by_*`` waits for the match with
    [`wait_for`][pythonnative.testing.wait_for]. Matchers are exact
    strings, compiled regexes, or predicates. Views inside a
    ``display: "none"`` subtree (inactive tabs, covered stack screens)
    are skipped unless ``hidden=True`` is passed. See
    [`Queries`][pythonnative.testing.queries.Queries] for the full list,
    including ``get_by_role``, ``get_by_placeholder_text``, and
    ``get_by_display_value``.
    """

    def __init__(self, reconciler: Any, backend: FakeBackend, wrap: Callable[[Node], Element]) -> None:
        self.reconciler = reconciler
        self.backend = backend
        self._wrap = wrap
        _live.add(self)

    # -- tree -----------------------------------------------------------

    @property
    def root(self) -> Optional[FakeView]:
        """The root native view (``None`` after unmount)."""
        return self.reconciler.root_view()

    def views(self, *, hidden: bool = False) -> List[FakeView]:
        """Every live view, root first (includes detached ``Portal`` overlays)."""
        root = self.root
        out = list(root.walk(include_hidden=hidden)) if root is not None else []
        seen = {id(v) for v in out}
        for view in self.backend.views.values():
            if view.parent is None and view is not root and id(view) not in seen:
                out.extend(view.walk(include_hidden=hidden))
        return out

    def dump(self) -> str:
        """Indented text rendering of the live tree."""
        root = self.root
        return root.dump() if root is not None else "<unmounted>"

    # -- events ---------------------------------------------------------

    def fire(self, target: Target, event: str, *args: Any) -> None:
        """Dispatch ``event`` (an ``on_*`` prop name) to ``target`` and settle.

        Payloads are decoded through the element's contract the way the
        native bridge decodes them, so a handler receives the same types it
        gets on a device: ``fire(scroll, "on_scroll", {"x": 0, "y": 40})``
        delivers a [`ScrollEvent`][pythonnative.ScrollEvent], not a dict.

        Raises:
            LookupError: If no handler is registered for the event.
            TypeError: If the payload doesn't match the event's contract.
        """
        tag = target.tag if isinstance(target, FakeView) else int(target)
        if not get_event_registry().has(tag, event):
            native = self.backend.native.views.get(tag)
            motion = (native.props.get("_pn_motion") or {}) if native is not None else {}
            if event in (motion.get("events") or {}):
                # A worklet handler: the platform reports the event to the core, which runs it.
                self.backend.native.fire(tag, event, *args)
                self.settle()
                return
            raise LookupError(f"fire({target!r}, {event!r}): no handler registered\n\n{self.dump()}")
        dispatch_event(tag, event, *self._decoded(target, event, args))
        self.settle()

    def drag(
        self,
        target: Target,
        dx: float = 0.0,
        dy: float = 0.0,
        *,
        duration: float = 0.25,
        steps: int = 10,
        release: bool = True,
    ) -> None:
        """Drag a finger across ``target``'s gestures through the renderer core's gesture engine.

        The pointer goes down at the view's center, moves ``(dx, dy)`` points
        in ``steps`` even steps over ``duration`` seconds (which sets the
        release velocity), and lifts unless ``release`` is ``False``. Worklet
        callbacks run in the core; Python callbacks run here, and the tree
        settles afterward. UIKit's recognizers aren't simulated, as on the
        other headless paths.

        Raises:
            LookupError: If ``target`` has no gestures.
        """
        from ..bridge.core import POINTER_DOWN, POINTER_MOVE, POINTER_UP
        from ..runtime import get_loop

        tag = target.tag if isinstance(target, FakeView) else int(target)
        native = self.backend.native
        if not native.core.has_gestures(native.surface, tag):
            raise LookupError(f"drag({target!r}): the view has no gestures\n\n{self.dump()}")
        view = native.views.get(tag)
        x, y, width, height = view.frame if view is not None else (0.0, 0.0, 0.0, 0.0)
        cx, cy = width / 2, height / 2
        start = get_loop().time()
        events = [(POINTER_DOWN, 0, cx, cy, x + cx, y + cy, start)]
        for step in range(1, steps + 1):
            t = step / steps
            px, py = cx + dx * t, cy + dy * t
            events.append((POINTER_MOVE, 0, px, py, x + px, y + py, start + duration * t))
        if release:
            events.append((POINTER_UP, 0, cx + dx, cy + dy, x + cx + dx, y + cy + dy, start + duration))
        for event in events:
            native.pointer(tag, [event])
        self.settle()

    def presented_style(self, target: Target) -> Dict[str, Any]:
        """``target``'s style as the platform shows it: committed props with motion's writes on top."""
        tag = target.tag if isinstance(target, FakeView) else int(target)
        return self.backend.presented_style(tag)

    def presented_frame(self, target: Target) -> Tuple[float, float, float, float]:
        """``target``'s frame as the platform shows it, including layout animations."""
        tag = target.tag if isinstance(target, FakeView) else int(target)
        return self.backend.presented_frame(tag)

    def _decoded(self, target: Target, event: str, args: Tuple[Any, ...]) -> Tuple[Any, ...]:
        """Decode ``args`` through the target's contract when it declares ``event``."""
        from ..sdk.schema import COMPONENTS

        view = self._resolve(target)
        contract = COMPONENTS.get(view.type_name) if view is not None else None
        if contract is None or event.startswith("gesture:") or event not in contract.props:
            return args
        return tuple(contract.decode_event(event, list(args)))

    def _resolve(self, target: Target) -> Optional[FakeView]:
        return target if isinstance(target, FakeView) else self.backend.views.get(int(target))

    def press(self, target: Target, *, force: bool = False) -> None:
        """Fire ``on_press`` on ``target``.

        Like a real tap, the press is refused when the target is disabled
        (``disabled=True`` or ``accessibility_state={"disabled": True}``)
        or sits inside a disabled ``Pressable`` or ``Button``.

        Args:
            target: The view (or tag) to press.
            force: Dispatch even if the target is disabled.

        Raises:
            AssertionError: If the target is disabled and ``force`` is ``False``.
            LookupError: If no ``on_press`` handler is registered.
        """
        view = self._resolve(target)
        if view is not None and not force:
            blocker = view if view.disabled else None
            ancestor = view.parent
            while blocker is None and ancestor is not None:
                if ancestor.type_name in PRESSABLE_TYPES and ancestor.disabled:
                    blocker = ancestor
                ancestor = ancestor.parent
            if blocker is not None:
                where = "is disabled" if blocker is view else f"is inside disabled {blocker!r}"
                raise AssertionError(
                    f"press({view!r}): target {where}; pass force=True to press anyway\n\n{self.dump()}"
                )
        self.fire(target, "on_press")

    def act(self, fn: Callable[[], Any]) -> None:
        """Run ``fn`` (state setters, imperative calls) and settle so the next line sees the result."""
        fn()
        self.settle()

    def change_text(self, target: Target, value: str) -> None:
        """Fire ``on_change`` on a ``TextInput``."""
        self.fire(target, "on_change", value)

    def back(self) -> bool:
        """Simulate the system back action; returns whether a handler consumed it."""
        consumed = bool(self.reconciler.dispatch_back_press())
        self.settle()
        return consumed

    # -- lifecycle ------------------------------------------------------

    def settle(self, timeout: float = 1.0) -> None:
        """Flush pending renders and async work (see [`settle`][pythonnative.testing.settle])."""
        settle(self.reconciler, timeout)

    def _flush_renders(self) -> None:
        if self.reconciler.root is not None:
            _flush_renders(self.reconciler)

    def rerender(self, element: Node) -> None:
        """Reconcile a new root element (new props from outside the tree)."""
        self.reconciler.reconcile(self._wrap(element))
        self.settle()

    def unmount(self) -> None:
        """Unmount the tree, running effect cleanups and destroying every view."""
        self.reconciler.unmount()
        _live.discard(self)

    def __enter__(self) -> "RenderResult":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.unmount()


def render(
    element: Node,
    *,
    viewport: Optional[Tuple[float, float]] = DEFAULT_VIEWPORT,
    backend: Optional[FakeBackend] = None,
    host: Optional[FakeHost] = None,
    settle_first: bool = True,
) -> RenderResult:
    """Mount ``element`` into a [`FakeBackend`][pythonnative.testing.FakeBackend].

    Args:
        element: The element (or component call) to render.
        viewport: Size for the layout pass; ``None`` skips layout.
        backend: Reuse an existing backend (defaults to a fresh one).
        host: Render under a [`HostRoot`][pythonnative.navigation.host.HostRoot]
            with this fake host for focus and restoration state.
        settle_first: Drain async work and effects before returning.
    """
    from ..reconciler import Reconciler

    backend = backend if backend is not None else FakeBackend()
    reconciler = Reconciler(backend)
    if viewport is not None:
        reconciler.set_viewport_size(float(viewport[0]), float(viewport[1]))

    def wrap(node: Node) -> Element:
        if host is not None:
            from ..navigation.host import HostRoot

            return HostRoot(node, host=host)
        if isinstance(node, Element):
            return node
        from ..components import Fragment

        return Fragment(*(node if isinstance(node, (list, tuple)) else [node]))

    reconciler.mount(wrap(element))
    result = RenderResult(reconciler, backend, wrap)
    if settle_first:
        result.settle()
    return result


class HookResult(Generic[T]):
    """Handle returned by [`render_hook`][pythonnative.testing.render_hook].

    Attributes:
        current: The hook's most recent return value.
    """

    def __init__(self, result: RenderResult, box: Dict[str, Any], rerender: Callable[..., None]) -> None:
        self._result = result
        self._box = box
        self._rerender = rerender

    @property
    def current(self) -> T:
        """The value the hook returned on its most recent render."""
        return self._box["value"]

    @property
    def render_count(self) -> int:
        """How many times the hook has run since ``render_hook`` was called."""
        return self._box["renders"]

    def act(self, fn: Callable[[], Any]) -> None:
        """Run ``fn`` (typically a state setter) and settle."""
        fn()
        self._result.settle()

    def rerender(self, *args: Any, **kwargs: Any) -> None:
        """Re-run the hook with new arguments."""
        self._rerender(*args, **kwargs)

    def settle(self) -> None:
        """Flush pending renders and async work started by the hook."""
        self._result.settle()

    def unmount(self) -> None:
        """Unmount the harness component, running the hook's effect cleanups."""
        self._result.unmount()


def render_hook(hook: Callable[..., T], *args: Any, host: Optional[FakeHost] = None, **kwargs: Any) -> HookResult[T]:
    """Run ``hook(*args, **kwargs)`` inside a throwaway component.

    ```python
    result = render_hook(lambda: pn.use_state(0))
    value, set_value = result.current
    result.act(lambda: set_value(5))
    assert result.current[0] == 5
    ```
    """
    from ..component import component

    box: Dict[str, Any] = {"value": None, "renders": 0}

    @component
    def Harness(*, args: Tuple[Any, ...], kwargs: Dict[str, Any]) -> None:
        box["value"] = hook(*args, **kwargs)
        box["renders"] += 1
        return None

    result = render(Harness(args=tuple(args), kwargs=dict(kwargs)), host=host)

    def rerender(*new_args: Any, **new_kwargs: Any) -> None:
        result.rerender(Harness(args=tuple(new_args) or tuple(args), kwargs={**kwargs, **new_kwargs}))

    return HookResult(result, box, rerender)
