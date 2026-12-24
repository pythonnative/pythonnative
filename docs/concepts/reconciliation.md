# Reconciliation

When state changes, PythonNative calls your component again and gets a new description of the
screen. Reconciliation is the step that compares it with the previous description and works out
which views to create, update, move, or remove. This page covers the rules it follows. They
decide two things you can see: whether a component keeps its state, and how much work an update
costs.

## What the reconciler compares

A component returns [`Element`][pythonnative.Element]s: small immutable records of a type, its
props, and its children. They're cheap to make, and your component makes new ones on every render.
The reconciler keeps the long-lived tree behind them. Each of its nodes holds a component's hook
state, or the tag and current props of one native view.

For each pair of old and new elements in the same position:

| The new element | What happens |
| --- | --- |
| Has the same type | The view stays, and only the props that changed are sent |
| Has a different type | The old subtree unmounts, state included, and a new one mounts |
| Is new | It mounts |
| Is gone | The old subtree unmounts |

Say a component returned the first tree last time and the second one now:

```python
before = pn.Row(pn.Text("Off", style=pn.style(color="#888888")), pn.Switch(value=False))
after = pn.Row(pn.Text("On", style=pn.style(color="#888888")), pn.Switch(value=True))
```

The result is two operations, one prop each: `text` on the label and `value` on the switch. The
row didn't change, and neither did the color, so nothing is sent for them.

Event handlers are never sent. A `lambda` is a new object on every render, but the native button
only knows that it has an `on_press` listener. The function itself stays in Python, where the
newest one replaces the old one.

## How children are matched { #child-identity }

Each child takes up one slot, numbered by position. An empty child still takes its slot:

| Child | What its slot holds |
| --- | --- |
| An element | The element |
| `None`, `False`, or `True` | Nothing, but the slot is kept |
| A list, tuple, or generator | A group, with slots of its own |
| `pn.Fragment(...)` | A group, with slots of its own |

An element is matched with the one that had the same slot last time. That's why
`condition and element` is safe to write between other children. In this example the banner takes
slot 0 whether it's shown or not, so the counter in slot 2 keeps its count:

```python live="reconciliation-slots" height="230" alt="A button that shows a banner above a counter with its own state"
import pythonnative as pn


@pn.component
def Counter() -> pn.Node:
    count, set_count = pn.use_state(3)
    return pn.Button(f"Tapped {count} times", on_press=lambda: set_count(count + 1))


@pn.component
def App() -> pn.Node:
    shown, set_shown = pn.use_state(True)
    banner = pn.View(
        pn.Text("I come and go", style=pn.style(color="#FFFFFF")),
        style=pn.style(padding=12, border_radius=10, background_color="#2F6F9F"),
    )
    return pn.Column(
        shown and banner,
        pn.Button("Toggle the banner", on_press=lambda: set_shown(not shown)),
        Counter(),
        style=pn.style(padding=20, gap=16),
    )
```

A list passed as one child is one slot, however long it is. Unpacking it with `*` gives each item
a slot of its own, so everything after it shifts when the list grows, and a shifted component
loses its state:

```python
pn.Column(rows, Footer())  # Footer is always in slot 1
pn.Column(*rows, Footer())  # Footer's slot depends on len(rows)
```

## Keys give items an identity { #keyed-children }

Inside a list, position is often the wrong thing to match by. If you insert a row at the top, the
new row takes slot 0, and every other row is matched with its neighbor. A key says which item an
element stands for, wherever it is in the list.

Each row below keeps the name it was first mounted with in its state. Tap the button, and compare
the two lists:

```python live="reconciliation-keys" height="330" alt="Two lists of names, one keyed by position and one keyed by name"
import pythonnative as pn

NAMES = ["Ana", "Ben", "Cleo", "Dina", "Emil"]


@pn.component
def Person(name: str) -> pn.Node:
    mounted_as, _ = pn.use_state(name)
    colors = pn.use_theme().colors
    return pn.Text(
        f"{name}, with the state of {mounted_as}",
        style=pn.style(color=colors.text if name == mounted_as else colors.error),
    )


@pn.component
def App() -> pn.Node:
    start, set_start = pn.use_state(3)
    names = NAMES[start:]
    heading = pn.style(color=pn.use_theme().colors.text_secondary, font_size=13, bold=True)
    return pn.Column(
        pn.Button("Add a name at the top", on_press=lambda: set_start(max(0, start - 1))),
        pn.Text("Keyed by position", style=heading),
        [Person(name).with_key(str(i)) for i, name in enumerate(names)],
        pn.Text("Keyed by name", style=heading),
        [Person(name).with_key(name) for name in names],
        style=pn.style(padding=20, gap=10),
    )
```

In the first list, Cleo gets Dina's state, Dina gets Emil's, and Emil starts over. A list with no
keys at all behaves the same way, because it's matched by position too. The mix-up affects whatever
state a row holds: the text in a field, an open menu, or a running animation.

