# Images, fonts, and icons

Put the files your app ships with in `app/assets/`, and refer to them by their path in that folder.
Images, fonts, SVGs, and data files all work this way on iOS, on Android, and in the browser
preview, with nothing to register.

```python
import pythonnative as pn

pn.Image(pn.asset("images/logo.png"), style=pn.style(width=120, height=40))
```

Icons don't need files at all. More than a thousand come with PythonNative, and you can draw your
own shapes:

```python live="assets-icons" height="130" alt="Six icons: a house, a magnifying glass, a filled red heart, a bell, a map pin, and a gear"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    return pn.Row(
        pn.Icon("house"),
        pn.Icon("search", stroke_width=1.5),
        pn.Icon("heart", color="#D92D20", fill="#D92D20"),
        pn.Icon("bell", color="#E5B32A"),
        pn.Icon("map-pin", color="#0287C3", size=32),
        pn.Icon("settings", size=32),
        style=pn.style(flex=1, gap=18, align_items="center", justify_content="center"),
    )
```

## Show an image

[`Image`][pythonnative.Image] takes a bundled asset, a URL, or a `data:` URI. Give it a size, or a
width and an `aspect_ratio`, so the layout doesn't jump when a download finishes.

```python
pn.Image(
    "https://example.com/harbor.jpg",
    scale_type="cover",
    default_source=pn.asset("images/placeholder.png"),
    accessibility_label="Boats in the harbor at dawn",
    style=pn.style(width="100%", aspect_ratio=16 / 9),
)
```

`default_source` is a bundled image to show during the download, and it stays if the download fails.
`placeholder_color` does the same with a plain color. `on_error` tells you what went wrong. Downloads
are kept in memory and on disk, so an image that has been shown before appears at once.

`scale_type` decides what happens when the image and its frame have different shapes:

```python live="assets-scale-types" height="400" alt="The same landscape picture in four square frames: cover, contain, stretch, and center"
import pythonnative as pn
from pythonnative.style import ScaleType

PICTURE = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAHgAAAA8AgMAAADQw5Y7AAAADFBMVEX2zlOb06h8xOwCh8MCREKDAAAA"
    "10lEQVR42u2UPQ7CMAyFny0PFZOPwMgxcgmYOUqOwtwDIUZOgZgqlqrEsWsBI1ApaqRPfu85fzQi+xg/"
    "hqdDii84JniquCX4DqD2uKTRSJfpdR4tFkmrlZZpnf3fWJbiszWYAE2wAJJgBaiNNlhcgoXh1vppvp0H"
    "t9befKXvwW2JLg4AuGJjq4vZtB1OBlOjAYBH6y3m56KpEXG4hCeG0VXpJ9dAgCgb95oU4hKfZnY1GmAB"
    "QnN2JRTgsnKVXurbCKrDJo44bJpppWgPAPZhPdcO/5/cr8EPSaoVMBHpatIAAAAASUVORK5CYII="
)


@pn.component
def Sample(scale: ScaleType) -> pn.Node:
    colors = pn.use_theme().colors
    frame = pn.style(width=132, height=132, background_color=colors.border)
    return pn.Column(
        pn.Image(PICTURE, scale_type=scale, style=frame),
        pn.Text(scale, style=pn.style(color=colors.text_secondary)),
        style=pn.style(gap=6),
    )


@pn.component
def App() -> pn.Node:
    return pn.Row(
        Sample("cover"),
        Sample("contain"),
        Sample("stretch"),
        Sample("center"),
        style=pn.style(flex_wrap="wrap", gap=16, padding=20),
    )
```

`"cover"` fills the frame and crops the overflow, which suits photos. `"contain"`, the default, shows the
whole image. `"stretch"` distorts it to fit, and `"center"` keeps its own size.

To put content on top of an image, use [`ImageBackground`][pythonnative.ImageBackground], which puts
its children on top of the picture. To align them, wrap them in a `Column` with `flex=1`. `tint_color` recolors a single-color image, and `blur_radius` blurs
it.

!!! note "Round images on Android"
    A `border_radius` rounds an image on iOS but
    [not on Android](styling.md). Export avatars with transparent corners if they have to be round
    on both.

### Serve sharp images on every screen

Phones pack two or three pixels into each point. Add denser versions of an image next to the
original, and PythonNative picks the right one:

```text
app/assets/images/
├── logo.png        120 x 40 pixels
├── logo@2x.png     240 x 80 pixels
└── logo@3x.png     360 x 120 pixels
```

Your code still says `logo.png`, and the layout treats the image as 120 by 40 points whichever file
is used. If a density is missing, a denser file is scaled down.

### Load images ahead of time

[`Images`][pythonnative.Images] works with images that aren't on screen yet:

```python
await pn.Images.prefetch("https://example.com/next-photo.jpg")
size = await pn.Images.get_size(pn.asset("images/map.png"))
pn.Images.clear_cache()
```

Prefetching the next photo in a gallery makes it appear without a wait. `get_size` returns the width
and height, for when you need the proportions before you lay the image out.

## Use your own fonts { #fonts }

Drop `.ttf` or `.otf` files into `app/assets/`, then use the font's family name:

```text
app/assets/fonts/
├── Inter-Regular.ttf
├── Inter-Bold.ttf
└── Inter-Italic.ttf
```

```python
heading = pn.style(font_family="Inter", font_weight="700", font_size=28)
```

