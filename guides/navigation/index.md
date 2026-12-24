# Navigation

An app moves between screens in one of three ways: a stack you go deeper into and back out of, tabs
along the bottom, or a drawer that slides in from the side. In PythonNative, a screen is a
component and its parameters are what you pass to it, so opening one looks like calling it:

```python
nav.push(TrailScreen(id=42))
```

Stacks and tabs use the platform's own navigation on a device: `UINavigationController` and
`UITabBar` on iOS, fragments and a Material bottom bar on Android. You get the system transitions,
the swipe back on iOS, and the back gesture on Android without drawing any of it.

## Push a screen onto a stack { #a-complete-example }

Three pieces make a working app: the screens, a navigator that lists them, and a
[`NavigationContainer`][pythonnative.NavigationContainer] that renders the navigator.

```python live="navigation-stack" height="300" alt="A list of three trails under a Trails header"
import pythonnative as pn

TRAILS = {"Eagle Rock": 6.2, "Lost Lake": 11.5, "Fern Hollow": 3.8}


@pn.component
def TrailRow(name: str) -> pn.Node:
    nav = pn.use_navigation()
    colors = pn.use_theme().colors
    return pn.Pressable(
        pn.Text(name, style=pn.style(font_size=17, color=colors.text)),
        on_press=lambda: nav.push(TrailScreen(name=name)),
        style=pn.style(padding=18, border_radius=12, background_color=colors.surface),
    )


@pn.component
def TrailList() -> pn.Node:
    return pn.Column(
        [TrailRow(name).with_key(name) for name in TRAILS],
        style=pn.style(gap=10, padding=16),
    )


@pn.component
def TrailScreen(name: str) -> pn.Node:
    pn.use_screen_options(title=name)
    text = pn.style(font_size=22, color=pn.use_theme().colors.text)
    return pn.Column(
        pn.Text(f"{TRAILS[name]} km round trip", style=text),
        style=pn.style(padding=16),
    )


Root = pn.StackNavigator(
    pn.Screen(TrailList, title="Trails"),
    TrailScreen,
)


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
```

Tap a trail, then go back. The list was there all along: a stack keeps the screens underneath
mounted, so scroll positions and half-typed text survive the trip.

Define navigators once at the top level of a module, below the screens they list. The first screen
is the one the app opens on, unless you pass `initial=`.

## Move between screens

[`use_navigation`][pythonnative.use_navigation] returns the handle for the current screen.

| Call | What it does |
| --- | --- |
| `nav.push(TrailScreen(id=42))` | Opens a new screen on top |
| `nav.navigate(TrailScreen(id=42))` | Goes back to that screen if it's in the history, or opens it |
| `nav.go_back()` | Closes this screen |
| `nav.pop(2)` | Closes two screens |
| `nav.pop_to(HomeScreen)` | Closes screens until it reaches that one |
| `nav.pop_to_top()` | Returns to the first screen |
| `nav.replace(HomeScreen())` | Swaps this screen for another, with no way back to it |
| `nav.reset(HomeScreen())` | Throws the history away and starts over |

Use `push` to go deeper, for example from one profile to another. Use `navigate` for destinations
there should only be one of, such as Settings. After signing in, `reset` keeps the back gesture from
returning to the sign-in form.

You can name any screen in the app, wherever it lives. The handle looks in its own navigator, then
in the navigators inside it, then outward. A target that isn't listed anywhere raises a
`ValueError`.

## Pass data to a screen

A screen's parameters are its component's parameters. Defaults make them optional, and a type
checker catches a missing or misspelled one where you navigate:

```python
@pn.component
def TrailScreen(id: int, section: str = "overview") -> pn.Node: ...


nav.push(TrailScreen(id=42))
nav.push(TrailScreen(id=42, section="reviews"))
```

Pass an ID and look the record up on the screen instead of passing the record itself. Parameters
are saved as JSON along with the navigation state, so stick to strings, numbers, booleans, `None`,
lists, and dictionaries. An ID also can't go stale the way a copied record does.

`nav.set_params(section="reviews")` changes the current screen's own parameters and renders it
again.

## Get a result back

A screen that picks something returns to the one that asked for it with `pop_to`, passing the
choice as a parameter. The other parameters of that screen, and all of its state, stay as they
were.

