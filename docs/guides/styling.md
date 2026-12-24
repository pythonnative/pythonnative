# Styling

Every component that draws something takes a `style`: a dictionary of named, typed values for
colors, text, borders, shadows, and size. There are no selectors and no cascade. What you pass to
a component is what that component gets.

```python live="styling-card" height="200" alt="A pale blue rounded card with a bold title and a gray subtitle"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    return pn.View(
        pn.View(
            pn.Text(
                "Morning ride", style=pn.style(font_size=20, bold=True, color="#12202C")
            ),
            pn.Text(
                "18.4 km in 52 minutes", style=pn.style(font_size=16, color="#526575")
            ),
            style=pn.style(
                gap=6,
                padding=20,
                border_radius=16,
                background_color="#D9EDF9",
            ),
        ),
        style=pn.style(flex=1, justify_content="center", padding=20),
    )
```

This guide covers how things look. For size, spacing, and position, see [Layout](layout.md).

## Write a style

[`pn.style(...)`][pythonnative.style.style] builds a style from keyword arguments. Your editor
completes the keys and their allowed values, and a type checker flags `colour=` or
`align_items="centre"` before the app runs. The result is an ordinary dictionary, so a literal
works too and is checked the same way:

```python
title: pn.Style = {"font_size": 28, "font_weight": "700"}
```

A misspelled key that slips through fails the render, and in development the log suggests the key you
probably meant. The full list is in the [`Style`][pythonnative.Style] reference.

### Combine styles

Pass a list to layer one style over another. Later entries win, and `None` is skipped, which makes
conditional styles short:

```python
pn.Text(task.title, style=[Styles.title, Styles.done if task.done else None])
```

### Reuse styles in a module

Once a component has a few styles, move them into a [`StyleSheet`][pythonnative.StyleSheet]. It's a
class used as a namespace, so a misspelled name is a type error.

```python live="styling-sheet" height="80" alt="Three pill labels: Paid in green, Pending in yellow, and Failed in red"
import pythonnative as pn


class Styles(pn.StyleSheet):
    row = pn.style(flex_direction="row", align_items="flex_start", gap=10, padding=20)
    pill = pn.style(padding_horizontal=14, padding_vertical=6, border_radius=9999)
    label = pn.style(font_size=15, font_weight="600", color="#12202C")
    paid = pn.style(background_color="#9BD3A8")
    pending = pn.style(background_color="#F6CE53")
    failed = pn.style(background_color="#F2A08B")


@pn.component
def Pill(label: str, style: pn.Style) -> pn.Node:
    return pn.View(pn.Text(label, style=Styles.label), style=[Styles.pill, style])


@pn.component
def App() -> pn.Node:
    return pn.View(
        Pill("Paid", Styles.paid),
        Pill("Pending", Styles.pending),
        Pill("Failed", Styles.failed),
        style=Styles.row,
    )
```

`Pill` shows the usual way to let callers adjust a component: take a `style` and put it last in the
list, so callers can override any key without repeating the rest.

## Use the theme { #themes }

Hard-coded colors look wrong in dark mode. A [`Theme`][pythonnative.Theme] holds the app's colors,
text styles, spacing, and corner radii by role, and
[`use_theme`][pythonnative.use_theme] returns the one that matches the current appearance. When the
user switches to dark mode, the component renders again with the other theme.

```python live="styling-theme" height="230" alt="A themed card with a heading, a paragraph, and a link-colored action"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    theme = pn.use_theme()
    colors, text = theme.colors, theme.typography
    return pn.View(
        pn.View(
            pn.Text(
                "Storage almost full", style=[text.heading, pn.style(color=colors.text)]
            ),
            pn.Text(
                "You have used 4.6 GB of 5 GB. Remove some photos to keep syncing.",
                style=[text.body, pn.style(color=colors.text_secondary)],
            ),
            pn.Text(
                "Manage storage", style=[text.label, pn.style(color=colors.primary)]
            ),
            style=pn.style(
                gap=theme.spacing.sm,
                padding=theme.spacing.md,
                border_radius=theme.radii.lg,
                background_color=colors.surface,
            ),
        ),
        style=pn.style(
            flex=1, padding=theme.spacing.md, background_color=colors.background
        ),
    )
```

