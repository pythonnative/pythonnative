"""Hook primitives for function components.

Provides React-like hooks for managing state, effects, memoization, and
context within components decorated with
[`component`][pythonnative.component.component]. Hooks must be called at the top
level of a component (not inside conditionals or loops) so they map to
the same slot across renders. In dev mode the framework verifies this
and raises [`HookOrderError`][pythonnative.diagnostics.HookOrderError]
on a violation instead of silently cross-wiring state.

Two effect phases exist, mirroring React:

- [`use_layout_effect`][pythonnative.use_layout_effect] callbacks run
  in the commit phase, after native has mounted the commit and laid it
  out, and before passive effects. They can read committed frames and
  issue imperative view commands. Native draws on its own thread, so
  the user may already see the committed frame; state a layout effect
  sets commits in a following transaction.
- [`use_effect`][pythonnative.use_effect] callbacks (passive effects)
  run after the layout effects, at the end of the same commit. An
  effect may be an ``async def``; it runs as a task on the framework
  loop and is cancelled when its dependencies change or the component
  unmounts.

The current hook state travels in a ``contextvars`` context rather
than a plain global, so ``async def`` component bodies keep their hook
identity across ``await`` boundaries even when several coroutine
renders interleave on the event loop.

Hooks talk to the reconciler through the small
[`RenderOwner`][pythonnative.hooks.RenderOwner] protocol (mark a
component dirty, request a render, defer a transition, register a back
handler). That is the whole contract between the two modules.

Example:
    ```python
    import pythonnative as pn

    @pn.component
    def Counter(initial: int = 0) -> pn.Node:
        count, set_count = pn.use_state(initial)
        return pn.Column(
            pn.Text(f"Count: {count}"),
            pn.Button("+", on_press=lambda: set_count(count + 1)),
        )
    ```
"""

from __future__ import annotations

import asyncio
import inspect
import sys
import weakref
from contextvars import ContextVar, Token
from dataclasses import dataclass, field, replace
from typing import (
    Any,
    Awaitable,
    Callable,
    Dict,
    Generic,
    List,
    Optional,
    Protocol,
    Sequence,
    Tuple,
    TypeVar,
    Union,
    overload,
)

from . import diagnostics
from . import journal as _journal
from .appearance import ColorScheme
from .element import Element, Node
from .equality import equal
from .platform_metrics import SafeAreaInsets, WindowDimensions
from .runtime import TaskScope, _scope, call_on_application_thread
from .scheduler import TransitionQueue, in_transition, run_in_transition, run_urgently, schedule_trigger
from .suspense import Resource

T = TypeVar("T")
S = TypeVar("S")
A = TypeVar("A")

StateSetter = Callable[[Union[T, Callable[[T], T]]], None]
"""Setter returned by [`use_state`][pythonnative.use_state]: accepts a value or ``current -> new``."""

Deps = Optional[Sequence[object]]
"""Values that decide when a hook runs again.

``None`` means every render for ``use_effect``, ``use_layout_effect``,
``use_memo``, and ``use_callback``, and only the first for ``use_query`` and
``use_resource``.
"""

_SENTINEL = object()

# Immutable environments are inherited by asyncio tasks. Never mutate the
# mapping or its tuples after publication to an execution context.
_providers: ContextVar[Dict[int, Tuple[Any, ...]]] = ContextVar("pn_providers", default={})


def provider_environment() -> Dict[int, Any]:
    """Return the current immutable provider environment for render identity."""
    return {key: stack[-1][0] for key, stack in _providers.get().items()}


# The component whose body is currently executing. A ContextVar (not a
# global or thread-local) so coroutine component bodies resume with the
# right hook state after every ``await``, no matter how renders
# interleave on the loop.
_hook_context: ContextVar[Optional["HookState"]] = ContextVar("pn_hook_state", default=None)


# ======================================================================
# Reconciler contract
# ======================================================================


class RenderOwner(Protocol):
    """What a hook needs from the object that renders its component.

    The reconciler implements this; tests may substitute a stub.
    """

    transitions: TransitionQueue

    def mark_dirty(self, vnode: Any) -> None:
        """Queue ``vnode``'s component for a local re-render."""

    def request_render(self) -> None:
        """Ask the host to flush dirty components (may be deferred)."""

    def request_transition(self) -> None:
        """Ask for a transition render after urgent work."""

    def register_back_handler(self, handler: Callable[[], bool]) -> Callable[[], None]:
        """Register a system back-press handler; returns an unregister callable."""


# ======================================================================
# Ref
# ======================================================================


class Ref(Generic[T]):
    """A box whose ``current`` you can change, from [`use_ref`][pythonnative.use_ref].

    A ``Ref`` holds one value on its ``current`` attribute. Mutating
    ``current`` never triggers a re-render, which makes refs the right
    place for timers, last-seen values, and imperative handles.

    When a ``Ref`` is passed to a built-in element via the ``ref=``
    prop, the reconciler publishes a typed imperative handle on
    ``current`` after commit (a ``TextInputHandle`` for ``TextInput``, a
    ``ScrollViewHandle`` for ``ScrollView``, a plain ``ViewHandle`` with
    ``tag`` and ``frame`` for everything else; see
    ``pythonnative.handles``) and clears it back to ``None`` on unmount.
    Composite components (e.g. [`FlatList`][pythonnative.FlatList])
    instead publish a controller object on ``current`` via
    [`use_imperative_handle`][pythonnative.use_imperative_handle].

    Attributes:
        current: The referenced value.
    """

    __slots__ = ("current",)

    def __init__(self, initial: T = None) -> None:  # type: ignore[assignment]
        self.current: T = initial

    def __setattr__(self, name: str, value: Any) -> None:
        if _journal.journal_active:
            _journal.record_attribute(self, name)
        object.__setattr__(self, name, value)

    def __repr__(self) -> str:
        return f"Ref({self.current!r})"


# ======================================================================
# Hook state container
# ======================================================================


