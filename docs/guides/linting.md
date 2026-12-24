# Linting

`pn lint` finds mistakes with hooks and worklets that Python and `mypy` can't see: a hook that
doesn't run on every render, an effect that will use stale values, or animation code that can't run
on the UI thread. It reads your code without running it.

```bash
pn lint
```

```text
app/main.py:12:26: PN101 hook 'use_state' is called after an early return; call hooks unconditionally at the top level of 'Profile', before any return
app/main.py:19:23: PN103 use_effect callback reads 'user_id' but it is missing from the dependency list
Found 2 problems.
```

By default it checks `app/`. Name files or directories to check others, as in `pn lint app tests`.

## Rules

| Code | Reports |
| --- | --- |
| [PN101](#pn101-hooks-must-run-unconditionally) | A hook that might not run on every render |
| [PN102](#pn102-hooks-only-run-in-components-and-custom-hooks) | A hook outside of a component or custom hook |
| [PN103](#pn103-dependency-lists-must-be-complete) | A dependency list that's missing a value |
| [PN104](#pn104-user-components-take-keys-through-with_key) | `key=` passed to your own component |
| [PN105](#pn105-components-dont-change-module-level-state-while-rendering) | A component that changes module-level data while rendering |
| [PN201](#pn201-worklets-must-compile) | A worklet that uses unsupported Python |
| [PN202](#pn202-worklet-only-apis-need-a-marked-worklet) | A function used as a worklet without `@pn.worklet` |
| [PN203](#pn203-shared-values-arent-read-during-render) | A shared value read while rendering |
| PN000 | A file with a syntax error, or one that isn't UTF-8 |

### PN101: hooks must run unconditionally

PythonNative matches each hook with its saved state by the order of the calls. If a hook is skipped
in one render, the ones after it would get each other's state, so the app raises an error.

```python
@pn.component
def Profile(user_id: int | None) -> pn.Node:
    if user_id is None:
        return pn.Text("Signed out")
    expanded, set_expanded = pn.use_state(False)  # PN101: not reached on every render
    return pn.Text(f"User {user_id}")
```

Call the hooks first, then branch:

```python
@pn.component
def Profile(user_id: int | None) -> pn.Node:
    expanded, set_expanded = pn.use_state(False)
    if user_id is None:
        return pn.Text("Signed out")
    return pn.Text(f"User {user_id}")
```

The rule also reports hooks in loops, comprehensions, `try` and `match` statements, conditional
expressions, the right side of `and` and `or`, lambdas, and nested functions. If you need a hook for
each item of a list, make the item a component.

### PN102: hooks only run in components and custom hooks

```python
theme = pn.use_theme()  # PN102: no component is rendering here


def header() -> pn.Node:
    count, _ = pn.use_state(0)  # PN102: 'header' isn't a component
    return pn.Text(str(count))
```

Add `@pn.component` to a function that returns something to show. If it's a helper that calls hooks,
give it a name that starts with `use_`, which makes it a custom hook.

### PN103: dependency lists must be complete

An effect with a dependency list runs again when a value in the list changes. If it reads a value
that isn't listed, it keeps the one from an earlier render:

```python
@pn.component
def Profile(user_id: int) -> pn.Node:
    name, set_name = pn.use_state("")

    async def load() -> None:
        set_name(await fetch_name(user_id))

    pn.use_effect(load, [])  # PN103: shows the first user forever
    return pn.Text(name)
```

List it: `pn.use_effect(load, [user_id])`. The rule covers `use_effect`, `use_layout_effect`,
`use_memo`, `use_callback`, and `use_focus_effect`.

You don't have to list what can't change between renders: names from the top of the module, state
setters, reducer dispatchers, refs, shared values, and results of `use_memo` or `use_callback` with
an empty list.

An attribute needs its object or itself in the list, so `user.name` is covered by `user` or
`user.name`. The rule skips calls without a list, lists built at run time, and callbacks it can't
see into, such as `make_handler(x)`.

### PN104: user components take keys through .with_key() { #pn104-user-components-take-keys-through-with_key }

Your component's parameters are the only arguments it accepts, so `key=` raises a `TypeError`. Set
the key on the element it returns:

```python
pn.Column([Row(item).with_key(item.id) for item in items])
```

Built-in components, such as `pn.View`, do accept `key=`. The rule knows the components defined in
the same file.

### PN105: components don't change module-level state while rendering

A render can run more than once for one update, so a change it makes elsewhere can happen twice:

```python
seen: list[str] = []


@pn.component
def Row(item: Item) -> pn.Node:
    seen.append(item.id)  # PN105
    return pn.Text(item.title)
```

Keep the value in state or a ref, or make the change in an effect or an event handler. The rule
covers `global` assignments, item assignments, and methods that change a list, dict, set, or deque
defined in the same file.

### PN201: worklets must compile

A [worklet](worklets.md) runs on the UI thread, where only
[part of Python](worklets.md#what-you-can-write) is available. This rule reports the rest:

```python
@pn.worklet
def settle(offset: pn.SharedValue[float]) -> None:
    while offset.value > 0:  # PN201: use `for i in range(n)`
        offset.value -= 1
```

A release build stops on the same problems, so it's better to see them now. A worklet that calls an
ordinary Python function is reported when it's used instead; see
[When a worklet fails](worklets.md#when-a-worklet-fails).

### PN202: worklet-only APIs need a marked worklet

[`use_animated_style`][pythonnative.use_animated_style] and the other hooks that run worklets take a
lambda or a function marked with `@pn.worklet`:

```python
@pn.component
def Card() -> pn.Node:
    offset = pn.use_shared_value(0.0)

    def fade() -> pn.Style:
        return {"opacity": offset.value}

    return pn.View(style=pn.use_animated_style(fade))  # PN202: mark 'fade'
```

The mark is how a release build finds the functions to compile. The rule checks functions defined in
the same file. It doesn't look at `on_finish=`, where an unmarked function works in development and
fails in a release build, so mark that one yourself.

### PN203: shared values aren't read during render

```python
@pn.component
def Progress() -> pn.Node:
    progress = pn.use_shared_value(0.0)
    return pn.Text(f"{progress.value:.0%}")  # PN203: never updates
```

Changing a shared value doesn't render the component again, so the text would keep the first value.
Read it in a worklet, or use state for a number that you show as text.

## Silence a finding

Add a comment to the line it's reported on, with the code in brackets:

```python
pn.use_effect(connect, [])  # pn: ignore[PN103]
```

Several codes work too, as in `ignore[PN101,PN103]`. `# pn: ignore` alone silences every rule on
that line, including ones that would report a new problem later. `PN000` can't be silenced.

## Run it in CI

`pn lint` exits with 1 if it finds something, 0 if it doesn't, and 2 if a path you named doesn't
exist. The GitHub Actions workflow from `pn init` already runs it.

For editors and other tools, `pn lint --json` prints an array of objects with `path`, `line`, `col`,
`code`, and `message`.

## Know what it can't see

The linter checks one file at a time. It recognizes components by their decorator and hooks by
names that start with `use_`, so it misses a hook that you import under another name.
[`StrictMode`][pythonnative.StrictMode] finds more while the app runs, by rendering components twice
in development.

## Next steps

- [Hooks](../concepts/hooks.md): the reasons behind the first three rules.
- [Worklets](worklets.md): what animation code can use.
- [Testing](testing.md): check behavior that a linter can't.
