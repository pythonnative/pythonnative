# Motion

Move, fade, spring, and rearrange views at the display's full frame rate, even
while Python is busy. You describe the motion in Python, and the renderer core
runs it on the platform's UI thread.

## Animate on a tap

Press the button. Press it again before the fan stops, and it carries its speed
into the next turn.

```python live="motion-spin" height="260" alt="A fan icon on a yellow disc above a Spin button"
import pythonnative as pn


@pn.component
def Fan() -> pn.Node:
    angle = pn.use_shared_value(0.0)

    def spin() -> None:
        angle.value = pn.with_spring(angle.value + 180)

    turned = pn.use_animated_style(lambda: {"transform": [{"rotate": angle.value}]})
    disc = pn.style(padding=24, border_radius=72, background_color="#F6CE53")
    return pn.Column(
        pn.View(pn.Icon("fan", size=96, color="#12202C"), style=[disc, turned]),
        pn.Button("Spin", on_press=spin),
        style=pn.style(flex=1, align_items="center", justify_content="center", gap=20),
    )
```

Nearly every animation has the same three parts:

1. **A shared value** holds the number that changes.
   [`use_shared_value`][pythonnative.use_shared_value] creates one that lasts as
   long as the component.
2. **An animation** says how to get to the next number. Assigning
   [`with_spring(...)`][pythonnative.with_spring] to `angle.value` starts one.
3. **An animated style** turns the number into a style.
   [`use_animated_style`][pythonnative.use_animated_style] goes last in a `style`
   list and reruns whenever a shared value it reads changes.

`Fan` renders once. After that, the core advances the spring and applies the new
rotation on each frame without calling Python, so nothing rerenders and nothing
waits.