class HookState:
    """Per-instance storage for one component's hooks.

    Each component instance owns one ``HookState``. Hooks are matched
    to slots by call order, so they must always be called in the same
    order across renders. Effects scheduled during render are deferred
    (layout effects into ``_pending_layout_effects``, passive effects
    into ``_pending_effects``) and flushed by the reconciler in two
    phases after native mutations commit.

    Attributes:
        states: One entry per ``use_state`` / ``use_reducer`` call.
        effects: One ``(deps, cleanup)`` tuple per ``use_effect`` call.
        layout_effects: One ``(deps, cleanup)`` tuple per
            ``use_layout_effect`` call.
        memos: One ``(deps, value)`` tuple per ``use_memo`` / ``use_callback``.
        refs: One [`Ref`][pythonnative.Ref] per ``use_ref`` call.
        owner: The [`RenderOwner`][pythonnative.hooks.RenderOwner]
            (reconciler) this component is mounted in, or ``None``.
        vnode: The reconciler's node for this component, or ``None``.
    """

    __slots__ = (
        "states",
        "_setters",
        "_state_queues",
        "_reducers",
        "_dispatchers",
        "effects",
        "layout_effects",
        "memos",
        "refs",
        "resources",
        "state_index",
        "effect_index",
        "layout_effect_index",
        "memo_index",
        "ref_index",
        "resource_index",
        "context_deps",
        "owner",
        "vnode",
        "_pending_effects",
        "_pending_layout_effects",
        "_pending_effects_mark",
        "_pending_layout_effects_mark",
        "_dirty",
        "_hook_log",
        "_hook_signature",
        "_component_name",
        "_async_task",
        "_async_inputs",
        "task_scope",
        "strict",
        "_strict_effects",
        "_journal_stamp",
        "__weakref__",
    )

    _JOURNALED = (  # Kept for reference: the fields ``_capture`` records.
        "states",
        "_setters",
        "_state_queues",
        "_reducers",
        "_dispatchers",
        "effects",
        "layout_effects",
        "memos",
        "refs",
        "resources",
        "context_deps",
        "owner",
        "vnode",
        "_pending_effects",
        "_pending_layout_effects",
        "_dirty",
        "_hook_signature",
        "_component_name",
        "_async_task",
        "_async_inputs",
        "task_scope",
    )
    """Fields a render pass's journal restores on rollback.

    The hook cursors, the dev-mode hook log, and the effect-queue marks are
    reset by ``begin_render`` and aren't journaled.
    """

    def __init__(self) -> None:
        self._journal_stamp = _journal.stamp()
        self.states: List[Any] = []
        self._setters: Dict[int, Callable[[Any], None]] = {}
        self._state_queues: Dict[int, Tuple[Any, List[Any]]] = {}
        self._reducers: Dict[int, Callable] = {}
        self._dispatchers: Dict[int, Callable] = {}
        self.effects: List[Tuple[Any, Any]] = []
        self.layout_effects: List[Tuple[Any, Any]] = []
        self.memos: List[Tuple[Any, Any]] = []
        self.refs: List[Ref] = []
        # One ``(deps, Resource)`` per ``use_resource`` call.
        self.resources: List[Tuple[Any, Resource]] = []
        self.state_index: int = 0
        self.effect_index: int = 0
        self.layout_effect_index: int = 0
        self.memo_index: int = 0
        self.ref_index: int = 0
        self.resource_index: int = 0
        # Contexts read during the last completed render, keyed by
        # ``id(context)``. The reconciler consults this when a
        # Provider's value changes so consumers re-render even when a
        # memoized ancestor skipped (reactive context).
        self.context_deps: Dict[int, Any] = {}
        self.owner: Optional[RenderOwner] = None
        self.vnode: Any = None
        self._pending_effects: List[Tuple[int, Callable, Any]] = []
        self._pending_layout_effects: List[Tuple[int, Callable, Any]] = []
        # Cleared by the reconciler after each successful render.
        # ``use_state`` / ``use_reducer`` setters flip it to ``True``
        # whenever they actually mutate state, so a memoized component
        # still re-renders even when its props didn't change.
        self._dirty: bool = False
        # Dev-mode hook-order guard: the sequence of hook kinds called
        # during the in-flight render, and the signature captured from
        # the first successful render.
        self._hook_log: Optional[List[str]] = None
        self._hook_signature: Optional[List[str]] = None
        self._component_name: str = ""
        # For ``async def`` components: the asyncio task running the
        # in-flight body, cancelled when a newer render supersedes it.
        self._async_task: Any = None
        self._async_inputs: Any = None
        self.task_scope = TaskScope("component")
        # Effect-queue lengths at ``begin_render``, so a suspended
        # render can be rolled back without double-queueing effects.
        self._pending_effects_mark: int = 0
        self._pending_layout_effects_mark: int = 0
        # Strict mode (development only): bodies, initializers, updaters,
        # and memo factories run twice, and mount effects run, clean up,
        # and run again. ``_strict_effects`` holds the effect phases whose
        # mount double-run is still due.
        self.strict: bool = False
        self._strict_effects: int = 0

    def _capture(self) -> Tuple[Any, ...]:
        """What a render pass can change, for the render journal.

        A render replaces ``states`` entries, ``memos`` entries, and
        ``resources`` entries, so those are copied. The effect queues only
        grow during a render, so their lengths suffice. The effect and ref
        slots grow only when a render calls a hook the previous one
        didn't, and a slot left over by a rolled-back render reads as
        a fresh one.
        """
        resources = self.resources
        return (
            self.states.copy(),
            self.memos.copy(),
            resources.copy() if resources else resources,
            self._pending_effects,
            len(self._pending_effects),
            self._pending_layout_effects,
            len(self._pending_layout_effects),
            self._setters,
            self._state_queues,
            self._reducers,
            self._dispatchers,
            self.context_deps,
            self.owner,
            self.vnode,
            self._dirty,
            self._hook_signature,
            self._component_name,
            self._async_task,
            self._async_inputs,
            self.task_scope,
        )

    def _restore(self, values: Tuple[Any, ...]) -> None:
        (
            self.states,
            self.memos,
            self.resources,
            self._pending_effects,
            pending_effects,
            self._pending_layout_effects,
            pending_layout_effects,
            self._setters,
            self._state_queues,
            self._reducers,
            self._dispatchers,
            self.context_deps,
            self.owner,
            self.vnode,
            self._dirty,
            self._hook_signature,
            self._component_name,
            self._async_task,
            self._async_inputs,
            self.task_scope,
        ) = values
        del self._pending_effects[pending_effects:]
        del self._pending_layout_effects[pending_layout_effects:]

    # ------------------------------------------------------------------
    # Render lifecycle
    # ------------------------------------------------------------------

    def begin_render(self, component_name: str = "") -> None:
        """Prepare for a render pass: reset cursors and the dev-mode hook log."""
        self.state_index = 0
        self.effect_index = 0
        self.layout_effect_index = 0
        self.memo_index = 0
        self.ref_index = 0
        self.resource_index = 0
        self.context_deps = {}
        if component_name:
            self._component_name = component_name
        self._hook_log = [] if diagnostics._dev_mode else None
        self._pending_effects_mark = len(self._pending_effects)
        self._pending_layout_effects_mark = len(self._pending_layout_effects)

    def abort_render(self) -> None:
        """Roll back a suspended render's effect queue.

        A suspended body re-runs from the top on retry, so any effects
        it queued before suspending would otherwise be queued twice.
        """
        del self._pending_effects[self._pending_effects_mark :]
        del self._pending_layout_effects[self._pending_layout_effects_mark :]
        self._hook_log = None

    def finish_render(self) -> None:
        """Finalize a successful render: lock in / verify the hook signature.

        Raises:
            HookOrderError: In dev mode, when this render called fewer
                hooks than the previous one.
        """
        log = self._hook_log
        self._hook_log = None
        if log is None:
            return
        if self._hook_signature is None:
            self._hook_signature = log
            return
        if len(log) < len(self._hook_signature):
            missing = self._hook_signature[len(log)]
            raise diagnostics.HookOrderError(
                f"{self._component_name or 'Component'} rendered fewer hooks than the previous "
                f"render (expected {missing!r} at position {len(log) + 1}). Hooks must be called "
                "unconditionally, in the same order, on every render."
            )

    def record_hook(self, kind: str) -> None:
        """Record a hook call for the dev-mode order guard.

        Raises:
            HookOrderError: In dev mode, when the hook at this position
                differs from (or extends past) the previous render.
        """
        log = self._hook_log
        if log is None:
            return
        position = len(log)
        log.append(kind)
        signature = self._hook_signature
        if signature is None:
            return
        if position >= len(signature):
            raise diagnostics.HookOrderError(
                f"{self._component_name or 'Component'} rendered more hooks than the previous "
                f"render ({kind!r} at position {position + 1}). Hooks must be called "
                "unconditionally, in the same order, on every render."
            )
        if signature[position] != kind:
            raise diagnostics.HookOrderError(
                f"{self._component_name or 'Component'} called {kind!r} at position "
                f"{position + 1}, but the previous render called {signature[position]!r} there. "
                "Hooks must be called unconditionally, in the same order, on every render."
            )

    def reset_hook_signature(self) -> None:
        """Forget the recorded hook signature (used by Fast Refresh)."""
        self._hook_signature = None

    # ------------------------------------------------------------------
    # Effects
    # ------------------------------------------------------------------

    def flush_layout_effects(self) -> None:
        """Run layout effects queued during render (commit phase, after native mounted it)."""
        pending = self._pending_layout_effects
        self._pending_layout_effects = []
        self._pending_layout_effects_mark = 0
        if self._strict_effects & _LAYOUT_PHASE:
            self._strict_effects &= ~_LAYOUT_PHASE
            _run_effects(self.layout_effects, pending, self.task_scope)
            _remount_effects(self.layout_effects, pending)
        _run_effects(self.layout_effects, pending, self.task_scope)

    def flush_pending_effects(self) -> None:
        """Run passive effects queued during render, after native commit.

        For each pending effect, the previous cleanup is invoked first
        (if any), then the new effect callback. The new return value
        becomes the next cleanup. Effects that are ``async def`` (or
        that return an awaitable) run as tasks on the framework loop;
        their cleanup cancels the task, and a callable returned by the
        coroutine runs as an additional cleanup once it completed.

        An effect that raises leaves no cleanup behind (its previous one
        already ran), and the component's remaining effects still run;
        the first error then propagates to the nearest error boundary.
        """
        pending = self._pending_effects
        self._pending_effects = []
        self._pending_effects_mark = 0
        if self._strict_effects & _PASSIVE_PHASE:
            self._strict_effects &= ~_PASSIVE_PHASE
            _run_effects(self.effects, pending, self.task_scope)
            _remount_effects(self.effects, pending)
        _run_effects(self.effects, pending, self.task_scope)

    def apply_transition_updates(self) -> bool:
        """Apply the state updates queued by transitions, in order; return whether state changed.

        Urgent updates made after a transition update are queued too
        (and were applied eagerly), so replaying the queue from its base
        value keeps every update's order.
        """
        queues = self._state_queues
        if not queues:
            return False
        self._state_queues = {}
        if self.task_scope.closed:
            return False
        changed = False
        states = self.states
        strict = self.strict
        for idx, (value, updates) in queues.items():
            for update in updates:
                if callable(update):
                    if strict:
                        # Strict mode: run the updater (or reducer) twice, as urgent updates do.
                        update(value)
                    value = update(value)
                else:
                    value = update
            if not equal(states[idx], value):
                states[idx] = value
                changed = True
        if changed:
            self._dirty = True
        return changed

    def cleanup_all_effects(self) -> None:
        """Run every outstanding cleanup function, then clear state.

        Layout-effect cleanups run before passive-effect cleanups,
        matching the mount order in reverse. Also cancels in-flight
        resources and any pending ``async def`` body. Called when the
        component instance is unmounted by the reconciler.
        """
        for i, (_deps, cleanup) in enumerate(self.layout_effects):
            _run_cleanup(cleanup)
            self.layout_effects[i] = (_SENTINEL, None)
        for i, (_deps, cleanup) in enumerate(self.effects):
            _run_cleanup(cleanup)
            self.effects[i] = (_SENTINEL, None)
        self._pending_effects = []
        self._pending_layout_effects = []
        self._pending_effects_mark = 0
        self._pending_layout_effects_mark = 0
        for _deps, resource in self.resources:
            try:
                resource.cancel()
            except Exception:
                pass
        self.resources = []
        self.task_scope.close()
        driver = self._async_task
        self._async_task = None
        if driver is not None:
            driver.cancel()

    def detach(self) -> None:
        """Break the back-references to the reconciler (on unmount).

        Lets the unmounted component's hook state (and the closures it
        captured) be freed by plain refcounting, which matters on iOS
        where the cyclic GC is disabled.
        """
        self.owner = None
        self.vnode = None