```python live="navigation-result" height="260" alt="An event form with a Choose a color button and a colored circle"
from functools import partial

import pythonnative as pn

COLORS = {"Coral": "#F2A08B", "Sky": "#7CC4EC", "Mint": "#9BD3A8"}


@pn.component
def EventScreen(color: str | None = None) -> pn.Node:
    nav = pn.use_navigation()
    theme = pn.use_theme()
    swatch = COLORS[color] if color else theme.colors.border
    return pn.Column(
        pn.TextInput(placeholder="Event name"),
        pn.Row(
            pn.View(
                style=pn.style(
                    width=32, height=32, border_radius=16, background_color=swatch
                )
            ),
            pn.Text(
                color or "No color", style=pn.style(flex=1, color=theme.colors.text)
            ),
            pn.Button("Choose", on_press=lambda: nav.push(ColorScreen())),
            style=pn.style(gap=12, align_items="center"),
        ),
        style=pn.style(gap=20, padding=20),
    )


@pn.component
def ColorScreen() -> pn.Node:
    nav = pn.use_navigation()

    def choose(name: str) -> None:
        nav.pop_to(EventScreen(color=name))

    return pn.Column(
        [pn.Button(name, key=name, on_press=partial(choose, name)) for name in COLORS],
        style=pn.style(gap=12, padding=20),
    )


Root = pn.StackNavigator(
    pn.Screen(EventScreen, title="New event"),
    pn.Screen(ColorScreen, title="Color"),
)


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
```

Type a name before you choose a color, and it's still there when you return.

!!! note "Going back to a default"
    A value that equals the parameter's default counts as not passed, so
    `nav.pop_to(EventScreen(color=None))` leaves the old color in place. If people can go back to
    the default choice, keep the choice in [shared state](state.md) instead.

## Set the title and header buttons

What the header shows, how a screen appears, and what its tab looks like are all
[`ScreenOptions`][pythonnative.ScreenOptions]. Set the ones that never change where you list the
screen:

```python
Root = pn.StackNavigator(
    pn.Screen(HomeScreen, title="Home", header_large_title=True),
    pn.Screen(TrailScreen),
    pn.Group(
        pn.Screen(FilterScreen, title="Filters"),
        pn.Screen(ComposeScreen, title="New post"),
        presentation="modal",
    ),
    screen_options=pn.ScreenOptions(header_back_title="Back"),
)
```

`screen_options` applies to every screen in the navigator, and a [`Group`][pythonnative.Group]
applies its options to the screens inside it. The more specific one wins.

For options that depend on data, call [`use_screen_options`][pythonnative.use_screen_options] in the
screen. `header_left` and `header_right` take an element, and its handlers can use the screen's
state:

```python live="navigation-header" height="230" alt="A note screen whose header shows a word count and a Clear button"
import pythonnative as pn


@pn.component
def NoteScreen() -> pn.Node:
    text, set_text = pn.use_state("Buy oat milk and stamps")
    words = len(text.split())
    pn.use_screen_options(
        title=f"{words} words" if words else "New note",
        header_right=pn.Button(
            "Clear", on_press=lambda: set_text(""), disabled=not text
        ),
    )
    return pn.Column(
        pn.TextInput(
            value=text,
            on_change=set_text,
            multiline=True,
            placeholder="Write something",
            style=pn.style(height=120),
        ),
        style=pn.style(padding=16),
    )


Root = pn.StackNavigator(NoteScreen)


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
```

An option stays set until you change it. To take a header button away again, pass
`header_right=None` instead of leaving the argument out.