The lambda is a [worklet](#worklets): Python that the core compiles and runs
itself.

## Shared values

A [`SharedValue`][pythonnative.SharedValue] holds a number, a boolean, or a
string, usually a color. Read and write it through `.value`:

```python
offset = pn.use_shared_value(0.0)
open_ = pn.use_shared_value(False)
tint = pn.use_shared_value("#2563EB")
```

Writing a plain value jumps to it and stops any animation that was running.
Writing an animation starts it from wherever the value is now. To stop one where
it is, call `offset.cancel()`.

Changing a shared value never renders the component. That's what makes it fast,
and it means text or children that depend on the value belong in
[`use_state`][pythonnative.use_state] instead. Reading `.value` in a component's
body returns the number at that moment and doesn't update, so
[`pn lint`](linting.md#pn203-shared-values-arent-read-during-render) flags it.

## Choose how it moves

```python live="motion-race" height="330" alt="Four colored dots lined up at the left of four lanes labeled linear, ease out, bounce, and spring"
from collections.abc import Callable

import pythonnative as pn

LANES: dict[str, tuple[str, Callable[[float], float]]] = {
    "linear": ("#F472B6", lambda to: pn.with_timing(to, duration=900, easing="linear")),
    "ease out": ("#F6CE53", lambda to: pn.with_timing(to, duration=900, easing="ease_out")),
    "bounce": ("#34D399", lambda to: pn.with_timing(to, duration=900, easing="bounce")),
    "spring": ("#60A5FA", lambda to: pn.with_spring(to)),
}


@pn.component
def Lane(name: str, away: bool) -> pn.Node:
    color, animation = LANES[name]
    x = pn.use_shared_value(0.0)

    def run() -> None:
        x.value = animation(220 if away else 0)

    pn.use_effect(run, [animation, away])
    moved = pn.use_animated_style(lambda: {"transform": [{"translate_x": x.value}]})
    dot = pn.style(width=36, height=36, border_radius=18, background_color=color)
    return pn.Column(
        pn.Text(name, style=pn.style(font_size=13, color="#7C8C99")),
        pn.View(
            pn.View(style=[dot, moved]),
            style=pn.style(border_radius=18, background_color="#267C8C99"),
        ),
        style=pn.style(gap=4),
    )


@pn.component
def Race() -> pn.Node:
    away, set_away = pn.use_state(False)
    return pn.Column(
        [Lane(name, away).with_key(name) for name in LANES],
        pn.Button("Go back" if away else "Go", on_press=lambda: set_away(not away)),
        style=pn.style(padding_horizontal=32, padding_vertical=16, gap=10),
    )
```

| Animation | Use it for |
| --- | --- |
| [`with_spring(to)`][pythonnative.with_spring] | Anything a person touches or that should feel physical. It keeps the speed the value already has |
| [`with_timing(to, duration=300)`][pythonnative.with_timing] | Fades, color changes, and motion that has to end at a set time |
| [`with_decay(velocity=...)`][pythonnative.with_decay] | Coasting to a stop after a [fling](gestures.md#throw-it) |

Springs and timings animate numbers and colors. A decay only animates numbers.

### Tune a spring

Describe a spring by how it feels, with a rough `duration` in milliseconds and
a `damping_ratio`. A ratio of 1 arrives without overshooting, and lower ratios
bounce more:

```python
offset.value = pn.with_spring(0, duration=400, damping_ratio=0.7)
```

You can also give it `damping`, `stiffness`, and `mass`, which default to 10,
100, and 1.

!!! note "Bouncing small values"
    A spring stops when it's within `rest_displacement` (0.01) of its target and
    slower than `rest_speed` (2 units per second). That suits points and
    degrees. A scale going from 1 to 1.1 never moves that fast, so it stops the
    first time it arrives, with no bounce. Lower both limits for values like
    these: `pn.with_spring(1.1, rest_displacement=0.0005, rest_speed=0.01)`.

### Choose an easing curve

`with_timing` takes one of the curves in [`pn.Easing`](../api/motion.md#easing)
or its name, such as `"ease_out"`. The default eases in and out.
`pn.Easing.bezier(0.2, 0.8, 0.2, 1)` takes the same four numbers as CSS's
`cubic-bezier()`, and `pn.Easing.custom(fn)` samples any Python function from
progress to eased progress.

## Combine animations

Animations nest. [`with_repeat`][pythonnative.with_repeat] loops one,
[`with_delay`][pythonnative.with_delay] holds one back, and
[`with_sequence`][pythonnative.with_sequence] plays several in order.

```python live="motion-equalizer" height="240" alt="Seven colored equalizer bars of different heights above a Play button"
import pythonnative as pn

BARS = [(0.3, "#F472B6"), (0.7, "#FB923C"), (0.5, "#F6CE53"), (1.0, "#34D399")]
BARS += [(0.6, "#22D3EE"), (0.8, "#60A5FA"), (0.4, "#A78BFA")]


@pn.component
def Bar(rest: float, color: str, playing: bool) -> pn.Node:
    level = pn.use_shared_value(rest)

    def dance() -> None:
        if playing:
            beat = pn.with_timing(1.2 - rest, duration=180 + 300 * rest)
            level.value = pn.with_repeat(beat, reverse=True)
        else:
            level.value = pn.with_timing(rest)

    pn.use_effect(dance, [playing, rest])
    stretched = pn.use_animated_style(lambda: {"transform": [{"scale_y": level.value}]})
    bar = pn.style(width=24, height=120, border_radius=8, background_color=color)
    return pn.View(style=[bar, stretched])


@pn.component
def Equalizer() -> pn.Node:
    playing, set_playing = pn.use_state(False)
    return pn.Column(
        pn.Row(*[Bar(*bar, playing) for bar in BARS], style=pn.style(gap=10)),
        pn.Button(
            "Pause" if playing else "Play", on_press=lambda: set_playing(not playing)
        ),
        style=pn.style(flex=1, align_items="center", justify_content="center", gap=20),
    )
```

With `reverse=True`, every other run heads back to where the first one started.
A repeat runs until something else is written to the value, or `times` times if
you pass a count.

```python
shake.value = pn.with_sequence(
    pn.with_timing(-8, duration=50),
    pn.with_repeat(pn.with_timing(8, duration=100), times=4, reverse=True),
    pn.with_timing(0, duration=50),
)
banner.value = pn.with_delay(400, pn.with_timing(1))
```

### Wait for one to finish

From async Python code, [`animate`][pythonnative.motion.shared.SharedValue.animate] starts an
animation and waits for it. It returns `False` if something interrupted the
animation, and canceling the task cancels the animation too:

```python
async def close() -> None:
    if await opacity.animate(pn.with_timing(0, duration=200)):
        on_closed()
```

Use `asyncio.gather` to wait for several at once. To react on the UI thread
without a trip through Python, pass a worklet as `on_finish=`. It receives
`True` if the animation finished and `False` if it was interrupted.

## Follow a finger

Gesture callbacks can be worklets too, so a view tracks a finger without waiting
for Python and hands its speed to a spring on release:

```python
@pn.worklet
def follow(event: gestures.GestureEvent) -> None:
    x.value = event.translation_x


@pn.worklet
def release(event: gestures.GestureEvent) -> None:
    x.value = pn.with_spring(0, velocity=event.velocity_x)


frame = pn.View(
    pn.View(photo, style=moved),
    gestures=[gestures.Pan(on_change=follow, on_end=release)],
)
```

[Gestures](gestures.md) builds draggable stickers, carousels, swipeable rows,
and bottom sheets this way.

## React to scrolling { #event-worklets }

Scroll down to watch the sun set. `on_scroll` is a worklet here, so the sky
keeps up with the list:

```python live="motion-sunset" height="340" alt="A blue sky with a yellow sun above a list of evening plans"
import pythonnative as pn

PLANS = ["Swim at the lake", "Fish tacos", "Walk the pier", "Board games", "Stargazing"]


@pn.component
def Sunset() -> pn.Node:
    scroll = pn.use_shared_value(0.0)

    @pn.worklet
    def track(event: pn.ScrollEvent) -> None:
        scroll.value = event.y

    sky = pn.use_animated_style(
        lambda: {
            "background_color": pn.interpolate_color(
                scroll.value, (0, 110, 220), ("#7DD3FC", "#FB923C", "#1E1B4B")
            )
        }
    )
    sun = pn.use_animated_style(
        lambda: {
            "transform": [{"translate_y": pn.interpolate(scroll.value, (0, 220), (0, 260))}]
        }
    )
    disc = pn.style(width=88, height=88, border_radius=44, background_color="#FDE047")
    card = pn.style(padding=20, border_radius=16, background_color="#FFFFFF")
    return pn.View(
        pn.View(style=[pn.style(position="absolute", top=36, left=116), disc, sun]),
        pn.ScrollView(
            [
                pn.View(
                    pn.Text(f"{hour} pm", style=pn.style(color="#64748B")),
                    pn.Text(plan, style=pn.style(font_size=18, bold=True, color="#0F172A")),
                    key=plan,
                    style=card,
                )
                for hour, plan in enumerate(PLANS, start=5)
            ],
            on_scroll=track,
            style=pn.style(flex=1),
            content_container_style=pn.style(padding=16, padding_top=160, gap=12),
        ),
        style=[pn.style(flex=1), sky],
    )
```

[`interpolate`][pythonnative.interpolate] maps one range of numbers onto
another. Outside the range it keeps going along the last segment unless you pass
`"clamp"`, which holds the end value.
[`interpolate_color`][pythonnative.interpolate_color] does the same for colors
and always clamps.

Any `on_*` prop takes a worklet, which gets the same event fields a Python
handler would. The prop runs one or the other, so an event handled by a worklet
isn't sent to Python. [Collapsing header](../examples/collapsing-header.md)
builds a header that hides as you scroll down and returns as you scroll up.

## Derive values and react to changes

Slide the knob all the way across:

```python live="motion-unlock" height="150" alt="A dark rounded track with a white arrow knob on the left and the words Slide to unlock"
import pythonnative as pn
from pythonnative import gestures

TRAVEL = 224.0


@pn.component
def SlideToUnlock() -> pn.Node:
    unlocked, set_unlocked = pn.use_state(False)
    x = pn.use_shared_value(0.0)
    done = pn.use_derived_value(lambda: x.value / TRAVEL)

    @pn.worklet
    def slide(event: gestures.GestureEvent) -> None:
        x.value = pn.clamp(event.translation_x, 0, TRAVEL)

    @pn.worklet
    def release(event: gestures.GestureEvent) -> None:
        if done.value < 1:
            x.value = pn.with_spring(0)

    pn.use_animated_reaction(
        lambda: done.value >= 1,
        lambda now, _before: pn.run_on_python(set_unlocked, now),
    )
    tint = ("#334155", "#059669")
    track = pn.use_animated_style(
        lambda: {"background_color": pn.interpolate_color(done.value, (0, 1), tint)}
    )
    knob = pn.use_animated_style(lambda: {"transform": [{"translate_x": x.value}]})
    white = pn.style(width=56, height=56, border_radius=28, background_color="#FFFFFF")
    centered = pn.style(align_items="center", justify_content="center")
    label = "Unlocked" if unlocked else "Slide to unlock"
    return pn.View(
        pn.View(
            pn.Text(label, style=pn.style(color="#FFFFFF", font_size=16)),
            pn.View(
                pn.Icon("check" if unlocked else "arrow-right", color="#334155"),
                style=[pn.style(position="absolute", left=4, top=4), white, centered, knob],
            ),
            gestures=[gestures.Pan(on_change=slide, on_end=release, enabled=not unlocked)],
            style=[pn.style(width=288, height=64, border_radius=32), centered, track],
        ),
        style=[pn.style(flex=1), centered],
    )
```

- [`use_derived_value`][pythonnative.use_derived_value] computes one shared
  value from others. Here `done` drives the color, the release, and the
  reaction, so the arithmetic lives in one place.
- [`use_animated_reaction`][pythonnative.use_animated_reaction] takes two
  worklets. The second runs when the first one's result changes, and once at the
  start with `None` as the previous result.
- [`run_on_python`][pythonnative.run_on_python] calls a Python function from a
  worklet, in this case the state setter. See
  [Call Python from a worklet](worklets.md#call-python-from-a-worklet).

## Animate layout changes

Tap a tile to remove it. Nothing here writes a shared value; each tile says how
it arrives, leaves, and moves:

```python live="motion-tiles" height="280" alt="Six numbered, colored tiles in two rows under Add and Shuffle buttons"
import random
from functools import partial

import pythonnative as pn
from pythonnative.motion import FadeOut, LinearTransition, ZoomIn

COLORS = ["#F472B6", "#FB923C", "#F6CE53", "#34D399", "#60A5FA", "#A78BFA"]
NUMBER = pn.style(font_size=24, bold=True, color="#12202C")
SLIDE = LinearTransition(spring=pn.Spring(duration=450, damping_ratio=0.7))


@pn.component
def Tiles() -> pn.Node:
    tiles, set_tiles = pn.use_state([1, 2, 3, 4, 5, 6])

    def remove(number: int) -> None:
        set_tiles([tile for tile in tiles if tile != number])

    def add() -> None:
        set_tiles([*tiles, max(tiles, default=0) + 1])

    def shuffle() -> None:
        set_tiles(random.sample(tiles, len(tiles)))

    return pn.Column(
        pn.Row(
            pn.Button("Add", on_press=add),
            pn.Button("Shuffle", on_press=shuffle),
            style=pn.style(gap=12),
        ),
        pn.View(
            [
                pn.Pressable(
                    pn.Text(str(tile), style=NUMBER),
                    key=str(tile),
                    on_press=partial(remove, tile),
                    entering=ZoomIn(duration=200),
                    exiting=FadeOut(duration=150),
                    layout=SLIDE,
                    style=pn.style(
                        width=80,
                        height=80,
                        border_radius=20,
                        align_items="center",
                        justify_content="center",
                        background_color=COLORS[tile % len(COLORS)],
                    ),
                )
                for tile in tiles
            ],
            style=pn.style(flex_direction="row", flex_wrap="wrap", gap=12),
        ),
        style=pn.style(padding=24, gap=20),
    )
```

Every built-in component takes these props:

| Prop | Runs when | Presets |
| --- | --- | --- |
| `entering` | The view is created | [`FadeIn`][pythonnative.motion.FadeIn], [`SlideIn`][pythonnative.motion.SlideIn], [`ZoomIn`][pythonnative.motion.ZoomIn] |
| `exiting` | The view is removed | [`FadeOut`][pythonnative.motion.FadeOut], [`SlideOut`][pythonnative.motion.SlideOut], [`ZoomOut`][pythonnative.motion.ZoomOut] |
| `layout` | A render moves or resizes the view | [`LinearTransition`][pythonnative.motion.LinearTransition], [`FadingTransition`][pythonnative.motion.FadingTransition] |

The presets take a `duration` with an `easing`, or a `spring`, and an optional
`delay`. Give each item a stable key, or the reconciler can't tell a moved view
from a changed one.

When a parent and its children appear in the same render, only the outermost
`entering` runs, and removing a subtree runs only the outermost `exiting`. A
component that's leaving unmounts right away. Its effects are cleaned up and it
stops taking touches while its native view finishes animating.

To mount a screenful of rows without animating them all in, wrap them in
[`LayoutAnimationConfig`][pythonnative.motion.LayoutAnimationConfig] with
`skip_entering=True`.

### Animate through several styles

[`Keyframes`][pythonnative.motion.Keyframes] works as an `entering` or
`exiting` animation with stops along the way:

```python
from pythonnative.motion import Keyframes

POP = Keyframes(
    {
        0.0: {"opacity": 0, "transform": [{"scale": 0.8}]},
        0.6: {"opacity": 1, "transform": [{"scale": 1.1}]},
        1.0: {"transform": [{"scale": 1.0}]},
    },
    duration=400,
)

badge = pn.View(pn.Text("New"), entering=POP)
```

For motion the presets and keyframes can't describe, write
[your own layout animation](worklets.md#write-a-layout-animation).

### Animate list rows { #list-items }

A native list owns its rows and recycles them, so the list takes the animations
instead of each row. They run when the data changes, never because you scrolled:

```python
from pythonnative.motion import FadeIn, FadeOut, LinearTransition

pn.FlatList(
    data=entries,
    render_item=lambda entry, index: EntryRow(entry),
    key_extractor=lambda entry, index: entry.id,
    item_entering=FadeIn(duration=200),
    item_exiting=FadeOut(duration=150),
    item_layout=LinearTransition(),
)
```

These props accept the presets, but not `Keyframes` or a worklet.

## Fly an element between screens { #shared-element-transitions }

Give a view on each screen the same `shared_tag`. Tap a planet, then go back:

```python live="motion-planets" height="420" alt="Four planets drawn as colored circles in a two-column grid"
import pythonnative as pn

PLANETS = {"Venus": "#FBBF24", "Earth": "#3B82F6"}
PLANETS |= {"Mars": "#EF4444", "Neptune": "#6366F1"}


def planet(name: str, size: float) -> pn.Node:
    disc = pn.style(width=size, height=size, border_radius=size / 2)
    return pn.View(style=[disc, {"background_color": PLANETS[name]}], shared_tag=name)


@pn.component
def Planets() -> pn.Node:
    nav = pn.use_navigation()
    text = pn.use_theme().colors.text

    def tile(name: str) -> pn.Node:
        return pn.Pressable(
            planet(name, 96),
            pn.Text(name, style=pn.style(font_size=17, color=text)),
            on_press=lambda: nav.push(Planet(name=name)),
            style=pn.style(width="50%", align_items="center", gap=10, padding_vertical=20),
        )

    grid = pn.style(flex_direction="row", flex_wrap="wrap")
    return pn.View(*[tile(name) for name in PLANETS], style=grid)


@pn.component
def Planet(name: str) -> pn.Node:
    pn.use_screen_options(title=name)
    return pn.Column(
        planet(name, 220),
        style=pn.style(flex=1, align_items="center", justify_content="center"),
    )


Stack = pn.StackNavigator(pn.Screen(Planets, title="Planets"), pn.Screen(Planet))


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Stack)
```

During a push or a pop, the element moves and resizes from one screen's place to
the other's while its background color, corner radius, and opacity blend. The
flight matches the platform's push. To change it, set `shared_transition` to a
[`SharedTransition`][pythonnative.motion.SharedTransition] on the view you're
flying to:

```python
from pythonnative.motion import SharedTransition

pn.Image(
    photo,
    shared_tag=photo_id,
    shared_transition=SharedTransition(spring=pn.Spring(duration=450, damping_ratio=0.8)),
)
```

On iOS, swiping back from the edge drives the flight with your finger. Android's
back gesture plays it at its normal speed instead. Shared elements work within
one stack, and not across tabs, modals, or a drawer.

## Know what you can animate { #animatable-properties }

| Kind | Keys | Cost |
| --- | --- | --- |
| Paint | `transform`, `opacity`, colors, corner radii, shadows, `elevation`, `z_index` | Applied in the same frame, without layout |
| Layout | Sizes, margins, padding, insets, `flex_*`, `gap`, `border_width`, `aspect_ratio` | Runs a layout pass on every frame and shows up about a frame later |

**Prefer `transform` and `opacity`** for anything that follows a finger or runs
for long. When a change should push its neighbors around, a `layout=` animation
usually costs less than animating `height`, because it lays out once and then
moves the views.

Other keys can't be animated. An animated style that returns `font_size`, for
example, reports an error and stops running; scale the text with `transform`
instead.

An animated style replaces the whole key it writes. That includes `transform`,
so repeat any fixed entries you want to keep. When the style stops returning a
key, the view goes back to its static value.

## Respect reduced motion

People who turn on Reduce Motion on iOS, or turn off animations on Android, get
it without any work from you. An animation jumps to its final value and still
reports that it finished, so code waiting on it keeps working. An endless repeat
stays where it is.

Set `reduce_motion="never"` on an animation that carries meaning, such as a
progress indicator. To show something different altogether, branch on
[`use_reduce_motion`][pythonnative.use_reduce_motion]:

```python
reduced = pn.use_reduce_motion()
hero = StillHero() if reduced else ParallaxHero()
```

## Worklets

A worklet is a Python function that runs on the UI thread. Lambdas passed to the
motion hooks and `on_finish=` are worklets automatically. An event prop or
gesture callback runs in Python unless you mark it with
[`@pn.worklet`][pythonnative.worklet].

[](){ #the-language }
[](){ #errors }

Because the core compiles them, worklets use a
[subset of Python](worklets.md#what-you-can-write): arithmetic, comparisons,
`if`, `for`, `math`, and calls to other worklets, but no `while`, f-strings, or
method calls. `pn lint` reports anything outside it, and
[When a worklet fails](worklets.md#when-a-worklet-fails) covers the rest.

[](){ #calling-python-from-a-worklet }

A worklet can't call ordinary Python functions directly. It hands them to
[`run_on_python`](worklets.md#call-python-from-a-worklet), which calls them on
the application thread.

[](){ #release-builds }

Release builds don't ship your source, so `pn build` compiles worklets ahead of
time and [fails if one can't run](worklets.md#release-builds).

[Worklets](worklets.md) has the full language, frame callbacks, and custom
layout animations.

## Pick a hook { #hooks }

| To | Use |
| --- | --- |
| Hold a value the UI thread can animate | [`use_shared_value`][pythonnative.use_shared_value] |
| Turn shared values into a style | [`use_animated_style`][pythonnative.use_animated_style] |
| Compute one shared value from others | [`use_derived_value`][pythonnative.use_derived_value] |
| Do something when a value crosses a line | [`use_animated_reaction`][pythonnative.use_animated_reaction] |
| Run code on every frame | [`use_frame_callback`](worklets.md#run-code-on-every-frame) |

None of them takes a dependency list. A worklet always sees the latest render's
props and state.

## Start from a ready-made component { #components-built-on-motion }

[](){ #the-drawer }
[](){ #swipeable }
[](){ #bottomsheet }

These follow the finger the same way your own worklets do, and their source is
Python you can read:

- [`Swipeable`](gestures.md#swipeable) slides a row aside to
  reveal actions.
- [`BottomSheet`](gestures.md#bottomsheet) snaps to heights you choose.
- [`DrawerNavigator`](navigation.md#drawer) pulls a menu in from the edge.

## Test animations { #testing }

Tests run worklets in the same core as a device, on a clock you control. The
`pn_clock` fixture moves time forward without waiting, and `presented_style`
returns what the platform would show at that moment:

```python
import pythonnative as pn
from pythonnative.testing import FakeClock, render


@pn.component
def Toast() -> pn.Node:
    opacity = pn.use_shared_value(0.0)

    def show() -> None:
        opacity.value = pn.with_timing(1, duration=200)

    pn.use_effect(show, [])
    faded = pn.use_animated_style(lambda: {"opacity": opacity.value})
    return pn.View(pn.Text("Saved"), style=faded, test_id="toast")


def test_toast_fades_in(pn_clock: FakeClock) -> None:
    screen = render(Toast())
    toast = screen.get_by_test_id("toast")
    assert screen.presented_style(toast)["opacity"] < 1

    pn_clock.advance(0.5)
    screen.settle()
    assert screen.presented_style(toast)["opacity"] == 1
```

`presented_frame` does the same for a view's position and size, including
`layout=` animations. [`drag`][pythonnative.testing.RenderResult.drag] moves a
finger across a view, as shown in [Test gestures](gestures.md#testing), and
`fire(view, "on_scroll", {"x": 0, "y": 60})` runs a scroll worklet.

## Next steps

- [Gestures](gestures.md): make things people can drag, throw, pinch, and swipe.
- [Worklets](worklets.md): learn what a worklet can do and what to do when one
  fails.
- [Collapsing header](../examples/collapsing-header.md): see scrolling and
  snapping work together on one screen.
- [Motion API](../api/motion.md): look up every animation, preset, and parameter.