# ======================================================================
# Context helpers (framework-internal)
# ======================================================================


def current_hook_state() -> Optional[HookState]:
    """Return the active ``HookState``, or ``None`` if no render is in flight."""
    return _hook_context.get()


def install_hook_state(state: Optional[HookState]) -> Token[Optional[HookState]]:
    """Install ``state`` as the active ``HookState``; returns the reset token."""
    return _hook_context.set(state)


def restore_hook_state(token: Token[Optional[HookState]]) -> None:
    """Restore the hook state that was active before ``install_hook_state``."""
    _hook_context.reset(token)


def _require_hook_state(hook_name: str) -> HookState:
    ctx = _hook_context.get()
    if ctx is None:
        raise RuntimeError(f"{hook_name} must be called inside a @component function")
    return ctx


def _deps_changed(prev: Any, current: Deps, ctx: Optional[HookState] = None, hook: str = "") -> bool:
    """Return whether the dependency lists differ enough to re-run a hook.

    ``None`` on either side means "every render". In dev mode a list
    whose length changed between renders is reported once per hook
    site, since it almost always means a dependency was computed
    conditionally.
    """
    if prev is _SENTINEL:
        return True
    if prev is None or current is None:
        return True
    if len(prev) != len(current):
        if ctx is not None and diagnostics.is_dev():
            diagnostics.warn_once(
                f"{ctx._component_name or 'A component'} passed {len(current)} dependencies to {hook} "
                f"but {len(prev)} on the previous render. Dependency lists must have the same length on "
                "every render; use a stable list and put conditionals inside the values.",
                key=f"deps-length:{ctx._component_name}:{hook}",
            )
        return True
    for p, c in zip(prev, current):
        if p is not c and not equal(p, c):
            return True
    return False


def _copy_deps(deps: Deps) -> Optional[List[object]]:
    """Snapshot a dependency sequence so later in-place edits can't hide a change."""
    return None if deps is None else list(deps)


def _run_effects(slots: List[Any], pending: List[Any], task_scope: Any) -> None:
    """Run queued effects into their ``(deps, cleanup)`` slots, re-raising the first failure.

    Each slot's previous cleanup runs, and is cleared, before its effect
    does, so an effect that raises can't leave a cleanup that would run a
    second time when its boundary unmounts the component.
    """
    error: BaseException | None = None
    for idx, effect_fn, deps in pending:
        prev_cleanup = slots[idx][1]
        copied = None if deps is None else list(deps)
        slots[idx] = (copied, None)
        try:
            if prev_cleanup is not None:
                _run_cleanup(prev_cleanup)
            token = _scope.set(task_scope)
            try:
                slots[idx] = (copied, _activate_effect(effect_fn))
            finally:
                _scope.reset(token)
        except Exception as exc:
            if error is None:
                error = exc
    if error is not None:
        raise error


def _run_cleanup(cleanup: Any) -> None:
    if callable(cleanup):
        try:
            cleanup()
        except Exception as exc:
            # Never let a failing cleanup abort an unmount; surface it
            # through the RedBox in dev mode, a warning otherwise.
            if not diagnostics.report_error(exc, phase="effect cleanup"):
                diagnostics.warn(f"Effect cleanup raised {exc!r}")


_LAYOUT_PHASE = 1
_PASSIVE_PHASE = 2


def _remount_effects(slots: List[Any], pending: List[Any]) -> None:
    """Strict mode: run the cleanups of effects that just mounted, so they can mount again."""
    for idx, _effect_fn, _deps in pending:
        _deps_value, cleanup = slots[idx]
        slots[idx] = (_SENTINEL, None)
        _run_cleanup(cleanup)


def _activate_effect(effect_fn: Callable) -> Any:
    """Invoke an effect callback, running coroutine effects as tasks.

    Synchronous effects return their cleanup directly. When the effect
    is an ``async def`` (or returns an awaitable), the coroutine runs
    as a task on the framework loop and the returned cleanup cancels
    it; if the coroutine already finished and returned a callable, that
    callable runs as the cleanup instead.
    """
    result = effect_fn()
    if result is None or not inspect.isawaitable(result):
        return result

    from .runtime import run_async

    future = run_async(result)

    def _observe(fut: Any) -> None:
        # Surface unhandled async-effect crashes instead of letting the
        # future's exception vanish unobserved: RedBox in dev mode,
        # traceback in production.
        if fut.cancelled():
            return
        exc = fut.exception()
        if exc is None or isinstance(exc, asyncio.CancelledError):
            return
        if not diagnostics.report_error(exc, phase="async effect"):
            import traceback

            traceback.print_exception(type(exc), exc, exc.__traceback__)

    future.add_done_callback(_observe)

    def _cleanup() -> None:
        if future.cancelled():
            return
        if future.done():
            if future.exception() is None:
                returned = future.result()
                if callable(returned):
                    try:
                        returned()
                    except Exception:
                        pass
            return
        future.cancel()

    return _cleanup


def _notify_state_changed(ctx: HookState) -> None:
    """Mark ``ctx``'s component dirty and schedule a render after a state change.

    Enqueuing the owning node in the reconciler's dirty set is what
    makes the subsequent render *local*: the host's trigger flushes
    only the components marked here rather than the whole app. The
    dirty mark is eager (so several setters coalesce), while the render
    request respects [`batch_updates`][pythonnative.scheduler.batch_updates].
    Transition updates don't come through here: they wait in the hook
    state's queues for the reconciler's transition pass.
    """
    ctx._dirty = True
    owner = ctx.owner
    if owner is None:
        return
    if ctx.vnode is not None:
        owner.mark_dirty(ctx.vnode)
    schedule_trigger(owner.request_render)


