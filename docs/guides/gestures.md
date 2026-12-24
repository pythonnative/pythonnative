# Gestures

Recognize taps, drags, pinches, and flicks on any view, and move things under
the finger without waiting for Python.

For a plain button, use [`Pressable`][pythonnative.Pressable] or
[`Button`][pythonnative.Button]. They give pressed feedback, and `Button` works
with screen readers without extra setup. Use gestures for everything a press
can't express.

## Recognize a tap

Double-tap the photo to like it. Tap it once to hide the caption:

```python live="gestures-like" height="330" alt="An orange square photo of a sun with a caption that reads Double-tap to like, and an outlined heart"
import pythonnative as pn
from pythonnative import gestures


@pn.component
def Photo() -> pn.Node:
    liked, set_liked = pn.use_state(False)
    captioned, set_captioned = pn.use_state(True)
    size = pn.use_shared_value(1.0)

    def like(event: gestures.GestureEvent) -> None:
        set_liked(True)
        size.value = pn.with_spring(1, velocity=12)

    def toggle_caption(event: gestures.GestureEvent) -> None:
        set_captioned(not captioned)

    popped = pn.use_animated_style(lambda: {"transform": [{"scale": size.value}]})
    fill = "#FFFFFF" if liked else "none"
    centered = pn.style(align_items="center", justify_content="center")
    photo = pn.style(width=280, height=280, border_radius=24, background_color="#F97316")
    caption = "Liked" if liked else "Double-tap to like"
    return pn.View(
        pn.View(
            pn.Icon("sun", size=120, color="#FFEDD5"),
            pn.Row(
                pn.View(pn.Icon("heart", color="#FFFFFF", fill=fill), style=popped),
                pn.Text(caption if captioned else "", style=pn.style(color="#FFFFFF")),
                style=pn.style(position="absolute", left=16, bottom=16, gap=8),
            ),
            gestures=[
                gestures.Exclusive(
                    gestures.Tap(n_taps=2, on_tap=like),
                    gestures.Tap(on_tap=toggle_caption),
                )
            ],
            style=[photo, centered],
        ),
        style=[pn.style(flex=1), centered],
    )
```

Pass a list of gestures to `gestures=` on any built-in component:

| Gesture | Recognizes | Callback |
| --- | --- | --- |
| [`Tap`][pythonnative.gestures.Tap] | One or more quick taps (`n_taps`) | `on_tap` |
| [`LongPress`][pythonnative.gestures.LongPress] | A finger held still for `min_duration_ms`, 500 by default | `on_long_press`, while the finger is still down |
| [`Pan`][pythonnative.gestures.Pan] | A drag in any direction | `on_begin`, `on_change`, `on_end` |
| [`Pinch`][pythonnative.gestures.Pinch] | Two fingers moving apart or together | `on_begin`, `on_change`, `on_end` |
| [`Rotation`][pythonnative.gestures.Rotation] | Two fingers turning | `on_begin`, `on_change`, `on_end` |
| [`Swipe`][pythonnative.gestures.Swipe] | A quick one-finger movement in a `direction` | `on_swipe` |
| [`Fling`][pythonnative.gestures.Fling] | The same, with `n_pointers` fingers | `on_fling` |

Each callback receives a [`GestureEvent`][pythonnative.gestures.GestureEvent].
Its `x` and `y` are measured from the view, and `absolute_x` and `absolute_y`
from the window. The other fields depend on the gesture, such as `translation_x`
and `velocity_x` for a pan.

To turn a gesture off for a while, set `enabled=False` on it.

## Drag with spring-back { #drag-with-spring-back }

Drag the card, let go, and it springs home:

```python live="gestures-card" height="300" alt="A purple card reading Drag me in the middle of the window"
import pythonnative as pn
from pythonnative import gestures


@pn.component
def Draggable() -> pn.Node:
    x = pn.use_shared_value(0.0)
    y = pn.use_shared_value(0.0)

    @pn.worklet
    def follow(event: gestures.GestureEvent) -> None:
        x.value = event.translation_x
        y.value = event.translation_y

    @pn.worklet
    def release(event: gestures.GestureEvent) -> None:
        x.value = pn.with_spring(0, velocity=event.velocity_x)
        y.value = pn.with_spring(0, velocity=event.velocity_y)

    moved = pn.use_animated_style(
        lambda: {
            "transform": [
                {"translate_x": x.value},
                {"translate_y": y.value},
                {"rotate": x.value / 12},
            ]
        }
    )
    centered = pn.style(align_items="center", justify_content="center")
    card = pn.style(width=140, height=180, border_radius=20, background_color="#7C3AED")
    return pn.View(
        pn.View(
            pn.Text("Drag me", style=pn.style(font_size=20, bold=True, color="#FFFFFF")),
            style=[card, centered, moved],
        ),
        gestures=[gestures.Pan(on_change=follow, on_end=release)],
        style=[pn.style(flex=1), centered],
    )
```

`follow` and `release` are [worklets](worklets.md), so the core runs them on the
UI thread as each touch arrives. A callback without
[`@pn.worklet`][pythonnative.worklet] works too, but it runs in Python, and the
card would wait whenever Python was busy. One gesture can mix them, with a
worklet for `on_change` and a Python function for `on_end`.

`translation_x` counts from where the pan was recognized, which is 10 points
into the movement unless you change `min_distance`. `velocity_x` is in points per
second. Passing it to the spring makes the card leave the finger at the speed it
was moving.

`on_end` also runs when the system interrupts a drag, such as for an incoming
call. Check `event.state == "cancelled"` if that should undo the drag instead.

!!! warning "Keep the drag alive"
    Two things interrupt a drag that uses worklets:

    - **Moving the view that has the gesture.** On Android and in the preview,
      positions are measured from that view, so it falls behind the finger when
      it moves. Put `gestures=` on a parent that stays still, as above.
    - **Rendering with different values.** When a render changes something the
      worklets use, such as a prop, state, or a function defined in the
      component, the gesture is set up again and the drag stops without calling
      `on_end`. Keep numbers that change in shared values, and set state when the
      drag ends.

## Throw it

Drag the puck and let go while it's moving. It coasts, and bounces off the edges
of the table:

```python live="gestures-puck" height="320" alt="A yellow puck in the middle of a dark green table"
import pythonnative as pn
from pythonnative import gestures

EDGE_X, EDGE_Y = 106.0, 106.0


@pn.component
def Table() -> pn.Node:
    x, y = pn.use_shared_value(0.0), pn.use_shared_value(0.0)
    start_x, start_y = pn.use_shared_value(0.0), pn.use_shared_value(0.0)

    @pn.worklet
    def grab(event: gestures.GestureEvent) -> None:
        start_x.value = x.value
        start_y.value = y.value

    @pn.worklet
    def drag(event: gestures.GestureEvent) -> None:
        x.value = pn.clamp(start_x.value + event.translation_x, -EDGE_X, EDGE_X)
        y.value = pn.clamp(start_y.value + event.translation_y, -EDGE_Y, EDGE_Y)

    @pn.worklet
    def throw(event: gestures.GestureEvent) -> None:
        x.value = pn.with_decay(velocity=event.velocity_x, clamp=(-EDGE_X, EDGE_X))
        y.value = pn.with_decay(velocity=event.velocity_y, clamp=(-EDGE_Y, EDGE_Y))

    moved = pn.use_animated_style(
        lambda: {"transform": [{"translate_x": x.value}, {"translate_y": y.value}]}
    )
    centered = pn.style(align_items="center", justify_content="center")
    table = pn.style(width=288, height=288, border_radius=28, background_color="#14532D")
    puck = pn.style(width=64, height=64, border_radius=32, background_color="#F6CE53")
    return pn.View(
        pn.View(
            pn.View(style=[puck, moved]),
            gestures=[gestures.Pan(on_begin=grab, on_change=drag, on_end=throw)],
            style=[table, centered],
        ),
        style=[pn.style(flex=1), centered],
    )
```

The puck stays where you leave it because `grab` records where it was when the
drag began, and `drag` adds the translation to that. Writing to `x` in `drag`
also stops the puck if it was still coasting, so you can catch it.

