# Accessibility and platform code

Make your app work with VoiceOver, TalkBack, large text, and reduced motion, and
write the few lines that have to differ between iOS and Android.

## Name every control

A screen reader reads a button by its title. When a control shows only an icon,
give it an `accessibility_label`:

```python live="accessibility-player" height="260" alt="A purple record above previous, play, and next icon buttons"
from collections.abc import Callable

import pythonnative as pn


@pn.component
def IconButton(icon: pn.IconName, label: str, on_press: Callable[[], None]) -> pn.Node:
    return pn.Pressable(
        pn.Icon(icon, size=28, color="#FFFFFF"),
        on_press=on_press,
        accessible=True,
        accessibility_label=label,
        style=pn.style(padding=14, border_radius=28, background_color="#7C3AED"),
    )


@pn.component
def Player() -> pn.Node:
    playing, set_playing = pn.use_state(False)
    track, set_track = pn.use_state(1)
    text = pn.use_theme().colors.text
    return pn.Column(
        pn.Icon("disc-3", size=88, color="#A78BFA"),
        pn.Text(f"Track {track}", style=pn.style(font_size=20, bold=True, color=text)),
        pn.Row(
            IconButton("skip-back", "Previous track", lambda: set_track(max(1, track - 1))),
            IconButton(
                "pause" if playing else "play",
                "Pause" if playing else "Play",
                lambda: set_playing(not playing),
            ),
            IconButton("skip-forward", "Next track", lambda: set_track(track + 1)),
            style=pn.style(gap=16),
        ),
        style=pn.style(flex=1, align_items="center", justify_content="center", gap=14),
    )
```

Label what the control does, not what it looks like: "Next track" rather than
"Arrow." Leave out the word "button," since the screen reader adds that from the
role. When the action changes, as it does for play and pause, change the label.

A [`Button`][pythonnative.Button] with a title needs none of this. For a
control you build from a [`Pressable`][pythonnative.Pressable] or a
[`View`][pythonnative.View], set both props:

- **`accessible=True`** makes the whole view one stop for the screen reader,
  rather than each piece of text or icon inside it. iOS skips the view without
  it.
- **`accessibility_label`** says what to read there. iOS doesn't build one from
  the text inside.

!!! warning "Use a `Button` for actions that matter on Android"
    TalkBack's double tap and a keyboard's Enter key don't run a `Pressable`'s `on_press` on Android
    yet. A `Button` works with both, so give any important action one.

Add an `accessibility_hint` only when the result of an action isn't obvious from
its label, such as "Opens the camera." iOS reads it after a pause, and Android
adds it to the end of the label.

## Describe a control's state

Color and position don't reach someone who can't see them. Say what a control is
with `accessibility_role` and what state it's in with `accessibility_state`:

```python live="accessibility-plan" height="250" alt="Two plan cards, Monthly and Yearly, with Yearly outlined and checked"
import pythonnative as pn

PLANS = {"Monthly": "$4 a month", "Yearly": "$36 a year"}


@pn.component
def Plans() -> pn.Node:
    chosen, set_chosen = pn.use_state("Yearly")
    colors = pn.use_theme().colors

    def plan(name: str) -> pn.Node:
        selected = name == chosen
        card = pn.style(
            flex_direction="row",
            align_items="center",
            justify_content="space_between",
            padding=18,
            border_radius=16,
            border_width=2,
            border_color=colors.primary if selected else colors.border,
        )
        title = pn.style(font_size=18, bold=True, color=colors.text)
        return pn.Pressable(
            pn.Column(
                pn.Text(name, style=title),
                pn.Text(PLANS[name], style=pn.style(color=colors.text_secondary)),
                style=pn.style(gap=2),
            ),
            pn.Icon("circle-check" if selected else "circle", color=colors.primary),
            on_press=lambda: set_chosen(name),
            accessible=True,
            accessibility_label=f"{name}, {PLANS[name]}",
            accessibility_role="button",
            accessibility_state={"selected": selected},
            style=card,
        )

    return pn.Column(*[plan(name) for name in PLANS], style=pn.style(padding=24, gap=12))
```