# ======================================================================
# State hooks
# ======================================================================


@overload
def use_state() -> Tuple[Optional[Any], StateSetter[Any]]: ...


@overload
def use_state(initial: Callable[[], T]) -> Tuple[T, StateSetter[T]]: ...


@overload
def use_state(initial: T) -> Tuple[T, StateSetter[T]]: ...


def use_state(initial: Any = None) -> Tuple[Any, StateSetter[Any]]:
    """Remember a value, and re-render when it changes.

    State persists across re-renders of the same component instance.
    The setter accepts a value or a ``current -> new`` callable; calling
    it with an unchanged value is a no-op (no re-render).

    Args:
        initial: Initial state value. If callable, it is invoked once on
            the first render (lazy initialization).

    Returns:
        A 2-tuple ``(value, setter)`` where ``value`` is the current
        state and ``setter`` updates it (and triggers a re-render).

    Raises:
        RuntimeError: If called outside a ``@component`` function.

    Example:
        ```python
        import pythonnative as pn

        @pn.component
        def Counter() -> pn.Node:
            count, set_count = pn.use_state(0)
            return pn.Button(
                f"Count: {count}",
                on_press=lambda: set_count(count + 1),
            )
        ```
    """
    ctx = _hook_context.get()
    if ctx is None:
        raise RuntimeError("use_state must be called inside a @component function")
    if ctx._hook_log is not None:
        ctx.record_hook("use_state")
    idx = ctx.state_index
    ctx.state_index = idx + 1
    states = ctx.states
    if idx >= len(states):
        if callable(initial):
            if ctx.strict:
                initial()
            states.append(initial())
        else:
            states.append(initial)
    setter = ctx._setters.get(idx)
    if setter is None:
        setter = _state_setter(ctx, idx)
    return states[idx], setter


def _state_setter(ctx: HookState, idx: int) -> Callable[[Any], None]:
    if idx in ctx._setters:
        return ctx._setters[idx]

    def setter(update: Any) -> None:
        deferred = ctx.owner is not None and in_transition()

        def apply() -> None:
            defer = getattr(ctx.owner, "defer_input", None)
            if defer is not None and defer(apply):
                return
            if ctx.task_scope.closed:
                if diagnostics.is_dev():
                    diagnostics.warn_once(
                        f"A state setter of {ctx._component_name or 'a component'} was called after the "
                        "component unmounted; the update is dropped. Cancel timers and subscriptions in "
                        "the effect cleanup, or check a mounted flag before setting state.",
                        key=f"set-after-unmount:{ctx._component_name}",
                    )
                return
            if diagnostics.is_dev() and _hook_context.get() is ctx:
                diagnostics.warn_once(
                    f"{ctx._component_name or 'A component'} called a state setter during its own render. "
                    "Derive the value inline or move the update into use_effect.",
                    key=f"set-during-render:{ctx._component_name}",
                )
            owner = ctx.owner
            if deferred and owner is not None:
                # The render reads the old value until the transition pass
                # applies the queue (see HookState.apply_transition_updates).
                queue = ctx._state_queues.get(idx)
                if queue is None:
                    ctx._state_queues[idx] = (ctx.states[idx], [update])
                else:
                    queue[1].append(update)
                owner.transitions.add(ctx)
                owner.request_transition()
                return
            # An urgent update after skipped work is replayed when that work
            # commits, so functional and replacement updates retain their order.
            if idx in ctx._state_queues:
                ctx._state_queues[idx][1].append(update)
            if callable(update):
                if ctx.strict:
                    update(ctx.states[idx])
                value = update(ctx.states[idx])
            else:
                value = update
            if value is ctx.states[idx] and isinstance(value, (list, dict, set)) and diagnostics.is_dev():
                diagnostics.warn_once(
                    f"{ctx._component_name or 'A component'} set state to the same {type(value).__name__} "
                    "object it already holds. In-place mutation never re-renders; pass a new object "
                    "(for example items + [new] or {**mapping, key: value}).",
                    key=f"set-same-object:{ctx._component_name}:{idx}",
                )
            if not equal(ctx.states[idx], value):
                ctx.states[idx] = value
                _notify_state_changed(ctx)

        call_on_application_thread(apply)

    ctx._setters[idx] = setter
    return setter


def use_reducer(reducer: Callable[[S, A], S], initial: Union[S, Callable[[], S]]) -> Tuple[S, Callable[[A], None]]:
    """Manage state with a function that turns the current state and an action into the next.

    A reducer is a pure function that takes the current state and an
    action and returns the next state. Use it instead of
    [`use_state`][pythonnative.use_state] when state transitions are
    complex enough that centralizing them in one function aids
    readability and testing. The hook is generic over the state type
    ``S`` and the action type ``A``, so ``dispatch`` only accepts the
    actions ``reducer`` handles.

    Args:
        reducer: ``reducer(current_state, action) -> new_state``.
            The component re-renders only when ``reducer`` returns a
            value different from the current state.
        initial: Initial state value, or a callable invoked once on
            the first render.

    Returns:
        A 2-tuple ``(state, dispatch)`` where ``dispatch`` runs the
        reducer with the supplied action.

    Raises:
        RuntimeError: If called outside a ``@component`` function.

    Example:
        ```python
        import pythonnative as pn

        def reduce(count: int, action: str) -> int:
            return 0 if action == "reset" else count + 1

        @pn.component
        def Counter() -> pn.Node:
            count, dispatch = pn.use_reducer(reduce, 0)
            return pn.Column(
                pn.Button(f"{count}", on_press=lambda: dispatch("add")),
                pn.Button("Reset", on_press=lambda: dispatch("reset")),
            )
        ```
    """
    ctx = _require_hook_state("use_reducer")
    if ctx._hook_log is not None:
        ctx.record_hook("use_reducer")

    idx = ctx.state_index
    ctx.state_index += 1

    if idx >= len(ctx.states):
        if callable(initial):
            if ctx.strict:
                initial()
            ctx.states.append(initial())
        else:
            ctx.states.append(initial)

    ctx._reducers[idx] = reducer
    if idx not in ctx._dispatchers:

        def dispatch(action: Any) -> None:
            reduce = ctx._reducers[idx]
            _state_setter(ctx, idx)(lambda value: reduce(value, action))

        ctx._dispatchers[idx] = dispatch
    return ctx.states[idx], ctx._dispatchers[idx]


# ======================================================================
# Effect hooks
# ======================================================================


def use_effect(effect: Callable[[], Any], deps: Deps = None) -> None:
    """Run a side effect after the screen updates.

    Effects are queued during the render pass and flushed once the
    reconciler has finished applying all native-view mutations, which
    means effect callbacks can safely measure layout or interact with
    committed native views. An exception raised by the effect is routed
    to the nearest [`ErrorBoundary`][pythonnative.ErrorBoundary],
    exactly like an exception raised during render.

    The ``deps`` argument controls when the effect re-runs:

    - ``None``: every render.
    - ``[]`` (or ``()``): mount only.
    - ``[a, b]``: when ``a`` or ``b`` change (compared by identity, then ``==``).

    A synchronous ``effect`` may return a cleanup callable; the previous
    cleanup runs before the next effect (and on unmount).

    An **async** ``effect`` (an ``async def``) runs as a task on the
    framework loop. When ``deps`` change or the component unmounts, the
    in-flight task is cancelled (``asyncio.CancelledError`` is
    raised at its current ``await``), giving async effects structured
    cancellation for free. If the coroutine finishes and returns a
    callable, that callable runs as the cleanup instead.

    Args:
        effect: A zero-arg callable invoked after commit: either a
            synchronous function (optionally returning a cleanup
            callable) or an ``async def``.
        deps: Dependency sequence, or ``None`` to run on every render.

    Raises:
        RuntimeError: If called outside a ``@component`` function.

    Example:
        ```python
        import asyncio
        import time

        import pythonnative as pn

        @pn.component
        def Clock() -> pn.Node:
            now, set_now = pn.use_state("")

            async def tick() -> None:
                while True:
                    set_now(time.strftime("%H:%M:%S"))
                    await asyncio.sleep(1)

            pn.use_effect(tick, [])
            return pn.Text(now)
        ```
    """
    ctx = _hook_context.get()
    if ctx is None:
        raise RuntimeError("use_effect must be called inside a @component function")
    if ctx._hook_log is not None:
        ctx.record_hook("use_effect")
    idx = ctx.effect_index
    ctx.effect_index = idx + 1
    effects = ctx.effects
    if idx >= len(effects):
        effects.append((_SENTINEL, None))
        ctx._pending_effects.append((idx, effect, deps))
        return
    prev_deps = effects[idx][0]
    if prev_deps is _SENTINEL or prev_deps is None or deps is None or _deps_changed(prev_deps, deps, ctx, "use_effect"):
        ctx._pending_effects.append((idx, effect, deps))