[`with_decay`][pythonnative.with_decay] slows down from the release velocity.
When it crosses a `clamp` bound it springs back to it, or stops dead with
`rubber_band_factor=0`.

## Snap to a position

Flick through the cards. A short flick moves one along, even from less than
halfway:

```python live="gestures-cards" height="300" alt="A pink card reading Paris with a croissant icon, the edge of a blue card to its right, and three dots below"
import pythonnative as pn
from pythonnative import gestures

TRIPS: list[tuple[str, pn.IconName, str]] = [
    ("Paris", "croissant", "#DB2777"),
    ("Lagos", "sailboat", "#2563EB"),
    ("Cusco", "mountain", "#059669"),
]
STEP = 256


@pn.component
def Dot(index: int, x: pn.SharedValue[float]) -> pn.Node:
    away = pn.use_derived_value(lambda: abs(x.value / STEP + index))
    lit = pn.use_animated_style(
        lambda: {"opacity": pn.interpolate(away.value, (0, 1), (1, 0.3), "clamp")}
    )
    dot = pn.style(width=8, height=8, border_radius=4, background_color="#7C8C99")
    return pn.View(style=[dot, lit])


@pn.component
def Cards() -> pn.Node:
    x = pn.use_shared_value(0.0)
    start = pn.use_shared_value(0.0)
    stops = [-STEP * index for index in range(len(TRIPS))]

    @pn.worklet
    def grab(event: gestures.GestureEvent) -> None:
        start.value = x.value

    @pn.worklet
    def drag(event: gestures.GestureEvent) -> None:
        x.value = start.value + event.translation_x

    @pn.worklet
    def release(event: gestures.GestureEvent) -> None:
        stop = pn.snap_point(x.value, event.velocity_x, stops)
        x.value = pn.with_spring(stop, velocity=event.velocity_x, damping=20)

    pan = gestures.Pan(
        active_offset_x=(-10, 10), on_begin=grab, on_change=drag, on_end=release
    )
    moved = pn.use_animated_style(lambda: {"transform": [{"translate_x": x.value}]})
    card = pn.style(
        width=240, height=200, border_radius=24, padding=20, justify_content="space_between"
    )
    title = pn.style(font_size=28, bold=True, color="#FFFFFF")
    return pn.Column(
        pn.Row(
            [
                pn.View(
                    pn.Icon(icon, size=96, color="#FFFFFF"),
                    pn.Text(city, style=title),
                    key=city,
                    style=[card, {"background_color": color}],
                )
                for city, icon, color in TRIPS
            ],
            style=[pn.style(gap=16, padding_horizontal=24), moved],
        ),
        pn.Row(
            *[Dot(index, x) for index in range(len(TRIPS))],
            style=pn.style(gap=8, justify_content="center"),
        ),
        gestures=[pan],
        style=pn.style(flex=1, padding_vertical=28, gap=20),
    )
```

[`snap_point`][pythonnative.snap_point] looks a fifth of a second ahead, at the
speed the finger left, and picks the nearest stop to where the card would be.

## Share the screen with scrolling

A plain `Pan` inside a list competes with scrolling. Tell it which direction it
owns:

```python
row_pan = gestures.Pan(
    active_offset_x=(-20, 20),  # start after 20 points left or right
    fail_offset_y=(-15, 15),  # give up after 15 points up or down
    on_change=drag,
)
```

Whichever line the finger crosses first decides. A pair sets the bound on each
side, and a single number sets one: `active_offset_x=20` starts only on a drag to
the right. Once you set an activation offset, the 10-point `min_distance` no
longer applies unless you pass it too.

## Combine gestures

Gestures in the same list don't affect each other: every one that matches runs.
When they should take turns, wrap them:

- **[`Exclusive`][pythonnative.gestures.Exclusive]** tries them in order, and a
  later one waits until the earlier ones fail. In the photo above, a single tap
  reports only once a second tap can no longer arrive, about 0.3 seconds later.
- **[`Race`][pythonnative.gestures.Race]** gives the touch to whichever is
  recognized first and cancels the others, such as a long press for a menu
  against a drag to reorder.
