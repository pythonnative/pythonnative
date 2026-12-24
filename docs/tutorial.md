# Build your first app

In this tutorial you'll build a habit tracker: a list of habits you check off, a progress card,
and a second screen for adding more. You start from a blank screen, and every step ends with an
app that runs.

You'll meet components, props, styles, state, lists, navigation, a store, saved data, and
tests, each at the point where the app needs it. You should know Python, including dataclasses
and lambdas. You don't need to have built a phone app before.

Most examples on this page run right here: press **Run it live**, then change the code. To build along on your
own machine, [install PythonNative](getting-started.md#install) and create a project:

```bash
pn init habits
cd habits
pn preview
```

Keep the browser tab beside your editor. The app updates each time you save. The empty bar at the top
is the title bar, which you'll fill in step 6.

If `pn preview` is still running from another project, stop it with ++ctrl+c++ first.

## 1. Start with a blank screen

Replace everything in `app/main.py` with this:

```python live="tutorial-hello" height="120" title="app/main.py" alt="The word Habits at the top of a blank screen"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    return pn.SafeAreaView(pn.Text("Habits"), style=pn.style(padding=20))
```

`App` is a **component**: a function marked with `@pn.component` that returns what should be on
the screen. PythonNative looks for the one named `App` and starts there.

`pn.Text` draws a line of text. `pn.SafeAreaView` is a box that keeps its contents clear of the
status bar and the camera cutout, and `padding=20` adds space inside its edges. Sizes are in
points, so 20 looks about the same on every phone.

## 2. Make a component of your own

A habit has a name and a detail, and there will be several of them. Instead of repeating the
same two `Text` lines, write a component and use it three times:

```python live="tutorial-props" height="220" alt="Three habits, each a name with a detail line below it"
import pythonnative as pn


@pn.component
def HabitRow(name: str, detail: str) -> pn.Node:
    return pn.Column(pn.Text(name), pn.Text(detail))


@pn.component
def App() -> pn.Node:
    return pn.SafeAreaView(
        HabitRow(name="Morning walk", detail="20 minutes, before coffee"),
        HabitRow(name="Drink water", detail="8 glasses"),
        HabitRow(name="Read", detail="10 pages"),
        style=pn.style(padding=20, gap=12),
    )
```

`HabitRow` has two parameters, and those are its **props**: the values a parent passes in. The
parent decides what each row says, and `HabitRow` decides how a row looks. Props are ordinary
typed arguments, so your editor completes them, and a type checker catches
`HabitRow(nme="Read")` before you run the app.

Containers take their children as positional arguments. `pn.Column` stacks them from top to
bottom, and `gap=12` puts space between the rows.

## 3. Give it some style

The app works, but it doesn't look like much. Turn each row into a card with an icon:

```python live="tutorial-styled" height="320" alt="Three white cards, each with a colored icon, a bold name, and a gray detail line"
import pythonnative as pn


@pn.component
def HabitRow(name: str, detail: str, icon: pn.IconName, tint: str) -> pn.Node:
    colors = pn.use_theme().colors
    return pn.Row(
        pn.Icon(icon, color=tint, size=24),
        pn.Column(
            pn.Text(
                name, style=pn.style(font_size=17, font_weight="600", color=colors.text)
            ),
            pn.Text(detail, style=pn.style(font_size=14, color=colors.text_secondary)),
            style=pn.style(flex=1, gap=2),
        ),
        style=pn.style(
            align_items="center",
            gap=14,
            padding=16,
            border_radius=16,
            background_color=colors.surface,
        ),
    )


@pn.component
def App() -> pn.Node:
    return pn.SafeAreaView(
        HabitRow("Morning walk", "20 minutes, before coffee", "footprints", "#E8743B"),
        HabitRow("Drink water", "8 glasses", "droplet", "#0287C3"),
        HabitRow("Read", "10 pages", "book-open", "#7A45C2"),
        style=pn.style(
            flex=1, padding=20, gap=12, background_color=pn.use_theme().colors.background
        ),
    )
```

A **style** describes size, spacing, color, and type. Three things changed in `HabitRow`:

- **It's a `pn.Row` now**, which lays its children out from left to right: the icon, then a
  column with the two lines of text. `align_items="center"` lines them up vertically.
- **`flex=1` on the column** makes it take all the width the icon leaves.
- **The colors come from the theme.** `pn.use_theme()` returns colors for the current
  appearance, light or dark. Switch this page to dark mode, and the cards follow.

`icon` is typed as `pn.IconName`, so a misspelled icon is an error in your editor. The icons are
[Lucide](https://lucide.dev/icons/)'s, bundled with PythonNative.

## 4. Respond to a tap

Tapping a habit should check it off. The row has to remember whether it's done, and that's what
**state** is for:

```python live="tutorial-tap" height="320" alt="The same three cards, each with an empty circle at the right"
import pythonnative as pn


@pn.component
def HabitRow(name: str, detail: str, icon: pn.IconName, tint: str) -> pn.Node:
    done, set_done = pn.use_state(False)
    colors = pn.use_theme().colors
    return pn.Pressable(
        pn.Icon(icon, color=tint, size=24),
        pn.Column(
            pn.Text(
                name, style=pn.style(font_size=17, font_weight="600", color=colors.text)
            ),
            pn.Text(detail, style=pn.style(font_size=14, color=colors.text_secondary)),
            style=pn.style(flex=1, gap=2),
        ),
        pn.Icon(
            "circle-check" if done else "circle",
            color=colors.success if done else colors.text_secondary,
        ),
        on_press=lambda: set_done(not done),
        style=pn.style(
            flex_direction="row",
            align_items="center",
            gap=14,
            padding=16,
            border_radius=16,
            background_color=colors.surface,
        ),
    )


@pn.component
def App() -> pn.Node:
    return pn.SafeAreaView(
        HabitRow("Morning walk", "20 minutes, before coffee", "footprints", "#E8743B"),
        HabitRow("Drink water", "8 glasses", "droplet", "#0287C3"),
        HabitRow("Read", "10 pages", "book-open", "#7A45C2"),
        style=pn.style(
            flex=1, padding=20, gap=12, background_color=pn.use_theme().colors.background
        ),
    )
```

Tap a card to check it off, and tap it again to undo.

`pn.use_state(False)` gives `HabitRow` a value to remember and a function that changes it. When
you call `set_done`, PythonNative runs `HabitRow` again with the new value, compares the result
with what's on the screen, and changes only what's different. Here that's one icon.

Two more things are worth knowing:

- **Each row has its own state.** There are three `HabitRow`s on the screen, so there are three
  separate `done` values.
- **You never change the screen yourself.** You say what a row looks like when `done` is true
  and when it's false, and set the value.

`Row` became `pn.Pressable`, a container that responds to taps. A pressable stacks its children
like a column, so the style now says `flex_direction="row"`.

Functions whose names start with `use_` are **hooks**. Call them at the top of a component, not
inside an `if` or a loop; [Hooks](concepts/hooks.md) explains why.

## 5. Draw a list from data

Now for a line at the top that says how many habits are done. The number depends on every row,
so no single row can own it. The state has to move up to the component that needs all of it.

That's also a good moment to stop writing out each row by hand. Describe a habit with a
dataclass, keep a list of them in `App`, and build the rows from the list:

```python live="tutorial-list" height="520" alt="A title reading 2 of 5 done above five habit cards, two of them checked"
from collections.abc import Callable
from dataclasses import dataclass, replace

import pythonnative as pn


@dataclass(frozen=True)
class Habit:
    id: int
    name: str
    detail: str
    icon: pn.IconName
    tint: str
    done: bool = False


HABITS = [
    Habit(
        1, "Morning walk", "20 minutes, before coffee", "footprints", "#E8743B", done=True
    ),
    Habit(2, "Drink water", "8 glasses", "droplet", "#0287C3", done=True),
    Habit(3, "Read", "10 pages", "book-open", "#7A45C2"),
    Habit(4, "Water the ferns", "Every other day", "leaf", "#2F9E58"),
    Habit(5, "Lights out", "By 11 pm", "moon", "#5667D8"),
]


@pn.component
def HabitRow(habit: Habit, on_toggle: Callable[[int], None]) -> pn.Node:
    colors = pn.use_theme().colors
    return pn.Pressable(
        pn.Icon(habit.icon, color=habit.tint, size=24),
        pn.Column(
            pn.Text(habit.name, style=pn.style(font_size=17, bold=True, color=colors.text)),
            pn.Text(
                habit.detail, style=pn.style(font_size=14, color=colors.text_secondary)
            ),
            style=pn.style(flex=1, gap=2),
        ),
        pn.Icon(
            "circle-check" if habit.done else "circle",
            color=colors.success if habit.done else colors.text_secondary,
        ),
        on_press=lambda: on_toggle(habit.id),
        style=pn.style(
            flex_direction="row",
            align_items="center",
            gap=14,
            padding=16,
            border_radius=16,
            background_color=colors.surface,
        ),
    )


@pn.component
def App() -> pn.Node:
    theme = pn.use_theme()
    habits, set_habits = pn.use_state(HABITS)
    done = sum(habit.done for habit in habits)

    def toggle(habit_id: int) -> None:
        set_habits(
            [
                replace(habit, done=not habit.done) if habit.id == habit_id else habit
                for habit in habits
            ]
        )

    return pn.SafeAreaView(
        pn.ScrollView(
            pn.Text(
                f"{done} of {len(habits)} done",
                style=[theme.typography.title, pn.style(color=theme.colors.text)],
            ),
            [HabitRow(habit, on_toggle=toggle).with_key(habit.id) for habit in habits],
            content_container_style=pn.style(padding=20, gap=12),
        ),
        style=pn.style(flex=1, background_color=theme.colors.background),
    )
```

Check a few off, and the count follows.

- **Data goes down, events come up.** `App` passes each row its `habit` and a function to call
  when it's tapped. The row no longer has state. It draws what it's given.
- **The count isn't state.** It's worked out from `habits` each time `App` runs, so the two
  can't disagree.
- **`toggle` builds a new list** instead of changing the old one. PythonNative compares the old
  value with the new one to decide whether anything changed, and a list you edited in place
  looks the same as before. Freezing the dataclass keeps you from doing it by accident.
- **`.with_key(habit.id)` gives each row an identity**, so PythonNative can tell which row is
  which when the list is reordered or grows. Use an ID from your data, not the position.

`pn.ScrollView` scrolls when the list is taller than the screen. For hundreds of rows, use a
[`FlatList`](guides/lists.md), which only creates the rows you can see.

## 6. Add a second screen

A habit tracker isn't much use if you can't add a habit. The form needs a screen of its own, and
that raises a question: the list lives in `App`'s state, so how does another screen change it?

### Move the list into a store

A [`pn.Store`][pythonnative.Store] holds a value outside your components. Any component can read
it, and any function can change it:

```python
habits = pn.Store(HABITS)


def add(name: str, detail: str) -> None:
    habit_id = max(habit.id for habit in habits.get()) + 1
    habit = Habit(habit_id, name, detail, "sparkles", "#C2458A")
    habits.update(lambda current: [*current, habit])
```

A component reads the store with `pn.use_store(habits)` and runs again whenever the list
changes. Nobody has to pass the list around anymore, or the function that changes it: a row can
call `toggle(habit.id)` itself.

### Connect the screens

A stack navigator shows one screen at a time and slides new ones on top. Each screen is a
component, and `pn.Screen` adds its title:

```python
Root = pn.StackNavigator(
    pn.Screen(TodayScreen, title="Today", header_large_title=True),
    pn.Screen(NewHabitScreen, title="New habit"),
)
```

Inside a screen, `pn.use_navigation()` returns a handle for moving around.
`nav.push(NewHabitScreen())` opens the form, and `nav.go_back()` closes it.

Put together, the app looks like this. Press the plus button to add a habit:

```python live="tutorial-screens" height="600" alt="A Today screen with a plus button in its header, above the list of habits"
from dataclasses import dataclass, replace

import pythonnative as pn


@dataclass(frozen=True)
class Habit:
    id: int
    name: str
    detail: str
    icon: pn.IconName
    tint: str
    done: bool = False


HABITS = [
    Habit(
        1, "Morning walk", "20 minutes, before coffee", "footprints", "#E8743B", done=True
    ),
    Habit(2, "Drink water", "8 glasses", "droplet", "#0287C3", done=True),
    Habit(3, "Read", "10 pages", "book-open", "#7A45C2"),
    Habit(4, "Water the ferns", "Every other day", "leaf", "#2F9E58"),
    Habit(5, "Lights out", "By 11 pm", "moon", "#5667D8"),
]

habits = pn.Store(HABITS)


def toggle(habit_id: int) -> None:
    habits.update(
        lambda current: [
            replace(habit, done=not habit.done) if habit.id == habit_id else habit
            for habit in current
        ]
    )


def add(name: str, detail: str) -> None:
    habit_id = max(habit.id for habit in habits.get()) + 1
    habit = Habit(habit_id, name, detail, "sparkles", "#C2458A")
    habits.update(lambda current: [*current, habit])


@pn.component
def HabitRow(habit: Habit) -> pn.Node:
    colors = pn.use_theme().colors
    return pn.Pressable(
        pn.Icon(habit.icon, color=habit.tint, size=24),
        pn.Column(
            pn.Text(habit.name, style=pn.style(font_size=17, bold=True, color=colors.text)),
            pn.Text(
                habit.detail, style=pn.style(font_size=14, color=colors.text_secondary)
            ),
            style=pn.style(flex=1, gap=2),
        ),
        pn.Icon(
            "circle-check" if habit.done else "circle",
            color=colors.success if habit.done else colors.text_secondary,
        ),
        on_press=lambda: toggle(habit.id),
        style=pn.style(
            flex_direction="row",
            align_items="center",
            gap=14,
            padding=16,
            border_radius=16,
            background_color=colors.surface,
        ),
    )


@pn.component
def TodayScreen() -> pn.Node:
    nav = pn.use_navigation()
    theme = pn.use_theme()
    current = pn.use_store(habits)
    done = sum(habit.done for habit in current)
    pn.use_screen_options(
        header_right=pn.Pressable(
            pn.Icon("plus", color=theme.colors.primary),
            on_press=lambda: nav.push(NewHabitScreen()),
            accessible=True,
            accessibility_label="New habit",
        )
    )
    return pn.ScrollView(
        pn.Text(
            f"{done} of {len(current)} done",
            style=[theme.typography.heading, pn.style(color=theme.colors.text)],
        ),
        [HabitRow(habit).with_key(habit.id) for habit in current],
        style=pn.style(flex=1, background_color=theme.colors.background),
        content_container_style=pn.style(padding=20, gap=12),
    )


@pn.component
def NewHabitScreen() -> pn.Node:
    nav = pn.use_navigation()
    colors = pn.use_theme().colors
    field = pn.style(
        height=48,
        font_size=17,
        border_width=1,
        border_radius=12,
        border_color=colors.border,
        color=colors.text,
        background_color=colors.surface,
    )
    name, set_name = pn.use_state("")
    detail, set_detail = pn.use_state("")

    def save() -> None:
        add(name.strip(), detail.strip())
        nav.go_back()

    return pn.Column(
        pn.TextInput(value=name, placeholder="Name", on_change=set_name, style=field),
        pn.TextInput(
            value=detail, placeholder="How much, or when", on_change=set_detail, style=field
        ),
        pn.Button("Add habit", on_press=save, disabled=not name.strip()),
        style=pn.style(flex=1, padding=20, gap=12, background_color=colors.background),
    )


Root = pn.StackNavigator(
    pn.Screen(TodayScreen, title="Today", header_large_title=True),
    pn.Screen(NewHabitScreen, title="New habit"),
)


@pn.component
def App() -> pn.Node:
    return pn.NavigationContainer(Root)
```

What used to be `App` is now `TodayScreen`, and it puts the plus button in the header with
`pn.use_screen_options`. `accessible` and `accessibility_label` let a screen reader find the button
and say what it does, since a plus sign says nothing by itself.

In `NewHabitScreen`, the text fields are **controlled**: each one shows a value from state and
reports every change through `on_change`. The component always knows what's been typed, so it can
keep the button disabled until there's a name.

On a phone, the header, the back button, and the swipe from the edge are the platform's own.
Navigation also takes care of the status bar, so the `SafeAreaView` is gone.

!!! note "The list starts over when you save the file"
    Saving `app/main.py` runs the file again, and that creates a new store with the first five
    habits. Step 8 fixes that by saving them. Moving the store to a module of its own
    doesn't help, because a save runs all of the app's modules again.

## 7. Show progress, and make it move

The count deserves more than a line of text. This card fills a bar as you check habits off. Press
the button to see it move:

```python live="tutorial-progress" height="260" alt="A blue gradient card reading 2 of 5 done, with a yellow progress bar"
import pythonnative as pn


@pn.component
def Progress(done: int, total: int) -> pn.Node:
    fill = pn.use_shared_value(0.0)

    def animate() -> None:
        fill.value = pn.with_spring(done / total, damping=16)

    pn.use_effect(animate, [done, total])
    bar = pn.use_animated_style(lambda: {"flex_grow": fill.value})
    return pn.LinearGradient(
        pn.Text(
            f"{done} of {total} done",
            style=pn.style(font_size=22, bold=True, color="#FFFFFF"),
        ),
        pn.Text(
            "All done for today" if done == total else f"{total - done} to go",
            style=pn.style(font_size=15, color="#E3F3FC"),
        ),
        pn.Row(
            pn.View(style=[pn.style(border_radius=4, background_color="#F6CE53"), bar]),
            style=pn.style(
                height=8, border_radius=4, margin_top=12, background_color="#44FFFFFF"
            ),
        ),
        colors=["#0287C3", "#04587F"],
        style=pn.style(padding=20, border_radius=20, gap=4),
    )


@pn.component
def Demo() -> pn.Node:
    done, set_done = pn.use_state(2)
    return pn.Column(
        Progress(done=done, total=5),
        pn.Button("Do one more", on_press=lambda: set_done(done % 5 + 1)),
        style=pn.style(padding=20, gap=12),
    )
```

The bar is a yellow view inside a row, and `flex_grow` says what share of the row it fills.

Setting that number from state would make the bar jump. Instead, `fill` is a **shared value**: a
number that the phone's UI thread can animate by itself. When `done` changes, the effect asks for
a spring to the new value, and `use_animated_style` feeds each step of it into the bar's style.
The component runs once per change, not once per frame.

`pn.use_effect(animate, [done, total])` runs `animate` after the screen updates, and again only
when `done` or `total` changes. [Motion](guides/motion.md) covers springs, gestures, and
transitions between screens.

Add `Progress` to your app, and put it where the line of text was in `TodayScreen`:

```python
Progress(done=sum(habit.done for habit in current), total=len(current)),
```

Then delete the `done = ...` line above it, which nothing uses anymore.

## 8. Remember the habits

Close the app, and everything you checked off is gone. `pn.AsyncStorage` keeps text and JSON on
the device, so write the list out when it changes and read it back at the start:

```python
from dataclasses import asdict


async def load() -> None:
    saved = await pn.AsyncStorage.get_json("habits")
    if saved is not None:
        habits.set([Habit(**fields) for fields in saved])


def save() -> None:
    pn.run_async(
        pn.AsyncStorage.set_json("habits", [asdict(habit) for habit in habits.get()])
    )


@pn.component
def App() -> pn.Node:
    pn.use_effect(load, [])
    pn.use_effect(lambda: habits.subscribe(save), [])
    return pn.NavigationContainer(Root)
```

Storage is asynchronous, and an effect can be an `async def`. The first effect loads the list
when the app starts. The second calls `save` after every change; `subscribe` returns a function
that unsubscribes, and an effect that returns a function has it called when the component goes
away.

Check something off, stop `pn preview` with ++ctrl+c++, and start it again. It's still checked. (Reloading
the browser tab doesn't test this: your code runs in the `pn preview` process, which keeps its state.)

`pn.use_persisted_state` does all of this in one line when a single component uses the value, such
as a draft or a sort order. [Managing state](guides/state.md) compares the options.

## 9. Test it

The tests run the app without a browser or a phone: they find things the way a person would, tap
them, and check what's on the screen.

First, a gap to close. The circle at the end of a row is only a picture, so a test can't tell
whether a habit is done, and neither can someone using a screen reader. Tell both by adding
these lines to `HabitRow`'s `Pressable`:

```python
accessible=True,
accessibility_label=habit.name,
accessibility_role="checkbox",
accessibility_state={"checked": habit.done},
```

`accessible=True` makes the row a single thing to a screen reader, instead of an icon and two
pieces of text.

Then replace `tests/test_app.py`:

```python title="tests/test_app.py"
import pytest
import pythonnative as pn
from pythonnative.testing import render

from app.main import HABITS, App, habits


@pytest.fixture(autouse=True)
def fresh_habits() -> None:
    habits.set(HABITS)
    pn.run_blocking(pn.AsyncStorage.clear())


def test_checking_off_a_habit() -> None:
    screen = render(App())
    read = screen.get_by_role("checkbox", name="Read")
    assert not read.props["accessibility_state"]["checked"]
    screen.press(read)
    assert screen.get_by_text("3 of 5 done")


def test_adding_a_habit() -> None:
    screen = render(App())
    screen.press(screen.get_by_label("New habit"))
    screen.change_text(screen.get_by_placeholder_text("Name"), "Stretch")
    screen.press(screen.get_by_text("Add habit"))
    assert screen.get_by_text("Stretch")
    assert screen.get_by_text("2 of 6 done")
```

Open a second terminal in the project's folder, with the same environment active. Install `pytest`
once, and run it:

```bash
pip install pytest
pytest
```

The first test finds the row by the role and the label you just gave it. The fixture puts the list
back before each test, because a store outlives the screen that shows it. [Testing](guides/testing.md) has the rest: waiting for data, controlling
time, and checking animations.

## The finished app

Here's everything in one file, to compare with yours:

```python live="tutorial-finished" height="640" title="app/main.py" alt="The finished habit tracker: a progress card reading 2 of 5 done above five habit cards"
from dataclasses import asdict, dataclass, replace

import pythonnative as pn


@dataclass(frozen=True)
class Habit:
    id: int
    name: str
    detail: str
    icon: pn.IconName
    tint: str
    done: bool = False


HABITS = [
    Habit(
        1, "Morning walk", "20 minutes, before coffee", "footprints", "#E8743B", done=True
    ),
    Habit(2, "Drink water", "8 glasses", "droplet", "#0287C3", done=True),
    Habit(3, "Read", "10 pages", "book-open", "#7A45C2"),
    Habit(4, "Water the ferns", "Every other day", "leaf", "#2F9E58"),
    Habit(5, "Lights out", "By 11 pm", "moon", "#5667D8"),
]

habits = pn.Store(HABITS)


def toggle(habit_id: int) -> None:
    habits.update(
        lambda current: [
            replace(habit, done=not habit.done) if habit.id == habit_id else habit
            for habit in current
        ]
    )


def add(name: str, detail: str) -> None:
    habit_id = max(habit.id for habit in habits.get()) + 1
    habit = Habit(habit_id, name, detail, "sparkles", "#C2458A")
    habits.update(lambda current: [*current, habit])


async def load() -> None:
    saved = await pn.AsyncStorage.get_json("habits")
    if saved is not None:
        habits.set([Habit(**fields) for fields in saved])


def save() -> None:
    pn.run_async(
        pn.AsyncStorage.set_json("habits", [asdict(habit) for habit in habits.get()])
    )


@pn.component
def Progress(done: int, total: int) -> pn.Node:
    fill = pn.use_shared_value(0.0)

    def animate() -> None:
        fill.value = pn.with_spring(done / total, damping=16)

    pn.use_effect(animate, [done, total])
    bar = pn.use_animated_style(lambda: {"flex_grow": fill.value})
    return pn.LinearGradient(
        pn.Text(
            f"{done} of {total} done",
            style=pn.style(font_size=22, bold=True, color="#FFFFFF"),
        ),
        pn.Text(
            "All done for today" if done == total else f"{total - done} to go",
            style=pn.style(font_size=15, color="#E3F3FC"),
        ),
        pn.Row(
            pn.View(style=[pn.style(border_radius=4, background_color="#F6CE53"), bar]),
            style=pn.style(
                height=8, border_radius=4, margin_top=12, background_color="#44FFFFFF"
            ),
        ),
        colors=["#0287C3", "#04587F"],
        style=pn.style(padding=20, border_radius=20, gap=4),
    )


@pn.component
def HabitRow(habit: Habit) -> pn.Node:
    colors = pn.use_theme().colors
    return pn.Pressable(
        pn.Icon(habit.icon, color=habit.tint, size=24),
        pn.Column(
            pn.Text(habit.name, style=pn.style(font_size=17, bold=True, color=colors.text)),
            pn.Text(
                habit.detail, style=pn.style(font_size=14, color=colors.text_secondary)
            ),
            style=pn.style(flex=1, gap=2),
        ),
        pn.Icon(
            "circle-check" if habit.done else "circle",
            color=colors.success if habit.done else colors.text_secondary,
        ),
        on_press=lambda: toggle(habit.id),
        accessible=True,
        accessibility_label=habit.name,
        accessibility_role="checkbox",
        accessibility_state={"checked": habit.done},
        style=pn.style(
            flex_direction="row",
            align_items="center",
            gap=14,
            padding=16,
            border_radius=16,
            background_color=colors.surface,
        ),
    )


@pn.component
def TodayScreen() -> pn.Node:
    nav = pn.use_navigation()
    theme = pn.use_theme()
    current = pn.use_store(habits)
    pn.use_screen_options(
        header_right=pn.Pressable(
            pn.Icon("plus", color=theme.colors.primary),
            on_press=lambda: nav.push(NewHabitScreen()),
            accessible=True,
            accessibility_label="New habit",
        )
    )
    return pn.ScrollView(
        Progress(done=sum(habit.done for habit in current), total=len(current)),
        [HabitRow(habit).with_key(habit.id) for habit in current],
        style=pn.style(flex=1, background_color=theme.colors.background),
        content_container_style=pn.style(padding=20, gap=12),
    )


@pn.component
def NewHabitScreen() -> pn.Node:
    nav = pn.use_navigation()
    colors = pn.use_theme().colors
    field = pn.style(
        height=48,
        font_size=17,
        border_width=1,
        border_radius=12,
        border_color=colors.border,
        color=colors.text,
        background_color=colors.surface,
    )
    name, set_name = pn.use_state("")
    detail, set_detail = pn.use_state("")

    def save() -> None:
        add(name.strip(), detail.strip())
        nav.go_back()

    return pn.Column(
        pn.TextInput(value=name, placeholder="Name", on_change=set_name, style=field),
        pn.TextInput(
            value=detail, placeholder="How much, or when", on_change=set_detail, style=field
        ),
        pn.Button("Add habit", on_press=save, disabled=not name.strip()),
        style=pn.style(flex=1, padding=20, gap=12, background_color=colors.background),
    )


Root = pn.StackNavigator(
    pn.Screen(TodayScreen, title="Today", header_large_title=True),
    pn.Screen(NewHabitScreen, title="New habit"),
)


@pn.component
def App() -> pn.Node:
    pn.use_effect(load, [])
    pn.use_effect(lambda: habits.subscribe(save), [])
    return pn.NavigationContainer(Root)
```

To see it on your phone, follow
[Open it on your phone](getting-started.md#open-it-on-your-phone).

Some things to try next, roughly in order of difficulty:

- Let people pick an icon and a color on the New habit screen.
- Delete a habit with a long press. `Pressable` takes `on_long_press`, and
  [`pn.Alert.confirm`][pythonnative.alerts.Alert.confirm] asks first.
- Uncheck everything at the start of a new day. Save the date with the habits, and compare it
  when they load.

## Next steps

- [Mental model](concepts/mental-model.md): the ideas you just used, put together in one page.
- [Styling](guides/styling.md): layout, themes, and keeping styles tidy as an app grows.
- [Navigation](guides/navigation.md): tabs, drawers, modals, and links that open a screen.
- [Capabilities](guides/capabilities/index.md): the camera, notifications, location, and other
  device features.