def use_layout_effect(effect: Callable[[], Any], deps: Deps = None) -> None:
    """Run a side effect as soon as an update is laid out, before other effects.

    Like [`use_effect`][pythonnative.use_effect], but the callback
    fires *before* passive effects, as soon as native has mounted the
    commit and applied its layout. Use it when you need to read a
    committed frame (via a [`Ref`][pythonnative.Ref]) or issue an
    imperative view command as early as possible, for example scrolling
    a list into position on mount.

    Unlike React on the web, the commit isn't held back from the screen:
    native renders on its own thread, so the user may see the committed
    frame before the effect runs, and state the effect sets commits in a
    following transaction (usually the next frame). Prefer ``use_effect``
    for everything else; layout effects run before the commit's passive
    effects and delay them.

    Args:
        effect: A zero-arg callable invoked during commit. Optionally
            returns a cleanup callable.
        deps: Dependency sequence, or ``None`` to run on every render.

    Raises:
        RuntimeError: If called outside a ``@component`` function.
    """
    ctx = _require_hook_state("use_layout_effect")
    if ctx._hook_log is not None:
        ctx.record_hook("use_layout_effect")

    idx = ctx.layout_effect_index
    ctx.layout_effect_index += 1

    if idx >= len(ctx.layout_effects):
        ctx.layout_effects.append((_SENTINEL, None))
        ctx._pending_layout_effects.append((idx, effect, deps))
        return

    prev_deps, _prev_cleanup = ctx.layout_effects[idx]
    if _deps_changed(prev_deps, deps, ctx, "use_layout_effect"):
        ctx._pending_layout_effects.append((idx, effect, deps))


# ======================================================================
# Memoization hooks
# ======================================================================


def use_memo(factory: Callable[[], T], deps: Deps = None) -> T:
    """Recompute a value only when ``deps`` change.

    Use this for expensive computations whose inputs change rarely. For
    cheap computations, plain inline code is faster (memoization itself
    has overhead).

    Args:
        factory: Zero-arg callable returning the value.
        deps: Dependency sequence. The value is recomputed when any
            element differs from the previous render; ``None``
            recomputes on every render.

    Returns:
        The cached or freshly computed value.

    Raises:
        RuntimeError: If called outside a ``@component`` function.
    """
    ctx = _hook_context.get()
    if ctx is None:
        raise RuntimeError("use_memo must be called inside a @component function")
    return _memo(ctx, "use_memo", factory, deps)


def _memo(ctx: HookState, hook: str, factory: Callable[[], T], deps: Deps) -> T:
    if ctx._hook_log is not None:
        ctx.record_hook(hook)
    idx = ctx.memo_index
    ctx.memo_index = idx + 1
    memos = ctx.memos
    if idx < len(memos):
        prev_deps, prev_value = memos[idx]
        if not _deps_changed(prev_deps, deps, ctx, hook):
            return prev_value  # type: ignore[no-any-return,unused-ignore]
        if ctx.strict:
            factory()
        value = factory()
        memos[idx] = (None if deps is None else list(deps), value)
        return value
    if ctx.strict:
        factory()
    value = factory()
    memos.append((None if deps is None else list(deps), value))
    return value


F = TypeVar("F", bound=Callable[..., Any])


def use_callback(callback: F, deps: Deps = None) -> F:
    """Keep the same function object until ``deps`` change.

    Equivalent to ``use_memo(lambda: callback, deps)``. Useful when
    passing a function as a prop to a memoized child component, so the
    child doesn't see a fresh function identity on every render.

    Args:
        callback: The callable to memoize.
        deps: Dependency sequence controlling when the reference refreshes.

    Returns:
        A callable with stable identity across renders (until ``deps`` change).
    """
    ctx = _hook_context.get()
    if ctx is None:
        raise RuntimeError("use_callback must be called inside a @component function")
    if ctx._hook_log is not None:
        ctx.record_hook("use_memo")
    idx = ctx.memo_index
    ctx.memo_index = idx + 1
    memos = ctx.memos
    if idx < len(memos):
        prev_deps, prev_value = memos[idx]
        if not _deps_changed(prev_deps, deps, ctx, "use_memo"):
            return prev_value  # type: ignore[no-any-return,unused-ignore]
        memos[idx] = (None if deps is None else list(deps), callback)
        return callback
    memos.append((None if deps is None else list(deps), callback))
    return callback


@overload
def use_ref(initial: None = None) -> Ref[Any]: ...


@overload
def use_ref(initial: T) -> Ref[T]: ...


def use_ref(initial: Any = None) -> Ref[Any]:
    """Keep a mutable value, or reach a native view, without re-rendering.

    Refs are useful for storing values that must survive renders without
    triggering them: timers, last-seen values, native handles, and so on.
    ``use_ref(0)`` is a ``Ref[int]``; ``use_ref()`` is a ``Ref[Any]``
    meant to be filled in later.

    When the ref is passed via the ``ref=`` prop on a built-in element,
    the reconciler publishes a typed imperative handle on
    ``ref.current`` after commit and clears it to ``None`` when that
    element unmounts. Composite components such as
    [`FlatList`][pythonnative.FlatList] publish a controller object
    instead (see
    [`use_imperative_handle`][pythonnative.use_imperative_handle]).

    Args:
        initial: Value placed at ``ref.current`` on first render.

    Returns:
        A [`Ref`][pythonnative.Ref]. Mutations to ``ref.current`` do
        *not* trigger re-renders.

    Raises:
        RuntimeError: If called outside a ``@component`` function.
    """
    ctx = _hook_context.get()
    if ctx is None:
        raise RuntimeError("use_ref must be called inside a @component function")
    if ctx._hook_log is not None:
        ctx.record_hook("use_ref")

    idx = ctx.ref_index
    ctx.ref_index = idx + 1

    if idx >= len(ctx.refs):
        ref: Ref[Any] = Ref(initial)
        ctx.refs.append(ref)
        return ref

    return ctx.refs[idx]


def use_imperative_handle(
    ref: Optional[Ref[Any]],
    factory: Callable[[], Any],
    deps: Deps = None,
) -> None:
    """Choose what a component's ``ref`` gives its parent.

    The composite-component counterpart to passing ``ref=`` to a
    built-in element. Call it inside a component that accepts a
    ``ref`` prop to expose a curated imperative API (rather than the
    raw native view) to the parent. The handle is installed during the
    commit's layout-effect phase and cleared back to ``None`` on
    unmount.

    Args:
        ref: The [`Ref`][pythonnative.Ref] received via the component's
            ``ref`` prop. ``None`` is allowed (the parent didn't
            request a handle), in which case this is a no-op.
        factory: Zero-arg callable returning the handle object.
        deps: Dependency sequence controlling when the handle is rebuilt.
            ``None`` rebuilds on every render, matching effects.

    Raises:
        RuntimeError: If called outside a ``@component`` function.

    Example:
        ```python
        from collections.abc import Callable

        import pythonnative as pn

        class Form:
            def __init__(self, reset: Callable[[], None]) -> None:
                self.reset = reset

        @pn.component
        def NameForm(ref: pn.Ref[Form] | None = None) -> pn.Node:
            name, set_name = pn.use_state("")
            pn.use_imperative_handle(ref, lambda: Form(reset=lambda: set_name("")), [])
            return pn.TextInput(value=name, on_change=set_name)
        ```
    """

    def _install() -> Optional[Callable[[], None]]:
        if ref is None:
            return None
        ref.current = factory()

        def _clear() -> None:
            ref.current = None

        return _clear

    use_layout_effect(_install, deps)