- **[`Simultaneous`][pythonnative.gestures.Simultaneous]** lets a group run
  together inside one of the other two.

### Pinch and rotate

Pinching and turning a photo at the same time takes two gestures side by side:

```python
@pn.worklet
def grab(event: gestures.GestureEvent) -> None:
    start_scale.value = scale.value
    start_angle.value = angle.value


@pn.worklet
def zoom(event: gestures.GestureEvent) -> None:
    scale.value = pn.clamp(start_scale.value * event.scale, 1, 4)


@pn.worklet
def turn(event: gestures.GestureEvent) -> None:
    angle.value = start_angle.value + math.degrees(event.rotation)


frame = pn.View(
    pn.Image(photo, style=moved),
    gestures=[
        gestures.Pinch(on_begin=grab, on_change=zoom),
        gestures.Rotation(on_begin=grab, on_change=turn),
    ],
)
```

`scale` starts at 1 for each pinch. `rotation` is in radians, while the `rotate`
transform takes degrees. Both need two fingers, so you can't try them with a
mouse in the preview.

## Swipe a row to reveal actions { #swipeable }

[`Swipeable`][pythonnative.Swipeable] handles this one for you. Swipe a message
to the left:

```python live="gestures-inbox" height="250" alt="A list of three messages from Ana, Kofi, and Mei"
from collections.abc import Callable

import pythonnative as pn

MESSAGES = {"Ana": "Lunch on Friday?", "Kofi": "The tickets came!", "Mei": "Photos are up"}
CENTER = pn.style(flex=1, align_items="center", justify_content="center")


@pn.component
def Message(sender: str, on_delete: Callable[[str], None]) -> pn.Node:
    colors = pn.use_theme().colors
    return pn.Swipeable(
        pn.View(
            pn.Text(sender, style=pn.style(font_size=17, bold=True, color=colors.text)),
            pn.Text(MESSAGES[sender], style=pn.style(color=colors.text_secondary)),
            style=pn.style(padding=16, gap=4),
        ),
        right_actions=pn.Pressable(
            pn.Icon("trash", color="#FFFFFF"),
            on_press=lambda: on_delete(sender),
            accessible=True,
            accessibility_label=f"Delete the message from {sender}",
            style=[CENTER, {"background_color": "#DC2626"}],
        ),
    )


@pn.component
def Inbox() -> pn.Node:
    senders, set_senders = pn.use_state(list(MESSAGES))

    def delete(sender: str) -> None:
        set_senders([other for other in senders if other != sender])

    background = pn.use_theme().colors.background
    return pn.Column(
        [Message(sender, delete).with_key(sender) for sender in senders],
        style=pn.style(flex=1, background_color=background),
    )
```

The row opens when you release it past half the width of its actions, or when a
flick would carry it there. Set `left_actions` for the other side,
`left_width` and `right_width` (80 by default) to fit them, and `threshold` to
change how far is far enough. It ignores vertical movement, so it works inside a
[list](lists.md).