Roles that iOS and Android both understand include `button`, `link`, `image`,
`search`, `checkbox`, and `adjustable`. Mark titles with `header`, which lets
people jump between them. Only VoiceOver does that so far. Built-in controls such
as `Button` and `Checkbox` already have their roles.

An [`AccessibilityState`][pythonnative.AccessibilityState] can hold `disabled`,
`selected`, `checked`, `busy`, and `expanded`. `Pressable(disabled=True)` sets
`disabled` for you, as long as you don't pass a state of your own.

## Offer another way to do a gesture { #custom-actions }

A star rating that you drag across, or a row that you swipe, needs a version
that works without the gesture. Give the control a value and a list of actions:

```python live="accessibility-rating" height="180" alt="Five stars with three filled in yellow and the text 3 of 5"
import pythonnative as pn
from pythonnative import gestures

STAR = 52


@pn.component
def Rating() -> pn.Node:
    stars, set_stars = pn.use_state(3)
    text = pn.use_theme().colors.text

    def pick(event: gestures.GestureEvent) -> None:
        set_stars(max(1, min(5, int(event.x // STAR) + 1)))

    def adjust(action: str) -> None:
        step = 1 if action == "more" else -1
        set_stars(max(1, min(5, stars + step)))

    return pn.Column(
        pn.Row(
            *[
                pn.View(
                    pn.Icon(
                        "star",
                        size=40,
                        color="#EAB308",
                        fill="#EAB308" if index < stars else "none",
                    ),
                    style=pn.style(width=STAR, align_items="center"),
                )
                for index in range(5)
            ],
            gestures=[gestures.Pan(on_change=pick), gestures.Tap(on_tap=pick)],
            accessible=True,
            accessibility_label="Rating",
            accessibility_value=f"{stars} of 5 stars",
            accessibility_actions=[
                {"name": "more", "label": "One star more"},
                {"name": "less", "label": "One star less"},
            ],
            on_accessibility_action=adjust,
        ),
        pn.Text(f"{stars} of 5", style=pn.style(font_size=17, color=text)),
        style=pn.style(flex=1, align_items="center", justify_content="center", gap=12),
    )
```

VoiceOver and TalkBack list the actions by their `label` and call
`on_accessibility_action` with the `name`. The browser preview doesn't offer
them, so test these on a device.

For a quantity, pass numbers instead of a string:
`accessibility_value={"min": 0, "max": 100, "now": 40}`. iOS reads that as a
percentage.

## Announce what changed

Someone using a screen reader hears only what they're touching. When something
changes elsewhere on the screen, announce it:

```python
def save_note() -> None:
    save(note)
    pn.AccessibilityInfo.announce("Note saved")
```

[`announce`][pythonnative.AccessibilityInfo] speaks a message once, and does
nothing when no screen reader is on.

For text that updates in place, such as a counter or a status line, mark the
[`Text`][pythonnative.Text] as a live region. Its new content is announced
whenever it changes:

```python
pn.Text(f"{unread} unread messages", accessibility_live_region="polite")
```

`"polite"` is right for most updates. Keep `"assertive"`, which interrupts, for
problems someone needs to know about right away.

On iOS, only `Text` can be a live region, and `"polite"` moves VoiceOver to the
text. Call `announce` instead when people should stay where they are.

### Move the focus

After a screen changes a lot at once, put the screen reader where reading should
continue. Take a `ref` to the element and pass it along:

```python
heading = pn.use_ref()


def show_results() -> None:
    pn.AccessibilityInfo.set_accessibility_focus(heading)


pn.Text("Results", ref=heading, accessibility_role="header")
```

## Hide decoration

A background pattern or an icon beside a text label is noise when it's read
aloud. Hide a view and everything in it with `important_for_accessibility`:

```python
pn.View(confetti, important_for_accessibility="no_hide_descendants")
```

## Let text grow

Text follows the size someone picks in the system settings, on both platforms. A
layout that looks right at the default size can overflow at the largest one, so:

- Let rows wrap, or give text `flex=1` so it can take a second line.
- Set `min_height` instead of `height` on anything that contains text.
- Try the largest size on a device before you ship.

`pn.use_window_dimensions().font_scale` is the current multiplier, for the rare
layout that has to change at large sizes. `allow_font_scaling=False` keeps a
`Text` at a fixed size. Save it for text that's really a picture, such as a
letter in a logo.