# ======================================================================
# Async hooks
# ======================================================================


def use_resource(fetcher: Callable[[], Any], deps: Deps = None) -> Resource[Any]:
    """Load a value while rendering, and suspend until it's ready.

    The fetch starts immediately (during render, not after commit) and
    the resulting [`Resource`][pythonnative.Resource] is cached until
    ``deps`` change, at which point the old fetch is cancelled and a
    new one starts. Because results are cached, re-renders resolve
    instantly; only genuinely new data suspends.

    Consume the resource with ``resource.read()`` (suspends the render
    while pending; pair with a [`Suspense`][pythonnative.Suspense]
    boundary) or ``await resource`` inside an ``async def`` component.
    Errors raised by the fetcher re-raise at the read site, so an
    enclosing [`ErrorBoundary`][pythonnative.ErrorBoundary] catches
    failures declaratively.

    Args:
        fetcher: Zero-arg ``async def`` (or plain callable) producing
            the value. Synchronous fetchers resolve immediately and
            never suspend.
        deps: Dependency sequence controlling when to refetch. Defaults
            to ``[]`` (fetch once per component instance).

    Returns:
        The cached [`Resource`][pythonnative.Resource].

    Raises:
        RuntimeError: If called outside a ``@component`` function.

    Example:
        ```python
        @pn.component
        async def UserCard(user_id: str) -> pn.Node:
            user = await pn.use_resource(lambda: api.get_user(user_id), [user_id])
            return pn.Text(user["name"])
        ```
    """
    from .suspense import start_resource

    ctx = _require_hook_state("use_resource")
    if ctx._hook_log is not None:
        ctx.record_hook("use_resource")

    idx = ctx.resource_index
    ctx.resource_index += 1
    deps = () if deps is None else deps

    if idx >= len(ctx.resources):
        resource = start_resource(fetcher)
        ctx.resources.append((list(deps), resource))
        return resource

    prev_deps, prev_resource = ctx.resources[idx]
    if not _deps_changed(prev_deps, deps, ctx, "use_resource"):
        return prev_resource

    prev_resource.cancel()
    resource = start_resource(fetcher)
    ctx.resources[idx] = (list(deps), resource)
    return resource


def use_transition() -> Tuple[bool, Callable[[Callable[[], None]], None]]:
    """Run low-priority updates, and know while they're pending.

    State updates made inside ``start_transition(fn)`` are marked as
    *transitions*. Their render runs after urgent work, and it can be
    preempted: if the user taps, types, or presses back while a
    transition is rendering, PythonNative abandons that render before
    anything reaches the screen, handles the input, commits its urgent
    update, and then renders the transition again. Until the transition
    commits, components keep rendering the old values.

    ``is_pending`` is ``True`` from the moment ``start_transition`` is
    called until the transition has committed, across any number of
    restarts, which is exactly when to show a lightweight busy
    indicator.

    A transition abandoned three times, or pending for 250 ms, renders
    without yielding, so a stream of input can't starve it.

    Returns:
        A 2-tuple ``(is_pending, start_transition)``.

    Raises:
        RuntimeError: If called outside a ``@component`` function.

    Example:
        ```python
        @pn.component
        def Search() -> pn.Node:
            query, set_query = pn.use_state("")
            results_for, set_results_for = pn.use_state("")
            is_pending, start_transition = pn.use_transition()

            def on_change(text) -> None:
                set_query(text)  # urgent: keep the input responsive
                start_transition(lambda: set_results_for(text))

            return pn.Column(
                pn.TextInput(value=query, on_change=on_change),
                pn.ActivityIndicator() if is_pending else None,
                Results(results_for),
            )
        ```
    """
    ctx = _require_hook_state("use_transition")

    is_pending, set_pending = use_state(False)

    def start_transition(fn: Callable[[], None]) -> None:
        if ctx.owner is None:
            fn()
            return
        set_pending(True)
        run_in_transition(fn)
        # Clearing the flag is part of the transition, so it commits with it.
        run_in_transition(lambda: set_pending(False))

    start = use_callback(start_transition, [])  # pn: ignore[PN103] ctx is this component's own hook state
    return is_pending, start


def use_deferred_value(value: T) -> T:
    """Return a copy of ``value`` that lags behind during fast updates.

    The returned value updates in a transition render after the urgent
    render that changed ``value`` has committed. Pass the deferred value
    to expensive subtrees (a filtered list, a chart) so the urgent part
    of the UI stays responsive while the expensive part catches up. If
    ``value`` changes again while that render is in progress, the render
    is abandoned and starts over for the newer value.

    Args:
        value: The latest value.

    Returns:
        The previous value while a newer one is still being adopted,
        then the latest value.

    Raises:
        RuntimeError: If called outside a ``@component`` function.
    """
    _require_hook_state("use_deferred_value")

    deferred, set_deferred = use_state(value)

    def _adopt() -> None:
        run_in_transition(lambda: set_deferred(value))

    use_effect(_adopt, [value])
    return deferred


@dataclass(frozen=True)
class QueryResult(Generic[T]):
    """What [`use_query`][pythonnative.use_query] returns.

    Attributes:
        data: The most recent successful result, or the ``initial``
            value before the first fetch completes.
        loading: ``True`` while a fetch is in flight (including the
            initial fetch and any refetches).
        error: The exception raised by the most recent failed fetch,
            or ``None`` if no fetch has failed since the last success.
        refetch: A zero-arg callable that triggers a refetch. Stable
            across renders.
    """

    data: Optional[T] = None
    loading: bool = True
    error: Optional[BaseException] = None
    refetch: Callable[[], None] = field(default=lambda: None)


def use_query(
    fetcher: Callable[[], Awaitable[T]],
    deps: Deps = None,
    *,
    initial: Optional[T] = None,
    key: Any = None,
    client: Any = None,
) -> QueryResult[T]:
    """Load data and track its loading, error, and refresh state.

    The fetcher runs when the component mounts and when the query's identity
    changes: its ``key`` if you pass one, and its ``deps`` otherwise. A keyed
    result is shared, and a component that mounts within 30 seconds of the
    last fetch reuses it. A fetch is canceled when the last component using it
    unmounts.

    Args:
        fetcher: Zero-arg ``async`` callable that resolves to the
            current data.
        deps: Values that identify the query. A change fetches again. When
            omitted, the query is fetched once. Ignored when ``key`` is given.
        initial: Optional starting value for ``data`` before the
            first fetch completes.
        key: Explicit hashable key for sharing results across subscribers.
            Include every input that identifies the shared result. Without a
            key, the query belongs to this hook and changes with ``deps``.
        client: QueryClient owning the shared cache. Defaults to the
            application's client.

    Returns:
        A frozen [`QueryResult`][pythonnative.QueryResult] with
        ``data`` / ``loading`` / ``error`` / ``refetch``.

    Raises:
        RuntimeError: If called outside a ``@component`` function.

    Example:
        ```python
        @pn.component
        def UserCard(user_id: str) -> pn.Node:
            q = pn.use_query(lambda: api.get_user(user_id), [user_id])
            if q.loading:
                return pn.Text("Loading...")
            if q.error:
                return pn.Text(f"Error: {q.error}")
            return pn.Text(q.data["name"] if q.data else "Not found")
        ```
    """
    from .query import default_client

    cache = client or default_client()
    local_key = use_memo(object, deps if deps is not None else ())
    if key is None:
        key = local_key
    # The key identifies the cached data, not the fetcher: a refetch under
    # an unchanged key must call the fetcher from the latest render.
    latest = use_ref(fetcher)
    latest.current = fetcher
    snapshot = use_subscription(
        use_callback(
            lambda notify: cache.subscribe(key, lambda: latest.current(), notify),
            [cache, key, latest],
        ),
        use_callback(
            lambda: cache.snapshot(key, initial),
            [cache, key],  # pn: ignore[PN103] the query key identifies the initial value
        ),
    )
    refetch = use_callback(lambda: cache.invalidate(key), [cache, key])
    return QueryResult(data=snapshot.data, loading=snapshot.loading, error=snapshot.error, refetch=refetch)