| Field | What it holds |
| --- | --- |
| [`colors`][pythonnative.Colors] | `primary`, `background`, `surface`, `text`, `text_secondary`, `border`, `error`, `success`, `warning` |
| [`typography`][pythonnative.Typography] | `title`, `heading`, `body`, `label`, `caption`, each a style for `Text` |
| [`spacing`][pythonnative.Spacing] | `xs` 4, `sm` 8, `md` 16, `lg` 24, `xl` 32 |
| [`radii`][pythonnative.Radii] | `sm` 4, `md` 8, `lg` 16, `full` for pills and circles |
| `dark` | Whether this is the dark theme |

Navigation headers, tab bars, and drawers draw from the same theme.

### Derive styles from the theme

[`use_styles`][pythonnative.use_styles] is a style sheet that can read the theme. Give it a class
that takes a theme and assigns styles to attributes. It builds the styles once per theme instead of
on every render.

```python
import pythonnative as pn


class RowStyles:
    def __init__(self, theme: pn.Theme) -> None:
        self.row = pn.style(
            padding=theme.spacing.md, background_color=theme.colors.surface
        )
        self.sender: pn.Style = {**theme.typography.label, "color": theme.colors.text}
        self.preview: pn.Style = {
            **theme.typography.caption,
            "color": theme.colors.text_secondary,
        }


@pn.component
def MessageRow(sender: str, preview: str) -> pn.Node:
    styles = pn.use_styles(RowStyles)
    return pn.Column(
        pn.Text(sender, style=styles.sender),
        pn.Text(preview, style=styles.preview),
        style=styles.row,
    )
```

### Use your own colors

Copy the built-in themes with `dataclasses.replace`, change what you need, and wrap the app in a
[`ThemeProvider`][pythonnative.ThemeProvider]. It picks `light` or `dark` to match the device.

```python live="styling-brand" height="190" alt="A purple button labeled Subscribe under a purple heading"
from dataclasses import replace

import pythonnative as pn

LIGHT = replace(
    pn.LIGHT_THEME, colors=replace(pn.LIGHT_THEME.colors, primary="#6D28D9")
)
DARK = replace(pn.DARK_THEME, colors=replace(pn.DARK_THEME.colors, primary="#C4B5FD"))


@pn.component
def Offer() -> pn.Node:
    theme = pn.use_theme()
    return pn.Column(
        pn.Text(
            "Go further",
            style=[theme.typography.title, {"color": theme.colors.primary}],
        ),
        pn.Button(
            "Subscribe",
            style=pn.style(
                height=48,
                border_radius=12,
                background_color=theme.colors.primary,
                color=theme.colors.background,
            ),
        ),
        style=pn.style(gap=20, padding=24),
    )


@pn.component
def App() -> pn.Node:
    return pn.ThemeProvider(Offer(), light=LIGHT, dark=DARK)
```