A `ref` gives you a [`SwipeableHandle`][pythonnative.SwipeableHandle] with
`open_left()`, `open_right()`, and `close()`. People who use a screen reader
can't swipe a row this way, so offer the same action somewhere else too, such as
on the detail screen or as an
[accessibility action](platform-accessibility.md#custom-actions).

## Open a bottom sheet { #bottomsheet }

[`BottomSheet`][pythonnative.BottomSheet] rises over the screen and settles at
the heights you list. Drag it by the handle:

```python live="gestures-sheet" height="420" alt="A bottom sheet with a drag handle showing sorting choices over a dimmed screen"
import pythonnative as pn

CHOICES = ["Newest first", "Oldest first", "Most played", "Title"]
ROW = pn.style(flex_direction="row", justify_content="space_between", height=44)


@pn.component
def Songs() -> pn.Node:
    is_open, set_open = pn.use_state(True)
    choice, set_choice = pn.use_state(CHOICES[0])
    colors = pn.use_theme().colors

    def option(name: str) -> pn.Node:
        return pn.Pressable(
            pn.Text(name, style=pn.style(font_size=17, color=colors.text)),
            pn.Icon("check", color=colors.primary) if name == choice else None,
            on_press=lambda: set_choice(name),
            style=ROW,
        )

    return pn.Column(
        pn.Text(choice, style=pn.style(font_size=17, color=colors.text)),
        pn.Button("Sort", on_press=lambda: set_open(True)),
        pn.BottomSheet(
            pn.View(*[option(name) for name in CHOICES], style=pn.style(padding=20)),
            snap_points=(240, "90%"),
            index=0 if is_open else -1,
            on_close=lambda: set_open(False),
        ),
        style=pn.style(padding=24, gap=12, align_items="center"),
    )
```

`index` picks the height to rest at, counting from the lowest, and `-1` closes
the sheet. Tapping the backdrop or dragging below the lowest height closes it
too, so keep your own state in step with `on_close`. To move it from an event
instead, take a `ref` and call `snap_to(index)`, `expand()`, `collapse()`, or
`close()` on the [`BottomSheetHandle`][pythonnative.BottomSheetHandle].

Content that scrolls, such as a list, only scrolls at the tallest height.

## Test gestures { #testing }

[`drag`][pythonnative.testing.RenderResult.drag] moves a finger across a view
and releases it. Assert on where things ended up with `presented_style`:

```python
import pythonnative as pn
from pythonnative import gestures
from pythonnative.testing import render


@pn.component
def Slider() -> pn.Node:
    x = pn.use_shared_value(0.0)

    @pn.worklet
    def follow(event: gestures.GestureEvent) -> None:
        x.value = event.translation_x

    moved = pn.use_animated_style(lambda: {"transform": [{"translate_x": x.value}]})
    return pn.View(
        pn.View(style=moved, test_id="knob"),
        gestures=[gestures.Pan(min_distance=0, on_change=follow)],
        style=pn.style(width=300, height=60),
        test_id="track",
    )


def test_the_knob_follows_a_drag() -> None:
    screen = render(Slider())
    screen.drag(screen.get_by_test_id("track"), dx=60)
    knob = screen.presented_style(screen.get_by_test_id("knob"))
    assert knob["transform"][0]["translate_x"] > 40
```

`dx` and `dy` set the distance and `duration` the speed, which sets the release
velocity. The distance includes the few points it takes the pan to be
recognized.

Taps, long presses, and two-finger gestures take a list of touches.
[`pointer`][pythonnative.bridge.fake.FakeTransport.pointer] feeds them as
`(phase, finger, x, y, window_x, window_y, seconds)`:

```python
import pythonnative as pn
from pythonnative import gestures
from pythonnative.bridge.core import POINTER_DOWN, POINTER_UP
from pythonnative.testing import render


def test_a_tap_is_counted() -> None:
    taps: list[gestures.GestureEvent] = []
    card = pn.View(
        gestures=[gestures.Tap(on_tap=taps.append)],
        style=pn.style(width=100, height=100),
        test_id="card",
    )
    screen = render(card)
    screen.backend.native.pointer(
        screen.get_by_test_id("card").tag,
        [(POINTER_DOWN, 0, 50, 50, 50, 50, 0.0), (POINTER_UP, 0, 50, 50, 50, 50, 0.05)],
    )
    screen.settle()
    assert len(taps) == 1
```

These tests use the same gesture engine as Android and the preview. iOS uses
Apple's own recognizers, so check feel and timing there on a device.

## Under the hood

On iOS, each gesture becomes a `UIGestureRecognizer`, which already knows how to
share touches with scroll views and the system's back swipe. Android, the
preview, and tests feed raw touches to one engine in the renderer core.

Either way, the core checks whether the callback is a worklet. If it is, the
core runs it right there on the UI thread, before the next frame. Otherwise it
queues an event for Python.

## Next steps

- [Motion](motion.md): learn more about the springs, animated styles, and
  derived values used here.
- [Worklets](worklets.md): find out what gesture worklets can and can't do.
- [Accessibility](platform-accessibility.md): make sure people who can't drag or
  pinch can do the same things.
- [Gestures API](../api/gestures.md): look up every option.