@dataclass(frozen=True)
class MutationState(Generic[T]):
    """The progress of a [`use_mutation`][pythonnative.use_mutation] call.

    Attributes:
        data: The most recent successful return value of the mutator,
            or ``None`` if no mutation has succeeded yet.
        loading: ``True`` while a mutation is in flight.
        error: The exception raised by the most recent failed
            mutation, or ``None``.
    """

    data: Optional[T] = None
    loading: bool = False
    error: Optional[BaseException] = None


class MutationCall(Generic[T]):
    """One running mutation, which you can await.

    Returned by the second element of the
    [`use_mutation`][pythonnative.use_mutation] tuple. Awaiting the
    handle resolves to the mutator's return value (or re-raises its
    exception); discarding the handle is safe. Python won't warn
    about an unawaited coroutine because this is a plain object.

    Example:
        ```python
        # Discard it:
        pn.Button("Save", on_press=lambda: mutate(post))

        # Or await the result:
        async def submit() -> None:
            try:
                created = await mutate(post)
            except ApiError as exc:
                await pn.Alert.show(title="Save failed", message=str(exc))
        ```
    """

    __slots__ = ("_future",)

    def __init__(self, future: Any) -> None:
        self._future = future

    def __await__(self) -> Any:
        future = self._future
        if isinstance(future, asyncio.Future):
            return future.__await__()
        return asyncio.wrap_future(future).__await__()

    def cancel(self) -> bool:
        """Cancel the underlying mutation. Returns whether cancellation succeeded."""
        return self._future.cancel()

    def done(self) -> bool:
        """Whether the underlying mutation has finished."""
        return self._future.done()


def use_mutation(
    mutator: Callable[..., Awaitable[T]],
) -> Tuple[MutationState[T], Callable[..., MutationCall[T]]]:
    """Track a request that changes something, and trigger it on demand.

    Returns ``(state, mutate)``. Call ``mutate(*args, **kwargs)`` to
    invoke the mutator; ``state`` reflects loading/error/data and
    re-renders on each transition. ``mutate`` returns a
    [`MutationCall`][pythonnative.MutationCall] you can ``await`` for
    the result, or discard for fire-and-forget.

    Args:
        mutator: An ``async`` callable that performs the side effect
            and returns the resulting data.

    Returns:
        A 2-tuple ``(state, mutate)``.

    Example:
        ```python
        @pn.component
        def NewPostForm() -> pn.Node:
            state, save = pn.use_mutation(api.create_post)

            return pn.Column(
                pn.Button("Save", on_press=lambda: save(post)),
                state.loading and pn.Text("Saving..."),
                pn.Text(str(state.error)) if state.error else None,
            )
        ```
    """
    from .runtime import run_async

    state, set_state = use_state(lambda: MutationState[T]())
    # The trigger is identity-stable across renders (like ``set_state``)
    # so it can sit in effect deps or be passed to memoized children;
    # it always calls the latest ``mutator``.
    latest = use_ref(mutator)
    latest.current = mutator

    def _make_mutate() -> Callable[..., MutationCall[T]]:
        def mutate(*args: Any, **kwargs: Any) -> MutationCall[T]:
            set_state(lambda s: replace(s, loading=True, error=None))
            fn = latest.current

            async def _runner() -> T:
                try:
                    data = await fn(*args, **kwargs)
                    set_state(lambda s: replace(s, data=data, loading=False, error=None))
                    return data
                except asyncio.CancelledError:
                    set_state(lambda s: replace(s, loading=False))
                    raise
                except BaseException as exc:
                    failure = exc
                    set_state(lambda s: replace(s, loading=False, error=failure))
                    raise

            future = run_async(_runner())
            return MutationCall[T](future)

        return mutate

    mutate_ref: Ref[Optional[Callable[..., MutationCall[T]]]] = use_ref(None)
    if mutate_ref.current is None:
        mutate_ref.current = _make_mutate()
    return state, mutate_ref.current


# ======================================================================
# External subscriptions
# ======================================================================


def use_subscription(subscribe: Callable[[Callable[[], None]], Callable[[], None]], get_snapshot: Callable[[], T]) -> T:
    """Read an outside source, and re-render when it changes.

    Use it for a value that lives outside the component tree, such as a media
    player's current track. For state of your own,
    [`Store`][pythonnative.Store] is simpler.

    A change re-renders the component urgently, even inside a transition: the
    source already holds the new value, so deferring the re-render would show
    components out of step.

    Args:
        subscribe: ``subscribe(on_change) -> unsubscribe``. Called on mount,
            and again whenever a different function is passed, so define it at
            module level or wrap it in
            [`use_callback`][pythonnative.use_callback]. Call ``on_change``
            whenever the value changes.
        get_snapshot: Zero-arg callable returning the current value.
            Re-read on every render.

    Returns:
        The current snapshot.

    Raises:
        RuntimeError: If called outside a ``@component`` function.

    Example:
        ```python
        def subscribe(on_change: Callable[[], None]) -> Callable[[], None]:
            return player.add_listener(on_change)

        @pn.component
        def NowPlaying() -> pn.Node:
            title = pn.use_subscription(subscribe, lambda: player.title)
            return pn.Text(title)
        ```
    """
    _require_hook_state("use_subscription")
    _, set_tick = use_state(0)
    snapshot = get_snapshot()
    observed = use_ref(snapshot)
    getter = use_ref(get_snapshot)
    observed.current = snapshot
    getter.current = get_snapshot

    def _subscribe() -> Callable[[], None]:
        def changed() -> None:
            current = getter.current()
            if not equal(observed.current, current):
                observed.current = current
                # Urgent even inside a transition: the store already holds
                # the new value, and every render reads it, so a deferred
                # re-render would show subscribers out of step.
                run_urgently(lambda: set_tick(lambda n: n + 1))

        # Stores may notify from any thread; compare and re-render on the
        # application thread, like every other state update.
        remove = subscribe(lambda: call_on_application_thread(changed))
        # Account for a store change between rendering and subscribing.
        changed()
        return remove

    use_effect(_subscribe, [subscribe])
    return snapshot


def use_window_dimensions() -> WindowDimensions:
    """The window's size. Re-renders when it changes.

    Equivalent to React Native's ``useWindowDimensions``. The values
    are pushed by the screen host whenever the platform reports a new
    size (initial layout, rotation, multitasking split-view).

    Returns:
        A [`WindowDimensions`][pythonnative.platform_metrics.WindowDimensions]
        named tuple with ``width`` and ``height`` floats in layout
        units (pt on iOS, dp on Android). Both are ``0.0`` until the
        screen host has run its first layout pass. It also has the
        user's text size as ``font_scale`` and the pixel density as
        ``scale``.

    Raises:
        RuntimeError: If called outside a ``@component`` function.
    """
    from . import platform_metrics

    return use_subscription(platform_metrics.subscribe, platform_metrics.get_window_dimensions)


def use_safe_area_insets() -> SafeAreaInsets:
    """The space the notch, status bar, and home indicator take. Re-renders when it changes.

    Mirrors ``react-native-safe-area-context``'s ``useSafeAreaInsets``.

    Returns:
        A [`SafeAreaInsets`][pythonnative.platform_metrics.SafeAreaInsets]
        named tuple with ``top``, ``left``, ``bottom``, and ``right``
        floats in layout units (pt on iOS, dp on Android).

    Raises:
        RuntimeError: If called outside a ``@component`` function.
    """
    from . import platform_metrics

    return use_subscription(platform_metrics.subscribe, platform_metrics.get_safe_area_insets)


