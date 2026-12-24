# Components

A component is a function that returns a piece of your app's interface. You build a screen by
writing small ones and putting them inside each other, the same way you use the built-in ones.

## Write a component

Decorate a function with `@pn.component` and return what it should show:

```python
import pythonnative as pn


@pn.component
def Greeting(name: str) -> pn.Node:
    return pn.Text(f"Hello, {name}", style=pn.style(font_size=20))
```

Then use it like any built-in component:

```python
pn.Column(Greeting("Ada"), Greeting("Grace"), style=pn.style(gap=8))
```

Component names start with a capital letter by convention, which makes them easy to tell from
ordinary functions.

[`pn.Node`][pythonnative.element.Node] is the type of anything that can go on the screen: an
element, a list of them, or `None` for nothing. Use it as every component's return type. A plain
string isn't a node, so wrap text in `pn.Text`.

Calling a component doesn't run its body. `Greeting("Ada")` returns an
[`Element`][pythonnative.Element], a note that says "a `Greeting` goes here, with this name."
PythonNative runs the function when it draws the screen, and again when the component's state
or props change.

## Pass props

A component's parameters are its props. Give them types and defaults as you would in any
function. A callback is a prop too, and it's how a component tells its parent that something
happened:

```python live="components-props" height="130" alt="Three rounded chips, Walks, Rides, and Swims, with Walks selected"
from collections.abc import Callable

import pythonnative as pn


@pn.component
def Chip(
    label: str, selected: bool = False, on_press: Callable[[], None] | None = None
) -> pn.Node:
    return pn.Pressable(
        pn.Text(
            label,
            style=pn.style(
                font_size=15, color="#FFFFFF" if selected else "#04587F"
            ),
        ),
        on_press=on_press,
        style=pn.style(
            padding_horizontal=14,
            padding_vertical=8,
            border_radius=18,
            background_color="#0287C3" if selected else "#D9EDF9",
        ),
    )


@pn.component
def Filters() -> pn.Node:
    kind, set_kind = pn.use_state("Walks")
    return pn.Row(
        Chip(
            "Walks", selected=kind == "Walks", on_press=lambda: set_kind("Walks")
        ),
        Chip(
            "Rides", selected=kind == "Rides", on_press=lambda: set_kind("Rides")
        ),
        Chip(
            "Swims", selected=kind == "Swims", on_press=lambda: set_kind("Swims")
        ),
        style=pn.style(padding=20, gap=8, align_items="flex_start"),
    )
```

`Chip` doesn't decide what's selected. It draws what it's told and reports the tap, so the same
chip works for filters, tags, or a settings screen.

Because props are ordinary parameters, mypy and Pyright check every use: a missing prop, a
misspelled one, or a string where an `int` belongs is an error in your editor. While you develop,
PythonNative also compares the values with the annotations when the app runs and logs a warning if
they don't match, which helps when the data comes from untyped code.