With navigation, put the provider around the [container](navigation.md#theming). Pass the same
theme for both to keep one look all the time.

To add tokens of your own, subclass `Theme` and ask for the subclass by name:

```python
from dataclasses import dataclass

import pythonnative as pn


@dataclass(frozen=True, kw_only=True)
class BrandTheme(pn.Theme):
    accent: pn.Color = "#FF2D55"


LIGHT = BrandTheme(colors=pn.LIGHT_THEME.colors)
DARK = BrandTheme(dark=True, colors=pn.DARK_THEME.colors, accent="#FF6482")


@pn.component
def Badge(count: int) -> pn.Node:
    theme = pn.use_theme(BrandTheme)
    return pn.Text(str(count), style=pn.style(color=theme.accent, bold=True))
```

`use_theme(BrandTheme)` raises a `TypeError` when the provider above it holds some other theme, or
when there's no provider at all.

## Support dark mode

Reading colors from the theme covers most of it. Two more tools handle the rest.

A **dynamic color** is a light and dark pair. It works anywhere a color does, including in a
`StyleSheet`, where there's no theme to read:

```python live="styling-dynamic" height="130" alt="A note on a pale yellow panel that turns dark brown in dark mode"
import pythonnative as pn


class Styles(pn.StyleSheet):
    note = pn.style(
        padding=20,
        border_radius=12,
        background_color={"light": "#FCEFC5", "dark": "#3D3212"},
    )
    text = pn.style(font_size=17, color={"light": "#4A3800", "dark": "#FCEFC5"})


@pn.component
def App() -> pn.Node:
    note = pn.Text("Switch the site to dark mode and back.", style=Styles.text)
    return pn.View(pn.View(note, style=Styles.note), style=pn.style(padding=20))
```

On Android, the pair is resolved when the view is created. If the user switches to dark mode while
the app is open, views already on screen keep their old color. Theme colors change everywhere.

For anything that isn't a color, [`use_color_scheme`][pythonnative.use_color_scheme] returns
`"light"` or `"dark"`:

```python
source = pn.asset("night.png" if pn.use_color_scheme() == "dark" else "day.png")
```

To offer an appearance setting inside the app, call `pn.appearance.set_color_scheme("dark")`, and
pass `None` to follow the system again.

!!! warning "An override changes the theme, not the platform"
    `set_color_scheme` reaches `use_theme`, `use_styles`, and `use_color_scheme`. Dynamic colors and
    colors you never set, such as the default text color, still follow the system. In an app with
    its own appearance setting, take every color from the theme.

## Choose text and background colors { #choose-colors }

Write colors as `"#RRGGBB"`. For transparency, use `"#AARRGGBB"`, with the alpha first:
`"#80000000"` is black at half strength. That's the reverse of CSS, which puts alpha last.
Common color names such as `"white"` and `"transparent"` work too.

`opacity` is different: it fades the whole view, including everything inside it.

## Style text

Text keys go on [`Text`][pythonnative.Text] itself. A `Text` doesn't inherit color or size from the
view around it.

```python live="styling-text" height="330" alt="Text samples: a large bold title, a spaced uppercase label, a paragraph, and one truncated line"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    colors = pn.use_theme().colors
    return pn.Column(
        pn.Text(
            "Field recording",
            style=pn.style(
                font_size=13,
                font_weight="600",
                letter_spacing=1.5,
                text_transform="uppercase",
                color=colors.primary,
            ),
        ),
        pn.Text(
            "Dawn at the marsh",
            style=pn.style(font_size=30, bold=True, color=colors.text),
        ),
        pn.Text(
            "Two herons, a bittern somewhere in the reeds, and a great deal of wind.",
            style=pn.style(font_size=17, line_height=26, color=colors.text),
        ),
        pn.Text(
            "Recorded on the north boardwalk with the small microphone",
            style=pn.style(font_size=15, max_lines=1, color=colors.text_secondary),
        ),
        pn.Text(
            "Archived",
            style=pn.style(text_decoration="line_through", color=colors.text),
        ),
        style=pn.style(gap=12, padding=24),
    )
```

- `line_height` is a distance in points, not a multiple of the font size. For 17-point text, 24 to
  26 is comfortable.
- `max_lines` cuts long text off with an ellipsis. The `ellipsize_mode` argument moves the ellipsis
  to the middle or the start.
- `font_weight` runs from `"100"` to `"900"`, and `bold=True` is a shortcut for `"bold"`. Weights
  the font doesn't have fall back to the closest one it does.
- `font_family` names a font you [ship with the app](assets.md#fonts) or a system font.
- `text_shadow_color`, `text_shadow_offset`, and `text_shadow_radius` keep text readable over
  photos.

Text grows with the size the user has chosen in system settings. Let it, and give it room. For the
rare label that can't, set `allow_font_scaling=False`.

### Mix styles in one paragraph

Put `Text` inside `Text`. The result is one paragraph that wraps as a unit, and each inner piece
overrides only what it sets. A piece can have its own `on_press`, which makes an inline link.

```python live="styling-rich-text" height="150" alt="A sentence with a bold phrase and a blue underlined link"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    colors = pn.use_theme().colors
    opened, set_opened = pn.use_state(False)
    link = pn.style(color=colors.primary, text_decoration="underline")
    return pn.View(
        pn.Text(
            "Your trial ends in ",
            pn.Text("three days", style=pn.style(bold=True)),
            ". After that, the ",
            pn.Text("standard plan", style=link, on_press=lambda: set_opened(True)),
            " applies." if not opened else " costs $5 a month.",
            style=pn.style(font_size=18, line_height=27, color=colors.text),
        ),
        style=pn.style(padding=24),
    )
```

## Draw borders and round corners

`border_width`, `border_color`, and `border_radius` apply to all sides. Each has versions for one
side or corner, such as `border_bottom_width`, `border_left_color`, and `border_top_left_radius`.
`border_style` can be `"solid"`, `"dashed"`, or `"dotted"`.

```python live="styling-borders" height="300" alt="Four boxes: an outlined box, a dashed box, a box with one thick left edge, and a chat bubble"
import pythonnative as pn


@pn.component
def Sample(label: str, style: pn.Style) -> pn.Node:
    base = pn.style(padding=14, background_color="#D9EDF9")
    return pn.View(pn.Text(label, style=pn.style(color="#12202C")), style=[base, style])


@pn.component
def App() -> pn.Node:
    return pn.Column(
        Sample(
            "Outline",
            pn.style(border_width=2, border_color="#0287C3", border_radius=10),
        ),
        Sample(
            "Drop files here",
            pn.style(
                border_width=2,
                border_style="dashed",
                border_color="#0287C3",
                border_radius=10,
            ),
        ),
        Sample("Quotation", pn.style(border_left_width=4, border_left_color="#E5B32A")),
        Sample(
            "See you at eight!",
            pn.style(
                align_self="flex_end",
                border_radius=18,
                border_bottom_right_radius=4,
                background_color="#F6CE53",
            ),
        ),
        style=pn.style(gap=14, padding=20),
    )
```

For a circle or a pill, use a radius of at least half the height; `theme.radii.full` always is.

!!! note "Rounded corners on Android"
    On iOS, a rounded view also clips what's inside it, photos included. On Android, the radius
    shapes the view's own background and border only, so an `Image` keeps square corners and a
    child can cover the parent's rounded ones.

## Cast a shadow

A shadow needs a background color to fall from. Set the `shadow_*` keys and `elevation` together:
iOS and the browser preview draw the first, and Android draws the second.

```python live="styling-shadow" height="200" alt="Two white cards, one with a faint shadow and one with a deep shadow"
import pythonnative as pn


class Styles(pn.StyleSheet):
    card = pn.style(
        flex=1,
        padding=20,
        border_radius=14,
        background_color="#FFFFFF",
        shadow_color="#000000",
    )
    resting = pn.style(
        shadow_opacity=0.12, shadow_radius=4, shadow_offset=(0, 1), elevation=2
    )
    raised = pn.style(
        shadow_opacity=0.25, shadow_radius=14, shadow_offset=(0, 8), elevation=10
    )


@pn.component
def App() -> pn.Node:
    text = pn.style(color="#12202C", font_size=16)
    return pn.Row(
        pn.View(pn.Text("Resting", style=text), style=[Styles.card, Styles.resting]),
        pn.View(pn.Text("Raised", style=text), style=[Styles.card, Styles.raised]),
        style=pn.style(
            flex=1, gap=24, padding=32, background_color="#E8EDF1", align_items="center"
        ),
    )
```

iOS ignores `elevation`. Android works out the position and blur of the shadow from `elevation`
and ignores `shadow_offset`, though from Android 9 it does tint the shadow with `shadow_color` and
`shadow_opacity`. Shadows are hard to see on a dark background, so in dark mode set raised surfaces
apart with a lighter `background_color` or a border.

On iOS a view can't cast a shadow and clip its children at the same time. If a card needs both, put
the shadow on an outer view and `overflow="hidden"` on an inner one.

## Fill with a gradient

[`LinearGradient`][pythonnative.LinearGradient] is a container like `View` whose background is a
gradient. The points say where the first and last colors sit: `(0, 0)` is the top left corner and
`(1, 1)` is the bottom right.

```python live="styling-gradient" height="210" alt="A card with a diagonal gradient from blue to yellow and white text"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    white = pn.style(color="#FFFFFF")
    return pn.View(
        pn.LinearGradient(
            pn.Text("72°", style=[white, pn.style(font_size=48, font_weight="300")]),
            pn.Text("Clear until sunset", style=[white, pn.style(font_size=17)]),
            colors=["#0287C3", "#5B7FD0", "#E58A6B"],
            start_point=(0, 0),
            end_point=(1, 1),
            style=pn.style(
                flex=1, padding=24, border_radius=20, justify_content="flex_end"
            ),
        ),
        style=pn.style(flex=1, padding=20),
    )
```

`locations` moves the color stops, with one number from 0 to 1 for each color.

[`BlurView`][pythonnative.BlurView] is another container. It blurs whatever is behind it, which suits
bars and captions over photos:

```python
pn.BlurView(pn.Text("Now playing"), blur_type="dark", style=pn.style(padding=16))
```

Android has no system blur of this kind, so PythonNative blurs a small snapshot of the content
underneath. It looks right over still content and only approximate over moving content.

## Move, turn, and scale

`transform` changes how a view is drawn without changing the space it takes up, so its neighbors
stay put. It takes a list of operations, applied in order.

```python live="styling-transform" height="220" alt="Three overlapping playing-card shapes fanned out"
import pythonnative as pn

CARDS = [(-14, -44, "#7CC4EC"), (0, 0, "#F6CE53"), (14, 44, "#F2A08B")]


@pn.component
def App() -> pn.Node:
    card = pn.style(
        position="absolute",
        width=92,
        height=130,
        border_radius=12,
        border_width=2,
        border_color="#12202C",
    )
    return pn.View(
        [
            pn.View(
                key=color,
                style=[
                    card,
                    pn.style(
                        background_color=color,
                        transform=[{"translate_x": x}, {"rotate": angle}],
                    ),
                ]
            )
            for angle, x, color in CARDS
        ],
        style=pn.style(flex=1, align_items="center", justify_content="center"),
    )
```

The operations are `translate_x`, `translate_y`, `scale`, `scale_x`, `scale_y`, `rotate`,
`rotate_x`, `rotate_y`, `skew_x`, `skew_y`, and `perspective`. Angles are in degrees, or a string
such as `"0.5rad"`. For a 3D turn, put `perspective` first: `[{"perspective": 800}, {"rotate_y": 40}]`.

Android always scales, then rotates, then moves, whatever order you write. Listing them as
translate, rotate, scale gives the same picture on every platform. Skew needs Android 10 or later.

To animate a transform, use an [animated style](motion.md) rather than state, so the animation
doesn't wait for Python.

## Respond to a press

[`Pressable`][pythonnative.Pressable] fades while it's held down. For different feedback, pass a
function as its `style`. It receives a [`PressState`][pythonnative.PressState] each time the finger
goes down or up.

```python live="styling-press" height="160" alt="A yellow rounded button labeled Hold me"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    return pn.View(
        pn.Pressable(
            lambda state: pn.Text(
                "Let go" if state.pressed else "Hold me",
                style=pn.style(font_size=18, font_weight="600", color="#12202C"),
            ),
            pressed_opacity=1,
            style=lambda state: pn.style(
                align_items="center",
                padding=18,
                border_radius=14,
                background_color="#E5B32A" if state.pressed else "#F6CE53",
                transform=[{"scale": 0.97 if state.pressed else 1}],
            ),
        ),
        style=pn.style(flex=1, justify_content="center", padding=24),
    )
```

For Android's material ripple, add `android_ripple=pn.Ripple(color="#33000000")`. Other platforms
ignore it.

## Control what can be touched { #interaction-surface }

A small icon makes a small target. `hit_slop` enlarges the area that responds without changing how
anything looks. Aim for at least 44 by 44 points:

```python
pn.Pressable(
    pn.Icon("x", size=20),
    on_press=dismiss,
    hit_slop=12,
    accessible=True,
    accessibility_label="Close",
)
```

`pointer_events` decides whether a view takes part in touch at all:

| Value | The view | Its children |
| --- | --- | --- |
| `"auto"` (default) | Responds | Respond |
| `"none"` | Ignores touches | Ignore touches |
| `"box_none"` | Ignores touches | Respond |
| `"box_only"` | Responds | Ignore touches |

Touches that a view ignores go to whatever is behind it. Use `"none"` for decoration drawn over
content, and `"box_none"` for a full-screen overlay that holds a few buttons.

## Next steps

- Arrange what you've styled with [Layout](layout.md).
- Bring your own typefaces, images, and icons with [Images, fonts, and icons](assets.md).
- Animate styles on the UI thread with [Motion](motion.md).
- Look up any key and the values it takes in the [Style reference](../api/style.md).