def use_keyboard_height() -> float:
    """The on-screen keyboard's height, or 0 when it's hidden. Re-renders when it changes.

    Useful for custom layout that needs to react to keyboard
    show/hide events. Most apps should use
    [`KeyboardAvoidingView`][pythonnative.KeyboardAvoidingView] instead
    of reading this directly.

    Raises:
        RuntimeError: If called outside a ``@component`` function.
    """
    from . import platform_metrics

    return use_subscription(platform_metrics.subscribe, platform_metrics.get_keyboard_height)


def use_color_scheme() -> ColorScheme:
    """Whether the app is in light or dark mode. Re-renders when it changes.

    Equivalent to React Native's ``useColorScheme``. The system value
    is published by the screen host; an app-level override set through
    [`appearance.set_color_scheme`][pythonnative.appearance.set_color_scheme]
    takes precedence.

    Returns:
        ``"light"`` or ``"dark"``.

    Raises:
        RuntimeError: If called outside a ``@component`` function.
    """
    from . import appearance

    def current() -> ColorScheme:
        return "dark" if appearance.get_color_scheme() == "dark" else "light"

    return use_subscription(appearance.subscribe, current)


# ======================================================================
# Context
# ======================================================================


class Context(Generic[T]):
    """A value shared with a subtree, created by [`create_context`][pythonnative.create_context].

    Provide a value with [`Provider`][pythonnative.hooks.Context.Provider]
    and read it with [`use_context`][pythonnative.use_context]. A
    ``Context`` is itself an element type: ``ctx.Provider(..., value=v)``
    returns an element whose ``type`` is ``ctx``.

    Context is *reactive*: when a Provider's value changes, every
    component that read the context on its last render re-renders,
    even if a memoized ancestor skipped its own re-render.

    Attributes:
        default: The value returned when no Provider ancestor exists.
        name: Optional label for diagnostics.
        module: The module that created the context (``__name__`` of the
            caller), so DevTools can tell framework contexts from the app's.
    """

    __slots__ = ("default", "name", "module")

    def __init__(self, default: T, name: Optional[str] = None, *, module: str = "") -> None:
        self.default = default
        self.name = name
        self.module = module or str(sys._getframe(1).f_globals.get("__name__", ""))

    def Provider(self, *children: Node, value: T, key: Optional[str] = None) -> Element:
        """Provide ``value`` to every descendant of ``children``.

        A Provider contributes no native view of its own; its children
        mount directly into the surrounding native parent. Like every
        other container, children are positional and ``value`` is a
        keyword argument.

        When ``value`` differs from the previous render (identity, then
        ``==``), every descendant that read the context re-renders,
        including descendants of memoized components that skipped.

        Args:
            *children: Subtree(s) under which the provider applies.
            value: Value made available to descendants (keyword-only).
            key: Stable identity for keyed reconciliation.

        Example:
            ```python
            Theme = pn.create_context({"primary": "#007AFF"})

            @pn.component
            def App() -> pn.Node:
                return Theme.Provider(Header(), Body(), value={"primary": "#FF0000"})
            ```
        """
        return Element(self, {"value": value}, children, key=key)

    def current(self) -> T:
        """Return the innermost provided value, or ``default``."""
        stack = _providers.get().get(id(self), ())
        return stack[-1][0] if stack else self.default

    def _consumers(self) -> Optional["weakref.WeakSet[HookState]"]:
        """The consumer registry of the innermost provider, or ``None`` without one."""
        stack = _providers.get().get(id(self), ())
        return stack[-1][1] if stack else None

    def __repr__(self) -> str:
        return f"<Context {self.name or id(self):x}>" if self.name is None else f"<Context {self.name}>"

    # Rendering support: the reconciler pushes/pops provided values
    # while it walks a Provider's subtree.

    def _push(self, value: T, consumers: Optional["weakref.WeakSet[HookState]"] = None) -> None:
        env = _providers.get()
        _providers.set({**env, id(self): (*env.get(id(self), ()), (value, consumers))})

    def _pop(self) -> None:
        env = dict(_providers.get())
        stack = env[id(self)][:-1]
        if stack:
            env[id(self)] = stack
        else:
            del env[id(self)]
        _providers.set(env)


def create_context(default: T = None, *, name: Optional[str] = None) -> Context[T]:  # type: ignore[assignment,unused-ignore]
    """Create a value that a whole subtree can read.

    Args:
        default: Returned by [`use_context`][pythonnative.use_context]
            when there is no enclosing Provider.
        name: Optional label shown in diagnostics.

    Returns:
        A fresh [`Context`][pythonnative.Context].

    Example:
        ```python
        Theme = pn.create_context({"primary": "#007AFF"}, name="Theme")
        ```
    """
    return Context(default, name=name, module=str(sys._getframe(1).f_globals.get("__name__", "")))


def use_context(context: Context[T]) -> T:
    """Read ``context`` from the nearest provider above.

    If no enclosing Provider exists, returns the context's default.
    The component is registered as a subscriber: when the nearest
    Provider's value changes, the component re-renders even if a
    memoized ancestor skipped.

    Args:
        context: The [`Context`][pythonnative.Context] to read from.

    Returns:
        The current value for ``context``.

    Raises:
        RuntimeError: If called outside a ``@component`` function.
    """
    ctx = _require_hook_state("use_context")
    if ctx._hook_log is not None:
        ctx.record_hook("use_context")
    value = context.current()
    ctx.context_deps[id(context)] = value
    consumers = context._consumers()
    if consumers is not None:
        consumers.add(ctx)
    return value


# ======================================================================
# System back button
# ======================================================================


def use_back_handler(handler: Callable[[], bool]) -> None:
    """Intercept the system back action for this screen.

    On Android this handles the hardware back button and predictive
    back gesture; in the browser preview it handles the Escape key.
    iOS has no system back button, so the handler never fires there
    (swipe-back is controlled by the navigation stack instead).

    Handlers registered later run first, so a component mounted on top
    of existing content (a modal, a confirmation sheet) takes priority
    over handlers that were already mounted. Return ``True`` to consume
    the event and stop both remaining handlers and the platform's
    default behavior (popping the screen); return ``False`` to pass it
    along.

    The latest ``handler`` closure from the most recent render is
    always the one invoked; registration order is fixed at mount, so
    re-renders never change priority.

    Args:
        handler: Zero-arg callable returning ``True`` if it consumed
            the back action.

    Raises:
        RuntimeError: If called outside a ``@component`` function.

    Example:
        ```python
        @pn.component
        def Editor() -> pn.Node:
            dirty, set_dirty = pn.use_state(False)
            pn.use_back_handler(lambda: dirty)  # block back while dirty
            ...
        ```
    """
    ctx = _require_hook_state("use_back_handler")

    latest: Ref[Callable[[], bool]] = use_ref(handler)
    latest.current = handler

    def _register() -> Optional[Callable[[], None]]:
        owner = ctx.owner
        if owner is None:
            return None

        def _trampoline() -> bool:
            fn = latest.current
            if fn is None:
                return False
            try:
                return bool(fn())
            except Exception as exc:
                if not diagnostics.report_error(exc, phase="back handler"):
                    raise
                return True

        return owner.register_back_handler(_trampoline)

    use_effect(_register, [])  # pn: ignore[PN103] ctx is this component's own hook state


__all__ = [
    "ColorScheme",
    "Context",
    "Deps",
    "HookState",
    "MutationCall",
    "MutationState",
    "QueryResult",
    "Ref",
    "RenderOwner",
    "create_context",
    "current_hook_state",
    "install_hook_state",
    "restore_hook_state",
    "use_back_handler",
    "use_callback",
    "use_color_scheme",
    "use_context",
    "use_deferred_value",
    "use_effect",
    "use_imperative_handle",
    "use_keyboard_height",
    "use_layout_effect",
    "use_memo",
    "use_mutation",
    "use_query",
    "use_reducer",
    "use_ref",
    "use_resource",
    "use_safe_area_insets",
    "use_state",
    "use_subscription",
    "use_transition",
    "use_window_dimensions",
]