The family name comes from inside the file, and it isn't always the file's name. If a font doesn't
seem to load, list the names PythonNative found:

```python
from pythonnative.assets import font_faces

for face in font_faces():
    print(face)
```

Each weight and each italic is a separate file. Text uses the closest one you've bundled, so with
only the files above, `font_weight="600"` gives you the bold one. A family you haven't bundled is
looked up among the system's fonts.

`Text` has no app-wide default font. Put yours in the [theme's](styling.md#themes) typography styles,
and use those for your text.

## Add icons

[`Icon`][pythonnative.Icon] draws an icon from the [Lucide](https://lucide.dev/icons) set by name.
Your editor completes the names, and a type checker catches one that doesn't exist. Icons are
vectors, so they're sharp at any size and identical on every platform.

```python
pn.Icon("bell")
pn.Icon("bell", size=20, color=theme.colors.primary)
pn.Icon("star", color="#E5B32A", fill="#E5B32A")
```

An icon is 24 points in the default text color unless you say otherwise. `fill` colors the inside,
and `stroke_width` makes the lines heavier or lighter.

An icon that does something needs a [`Pressable`][pythonnative.Pressable] around it and a label for
screen readers:

```python live="assets-icon-button" height="150" alt="A bookmark icon in a circle that fills in when you press it"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    saved, set_saved = pn.use_state(False)
    blue = "#04699A"
    return pn.View(
        pn.Pressable(
            pn.Icon("bookmark", size=28, color=blue, fill=blue if saved else None),
            on_press=lambda: set_saved(not saved),
            accessible=True,
            accessibility_label="Remove bookmark" if saved else "Add bookmark",
            style=pn.style(padding=18, border_radius=32, background_color="#D9EDF9"),
        ),
        style=pn.style(flex=1, align_items="center", justify_content="center"),
    )
```

[Tabs](navigation.md#add-tabs) take the same names in `tab_bar_icon`. They also accept an image
from `pn.asset`, and only use its shape: the tab bar supplies the color.

## Draw with SVG

For a logo, load the `.svg` file:

```python
from pythonnative import svg

logo = svg.load(pn.asset("images/logo.svg"), style=pn.style(width=96, height=96))
```

The loader reads shapes, groups, colors, strokes, and transforms, which covers most icons and simple
illustrations. It skips text, gradients, filters, `<use>`, and CSS classes. Before exporting, convert
text to outlines and set plain fill colors, or use a PNG for artwork that needs the rest.

For a drawing that depends on data, build it from shapes. [`Svg`][pythonnative.Svg] scales the
coordinates in `view_box` to whatever size the view has:

```python live="assets-svg-ring" height="250" alt="A progress ring at 65 percent with plus and minus buttons"
import math

import pythonnative as pn
from pythonnative import svg

LENGTH = 2 * math.pi * 40


@pn.component
def App() -> pn.Node:
    percent, set_percent = pn.use_state(65)
    colors = pn.use_theme().colors
    text = pn.style(font_size=30, bold=True, color=colors.text)
    ring = pn.Svg(
        svg.Circle(
            cx=50, cy=50, r=40, stroke=colors.border, stroke_width=10, fill="none"
        ),
        svg.Circle(
            cx=50,
            cy=50,
            r=40,
            stroke="#E5B32A",
            stroke_width=10,
            stroke_dasharray=[LENGTH * percent / 100, LENGTH],
            fill="none",
            transform="rotate(-90 50 50)",
        ),
        view_box="0 0 100 100",
        style=pn.ABSOLUTE_FILL,
    )
    return pn.Column(
        pn.View(
            ring,
            pn.Text(f"{percent}%", style=text),
            style=pn.style(
                width=150, height=150, align_items="center", justify_content="center"
            ),
        ),
        pn.Row(
            pn.Button("Less", on_press=lambda: set_percent(max(0, percent - 10))),
            pn.Button("More", on_press=lambda: set_percent(min(100, percent + 10))),
            style=pn.style(gap=12),
        ),
        style=pn.style(align_items="center", gap=12, padding=20),
    )
```

The other shapes are `Path`, `Ellipse`, `Rect`, `Line`, `Polyline`, `Polygon`, and `G`, which applies
its colors and transform to everything inside it. The
[graphics reference](../api/graphics.md#svg-shapes-and-parsing) lists their arguments.

## Read data files

An asset can be any file. Read one from Python:

```python
import json

import pythonnative as pn

CITIES = json.loads(pn.asset("data/cities.json").read_text())
```

Read it once, at the top of a module or in [`use_memo`][pythonnative.use_memo], not on every render.
`read_bytes()` returns the raw contents, and `exists()` tells you whether the file is there. Assets
are read-only: to keep something the user creates, use [storage](../api/storage.md).

## When an asset doesn't show up

- **It works in the preview but not on a phone.** Check the capitals. `Logo.png` and `logo.png` are
  the same file on most Macs and two different files on a device.
- **A path is wrong.** Paths start inside `app/assets/`, with no leading slash and no `..`.
- **A new file isn't there.** While `pn start` is running, new and changed assets are sent to the
  app as you save. Otherwise, build and run it again.

## Next steps

- Round off, tint, and layer images with [Styling](styling.md).
- Let people take or pick a photo with the [camera and photo library](capabilities/camera.md).
- Set the app icon and launch screen in [Configuration](configuration.md).
- Fly an image from one screen to the next with
  [shared-element transitions](motion.md#shared-element-transitions).
