# Navigation

Three flows that most apps have, each with a decision about navigation that's easy to get wrong: signing in, asking a few
questions in a row, and deleting the thing you're looking at.

The [navigation guide](../guides/navigation.md) covers the parts: stacks, tabs, drawers, options, and links.

## Put sign-in in front of the app

Don't push the app on top of a sign-in screen. The back button would lead back to it, and every screen would have to check
who's there. Choose between two trees instead, and let state decide:

```python live="navigation-sign-in" height="420" alt="A sign-in screen with a welcome message and a Sign in button"
from collections.abc import Callable
from dataclasses import dataclass

import pythonnative as pn


@dataclass(frozen=True)
class Session:
    user: str
    set_user: Callable[[str], None]


SessionContext = pn.create_context(Session("", print))
CENTER = pn.style(flex=1, gap=12, align_items="center", justify_content="center")


@pn.component
def SignIn() -> pn.Node:
    session = pn.use_context(SessionContext)
    return pn.Column(
        pn.Icon("leaf", size=48, color="#2F9E58"),
        pn.Text("Your plants miss you", style=pn.style(font_size=22, bold=True)),
        pn.Button("Sign in as Ada", on_press=lambda: session.set_user("Ada")),
        style=CENTER,
    )


@pn.component
def Garden() -> pn.Node:
    session = pn.use_context(SessionContext)
    return pn.Column(
        pn.Text(f"Hello, {session.user}", style=pn.style(font_size=22, bold=True)),
        pn.Button("Sign out", on_press=lambda: session.set_user("")),
        style=CENTER,
    )


@pn.component
def Shop() -> pn.Node:
    return pn.Column(pn.Text("Seeds and pots"), style=CENTER)


Tabs = pn.TabNavigator(
    pn.Screen(Garden, title="Garden", tab_bar_icon="flower"),
    pn.Screen(Shop, title="Shop", tab_bar_icon="shopping-basket"),
)


@pn.component
def App() -> pn.Node:
    user, set_user = pn.use_state("")
    inside = pn.NavigationContainer(Tabs) if user else SignIn()
    return SessionContext.Provider(inside, value=Session(user, set_user))
```

The app's screens exist only while someone is signed in, so none of them has to handle nobody. Signing out unmounts all of
it, and with it whatever the last person had open. In a real app, keep the token in [`pn.SecureStore`][pythonnative.SecureStore],
and show a splash while you read it at launch, so people who are signed in never see the sign-in screen flash by.

## Ask a few questions in a row

Give each step a screen, and pass what's been answered so far along as params. Every step can go back without losing
anything, and none has to know about the others:

```python live="navigation-steps" height="420" alt="A screen titled Step 1 of 3 asking how much light there is, with three choices"
import pythonnative as pn

QUESTIONS = [
    ("How much light is there?", ["Full sun", "Some shade", "Hardly any"]),
    ("How often will you water?", ["Every day", "Once a week", "I'll forget"]),
]


@pn.component
def Step(answers: tuple[str, ...] = ()) -> pn.Node:
    nav = pn.use_navigation()
    colors = pn.use_theme().colors
    pn.use_screen_options(title=f"Step {len(answers) + 1} of 3")
    question, choices = QUESTIONS[len(answers)]

    def choose(choice: str) -> None:
        chosen = (*answers, choice)
        more = len(chosen) < len(QUESTIONS)
        nav.push(Step(answers=chosen) if more else Done(answers=chosen))

    def option(choice: str) -> pn.Element:
        return pn.Pressable(
            pn.Text(choice, style=pn.style(font_size=17, color=colors.text)),
            on_press=lambda: choose(choice),
            style=pn.style(padding=16, border_radius=12, background_color=colors.surface),
        )

    return pn.Column(
        pn.Text(question, style=pn.style(font_size=22, bold=True, color=colors.text)),
        [option(choice).with_key(choice) for choice in choices],
        style=pn.style(flex=1, gap=12, padding=20, background_color=colors.background),
    )


@pn.component
def Done(answers: tuple[str, ...]) -> pn.Node:
    nav = pn.use_navigation()
    return pn.Column(
        pn.Text("Get a cactus", style=pn.style(font_size=22, bold=True)),
        pn.Text(" and ".join(answers)),
        pn.Button("Start over", on_press=nav.pop_to_top),
        style=pn.style(flex=1, gap=12, padding=20, align_items="center"),
    )


Root = pn.StackNavigator(pn.Screen(Step), pn.Screen(Done, title="Step 3 of 3"))


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
```

