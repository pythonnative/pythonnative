# Hello world

The smallest PythonNative app is one function in one file. This page builds it up into a greeting that
knows your name, and shows how little of what's on screen has to be stored.

```python live="hello-world-app" title="app/main.py" height="160" alt="The words Hello, world in the middle of the screen"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    return pn.Column(
        pn.Text("Hello, world", style=pn.style(font_size=28, bold=True)),
        style=pn.style(flex=1, align_items="center", justify_content="center"),
    )
```

`App` is where every app starts: PythonNative imports `app/main.py`, finds the component called `App`, and
gives it the whole screen. `flex=1` makes the column fill that screen, and the two alignment styles put its
child in the middle.

## Greet someone by name

Add one piece of state, the text in the field, and work out the rest from it:

```python live="hello-world-greeting" height="300" alt="A card that says Hello, stranger above a field for your name"
import pythonnative as pn


@pn.component
def App() -> pn.Node:
    colors = pn.use_theme().colors
    name, set_name = pn.use_state("")
    greeting = f"Hello, {name.strip() or 'stranger'}"
    letters = sum(letter.isalpha() for letter in name)

    return pn.Column(
        pn.LinearGradient(
            pn.Text(greeting, style=pn.style(font_size=28, bold=True, color="#FFFFFF")),
            pn.Text(
                f"{letters} letters" if letters else "What's your name?",
                style=pn.style(color="#E3F3FC"),
            ),
            colors=["#0287C3", "#04587F"],
            style=pn.style(padding=24, gap=4, border_radius=20),
        ),
        pn.TextInput(
            value=name,
            on_change=set_name,
            placeholder="Your name",
            auto_correct=False,
            style=pn.style(height=48, font_size=17, color=colors.text),
        ),
        style=pn.style(flex=1, gap=16, padding=20, justify_content="center"),
    )
```

There's no `greeting` state, and no code that updates the card. Typing calls `set_name`, `App` runs again, and
`greeting` comes out different. It's the habit to pick up from this page: keep the few facts the user gave you
in state, and compute everything else while rendering. Two values that are both stored can disagree. A value
that's computed can't.

## Run it on your machine

```bash
pip install pythonnative
pn init hello
cd hello
```

Replace what's in `app/main.py` with either example, and start it:

```bash
pn preview       # In your browser.
pn run ios       # In the iOS simulator, on a Mac.
pn run android   # In an emulator, or on a phone that's plugged in.
```

While any of them is running, saving the file updates the app in place, and the name you typed stays in the
field.

## Next steps

- [Follow the tutorial](../tutorial.md) to build a small app with a list and a second screen.
- [Build a better counter](counter.md) with buttons that repeat and numbers that move.
- [Read how rendering works](../concepts/mental-model.md) if running `App` again on every key press sounds
  slow.
