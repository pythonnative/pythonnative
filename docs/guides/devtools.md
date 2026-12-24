# PythonNative Go and DevTools

PythonNative Go runs your project on a phone, simulator, or emulator without compiling it. The dev
menu and DevTools show what the app is doing while it runs: its components and their state, logs,
errors, network requests, and render times.

Both connect to [`pn start`](dev-workflow.md), so start that first.

## Open your app in PythonNative Go { #pythonnative-go }

Go is an app that contains Python, PythonNative, and almost every
[capability](capabilities/index.md). It downloads your project's code from `pn start` and runs it.

Press ++i++ in the `pn start` terminal for the iOS Simulator or ++a++ for an Android emulator. From
another terminal, run:

=== "iOS Simulator"

    ```bash
    pn go ios
    ```

=== "Android emulator"

    ```bash
    pn go android
    ```

The first time, `pn` downloads and installs the version of Go that matches your version of
PythonNative. If there's no download for it, `pn` builds Go on your computer once, which needs the
full [iOS](ios.md#set-up-your-mac) or [Android](android.md#set-up-your-computer) tools. Otherwise,
you need less:

| To run Go on | Install |
| --- | --- |
| iOS Simulator | Xcode |
| Android emulator | The Android SDK's emulator and `adb`, which come with Android Studio |
| Android phone | `adb` |
| iPhone | Xcode, and an Apple developer team |

### Put Go on a phone { #physical-devices }

Go isn't in the App Store or Google Play. Install it from your computer once per PythonNative
version. Connect the phone, find its name or ID with `pn devices`, and run one of these:

=== "Android"

    ```bash
    pn go android --device R5CT10ABCDE
    ```

=== "iPhone"

    ```bash
    pn go ios --device "My iPhone"
    ```

    This builds Go and signs it with the `[ios].development_team` in your `pythonnative.toml`. The
    phone needs [Developer Mode](ios.md#run-on-an-iphone).

From then on, scan the QR code that `pn start` prints with the phone's camera. The phone and your
computer have to be on the same network. If the camera isn't an option, paste the LAN address that
`pn start` prints into Go's home screen, which also lists the servers it used recently.

### What runs in Go

Go runs any project whose own code is all Python. These need
[your own build](dev-workflow.md#go-or-your-own-build):

- the `push` capability, because a push token belongs to your app's own ID
- packages with compiled extensions, such as `numpy`
- native plugins, from a package or from your project

Go also opens projects that use `background`, `purchases`, or, on Android, `maps`, but those
features need your own build to work. See
[Pick a capability](capabilities/index.md#pick-a-capability).

Pure-Python packages are sent to Go from the environment that `pn start` runs in, so install them
there. Go declares the permissions that its capabilities use. The app name, icon, URL schemes, and
other settings in your `pythonnative.toml` apply only to your own build.

You don't have to keep track of this: ++i++ and ++a++ build your own app when the project needs it,
and Go shows the reason and the command to run when it can't open a project.

## Open the dev menu { #the-dev-menu }

Debug builds and Go have a menu of development tools. It isn't in release builds.

| Where | How |
| --- | --- |
| Any phone | Shake it |
| iOS Simulator | ++cmd+d++, or **Device > Shake** |
| Android emulator | ++cmd+m++ on a Mac or ++ctrl+m++ elsewhere, or `adb shell input keyevent 82` |
| Browser preview | **Dev menu** in the toolbar, or ++cmd+d++ or ++ctrl+d++ |
| `pn start` | ++m++ opens it on every connected device |

- **Reload** runs your code again and starts the app with fresh state. In the iOS Simulator,
  ++cmd+r++ does the same.
- **Open DevTools on your computer** opens it in your computer's browser.
- **Show element inspector** lets you tap a view to see which component rendered it. DevTools
  selects the same component. Tap **Done** to leave.
- **Show performance monitor** adds a small panel with live frame and render rates.
- **Debug with VS Code** points the [debugger](debugging.md) at this device.
- **Disconnect** returns to Go's home screen.

### Read the performance monitor

- **UI** is the frame rate of the native side. Scrolling and [motion](motion.md) can stay smooth
  here even when Python is busy.
- **PY lag** is how late Python's event loop is running. If it climbs, something is blocking the
  loop, such as a slow render or a synchronous request.
- **renders**, **commits**, and **components** count updates per second, with the slowest one. A
  number that keeps moving while the app is idle points to an effect or a timer that sets state in
  a loop.

## Read the error screen { #the-development-error-screen }

In development, an error in a render, an effect, an event handler, or an async task shows this
instead of closing the app:

![The error screen: ZeroDivisionError, the component stack, and the failing line of code](../assets/guides/error-screen.webp)

**Component stack** lists the components that were rendering, innermost first. **Call stack** shows
the lines of your code that led to the error and folds the framework's frames away. Tap a file name
to open it in [your editor](#editor-links). Fix the code and save, and the screen goes away.

The component stack is also at the end of the traceback in the terminal:

```text
ZeroDivisionError: division by zero
The above error occurred in <Summary> (app/main.py:52)
  in <TrailsScreen> (app/main.py:64)
  in <App> (app/main.py:99)
```

Users of a release build never see this screen. Decide what they see with an
[error boundary](error-boundaries.md).

## Use DevTools { #devtools }

Press ++j++ in the `pn start` terminal, or open the DevTools address it prints. The menu at the top
picks the app to inspect: the browser preview, or any connected device.

![DevTools with a component selected: the component tree on the left, its hooks on the right](../assets/guides/devtools-components-light.webp#only-light)
![DevTools in dark mode with a component selected: the component tree on the left, its hooks on the right](../assets/guides/devtools-components-dark.webp#only-dark)

### Components

The tree shows the components on every screen. Point at one to outline it in the app, or use the
arrow button to pick one by tapping it on the device.

Select a component to see its props, the values of its hooks in the order they're called, and the
context it reads. Click the pencil next to a **State** value and type a Python literal to change
it, such as `["Fern Canyon"]` or `10`. The app updates at once, which is a quick way to try an empty
list or a long name.

The file name opens the component in your editor. PythonNative's own components are hidden until
you check **Framework**.

### Console

The console collects the output of every connected app. Type Python at the bottom to run it inside
the selected app:

```pycon
>>> pn.Platform.OS
'ios'
>>> node.state
[0]
>>> node.set_state(0, 10)
None
>>> response = await pn.fetch("https://example.com/api/items")
>>> response.status
200
```

`node` is the component you selected under **Components**, and `node.set_state(index, value)` sets
one of its states. `app` is your entry module, `pn` and `asyncio` are already imported, and names
you define stay defined.

### Problems

Each error and warning appears once, with a count, and opens to show its stacks and source lines.
Warnings from development checks, such as a prop of the wrong type, are here too.

### Network

Every request made with [`pn.fetch`][pythonnative.fetch] is listed with its status, time, size,
headers, and the start of its body. Requests from other libraries, such as `httpx`, aren't.

### Performance

The charts show how often the app renders and commits, and how long that takes. **Phases** splits
the time between your components and PythonNative's own work. **Record trace** saves a file for
[Perfetto](https://ui.perfetto.dev); see [Profiling](dev-workflow.md#profiling). The UI frame rate
is measured on devices only, so it reads 0 for the browser preview.

### Connect

This panel has the QR code and the links for connecting a device, and the debugger's settings.

## Open files in your editor { #editor-links }

File names in DevTools and on the error screen open on your computer. `pn start` uses VS Code if
its `code` command is on your `PATH`, and otherwise the system's default app. For another editor,
set `PN_EDITOR` before you run `pn start`:

```bash
export PN_EDITOR="subl {file}:{line}"
export PN_EDITOR="pycharm --line {line} {file}"
```

## Next steps

- [Debugging](debugging.md): stop at a breakpoint on a device and step through your code.
- [Fast Refresh](hot-reload.md): which edits keep the state you see in DevTools.
- [Development workflow](dev-workflow.md): the other keys and commands that `pn start` understands.
- [Handling errors](error-boundaries.md): handle errors in the app you ship.