## Respect accessibility settings { #accessibility-settings-accessibilityinfo }

[`use_reduce_motion`][pythonnative.use_reduce_motion] and
[`use_screen_reader_enabled`][pythonnative.use_screen_reader_enabled] render the
component again when someone changes the setting:

```python
@pn.component
def SalesChart(points: list[float]) -> pn.Node:
    if pn.use_screen_reader_enabled():
        return SalesTable(points)
    return SalesDrawing(points)
```

Animations made with [Motion](motion.md#respect-reduced-motion) already follow
the Reduce Motion setting. Use the hook when you want to show something else
entirely.

Outside a component, [`AccessibilityInfo`][pythonnative.AccessibilityInfo]
answers the same questions with `is_reduce_motion_enabled()` and
`is_screen_reader_enabled()`, and `add_listener` reports changes. The browser
preview can't detect a screen reader, so it always reports `False` for that one.

## Test accessibility

Find controls the way a screen reader does, by role and label. A test written
like this fails when a label goes missing:

```python
import pythonnative as pn
from pythonnative.testing import render


@pn.component
def MuteButton() -> pn.Node:
    muted, set_muted = pn.use_state(False)
    return pn.Pressable(
        pn.Icon("volume-x" if muted else "volume-2"),
        on_press=lambda: set_muted(not muted),
        accessible=True,
        accessibility_label="Unmute" if muted else "Mute",
    )


def test_the_label_follows_the_state() -> None:
    screen = render(MuteButton())
    screen.press(screen.get_by_role("button", name="Mute"))
    assert screen.get_by_role("button", name="Unmute")
```

Then turn on VoiceOver or TalkBack on a real device and use the app with your
eyes closed. Tests can't tell you whether the order makes sense or the labels
are any help.

For tools that drive the installed app, such as Maestro or Appium, set
`test_id`. It isn't read aloud, and it doesn't change when your text does.

## Write platform-specific code

Most code is the same everywhere. For the parts that aren't,
[`Platform.select`][pythonnative.platform.Platform.select] picks a value:

```python
import pythonnative as pn

SHARE_ICON = pn.Platform.select({"ios": "share", "default": "share-2"})

HINT = "Swipe from the left edge" if pn.Platform.is_ios else "Use the back gesture"
```

`select` looks for the current platform's name, then `"native"`, which matches
iOS and Android but not the browser preview, and then `"default"`.

| `Platform.OS` | Shorthand | When |
| --- | --- | --- |
| `"ios"` | `Platform.is_ios` | On an iPhone, an iPad, or the iOS simulator |
| `"android"` | `Platform.is_android` | On an Android device or emulator |
| `"web"` | `Platform.is_web` | In the browser preview |
| `"test"` | `Platform.is_test` | In headless tests |

To ask whether a feature exists rather than where you are, use
[`Platform.supports`][pythonnative.platform.Platform.supports]. It takes the name of a
component or native service, and optionally one of its props or methods:

```python
if pn.Platform.supports("Haptics"):
    pn.Haptics.impact()
```

### Set the status bar

Render a [`StatusBar`][pythonnative.StatusBar] anywhere on a screen. It draws
nothing itself:

```python
pn.StatusBar(bar_style="light", background_color="#1E1B4B")
```

`bar_style="light"` gives light text and icons, for a dark background.
`background_color` and `translucent` apply only on Android, since iOS always
draws your content behind the bar.

### Follow the language

[`use_locales`][pythonnative.use_locales] returns the user's languages in order
of preference:

```python
import pythonnative as pn


@pn.component
def Greeting() -> pn.Node:
    locale = pn.use_locales()[0]
    return pn.Text("Hola" if locale.language_code == "es" else "Hello")
```

`locale.is_rtl` is true for languages written right to left.
[`Localization.get_timezone()`][pythonnative.Localization] returns the time zone
by its IANA name, such as `"America/New_York"`.

## Next steps

- [Testing](testing.md): find controls by role and label throughout your tests.
- [Motion](motion.md#respect-reduced-motion): see what happens to animations
  when someone reduces motion.
- [Layout](layout.md): keep clear of notches and system bars, and adapt to the
  size of the screen.
- [Native modules](native-modules.md): call the device features that differ
  between platforms.
