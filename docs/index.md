---
title: PythonNative
description: Build native Android and iOS apps in Python. Function components and hooks, real UIKit and Android widgets, and one shared C++ renderer core.
template: home.html
hide:
  - navigation
  - toc
  - footer
---

<section class="pn-section" markdown>

## A component is a function { .pn-section__title }

Describe the screen for the current state. When state changes, PythonNative
works out what's different and updates only those native views.

```python live="home-counter" height="200" alt="A counter reading Count: 0 with an Add one button"
import pythonnative as pn


@pn.component
def Counter(initial: int = 0) -> pn.Node:
    count, set_count = pn.use_state(initial)
    return pn.Column(
        pn.Text(f"Count: {count}", style=pn.style(font_size=28, bold=True)),
        pn.Button("Add one", on_press=lambda: set_count(count + 1)),
        style=pn.style(gap=12, padding=24, align_items="center"),
    )
```

On iOS that's a `UILabel` and a `UIButton`. On Android it's a `TextView` and a
`Button`. If you know React, you already know the model; if you don't, start
with the [mental model](concepts/mental-model.md).

</section>

<section class="pn-section" markdown>

## Touch that never waits for Python { .pn-section__title }

Mark a function with `@pn.worklet` and the renderer core runs it on the UI
thread. The card follows your finger and springs back even while Python is busy.

```python live="home-drag" height="260" alt="A yellow card labeled Drag me"
import pythonnative as pn
from pythonnative import gestures


@pn.component
def Card() -> pn.Node:
    x = pn.use_shared_value(0.0)

    @pn.worklet
    def follow(event: gestures.GestureEvent) -> None:
        x.value = event.translation_x

    @pn.worklet
    def release(event: gestures.GestureEvent) -> None:
        x.value = pn.with_spring(0, velocity=event.velocity_x)

    moved = pn.use_animated_style(
        lambda: {"transform": [{"translate_x": x.value}, {"rotate": x.value / 12}]}
    )
    card = pn.View(
        pn.Text("Drag me", style=pn.style(font_size=20, bold=True, color="#12202C")),
        style=[pn.style(padding=48, border_radius=24, background_color="#F6CE53"), moved],
    )
    return pn.Column(
        pn.View(card, gestures=[gestures.Pan(on_change=follow, on_end=release)]),
        style=pn.style(flex=1, justify_content="center", align_items="center"),
    )
```

Read more in [Motion](guides/motion.md) and [Gestures](guides/gestures.md).

</section>

<section class="pn-section" markdown>

## What you get { .pn-section__title }

<div class="grid cards" markdown>

-   **Native widgets**

    Swift and Kotlin managers own real UIKit and Android views. Yoga computes
    flexbox layout off the UI thread.

    [How rendering works](concepts/architecture.md)

-   **Typed end to end**

    A component's signature is its props, and a screen's parameters are its
    route params, so a type checker verifies `nav.push(ItemScreen(id=42))`.

    [Navigation](guides/navigation.md)

-   **Ordinary asyncio**

    Await data inside a component, an effect, or an event handler. Leaving the
    screen cancels the work it owned.

    [Async and data](guides/async.md)

-   **Fast Refresh everywhere**

    Save a file and the browser, a simulator, and your phone update in place,
    keeping component state.

    [Development workflow](guides/dev-workflow.md)

-   **Device features you opt into**

    Camera, maps, location, notifications, purchases, and more compile in only
    when `pythonnative.toml` lists them.

    [Capabilities](guides/capabilities/index.md)

-   **Your own native code**

    Declare a contract in Python and generate the matching Swift and Kotlin.

    [Native plugins](guides/native-plugins.md)

</div>

</section>

<section class="pn-section pn-split" markdown>

<div markdown>

## Start in a minute { .pn-section__title }

You need Python 3.13 or newer. The browser preview needs nothing else, so you
can put off installing Xcode and Android Studio until you want a device.

[Get started](getting-started.md){ .md-button .md-button--primary }
[Follow the tutorial](tutorial.md){ .md-button }

</div>

```bash
pip install pythonnative
pn init my_app
cd my_app
pn preview
```

</section>

<section class="pn-section" markdown>

## Where the project stands { .pn-section__title }

PythonNative is pre-1.0 and moving quickly. The API on this site is the
supported surface, and breaking changes land in minor releases, each listed in
the [changelog](meta/changelog.md). CI builds and runs release artifacts, but no
app has been taken through a real store submission yet, so read
[Building for release](guides/building-for-release.md) before you plan a launch.

</section>
