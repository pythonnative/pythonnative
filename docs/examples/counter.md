# Counter

Every framework's docs have a counter. This one is good enough to ship: a stepper that knows its limits, repeats
while you hold it, moves its number, and has labels for a screen reader.

```python live="counter-stepper" height="150" alt="A row labeled Guests with minus and plus buttons around the number 2"
from collections.abc import Callable

import pythonnative as pn


@pn.component
def Stepper(
    label: str, value: int, on_change: Callable[[int], None], low: int = 0, high: int = 10
) -> pn.Node:
    colors = pn.use_theme().colors
    number = pn.style(width=44, font_size=20, bold=True, text_align="center")

    def button(icon: pn.IconName, name: str, step: int) -> pn.Node:
        blocked = not low <= value + step <= high
        tint = colors.text_secondary if blocked else colors.primary
        return pn.Pressable(
            pn.Icon(icon, size=20, color=tint),
            on_press=lambda: on_change(value + step),
            disabled=blocked,
            hit_slop=8,
            accessible=True,
            accessibility_label=f"{name} {label.lower()}",
            style=pn.style(padding=10, border_radius=20, background_color="#267C8C99"),
        )

    return pn.Row(
        pn.Text(label, style=pn.style(flex=1, font_size=18)),
        button("minus", "Fewer", -1),
        pn.Text(f"{value}", style=number),
        button("plus", "More", 1),
        style=pn.style(align_items="center"),
    )


@pn.component
def App() -> pn.Node:
    guests, set_guests = pn.use_state(2)
    return pn.Column(
        Stepper("Guests", guests, set_guests, low=1, high=8),
        style=pn.style(flex=1, padding=24, justify_content="center"),
    )
```

`Stepper` keeps no state of its own. It's given a `value` and calls `on_change` with the next one, the same deal that
[`Switch`][pythonnative.Switch] and [`Slider`][pythonnative.Slider] offer, so the screen that owns the number can save
it, reset it, or refuse a change. A few details do the rest of the work:

- **The number has a fixed width**, so the buttons don't shift when 9 becomes 10.
- **A button that can't do anything is disabled**, not hidden, so the row never jumps.
- **`hit_slop` widens the target** beyond what's drawn, because a 40-point circle is easy to miss with a thumb.
- **Each button is `accessible` and has a label.** A screen reader says "More guests" where it would otherwise have
  nothing to say. On Android, TalkBack's double tap doesn't run a `Pressable` yet; see
  [Accessibility](../guides/platform-accessibility.md).

## Repeat while the button is held

Going from 2 to 40 one tap at a time is no fun. `on_press_in` and `on_press_out` say when a finger is down, and an
`async` effect turns that into repeated steps:

```python live="counter-hold" height="200" alt="The number 0 between two round buttons"
import asyncio

import pythonnative as pn


@pn.component
def App() -> pn.Node:
    count, set_count = pn.use_state(0)
    step, set_step = pn.use_state(0)

    async def repeat() -> None:
        delay = 0.4
        while step:
            set_count(lambda current: current + step)
            await asyncio.sleep(delay)
            delay = max(0.05, delay * 0.7)

    pn.use_effect(repeat, [step])

    def hold(label: str, direction: int) -> pn.Node:
        return pn.Pressable(
            pn.Text(label, style=pn.style(font_size=28, color="#FFFFFF")),
            on_press_in=lambda: set_step(direction),
            on_press_out=lambda: set_step(0),
            accessible=True,
            accessibility_label="Increase" if direction > 0 else "Decrease",
            style=pn.style(
                width=64,
                height=64,
                border_radius=32,
                align_items="center",
                justify_content="center",
                background_color="#0287C3",
            ),
        )

    return pn.Row(
        hold("-", -1),
        pn.Text(f"{count}", style=pn.style(width=110, font_size=44, text_align="center")),
        hold("+", 1),
        style=pn.style(flex=1, align_items="center", justify_content="center"),
    )
```

When `step` changes, the old effect is canceled at its `await` and the new one starts, so letting go stops the loop and
there's no timer to clean up. A quick tap still counts once, because the first step comes before the first wait.

`set_count` takes a function here. The loop outlives the render that started it, so the `count` it can see is an old one.
The function gets the latest value instead.

## Move the number when it changes

A little motion shows that something happened, and which way it went:

```python live="counter-roll" height="220" alt="A large number 7 above an Add button"
import pythonnative as pn


@pn.component
def Rolling(value: int) -> pn.Node:
    offset = pn.use_shared_value(0.0)
    previous = pn.use_ref(value)

    def roll() -> None:
        direction = (value > previous.current) - (value < previous.current)
        previous.current = value
        if direction:
            offset.value = pn.with_sequence(
                pn.with_timing(14.0 * direction, duration=0),
                pn.with_spring(0.0, damping=12),
            )

    pn.use_effect(roll, [value])
    moved = pn.use_animated_style(lambda: {"transform": [{"translate_y": offset.value}]})
    return pn.View(
        pn.Text(f"{value}", style=pn.style(font_size=64, bold=True)),
        style=moved,
    )


@pn.component
def App() -> pn.Node:
    count, set_count = pn.use_state(7)
    return pn.Column(
        Rolling(count),
        pn.Row(
            pn.Button("Take one", on_press=lambda: set_count(count - 1)),
            pn.Button("Add one", on_press=lambda: set_count(count + 1)),
            style=pn.style(gap=24),
        ),
        style=pn.style(flex=1, gap=8, align_items="center", justify_content="center"),
    )
```

`Rolling` remembers the last value in a ref to know the direction. The spring runs on the UI thread, so it stays smooth
even when Python is busy. On a phone, add `pn.Haptics.selection()` beside `set_count` for a tick you can feel.

## Test it

The first example's `Stepper` depends on nothing but its arguments, so a test can go straight to the edges:

```python
from app.main import App

from pythonnative.testing import render


def test_stops_at_the_limit() -> None:
    screen = render(App())
    for _ in range(6):
        screen.press(screen.get_by_label("More guests"))
    assert screen.get_by_text("8")
    assert screen.get_by_label("More guests").props["disabled"]
```

## Next steps

- [Manage state](../guides/state.md) when more than one screen cares about the number.
- [Learn the motion system](../guides/motion.md) behind the spring.
- [Make it accessible](../guides/platform-accessibility.md) in more depth.
- [Validate what people type](forms.md) in the next example.
