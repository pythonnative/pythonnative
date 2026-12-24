# Get started

Install PythonNative, create an app, and run it in your browser with live reload. Then open
the same app on a phone. The browser part takes a few minutes and needs nothing but
Python 3.13 or newer.

To try PythonNative before you install anything, open the [playground](playground.md).

## Install

Create a virtual environment and install the package, which brings the `pn` command with it:

=== "macOS and Linux"

    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    pip install pythonnative
    ```

=== "Windows"

    ```powershell
    py -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install pythonnative
    ```

There are wheels for macOS, Linux, and x64 Windows. Building for iOS takes a Mac; the
browser preview and Android don't.

## Create a project and run it

```bash
pn init my_app
cd my_app
pn preview
```

`pn preview` starts the development server and opens your app in a browser tab, inside a
phone frame. Leave it running while you work.

This is the app it created, in `app/main.py`:

```python live="getting-started-app" height="320" title="app/main.py" alt="A screen titled Home with a greeting, a tap counter, and two buttons"
import pythonnative as pn


class Styles:
    def __init__(self, theme: pn.Theme) -> None:
        self.screen = pn.style(
            padding=theme.spacing.md, gap=theme.spacing.md, align_items="stretch"
        )
        self.title: pn.Style = {
            **theme.typography.title,
            "color": theme.colors.text,
        }
        self.body: pn.Style = {
            **theme.typography.body,
            "color": theme.colors.text,
        }


@pn.component
def HomeScreen() -> pn.Node:
    count, set_count = pn.use_state(0)
    nav = pn.use_navigation()
    styles = pn.use_styles(Styles)
    return pn.ScrollView(
        pn.Column(
            pn.Text("Hello from PythonNative!", style=styles.title),
            pn.Text(f"Tapped {count} times", style=styles.body),
            pn.Button("Tap me", on_press=lambda: set_count(count + 1)),
            pn.Button(
                "Open detail",
                on_press=lambda: nav.push(DetailScreen(count=count)),
            ),
            style=styles.screen,
        )
    )


@pn.component
def DetailScreen(count: int) -> pn.Node:
    nav = pn.use_navigation()
    styles = pn.use_styles(Styles)
    return pn.Column(
        pn.Text(f"The count was {count}", style=styles.body),
        pn.Button("Back", on_press=nav.go_back),
        style=styles.screen,
    )


Root = pn.StackNavigator(
    pn.Screen(HomeScreen, title="Home"),
    pn.Screen(DetailScreen, title="Detail"),
)


@pn.component
def App() -> pn.Node:
    # StrictMode runs bodies and mount effects twice in development to
    # surface impure renders; release builds ignore it.
    return pn.StrictMode(pn.NavigationContainer(Root))
```

A few things to notice:

- **A component is a function** marked with `@pn.component`. It returns a description of what
  should be on the screen.
- **`use_state` remembers a value.** Calling `set_count` runs `HomeScreen` again, and
  PythonNative updates the text that changed.
- **A screen is a component too.** Its parameters are what you pass when you open it, as in
  `nav.push(DetailScreen(count=count))`.
- **`App` is where the app starts.** PythonNative looks for a component with that name in
  `app/main.py`.

## Change something

Tap the button a few times. Then change the greeting in `app/main.py` and save:

```python
pn.Text("Hello, Ada!", style=styles.title)
```

The app updates in place and keeps its count. That's
[Fast Refresh](guides/hot-reload.md), and it works the same way on simulators and phones. If
you save a mistake, the error appears in the app and in the terminal; fix it and save again.

## Open it on a simulator or emulator

PythonNative Go is a ready-made app that runs your project's Python without compiling the
project. With `pn preview` still running, press a key in its terminal:

- ++i++ opens the iOS Simulator. You need a Mac with Xcode installed.
- ++a++ opens an Android emulator. You need the Android SDK and an emulator, both of which
  come with [Android Studio](https://developer.android.com/studio).

The first press downloads Go and installs it. After that, every save reaches the browser and
the simulators together.

The terminal doesn't read keys on Windows. Run `pn go android` in a second terminal, in the
same folder, instead.

## Open it on your phone

Go isn't in the App Store or Google Play, so you install it from your computer the first time:

=== "Android"

    Turn on USB debugging on the phone, plug it in, and run:

    ```bash
    pn go android
    ```

    This needs `adb`, which comes with the Android SDK.

=== "iPhone"

    Apple requires a signed build, so this needs a Mac with Xcode and an Apple development
    team. Set `development_team` under `[ios]` in `pythonnative.toml`, plug in the phone, and
    use its name from `pn devices`:

    ```bash
    pn go ios --device "My iPhone"
    ```

From then on, scan the QR code that `pn preview` prints with the phone's camera. The phone and
the computer have to be on the same network.

If something's missing, `pn doctor` checks your Android and iOS tools and says what to fix.

## Run the tests

The project includes a test that taps the button and reads the screen, with no browser or
device involved. `pn preview` is using your terminal, so open a second one in the project's folder,
activate the environment there too, and run:

```bash
pip install pytest
pytest
```

## What's in the project

| Path | What it's for |
| --- | --- |
| `app/` | Your app. `app/main.py` defines `App`. |
| `pythonnative.toml` | The app's name, ID, version, permissions, icon, and packages. See [Configuration](guides/configuration.md). |
| `tests/` | Tests that run with `pytest`. See [Testing](guides/testing.md). |
| `pyproject.toml` | The PythonNative version, plus settings for `pytest` and `mypy`. |
| `.vscode/` | A configuration for [setting breakpoints](guides/debugging.md) in VS Code. |
| `.github/workflows/ci.yml` | Lints, type-checks, and tests the app on every push. |

Python packages your app imports go under `[requirements]` in `pythonnative.toml`, so they're
bundled for the phone; see [PyPI packages](guides/pypi-packages.md).

## Next steps

- [Build your first app](tutorial.md): write a habit tracker from a blank screen, one step at a
  time.
- [Mental model](concepts/mental-model.md): the ideas behind components and state, in one short
  page.
- [Development workflow](guides/dev-workflow.md): logs, DevTools, and when you need `pn run` to
  build your own app instead of using Go.
- [Building for release](guides/building-for-release.md): sign the app and send it to the stores.