Some header options belong to one platform. `header_back_title` labels the back button on iOS, and
Android shows a plain arrow. `gesture_enabled=False` turns off the swipe back on iOS, and
dragging down to close a sheet. Android's system back always works. To hide the header altogether, set `header_shown=False`, and give the
screen a [safe area](layout.md#stay-clear-of-notches-and-system-bars) of its own.

## Add tabs

A [`TabNavigator`][pythonnative.TabNavigator] switches between top-level areas of an app. To let
people go deeper within a tab, make the tab a stack: a navigator can be listed anywhere a screen
can.

```python live="navigation-tabs" height="400" alt="A Discover screen above a tab bar with Discover and Saved tabs, the second with a badge"
import pythonnative as pn


@pn.component
def Discover() -> pn.Node:
    nav = pn.use_navigation()
    return pn.Column(
        pn.Button("Open Lost Lake", on_press=lambda: nav.push(Trail(name="Lost Lake"))),
        style=pn.style(padding=20),
    )


@pn.component
def Trail(name: str) -> pn.Node:
    nav = pn.use_navigation()
    pn.use_screen_options(title=name)
    return pn.Column(
        pn.Button("Go to Saved", on_press=lambda: nav.navigate(Saved())),
        style=pn.style(padding=20),
    )


@pn.component
def Saved() -> pn.Node:
    color = pn.use_theme().colors.text
    return pn.SafeAreaView(
        pn.Text("Three saved trails", style=pn.style(font_size=20, color=color)),
        edges=("top",),
        style=pn.style(padding=20),
    )


DiscoverStack = pn.StackNavigator(
    pn.Screen(Discover, title="Discover"), Trail, name="DiscoverStack"
)

Root = pn.TabNavigator(
    pn.Screen(DiscoverStack, tab_bar_label="Discover", tab_bar_icon="compass"),
    pn.Screen(Saved, tab_bar_label="Saved", tab_bar_icon="bookmark", tab_bar_badge=3),
)


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
```

- **Tabs remember.** Open a trail, switch to Saved, and come back: the trail is still open. A tab
  is created the first time it's shown and stays mounted after that. Set `lazy=False` to create it
  up front, or `unmount_on_blur=True` to throw it away on leaving.
- **Every tab must work without arguments,** because its button can't supply any. Give a tab
  screen's parameters defaults. The navigator raises a `TypeError` at startup if one is missing.
  The `initial` tab is the exception, since you can write `initial=Profile(user="ada")`.
- **Icons** are names from the [icon set](assets.md#add-icons), or an image from
  [`pn.asset`][pythonnative.asset].
- **Badges** take a number or a short text. Android shows text as a plain dot.
- **A tab has no header of its own.** Put a stack in the tab for one, as `Discover` does.
- **Nested navigators need a name** for saved state and error messages, which is what `name=` is
  for.

### Hide the tabs on a detail screen

The simplest way is to put the tabs inside a stack. Screens listed in the outer stack then cover
the tab bar, and any tab can push them:

```python
Tabs = pn.TabNavigator(
    pn.Screen(FeedScreen, title="Feed", tab_bar_icon="house"),
    pn.Screen(ProfileScreen, title="Me", tab_bar_icon="user"),
    name="Tabs",
)

Root = pn.StackNavigator(
    pn.Screen(Tabs, header_shown=False),
    pn.Screen(PhotoScreen),
)
```

Going back from the first screen of an inner stack closes the outer screen that holds it.

## Add a drawer { #drawer }

A [`DrawerNavigator`][pythonnative.DrawerNavigator] works like tabs with the list in a panel. Swipe
from the left edge to pull it out, and swipe it away or tap beside it to close it.

```python live="navigation-drawer" height="320" alt="A Notes screen with a menu button in the corner"
import pythonnative as pn
from pythonnative.navigation import DrawerNavigation


@pn.component
def Page(title: str) -> pn.Node:
    nav = pn.use_navigation()
    assert isinstance(nav, DrawerNavigation)
    color = pn.use_theme().colors.text
    return pn.SafeAreaView(
        pn.Pressable(
            pn.Icon("menu", color=color),
            on_press=nav.open_drawer,
            hit_slop=12,
            accessible=True,
            accessibility_label="Open menu",
            style=pn.style(align_self="flex_start"),
        ),
        pn.Text(title, style=pn.style(font_size=28, bold=True, color=color)),
        style=pn.style(flex=1, gap=16, padding=20),
    )


@pn.component
def Notes() -> pn.Node:
    return Page("Notes")


@pn.component
def Archive() -> pn.Node:
    return Page("Archive")


Root = pn.DrawerNavigator(
    pn.Screen(Notes, title="Notes"),
    pn.Screen(Archive, title="Archive"),
    drawer_width=240,
)


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
```

`use_navigation` can't know which kind of navigator a screen will end up in, so the `assert` tells
your type checker that `open_drawer` exists here. `drawer_type="slide"` pushes the screen aside
instead of covering it. Like tabs, drawer screens must work without arguments.

## Present a modal

A modal screen slides up over the current one for a short, self-contained task such as writing a
message. It's an ordinary screen with a `presentation`:

```python
pn.Screen(ComposeScreen, title="New message", presentation="modal")
```

| `presentation` | iOS | Android |
| --- | --- | --- |
| `"card"` (default) | Pushes from the right | Pushes from the right |
| `"modal"` | A sheet that pulls down to close | Full screen, from the bottom |
| `"full_screen_modal"` | Full screen, from the bottom | Full screen, from the bottom |
| `"form_sheet"` | A smaller centered sheet on iPad | Full screen, from the bottom |
| `"transparent_modal"` | Over the current screen, which shows through | Full screen, from the bottom |

Always put a way out in the header, such as a Cancel button that calls `nav.go_back()`, since not
every presentation can be swiped away.

`animation` overrides the transition: `"none"`, `"fade"`, `"slide_from_right"`, or
`"slide_from_bottom"`. To carry a photo or a title from one screen to the next, see
[shared-element transitions](motion.md#shared-element-transitions).

For something that belongs to a single screen, such as a menu or a confirmation, a
[`Modal`][pythonnative.Modal] or [`BottomSheet`][pythonnative.BottomSheet] component is less work
than a screen: you show it from state, and it isn't part of the history.

## Handle back

### Ask before discarding changes

Listen for `"before_remove"` to stop a screen from closing. It fires for the header's
back button, Android's back gesture, dragging down an iOS sheet, and your own calls to `go_back` or
`reset`. The iOS swipe back is off while the listener is there.

```python live="navigation-guard" height="280" alt="A note screen with an Edit note button"
from collections.abc import Callable

import pythonnative as pn
from pythonnative.navigation import NavigationEvent


@pn.component
def NoteScreen() -> pn.Node:
    nav = pn.use_navigation()
    return pn.Column(
        pn.Button("Edit note", on_press=lambda: nav.push(EditScreen())),
        style=pn.style(padding=20),
    )


@pn.component
def EditScreen() -> pn.Node:
    nav = pn.use_navigation()
    text, set_text = pn.use_state("")
    discard = pn.use_ref(False)

    def guard() -> Callable[[], None]:
        async def ask() -> None:
            if await pn.Alert.confirm("Discard changes?", confirm_label="Discard"):
                discard.current = True
                nav.go_back()

        def on_before_remove(event: NavigationEvent) -> None:
            if text and not discard.current:
                event.prevent_default()
                pn.run_async(ask())

        return nav.add_listener("before_remove", on_before_remove)

    pn.use_effect(guard, [nav, text])
    return pn.Column(
        pn.TextInput(value=text, on_change=set_text, placeholder="Write something"),
        style=pn.style(padding=20),
    )


Root = pn.StackNavigator(
    pn.Screen(NoteScreen, title="Note"),
    pn.Screen(EditScreen, title="Edit"),
)


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
```

### Use Android's back gesture inside a screen

On Android, people expect back to close whatever opened last, including things you drew yourself.
[`use_back_handler`][pythonnative.use_back_handler] runs your function first. Return `True` if you
handled it:

```python
def close_search() -> bool:
    if not searching:
        return False
    set_searching(False)
    return True


pn.use_back_handler(close_search)
```

iOS has no system back action, so the function never runs there. In the browser preview, press
Escape. You don't need it for an open drawer, which closes by itself, or for a `Modal`, which calls its
`on_request_close`.

## Run code when a screen appears

Screens in other tabs and underneath the top of a stack stay mounted, so an effect with no
dependencies runs once, not on every visit. [`use_focus_effect`][pythonnative.use_focus_effect] runs
each time the screen comes into view and cleans up when it leaves:

```python
from collections.abc import Callable


@pn.component
def CaptureScreen(camera: Camera) -> pn.Node:
    def start() -> Callable[[], None]:
        camera.start()
        return camera.stop

    pn.use_focus_effect(start, [camera])
    return pn.Text("Point at a leaf")
```

[`use_is_focused`][pythonnative.use_is_focused] gives you the same fact as a boolean.

## Open screens from links { #deep-links }

Give a screen a `path`, and tell the container which URLs belong to the app:

```python
@pn.component
def TrailScreen(id: int, section: str = "overview") -> pn.Node: ...


Root = pn.StackNavigator(
    pn.Screen(HomeScreen),
    pn.Screen(TrailScreen, path="trails/{id}"),
)


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(
        Root, link_prefixes=["trails://", "https://example.com"]
    )
```

`trails://trails/42?section=reviews` now opens `TrailScreen(id=42, section="reviews")`, whether the
link starts the app or arrives while it's running. When the link starts the app, the stack's first
screen goes underneath, so back has somewhere to go.

Parts of the path and the query fill in the component's parameters, converted by their annotations:
`str`, `int`, `float`, `bool`, `Enum`, `Literal`, and any of those or `None`. Extra query parameters
are ignored. A URL with a value that doesn't convert, or without a required one, doesn't match.

Inside a nested navigator, paths work the same. If the navigator has a `path` of its own, it goes in
front of its screens' paths.

### Register the links with the system

For a custom scheme, list it in the [configuration](configuration.md):

```toml
[app]
url_schemes = ["trails"]
```

For `https` links, the domain has to vouch for the app as well:

1. Add `associated_domains = ["example.com"]` to the same table.
2. Run `pn links`. It prints two files, one for each platform, to host on your site. Fill in your
   Apple team ID and the fingerprint of your Android signing certificate where it asks for them.
3. Try it with a signed build on a real device. The iOS side needs a paid Apple developer account.

An Android emulator can skip the domain check: run
`adb shell am start -a android.intent.action.VIEW -d https://example.com/trails/42` and pick your
app.

To build a link for sharing, or to test your paths, use
[`LinkTable`][pythonnative.navigation.LinkTable]:

```python
from pythonnative.navigation import LinkTable

links = LinkTable(Root, ["trails://"])
state = links.state_from_url("trails://trails/42")
assert state is not None
assert links.url_from_state(state) == "trails://trails/42"
```

## Navigate from outside a component

A notification handler has no screen to call `use_navigation` in. Create a
[`NavigationRef`][pythonnative.NavigationRef] next to the navigator and hand it to the container:

```python
nav_ref = pn.NavigationRef()


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root, ref=nav_ref)


def open_thread(thread_id: str) -> None:
    if nav_ref.is_ready():
        nav_ref.navigate(ThreadScreen(id=thread_id))
```

The methods raise a `RuntimeError` until the container is on screen, so check `is_ready()`.

## Reopen where the user left off

The container reports each change to its state, and accepts a state to start from. Save one and load
it before the container first renders:

```python
from typing import Any


@pn.component
async def SavedNavigation() -> pn.Node:
    saved: dict[str, Any] | None = await pn.use_resource(
        lambda: pn.AsyncStorage.get_json("nav"), []
    )

    def save(state: pn.NavigationState) -> None:
        pn.run_async(pn.AsyncStorage.set_json("nav", state.to_dict()))

    return pn.NavigationContainer(Root, initial_state=saved, on_state_change=save)


@pn.component
def App() -> pn.Node:
    return pn.Suspense(SavedNavigation(), fallback=pn.ActivityIndicator())
```

If an update renames a screen or adds a required parameter, the saved state no longer fits and is
ignored. The app then starts from its first screen.

A saved state wins over the link that launched the app. If you use both, check
[`Linking.get_initial_url()`][pythonnative.native_modules.linking.Linking.get_initial_url] and leave `initial_state` out when
there is one.

## Theme the navigation { #theming }

Headers, tab bars, and drawers take their colors from the app's [theme](styling.md#themes), so
wrapping the container in a [`ThemeProvider`][pythonnative.ThemeProvider] restyles them along with
everything else:

| Theme color | Used for |
| --- | --- |
| `primary` | Header buttons, the selected tab, and the active drawer item |
| `surface` | Backgrounds of the header, tab bar, and drawer |
| `background` | The background of each screen |
| `text` | Header titles and drawer items |
| `border` | The line beside an open drawer |

To color a single screen or bar differently, use `header_style`, `header_tint_color`, and
`header_title_style` in its options, or pass
`tab_bar_style=pn.TabBarStyle(active_tint_color="#FF2D55")` to the tab navigator.

## Know what's native { #native-screens }

- A stack is native at every level, including inside a tab. The system draws the header and runs the
  transition, while your screens, their state, and any provider above the navigator stay in one
  component tree.
- The tab bar is native. The drawer is drawn by PythonNative and follows the finger on the UI thread.
- A screen fills the space below the header and above the tab bar. Neither one covers your content.
- The browser preview draws its own header and tab bar, so expect small visual differences from a
  phone, and check transitions on one.

## Next steps

- See sign-in, multi-step, and delete flows in the [Navigation example](../examples/navigation.md).
- Share data between screens without passing it along: [Managing state](state.md).
- Test a whole flow, back button included, in [Testing](testing.md).
- Look up every option and method in the [Navigation reference](../api/navigation.md).