Matching by key costs less, too. For a list of plain `Text` rows, inserting one at the top without
keys sends a new string to every row and creates one more at the end. With keys it creates one
view and inserts it.

- Take the key from the data: a database id, a file path, or a UUID.
- Keys only need to be unique among siblings.
- Built-in components accept `key=`. For your own, call
  [`with_key`][pythonnative.element.Element.with_key] on the element, because the function's
  parameters are its props: `MessageRow(message).with_key(message.id)`.
- Development builds warn once per component about a list of two or more elements without keys.

You can also use a key to reset a component on purpose. When the key changes, the old instance
unmounts and a fresh one mounts:

```python
ProfileForm(user=user).with_key(user.id)  # a different user gets a fresh form
```

## What renders again { #skipping-unchanged-subtrees }

A component function runs again when its own state changes, when a context or store it reads
changes, or when its parent renders it with new props. Rendering a parent doesn't always reach its
children. Two checks can stop it:

- **The same element object.** If a component returns the exact element object it returned last
  time, nothing about it can have changed, so its whole subtree is skipped.
- **[`pn.memo`][pythonnative.memo].** A memoized component is skipped when its new props equal its
  old ones, even though the parent made a new element for it.

The first check needs nothing from you, and it applies to any component that takes `children`:

```python
@pn.component
def Card(*children: pn.Node, title: str) -> pn.Node:
    is_open, set_open = pn.use_state(True)
    return pn.Column(
        pn.Button(title, on_press=lambda: set_open(not is_open)),
        pn.View(*children, style=pn.style(display="flex" if is_open else "none")),
    )
```

Opening and closing the card renders `Card`. Its children are the elements the parent already
made, so they don't render again. Navigators work the same way: changing a title doesn't render
every screen.

A skipped subtree still updates when it needs to. Components with pending state render on their
own, and a context provider knows which components read it, so a new value goes straight to them
past anything memoized in between.

## A render finishes or leaves no trace

Rendering doesn't touch the screen. The reconciler collects the changes, and sends them as one
commit when the whole pass is done. Until then it can undo everything it did, so an exception
halfway through a render leaves the previous screen, and the previous state, as they were. The
error goes to the nearest [error boundary](../guides/error-boundaries.md), which mounts its
fallback.

Setters don't render on the spot. They schedule a pass on the application loop, so all the
updates made in one callback, effect, or task step render together.

After the [renderer core](architecture.md#the-renderer-core) accepts the commit, these run in
order, with children before their parents:

1. Refs are set, and their frames are updated.
2. `on_layout` handlers run.
3. [`use_layout_effect`][pythonnative.use_layout_effect] callbacks run.
4. [`use_effect`][pythonnative.use_effect] callbacks run.

An effect that sets state starts another pass. If that keeps happening, PythonNative stops after
50 passes and raises `RuntimeError("Too many re-renders")`.

## Transitions and preemption

Most updates are urgent. An update made in
[`start_transition`][pythonnative.start_transition], or a value caught up by
[`use_deferred_value`][pythonnative.use_deferred_value], is a transition: it renders after urgent
work, and it can be interrupted.

While a transition renders, the reconciler looks for waiting input before it runs each component.
Presses, text changes, key presses, the end of a gesture, and navigation count. Scrolling, layout
changes, and setters called from other threads don't. If there's input, the reconciler:

1. undoes the unfinished pass;
2. runs the input's handler, and renders and commits what it changed;
3. starts the transition again with the latest state.

The pending flag from [`use_transition`][pythonnative.use_transition] stays `True` through all of
this. A transition that has been interrupted three times, or has waited for 250 ms, runs to the end
without checking, so steady typing can't hold it back forever.

Two consequences are worth knowing:

- Only component state can wait. A [`Store`][pythonnative.Store] has one current value, so a write
  to it renders urgently even inside a transition. Otherwise two components could show different
  versions of the same store.
- A component body can run more than once for a single update. Keep it free of side effects.
  [`StrictMode`][pythonnative.StrictMode] helps you check by rendering everything twice in
  development.

[Managing state](../guides/state.md) covers when to use a transition.

## Fragments, portals, and context

These elements shape the tree without creating a view of their own:

- **[`Fragment`][pythonnative.Fragment]** groups children in one slot. Their views go straight into
  the surrounding container. Give a fragment a key to move the group as a unit.
- **[`Portal`][pythonnative.Portal]** puts its children's views in a layer over the whole screen
  and lays them out against it. In the component tree they stay where you wrote them, so context
  and error boundaries work as usual.
- **Context providers** hold a value and the list of components that read it.

## Next steps

- [Layout engine](layout.md): what happens to a commit once it leaves the reconciler.
- [Lists](../guides/lists.md): how `FlatList` applies keys to data that's too long to mount at
  once.
- [Function components and hooks](hooks.md): the hooks whose state this page keeps talking about.