Treat props as read-only. If a component needs a value it can change, that's
[state](hooks.md#remember-a-value-use_state).

## Accept children

To wrap whatever the caller puts inside, take `*children`. This card also reads its colors from
`pn.use_theme()`, so it follows light and dark mode:

```python live="components-card" height="300" alt="Two cards, one for a flight with a button and one for the weather"
import pythonnative as pn


@pn.component
def Card(*children: pn.Node, title: str) -> pn.Node:
    colors = pn.use_theme().colors
    return pn.Column(
        pn.Text(
            title, style=pn.style(font_size=20, bold=True, color=colors.text)
        ),
        *children,
        style=pn.style(
            padding=20, gap=12, border_radius=16, background_color=colors.surface
        ),
    )


@pn.component
def Trip() -> pn.Node:
    colors = pn.use_theme().colors
    body = pn.style(font_size=16, color=colors.text_secondary)
    return pn.Column(
        Card(
            pn.Text("Gate B12, boards at 9:40", style=body),
            pn.Button("Show boarding pass"),
            title="Lisbon to Oslo",
        ),
        Card(
            pn.Text("Light rain, 7 degrees", style=body), title="Weather in Oslo"
        ),
        style=pn.style(
            flex=1, padding=20, gap=16, background_color=colors.background
        ),
    )
```

`Card` handles the background, the padding, and the title, and knows nothing about boarding passes
or rain. Parameters after `*children` can only be passed by name, so calls stay readable:
`Card(..., title="Weather in Oslo")`.

When a component has more than one place for content, take the others as props typed `pn.Node`, such
as `footer: pn.Node = None`.

## Show something conditionally

Use ordinary Python. An `if` expression picks between two things, `and` adds something only when
a condition holds, and `None` or `False` draws nothing:

```python live="components-cond" height="210" alt="A shopping bag that reads Your bag is empty, with an Add a loaf button"
import pythonnative as pn


@pn.component
def Cart() -> pn.Node:
    items, set_items = pn.use_state(0)
    text = pn.style(font_size=17)
    return pn.Column(
        pn.Text(
            f"{items} in your bag" if items else "Your bag is empty", style=text
        ),
        items >= 3
        and pn.Text("Free shipping", style=[text, {"color": "#2F9E58"}]),
        pn.Button("Add a loaf", on_press=lambda: set_items(items + 1)),
        (
            pn.Button("Empty the bag", on_press=lambda: set_items(0))
            if items
            else None
        ),
        style=pn.style(padding=24, gap=12, align_items="center"),
    )
```

Tap the button three times to see the shipping line appear.

If a whole component has nothing to show, return `None`. For anything more involved, put the
result in a variable with an `if` statement before you return.

!!! note "`and` needs a real boolean on its left"
    `count and pn.Text(...)` evaluates to `0` when the count is zero, and a number isn't a node.
    Your type checker flags it, and PythonNative skips the value with a warning. Write
    `count > 0 and pn.Text(...)`.

An empty spot still counts as a position among the children. The components after it keep their
state when it fills in or empties out.

## Render a list

Build a list of elements with a comprehension, and give each one a key that identifies its data.
Check off a guest, then reverse the list:

```python live="components-keys" height="280" alt="A guest list with three names, each with an empty circle, and a Reverse the list button"
import pythonnative as pn

GUESTS = ["Ada", "Grace", "Katherine"]


@pn.component
def Guest(name: str) -> pn.Node:
    here, set_here = pn.use_state(False)
    colors = pn.use_theme().colors
    return pn.Pressable(
        pn.Text(name, style=pn.style(flex=1, font_size=17, color=colors.text)),
        pn.Icon(
            "circle-check" if here else "circle",
            color=colors.success if here else colors.text_secondary,
        ),
        on_press=lambda: set_here(not here),
        style=pn.style(
            flex_direction="row",
            align_items="center",
            padding=16,
            border_radius=12,
            background_color=colors.surface,
        ),
    )


@pn.component
def GuestList() -> pn.Node:
    guests, set_guests = pn.use_state(GUESTS)
    return pn.Column(
        [Guest(name).with_key(name) for name in guests],
        pn.Button("Reverse the list", on_press=lambda: set_guests(guests[::-1])),
        style=pn.style(
            flex=1,
            padding=20,
            gap=10,
            background_color=pn.use_theme().colors.background,
        ),
    )
```

The check mark follows its guest. Without keys, PythonNative could only match rows by position,
so the mark would stay in the same spot and end up next to someone else.

- **Pick a key that belongs to the item**, such as a database ID. An index is just the position
  again. Keys need to be unique among siblings, not across the app.
- **Your components take a key through [`.with_key()`][pythonnative.element.Element.with_key].**
  Built-in ones also accept `key=`, as in `pn.Text(name, key=name)`. `key=` on a component of your
  own raises a `TypeError`, because a key describes the element and isn't a prop.
- **Pass the list itself**, `[Guest(...) for ...]`, rather than unpacking it with `*`. The list
  then counts as one child, so what comes after it keeps its state however long the list gets, and
  PythonNative can warn you when the keys are missing.

A key is also a way to start over. Give a form `.with_key(user_id)`, and a different user gets a
new form with empty state.

This way of building a list creates every row at once, which is fine for a few dozen. For longer
ones, [`FlatList`](../guides/lists.md) creates rows as they scroll into view.

## Return several elements

A component can return siblings without a box around them. Use a
[`Fragment`][pythonnative.Fragment], and the parent lays them out as its own children:

```python
@pn.component
def NameAndEmail(name: str, email: str) -> pn.Node:
    return pn.Fragment(pn.Text(name), pn.Text(email))
```

## Let the caller adjust the style

A reusable component often needs to fit its surroundings. Accept a `style` and put it last in a
list, so the caller's values win over yours:

```python
import pythonnative as pn


@pn.component
def Tag(label: str, style: pn.Style | None = None) -> pn.Node:
    return pn.View(
        pn.Text(label, style=pn.style(font_size=13, color="#04587F")),
        style=[pn.style(padding=6, border_radius=8, background_color="#D9EDF9"), style],
    )


@pn.component
def Tags() -> pn.Node:
    return pn.Row(Tag("New"), Tag("Sale", style=pn.style(margin_left=8)))
```

## Define components at the top level

Don't define a component inside another one. The inner function would be a new component on every
render, so PythonNative would remove the old one, state and all, and create it again:

```python
# Wrong: SearchBox loses its text whenever Shop renders.
@pn.component
def Shop() -> pn.Node:
    @pn.component
    def SearchBox() -> pn.Node: ...

    return pn.Column(SearchBox())
```

Move `SearchBox` out, and pass it what it needs as props.

## When to split a component

There's no right size, but these are good reasons to pull out a new one:

- The same piece appears twice.
- Part of a screen has state that nothing else on the screen uses. Moving that state into a
  component of its own means less runs again when it changes.
- You'd like to test a piece by itself.

## Next steps

- [Hooks](hooks.md): give a component state, effects, and more.
- [Styling](../guides/styling.md): lay out children, and share styles between components.
- [Component gallery](../api/components.md): everything that's built in, with pictures.
- [Reconciliation](reconciliation.md): exactly how elements are matched between renders.