The steps are one component pushed more than once, and what it asks depends on how many answers it was given. `nav.push` always
adds a screen, where `nav.navigate` would notice that a `Step` is already open and reuse it. At the end, `pop_to_top` returns to
the first step in one move.

## Delete something from its own screen

Pass a record's ID to its screen, not the record. The screen reads the current version from the store, so an edit made anywhere
shows up. It also has to answer an awkward question: what if the record is gone?

```python live="navigation-delete" height="420" alt="A list of three trips under a Trips header"
import pythonnative as pn

store = pn.Store({"1": "Lisbon", "2": "Kyoto", "3": "Oslo"})


@pn.component
def Trips() -> pn.Node:
    nav = pn.use_navigation()
    colors = pn.use_theme().colors
    trips = pn.use_store(store)

    def row(trip_id: str, city: str) -> pn.Element:
        return pn.Pressable(
            pn.Text(city, style=pn.style(font_size=17, color=colors.text)),
            on_press=lambda: nav.push(Trip(trip_id=trip_id)),
            style=pn.style(padding=16, border_radius=12, background_color=colors.surface),
        )

    return pn.Column(
        [row(trip_id, city).with_key(trip_id) for trip_id, city in trips.items()],
        style=pn.style(flex=1, gap=8, padding=16, background_color=colors.background),
    )


@pn.component
def Trip(trip_id: str) -> pn.Node:
    nav = pn.use_navigation()
    city = pn.use_store(store, lambda trips: trips.get(trip_id))
    pn.use_screen_options(title=city or "Trip")

    async def delete() -> None:
        if await pn.Alert.confirm(f"Delete {city}?", confirm_label="Delete"):
            nav.go_back()
            store.update(lambda trips: {k: v for k, v in trips.items() if k != trip_id})

    if city is None:
        return pn.Text("This trip was deleted.", style=pn.style(margin=20))
    return pn.Column(
        pn.Text(f"Three days in {city}", style=pn.style(font_size=20)),
        pn.Button("Delete trip", on_press=delete),
        style=pn.style(flex=1, gap=16, padding=20),
    )


Root = pn.StackNavigator(
    pn.Screen(Trips, title="Trips"),
    pn.Screen(Trip, path="trips/{trip_id}"),
)


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
```

`city` can be `None` for longer than you'd think. A link or a notification can open a trip that was deleted last week, and another
device can delete the one you're looking at. A line of text covers all of it, and `trips[trip_id]` would've crashed.

The guide has the other half of editing: [asking before changes are
discarded](../guides/navigation.md#ask-before-discarding-changes).

## Test a flow

`render` runs the navigators too, so a test can walk through all the screens:

```python
from app.main import App

from pythonnative.testing import render


def test_signing_in_and_out() -> None:
    screen = render(App())
    screen.press(screen.get_by_text("Sign in as Ada"))
    assert screen.get_by_text("Hello, Ada")
    screen.press(screen.get_by_text("Sign out"))
    assert screen.get_by_text("Your plants miss you")
```

## Next steps

- [Navigation guide](../guides/navigation.md): every navigator and option, and how screens get their params.
- [Open a screen from a link](../guides/navigation.md#deep-links), or from a
  [notification](../guides/capabilities/notifications.md#open-a-screen-from-a-tap).
- [Share state between screens](../guides/state.md#share-it-everywhere-with-a-store) in a larger app.
- [Field Notes](fieldnotes.md) combines tabs, a stack, links, and a lock screen.
